// What a putt from the tee is worth, measured on the page's own kernels. In the
// console of the running game (it takes the game over; reload afterwards):
//
//   (await import('./odds.mjs')).odds()
export async function odds({random = 150, every = 10} = {}) {
  const {run, place, course, measure, game} = window.quantumGolf, {tee, slowest, fastest, steps, cx, cy} = run.meta;
  game.state = 'busy'; game.watching = false;
  // the chance of going in at every moment of one putt, angle in degrees
  const putt = async (speed, angle) => {
    const a = angle * Math.PI / 180, chance = [];
    place(tee, [speed * Math.cos(a), speed * Math.sin(a)]);
    for (let s = 0; s < steps; s += every) {
      if (await run.advance(every) > 2e-4) throw new Error('probability drifted');
      chance.push(measure(await run.read(run.input.q), run.absorbed, course, 0).chance);
    }
    return chance;
  };
  const top = c => Math.max(...c), mean = v => v.reduce((a, b) => a + b, 0) / v.length;
  let best = {chance: 0};
  for (const speed of [4, 6, 8, 9]) for (let angle = -8; angle <= 24; angle += 2) {
    const c = await putt(speed, angle), chance = top(c);
    if (chance > best.chance) best = {chance, speed, angle, step: every * (c.indexOf(chance) + 1)};
  }
  const level = await putt(fastest, 0), atCup = await putt(fastest, Math.atan2(cy - tee[1], cx - tee[0]) * 180 / Math.PI);
  const any = [], ahead = [];
  const speed = () => slowest + (fastest - slowest) * Math.random();
  for (let i = 0; i < random; i++) {
    any.push(mean(await putt(speed(), 360 * Math.random())));            // averaged over a random moment
    ahead.push(mean(await putt(speed(), 90 * Math.random() - 45)));
  }
  const error = v => Math.sqrt(mean(v.map(x => (x - mean(v)) ** 2)) / v.length);
  return {best, level: top(level), atCup: top(atCup), random: [mean(any), error(any)], randomAhead: [mean(ahead), error(ahead)]};
}
