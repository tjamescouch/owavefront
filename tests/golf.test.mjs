// The built game (viewer/golf/) in a real browser: node --test tests/golf.test.mjs
// after examples/golf/golf.py --build-only. Its kernels and tables give SEL's own answer,
// and nothing on the screen flashes.
//
// A machine without a GPU needs an hour for all of it, so pages.yml gives each part a machine
// of its own: --list names the parts, and GOLF_PART picks one.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {after, before, test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {openChrome, serve} from './chrome.mjs';
import {clock} from './golf_flash.mjs';

const VIEWER = fileURLToPath(new URL('../viewer/', import.meta.url)), GAME = '/golf/game.mjs';
const parts = {};
let site, chrome;
before(async () => { site = await serve(VIEWER); chrome = await openChrome(); });
after(async () => { await chrome?.close(); site?.close(); });

const open = async (query = '', more = {}) => {
  const page = await chrome.open(site.url + 'golf/index.html' + query, {width: 1280, height: 800, ...more});
  await page.until('window.quantumGolf', 60);
  return page;
};

parts['the built game gives the putt that SEL solves'] = async () => {
  const {check} = JSON.parse(readFileSync(VIEWER + 'golf/meta.json')), page = await open();
  const got = await page.run(`(async () => {
    const {device, run, game, place} = quantumGolf, {check} = run.meta, chance = [], [x, y, ...k] = check.shot;
    game.state = 'busy';
    place([x, y], k);
    for (let i = 0; i < check.holed.length; i++) {
      if (i) await run.advance(check.every);
      const enc = device.createCommandEncoder(); run.encode(enc, 'incup'); device.queue.submit([enc.finish()]);
      chance.push((await run.read(run.kernels.incup.out))[0]);
    }
    const want = new Float32Array(await (await fetch('check.bin')).arrayBuffer()), q = await run.read(run.input.q);
    let off = 0, all = 0;
    for (let i = 0; i < want.length; i++) { off += (q[i] - want[i]) ** 2; all += want[i] ** 2; }
    return {chance, off: Math.sqrt(off / all), failed: run.failed};
  })()`);
  const worst = Math.max(...got.chance.map((c, i) => Math.abs(c - check.holed[i])));
  console.log(`wave off by ${got.off.toExponential(1)}, chance by at most ${worst.toExponential(1)}, of ${check.holed.at(-1).toFixed(3)}`);
  assert.equal(got.failed, null);
  assert.ok(got.off < 1e-3 && worst < 1e-4 && check.holed.at(-1) > .3);
  await page.close();
};

// The worst putts known: at full speed into the solid wall and at the cup, from between the
// gaps, and slow ones across their own echo. From x, y; direction in degrees; speed.
const PUTTS = [[-3.5, -2.5, 0, 9], [-5.1, 3.1, -26, 9], [0, -1, 0, 9], [3, 4.8, 180, 4]];
const fly = (page, [x, y, degrees, speed], done = 'false') => page.run(`(async () => {
  const {game, putt} = quantumGolf, a = ${degrees} * Math.PI / 180;
  game.ball = [${x}, ${y}]; flash.clear(); putt([${speed} * Math.cos(a), ${speed} * Math.sin(a)]);
  return await flash.play(13, () => game.state === 'aim' || ${done});
})()`);

// Two turns of a spot are one flash: at most three in a second, or two with reduced motion.
// Each putt is solved once and drawn twice.
for (const putt of PUTTS) {
  parts[`flashes of a putt from ${putt[0]} ${putt[1]} at ${putt[2]} degrees, speed ${putt[3]}`] = async () => {
    const page = await open('', {before: clock()});
    await page.run('flash.record()');
    const got = await fly(page, putt), steps = await page.run('quantumGolf.run.step');
    console.log(JSON.stringify(got));
    assert.ok(got.most <= 6 && got.most > 0);
    await page.send('Emulation.setEmulatedMedia', {features: [{name: 'prefers-reduced-motion', value: 'reduce'}]});
    await page.until(`matchMedia('(prefers-reduced-motion: reduce)').matches`);
    await page.run('flash.replay()');
    const calm = await fly(page, putt);
    console.log('reduced motion', JSON.stringify(calm));
    assert.ok(calm.most <= 4 && calm.most > 0);
    assert.equal(await page.run('quantumGolf.run.step'), steps);
    assert.deepEqual(page.said, []);
    await page.close();
  };
}

parts['flashes of the hint and of aiming'] = async () => {
  const page = await open('', {before: clock()});
  const hint = await page.run('flash.play(6)');
  console.log('the hint', JSON.stringify(hint));
  assert.ok(hint.most <= 4);
  // aiming: a frantic swing from side to side, then two arrow keys held down. The arrow goes
  // where the hand does; it is the wave that must not flash.
  await page.run(`flash.clear(); flash.wave = true`);
  const swing = await page.run(`(async () => {
    const hud = document.getElementById('hud'), send = (type, x, y) => hud.dispatchEvent(new PointerEvent(type, {clientX: x, clientY: y, pointerId: 1, isPrimary: true, button: 0}));
    quantumGolf.game.ball = quantumGolf.run.meta.tee; send('pointerdown', 600, 400);
    for (let i = 0; i < 60; i++) { const a = Math.sin(i / 5); send('pointermove', 600 - 220 * Math.abs(a), 400 - 120 * a); await flash.play(1 / 60); }
    send('pointercancel', 0, 0);
    for (let i = 0; i < 90; i++) { dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown'})); dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight'})); await flash.play(1 / 30); }
    return flash.play(1);
  })()`);
  console.log('aiming', JSON.stringify(swing));
  assert.ok(swing.most <= 6);
  await page.close();
};

// The real page from start to finish, solving as it plays.
for (const seed of [1, 2, 3]) {
  parts[`flashes of autoplay, seed ${seed}`] = async () => {
    const page = await open('?watch', {before: clock(seed)}), got = await page.run('flash.limit = 4, flash.play(24)');
    console.log(JSON.stringify(got));
    assert.ok(got.most <= 4 && await page.run('quantumGolf.game.played') >= 1);
    await page.close();
  };
}

// At 96 steps a second, with the stripes left to run.
parts['the first version is caught'] = async () => {
  let source = readFileSync(VIEWER + 'golf/game.mjs', 'utf8');
  for (const [was, then] of [['draw(view, light, turn(k), fade(k, dt));', 'draw(view, light, 0, 1);'], ['STEPS_PER_SECOND = 72', 'STEPS_PER_SECOND = 96']]) {
    assert.equal(source.split(was).length, 2, was);
    source = source.replace(was, then);
  }
  site.extra[GAME] = source;
  const page = await open('', {before: clock()}), got = await fly(page, PUTTS[0], 'flash.spots() > 100');
  delete site.extra[GAME];
  console.log(JSON.stringify(got));
  assert.ok(got.most > 6 && got.spots > 100);
  await page.close();
};

const only = process.env.GOLF_PART;
if (process.argv.includes('--list')) { console.log(JSON.stringify(Object.keys(parts))); process.exit(); }
if (only && !parts[only]) throw new Error(`no such part: ${only}`);
for (const [name, run] of Object.entries(parts)) if (!only || only === name) test(name, run);
