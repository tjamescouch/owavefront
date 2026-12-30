# quantum-golf

one-hole browser game whose ball is a live 2d electron wave: a drag putts it, a click or tap measures it, and it is found at one place drawn from `|psi|^2`.

## state

- course tables made in float64 from `.sel`: a wall with two gaps, a low parabolic bank behind the cup, `0`/`1` masks for the cup and the fairway
- the ball's position, the strokes of the hole so far, and the chance the last shot had
- the wave, its step, and the `inside`/`absorbed` ledger kept by the live stepper

## capabilities

- putt by dragging back and letting go with mouse or touch, the drag setting direction and speed between `4` and `9`, or by arrow keys and space
- step the wave at `72` steps/s and measure it at the moment of a click, tap or space, or after `800` steps (`11` s), or once `95%` of it has been absorbed
- show after each shot the chance it had of going in, labelled `chance in the cup`, with one mark per stroke
- make the cup glow with the chance inside it at the current step
- say in one line at the foot of the page what to do next: `Drag back and let go`, then `Tap when the cup glows brightest`, or the keys for somebody using them; beside it only a link to how it works, and `autoplay` in watch mode
- show a drag up to speed `6` until the first putt, and start the keyboard's aim at speed `6`
- draw the wave's phase turned as a whole so that the stripes drift slowly at any speed, fade them while the aim moves, and hold them still and fainter under reduced motion; the wave and the draw do not change
- play itself under `?watch` through the same pointer events a player sends, careful and careless putts mixed, until any trusted click, touch or key takes over, which clears the card and tees the ball up but plays nothing
- report in plain words when WebGPU is missing, the build does not load, or the device is lost

## interfaces

exposes:
- `viewer/golf/index.html[?watch]` - the game, built and served like the live runs
- `python examples/golf/golf.py [--build-only] [--watch] [--port P] [--no-open]` - compile the hole and serve it on loopback
- `python examples/golf/sweep.py [--set NAME=VALUE ...] [--search SECONDS]` - score a hole by many putts at once, for choosing the course only

depends on:
- [solver](solver.md) for the kinetic step, damping, probability and tables, used unchanged
- [browser-compiler](browser-compiler.md) for lowering `.sel` to wgsl and packing tables
- [point-cloud-viewer](point-cloud-viewer.md) for the webgpu stepper and its ledger

## invariants

- a measurement draws one grid point with probability `|psi|^2 dV`, or none with the absorbed probability, from the browser's cryptographic generator; nothing else enters the draw
- a ball not found, or found off the fairway, is out of bounds: the stroke counts and the next putt starts from the same place
- the shown chance is the probability in the cup mask that the draw itself uses, at the measured step
- draws match `|psi|^2` within `4` standard deviations of chi-squared over `40,000` seeded draws, and a sampler that draws from `|psi|`, returns the lost part or is nudged by `u^0.9` fails that test
- the browser's generator is even in its leading and later bits over `640,000` draws, and `u^0.8`, `u^1.02` and `0.99u` fail that test
- the fastest putt's chance changes by less than `1` percentage point at any moment on cells two thirds the size with half the time step
- the best putt's chances in the cup and on the fairway stay within `1` percentage point, at every tenth step, of a test-only fourier solver that shares no code or numbers with the game; a pull towards the cup or walls of half the strength fails that test
- absorbing edges change the chance in the cup by less than `0.1` percentage points and the chance on the fairway by less than `0.5`, over `480` putts from ten lies in all directions at speeds `4`, `6` and `9`
- a new ball beside a solid wall, `2` or more from a gap's end, has less than `0.0001` of its probability across it; nearer, what a straight line through the gap reaches stays: up to `0.14` just past the gap's end, more in front of it
- from the tee the best putt beats a full-speed putt at the cup or straight ahead by at least `10` percentage points at its best moment, and full speed is not the best speed
- the kernels and tables handed to the page give the `.sel` putt, step and sums within `1e-9` in float64, and the built page's best putt stays within `1e-3` relative L2 of the `.sel` wave and `1e-4` of its chances over `440` steps
- no spot of `4 x 4` pixels at `1280 x 800` rises and falls by `0.1` of full luminance more than `3` times in any second, in flight at any allowed putt, nor more than `2` times in the hint, in autoplay or in flight under reduced motion
- the ball lies where it was found, or where it was putted from when out, and flies the way it was dragged
- course choices change walls, cup and tee only, never the rules or the draw
- the page stops with a message if `|inside + absorbed - 1|` exceeds `2e-4`

## perceptions

- the game is fun to people who are not told how to play it. [partial: built, not yet judged]
  - judges: 20 people who have not seen it, half of them on a phone
  - asked: after five minutes alone with it, "would you play another hole?"
  - passes: 14 or more say yes, and 16 or more putt within 20 seconds without help
