// The rules of quantum golf, apart from the page so that they can be tested.
//
// A course is {nx, ny, dV, cup, fair}: cup and fair are 0 or 1 on the solver's grid,
// from course.sel. q is the wave the solver made, [Re, Im] on that grid.

// Measure the ball once. u is uniform in [0, 1); lost is the probability the edges
// have taken so far. The ball is found at a grid point with probability |psi|^2 dV,
// or not at all with probability lost. Not found, or found off the fairway, is out of
// bounds: the stroke counts and the ball goes back to where it was putted from.
// chance is what the shot had of going in at this moment, whatever u is.
export function measure(q, lost, {nx, ny, dV, cup, fair}, u) {
  const n = nx * ny, p = c => (q[c] * q[c] + q[c + n] * q[c + n]) * dV;
  let all = lost, holed = 0, onfair = 0;
  for (let c = 0; c < n; c++) { const w = p(c); all += w; holed += w * cup[c]; onfair += w * fair[c]; }
  let left = u * all, cell = -1;
  for (let c = 0; c < n; c++) {
    const w = p(c);
    if (left < w) { cell = c; break; }
    left -= w;
  }
  const out = cell < 0 || !fair[cell];
  return {chance: holed / all, onfair: onfair / all, total: all, cell, out, holed: !out && cup[cell] === 1};
}

// Look at a run's wave as it is now, once every step asked of it (settled) is in its ledger.
export async function find(run, settled, course, u) {
  const [q] = await Promise.all([run.read(run.input.q), settled]);
  return measure(q, run.absorbed, course, u);
}

// 53 random bits from the browser's cryptographic generator, as a number in [0, 1).
export function uniform() {
  const [a, b] = crypto.getRandomValues(new Uint32Array(2));
  return ((a >>> 5) * 67108864 + (b >>> 6)) / 9007199254740992;
}

// A drag of (dx, dy) on the course, from where it began to where it was let go, is a
// putt the other way: its length sets the speed. Too short a drag is no putt.
export const FULL = 3.4, LEAST = .35;
export const PACE = 6;                           // the speed the page shows first: a good one from the tee
export function strike(dx, dy, {slowest, fastest}) {
  const long = Math.hypot(dx, dy);
  if (!(long >= LEAST)) return null;
  const k = slowest + (fastest - slowest) * Math.min(1, (long - LEAST) / (FULL - LEAST));
  return [-dx / long * k, -dy / long * k];
}

export const percent = p => p > 0 && p < .01 ? '<1%' : `${Math.round(100 * p)}%`;
