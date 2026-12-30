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

// As owave.py: fewest grid cells per packet wavelength 2 pi / k0; the in-plane wavenumbers
// the absorbing edges are held to; how much of psi0 may lie outside them without a warning.
export const CELLS = 4.5, BAND = [3.8, 8.4], STRAY = .01;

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

// The Fourier transform of re + i im, in place; the length is a power of two.
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; }
  }
  for (let len = 2; len <= n; len *= 2) {
    const h = len / 2;
    for (let k = 0; k < h; k++) {
      const c = Math.cos(2 * Math.PI * k / len), s = -Math.sin(2 * Math.PI * k / len);
      for (let i = k; i < n; i += len) {
        const a = re[i + h] * c - im[i + h] * s, b = re[i + h] * s + im[i + h] * c;
        re[i + h] = re[i] - a; im[i + h] = im[i] - b; re[i] += a; im[i] += b;
      }
    }
  }
}

// The share of psi0's probability at in-plane wavenumbers outside BAND: outside_band in owave.py.
export function outsideBand(psi0, {nx, ny, nz, Lx, Ly}) {
  const size = n => 2 ** Math.ceil(Math.log2(2 * n)), X = size(nx), Y = size(ny);
  const wave = (i, n, L, cells) => 2 * Math.PI * (i < n / 2 ? i : i - n) / n * (cells + 1) / L;
  const kx = Float64Array.from({length: X}, (_, i) => wave(i, X, Lx, nx)), ky = Float64Array.from({length: Y}, (_, j) => wave(j, Y, Ly, ny));
  const half = nx * ny * nz, column = [new Float64Array(X), new Float64Array(X)];
  let all = 0, out = 0;
  for (let z = 0; z < nz; z++) {
    const rows = [];
    for (let i = 0; i < nx; i++) {
      const re = new Float64Array(Y), im = new Float64Array(Y);
      for (let j = 0; j < ny; j++) { const at = (i * ny + j) * nz + z; re[j] = psi0[at]; im[j] = psi0[half + at]; }
      fft(re, im);
      rows.push([re, im]);
    }
    for (let j = 0; j < Y; j++) {
      const [re, im] = column;
      re.fill(0); im.fill(0);
      for (let i = 0; i < nx; i++) { re[i] = rows[i][0][j]; im[i] = rows[i][1][j]; }
      fft(re, im);
      for (let i = 0; i < X; i++) {
        const p = re[i] ** 2 + im[i] ** 2, k = Math.hypot(kx[i], ky[j]);
        all += p;
        if (k < BAND[0] || k > BAND[1]) out += p;
      }
    }
  }
  return out / all;
}

const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

// -> {meta, tables: {name: Float32Array} with q, sources: {target: {code, plan}}, report}
// report.warnings says what may be wrong with the wave. refuseCoarse: a program that defines
// k0 and has fewer than CELLS cells per wavelength is an error, unless it defines coarse.
export async function compileProgram(source, sel, {say = () => {}, refuseCoarse = false} = {}) {
  const clock = () => performance.now(), t0 = clock();
  const d = await sel.definitions(source);
  if (!d.ok) throw new ProgramError(d.message);
  const defs = d.definitions, defined = new Set(defs.map(x => x.name));
  const missing = ['psi0', ...STEP, ...DRAWN].filter(n => !defined.has(n));
  if (missing.length) throw new ProgramError(`the page needs ${missing.join(', ')}, which the program does not define`);

  // nz decides whether there is a zsum to draw, so the numbers come first
  sel.setData({});
  say('reading the grid');
  const numbers = await evaluate(sel, source, [...DRAWN, ...['film', 'k0'].filter(n => defined.has(n))]);
  const meta = {};
  for (const [n, v] of Object.entries(numbers)) {
    if (v.values.length !== 1) throw new ProgramError(`${n} must be a number, not a tensor of shape [${v.shape}]`);
    meta[n] = v.values[0];
  }
  meta.steps = meta.film ?? 720;
  if (refuseCoarse && meta.k0 && !defined.has('coarse')) for (const [n, L] of [['nx', 'Lx'], ['ny', 'Ly']]) {
    const cells = 2 * Math.PI / Math.abs(meta.k0) * (meta[n] + 1) / meta[L];
    if (cells < CELLS) throw new ProgramError(`${n} = ${meta[n]} is ${cells.toFixed(2)} cells per packet wavelength (k0 = ${meta.k0}, ${L} = ${meta[L]}), ` +
      `and the wave needs ${CELLS}; add the line coarse = 1 to run it anyway`);
  }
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

  const stray = outsideBand(psi0.values, meta), warnings = [];
  if (stray > STRAY) warnings.push(`${(100 * stray).toFixed(1)}% of the first state has in-plane wavenumbers outside ${BAND[0]} to ${BAND[1]}: ` +
    'the absorbing edges may send part of it back');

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
    tables, targets, kernels, warnings,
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
