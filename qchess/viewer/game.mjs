// Quantum chess. The wave is drawn by viewer/view.mjs, the same point-cloud
// renderer as the live page. Glyphs are a thin overlay on a second canvas.
import {openDevice} from './solver.mjs';
import {createView} from './view.mjs';
import {openCloudRun} from './cloud.mjs';
import {liveClock, paintClocks} from './clock.mjs';
import {formatKets} from './ket.mjs';
import {boardSquareAt, hitTest, squareAt} from './hit.mjs';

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
let wave = state, busy = false, clockAt = performance.now();
const run = openCloudRun(device, meta, {
  fetchWave: () => api('/api/wave'),
  onWave: next => {
    wave = {...state, glyphs: next.glyphs || wave.glyphs, kets: next.kets || wave.kets,
            psi_re: next.psi_re, psi_im: next.psi_im, links: next.links || wave.links};
  },
});
const view = createView(device, $('field'), {live: true, points: 400000, capacity: 800000, brightness: 1});
view.show(run);
view.zoom = 0.48;   // the chess box is 16 wide; stock's camera is set for a 32-wide box
const hud = $('hud'), ink = hud.getContext('2d');
let selected = null, drag = null;
const poses = new Map();

function stamp(s) {
  return JSON.stringify([s.fen, s.turn, s.flying, s.event, (s.glyphs || []).map(g => [g.id, g.file, g.rank, g.x, g.y])]);
}

function upload(next) {
  run.upload(Float32Array.from(next.psi_re), Float32Array.from(next.psi_im));
}

function take(next) {
  const prev = new Map((state.glyphs || []).map(g => [g.id, poses.get(g.id) || g]));
  state = next;
  clockAt = performance.now();
  wave = next;
  upload(next);
  for (const g of state.glyphs) {
    const was = prev.get(g.id);
    poses.set(g.id, {x: was ? was.x : g.x, y: was ? was.y : g.y});
  }
  if (selected && !ownPiece(selected)) selected = null;
  $('tip').classList.remove('err');
}

function turnLabel() {
  const side = state.turn === 'white' ? 'White' : 'Black';
  return `${side} to move`;
}

function tipFrom(ev) {
  const turn = turnLabel();
  if (!ev) return `${turn} · drag a piece, or click a piece and then a square`;
  const bits = [turn];
  if (ev.intended) bits.push(ev.intended);
  if (ev.outcome || ev.kind) bits.push(ev.outcome || ev.kind);
  if (ev.found) bits.push('found ' + ev.found);
  else if (ev.attacker_found) bits.push('found ' + ev.attacker_found);
  return bits.join(' · ');
}

function say(text, err = false) {
  $('tip').textContent = text;
  $('tip').classList.toggle('err', err);
}

function pieceOn(sq) {
  return (state.glyphs || []).find(g => g.file === sq.file && g.rank === sq.rank) || null;
}

function ownPiece(sq) {
  const g = pieceOn(sq);
  return g && g.color === state.turn ? g : null;
}

function legalFrom(name) {
  return (state.legal || []).filter(m => m.startsWith(name));
}

function uciFor(from, to) {
  const opts = legalFrom(from).filter(m => m.slice(2, 4) === to);
  return opts.find(m => m.endsWith('q')) || opts[0] || null;
}

function squareBox(file, rank) {
  const p = toScreen(file - 4, rank - 4), q = toScreen(file - 3, rank - 3);
  return [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1])];
}

async function play(uci) {
  if (!uci) {
    say('That square is not a legal target', true);
    return;
  }
  try {
    busy = true;
    take(await api('/api/move', {uci}));
    selected = null;
    say(tipFrom(state.event));
  } catch (err) {
    say(String(err.message || err), true);
  } finally {
    busy = false;
  }
}

function fit() {
  const ratio = Math.min(devicePixelRatio, 2);
  for (const c of [hud, $('field')]) {
    const [cw, ch] = [c.clientWidth, c.clientHeight].map(v => Math.round(v * ratio));
    if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; }
  }
}

function toScreen(x, y, z = 0) {
  return view.project(x, y, z, hud.clientWidth, hud.clientHeight);
}

function glyphRadius() {
  const scale = Math.max(16, 0.55 * Math.hypot(...toScreen(1, 0).map((v, i) => v - toScreen(0, 0)[i])));
  return Math.max(18, scale * 0.7);
}

function pick(clientX, clientY) {
  return hitTest(clientX, clientY, {
    project: (x, y) => toScreen(x, y),
    glyphs: (wave && wave.glyphs) || state.glyphs,
    poses,
    radius: glyphRadius(),
  });
}

function squareAtClient(clientX, clientY) {
  const hit = pick(clientX, clientY);
  return hit ? squareAt(hit.file, hit.rank) : null;
}

function targetSquare(clientX, clientY) {
  // A selected piece moves to the square under the pointer. A neighbour's spill
  // glyph on that square must not steal the destination.
  return boardSquareAt(clientX, clientY, (x, y) => toScreen(x, y)) || squareAtClient(clientX, clientY);
}

hud.addEventListener('pointerdown', e => {
  // After a piece is selected, the next press is aimed at a square. A spill
  // glyph drawn on that square must not turn the press into a new selection.
  const sq = selected ? targetSquare(e.clientX, e.clientY) : squareAtClient(e.clientX, e.clientY);
  const piece = sq && ownPiece(sq);
  drag = {x: e.clientX, y: e.clientY, moved: false, yaw: view.yaw, pitch: view.pitch,
          kind: piece ? 'piece' : 'orbit', from: piece ? sq : null};
  if (piece) selected = sq;
  hud.setPointerCapture(e.pointerId);
});
hud.addEventListener('pointermove', e => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (Math.hypot(dx, dy) > 4) drag.moved = true;
  if (drag.kind === 'orbit' && drag.moved && !selected) {
    view.yaw = drag.yaw + dx * .006;
    view.pitch = drag.pitch + dy * .006;
  }
  if (drag.kind === 'piece') { drag.cx = e.clientX; drag.cy = e.clientY; }
});
hud.addEventListener('pointerup', async e => {
  if (!drag) return;
  const gesture = drag; drag = null;
  const sq = selected || gesture.kind === 'piece' ? targetSquare(e.clientX, e.clientY) : squareAtClient(e.clientX, e.clientY);
  if (gesture.kind === 'piece') {
    if (gesture.moved && sq && sq.name !== gesture.from.name) {
      await play(uciFor(gesture.from.name, sq.name));
      return;
    }
    selected = gesture.from;
    return;
  }
  // A click often jitters more than 4 px. Once a piece is selected, that jitter
  // is still a click on the target square. Empty-space orbit stays available
  // when nothing is selected.
  if (gesture.moved && !selected) return;
  if (!sq) { selected = null; return; }
  const piece = pieceOn(sq);
  if (!selected) {
    if (piece && piece.color !== state.turn) {
      say(`${turnLabel()}`, true);
      return;
    }
    if (piece) selected = sq;
    return;
  }
  if (sq.name === selected.name) { selected = null; return; }
  if (piece && piece.color === state.turn) { selected = sq; return; }
  await play(uciFor(selected.name, sq.name));
});
hud.addEventListener('wheel', e => {
  e.preventDefault();
  view.zoom = view.zoom * Math.exp(Math.max(-200, Math.min(200, e.deltaY)) * .0015);
}, {passive: false});

addEventListener('keydown', async e => {
  if (busy) return;
  if (e.key === 'm' || e.key === ' ') {
    e.preventDefault();
    busy = true;
    try { take(await api('/api/measure', {})); }
    finally { busy = false; }
  }
  if (e.key === 'e') {
    busy = true;
    try { take(await api('/api/engine', {})); }
    finally { busy = false; }
  }
});

function overlay() {
  const viewState = wave;
  const ratio = Math.min(devicePixelRatio, 2), W = hud.clientWidth, H = hud.clientHeight;
  ink.setTransform(ratio, 0, 0, ratio, 0, 0); ink.clearRect(0, 0, W, H);
  ink.strokeStyle = '#ffffff22'; ink.lineWidth = 1;
  for (let i = 0; i <= 8; i++) {
    const a = toScreen(-4 + i, -4), b = toScreen(-4 + i, 4);
    ink.beginPath(); ink.moveTo(...a); ink.lineTo(...b); ink.stroke();
    const c = toScreen(-4, -4 + i), d = toScreen(4, -4 + i);
    ink.beginPath(); ink.moveTo(...c); ink.lineTo(...d); ink.stroke();
  }
  for (const L of viewState.links || []) {
    const a = toScreen(L.ax, L.ay), b = toScreen(L.bx, L.by);
    ink.strokeStyle = `rgba(255, 209, 102, ${0.25 + 0.7 * (L.brightness || 0.5)})`;
    ink.lineWidth = 2;
    ink.beginPath(); ink.moveTo(...a); ink.lineTo(...b); ink.stroke();
  }
  if (selected) {
    ink.fillStyle = '#ffd16655';
    ink.fillRect(...squareBox(selected.file, selected.rank));
    ink.strokeStyle = '#ffd166'; ink.lineWidth = 2;
    ink.strokeRect(...squareBox(selected.file, selected.rank));
    ink.fillStyle = '#7dcea055';
    for (const to of new Set(legalFrom(selected.name).map(m => m.slice(2, 4)))) {
      const file = to.charCodeAt(0) - 97, rank = Number(to[1]) - 1;
      ink.fillRect(...squareBox(file, rank));
    }
  }
  const scale = Math.max(16, 0.55 * Math.hypot(...toScreen(1, 0).map((v, i) => v - toScreen(0, 0)[i])));
  for (const g of viewState.glyphs || []) {
    const pose = poses.get(g.id) || {x: g.x, y: g.y};
    pose.x += (g.x - pose.x) * 0.18;
    pose.y += (g.y - pose.y) * 0.18;
    poses.set(g.id, pose);
    const lobes = g.lobes.length ? g.lobes : [{x: g.x, y: g.y, p: g.norm}];
    const dx = pose.x - g.x, dy = pose.y - g.y;
    for (const lobe of lobes) {
      const at = toScreen(lobe.x + dx, lobe.y + dy);
      ink.globalAlpha = Math.max(.25, Math.min(1, lobe.p * 1.4));
      ink.font = `${scale}px "DejaVu Sans", "Noto Sans Symbols", serif`;
      ink.textAlign = 'center'; ink.textBaseline = 'middle';
      ink.lineWidth = 3; ink.strokeStyle = '#000';
      ink.strokeText(g.glyph, at[0], at[1]);
      ink.fillStyle = g.color === 'white' ? '#f4f7fb' : '#9ec4ff';
      ink.fillText(g.glyph, at[0], at[1]);
      ink.globalAlpha = 1;
    }
  }
  if (drag && drag.kind === 'piece' && drag.moved && drag.from) {
    const g = ownPiece(drag.from);
    if (g) {
      ink.globalAlpha = 0.9;
      ink.font = `${scale}px "DejaVu Sans", "Noto Sans Symbols", serif`;
      ink.textAlign = 'center'; ink.textBaseline = 'middle';
      ink.lineWidth = 3; ink.strokeStyle = '#000';
      ink.strokeText(g.glyph, drag.cx, drag.cy);
      ink.fillStyle = g.color === 'white' ? '#f4f7fb' : '#9ec4ff';
      ink.fillText(g.glyph, drag.cx, drag.cy);
      ink.globalAlpha = 1;
    }
  }
  const ev = state.event;
  $('side').textContent = turnLabel() + (state.check ? ' · check' : '') + (state.over ? ` · ${state.result}` : '');
  if (!$('tip').classList.contains('err')) say(tipFrom(ev));
  paintClocks($('clocks'), liveClock(state.clock, clockAt));
  $('kets').textContent = formatKets(viewState.kets).join('\n');
}

take(state);
function frame() {
  requestAnimationFrame(frame);
  fit();
  overlay();
}
requestAnimationFrame(frame);
async function poll() {
  if (busy) return;
  try {
    const next = await api('/api/state');
    if (stamp(next) !== stamp(state)) take(next);
  } catch (err) {
    say(String(err.message || err), true);
  }
}
setInterval(poll, 400);
window.quantumChess = {get state() { return state; }, get wave() { return wave; }, get selected() { return selected; }, api, take, view, run, poll};
