# owavefront

a 3d time-dependent schrödinger solver for the aharonov-bohm effect, rendered in the browser as a probability-density point cloud.

## components

- [solver](components/solver.md) - 2d and 3d quantum wave propagation, ring ground-state solver, and probability ledger
- [reference-oracle](components/reference-oracle.md) - independent analytical solutions and verified example gallery
- [browser-compiler](components/browser-compiler.md) - shader precompiler, in-tab program splitter, film exporter, and static site builder
- [point-cloud-viewer](components/point-cloud-viewer.md) - live gpu stepper, inverse-cdf point-cloud renderer, film player, repl, and parity checker

## behaviors

- [live-and-film-playback](behaviors/live-and-film-playback.md) - selecting, stepping, sampling, and falling back between live gpu evolution and precomputed 3d films
- [in-browser-repl-compile](behaviors/in-browser-repl-compile.md) - splitting, compiling, validating, and hot-swapping an edited solver program in the browser tab

## constraints

see [constraints.md](constraints.md)
