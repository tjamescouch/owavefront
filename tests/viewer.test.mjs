// The pages in a real browser: node --test tests/viewer.test.mjs
// The runs here are made by hand, four numbers and a gain a step, so that the step at
// which the ledger must fail is known. They need neither sel2metal nor a solve.
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {after, before, test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {openChrome, serve} from './chrome.mjs';

const VIEWER = fileURLToPath(new URL('../viewer/', import.meta.url));
const N = 4, STATE = Array(2 * N * N).fill(Math.sqrt(1 / (2 * N * N)));

const bind = (names, last) => names.map((n, i) =>
  `@group(0) @binding(${i}) var<storage, ${i === last ? 'read_write' : 'read'}> ${n}: array<f32>;`).join('\n');
const kernel = (inputs, size, body) => ({
  code: `${bind([...inputs, 'o'], inputs.length)}\n@compute @workgroup_size(1) fn main() { ${body} }`,
  plan: {targets: [{buffers: [...inputs.map(input => ({input})), {numel: size}], outputs: [{buffer: inputs.length}],
    steps: [{kernel: 'main', buffers: [...inputs, 'o'].map((_, i) => i), groups: [1]}]}]},
});
const sum = 'var s = 0.; for (var i = 0u; i < arrayLength(&q); i++) { s += q[i] * q[i]; } o[0] = s;';
const SOURCES = {
  inside: kernel(['q'], 1, sum), kept: kernel(['q'], 1, sum),
  next: kernel(['q', 'gain'], 2 * N * N, 'for (var i = 0u; i < arrayLength(&q); i++) { o[i] = q[i] * gain[0]; }'),
  xsum: kernel(['q'], N, `for (var i = 0u; i < ${N}u; i++) { o[i] = f32(i + 1u) + 0. * q[0]; }`),
  ysum: kernel(['q'], N * N, `for (var i = 0u; i < ${N * N}u; i++) { o[i] = f32(i % ${N}u + 1u) + 0. * q[0]; }`),
};
const META = {nx: N, ny: N, nz: 1, Lx: 8, Ly: 8, Lz: 2, dt: .005, sz: 1.5, steps: 720};
const GAIN = 1 + 2 ** -18;                              // the norm grows by 2^-17 a step: past 2e-4 at step 27
const FAILS = 27;

// the same run as live.py would have written it
function files(name, gain, steps = META.steps) {
  const at = '/live/' + name + '/', bytes = Buffer.from(new Float32Array([...STATE, gain]).buffer);
  const out = {[at + 'tables.bin']: bytes, [at + 'meta.json']: JSON.stringify({...META, steps, targets: Object.keys(SOURCES),
    tables: {q: [0, STATE.length], gain: [4 * STATE.length, 1]}, check: {step: 20}}),
    [at + 'check.bin']: Buffer.from(new Float32Array(STATE).buffer)};
  for (const [t, {code, plan}] of Object.entries(SOURCES)) { out[at + t + '.wgsl'] = code; out[at + t + '.json'] = JSON.stringify(plan); }
  return out;
}

let site, chrome;
before(async () => {
  site = await serve(VIEWER, {...files('drifts', GAIN), ...files('steady', 1), ...files('late', GAIN, FAILS), ...files('short', 1, 21),
    '/live/flux-0/meta.json': null, '/film/nope/meta.json': null,
    '/film/films.json': JSON.stringify(['flux-0.5', 'flux-0.25']), '/blank.html': '<!doctype html><title>blank</title>'});
  chrome = await openChrome();
});
after(async () => { await chrome?.close(); site?.close(); });

// a software GPU takes seconds to draw the usual 400,000 points: 500 do, on a small canvas
const SMALL = {width: 160, height: 120, before: `let v; Object.defineProperty(window, 'owavefrontView',
  {get: () => v, set: view => { v = view; v.points = 500; }});`};
const alert = `document.querySelector('[role=alert]')?.innerText`;
async function solver(gain, text) {
  const page = await chrome.open(site.url + 'blank.html');
  await page.until('document.title === "blank"');
  const got = await page.run(`(async () => {
    const {openDevice, buildRun, DRIFT} = await import('./solver.mjs');
    const device = await openDevice();
    if (!device) throw new Error('this browser has no WebGPU');
    const run = await buildRun(device, ${JSON.stringify(META)}, {q: new Float32Array(${JSON.stringify(STATE)}), gain: new Float32Array([${gain}])}, ${JSON.stringify(SOURCES)});
    const norm = async () => (await run.read(run.input.q)).reduce((s, v) => s + v * v, 0);
    ${text}
  })()`);
  await page.close();
  return got;
}

test('the run stands still at the first step that drifts, whatever is already on its way', async () => {
  for (const batch of [1, 7, 8, 20]) {
    const got = await solver(GAIN, `
      const all = []; for (let i = 0; i < Math.ceil(64 / ${batch}); i++) all.push(run.advance(${batch}));
      await Promise.all(all);
      return {failed: run.failed, norm: await norm(), worst: run.worst};`);
    assert.equal(got.failed.step, FAILS, `batches of ${batch}`);
    assert.ok(got.failed.off > 2e-4 && got.failed.off < 2e-4 + 2 ** -17, `off by ${got.failed.off}`);
    assert.ok(Math.abs(got.norm - 1 - got.failed.off) < 1e-6, `the state went on to ${got.norm}`);
    assert.equal(got.worst, got.failed.off);
  }
});

test('drift on the last step of a batch is seen in that batch', async () => {
  const got = await solver(GAIN, `await run.advance(${FAILS}); return run.failed;`);
  assert.equal(got.step, FAILS);
});

test('a state that is not a number stops the run', async () => {
  const got = await solver('Infinity', 'await run.advance(8); return {step: run.failed.step, finite: Number.isFinite(run.failed.off)};');
  assert.deepEqual(got, {step: 1, finite: false});
});

test('drift under the limit goes on, and a reset clears a failure', async () => {
  const got = await solver(GAIN, `
    await run.advance(20); const under = [run.failed, run.worst];
    await run.advance(20); const over = run.failed?.step;
    run.reset(); await run.advance(20);
    return {under, over, again: run.failed, step: run.step};`);
  assert.equal(got.under[0], null);
  assert.ok(got.under[1] > 1.4e-4 && got.under[1] < 2e-4);
  assert.equal(got.over, FAILS);
  assert.equal(got.again, null);
  assert.equal(got.step, 20);
});

test('the live page halts and names the step', async () => {
  const page = await chrome.open(site.url + 'index.html?run=drifts', SMALL);
  await page.until('window.owavefrontView?.stopped');
  assert.equal(page.said.length, 1);
  assert.match(page.said[0], new RegExp(`^error: stopped at step ${FAILS}: inside \\+ absorbed is off 1 by 2\\.0\\de-4$`));
  await page.close();
});

test('a ledger that cannot be read stops the run', async () => {
  const page = await chrome.open(site.url + 'index.html?run=steady', SMALL);
  await page.until('window.owavefront?.step > 0');
  await page.run(`GPUBuffer.prototype.mapAsync = () => Promise.reject(new Error('gone'))`);
  await page.until('window.owavefrontView.stopped');
  assert.match(page.said[0], /ledger could not be read \(gone\)/);
  await page.close();
});

test('drift on the last step before the loop is not lost in the restart', async () => {
  const page = await chrome.open(site.url + 'index.html?run=late', SMALL);
  await page.until('window.owavefrontView?.stopped');
  assert.match(page.said[0], new RegExp(`at step ${FAILS}:`));
  await page.close();
});

test('the loop runs to its last step, then starts again', async () => {
  const page = await chrome.open(site.url + 'index.html?run=short', SMALL);
  await page.until('window.owavefront');
  const seen = await page.run(`new Promise(ok => { const run = window.owavefront, reset = run.reset, seen = [];
    run.reset = () => { seen.push(run.step); reset(); if (seen.length === 3) ok(seen); }; })`);
  assert.deepEqual(seen, [21, 21, 21]);
  assert.deepEqual(page.said, []);
  await page.close();
});

test('the check page fails at the live limit, and says so for a run that is not there', async () => {
  const page = await chrome.open(site.url + 'check.html?run=drifts,steady,nope');
  await page.until(`document.querySelector('#o').textContent.includes('done')`);
  const said = (await page.run(`document.querySelector('#o').textContent`)).split('\n');
  assert.match(said.find(l => l.startsWith('drifts')), new RegExp(`at step ${FAILS}, where it stopped.*FAIL$`));
  assert.match(said.find(l => l.startsWith('steady')), /PASS$/);
  assert.match(said.find(l => l.startsWith('nope')), /404.*FAIL$/);
  await page.close();
});

test('the drift limit is written once', () => {
  const at = readdirSync(VIEWER).filter(f => /\.(mjs|html)$/.test(f) && /\b(2e-4|\.0002)\b/.test(readFileSync(VIEWER + f, 'utf8')));
  assert.deepEqual(at, ['solver.mjs']);
});

const GONE = {
  'an unknown live run': ['index.html?run=nope', '', /no run called “nope”.*flux-0\.5.*flux-0.*full-3d/s],
  'a live run whose files are missing': ['index.html?run=flux-0', '', /flux-0 could not be opened \(meta\.json: 404\)/],
  'an unknown film': ['film.html?run=nope', '', /no film called “nope”.*flux-0\.5.*flux-0\.25/s],
  'an unknown run without WebGPU': ['index.html?run=nope', `delete Navigator.prototype.gpu;`, /no film called “nope”/],
  'no WebGL 2': ['film.html', `HTMLCanvasElement.prototype.getContext = () => null;`, /needs WebGL 2/],
  'no float targets': ['film.html', `const get = WebGL2RenderingContext.prototype.getExtension;
    WebGL2RenderingContext.prototype.getExtension = function (n) { return n === 'EXT_color_buffer_float' ? null : get.call(this, n); };`, /EXT_color_buffer_float/],
};
for (const [what, [path, first, says]] of Object.entries(GONE)) {
  test(`${what} is a message on the page`, async () => {
    const page = await chrome.open(site.url + path, {width: 375, height: 700, before: first});
    assert.match(await page.until(alert), says);
    assert.ok(await page.run('document.documentElement.scrollWidth <= innerWidth'));
    await page.close();
  });
}

test('a caption says what the wave is, lets a drag through, and fades', async () => {
  const note = `document.querySelector('[role=note]')`;
  for (const [run, says] of [['steady', /magnetism still shifts it/], ['flux-0', /no magnetism inside/]]) {
    const page = await chrome.open(site.url + 'blank.html', {width: 375, height: 700});
    await page.until('document.title === "blank"');
    const got = await page.run(`(async () => { const {caption, says} = await import('./settings.mjs');
      const set = window.setTimeout, due = []; window.setTimeout = (f, ms) => due.push([f, ms]);
      caption(says(${run !== 'flux-0'})); const p = ${note}, text = p.textContent, b = p.getBoundingClientRect();
      const inside = b.left >= 0 && b.right <= innerWidth && b.bottom <= innerHeight, through = getComputedStyle(p).pointerEvents;
      const wait = due[0][1]; due.shift()[0](); due.shift()[0](); window.setTimeout = set;
      return {text, inside, through, wait, gone: !${note}}; })()`);
    assert.match(got.text, says);
    assert.deepEqual([got.inside, got.through, got.wait, got.gone], [true, 'none', 15000, true]);
    await page.close();
  }
  const page = await chrome.open(site.url + 'index.html?run=steady', SMALL);
  assert.match(await page.until(`${note}?.textContent`), /One electron/);
  await page.close();
});

test('a GPU that is lost while the run plays gives way to the film', async () => {
  const page = await chrome.open(site.url + 'index.html?run=steady', {...SMALL, before: `const ask = GPUAdapter.prototype.requestDevice;
    GPUAdapter.prototype.requestDevice = async function (...a) { return globalThis.lentDevice = await ask.apply(this, a); };`});
  await page.until('window.owavefront && !!lentDevice');
  await page.run('lentDevice.destroy()');
  assert.match(await page.until(`location.pathname.endsWith('/film.html') && location.search`), /run=steady/);
  await page.close();
});

test('the REPL offers the film when there is no WebGPU', async () => {
  const page = await chrome.open(site.url + 'repl.html', {before: 'delete Navigator.prototype.gpu;'});
  assert.match(await page.until(`document.querySelector('#status a')?.href`), /\/film\.html$/);
  await page.close();
});

test('the settings work from the keyboard, and list every film', async () => {
  const page = await chrome.open(site.url + 'film.html?run=nope');
  await page.until(alert);
  await page.key('s', 'KeyS');
  assert.equal(await page.run('document.activeElement.name'), 'run');
  assert.deepEqual(await page.run(`[...document.activeElement.options].filter(o => !o.disabled).map(o => o.value)`), ['flux-0.5', 'full-3d', 'flux-0.25']);
  await page.key('Escape');
  assert.equal(await page.run(`document.querySelector('[role=dialog]').hidden`), true);
  await page.close();
});

test('the REPL has the settings that apply to it', async () => {
  const page = await chrome.open(site.url + 'repl.html', {before: 'delete Navigator.prototype.gpu;'});
  await page.until(`document.querySelector('#status a')`);
  await page.run(`document.querySelector('#src').focus()`);
  await page.key('s', 'KeyS');
  assert.equal(await page.run(`document.querySelector('[role=dialog]').hidden`), true, 'S types in the editor');
  await page.run('document.activeElement.blur()');
  await page.key('s', 'KeyS');
  assert.deepEqual(await page.run(`[...document.querySelectorAll('[role=dialog]:not([hidden]) [name]')].map(e => e.name)`), ['points', 'brightness']);
  await page.close();
});
