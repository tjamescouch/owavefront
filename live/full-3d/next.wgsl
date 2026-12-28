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

@group(0) @binding(0) var<storage, read> k_g0_n4_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n4_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n4_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n4(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix2 += (rem / 8624u) * 8624u;
    rem = rem % 8624u;
    ix2 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix2 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n4_in0[ix2];
  let v4 = k_g0_n4_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a * b; }
  k_g0_n4_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n27_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n27_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n27_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n27(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n27_in0[ix2];
  let v4 = k_g0_n27_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n27_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n28_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n28_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n28_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n28(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n28_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n28_out[gid] = k_g0_n28_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n33_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n33_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n33_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n33_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n33_in4 : array<f32>;
@group(0) @binding(5) var<storage, read> k_g0_n33_in5 : array<f32>;
@group(0) @binding(6) var<storage, read> k_g0_n33_in6 : array<f32>;
@group(0) @binding(7) var<storage, read_write> k_g0_n33_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n33(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix3 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix3 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix3 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v4 = k_g0_n33_in0[ix3];
  let v5 = k_g0_n33_in1[gid];
  var v1 : f32;
  { let a = v4; let b = v5; v1 = a * b; }
  var ix8 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix8 += (rem / 1517824u) * 27104u;
    rem = rem % 1517824u;
    ix8 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix8 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix10 : u32 = 0u;
  {
    var rem : u32 = ix8;
    ix10 += (rem / 27104u) * 1u;
    rem = rem % 27104u;
    ix10 += (rem / 154u) * 308u;
    rem = rem % 154u;
    ix10 += (rem / 1u) * 2u;
    rem = rem % 1u;
  }
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix10;
    rem = rem % 308u;
    rem = rem % 2u;
    ix13 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  var ix16 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v17 = k_g0_n33_in2[ix16];
  var ix20 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v21 = k_g0_n33_in3[ix20];
  let v22 = k_g0_n33_in4[ix13];
  var v18 : f32;
  { let a = v21; let b = v22; v18 = a * b; }
  var v14 : f32;
  { let a = v17; let b = v18; v14 = a - b; }
  var ix24 : u32 = 0u;
  {
    var rem : u32 = ix10;
    ix24 += (rem / 308u) * 154u;
    rem = rem % 308u;
    ix24 += (rem / 2u) * 1u;
    rem = rem % 2u;
    rem = rem % 1u;
  }
  let v25 = k_g0_n33_in5[ix24];
  var v11 : f32;
  { let a = v14; let b = v25; v11 = a * b; }
  let v26 = k_g0_n33_in6[gid];
  var v6 : f32;
  { let a = v11; let b = v26; v6 = a * b; }
  var v0 : f32;
  { let a = v1; let b = v6; v0 = a + b; }
  k_g0_n33_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n44_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n44_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n44(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 17248u) * 8624u;
    rem = rem % 17248u;
    ix1 += (rem / 8624u) * 1517824u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n44_in0[ix1];
  k_g0_n44_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n46_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n46_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n46_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n46(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 17248u;
  let c = gid % 17248u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 176u; k++) { acc += k_g0_n46_in0[r * 176u + k] * k_g0_n46_in1[k * 17248u + c]; }
  k_g0_n46_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n59_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n59_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n59_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n59(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n59_in0[ix2];
  let v4 = k_g0_n59_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n59_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n60_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n60_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n60_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n60(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n60_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n60_out[gid] = k_g0_n60_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n61_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n61_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n61(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 17248u) * 8624u;
    rem = rem % 17248u;
    ix1 += (rem / 8624u) * 1517824u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n61_in0[ix1];
  k_g0_n61_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n63_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n63_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n63_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n63(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 17248u;
  let c = gid % 17248u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 176u; k++) { acc += k_g0_n63_in0[r * 176u + k] * k_g0_n63_in1[k * 17248u + c]; }
  k_g0_n63_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n69_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n69_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n69_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n69_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n69_in4 : array<f32>;
@group(0) @binding(5) var<storage, read_write> k_g0_n69_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n69(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 1517824u) * 8624u;
    rem = rem % 1517824u;
    ix1 += (rem / 8624u) * 17248u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n69_in0[ix1];
  var ix6 : u32 = 0u;
  {
    var rem : u32 = ix1;
    rem = rem % 17248u;
    ix6 += (rem / 8624u) * 1u;
    rem = rem % 8624u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix9 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v10 = k_g0_n69_in1[ix9];
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v14 = k_g0_n69_in2[ix13];
  let v15 = k_g0_n69_in3[ix6];
  var v11 : f32;
  { let a = v14; let b = v15; v11 = a * b; }
  var v7 : f32;
  { let a = v10; let b = v11; v7 = a - b; }
  let v16 = k_g0_n69_in4[ix1];
  var v4 : f32;
  { let a = v7; let b = v16; v4 = a * b; }
  var v2 : f32;
  { let a = v3; let b = v4; v2 = a + b; }
  k_g0_n69_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n90_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n90_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n90_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n90(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n90_in0[ix2];
  let v4 = k_g0_n90_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n90_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n91_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n91_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n91_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n91(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n91_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n91_out[gid] = k_g0_n91_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n96_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n96_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n96_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n96_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n96_in4 : array<f32>;
@group(0) @binding(5) var<storage, read> k_g0_n96_in5 : array<f32>;
@group(0) @binding(6) var<storage, read> k_g0_n96_in6 : array<f32>;
@group(0) @binding(7) var<storage, read_write> k_g0_n96_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n96(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix3 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix3 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix3 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v4 = k_g0_n96_in0[ix3];
  let v5 = k_g0_n96_in1[gid];
  var v1 : f32;
  { let a = v4; let b = v5; v1 = a * b; }
  var ix8 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix8 += (rem / 1517824u) * 27104u;
    rem = rem % 1517824u;
    ix8 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix8 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix10 : u32 = 0u;
  {
    var rem : u32 = ix8;
    ix10 += (rem / 27104u) * 1u;
    rem = rem % 27104u;
    ix10 += (rem / 154u) * 308u;
    rem = rem % 154u;
    ix10 += (rem / 1u) * 2u;
    rem = rem % 1u;
  }
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix10;
    rem = rem % 308u;
    rem = rem % 2u;
    ix13 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  var ix16 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v17 = k_g0_n96_in2[ix16];
  var ix20 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v21 = k_g0_n96_in3[ix20];
  let v22 = k_g0_n96_in4[ix13];
  var v18 : f32;
  { let a = v21; let b = v22; v18 = a * b; }
  var v14 : f32;
  { let a = v17; let b = v18; v14 = a - b; }
  var ix24 : u32 = 0u;
  {
    var rem : u32 = ix10;
    ix24 += (rem / 308u) * 154u;
    rem = rem % 308u;
    ix24 += (rem / 2u) * 1u;
    rem = rem % 2u;
    rem = rem % 1u;
  }
  let v25 = k_g0_n96_in5[ix24];
  var v11 : f32;
  { let a = v14; let b = v25; v11 = a * b; }
  let v26 = k_g0_n96_in6[gid];
  var v6 : f32;
  { let a = v11; let b = v26; v6 = a * b; }
  var v0 : f32;
  { let a = v1; let b = v6; v0 = a + b; }
  k_g0_n96_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n98_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n98_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n98(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 19712u) * 56u;
    rem = rem % 19712u;
    ix1 += (rem / 9856u) * 1517824u;
    rem = rem % 9856u;
    ix1 += (rem / 56u) * 8624u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n98_in0[ix1];
  k_g0_n98_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n100_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n100_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n100_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n100(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 19712u;
  let c = gid % 19712u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 154u; k++) { acc += k_g0_n100_in0[r * 154u + k] * k_g0_n100_in1[k * 19712u + c]; }
  k_g0_n100_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n113_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n113_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n113_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n113(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n113_in0[ix2];
  let v4 = k_g0_n113_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n113_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n114_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n114_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n114_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n114(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n114_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n114_out[gid] = k_g0_n114_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n115_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n115_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n115(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 19712u) * 56u;
    rem = rem % 19712u;
    ix1 += (rem / 9856u) * 1517824u;
    rem = rem % 9856u;
    ix1 += (rem / 56u) * 8624u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n115_in0[ix1];
  k_g0_n115_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n117_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n117_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n117_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n117(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 19712u;
  let c = gid % 19712u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 154u; k++) { acc += k_g0_n117_in0[r * 154u + k] * k_g0_n117_in1[k * 19712u + c]; }
  k_g0_n117_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n123_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n123_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n123_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n123_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n123_in4 : array<f32>;
@group(0) @binding(5) var<storage, read_write> k_g0_n123_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n123(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 1517824u) * 9856u;
    rem = rem % 1517824u;
    ix1 += (rem / 8624u) * 56u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 19712u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n123_in0[ix1];
  var ix6 : u32 = 0u;
  {
    var rem : u32 = ix1;
    rem = rem % 19712u;
    ix6 += (rem / 9856u) * 1u;
    rem = rem % 9856u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix9 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v10 = k_g0_n123_in1[ix9];
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v14 = k_g0_n123_in2[ix13];
  let v15 = k_g0_n123_in3[ix6];
  var v11 : f32;
  { let a = v14; let b = v15; v11 = a * b; }
  var v7 : f32;
  { let a = v10; let b = v11; v7 = a - b; }
  let v16 = k_g0_n123_in4[ix1];
  var v4 : f32;
  { let a = v7; let b = v16; v4 = a * b; }
  var v2 : f32;
  { let a = v3; let b = v4; v2 = a + b; }
  k_g0_n123_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n144_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n144_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n144_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n144(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n144_in0[ix2];
  let v4 = k_g0_n144_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n144_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n145_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n145_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n145_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n145(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n145_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n145_out[gid] = k_g0_n145_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n150_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n150_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n150_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n150_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n150_in4 : array<f32>;
@group(0) @binding(5) var<storage, read> k_g0_n150_in5 : array<f32>;
@group(0) @binding(6) var<storage, read> k_g0_n150_in6 : array<f32>;
@group(0) @binding(7) var<storage, read_write> k_g0_n150_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n150(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix3 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix3 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix3 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v4 = k_g0_n150_in0[ix3];
  let v5 = k_g0_n150_in1[gid];
  var v1 : f32;
  { let a = v4; let b = v5; v1 = a * b; }
  var ix8 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix8 += (rem / 1517824u) * 27104u;
    rem = rem % 1517824u;
    ix8 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix8 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix10 : u32 = 0u;
  {
    var rem : u32 = ix8;
    ix10 += (rem / 27104u) * 1u;
    rem = rem % 27104u;
    ix10 += (rem / 154u) * 308u;
    rem = rem % 154u;
    ix10 += (rem / 1u) * 2u;
    rem = rem % 1u;
  }
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix10;
    rem = rem % 308u;
    rem = rem % 2u;
    ix13 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  var ix16 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v17 = k_g0_n150_in2[ix16];
  var ix20 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v21 = k_g0_n150_in3[ix20];
  let v22 = k_g0_n150_in4[ix13];
  var v18 : f32;
  { let a = v21; let b = v22; v18 = a * b; }
  var v14 : f32;
  { let a = v17; let b = v18; v14 = a - b; }
  var ix24 : u32 = 0u;
  {
    var rem : u32 = ix10;
    ix24 += (rem / 308u) * 154u;
    rem = rem % 308u;
    ix24 += (rem / 2u) * 1u;
    rem = rem % 2u;
    rem = rem % 1u;
  }
  let v26 = k_g0_n150_in5[ix24];
  var v25 : f32;
  { let x = v26; v25 = -x; }
  var v11 : f32;
  { let a = v14; let b = v25; v11 = a * b; }
  let v27 = k_g0_n150_in6[gid];
  var v6 : f32;
  { let a = v11; let b = v27; v6 = a * b; }
  var v0 : f32;
  { let a = v1; let b = v6; v0 = a + b; }
  k_g0_n150_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n152_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n152_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n152(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 54208u) * 1u;
    rem = rem % 54208u;
    ix1 += (rem / 27104u) * 1517824u;
    rem = rem % 27104u;
    ix1 += (rem / 154u) * 8624u;
    rem = rem % 154u;
    ix1 += (rem / 1u) * 56u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n152_in0[ix1];
  k_g0_n152_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n154_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n154_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n154_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n154(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 54208u;
  let c = gid % 54208u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 56u; k++) { acc += k_g0_n154_in0[r * 56u + k] * k_g0_n154_in1[k * 54208u + c]; }
  k_g0_n154_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n167_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n167_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n167_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n167(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n167_in0[ix2];
  let v4 = k_g0_n167_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n167_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n168_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n168_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n168_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n168(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n168_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n168_out[gid] = k_g0_n168_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n169_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n169_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n169(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 54208u) * 1u;
    rem = rem % 54208u;
    ix1 += (rem / 27104u) * 1517824u;
    rem = rem % 27104u;
    ix1 += (rem / 154u) * 8624u;
    rem = rem % 154u;
    ix1 += (rem / 1u) * 56u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n169_in0[ix1];
  k_g0_n169_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n171_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n171_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n171_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n171(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 54208u;
  let c = gid % 54208u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 56u; k++) { acc += k_g0_n171_in0[r * 56u + k] * k_g0_n171_in1[k * 54208u + c]; }
  k_g0_n171_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n177_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n177_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n177_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n177_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n177_in4 : array<f32>;
@group(0) @binding(5) var<storage, read_write> k_g0_n177_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n177(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 1517824u) * 27104u;
    rem = rem % 1517824u;
    ix1 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 1u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 54208u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n177_in0[ix1];
  var ix6 : u32 = 0u;
  {
    var rem : u32 = ix1;
    rem = rem % 54208u;
    ix6 += (rem / 27104u) * 1u;
    rem = rem % 27104u;
    rem = rem % 154u;
    rem = rem % 1u;
  }
  var ix9 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v10 = k_g0_n177_in1[ix9];
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v14 = k_g0_n177_in2[ix13];
  let v15 = k_g0_n177_in3[ix6];
  var v11 : f32;
  { let a = v14; let b = v15; v11 = a * b; }
  var v7 : f32;
  { let a = v10; let b = v11; v7 = a - b; }
  let v16 = k_g0_n177_in4[ix1];
  var v4 : f32;
  { let a = v7; let b = v16; v4 = a * b; }
  var v2 : f32;
  { let a = v3; let b = v4; v2 = a + b; }
  k_g0_n177_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n179_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n179_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n179(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 17248u) * 8624u;
    rem = rem % 17248u;
    ix1 += (rem / 8624u) * 1517824u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n179_in0[ix1];
  k_g0_n179_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n181_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n181_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n181_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n181(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 17248u;
  let c = gid % 17248u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 176u; k++) { acc += k_g0_n181_in0[r * 176u + k] * k_g0_n181_in1[k * 17248u + c]; }
  k_g0_n181_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n194_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n194_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n194_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n194(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n194_in0[ix2];
  let v4 = k_g0_n194_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n194_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n195_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n195_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n195_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n195(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n195_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n195_out[gid] = k_g0_n195_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n196_in0 : array<f32>;
@group(0) @binding(1) var<storage, read_write> k_g0_n196_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n196(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 17248u) * 8624u;
    rem = rem % 17248u;
    ix1 += (rem / 8624u) * 1517824u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v2 = k_g0_n196_in0[ix1];
  k_g0_n196_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n198_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n198_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n198_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n198(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let r = gid / 17248u;
  let c = gid % 17248u;
  var acc : f32 = 0.0;
  for (var k : u32 = 0u; k < 176u; k++) { acc += k_g0_n198_in0[r * 176u + k] * k_g0_n198_in1[k * 17248u + c]; }
  k_g0_n198_out[gid] = acc;
}

@group(0) @binding(0) var<storage, read> k_g0_n204_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n204_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n204_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n204_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n204_in4 : array<f32>;
@group(0) @binding(5) var<storage, read_write> k_g0_n204_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n204(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix1 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix1 += (rem / 1517824u) * 8624u;
    rem = rem % 1517824u;
    ix1 += (rem / 8624u) * 17248u;
    rem = rem % 8624u;
    ix1 += (rem / 56u) * 56u;
    rem = rem % 56u;
    ix1 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  let v3 = k_g0_n204_in0[ix1];
  var ix6 : u32 = 0u;
  {
    var rem : u32 = ix1;
    rem = rem % 17248u;
    ix6 += (rem / 8624u) * 1u;
    rem = rem % 8624u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix9 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v10 = k_g0_n204_in1[ix9];
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix6;
    rem = rem % 1u;
  }
  let v14 = k_g0_n204_in2[ix13];
  let v15 = k_g0_n204_in3[ix6];
  var v11 : f32;
  { let a = v14; let b = v15; v11 = a * b; }
  var v7 : f32;
  { let a = v10; let b = v11; v7 = a - b; }
  let v16 = k_g0_n204_in4[ix1];
  var v4 : f32;
  { let a = v7; let b = v16; v4 = a * b; }
  var v2 : f32;
  { let a = v3; let b = v4; v2 = a + b; }
  k_g0_n204_out[gid] = v2;
}

@group(0) @binding(0) var<storage, read> k_g0_n225_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n225_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n225_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n225(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 2u) { return; }
  var ix2 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1u;
  }
  let v3 = k_g0_n225_in0[ix2];
  let v4 = k_g0_n225_in1[gid];
  var v0 : f32;
  { let a = v3; let b = v4; v0 = a - b; }
  k_g0_n225_out[gid] = v0;
}

@group(0) @binding(0) var<storage, read> k_g0_n226_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n226_in1 : array<f32>;
@group(0) @binding(2) var<storage, read_write> k_g0_n226_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n226(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  let i = gid % 1517824u;
  let t = gid / 1517824u;
  let k = t % 2u;
  let o = t / 2u;
  var ix : i32 = i32(round(k_g0_n226_in1[k]));
  if (ix < 0) { ix += 2; }
  ix = clamp(ix, 0, 1);
  k_g0_n226_out[gid] = k_g0_n226_in0[(o * 2u + u32(ix)) * 1517824u + i];
}

@group(0) @binding(0) var<storage, read> k_g0_n231_in0 : array<f32>;
@group(0) @binding(1) var<storage, read> k_g0_n231_in1 : array<f32>;
@group(0) @binding(2) var<storage, read> k_g0_n231_in2 : array<f32>;
@group(0) @binding(3) var<storage, read> k_g0_n231_in3 : array<f32>;
@group(0) @binding(4) var<storage, read> k_g0_n231_in4 : array<f32>;
@group(0) @binding(5) var<storage, read> k_g0_n231_in5 : array<f32>;
@group(0) @binding(6) var<storage, read> k_g0_n231_in6 : array<f32>;
@group(0) @binding(7) var<storage, read_write> k_g0_n231_out : array<f32>;
@compute @workgroup_size(64)
fn k_g0_n231(@builtin(global_invocation_id) id : vec3<u32>) {
  let gid = id.x;
  if (gid >= 3035648u) { return; }
  var ix3 : u32 = 0u;
  {
    var rem : u32 = gid;
    rem = rem % 1517824u;
    ix3 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix3 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  let v4 = k_g0_n231_in0[ix3];
  let v5 = k_g0_n231_in1[gid];
  var v1 : f32;
  { let a = v4; let b = v5; v1 = a * b; }
  var ix8 : u32 = 0u;
  {
    var rem : u32 = gid;
    ix8 += (rem / 1517824u) * 27104u;
    rem = rem % 1517824u;
    ix8 += (rem / 8624u) * 154u;
    rem = rem % 8624u;
    ix8 += (rem / 56u) * 1u;
    rem = rem % 56u;
    rem = rem % 1u;
  }
  var ix10 : u32 = 0u;
  {
    var rem : u32 = ix8;
    ix10 += (rem / 27104u) * 1u;
    rem = rem % 27104u;
    ix10 += (rem / 154u) * 308u;
    rem = rem % 154u;
    ix10 += (rem / 1u) * 2u;
    rem = rem % 1u;
  }
  var ix13 : u32 = 0u;
  {
    var rem : u32 = ix10;
    rem = rem % 308u;
    rem = rem % 2u;
    ix13 += (rem / 1u) * 1u;
    rem = rem % 1u;
  }
  var ix16 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v17 = k_g0_n231_in2[ix16];
  var ix20 : u32 = 0u;
  {
    var rem : u32 = ix13;
    rem = rem % 1u;
  }
  let v21 = k_g0_n231_in3[ix20];
  let v22 = k_g0_n231_in4[ix13];
  var v18 : f32;
  { let a = v21; let b = v22; v18 = a * b; }
  var v14 : f32;
  { let a = v17; let b = v18; v14 = a - b; }
  var ix24 : u32 = 0u;
  {
    var rem : u32 = ix10;
    ix24 += (rem / 308u) * 154u;
    rem = rem % 308u;
    ix24 += (rem / 2u) * 1u;
    rem = rem % 2u;
    rem = rem % 1u;
  }
  let v25 = k_g0_n231_in5[ix24];
  var v11 : f32;
  { let a = v14; let b = v25; v11 = a * b; }
  let v26 = k_g0_n231_in6[gid];
  var v6 : f32;
  { let a = v11; let b = v26; v6 = a * b; }
  var v0 : f32;
  { let a = v1; let b = v6; v0 = a + b; }
  k_g0_n231_out[gid] = v0;
}

