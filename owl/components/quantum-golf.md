# quantum-golf

one-hole browser game whose ball is a live 2d electron wave: a drag putts it, a click or tap measures it, and it is found at one place drawn from `|psi|^2`.

## state

- course tables made in float64 from `.sel`: walls with two gaps, a parabolic bank with the cup at its focus, `0`/`1` masks for the cup and the fairway
- the ball's position, the strokes of the hole so far, and the chance the last shot had
- the wave, its step, and the `inside`/`absorbed` ledger kept by the live stepper

## capabilities

- putt by dragging back and letting go with mouse or touch, the drag setting direction and speed between `4` and `9`, or by arrow keys and space
- step the wave at `96` steps/s and measure it at the moment of a click, tap or space, or after `800` steps, or once `95%` of it has been absorbed
- show after each shot the chance it had of going in, with one mark per stroke, and no other word on the screen except `autoplay` in watch mode
- play itself under `?watch` through the same pointer events a player sends, careful and careless putts mixed, until any trusted click, touch or key hands over control
- report in plain words when WebGPU is missing, the build does not load, or the device is lost
- be fun to people who are not told how to play it [not-implemented: nobody but its author has judged the prototype]

## interfaces

exposes:
- `viewer/golf/index.html[?watch]` - the game, built and served like the live runs
- `python examples/golf/golf.py [--build-only] [--watch] [--port P] [--no-open]` - compile the hole and serve it on loopback

depends on:
- [solver](solver.md) for the kinetic step, damping, probability and tables, used unchanged
- [browser-compiler](browser-compiler.md) for lowering `.sel` to wgsl and packing tables
- [point-cloud-viewer](point-cloud-viewer.md) for the webgpu stepper and its ledger

## invariants

- a measurement draws one grid point with probability `|psi|^2 dV`, or none with the absorbed probability, from the browser's cryptographic generator; nothing else enters the draw
- a ball not found, or found off the fairway, is out of bounds: the stroke counts and the next putt starts from the same place
- the shown chance is the probability in the cup mask that the draw itself uses, at the measured step
- draws match `|psi|^2` within `4` standard deviations of chi-squared over `40,000` seeded draws, and a sampler that draws from `|psi|`, returns the lost part or is nudged by `u^0.9` fails that test
- the fastest putt's chance changes by less than `1` percentage point at any moment on cells two thirds the size with half the time step
- absorbing edges change the slowest putt's chance by less than `0.3` percentage points and its probability on the fairway by less than `4`
- the page stops with a message if `|inside + absorbed - 1|` exceeds `2e-4`
