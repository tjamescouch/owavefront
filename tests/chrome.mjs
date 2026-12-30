// Headless Chrome over its DevTools socket, and a file server on a free port. No packages:
// Node 22 or later has the WebSocket. CHROME names the browser when it is not in a usual place.
import {spawn} from 'node:child_process';
import {existsSync, mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {extname, join, normalize} from 'node:path';

const TYPES = {'.html': 'text/html', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm'};

// Serves dir; `extra` maps a path to its content (a string or bytes), or to null for a 404.
export async function serve(dir, extra = {}) {
  const server = createServer((q, r) => {
    const path = decodeURIComponent(q.url.split('?')[0]), file = join(dir, normalize(path));
    const body = path in extra ? extra[path] : existsSync(file) && extname(file) ? readFileSync(file) : null;
    r.writeHead(body === null ? 404 : 200, {'content-type': TYPES[extname(path)] ?? 'application/octet-stream'});
    r.end(body ?? '');
  });
  await new Promise(ok => server.listen(0, '127.0.0.1', ok));
  return {url: `http://127.0.0.1:${server.address().port}/`, extra, close: () => server.close()};
}

export async function openChrome() {
  const bin = [process.env.CHROME, '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(b => b && existsSync(b));
  if (!bin) throw new Error('no Chrome: set CHROME to its path');
  const home = mkdtempSync(join(tmpdir(), 'owavefront-chrome-'));
  // on Linux there is usually no GPU: SwiftShader is Chrome's own software one
  const gpu = process.platform === 'linux' ? ['--use-webgpu-adapter=swiftshader', '--enable-unsafe-swiftshader',
    '--enable-features=Vulkan', '--use-vulkan=swiftshader', '--use-angle=swiftshader', '--no-sandbox'] : [];
  const child = spawn(bin, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + home, '--no-first-run',
    '--use-mock-keychain', '--password-store=basic',        // never ask for the user's keychain
    '--enable-unsafe-webgpu', ...gpu, 'about:blank'], {stdio: ['ignore', 'ignore', 'pipe']});
  const gone = new Promise(ok => child.once('exit', ok));
  const address = await new Promise((ok, no) => {
    let said = '';
    child.stderr.on('data', d => { said += d; const m = /listening on (ws:\S+)/.exec(said); if (m) ok(m[1]); });
    gone.then(() => no(new Error('Chrome did not start: ' + said.slice(-500))));
  });
  const socket = new WebSocket(address);
  await new Promise((ok, no) => { socket.onopen = ok; socket.onerror = no; });
  const waiting = new Map(), hears = new Map();
  let id = 0;
  socket.onmessage = ({data}) => {
    const m = JSON.parse(data);
    if (m.id) { const {ok, no} = waiting.get(m.id); waiting.delete(m.id); m.error ? no(new Error(m.error.message)) : ok(m.result); }
    else hears.get(m.sessionId)?.(m);
  };
  const call = (method, params = {}, sessionId) => new Promise((ok, no) => {
    waiting.set(++id, {ok, no}); socket.send(JSON.stringify({id, method, params, sessionId}));
  });
  return {
    // before: script that runs in the page ahead of its own
    async open(url, {width = 1200, height = 800, before = '', still = false} = {}) {
      const {targetId} = await call('Target.createTarget', {url: 'about:blank'});
      const {sessionId} = await call('Target.attachToTarget', {targetId, flatten: true});
      const send = (m, p) => call(m, p, sessionId), said = [];
      hears.set(sessionId, m => {
        if (m.method === 'Runtime.consoleAPICalled') said.push(m.params.type + ': ' + m.params.args.map(a => a.value ?? a.description).join(' '));
        if (m.method === 'Runtime.exceptionThrown') said.push('exception: ' + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text));
      });
      await send('Page.enable'); await send('Runtime.enable');
      await send('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor: 1, mobile: false});
      if (still) await send('Emulation.setEmulatedMedia', {features: [{name: 'prefers-reduced-motion', value: 'reduce'}]});
      if (before) await send('Page.addScriptToEvaluateOnNewDocument', {source: before});
      await send('Page.navigate', {url});
      const run = async text => {
        const r = await send('Runtime.evaluate', {expression: text, awaitPromise: true, returnByValue: true});
        if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
        return r.result.value;
      };
      return {said, run, send,
        async until(text, seconds = 30) {
          for (const end = Date.now() + 1000 * seconds; Date.now() < end; await new Promise(ok => setTimeout(ok, 50))) {
            const v = await run(text).catch(() => null);        // null while a page is loading
            if (v) return v;
          }
          throw new Error(`never happened: ${text}\n${said.join('\n')}`);
        },
        async key(key, code = key, more = {}) {
          const text = key.length === 1 ? key : undefined;
          await send('Input.dispatchKeyEvent', {type: 'keyDown', key, code, text, ...more});
          await send('Input.dispatchKeyEvent', {type: 'keyUp', key, code, ...more});
        },
        shot: async () => Buffer.from((await send('Page.captureScreenshot')).data, 'base64'),
        close: () => call('Target.closeTarget', {targetId})};
    },
    async close() { child.kill(); await gone; socket.close(); rmSync(home, {recursive: true, force: true, maxRetries: 5}); },
  };
}
