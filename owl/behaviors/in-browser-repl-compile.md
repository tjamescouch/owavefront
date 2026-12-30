# in-browser-repl-compile

how `repl.html` partitions an edited `.sel` solver program, evaluates static tables in float64, compiles step kernels to WebGPU shaders, and hot-swaps the live simulation without interrupting active playback on errors.

## flow

1. on load, `repl.html` acquires a WebGPU device, loads the in-tab compiler module from [browser-compiler](../components/browser-compiler.md), populates the editor from persisted browser storage or default `repl/program.sel`, and runs an initial compile.
2. when the user triggers `Run`, `Reset`, or `Ctrl+Enter` / `Cmd+Enter`, the page persists the editor text and submits the `.sel` source to the in-tab compiler.
3. the compiler parses top-level symbol definitions and verifies that all required grid, time-step, initial-wave, state-update, ledger, and marginal-density targets are defined (`zsum` required whenever `nz > 1`).
4. dependency analysis partitions the program into evolving state symbols (anything transitively reading wave state) and static tables, and verifies that initial state `psi0` does not depend on evolving wave state.
5. static tables and `psi0` are evaluated once in float64 inside the tab, checking that `psi0` contains `2 * nx * ny * nz` elements.
6. static definitions are stripped from the step program, bound as external float32 buffer inputs, and each per-step target (`next`, `inside`, `kept`, `xsum`, `ysum`, and optional `zsum`) is lowered to WGSL shader code and a buffer execution plan.
7. [point-cloud-viewer](../components/point-cloud-viewer.md) builds the new WebGPU pipelines, awaits device queue completion to catch asynchronous shader validation errors, atomically swaps the new run onto the canvas, releases the previous run's GPU buffers, and reports table and kernel compile timings in the status bar.

## failure modes

- WebGPU unavailable: `repl.html` reports that live compilation requires WebGPU, points the user to `film.html`, and halts initialization.
- missing `viewer/repl/` compiler bundle: page reports that the REPL compiler asset is missing (`run repl.py first`) and halts cleanly.
- syntax, missing-symbol, or tensor-shape error: compiler surfaces a named diagnostic identifying the offending symbol or shape in the status bar while the previously compiled wave continues evolving on the canvas.
- asynchronous WebGPU pipeline validation error: uncaptured error handler aborts the hot-swap before replacing the active run so the prior valid simulation stays live.
- runtime unitarity drift in an edited program: if a user edit causes `|inside + absorbed - 1| > 2e-4`, the viewer halts stepping and displays the offending step and drift magnitude in the status bar [partial: the step shown is the last one dispatched, up to `23` past the one that drifted].
