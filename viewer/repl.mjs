// The REPL's compiler: a whole SEL program in, a run for solver.mjs's buildRun out.
//
// The program is split by what depends on the state q. Every top-level value the
// step reads that does not depend on q (propagators, potential, absorber, ...) is a
// table: it is computed once, in float64 by sel2metal's CPU reference in this tab,
// and its definition is taken out of the step's source so that the step kernels
// read it as data. The step targets are then compiled to WGSL by sel2metal's emit,
// also in this tab. sel is sel2metal's web/sel2metal.mjs: {run, values, emit,
// setData, definitions}. Nothing here touches the document or the GPU.

export const DRAWN = ['nx', 'ny', 'nz', 'Lx', 'Ly', 'Lz', 'dt', 'sz'];
const STEP = ['next', 'inside', 'kept', 'xsum', 'ysum'];

export class ProgramError extends Error {}

// The names that hold the state: q, and every value whose definition uses one.
function stateDependent(defs) {
  const dep = new Set(['q']);
  for (let grew = true; grew;) {
    grew = false;
    for (const d of defs) {
      if (!d.function && !dep.has(d.name) && d.uses.some(u => dep.has(u))) { dep.add(d.name); grew = true; }
    }
  }
  return dep;
}

// The tables the step targets read: walk their uses through functions and
// state-dependent values, and stop at a value that does not depend on q.
export function tablesFor(defs, targets) {
  const byName = new Map(defs.map(d => [d.name, d])), dep = stateDependent(defs);
  const tables = new Set(), seen = new Set(), todo = [...targets];
  while (todo.length) {
    const name = todo.pop();
    if (seen.has(name)) continue;
    seen.add(name);
    const d = byName.get(name);
    if (!d) continue;                                  // q, or a name sel2metal knows (sin, exp, ...)
    if (!d.function && !dep.has(name)) { tables.add(name); continue; }
    todo.push(...d.uses);
  }
  return {tables: [...tables].sort(), stateDependent: dep};
}

// The program with the definitions of these names taken out. A definition starts
// at the start of a line with its name, and goes on over the indented and blank
// lines after it (a `where`); a name may have several (x[0] = ... and x[n: ...] =
// ...), and its `name via ...` goes with it. Anything else at the start of a line
// (another definition, a comment) is kept.
export function withoutDefinitions(source, names) {
  const out = [];
  let dropping = false;
  for (const line of source.split('\n')) {
    if (/^\S/.test(line)) {
      const m = /^([A-Za-z_][A-Za-z0-9_']*)\s*(?:\(|\[|=(?!=)|via\b)/.exec(line);
      dropping = !!m && names.has(m[1]);
    }
    if (!dropping) out.push(line);
  }
  return out.join('\n');
}

const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

// -> {meta, tables: {name: Float32Array} with q, sources: {target: {code, plan}}, report}
export async function compileProgram(source, sel, {say = () => {}} = {}) {
  const clock = () => performance.now(), t0 = clock();
  const d = await sel.definitions(source);
  if (!d.ok) throw new ProgramError(d.message);
  const defs = d.definitions, defined = new Set(defs.map(x => x.name));
  const missing = ['psi0', ...STEP, ...DRAWN].filter(n => !defined.has(n));
  if (missing.length) throw new ProgramError(`the page needs ${missing.join(', ')}, which the program does not define`);

  // nz decides whether there is a zsum to draw, so the numbers come first
  sel.setData({});
  say('reading the grid');
  const numbers = await evaluate(sel, source, [...DRAWN, ...(defined.has('film') ? ['film'] : [])]);
  const meta = {};
  for (const [n, v] of Object.entries(numbers)) {
    if (v.values.length !== 1) throw new ProgramError(`${n} must be a number, not a tensor of shape [${v.shape}]`);
    meta[n] = v.values[0];
  }
  meta.steps = meta.film ?? 720;
  const targets = [...STEP, ...(meta.nz > 1 ? ['zsum'] : [])];
  if (meta.nz > 1 && !defined.has('zsum')) throw new ProgramError('nz > 1, and the page needs zsum, which the program does not define');

  const {tables, stateDependent: dep} = tablesFor(defs, targets);
  if (dep.has('psi0')) throw new ProgramError('psi0 depends on q: the first state must not');
  say(`computing ${plural(tables.length, 'table')} and psi0 (float64)`);
  const t1 = clock();
  const got = await evaluate(sel, source, [...tables, 'psi0']);
  const t2 = clock();
  const psi0 = got.psi0;
  if (psi0.values.length !== 2 * meta.nx * meta.ny * meta.nz) {
    throw new ProgramError(`psi0 has shape [${psi0.shape}]; the page needs [2, nx, ny, nz] = [2, ${meta.nx}, ${meta.ny}, ${meta.nz}]`);
  }

  // the step, with the tables and q as its data
  const stepSource = withoutDefinitions(source, new Set([...tables, 'q']));
  const data = {q: psi0};
  for (const t of tables) data[t] = got[t];
  sel.setData(data);
  const sources = {};
  for (const t of targets) {
    say(`compiling ${t} to WGSL`);
    const e = await sel.emit(stepSource, t);
    if (!e.ok) throw new ProgramError(`${t}: ${e.message}`);
    sources[t] = {code: e.wgsl, plan: e.plan};
  }
  const t3 = clock();
  sel.setData({});

  const tables32 = {q: Float32Array.from(psi0.values)};
  for (const t of tables) tables32[t] = Float32Array.from(got[t].values);
  const kernels = Object.values(sources).reduce((n, s) => n + s.plan.targets[0].steps.length, 0);
  return {meta, tables: tables32, sources, report: {
    tables, targets, kernels,
    numbers: tables.reduce((n, t) => n + got[t].values.length, 0),
    seconds: {tables: (t2 - t1) / 1000, compile: (t3 - t2) / 1000, total: (t3 - t0) / 1000},
  }};
}

// The named values of a program, each {shape, values: Float64Array}.
async function evaluate(sel, source, names) {
  const w = JSON.parse(await sel.run(source, names.join(', ')));
  if (!w.ok) throw new ProgramError(w.message);
  const out = {};
  for (let i = 0; i < w.results.length; i++) {
    const r = w.results[i];
    if (names.includes(r.name)) out[r.name] = {shape: r.shape, values: await sel.values(i)};
  }
  const lost = names.filter(n => !out[n]);
  if (lost.length) throw new ProgramError(`no value came back for ${lost.join(', ')}`);
  return out;
}
