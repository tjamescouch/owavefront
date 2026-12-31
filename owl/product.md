# owavefront

browser-native 3d time-dependent schrödinger wave-propagation solver for the aharonov-bohm effect, rendered as an inverse-cdf probability-density point cloud.

## components

- [solver](components/solver.md) - 2d and 3d quantum wave propagation, gauge-covariant current and ehrenfest observables, ring ground-state solver, and probability ledger
- [reference-oracle](components/reference-oracle.md) - independent analytical partial-wave state, current, and expectation oracles, bessel-root ring energies, and verified example gallery
- [browser-compiler](components/browser-compiler.md) - shader precompiler, in-tab program splitter, film exporter, and static site builder
- [point-cloud-viewer](components/point-cloud-viewer.md) - live gpu stepper, inverse-cdf point-cloud renderer, volumetric slicer, film player, repl, and parity checker
- [quantum-golf](components/quantum-golf.md) - one-hole game played with a live wave, measured by an unbiased draw from it

## behaviors

- [live-and-film-playback](behaviors/live-and-film-playback.md) - selecting, stepping, sampling, and falling back between live gpu evolution and precomputed 3d films
- [in-browser-repl-compile](behaviors/in-browser-repl-compile.md) - splitting, compiling, validating, and hot-swapping an edited solver program in the browser tab

## constraints

see [constraints.md](constraints.md)
