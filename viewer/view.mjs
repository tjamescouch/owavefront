// The point cloud: draws whatever run (from solver.mjs) it is shown, and steps it
// as it draws. index.html shows one run; repl.html shows each program it compiles.
//
//   const view = createView(device, canvas, {hold, onStop, points, capacity, brightness});
//   view.show(run);        // and again with another run, any time
//   view.points = n;       // up to capacity; view.brightness = gain (1 = as made)
export function createView(device, canvas, {hold = null, onStop = null, points: shown = 400000, capacity = shown, brightness = 1, live = true} = {}) {
const N = capacity, STEPS_PER_SECOND = 96;
let count = Math.min(shown, N), gain = brightness;
let run = null, nx, ny, nz, Lx, Ly, Lz, dt, sz, solid, place, placeGroup;

// Each point owns fixed random numbers. Every frame they go through the inverse
// distribution of |psi|^2 -- x, then y given x, then z -- so the cloud is an exact
// sample of the density at all times, and moves without flicker. With a straight tube
// z is free: its Gaussian spreads as sz sqrt(1 + (t / 2 sz^2)^2), or it is solved too.
const placeSource = () => `
struct P { cell: vec3f, width: f32 }
@group(0) @binding(0) var<uniform> p: P;
@group(0) @binding(1) var<storage, read> X: array<f32>;
@group(0) @binding(2) var<storage, read> Y: array<f32>;
@group(0) @binding(3) var<storage, read> R: array<vec4f>;
@group(0) @binding(4) var<storage, read_write> Q: array<vec4f>;
${solid ? '@group(0) @binding(5) var<storage, read> Z: array<f32>;' : ''}
const n = vec3i(${nx}, ${ny}, ${nz});
fn part(t: f32, a: f32, b: f32) -> f32 { return select(.5, clamp((t - a) / (b - a), 0., 1.), b > a); }
${[['X', 'n.x'], ['Y', 'n.y'], ...(solid ? [['Z', 'n.z']] : [])].map(([B, m]) => `
fn find${B}(at: i32, u: f32) -> vec2f {
  var lo = 0; var hi = ${m} - 1; let t = u * ${B}[at + hi];
  while (lo < hi) { let m = (lo + hi) / 2; if (${B}[at + m] < t) { lo = m + 1; } else { hi = m; } }
  var below = 0.; if (lo > 0) { below = ${B}[at + lo - 1]; }
  return vec2f(f32(lo), part(t, below, ${B}[at + lo]));
}`).join('')}
@compute @workgroup_size(256) fn main(@builtin(global_invocation_id) id: vec3u) {
  let i = id.x; if (i >= ${N}u) { return; }
  let u = R[2 * i]; let jit = R[2 * i + 1];
  let x = findX(0, u.x); let y = findY(i32(x.x) * n.y, u.y);
  // a cell-wide jitter turns the blocky density into its linear interpolation
  var g = vec3f(x.x + x.y, y.x + y.y, 0.) + jit.xyz;
  ${solid ? 'let z = findZ((i32(x.x) * n.y + i32(y.x)) * n.z, u.z); g.z += z.x + z.y;' : ''}
  var q = (g - .5 * vec3f(n)) * p.cell;
  ${solid ? '' : 'q.z = u.w * p.width;'}
  Q[i] = vec4f(q, 1.);
}`;
const DRAW = `
struct V { cam: mat4x4f, view: vec2f, px: f32 }
@group(0) @binding(0) var<uniform> v: V;
@group(0) @binding(1) var<storage, read> Q: array<vec4f>;
struct O { @builtin(position) at: vec4f, @location(0) c: vec2f, @location(1) a: f32 }
@vertex fn vs(@builtin(vertex_index) k: u32, @builtin(instance_index) i: u32) -> O {
  var o: O; o.c = vec2f(f32(k & 1u), f32(k >> 1u)) * 2. - 1.;
  o.at = v.cam * Q[i];
  let s = v.px / o.at.w; let d = max(s, 1.5);
  o.at = vec4f(o.at.xy + o.c * d / v.view * o.at.w, o.at.zw);
  o.a = min(1., s * s / 2.25); return o;
}
@fragment fn fs(o: O) -> @location(0) vec4f { return vec4f(o.a * smoothstep(1., .3, length(o.c))); }`;
// Light is summed in floating point, then compressed, so dense regions keep their detail.
const TONE = `
@group(0) @binding(0) var L: texture_2d<f32>;
@group(0) @binding(1) var<uniform> gain: vec4f;
@vertex fn vs(@builtin(vertex_index) k: u32) -> @builtin(position) vec4f {
  return vec4f(vec2f(f32(k & 1u), f32(k >> 1u)) * 4. - 1., 0., 1.);
}
@fragment fn fs(@builtin(position) at: vec4f) -> @location(0) vec4f {
  let b = log(1. + 1.2 * gain.x * textureLoad(L, vec2i(at.xy), 0).r) / log(1. + 1.2 * 14.);
  return vec4f(min(vec3f(1.), b * mix(vec3f(.35, .62, 1.), vec3f(1.05), smoothstep(.35, 1., b))), 1.);
}`;
const B = GPUBufferUsage, group = (pipeline, ...r) => device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
  entries: r.map((b, binding) => ({binding, resource: b instanceof GPUBuffer ? {buffer: b} : b}))});
const shader = code => device.createShaderModule({code});
const ctx = canvas.getContext('webgpu'), format = navigator.gpu.getPreferredCanvasFormat();
ctx.configure({device, format, alphaMode: 'opaque'});
const random = device.createBuffer({size: 32 * N, usage: B.STORAGE | B.COPY_DST}), r = new Float32Array(8 * N);
for (let i = 0; i < r.length; i += 8) {
  for (let k = 0; k < 3; k++) { r[i + k] = Math.random(); r[i + 4 + k] = Math.random() - .5; }
  r[i + 3] = Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
}
device.queue.writeBuffer(random, 0, r);
const points = device.createBuffer({size: 16 * N, usage: B.STORAGE});
const pu = device.createBuffer({size: 16, usage: B.UNIFORM | B.COPY_DST});
const vu = device.createBuffer({size: 80, usage: B.UNIFORM | B.COPY_DST});
const tu = device.createBuffer({size: 16, usage: B.UNIFORM | B.COPY_DST});
const add = {srcFactor: 'one', dstFactor: 'one'}, dm = shader(DRAW), tm = shader(TONE);
const draw = device.createRenderPipeline({layout: 'auto', vertex: {module: dm}, primitive: {topology: 'triangle-strip'},
  fragment: {module: dm, targets: [{format: 'rgba16float', blend: {color: add, alpha: add}}]}});
const drawGroup = group(draw, vu, points);
const tone = device.createRenderPipeline({layout: 'auto', vertex: {module: tm}, fragment: {module: tm, targets: [{format}]}});

// Looking along the tube, turned about the vertical: the dark and bright sheets
// behind the tube lie along x and z, so this turn keeps them edge-on.
let yaw = .5, pitch = .1, zoom = 1, held = null, light, toneGroup;
canvas.onpointerdown = e => { held = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); };
canvas.onpointerup = canvas.onpointercancel = () => held = null;
canvas.onpointermove = e => {
  if (!held) return;
  yaw += (e.clientX - held[0]) * .006; pitch += (e.clientY - held[1]) * .006;
  pitch = Math.max(-1.57, Math.min(1.57, pitch)); held = [e.clientX, e.clientY];
};
// Scroll or pinch to move closer or further; a wheel's lines and pages count as pixels.
canvas.addEventListener('wheel', e => {
  e.preventDefault();
  const px = e.deltaY * [1, 16, innerHeight][e.deltaMode] * (e.ctrlKey ? 5 : 1);
  zoom = Math.max(.25, Math.min(2.5, zoom * Math.exp(Math.max(-200, Math.min(200, px)) * .0015)));
}, {passive: false});
function camera(w, h) {
  const asp = w / h, f = 2.4, D = 32 * zoom * Math.max(1, 1.5 / asp), near = 1, far = 200;
  const c = Math.cos(yaw), s = Math.sin(yaw), C = Math.cos(pitch), S = Math.sin(pitch);
  const V = [[c, 0, s], [S * s, C, -S * c], [-C * s, S, C * c]], A = far / (near - far), M = [];
  for (let k = 0; k < 3; k++) M.push(f / asp * V[0][k], f * V[1][k], A * V[2][k], -V[2][k]);
  M.push(0, 0, -A * D + near * A, D, w, h, h * f / 2 * .045, 0);
  device.queue.writeBuffer(vu, 0, new Float32Array(M));
}

let owed = 0, last = null, waiting = 0, stopped = false;
function stop(why) {
  if (stopped) return;
  stopped = true;
  console.error(why); onStop?.(why);
}
function frame(now) {
  requestAnimationFrame(frame);
  if (stopped || !run) return;
  if (live) {
    if (last !== null) owed += Math.min(.1, (now - last) / 1000) * STEPS_PER_SECOND;
    last = now;
    if (waiting > 2) { owed = Math.min(owed, 8); return; } // the GPU is behind: slow down, not pile up
    let n = Math.min(Math.floor(owed), 8);
    if (hold === null) n = Math.min(n, run.meta.steps - run.step);
    owed -= n;
    if (hold !== null) n = Math.min(8, +hold - run.step);
    else if (run.step >= run.meta.steps && !waiting) { run.reset(); owed = 0; }   // once every step has been judged
    if (n > 0) {
      waiting++;
      const was = run;                                     // a run replaced meanwhile is not this one's business
      was.advance(n).then(() => {
        if (was !== run) return;
        waiting--;
        if (!run.failed) return;
        const {step, off} = run.failed;
        stop(`stopped at step ${step}: inside + absorbed is ${off < Infinity ? 'off 1 by ' + off.toExponential(2) : 'not a number'}`);
      }, e => { if (was === run) stop(`stopped: the ledger could not be read (${e.message})`); });
    }
  }

  const w = Math.max(1, Math.round(canvas.clientWidth * devicePixelRatio)), h = Math.max(1, Math.round(canvas.clientHeight * devicePixelRatio));
  if (!light || canvas.width !== w || canvas.height !== h) {
    canvas.width = w; canvas.height = h; light?.destroy();
    light = device.createTexture({size: [w, h], format: 'rgba16float', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING});
    toneGroup = group(tone, light.createView(), tu);
  }
  const width = sz * Math.sqrt(1 + (run.step * dt / (2 * sz * sz)) ** 2);
  device.queue.writeBuffer(pu, 0, new Float32Array([Lx / (nx + 1), Ly / (ny + 1), Lz / (nz + 1), width]));
  camera(w, h);
  device.queue.writeBuffer(tu, 0, new Float32Array([gain, 0, 0, 0]));
  const enc = device.createCommandEncoder();
  run.encode(enc, 'xsum', 'ysum', ...(solid ? ['zsum'] : []));
  let pass = enc.beginComputePass();
  pass.setPipeline(place); pass.setBindGroup(0, placeGroup); pass.dispatchWorkgroups(Math.ceil(count / 256)); pass.end();
  const target = view => ({colorAttachments: [{view, loadOp: 'clear', storeOp: 'store', clearValue: [0, 0, 0, 1]}]});
  pass = enc.beginRenderPass(target(light.createView()));
  pass.setPipeline(draw); pass.setBindGroup(0, drawGroup);
  const left = run.step === 0 ? 1 : run.inside;          // fewer points as the wave leaves
  pass.draw(4, Math.round(count * Math.max(0, Math.min(1, left)))); pass.end();
  pass = enc.beginRenderPass(target(ctx.getCurrentTexture().createView()));
  pass.setPipeline(tone); pass.setBindGroup(0, toneGroup); pass.draw(3); pass.end();
  device.queue.submit([enc.finish()]);
}
requestAnimationFrame(frame);

function show(next) {
  run = next;
  ({nx, ny, nz, Lx, Ly, Lz, dt, sz} = run.meta);
  solid = nz > 1;
  place = device.createComputePipeline({layout: 'auto', compute: {module: shader(placeSource())}});
  placeGroup = group(place, pu, run.kernels.xsum.out, run.kernels.ysum.out, random, points, ...(solid ? [run.kernels.zsum.out] : []));
  owed = 0; last = null; waiting = 0; stopped = false;
}
function project(x, y, z, cssW, cssH) {
  const asp = cssW / cssH, f = 2.4, D = 32 * zoom * Math.max(1, 1.5 / asp), near = 1, far = 200;
  const c = Math.cos(yaw), s = Math.sin(yaw), C = Math.cos(pitch), S = Math.sin(pitch);
  const V = [[c, 0, s], [S * s, C, -S * c], [-C * s, S, C * c]], A = far / (near - far);
  const cx = f / asp * (V[0][0] * x + V[0][1] * y + V[0][2] * z);
  const cy = f * (V[1][0] * x + V[1][1] * y + V[1][2] * z);
  const cz = A * (V[2][0] * x + V[2][1] * y + V[2][2] * z) + (-A * D + near * A);
  const cw = -(V[2][0] * x + V[2][1] * y + V[2][2] * z) + D;
  return [(cx / cw + 1) * cssW / 2, (1 - cy / cw) * cssH / 2];
}
return {show, get run() { return run; }, get stopped() { return stopped; },
  get points() { return count; }, set points(n) { count = Math.max(1, Math.min(N, Math.round(n))); },
  get brightness() { return gain; }, set brightness(g) { gain = g; }, get zoom() { return zoom; },
  set zoom(z) { zoom = Math.max(.25, Math.min(2.5, z)); },
  get yaw() { return yaw; }, set yaw(v) { yaw = v; },
  get pitch() { return pitch; }, set pitch(v) { pitch = Math.max(-1.57, Math.min(1.57, v)); },
  project};
}
