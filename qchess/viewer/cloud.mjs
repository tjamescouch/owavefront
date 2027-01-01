// Feeds a chess density into viewer/view.mjs. The point cloud, additive light and
// tone map are owavefront's; this file only builds the xsum/ysum tables live.sel
// would have written, from the lattice wave the server solved.
const B = GPUBufferUsage;

function sums(re, im, nx, ny) {
  const rho = new Float32Array(nx * ny);
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const c = i * ny + j;
    rho[c] = re[c] * re[c] + im[c] * im[c];
  }
  const ysum = new Float32Array(nx * ny), column = new Float32Array(nx), xsum = new Float32Array(nx);
  for (let i = 0; i < nx; i++) {
    let row = 0;
    for (let j = 0; j < ny; j++) { row += rho[i * ny + j]; ysum[i * ny + j] = row; }
    column[i] = row;
  }
  let acc = 0;
  for (let i = 0; i < nx; i++) { acc += column[i]; xsum[i] = acc; }
  return {xsum, ysum, inside: acc};
}

export function openCloudRun(device, meta) {
  const usage = B.STORAGE | B.COPY_SRC | B.COPY_DST;
  const xbuf = device.createBuffer({size: 4 * meta.nx, usage});
  const ybuf = device.createBuffer({size: 4 * meta.nx * meta.ny, usage});
  const run = {
    meta: {nx: meta.nx, ny: meta.ny, nz: 1, Lx: meta.Lx, Ly: meta.Ly, Lz: 2, dt: 0.012, sz: 1.5, steps: 1e9},
    kernels: {xsum: {out: xbuf}, ysum: {out: ybuf}},
    step: 0, inside: 1, failed: null,
    encode() {},
    advance() { return Promise.resolve(0); },
    reset() { run.step = 0; run.failed = null; },
    upload(re, im) {
      const {xsum, ysum, inside} = sums(re, im, meta.nx, meta.ny);
      device.queue.writeBuffer(xbuf, 0, xsum);
      device.queue.writeBuffer(ybuf, 0, ysum);
      run.inside = inside > 0 ? 1 : 0;
    },
  };
  return run;
}
