// Headless click-click: e2-e4, g1-f3, b1-c3, default camera and a rotated camera.
// A second click that jitters a few pixels still has to send the move.
import {spawn} from 'node:child_process';
import {createRequire} from 'node:module';
import {once} from 'node:events';
import {describe, it, before, after} from 'node:test';
import assert from 'node:assert/strict';

const require = createRequire(import.meta.url);
const {chromium} = require('playwright-core');

const PORT = 8771;
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

function launch() {
  return chromium.launch({
    executablePath: process.env.CHROME || '/usr/bin/google-chrome',
    headless: true,
    args: [
      '--no-sandbox', '--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader',
      '--enable-unsafe-swiftshader', '--enable-features=Vulkan',
      '--use-vulkan=swiftshader', '--use-angle=swiftshader',
    ],
  });
}

async function waitPort(seconds = 8) {
  const end = Date.now() + seconds * 1000;
  while (Date.now() < end) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/api/state`);
      if (r.ok) return;
    } catch {}
    await new Promise(ok => setTimeout(ok, 100));
  }
  throw new Error('qchess did not listen on ' + PORT);
}

async function waitState(page, pred, seconds = 20) {
  const end = Date.now() + seconds * 1000;
  let last = null;
  while (Date.now() < end) {
    last = await page.evaluate(() => window.quantumChess && {
      fen: window.quantumChess.state.fen,
      turn: window.quantumChess.state.turn,
      event: window.quantumChess.state.event,
      tip: document.getElementById('tip').textContent,
    });
    if (last && pred(last)) return last;
    await new Promise(ok => setTimeout(ok, 100));
  }
  throw new Error('state never matched: ' + JSON.stringify(last));
}

async function squarePoint(page, name) {
  return page.evaluate(square => {
    const file = square.charCodeAt(0) - 97, rank = Number(square[1]) - 1;
    const view = window.quantumChess.view;
    const hud = document.getElementById('hud');
    const [x, y] = view.project(file + 0.5 - 4, rank + 0.5 - 4, 0, hud.clientWidth, hud.clientHeight);
    return {x, y};
  }, name);
}

async function clickClick(page, from, to, jitter = 0) {
  const a = await squarePoint(page, from);
  const b = await squarePoint(page, to);
  const sent = page.waitForRequest(req => req.method() === 'POST' && req.url().includes('/api/move'), {timeout: 8000});
  await page.mouse.click(a.x, a.y);
  if (jitter) {
    // Playwright's mouse.move hangs here while a button is held, so the jitter
    // is delivered as pointer events after the first Playwright click.
    await page.evaluate(({x, y, jitter}) => {
      const hud = document.getElementById('hud');
      const fire = (type, cx, cy, buttons) => hud.dispatchEvent(new PointerEvent(type, {
        bubbles: true, clientX: cx, clientY: cy, pointerId: 7, button: 0, buttons,
      }));
      fire('pointerdown', x, y, 1);
      fire('pointermove', x + jitter, y + 2, 1);
      fire('pointerup', x + jitter, y + 2, 0);
    }, {x: b.x, y: b.y, jitter});
  } else {
    await page.mouse.click(b.x, b.y);
  }
  const req = await sent;
  return req.postData();
}

describe('chess click-click', () => {
  let server, browser, page, posts;

  before(async () => {
    server = spawn('python3', ['qchess.py', '--no-open', '--port', String(PORT)], {
      cwd: new URL('..', import.meta.url).pathname,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    await waitPort();
    browser = await launch();
  });

  after(async () => {
    server?.kill();
    await Promise.race([browser?.close(), new Promise(ok => setTimeout(ok, 3000))]);
  });

  async function openGame() {
    page = await browser.newPage({viewport: {width: 1280, height: 800}});
    posts = [];
    page.on('request', req => {
      if (req.method() === 'POST' && req.url().includes('/api/move')) posts.push(req.postData());
    });
    await page.goto(`http://127.0.0.1:${PORT}/`, {waitUntil: 'domcontentloaded'});
    await page.waitForFunction(() => window.quantumChess && window.quantumChess.state);
    await waitState(page, s => s.fen === START && /White to move/.test(s.tip));
  }

  async function fresh() {
    if (page) await page.close();
    server.kill();
    await once(server, 'exit').catch(() => {});
    const end = Date.now() + 5000;
    while (Date.now() < end) {
      try { await fetch(`http://127.0.0.1:${PORT}/api/state`); }
      catch { break; }
      await new Promise(ok => setTimeout(ok, 100));
    }
    server = spawn('python3', ['qchess.py', '--no-open', '--port', String(PORT)], {
      cwd: new URL('..', import.meta.url).pathname,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    await waitPort();
    await openGame();
  }

  it('clicks e2 then e4 and sends the move', async () => {
    await openGame();
    const body = await clickClick(page, 'e2', 'e4');
    console.log('e2e4', body, posts);
    assert.match(body, /e2e4/);
  });

  it('clicks g1 then f3, including a jittered second click', async () => {
    await fresh();
    const body = await clickClick(page, 'g1', 'f3', 6);
    console.log('g1f3', body, posts);
    assert.match(body, /g1f3/);
  });

  it('clicks b1 then c3', async () => {
    await fresh();
    const body = await clickClick(page, 'b1', 'c3');
    console.log('b1c3', body, posts);
    assert.match(body, /b1c3/);
  });

  it('clicks g1 then f3 after the camera is rotated', async () => {
    await fresh();
    await page.evaluate(() => {
      window.quantumChess.view.yaw = 1.15;
      window.quantumChess.view.pitch = 0.35;
    });
    const body = await clickClick(page, 'g1', 'f3');
    console.log('rotated g1f3', body, posts);
    assert.match(body, /g1f3/);
  });

  it('still drags e2 onto e4', async () => {
    await fresh();
    const a = await squarePoint(page, 'e2');
    const b = await squarePoint(page, 'e4');
    const sent = page.waitForRequest(req => req.method() === 'POST' && req.url().includes('/api/move'), {timeout: 8000});
    await page.evaluate(({ax, ay, bx, by}) => {
      const hud = document.getElementById('hud');
      const fire = (type, x, y, buttons) => hud.dispatchEvent(new PointerEvent(type, {
        bubbles: true, clientX: x, clientY: y, pointerId: 9, button: 0, buttons,
      }));
      fire('pointerdown', ax, ay, 1);
      fire('pointermove', (ax + bx) / 2, (ay + by) / 2, 1);
      fire('pointermove', bx, by, 1);
      fire('pointerup', bx, by, 0);
    }, {ax: a.x, ay: a.y, bx: b.x, by: b.y});
    const body = (await sent).postData();
    console.log('drag e2e4', body);
    assert.match(body, /e2e4/);
  });

  it('lets Black click-click a knight after White has moved', async () => {
    await fresh();
    const white = await clickClick(page, 'e2', 'e4');
    assert.match(white, /e2e4/);
    const end = Date.now() + 30000;
    let serverTurn = null;
    while (Date.now() < end) {
      const snap = await fetch(`http://127.0.0.1:${PORT}/api/state`).then(r => r.json());
      serverTurn = snap.turn;
      if (serverTurn === 'black') break;
      await new Promise(ok => setTimeout(ok, 200));
    }
    assert.equal(serverTurn, 'black');
    await waitState(page, s => s.turn === 'black' && /Black to move/.test(s.tip), 90);
    const body = await clickClick(page, 'g8', 'f6');
    console.log('g8f6', body);
    assert.match(body, /g8f6/);
  });
});
