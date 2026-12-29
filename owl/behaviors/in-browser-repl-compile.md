# in-browser-repl-compile

how `repl.html` partitions an edited solver program, evaluates static tables in float64, compiles step kernels to gpu shaders, and swaps the live simulation without interrupting valid playback on errors.

## flow

1. On load, `repl.html` requests a gpu compute device, imports the in-tab compiler module, loads the default `repl/program.sel` text, restores any user-edited program persisted in the browser, and triggers an initial compile.
2. When the user clicks `Run`, clicks `Reset`, or presses `Ctrl+Enter` / `Cmd+Enter`, the page disables `Run`, persists the editor buffer in the browser, and passes the source string to `compileProgram`.
3. `compileProgram` parses top-level symbol definitions and verifies that `psi0`, `next`, `inside`, `kept`, `xsum`, `ysum`, `nx`, `ny`, `nz`, `Lx`, `Ly`, `Lz`, `dt`, and `sz` are defined.
4. `compileProgram` evaluates scalar grid and timing parameters (`DRAWN` plus optional `film`, defaulting to `720`) in float64 and requires `zsum` whenever `nz > 1`.
5. `tablesFor` walks the dependency graph of the step targets, marking `q` and every non-function symbol that transitively reads `q` as state-dependent, and collects all remaining referenced non-function values as static tables.
6. `compileProgram` verifies `psi0` does not depend on `q`, evaluates all static tables and `psi0` once in float64 in the tab, and checks that `psi0` has `2 * nx * ny * nz` elements.
7. `withoutDefinitions` removes the static table definitions and `q` from the program text, binds the float64 table outputs and `psi0` as external data inputs, and compiles each step target (`next`, `inside`, `kept`, `xsum`, `ysum`, and optional `zsum`) to gpu shader code and a buffer execution plan.
8. `repl.html` converts the tables and `psi0` to float32 buffers, builds GPU pipelines via `buildRun`, awaits completion of queued GPU setup work to catch asynchronous shader errors, swaps the new run into the point-cloud viewer, destroys the old run's GPU buffers, and displays table/kernel timing metrics in `#status`.

## failure modes

- **WebGPU unavailable**: `repl.html` displays `This page needs WebGPU, and this browser has none. The film is at film.html.` in `#status` and aborts initialization.
- **Missing `viewer/repl/` compiler bundle**: if `./repl/sel2metal.mjs` fails to import, `repl.html` displays `The compiler is missing: run repl.py first (see the README).` in `#status` and halts.
- **Syntax, missing symbol, or shape error**: `compileProgram` throws `ProgramError` naming the offending symbol or tensor shape; `#status` turns red with the error text while the previously compiled wave continues running and rendering on the canvas.
- **Uncaptured WebGPU validation error during pipeline build**: `device.onuncapturederror` records the message, `compile()` aborts before replacing `run`, and the prior valid simulation stays active.
- **Runtime probability drift in an edited program**: if a user edit breaks unitarity and `|inside + absorbed - 1|` exceeds `2e-4`, `onStop` appends the step and ledger error to `#status` in red and halts stepping.
