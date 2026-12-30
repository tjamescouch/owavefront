# point-cloud-viewer

browser runtime that steps compiled wave kernels on the gpu, samples probability density into an interactive 3d point cloud, plays precomputed films, hosts an in-tab repl, and checks float32 parity against float64 reference snapshots.

## state

- gpu compute state: active wave buffer, static input tables, dispatch pipelines, run generation counter, current step index, and a 64-step asynchronous readback ledger tracking `inside`, `absorbed`, and worst conservation drift
- deterministic per-point random coordinates for up to `800,000` points (`400,000` default): uniform `[0, 1)^3` inverse-cdf seeds, sub-cell `[-0.5, 0.5)^3` jitter, and normal samples for 2d analytical `z` spreading
- orbit and zoom camera state (`yaw` initialized to `0.5`, `pitch` initialized to `0.1` and clamped to `[-1.57, 1.57]`, `zoom` clamped to `[0.25, 2.5]`)
- persisted browser preferences (`run`, `mode`, `points` in `{100000, 200000, 400000, 800000}`, `brightness` in `[0.25, 4]`) and persisted repl program text

## capabilities

- advance live gpu runs at `96` simulation steps per second (up to `8` steps per animation frame, pausing new dispatches whenever more than `2` ledger readback batches are pending) and loop cleanly after `720` steps unless pinned by `?step=N`
- place `round(points * inside)` particles directly from `|psi|^2` every frame by binary-searching cumulative marginal tables (`xsum`, `ysum`, and `zsum`, or exact free-gaussian `z` dispersion `sz * sqrt(1 + (step * dt / (2 * sz^2))^2)` when `nz = 1`) with sub-cell jitter
- accumulate additive point light in a half-float offscreen target and apply logarithmic blue-to-white tone mapping onto an opaque black canvas
- slice 3d volumetric wavefields interactively along arbitrary `XY`, `XZ`, `YZ`, or oblique cutting planes, rendering phase-colored complex amplitude (`arg(psi)` hue by `|psi|^2` luminance), probability-current streamlines `J = Im(psi* grad psi)`, and iso-density contour shells alongside the point cloud [not-implemented: 3d wavefields currently render exclusively through additive inverse-CDF point-cloud sampling without interactive volumetric cross-section planes or phase/flux-current overlays]
- fall back automatically from `index.html` to `film.html` when WebGPU is unavailable, streaming gzipped 3d film frames in batches of `6` and interpolating neighboring densities at `24` frames per second (or holding `?frame=N`) [partial: the settings dialog maps `full-3d` to `flux-0.5` and lists only `flux-0.5` and `flux-0`; custom flux films require `?film=flux-<F>` in the URL]
- toggle the minimal settings overlay with `S` (and close with `Esc`), keeping zero UI chrome on screen otherwise [partial: `repl.html` omits the `S` settings popup and fixes point capacity at `400,000` and unit brightness]
- edit, compile (`Ctrl+Enter` / `Cmd+Enter`), reset, and hot-swap full `.sel` solver programs in `repl.html` while keeping the last valid wave running on compile errors
- offer the precomputed film from `repl.html` when WebGPU is unavailable [not-implemented: the page names `film.html` in its status bar and stops]
- compare browser float32 wave states against float64 reference snapshots at step `380` and verify probability conservation across all `720` steps in `check.html`, which checks the three live runs by default and the repl's starting program only when `?run=` names `repl`

## interfaces

exposes:
- `viewer/index.html[?run=flux-0.5|flux-0|full-3d][&step=N]` - live WebGPU wave solver and point-cloud canvas
- `viewer/film.html[?run=...][&film=flux-<F>][&frame=N]` - precomputed 3d film player
- `viewer/repl.html` - split-screen `.sel` editor, in-tab compiler, and live point-cloud canvas
- `viewer/check.html[?run=flux-0.5,flux-0,full-3d,repl]` - automated browser float32 parity and ledger drift verification page

depends on:
- [browser-compiler](browser-compiler.md) for precompiled `live/`, `repl/`, and `film/` bundles and in-tab `.sel` compilation

## invariants

- `?run=` in the URL query string always overrides any `run` persisted in browser storage
- live stepping halts immediately if `|inside + absorbed - 1| > 2e-4` or `NaN` at any step [partial: the ledger is read back asynchronously, so up to `3` batches of `8` steps are already dispatched; the step reported is the last one dispatched, not the one that drifted; drift in batches still in flight when the loop restarts is discarded unseen]
- step batches exceed neither `64` steps per call nor active run generation boundaries: stale asynchronous readbacks from a reset or destroyed run are discarded
- `check.html` reports `PASS` only when relative L2 state error against the float64 solver at step `380` is `< 1e-3` and worst-case ledger drift across `720` steps is at most `2e-4`, the same shared constant at which live stepping halts [partial: the page still passes any drift under `1e-3`, and each page has its own number]
- on an M3 Ultra all four runs pass with state error below `1e-5` and ledger drift below `2e-5`
- `96` steps per second needs a gpu step of at most `10.4` ms: an M3 Ultra takes `0.4` ms for the 2d runs and `7.7` ms for `full-3d`; a slower gpu plays slower, never with skipped steps
- 2d runs treat `z` as endless, while `full-3d` has absorbing edges and walls at `z = ±7`: the density along `z` differs by at most `1%` of its peak through step `720`
- per-point random coordinates remain fixed across frames so particles flow smoothly with probability density without resampling flicker
