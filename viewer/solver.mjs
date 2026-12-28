// Runs the WGSL that sel2metal compiled from sel/schrodinger.sel. Everything about
// the physics is in those kernels; this file binds their buffers and counts steps.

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
    for (const n of names) for (const s of kernels[n].steps) {
      pass.setPipeline(s.pipeline); pass.setBindGroup(0, s.group); pass.dispatchWorkgroups(...s.groups);
    }
    pass.end();
  };

  const MAX = 64, book = buffer(2 * MAX), idle = [];   // two numbers a step
  const run = {meta, input, kernels, encode, step: 0, inside: 1, absorbed: 0, worst: 0,
    destroy() { run.era = (run.era ?? 0) + 1; for (const b of [...made, ...idle]) b.destroy(); },
    reset() {
      const enc = device.createCommandEncoder();
      enc.copyBufferToBuffer(start, 0, input.q, 0, nq);
      device.queue.submit([enc.finish()]);
      run.step = 0;
      run.era = (run.era ?? 0) + 1;
    },
    // n time steps. The ledger is written at every one, and resolves to its worst error.
    advance(n) {
      if (n > MAX) throw new Error(`at most ${MAX} steps at a time`);
      const enc = device.createCommandEncoder(), first = run.step, era = run.era;
      for (let i = 0; i < n; i++) {
        encode(enc, 'inside', 'kept', 'next');
        enc.copyBufferToBuffer(kernels.inside.out, 0, book, 8 * i, 4);
        enc.copyBufferToBuffer(kernels.kept.out, 0, book, 8 * i + 4, 4);
        enc.copyBufferToBuffer(kernels.next.out, 0, input.q, 0, nq);
      }
      const back = idle.pop() ?? device.createBuffer({size: 8 * MAX, usage: S.MAP_READ | S.COPY_DST});
      enc.copyBufferToBuffer(book, 0, back, 0, 8 * n);
      device.queue.submit([enc.finish()]);
      run.step += n;
      return back.mapAsync(GPUMapMode.READ).then(() => {
        const v = new Float32Array(back.getMappedRange(0, 8 * n)).slice();
        back.unmap(); idle.push(back);
        if (era !== run.era) return 0;                 // a batch from before a restart
        if (first === 0) run.absorbed = run.worst = 0;
        let bad = 0;
        for (let i = 0; i < n; i++) {
          const off = Math.abs(v[2 * i] + run.absorbed - 1);
          bad = Math.max(bad, Number.isNaN(off) ? Infinity : off);
          run.absorbed += v[2 * i] - v[2 * i + 1];
          run.inside = v[2 * i];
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
