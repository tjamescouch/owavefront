# point-cloud-viewer

browser runtime that steps compiled wave kernels on the gpu, samples probability density into an interactive 3d point cloud, plays precomputed films, hosts an in-tab repl, and checks float32 parity against float64 reference snapshots.

## state

- gpu compute state (`q`, static input tables, dispatch pipelines, generation `era`, current `step`, and a 64-step readback ledger tracking `inside`, `absorbed`, and `worst` probability error)
- fixed per-point random coordinates for up to `800,000` points (`400,000` default): uniform `(u_x, u_y, u_z)` in `[0, 1)^3`, sub-cell jitter in `[-0.5, 0.5)^3`, and a standard-normal sample for 2d analytical `z` spreading
- orbit and zoom camera state (`yaw` starting at `0.5`, `pitch` starting at `0.1` and clamped to `[-1.57, 1.57]`, `zoom` clamped to `[0.25, 2.5]`)
- persisted browser settings (`owavefront-settings`: `run`, `mode`, `points` in `{100000, 200000, 400000, 800000}`, `brightness` in `[0.25, 4]`) and persisted repl source (`owavefront-repl-program`)

## capabilities

- advance live gpu runs at `96` simulation steps per second (up to `8` steps per animation frame, pausing new dispatches whenever more than `2` ledger readbacks are in flight) and reset to step `0` after `meta.steps` (`720` default) unless pinned by `?step=N`
- place `round(points * inside)` particles directly from `|psi|^2` every frame by binary-searching cumulative marginal tables `xsum`, `ysum`, and `zsum` (or exact free-gaussian width `sz * sqrt(1 + (step * dt / (2 * sz^2))^2)` when `nz = 1`) plus cell-wide jitter
- accumulate additive point light in a half-float offscreen target and apply logarithmic blue-to-white tone mapping onto an opaque black canvas
- redirect automatically from `index.html` to `film.html` when gpu compute is unavailable, streaming gzipped 3d film frames in batches of `6` and blending unnormalized neighboring-frame densities at `24` frames per second (or holding `?frame=N`) [partial: the settings menu maps `full-3d` to `flux-0.5` and lists only `flux-0.5` and `flux-0`; custom flux films require `?film=flux-<F>` in the URL]
- open and close the minimal settings overlay with `S` (and close with `Esc`), keeping zero UI chrome on screen otherwise [partial: `repl.html` does not mount the `S` settings popup and fixes capacity at `400,000` points and unit brightness]
- edit, compile (`Ctrl+Enter` / `Cmd+Enter`), reset, and hot-swap full solver programs in `repl.html` while keeping the last valid wave running on compile errors [not-implemented: `repl.html` requires gpu compute and has no precomputed film fallback]
- compare browser float32 wave states against float64 reference snapshots at step `380` and verify probability conservation across all `720` steps in `check.html`

## interfaces

exposes:
- `viewer/index.html[?run=flux-0.5|flux-0|full-3d][&step=N]` - live gpu wave solver and point-cloud canvas
- `viewer/film.html[?run=...][&film=flux-<F>][&frame=N]` - precomputed 3d film player
- `viewer/repl.html` - split-screen solver editor, in-tab compiler, and live point-cloud canvas
- `viewer/check.html[?run=flux-0.5,flux-0,full-3d,repl]` - automated browser parity and ledger drift test page
- `openDevice()`, `openRun(device, base)`, `buildRun(device, meta, tables, sources)` (`viewer/solver.mjs`) - gpu stepper lifecycle and ledger readback API
- `createView(device, canvas, options)` (`viewer/view.mjs`) - point-cloud renderer and frame loop controller

depends on:
- [browser-compiler](browser-compiler.md) - consumes `viewer/live/`, `viewer/repl/`, and `viewer/film/` artifacts and calls `compileProgram` in `repl.html` and `check.html`

## invariants

- `?run=` in the page query string always overrides any `run` persisted in browser storage
- live stepping stops immediately and invokes `onStop` if `|inside + absorbed - 1| > 2e-4` or `NaN` at any step
- `advance(n)` rejects batch sizes greater than `64` and discards readback results belonging to a superseded `era` after `reset()` or `destroy()`
- `check.html` reports `PASS` for a run only when relative L2 state error against the float64 solver at step `380` is `< 1e-3` and worst-case ledger drift across `720` steps is `< 1e-3`
- per-point random numbers remain fixed across frames so points move continuously with probability flow without resampling flicker
