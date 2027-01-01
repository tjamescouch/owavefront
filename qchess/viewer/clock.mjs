// Draw the server clock. Remaining times are authoritative; the page only
// counts down between snapshots so the digits move without a second physics.
export function formatClock(seconds) {
  const t = Math.max(0, seconds);
  const m = Math.floor(t / 60);
  const s = t - 60 * m;
  if (t < 20) return `${m}:${s.toFixed(1).padStart(4, '0')}`;
  return `${m}:${String(Math.floor(s)).padStart(2, '0')}`;
}

export function liveClock(clock, receivedAt, now = performance.now()) {
  if (!clock) return null;
  const out = {white: clock.white, black: clock.black, increment: clock.increment,
               running: clock.running, flag: clock.flag};
  if (clock.running && !clock.flag) {
    const dt = Math.max(0, (now - receivedAt) / 1000);
    out[clock.running] = Math.max(0, clock[clock.running] - dt);
  }
  return out;
}

export function paintClocks(root, clock) {
  if (!root) return;
  if (!clock) {
    root.hidden = true;
    return;
  }
  root.hidden = false;
  for (const side of ['white', 'black']) {
    const el = root.querySelector(`[data-side="${side}"]`);
    if (!el) continue;
    el.textContent = formatClock(clock[side]);
    el.dataset.running = clock.running === side ? '1' : '0';
    el.dataset.low = clock[side] < 20 ? '1' : '0';
    el.dataset.flag = clock.flag === side ? '1' : '0';
  }
}
