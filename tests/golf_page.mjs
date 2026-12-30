// Runs the game's own page code (game.mjs, rules.mjs, watch.mjs) in node, with stand-ins
// for the browser, the GPU and the solver, so that a test can press keys and see what the
// game made of them. node golf_page.mjs DIR '{"search": "", "u": 0.9, "absorbed": 0.25}' STEPS
// where DIR/golf/ holds the page's files and STEPS is a JSON list of things to do.
import {pathToFileURL} from 'node:url';
import {writeFileSync} from 'node:fs';
const [dir, set, todo] = [process.argv[2], JSON.parse(process.argv[3]), JSON.parse(process.argv[4])];

const hears = {}, listen = (type, f) => (hears[type] ??= []).push(f);
const nothing = new Proxy(function () {}, {get: (_, k) => k === Symbol.toPrimitive ? () => 0 : nothing, set: () => true, apply: () => nothing});
const elements = {};
const element = id => elements[id] ??= {id, hidden: true, textContent: '', clientWidth: 1000, clientHeight: 700, offsetHeight: 30, width: 0, height: 0,
  classList: {toggle() {}}, getContext: () => nothing, addEventListener: listen, setPointerCapture() {}, dispatchEvent: e => tell(e.type, e)};
const tell = (type, e) => { for (const f of hears[type] ?? []) f({isTrusted: false, isPrimary: true, button: 0, pointerId: 1, preventDefault() {}, target: {}, ...e, type}); };
let now = 0, next = null;
Object.assign(globalThis, {
  document: {getElementById: element, addEventListener() {}, hidden: false}, window: {}, location: {search: set.search ?? ''}, devicePixelRatio: 1,
  matchMedia: () => ({matches: true}), addEventListener: listen, requestAnimationFrame: f => { next = f; },
  PointerEvent: class { constructor(type, o) { Object.assign(this, o, {type}); } }});
Object.defineProperty(globalThis, 'navigator', {value: {}, configurable: true});
// the number the generator gives, as the 53 bits it is made from
crypto.getRandomValues = a => { const n = Math.floor(set.u * 2 ** 53); a[0] = Math.floor(n / 2 ** 26) * 32; a[1] = n % 2 ** 26 * 64; return a; };

// A solver of 4 x 3 cells: a quarter of the ball each in the cup, on the fairway and off
// it, and what the edges have taken.
writeFileSync(`${dir}/field.mjs`, '');
globalThis.fake = {
  meta: {nx: 4, ny: 3, Lx: 20, Ly: 12, dt: .005, cx: 5, cy: 0, cr: 1, fx: 9, fy: 5.5, tee: [-5, 0], slowest: 4, fastest: 9, steps: 800},
  tables: {cup: [0,0,0, 0,0,0, 0,1,0, 0,0,0], fair: [0,0,0, 0,1,0, 0,1,0, 0,0,0], dV: [1], x: [-6, -2, 2, 6], y: [-3, 0, 3],
    q: [0,0,0, 0,.5,0, 0,.5,0, 0,Math.sqrt(1 - .5 - set.absorbed),0, ...Array(12).fill(0)]}};
writeFileSync(`${dir}/solver.mjs`, `
export const DRIFT = 2e-4;
export const openDevice = async () => ({queue: {submit() {}, writeBuffer(to, at, data) { if (to === 'shot') globalThis.fake.shot = [...data]; }, onSubmittedWorkDone: async () => {}}, lost: new Promise(() => {}),
  createCommandEncoder: () => ({finish() {}, copyBufferToBuffer() {}})});
export const openRun = async () => {
  const f = globalThis.fake, run = {meta: f.meta, input: Object.fromEntries(Object.entries(f.tables).map(([k, v]) => [k, v])), step: 0, inside: 1, absorbed: 0, era: 0,
    kernels: {putt: {out: 0}, incup: {out: [.25]}}, encode() {}, reset() { run.step = 0; run.era++; run.absorbed = 0; },
    advance: async n => { run.step += n; run.absorbed = ${set.absorbed}; return 0; }, read: async b => b};
  run.input.shot = 'shot'; run.input.q = f.tables.q;
  return run;
};`);
writeFileSync(`${dir}/golf/field.mjs`, 'export const createField = () => () => {};');

const tick = async (seconds = 0) => { for (let t = 0; t <= seconds; t += 1 / 60) { now += 1000 / 60; const f = next; next = null; f?.(now); await new Promise(r => setImmediate(r)); } };
await import(pathToFileURL(`${dir}/golf/game.mjs`));
await tick(.1);
const {game} = window.quantumGolf, seen = [];
for (const [what, ...a] of todo) {
  if (what === 'wait') await tick(a[0]);
  else if (what === 'until') { const end = Date.now() + 60000; while (game.state !== a[0] && element('stop').hidden && Date.now() < end) { await tick(); await new Promise(r => setTimeout(r, 2)); } }
  else tell(what, {isTrusted: true, ...a[0]});
  await tick(.05);
  seen.push({state: game.state, watching: game.watching, played: game.played, shown: game.shown, now: game.now, strokes: [...game.strokes], k: game.k, ball: [...game.ball], shot: globalThis.fake.shot ?? null,
    last: game.last ?? null, stop: element('stop').hidden ? null : element('stop').textContent, auto: !element('auto').hidden});
}
console.log(JSON.stringify(seen));
process.exit(0);
