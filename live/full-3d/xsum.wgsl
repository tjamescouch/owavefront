// sel2metal: WGSL compute kernels, float32 (webgpu-f32)
fn s_finite(a : f32) -> bool { return abs(a) <= 3.4028234e38; }
fn s_max(a : f32, b : f32) -> f32 { return select(b, a, a >= b); }
fn s_min(a : f32, b : f32) -> f32 { return select(b, a, a <= b); }
fn s_mod(a : f32, b : f32) -> f32 { return a - b * floor(a / b); }
fn s_erf(a : f32) -> f32 {
  let sg = select(-1.0, 1.0, a >= 0.0);
  let x = abs(a);
  if (x >= 4.0) { return sg; }
  let t = 1.0 / (1.0 + 0.3275911 * x);
  let poly = (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t;
  return sg * (1.0 - poly * exp(-x * x));
}
fn s_sigmoid(a : f32) -> f32 {
  if (a >= 0.0) { return 1.0 / (1.0 + exp(-a)); }
  let e = exp(a);
  return e / (1.0 + e);
}
fn s_log1p(a : f32) -> f32 {
  if (abs(a) < 0.05) {
    return a * (1.0 + a * (-0.5 + a * (0.33333334 + a * (-0.25 + a * (0.2 - a * 0.16666667)))));
  }
  return log(1.0 + a);
}
fn s_expm1(a : f32) -> f32 {
  if (abs(a) < 0.05) {
    return a * (1.0 + a * (0.5 + a * (0.16666667 + a * (0.041666668 + a * 0.008333334))));
  }
  return exp(a) - 1.0;
}
fn s_softplus(a : f32) -> f32 { return max(a, 0.0) + s_log1p(exp(-abs(a))); }
fn s_pow(a : f32, b : f32) -> f32 {
  if (b == 2.0) { return a * a; }
  if (b == 1.0) { return a; }
  if (b == 0.0) { return 1.0; }
  if (a < 0.0 && floor(b) == b) {
    let p = pow(-a, b);
    if (floor(b * 0.5) * 2.0 != b) { return -p; }
    return p;
  }
  return pow(a, b);
}

@group(0) @binding(0) var<storage, read> k_g0_n2_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n2_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n2(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1517824u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let s = t % 1u;
  let o = t / 1u;
  k_g0_n2_out[gid] = k_g0_n2_in0[(o * 2u + 0u + s) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n8_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n8_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n8(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1517824u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let s = t % 1u;
  let o = t / 1u;
  k_g0_n8_out[gid] = k_g0_n8_in0[(o * 2u + 1u + s) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n14_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n14_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n14_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n14_in3 : array<f32>;
@group(0) @binding(4) var<storage, read_write> k_g0_n14_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n14(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1517824u) { return; }
  let v2 = k_g0_n14_in0[gid];
  var ix4 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 8624u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v5 = k_g0_n14_in1[ix4];
  var v1 : f32;
  { let a = v2; let b = v5; v1 = s_pow(a, b); }
  let v7 = k_g0_n14_in2[gid];
  var ix9 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 8624u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v10 = k_g0_n14_in3[ix9];
  var v6 : f32;
  { let a = v7; let b = v10; v6 = s_pow(a, b); }
  var v0 : f32;
  { let a = v1; let b = v6; v0 = a + b; }
  k_g0_n14_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n15_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n15_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n15(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 27104u) { return; }
  let i = gid % 1u;
  let o = gid / 1u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 56u; d++) { acc = acc + k_g0_n15_in0[(o * 56u + d) * 1u + i]; }
  k_g0_n15_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n16_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n16_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n16(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 176u) { return; }
  let i = gid % 1u;
  let o = gid / 1u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 154u; d++) { acc = acc + k_g0_n16_in0[(o * 154u + d) * 1u + i]; }
  k_g0_n16_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n23_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n23_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n23_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n23(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 30976u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix2 += (rem / 176u) * 1u;
    rem = rem % 176u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n23_in0[ix2];
  var ix5 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 176u;
    ix5 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v6 = k_g0_n23_in1[ix5];
  var v0 : f32;
  { let a = v3; let b = v6; v0 = select(0.0, 1.0, a <= b); }
  k_g0_n23_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n25_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n25_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n25_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n25(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 176u) { return; }
  let r = gid / 176u;
  let c = gid % 176u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 176u; k++) { acc += k_g0_n25_in0[r * 176u + k] * k_g0_n25_in1[k * 176u + c]; }
  k_g0_n25_out[gid] = acc;
}

