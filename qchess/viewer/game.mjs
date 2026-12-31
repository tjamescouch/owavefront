// Quantum chess viewer. The field is drawn with owavefront's wave look; glyphs sit on top.
import {createField, openDevice} from './field.mjs';

const $ = id => document.getElementById(id);
const stop = why => { $('stop').textContent = why; $('stop').hidden = false; };

const device = await openDevice().catch(() => null);
if (!device) {
  stop('Quantum chess needs WebGPU, which this browser does not have or has turned off.');
  await new Promise(() => {});
}

async function api(path, body) {
  const opt = body ? {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {};
  const r = await fetch(path, opt);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

let state = await api('/api/state');
const meta = {nx: state.nx, ny: state.ny, Lx: state.Lx, Ly: state.Ly};
const field = createField(device, $('field'), meta);
const hud = $('hud'), ink = hud.getContext('2d');
let selected = null, view, dirty = true;

function wallsFrom(state) {
  const w = new Float32Array(state.nx * state.ny);
  // Barrier hint: squares with a living piece, for the stone look of golf's walls.
  for (const g of state.glyphs) {
    // leave the field visible; walls stay faint
  }
  return w;
}

function upload(state) {
  field.upload(Float32Array.from(state.psi_re), Float32Array.from(state.psi_im), wallsFrom(state));
}

function fit() {
  const w = hud.clientWidth, h = hud.clientHeight - $('foot').offsetHeight, ratio = Math.min(devicePixelRatio, 2);
  for (const c of [hud, $('field')]) {
    const [cw, ch] = [c.clientWidth, c.clientHeight].map(v => Math.round(v * ratio));
    if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; }
  }
  const span = 9.2;
  const s = Math.min(w, h) / span;
  const toScreen = ([x, y]) => [w / 2 + x * s, h / 2 - y * s];
  const toBoard = (x, y) => [(x - w / 2) / s, -(y - h / 2) / s];
  const u = 1 / (s * ratio);
  view = {s, ratio, toScreen, toBoard, mid: toBoard(0, 0), right: [u, 0], down: [0, -u]};
}

function squareAt(x, y) {
  const file = Math.floor(x + 4), rank = Math.floor(y + 4);
  if (file < 0 || file > 7 || rank < 0 || rank > 7) return null;
  return {file, rank, name: 'abcdefgh'[file] + (rank + 1)};
}

hud.addEventListener('click', async e => {
  if (!view) return;
  const [x, y] = view.toBoard(e.clientX, e.clientY);
  const sq = squareAt(x, y);
  if (!sq) return;
  if (!selected) { selected = sq; dirty = true; return; }
  const uci = selected.name + sq.name;
  selected = null;
  try {
    state = await api('/api/move', {uci});
    upload(state);
  } catch (err) {
    $('tip').textContent = String(err.message || err);
  }
  dirty = true;
});

addEventListener('keydown', async e => {
  if (e.key === 'm' || e.key === ' ') {
    e.preventDefault();
    state = await api('/api/measure', {});
    upload(state);
  }
  if (e.key === 'e') {
    state = await api('/api/engine', {});
    upload(state);
  }
});

function overlay() {
  const {s, ratio, toScreen} = view, W = hud.clientWidth, H = hud.clientHeight;
  ink.setTransform(ratio, 0, 0, ratio, 0, 0); ink.clearRect(0, 0, W, H);
  ink.strokeStyle = '#ffffff22'; ink.lineWidth = 1;
  for (let i = 0; i <= 8; i++) {
    const a = toScreen([-4 + i, -4]), b = toScreen([-4 + i, 4]);
    ink.beginPath(); ink.moveTo(...a); ink.lineTo(...b); ink.stroke();
    const c = toScreen([-4, -4 + i]), d = toScreen([4, -4 + i]);
    ink.beginPath(); ink.moveTo(...c); ink.lineTo(...d); ink.stroke();
  }
  // entanglement links
  for (const L of state.links || []) {
    const a = toScreen([L.ax, L.ay]), b = toScreen([L.bx, L.by]);
    ink.strokeStyle = `rgba(255, 209, 102, ${0.25 + 0.7 * (L.brightness || 0.5)})`;
    ink.lineWidth = 2;
    ink.beginPath(); ink.moveTo(...a); ink.lineTo(...b); ink.stroke();
  }
  if (selected) {
    const x = selected.file - 3.5, y = selected.rank - 3.5;
    const p = toScreen([x - .5, y + .5]);
    ink.strokeStyle = '#ffd166'; ink.lineWidth = 2;
    ink.strokeRect(p[0], p[1], s, s);
  }
  for (const g of state.glyphs) {
    const lobes = g.lobes.length ? g.lobes : [{x: g.x, y: g.y, p: g.norm}];
    for (const lobe of lobes) {
      const at = toScreen([lobe.x, lobe.y]);
      const alpha = Math.max(.25, Math.min(1, lobe.p * 1.4));
      ink.globalAlpha = alpha;
      ink.font = `${Math.max(18, .62 * s)}px "DejaVu Sans", "Noto Sans Symbols", serif`;
      ink.textAlign = 'center'; ink.textBaseline = 'middle';
      ink.lineWidth = 3; ink.strokeStyle = '#031018';
      ink.strokeText(g.glyph, at[0], at[1]);
      ink.fillStyle = g.color === 'white' ? '#f4f7fb' : '#9ec4ff';
      ink.fillText(g.glyph, at[0], at[1]);
      if (selected && selected.file === g.file && selected.rank === g.rank) {
        ink.font = `${Math.max(9, .16 * s)}px system-ui,sans-serif`;
        ink.fillStyle = '#a9b4c0';
        ink.fillText(g.label, at[0], at[1] + .38 * s);
      }
      ink.globalAlpha = 1;
    }
  }
  const ev = state.event;
  $('side').textContent = `${state.turn} to move` + (state.check ? ' · check' : '') + (state.over ? ` · ${state.result}` : '');
  if (ev) $('tip').textContent = ev.outcome || ev.kind || 'Click a piece, then a square';
}

upload(state);
function frame() {
  requestAnimationFrame(frame);
  fit();
  field.draw(view, .45, 0, .75);
  overlay();
}
requestAnimationFrame(frame);
window.quantumChess = {get state() { return state; }, api};
