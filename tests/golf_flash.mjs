// Plays the built game in headless Chrome on a clock of the test's own, one 60th of a
// second a frame, and counts how often each spot of the screen flashes.
//
// A flash is a rise and a fall (or a fall and a rise) of at least 0.1 in relative luminance
// whose darker end is under 0.8, as in WCAG 2.3.1; more than three in a second is too many.
// A spot is four pixels square, so that a line's edge moving by part of a pixel is no flash.

// Runs in the page before its own scripts: requestAnimationFrame, setTimeout and the clock
// wait for flash.play().
// The seed fixes every random number, so that a game can be played again.
export const clock = (seed = 1) => `(() => {
  let a = ${seed} * 7919;
  Math.random = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  crypto.getRandomValues = to => { for (let i = 0; i < to.length; i++) to[i] = Math.random() * 4294967296; return to; };
  let now = 0, id = 0, frames = [], timers = [];
  performance.now = () => now;
  window.requestAnimationFrame = f => { frames.push(f); return ++id; };
  window.setTimeout = (f, ms = 0) => { timers.push([now + ms, f]); return ++id; };
  const lin = Float32Array.from({length: 256}, (_, v) => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  let taping = null;                       // the next frame waits for the wave to be on the tape
  const idle = async () => { if (window.quantumGolf) { await quantumGolf.run.read(quantumGolf.run.input.dV); await taping; } else await new Promise(ok => { const c = new MessageChannel(); c.port1.onmessage = ok; c.port2.postMessage(0); }); };
  const HELD = 16;                        // so many of a spot's last turns are kept
  let seen = null, W, H, ink, lo, hi, way, count, when;
  function look() {
    const field = document.getElementById('field'), hud = document.getElementById('hud');
    if (!seen || W !== field.width >> 2 || H !== field.height >> 2) {
      [W, H] = [field.width >> 2, field.height >> 2]; ink = new OffscreenCanvas(W, H).getContext('2d', {willReadFrequently: true}); ink.imageSmoothingQuality = 'high';
      [lo, hi, when] = [1, 1, HELD].map(k => new Float32Array(W * H * k)); [way, count] = [new Int8Array(W * H), new Uint16Array(W * H)];
      lo.fill(2); hi.fill(-1); seen = {most: 0, spots: 0, at: null, bad: new Uint8Array(W * H)};
    }
    ink.drawImage(field, 0, 0, W, H); if (!flash.wave) ink.drawImage(hud, 0, 0, W, H);
    const d = ink.getImageData(0, 0, W, H).data;
    for (let i = 0; i < W * H; i++) {
      const v = .2126 * lin[d[4 * i]] + .7152 * lin[d[4 * i + 1]] + .0722 * lin[d[4 * i + 2]];
      if (v > hi[i]) hi[i] = v;
      if (v < lo[i]) lo[i] = v;
      const up = way[i] <= 0 && v - lo[i] >= .1 && lo[i] < .8, down = way[i] >= 0 && hi[i] - v >= .1 && v < .8;
      if (!up && !down) continue;
      way[i] = up ? 1 : -1; if (up) hi[i] = v; else lo[i] = v;
      when[i * HELD + count[i]++ % HELD] = now;
      let k = 1;
      while (k < HELD && k < count[i] && now - when[i * HELD + (count[i] - 1 - k) % HELD] < 1000) k++;
      if (k > seen.most) { seen.most = k; seen.at = [i % W, Math.floor(i / W), Math.round(now)]; }
      if (k > flash.limit && !seen.bad[i]) { seen.bad[i] = 1; seen.spots++; }
    }
  }
  window.flash = {
    // play so many seconds, or until done() is true; {most: turns of one spot in a second, spots: how many flash too often}
    async play(seconds, done = () => false) {
      for (let n = 0; n < 60 * seconds && !done(); n++) {
        now += 1000 / 60;
        const due = timers.filter(t => t[0] <= now); timers = timers.filter(t => t[0] > now);
        for (const [, f] of due) f();
        await idle();
        const f = frames; frames = [];
        for (const g of f) g(now);
        if (window.quantumGolf) look();
        await idle();
      }
      return seen && {most: seen.most, spots: seen.spots, at: seen.at};
    },
    clear() { seen = null; },
    spots: () => seen?.spots ?? 0,
    limit: 6,                             // a spot that turns more often in a second is one of the spots
    wave: false,                          // look at the wave alone, without what is drawn over it
    // Solve a putt once and draw it twice: record() keeps the wave after every batch of steps,
    // and replay() then gives the page the same waves, in the same order, in place of solving
    // them again.
    record() {
      const {run} = quantumGolf, advance = run.advance, tape = [];
      const keep = async n => {
        const bad = await advance(n), {step, inside, absorbed} = run;
        tape.push({q: await run.read(run.input.q), step, inside, absorbed, bad});
        return bad;
      };
      run.advance = n => taping = keep(n);
      flash.replay = () => {
        let i = 0;
        run.advance = async () => {
          const {q, step, bad, ...ledger} = tape[i++];
          quantumGolf.device.queue.writeBuffer(run.input.q, 0, q); run.step = step;
          await null; Object.assign(run, ledger);       // the ledger is heard of later, as in a solve
          return bad;
        };
      };
    },
  };
})();`;
