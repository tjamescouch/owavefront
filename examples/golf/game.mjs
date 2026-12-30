// Quantum golf. The ball is a wave stepped by ../solver.mjs, which runs the repo's
// Schrodinger solver (sel/schrodinger.sel) with this hole's walls. Drag back and let go
// to putt; click or tap to measure. The page only says when to step and when to look.
//
// ?watch: the game plays itself until somebody touches it.
import {DRIFT, openDevice, openRun} from '../solver.mjs';
import {createField} from './field.mjs';
import {find, measure, percent, strike, uniform, FULL, PACE} from './rules.mjs';
import {autoplay} from './watch.mjs';

const STEPS_PER_SECOND = 96, SETTLE = .9, NEXT_HOLE = 3.2;
const BRIGHT = .4;                               // the chance at which the cup glows its brightest
const $ = id => document.getElementById(id), began = performance.now();
const stop = why => { $('stop').textContent = why; $('stop').hidden = false; };
const still = matchMedia('(prefers-reduced-motion: reduce)');

const device = await openDevice().catch(() => null);
if (!device) {
  stop('Quantum golf needs WebGPU, which this browser does not have or has turned off. A current Chrome, Edge or Safari can play it.');
  await new Promise(() => {});
}
const run = await openRun(device, '.').catch(e => { stop('The game did not load. Try reloading the page.'); throw e; });
device.onuncapturederror = e => { console.error(e.error.message); stop('The graphics processor could not run the wave. Try reloading the page.'); };
device.lost.then(() => stop('The graphics processor stopped. Reload the page to play on.'));

const {meta} = run, {nx, ny} = meta;
const [cup, fair, dV, xs, ys] = await Promise.all(['cup', 'fair', 'dV', 'x', 'y'].map(n => run.read(run.input[n])));
const course = {nx, ny, dV: dV[0], cup, fair};
const draw = createField(device, $('field'), run), hud = $('hud'), ink = hud.getContext('2d');

// Put the ball down as a wave: at rest when k is [0, 0].
function place([x, y], k) {
  run.reset(); run.inside = 1; run.absorbed = 0;
  device.queue.writeBuffer(run.input.shot, 0, new Float32Array([x, y, ...k]));
  const enc = device.createCommandEncoder();
  run.encode(enc, 'putt');
  enc.copyBufferToBuffer(run.kernels.putt.out, 0, run.input.q, 0, run.input.q.size);
  device.queue.submit([enc.finish()]);
}

// state: 'aim' (the ball lies), 'fly' (the wave moves), 'look' (reading the wave),
// 'settle' (the wave is gone and the ball is where it was found)
const game = {state: 'aim', ball: meta.tee, k: null, strokes: [], shown: null, now: 0, holed: false, played: 0, watching: false};
let owed = 0, last = null, waiting = 0, batch = Promise.resolve(), since = 0, seen = null, dirty = true, drag = null, keys = null, keyboard = false;

// The chance in the cup as the wave flies, for the cup's glow: the same sum over the cup
// that measure() makes, done on the GPU after each batch of steps.
function glow() {
  const era = run.era, enc = device.createCommandEncoder();
  run.encode(enc, 'incup'); device.queue.submit([enc.finish()]);
  run.read(run.kernels.incup.out).then(([p]) => { if (era === run.era && game.state === 'fly') game.now = p; });
}
const enter = state => { game.state = state; since = 0; hud.classList.toggle('flying', state === 'fly'); };

function lie(at) { game.ball = at; game.k = null; dirty = true; enter('aim'); }
function tee() { game.strokes = []; game.shown = null; game.holed = false; seen = null; lie(meta.tee); }
function putt(k) { place(game.ball, k); game.k = k; game.shown = null; game.now = 0; seen = null; owed = 0; last = null; enter('fly'); }

async function look() {
  if (game.state !== 'fly') return;
  enter('look');
  const found = await find(run, batch, course, uniform());
  if (game.state !== 'look') return;                                 // taken over meanwhile
  if (!(Math.abs(found.total - 1) < DRIFT)) return stop(`The wave lost count of its probability (${found.total}). Reload the page.`);
  seen = {...found, step: run.step, at: found.cell < 0 ? null : [xs[Math.floor(found.cell / ny)], ys[found.cell % ny]]};
  game.shown = found.chance; game.holed = found.holed; game.played++;
  game.strokes.push(found.out ? 'out' : found.holed ? 'in' : 'on');
  game.last = seen;
  $('say').textContent = `${percent(found.chance)} chance. ${found.holed ? 'In' : found.out ? 'Out of bounds' : 'Not in'}, stroke ${game.strokes.length}.`;
  enter('settle');
}

// The course on the screen, turned upright on a tall one. p is a CSS pixel.
let view;
function fit() {
  const w = hud.clientWidth, h = hud.clientHeight - $('foot').offsetHeight, ratio = Math.min(devicePixelRatio, 2), tall = h > w;
  for (const c of [hud, $('field')]) {
    const [cw, ch] = [c.clientWidth, c.clientHeight].map(v => Math.round(v * ratio));
    if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; }
  }
  const long = 2 * meta.fx + .6, wide = 2 * meta.fy + .6;
  const s = tall ? Math.min(h / long, w / wide) : Math.min(w / long, h / wide);
  const toCourse = tall ? (x, y) => [-(y - h / 2) / s, -(x - w / 2) / s] : (x, y) => [(x - w / 2) / s, -(y - h / 2) / s];
  const toScreen = tall ? ([x, y]) => [w / 2 - y * s, h / 2 - x * s] : ([x, y]) => [w / 2 + x * s, h / 2 - y * s];
  const u = 1 / (s * ratio), z = toCourse(0, 0);
  view = {s, ratio, tall, toCourse, toScreen, mid: z, right: tall ? [0, -u] : [u, 0], down: tall ? [-u, 0] : [0, -u]};
}

// Somebody is here: the game stops playing itself and gives them a hole of their own,
// from the tee and with nothing on the card. That touch or key does nothing else.
function takeOver(e) {
  if (!e.isTrusted || !game.watching) return false;
  game.watching = false; game.played = 0; drag = keys = null;
  tee();
  return true;
}

// The angle to turn the drawn phase by. A wave's phase as a whole cannot be measured, so any
// choice is as true as another. Left alone, the stripes of a full-speed putt pass a spot 3
// to 4 times a second, which flashes. Here they always drift as slowly as the slowest putt's,
// and they stand still for somebody who asked for less motion. The phase is counted from
// the ball, so that aiming does not make them race either.
function turn(k) {
  const [x, y] = game.ball, energy = (k[0] ** 2 + k[1] ** 2) / 2, shown = still.matches ? 0 : meta.slowest ** 2 / 2;
  return ((energy - shown) * run.step * meta.dt - k[0] * x - k[1] * y) % (2 * Math.PI);
}

// How strongly the stripes show. While the aim is moving they would race across the ball, so
// they fade out, and come back when it is held or let go.
let stripes = 1, aimed = '', held = 1;
function fade(k, dt) {
  const now = String(k); held = now === aimed || game.state !== 'aim' ? held + dt : 0; aimed = now;
  const full = still.matches ? .4 : .85, to = held < .2 ? 0 : full;
  stripes = to < stripes ? Math.max(to, stripes - 5 * dt) : Math.min(to, stripes + 2 * dt);
  return stripes;
}

// Pointer and keys. The first touch of a flight measures; any other starts a drag.
const hit = e => view.toCourse(e.clientX, e.clientY);
hud.addEventListener('pointerdown', e => {
  if (takeOver(e) || !e.isPrimary || e.button) return;
  keys = null; keyboard = false;
  if (game.state === 'fly') return void look();
  if (game.state !== 'aim' || drag) return;
  drag = {from: hit(e), to: hit(e), id: e.pointerId};
  if (e.isTrusted) hud.setPointerCapture(e.pointerId);
});
const pulled = () => drag && strike(drag.to[0] - drag.from[0], drag.to[1] - drag.from[1], meta);
hud.addEventListener('pointermove', e => { if (drag?.id === e.pointerId) { drag.to = hit(e); dirty = true; } });
hud.addEventListener('pointerup', e => {
  if (drag?.id !== e.pointerId) return;
  drag.to = hit(e);
  const k = pulled(); drag = null; dirty = true;
  if (k && game.state === 'aim') putt(k);
});
hud.addEventListener('pointercancel', () => { drag = null; dirty = true; });
addEventListener('keydown', e => {
  if (takeOver(e) || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('a')) return;
  const turn = {ArrowLeft: 1, ArrowRight: -1}[e.key], push = {ArrowUp: 1, ArrowDown: -1}[e.key], go = e.key === ' ' || e.key === 'Enter';
  if (!turn && !push && !go) return;
  e.preventDefault(); keyboard = true;
  if (go && !e.repeat && game.state === 'fly') return void look();
  if (game.state !== 'aim' || drag) return;
  keys ??= {angle: Math.atan2(meta.cy - game.ball[1], meta.cx - game.ball[0]), speed: PACE};
  if (go) { if (!e.repeat) { const k = keyed(); keys = null; putt(k); } return; }
  keys.angle += (turn ?? 0) * Math.PI / 180;
  keys.speed = Math.max(meta.slowest, Math.min(meta.fastest, keys.speed + (push ?? 0) * .25));
  dirty = true;
});
const keyed = () => keys && [Math.cos(keys.angle) * keys.speed, Math.sin(keys.angle) * keys.speed];

function step(dt) {
  if (game.state !== 'fly') return;
  owed += Math.min(.1, dt) * STEPS_PER_SECOND;
  if (waiting > 2) { owed = Math.min(owed, 8); return; }               // the GPU is behind: slow down, not pile up
  const n = Math.min(Math.floor(owed), 8, meta.steps - run.step); owed -= n;
  if (n > 0) {
    waiting++;
    batch = run.advance(n).then(bad => {
      waiting--;
      if (bad > DRIFT) stop(`The wave lost count of its probability by step ${run.step}. Reload the page.`);
    });
    glow();
  }
  if (run.step >= meta.steps || run.absorbed > .95) look();            // too late: measured anyway
}

function frame(now) {
  requestAnimationFrame(frame);
  const dt = last === null ? 0 : (now - last) / 1000; last = now;
  since += dt; fit(); step(dt);
  const aim = pulled() ?? keyed();
  if (game.state === 'aim' && dirty) { place(game.ball, aim ?? [0, 0]); dirty = false; }
  let light = 1;
  if (game.state === 'settle') {
    light = Math.max(0, 1 - since / .4) ** 2;
    if (since > (game.holed ? NEXT_HOLE : SETTLE)) { if (game.holed) tee(); else lie(seen.out ? game.ball : seen.at); }
  } else if (game.state === 'aim') light = Math.min(1, since / .3);
  const k = game.k ?? aim ?? [0, 0];
  draw(view, light, turn(k), fade(k, dt));
  overlay(aim, now / 1000);
}

function overlay(aim, now) {
  const {s, ratio, toScreen} = view, W = hud.clientWidth, H = hud.clientHeight, quiet = still.matches, size = Math.max(5, .2 * s);
  ink.setTransform(ratio, 0, 0, ratio, 0, 0); ink.clearRect(0, 0, W, H); ink.lineCap = 'round';
  const line = (a, b, width, colour, dash = []) => { ink.beginPath(); ink.moveTo(...a); ink.lineTo(...b); ink.lineWidth = width; ink.strokeStyle = colour; ink.setLineDash(dash); ink.stroke(); ink.setLineDash([]); };
  const ring = (at, r, width, colour) => { ink.beginPath(); ink.arc(...at, Math.max(0, r), 0, 7); ink.lineWidth = width; ink.strokeStyle = colour; ink.stroke(); };
  const dot = (at, r, colour) => { ink.beginPath(); ink.arc(...at, r, 0, 7); ink.fillStyle = colour; ink.fill(); };
  const lump = (at, colour) => { dot(at, size + 2, '#0b1a33'); dot(at, size, colour); };

  // the edge of the fairway: past it the ball is out, and it lights up when one is
  const out = game.state === 'settle' && seen?.out, [ax, ay] = toScreen([-meta.fx, -meta.fy]), [bx, by] = toScreen([meta.fx, meta.fy]);
  ink.strokeStyle = out ? '#ff8f70' : '#ffffff30'; ink.lineWidth = out ? 3 : 1.5; ink.setLineDash([2, 8]);
  ink.strokeRect(Math.min(ax, bx), Math.min(ay, by), Math.abs(bx - ax), Math.abs(by - ay)); ink.setLineDash([]);

  // the cup, as bright as the chance that the ball is in it now, and its flag
  const hole = toScreen([meta.cx, meta.cy]), r = meta.cr * s, won = game.state === 'settle' && game.holed;
  const bright = game.state === 'fly' || game.state === 'look' ? Math.min(1, game.now / BRIGHT) : 0;
  if (bright > .01) {
    const g = ink.createRadialGradient(...hole, 0, ...hole, 2.2 * r);
    for (const [at, a] of [[0, .85], [.44, .6], [.47, .35], [1, 0]]) g.addColorStop(at, `rgba(255,209,102,${a * bright})`);
    dot(hole, 2.2 * r, g);
  }
  ring(hole, r, won ? 4 : 2.5, '#ffd166');
  if (won && !quiet) ring(hole, r * (1 + 1.2 * (since % 1)), 3 * (1 - since % 1), '#ffd166');
  line(hole, [hole[0], hole[1] - 1.7 * s], 2.5, '#ffd166');
  ink.beginPath(); ink.moveTo(hole[0], hole[1] - 1.7 * s); ink.lineTo(hole[0] + .8 * s, hole[1] - 1.4 * s); ink.lineTo(hole[0], hole[1] - 1.1 * s); ink.fillStyle = '#ffd166'; ink.fill();

  // the ball, and the pull on it: a line back, an arrow forward as long as the putt is fast
  const pull = (k, alpha, finger) => {
    const speed = Math.hypot(...k), d = [k[0] / speed, k[1] / speed], b = game.ball, on = (l) => toScreen([b[0] + d[0] * l, b[1] + d[1] * l]);
    const back = FULL * (speed - meta.slowest) / (meta.fastest - meta.slowest) + .35, tip = on(1 + .3 * speed), a = Math.atan2(tip[1] - on(0)[1], tip[0] - on(0)[0]);
    ink.globalAlpha = alpha;
    line(on(0), on(-back), 2, '#ffffffa0', [4, 6]);
    line(on(.6), tip, 3, '#fff');
    for (const t of [2.6, -2.6]) line(tip, [tip[0] + 12 * Math.cos(a + t), tip[1] + 12 * Math.sin(a + t)], 3, '#fff');
    if (finger) { dot(on(-back), 11, '#ffffff50'); ring(on(-back), 11, 2, '#fff'); }
    ink.globalAlpha = 1;
  };
  if (game.state === 'aim') {
    if (aim) pull(aim, 1, game.watching);
    else if (!game.played && !drag && since > 1.2) {                     // nobody has putted yet: show how
      const t = quiet ? .8 : ((since - 1.2) % 3) / 3, go = Math.min(1, t / .6);
      const far = [meta.cx - game.ball[0], meta.cy - game.ball[1]], speed = meta.slowest + (PACE - meta.slowest) * go;
      pull(far.map(v => v / Math.hypot(...far) * speed), t > .75 ? Math.max(0, 1 - (t - .75) * 6) * .6 : .6, true);
    }
    lump(toScreen(game.ball), '#fff');
  } else if (game.state === 'settle') {
    if (seen.at) { const p = toScreen(seen.at), g = Math.min(1, since / .2); lump(p, seen.out ? '#ff8f70' : '#fff'); if (!quiet) ring(p, size + 2 * s * (1 - g), 3 * (1 - g), '#fff'); }
  } else if (game.state === 'fly' && !game.played && since > .8) {      // the first flight: show the tap
    const t = quiet ? .5 : (since % .9) / .9;
    ring(hole, r + 26 * (1 - t), 2.5, `rgba(255,255,255,${.8 * t})`);
  }

  // the chance the shot had, and a mark for every stroke, on the bank behind the cup
  const at = view.tall ? toScreen([7.6, -3.1]) : toScreen([7, -3]);
  ink.textAlign = 'center'; ink.textBaseline = 'middle';
  if (game.shown !== null) { ink.fillStyle = won ? '#ffd166' : '#fff'; ink.font = `600 ${1.5 * s}px system-ui,sans-serif`; ink.fillText(percent(game.shown), ...at);
    ink.fillStyle = '#ffffffc0'; ink.font = `${Math.max(12, .42 * s)}px system-ui,sans-serif`; ink.fillText('chance in the cup', at[0], at[1] + s); }
  const row = 8, gap = .42 * s;
  game.strokes.forEach((how, i) => {
    const p = [at[0] + (i % row - (Math.min(row, game.strokes.length) - 1) / 2) * gap, at[1] + 1.7 * s + Math.floor(i / row) * gap];
    if (how === 'out') ring(p, .11 * s, 1.5, '#ff8f70'); else dot(p, .12 * s, how === 'in' ? '#ffd166' : '#fff');
  });
  const tip = game.state === 'fly' ? `${keyboard ? 'Press space' : 'Tap'} when the cup glows brightest`
    : keyboard ? 'Arrows aim and set the speed, space putts' : 'Drag back and let go';
  if (tip !== $('tip').textContent && (game.state === 'fly' || game.state === 'aim')) $('tip').textContent = tip;
  $('auto').hidden = !game.watching;
}

window.quantumGolf = {device, run, game, course, place, putt, measure, started: null, look};   // for the console and the checks
requestAnimationFrame(now => { frame(now); device.queue.onSubmittedWorkDone().then(() => { window.quantumGolf.started = performance.now() - began; }); });
if (new URLSearchParams(location.search).has('watch')) { game.watching = true; autoplay(game, run, meta, hud, p => view.toScreen(p)); }
