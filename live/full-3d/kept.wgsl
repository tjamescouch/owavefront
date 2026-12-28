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

@group(0) @binding(0) var<storage, read> k_g0_n9_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n9_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n9_in2 : array<f32>;
@group(0) @binding(3) var<storage, read_write> k_g0_n9_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n9(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix3 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix3 += (rem / 8624u) * 8624u;
    rem = rem % 8624u;
    ix3 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix3 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v4 = k_g0_n9_in0[ix3];
  let v5 = k_g0_n9_in1[gid];
  var v1 : f32;
  { let a = v4; let b = v5; v1 = a * b; }
  var ix7 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    rem = rem % 8624u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v8 = k_g0_n9_in2[ix7];
  var v0 : f32;
  { let a = v1; let b = v8; v0 = s_pow(a, b); }
  k_g0_n9_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n10_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n10_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n10(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1517824u) { return; }
  let i = gid % 1517824u;
  let o = gid / 1517824u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 2u; d++) { acc = acc + k_g0_n10_in0[(o * 2u + d) * 1517824u + i]; }
  k_g0_n10_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n11_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n11_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n11(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 8624u) { return; }
  let i = gid % 8624u;
  let o = gid / 8624u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 176u; d++) { acc = acc + k_g0_n11_in0[(o * 176u + d) * 8624u + i]; }
  k_g0_n11_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n12_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n12_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n12(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 56u) { return; }
  let i = gid % 56u;
  let o = gid / 56u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 154u; d++) { acc = acc + k_g0_n12_in0[(o * 154u + d) * 56u + i]; }
  k_g0_n12_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n13_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n13_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n13(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1u) { return; }
  let i = gid % 1u;
  let o = gid / 1u;
  var acc : f32 = 0.0;
  for (var d : u32 = 0u; d < 56u; d++) { acc = acc + k_g0_n13_in0[(o * 56u + d) * 1u + i]; }
  k_g0_n13_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n14_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n14_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n14_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n14(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 1u) { return; }
  let v1 = k_g0_n14_in0[gid];
  let v2 = k_g0_n14_in1[gid];
  var v0 : f32;
  { let a = v1; let b = v2; v0 = a * b; }
  k_g0_n14_out[gid] = v0;
}

