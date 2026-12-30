# Quantum golf

One hole, played with an electron. The ball is a wave stepped live by this repo's solver:
putt it and it spreads, bends round the walls and goes through both gaps at once. Then
look, and it is found in one place, by chance. A good putt piles the odds up on the cup.

![The wave passing both gaps on its way to the cup](golf.png)

**[Play](https://tjamescouch.github.io/owavefront/golf/)** ·
[watch it play itself](https://tjamescouch.github.io/owavefront/golf/?watch)

```sh
SEL2METAL=/path/to/sel2metal .venv/bin/python examples/golf/golf.py   # build, then play
.venv/bin/python examples/golf/golf.py                                # play what is built
```

Drag back and let go to putt: the drag sets the direction and the speed. Click or tap to
measure. With the keyboard, the arrows aim and set the speed, and space putts and
measures. It needs WebGPU, and says so in a browser that has none.

`?watch` (or `--watch`) plays by itself, with the same pointer events a hand would send,
some putts careful and some not, until somebody clicks, touches or presses a key.

## The rules

- A measurement draws one grid point with probability |ψ|² dV, at the step you asked for.
  In the cup, you are in. On the fairway, the next putt starts there.
- The edges of the box absorb the wave. What they have taken is a place the ball can be:
  with that probability it is not found at all. Not found, or found past the dotted line,
  is out of bounds: the stroke counts and the ball goes back to where it was.
- The number after a shot is the chance it had of going in when it was measured.
- Nobody measures for 800 steps (8 s), or until 95% is gone: it is measured anyway.
- Every measurement makes a new ball: a Gaussian of width 0.75 where it was found, less
  any part of it inside a wall.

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

From the tee, on the page's own kernels (`odds.mjs`; an M3 Ultra):

| Putt | Chance of going in |
| --- | --- |
| the best found: full speed, 8° up, at the best moment | 31.5% |
| full speed straight at the cup, at the best moment | 30.7% |
| full speed straight ahead, at the best moment | 28.6% |
| any speed, within 45° of ahead, at any moment | 2.3 ± 0.2% |
| any speed, any direction, at any moment | 0.6 ± 0.1% |

The best moment is just after the wave bounces off the bank behind the cup, whose focus is
the cup; the first pass is worth about 13%. The aim is forgiving (anything from 2° to 18°
is within 3 points of the best) and the timing is not: the chance is above 20% for 0.7 s.
From beyond the wall the best putts are worth 60 to 80%.

## Is it right?

`tests/test_golf.py`; it needs `node` for the page's rules.

- **The draw.** 40,000 seeded draws from a solved wave against |ψ|², in blocks of cells and
  with the part the edges took: χ² is within 4 standard deviations. Three planted bugs
  (drawing from |ψ|, handing the lost part back, a slight nudge) are each caught.
- **The ledger.** Inside + lost stays at 1 within 1e-9 in float64, also for a putt fired
  into the edge. The page checks it at every step in float32 and stops if it is off by 2e-4.
- **The grid.** The fastest putt on cells ⅔ the size with half the time step: the chance in
  a smooth-rimmed cup is 0.2719 against 0.2715. In the game's cup, whose rim is made of
  cells, the most it differs at any moment is 0.4 of a percentage point (0.6 over a wider
  set of putts).
- **The edges.** They absorb slow waves badly, so they are 5 wide here, softer than the
  film's, and the slowest putt is 4. Against a box too big for anything to come back, over
  putts from four places in twelve directions at three speeds, the chance in the cup
  changes by at most 0.25 of a point, and where a missed ball lands by at most 3 points.

The sweeps over many putts were made with a separate numpy/torch copy of the same scheme
that is not kept here; the tests repeat one case of each in SEL.

Not shown: how it runs on a phone's GPU, or in Safari or Firefox.
