// The game playing itself (?watch), for somebody who wants to look on. It has no way in
// but a player's: it sends the page pointer events, and it sees only where the ball lies
// and how long the wave has flown. Where a ball is found is as random as for anyone.
import {FULL, LEAST} from './rules.mjs';

const FROM_TEE = .14, AT = 315;                 // a good putt from the tee, in radians, and when to look
const wait = s => new Promise(r => setTimeout(r, 1000 * s));
const about = spread => (Math.random() + Math.random() - 1) * spread;

export async function autoplay(game, run, meta, target, toScreen) {
  const on = () => game.watching;
  const send = (type, [clientX, clientY]) => target.dispatchEvent(new PointerEvent(type,
    {clientX, clientY, pointerId: 7, isPrimary: true, button: 0, bubbles: true, cancelable: true}));
  const until = async f => { while (on() && !f()) await wait(.02); };
  let lock = null;
  const awake = async () => { try { lock = await navigator.wakeLock.request('screen'); } catch { lock = null; } };
  await awake();                                // an onlooker's screen should not go dark
  document.addEventListener('visibilitychange', () => { if (on() && !document.hidden) awake(); });

  while (on()) {
    await until(() => game.state === 'aim');
    await wait(1.4);
    if (!on()) break;
    // four putts in ten are careless
    const [x, y] = game.ball, dx = meta.cx - x, dy = meta.cy - y, far = Math.hypot(dx, dy), care = Math.random() < .6;
    const teed = x === meta.tee[0] && y === meta.tee[1];
    const angle = (teed ? FROM_TEE : Math.atan2(dy, dx)) + about(care ? .04 : .7);
    const speed = far < 3 ? meta.slowest : care ? meta.fastest : meta.slowest + Math.random() * (meta.fastest - meta.slowest);
    const pull = LEAST + .01 + (FULL - LEAST) * (speed - meta.slowest) / (meta.fastest - meta.slowest);
    const swing = t => toScreen([x - Math.cos(angle) * pull * t, y - Math.sin(angle) * pull * t]);
    send('pointerdown', swing(0));
    for (let i = 1; i <= 45 && on(); i++) { send('pointermove', swing(1 - (1 - i / 45) ** 2)); await wait(.02); }
    await wait(1.3);
    if (!on()) break;
    send('pointerup', swing(1));
    const arrives = teed && care ? AT : far / speed / meta.dt;
    const when = Math.max(8, Math.min(meta.steps - 20, arrives * (care ? 1 : 1 + about(.5))));
    await until(() => game.state !== 'fly' || run.step >= when);
    if (on() && game.state === 'fly') send('pointerdown', toScreen([meta.cx, meta.cy]));
    await until(() => game.state === 'settle');
    await until(() => game.state !== 'settle');
    await wait(.8);
  }
  lock?.release();
}
