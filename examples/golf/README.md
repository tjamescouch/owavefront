# Quantum golf

One hole, played with an electron. The ball is a wave stepped live by this repo's solver:
putt it and it spreads, bends round the walls and goes through both gaps at once. Then
look, and it is found in one place, by chance. A good putt piles the odds up on the cup,
and the cup glows with the chance inside it right now.

![The wave passing both gaps on its way to the cup](golf.png)

**[Play](https://tjamescouch.github.io/owavefront/golf/)** ·
[watch it play itself](https://tjamescouch.github.io/owavefront/golf/?watch)

```sh
SEL2METAL=/path/to/sel2metal .venv/bin/python examples/golf/golf.py   # build, then play
.venv/bin/python examples/golf/golf.py                                # play what is built
```

Drag back and let go to putt: the drag sets the direction and the speed. Click or tap to
measure. With the keyboard, the arrows aim and set the speed, and space putts and
measures. One line at the foot of the page says what to do next. It needs WebGPU, and says so in a browser that has none.

`?watch` (or `--watch`) plays by itself, with the same pointer events a hand would send,
some putts careful and some not. The first click, touch or key takes over: it clears the
card and puts the ball on the tee, and plays nothing.

## The rules

- When you measure, the ball turns up in one place. The more wave there is at a place, the
  likelier it is to be there: twice the wave's strength, four times the chance. Nothing else
  counts, not your aim and not your last shot. Exactly, one grid point is drawn with
  probability

  ```math
  P(\text{point}) = |\psi|^2\, dV
  ```

  at the step you asked for. In the cup, you are in. On the fairway, the next putt starts there.
- The edges of the box absorb the wave. What they have taken is a place the ball can be:
  with that probability it is not found at all. Not found, or found past the dotted line
  or on the bank behind the cup, is out of bounds: the stroke counts and the ball goes back to where it was.
- The number after a shot is the chance it had of going in when it was measured.
- Nobody measures for 800 steps (11 s), or until 95% is gone: it is measured anyway.
- Every measurement makes a new ball: a Gaussian of width 0.75 where it was found, less any
  part of it inside a wall or across the wall from it. In front of a gap, the part that a
  straight line from the ball reaches through the gap stays.
- The bank is low. A slow ball bounces off it into the cup; at full speed much of the wave
  goes over the top, and is out of bounds.

The bright stripes in a moving ball are its wavefronts. They show which way it goes and how
fast (the closer together, the faster), and the ball can be found between them as easily as
on them: they show motion, not gaps. In the first version the stripes of a full-speed putt
passed a spot more than three times a second, which is a flash. Now the page turns the phase
of the whole wave as it draws it, which no measurement could ever notice, until the stripes
drift at half the rate of the slowest putt's, and it plays 72 steps a second in place of 96.
With reduced motion the stripes stand still and are fainter. The odds are untouched. Dark
lanes that lie along the motion, behind the two gaps for instance, are different: there the
wave through one gap cancels the wave through the other, and the ball really is seldom found
there.

The draw uses the browser's cryptographic random numbers and nothing else; `rules.mjs`
is the whole of it.

## How it is made

`golf.sel` and `course.sel` hold the walls, the cup and the putted ball. The step uses
`kinetic`, `turn`, `damp` and `prob` from [`sel/schrodinger.sel`](../../sel/schrodinger.sel)
as they are, the tables come from [`sel/setup.sel`](../../sel/setup.sel), and
[`viewer/solver.mjs`](../../viewer/solver.mjs) runs the kernels. The picture is its own
(`field.mjs`): `viewer/view.mjs` draws a cloud of points in 3D with its own clock and
camera, which shows no wavefronts and leaves no room for a drag to aim.

## What a putt is worth

From the tee, on the page's own kernels (`odds.mjs`; an M3 Ultra), each at its best moment
unless it says otherwise:

| Putt | Chance of going in |
| --- | --- |
| the best found: speed 6 of 4 to 9, 24° down | 35.9% |
| speed 6, straight at the cup | 35.4% |
| full speed, the best direction | 16.1% |
| full speed, straight at the cup | 15.6% |
| full speed, straight ahead | 10.2% |
| any speed, within 45° of the cup, at any moment | 3.5 ± 0.3% |
| any speed, any direction, at any moment | 0.7 ± 0.2% |

| Speed | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- |
| best chance | 21% | 32% | 36% | 28% | 23% | 16% |

So a well-played putt beats a careless one by 20 points, and most of that is speed and
timing. The aim is forgiving: at speed 6 anything from 16° to 30° down is within 3 points of
the best. The chance is above 20% for 1.9 s of the best putt.

`sweep.py` found this hole. It tries courses (walls, gaps, bank, cup and tee, never the rules
or the odds) and scores each by how far the best putt beats the careless ones. It takes the
tables from SEL and applies them to many putts at once, and a test holds it to SEL's own
flight; nothing in the game uses it.

## Is it right?

`tests/test_golf.py`; it needs `node` for the page's rules.

- **The draw.** 40,000 seeded draws from a solved wave against |ψ|², in blocks of cells and
  with the part the edges took: χ² is within 4 standard deviations. Three planted bugs
  (drawing from |ψ|, handing the lost part back, a slight nudge) are each caught.
- **The ledger.** Inside + lost stays at 1 within 1e-9 in float64, also for a putt fired
  into the edge. The page checks it at every step in float32 and stops if it is off by 2e-4.
- **The generator.** `uniform()` over 640,000 draws is even in its first bits and in later
  ones. Three skewed versions of it are each caught.
- **Another solver.** `tests/golf_apart.py` flies the best putt with Fourier transforms, on
  its own grid, from its own copy of the hole's numbers; it shares no code with the game. The
  chance in the cup is 35.6% there and 35.9% here, and at no moment do the two differ by more
  than 0.3 of a point. A planted pull towards the cup moves it by 6 points and walls of half
  the strength by 4 (27 with the bank), and the test fails for each.
- **The page.** `tests/golf_page.mjs` plays the page's own `game.mjs` in node. Forgetting what
  the edges took, a bent draw, a flattering number or glow, a putt aimed at the cup, and a ball
  put down anywhere but where the rules say are each caught.
- **What the page runs.** The kernels and tables handed to the page give SEL's own step, putt
  and sums; a pull hidden in `next`, a doubled `incup` and tables with half the walls are each
  caught. `tests/golf.test.mjs` flies the best putt in the built page in headless Chrome: after
  440 steps in float32 the wave is within 1.2 × 10⁻⁵ of SEL's and the chance within 0.001 of a point.
- **Flashing.** The same file plays the page on a clock of its own and counts, at every
  spot of 4 × 4 pixels, rises and falls of a tenth of full luminance. Nothing flashes more
  than three times in a second. Full-speed putts reach one or two, the worst of some 70 putts
  tried from all over the course two and a half, and autoplay at most two. Drawn and clocked
  as in the first version, a full-speed putt into the wall goes past three, and the test fails.
  It all takes a minute with a GPU. Without one it takes over an hour, so GitHub plays each
  part on a machine of its own, and publishes nothing unless they all pass.
- **The grid.** The fastest putt on cells ⅔ the size with half the time step: the chance in the
  cup differs by at most 0.28 of a point at any moment.
- **The edges.** They start 3 beyond the dotted line at the sides and 2.5 beyond it above and
  below. Over 480 putts from ten places, at speeds 4, 6 and 9 in all directions, against a box
  too big for anything to come back, they change the chance in the cup by at most 0.012 of a
  point, and the chance of landing on the fairway by at most 0.28. (An earlier version of this
  page gave 0.25 for the cup. That was wrong: a slow putt fired away from the cup gained 0.7.)

Not shown: how it runs on a phone's GPU, or in Safari or Firefox.
