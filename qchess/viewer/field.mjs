// The lattice field, drawn with owavefront's wave look: golf's density glow and
// wavefronts (examples/golf/field.mjs) and the viewer's blue-to-white tone
// (viewer/view.mjs). Chess glyphs are not drawn here.
const SOURCE = ({nx, ny, Lx, Ly}) => `
struct U { mid: vec2f, right: vec2f, down: vec2f, light: f32, turn: f32, stripes: f32 }
@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> q: array<f32>;
@group(0) @binding(2) var<storage, read> wall: array<f32>;
const n = vec2i(${nx}, ${ny});
@vertex fn vs(@builtin(vertex_index) k: u32) -> @builtin(position) vec4f {
  return vec4f(vec2f(f32(k & 1u), f32(k >> 1u)) * 4. - 1., 0., 1.);
}
fn at(i: vec2i) -> i32 { let c = clamp(i, vec2i(0), n - 1); return c.x * n.y + c.y; }
fn psi(i: vec2i) -> vec2f { let c = at(i); return vec2f(q[c], q[c + n.x * n.y]); }
fn cubic(t: f32) -> vec4f {
  let a = t * t; let b = a * t;
  return .5 * vec4f(-b + 2. * a - t, 3. * b - 5. * a + 2., -3. * b + 4. * a + t, b - a);
}
@fragment fn fs(@builtin(position) p: vec4f) -> @location(0) vec4f {
  let w = u.mid + p.x * u.right + p.y * u.down;
  let g = (w / vec2f(${Lx}, ${Ly}) + .5) * vec2f(n + 1) - 1.;
  let i = vec2i(floor(g)); let t = g - floor(g);
  let a = cubic(t.x); let b = cubic(t.y);
  var z = vec2f(0.); var d = 0.; var solid = 0.;
  for (var r = 0; r < 4; r++) { for (var s = 0; s < 4; s++) {
    let c = i + vec2i(r - 1, s - 1); let v = psi(c);
    z += a[r] * b[s] * v; solid += a[r] * b[s] * wall[at(c)];
    if (r > 0 && r < 3 && s > 0 && s < 3) {
      d += dot(v, v) * select(1. - t.x, t.x, r == 2) * select(1. - t.y, t.y, s == 2);
    }
  } }
  let glow = log(1. + 180. * d * u.light) / log(1. + 180. * .22);
  let crest = .5 + .5 * (z.x * cos(u.turn) - z.y * sin(u.turn)) / max(length(z), 1e-9);
  let hue = mix(vec3f(.08, .42, .95), vec3f(.75, .97, 1.), smoothstep(.35, 1., glow));
  var c = vec3f(.010, .016, .022);
  // faint square lattice, still the field's own light
  let sq = vec2f(floor((w + 4.) ));
  let on = step(0., w.x + 4.) * step(w.x, 4.) * step(0., w.y + 4.) * step(w.y, 4.);
  let dark = (i32(sq.x) + i32(sq.y)) % 2 == 0;
  c = mix(c, select(vec3f(.018, .028, .038), vec3f(.012, .020, .028), dark), on * .85);
  let wave = glow * mix(vec3f(.03, .20, .50), 1.15 * hue, mix(.4, crest * crest, u.stripes));
  c += wave;
  let edge = smoothstep(.25, .5, solid);
  let face = mix(vec3f(.42, .47, .55), vec3f(.105, .12, .15), smoothstep(.5, .98, solid));
  return vec4f(mix(c, face + .6 * wave, edge), 1.);
}`;

export async function openDevice() {
  const adapter = await navigator.gpu?.requestAdapter({powerPreference: 'high-performance'});
  return adapter ? adapter.requestDevice() : null;
}

export function createField(device, canvas, meta) {
  const ctx = canvas.getContext('webgpu'), format = navigator.gpu.getPreferredCanvasFormat();
  ctx.configure({device, format, alphaMode: 'opaque'});
  const module = device.createShaderModule({code: SOURCE(meta)});
  const pipeline = device.createRenderPipeline({layout: 'auto', vertex: {module}, fragment: {module, targets: [{format}]}});
  const uniform = device.createBuffer({size: 48, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST});
  const n = meta.nx * meta.ny;
  const q = device.createBuffer({size: 8 * n, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
  const wall = device.createBuffer({size: 4 * n, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
  const group = device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
    entries: [uniform, q, wall].map((buffer, binding) => ({binding, resource: {buffer}}))});
  return {
    upload(re, im, walls) {
      const packed = new Float32Array(2 * n);
      packed.set(re, 0); packed.set(im, n);
      device.queue.writeBuffer(q, 0, packed);
      if (walls) device.queue.writeBuffer(wall, 0, walls);
    },
    draw(view, light, turn, stripes) {
      device.queue.writeBuffer(uniform, 0, new Float32Array([...view.mid, ...view.right, ...view.down, light, turn, stripes, 0, 0, 0]));
      const enc = device.createCommandEncoder();
      const pass = enc.beginRenderPass({colorAttachments: [{view: ctx.getCurrentTexture().createView(),
        loadOp: 'clear', storeOp: 'store', clearValue: [0, 0, 0, 1]}]});
      pass.setPipeline(pipeline); pass.setBindGroup(0, group); pass.draw(3); pass.end();
      device.queue.submit([enc.finish()]);
    }
  };
}
