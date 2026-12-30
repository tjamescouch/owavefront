// What a putt from the tee is worth, measured on the page's own kernels. In the
// console of the running game (it takes the game over; reload afterwards):
//
//   (await import('./odds.mjs')).odds()
import {DRIFT} from '../solver.mjs';

export async function odds({random = 150, every = 10} = {}) {
  const {run, place, course, measure, game} = window.quantumGolf, {tee, slowest, fastest, steps, cx, cy} = run.meta;
  game.state = 'busy'; game.watching = false;
  // the chance of going in at every moment of one putt, angle in degrees
  const putt = async (speed, angle) => {
    const a = angle * Math.PI / 180, chance = [];
    place(tee, [speed * Math.cos(a), speed * Math.sin(a)]);
    for (let s = 0; s < steps; s += every) {
      if (await run.advance(every) > DRIFT) throw new Error('probability drifted');
      chance.push(measure(await run.read(run.input.q), run.absorbed, course, 0).chance);
    }
    return chance;
  };
  const top = c => Math.max(...c), mean = v => v.reduce((a, b) => a + b, 0) / v.length;
  const toCup = Math.atan2(cy - tee[1], cx - tee[0]) * 180 / Math.PI;
  let best = {chance: 0};
  const bySpeed = {}, byAngle = {};
  for (let speed = slowest; speed <= fastest; speed++) for (let angle = -40; angle <= 0; angle += 2) {
    const c = await putt(speed, angle), chance = top(c);
    bySpeed[speed] = Math.max(bySpeed[speed] ?? 0, chance);
    if (chance > best.chance) best = {chance, speed, angle, step: every * (c.indexOf(chance) + 1), above20: every * c.filter(v => v > .2).length};
  }
  for (let angle = -40; angle <= 0; angle += 2) byAngle[angle] = top(await putt(best.speed, angle));
  const ahead = top(await putt(fastest, 0)), atCup = top(await putt(fastest, toCup)), atCupPaced = top(await putt(best.speed, toCup));
  const any = [], towards = [];
  const speed = () => slowest + (fastest - slowest) * Math.random();
  for (let i = 0; i < random; i++) {
    any.push(mean(await putt(speed(), 360 * Math.random())));            // averaged over a random moment
    towards.push(mean(await putt(speed(), toCup + 90 * Math.random() - 45)));
  }
  const error = v => Math.sqrt(mean(v.map(x => (x - mean(v)) ** 2)) / v.length);
  return {best, bySpeed, byAngle, careless: {atCup, ahead}, atCupPaced, random: [mean(any), error(any)], randomTowards: [mean(towards), error(towards)]};
}
