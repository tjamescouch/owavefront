// Runs the WGSL that sel2metal compiled from sel/schrodinger.sel. Everything about
// the physics is in those kernels; this file binds their buffers, counts steps and
// keeps the ledger.

// How far inside + absorbed may move from 1 before a run stops. The live pages stop at
// it and check.html fails at it: this is the only copy of the number.
export const DRIFT = 2e-4;

// The ledger is judged on the GPU, between one step and the next, because the page
// hears about a step only some frames after it ran. JUDGE compares inside + absorbed
// with 1; once it has failed, COMMIT no longer copies next into q, so the state stays
// at the step that drifted, however many steps were already on their way. What the
// edges have taken is summed in whole units of 2^-29, so the sum itself never rounds.
const JUDGE = `
@group(0) @binding(0) var<storage, read> inside: array<u32>;
@group(0) @binding(1) var<storage, read> kept: array<u32>;
@group(0) @binding(2) var<storage, read_write> ledger: array<i32>;   // taken, failed
@group(0) @binding(3) var<storage, read_write> note: array<f32>;     // inside, kept, off, failed
fn finite(b: u32) -> bool { return (b & 0x7f800000u) != 0x7f800000u; }
@compute @workgroup_size(1) fn main() {
  let a = bitcast<f32>(inside[0]); let b = bitcast<f32>(kept[0]);
  let off = abs((a - 1.) + f32(ledger[0]) / 536870912.);
  if (!finite(inside[0]) || !finite(kept[0]) || off > ${DRIFT}) { ledger[1] = 1; }
  if (ledger[1] == 0) { ledger[0] += i32(clamp(a - b, -1., 1.) * 536870912.); }
  note[0] = a; note[1] = b; note[2] = off; note[3] = f32(ledger[1]);
}`;
const ROW = 65535 * 256;                               // the most one row of workgroups covers
const COMMIT = `
@group(0) @binding(0) var<storage, read> next: array<f32>;
@group(0) @binding(1) var<storage, read_write> q: array<f32>;
@group(0) @binding(2) var<storage, read> ledger: array<i32>;
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x + ${ROW}u * id.y;
  if (ledger[1] == 0 && i < arrayLength(&q)) { q[i] = next[i]; }
}`;

export async function openDevice() {
  const adapter = await navigator.gpu?.requestAdapter({powerPreference: 'high-performance'});
  return adapter ? adapter.requestDevice() : null;
}

export async function openRun(device, base) {
  const get = async f => { const r = await fetch(`${base}/${f}`); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r; };
  const meta = await (await get('meta.json')).json();
  const bin = await (await get('tables.bin')).arrayBuffer();
  const tables = {};                                   // the tables SEL made, and the state q
  for (const [name, [at, n]] of Object.entries(meta.tables)) tables[name] = new Float32Array(bin, at, n);
  for (const n of ['nx', 'ny', 'nz']) tables[n] = new Float32Array([meta[n]]);
  const sources = {};
  await Promise.all(meta.targets.map(async name => {
    const [code, plan] = await Promise.all([get(name + '.wgsl').then(r => r.text()), get(name + '.json').then(r => r.json())]);
    sources[name] = {code, plan};
  }));
  return buildRun(device, meta, tables, sources);
}

// The same run from what a page has in hand: meta (nx ny nz Lx Ly Lz dt sz steps),
// tables {name: Float32Array} holding every input the kernels read and the first
// state q, and sources {target: {code: WGSL, plan}} as sel2metal emits them.
export async function buildRun(device, meta, tables, sources) {
  const S = GPUBufferUsage, usage = S.STORAGE | S.COPY_SRC | S.COPY_DST, made = [];
  const buffer = (numel, values) => {
    const b = device.createBuffer({size: Math.max(4, 4 * numel), usage});
    if (values) device.queue.writeBuffer(b, 0, values);
    made.push(b);
    return b;
  };
  const input = {};
  for (const [name, v] of Object.entries(tables)) input[name] = buffer(v.length, v);
  const start = buffer(tables.q.length, tables.q);

  const kernels = {};
  await Promise.all(Object.entries(sources).map(async ([name, {code, plan}]) => {
    const module = device.createShaderModule({code}), [t] = plan.targets;
    const bufs = t.buffers.map(b => {
      if (b.input && !input[b.input]) throw new Error(`${name} reads ${b.input}, which the page does not have`);
      return b.input ? input[b.input] : buffer(b.numel, b.values && new Float32Array(b.values));
    });
    const steps = await Promise.all(t.steps.map(async s => {
      const pipeline = await device.createComputePipelineAsync({layout: 'auto', compute: {module, entryPoint: s.kernel}});
      const group = device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
        entries: s.buffers.map((b, binding) => ({binding, resource: {buffer: bufs[b]}}))});
      return {pipeline, group, groups: s.groups};
    }));
    kernels[name] = {steps, out: bufs[t.outputs[0].buffer]};
  }));

  const nq = 4 * tables.q.length;
  const encode = (enc, ...names) => {
    const pass = enc.beginComputePass();
    for (const n of names) for (const s of (kernels[n] ?? guard[n]).steps) {
      pass.setPipeline(s.pipeline); pass.setBindGroup(0, s.group); pass.dispatchWorkgroups(...s.groups);
    }
    pass.end();
  };

  const own = async (code, groups, ...bufs) => {
    const pipeline = await device.createComputePipelineAsync({layout: 'auto', compute: {module: device.createShaderModule({code}), entryPoint: 'main'}});
    return {steps: [{pipeline, groups, group: device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
      entries: bufs.map((b, binding) => ({binding, resource: {buffer: b}}))})}]};
  };
  const n32 = tables.q.length, ledger = buffer(2), note = buffer(4);
  const guard = {judge: await own(JUDGE, [1], kernels.inside.out, kernels.kept.out, ledger, note),
    commit: await own(COMMIT, [Math.min(65535, Math.ceil(n32 / 256)), Math.ceil(n32 / ROW)], kernels.next.out, input.q, ledger)};

  const MAX = 64, SIZE = 16 * (MAX + 1), book = buffer(SIZE / 4), idle = [];   // four numbers a step, and the last inside
  const run = {meta, input, kernels, encode, step: 0, inside: 1, absorbed: 0, worst: 0,
    failed: null,                                      // {step, off}: the first step that drifted
    destroy() { run.era = (run.era ?? 0) + 1; for (const b of [...made, ...idle]) b.destroy(); },
    reset() {
      const enc = device.createCommandEncoder();
      enc.copyBufferToBuffer(start, 0, input.q, 0, nq);
      enc.clearBuffer(ledger);
      device.queue.submit([enc.finish()]);
      run.step = 0; run.failed = null;
      run.era = (run.era ?? 0) + 1;
    },
    // n time steps. The ledger is written at every one, and resolves to its worst error.
    // After a step that drifts by more than DRIFT the state stands still: run.failed
    // names that step, and only reset() starts again. run.step counts the steps asked for.
    advance(n) {
      if (n > MAX) throw new Error(`at most ${MAX} steps at a time`);
      const first = run.step, era = run.era;
      run.step += n;
      if (run.failed) return Promise.resolve(run.worst);
      const enc = device.createCommandEncoder();
      for (let i = 0; i < n; i++) {
        encode(enc, 'inside', 'kept', 'judge', 'next', 'commit');
        enc.copyBufferToBuffer(note, 0, book, 16 * i, 16);
      }
      encode(enc, 'inside');                           // and where the last step ended
      enc.copyBufferToBuffer(kernels.inside.out, 0, book, 16 * n, 4);
      const back = idle.pop() ?? device.createBuffer({size: SIZE, usage: S.MAP_READ | S.COPY_DST});
      enc.copyBufferToBuffer(book, 0, back, 0, 16 * n + 16);
      device.queue.submit([enc.finish()]);
      return back.mapAsync(GPUMapMode.READ).then(() => {
        const v = new Float32Array(back.getMappedRange(0, 16 * n + 16)).slice();
        back.unmap(); idle.push(back);
        if (era !== run.era) return 0;                 // a batch from before a restart
        if (first === 0) run.absorbed = run.worst = 0;
        if (run.failed) return run.worst;              // it stood still all through this one
        let bad = 0;
        const see = (step, inside, kept, off, failed) => {
          if (!Number.isFinite(inside + kept)) { off = Infinity; failed = true; }
          bad = Math.max(bad, off);
          run.inside = inside;
          if (failed) run.failed = {step, off};
          else run.absorbed += inside - kept;
        };
        for (let i = 0; i < n && !run.failed; i++) see(first + i, v[4 * i], v[4 * i + 1], v[4 * i + 2], v[4 * i + 3] > 0);
        if (!run.failed) {
          const last = v[4 * n], off = Math.abs(last - 1 + run.absorbed);
          see(first + n, last, last, off, !(off <= DRIFT));
        }
        run.worst = Math.max(run.worst, bad);
        return bad;
      });
    },
    async read(buf) {
      const back = device.createBuffer({size: buf.size, usage: S.MAP_READ | S.COPY_DST}), enc = device.createCommandEncoder();
      enc.copyBufferToBuffer(buf, 0, back, 0, buf.size); device.queue.submit([enc.finish()]);
      await back.mapAsync(GPUMapMode.READ);
      const v = new Float32Array(back.getMappedRange()).slice(); back.destroy(); return v;
    }};
  run.reset();
  return run;
}
