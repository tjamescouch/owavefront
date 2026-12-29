# live-and-film-playback

how a browser session resolves settings, runs live gpu wave evolution or precomputed 3d film playback, and samples the probability-density point cloud each frame.

## flow

1. The viewer loads saved preferences (`run`, `mode`, `points`, `brightness`) from browser storage and overrides `run` if `?run=` is present in the URL.
2. If `index.html` opens while `mode` is `film`, or if requesting a high-performance gpu compute device returns `null`, the page redirects to `film.html?run=<run>`.
3. On the live path (`index.html`), the page fetches `live/<run>/meta.json`, `tables.bin`, and every target's `.wgsl` shader and `.json` plan, allocates gpu storage buffers, copies `psi0` into `q`, and initializes `step = 0`, `inside = 1`, and `absorbed = 0`.
4. Each animation frame on the live path accrues simulation steps at `96` steps/s (clamped to `0.1` s elapsed per frame and `8` steps per batch), dispatches `inside`, `kept`, and `next` kernels sequentially on `q`, and asynchronously maps back the per-step `(inside, kept)` pairs to update `absorbed += inside - kept`.
5. For rendering on the live path, the frame encodes `xsum`, `ysum` (and `zsum` when `nz > 1`), runs the inverse-cdf placement compute shader over fixed per-point random seeds, draws `round(points * inside)` additive quads into a floating-point light texture, and tone-maps the result to the screen.
6. When `run.step + n > meta.steps` (and `?step=` is not holding a fixed step), the live stepper copies the initial `psi0` buffer back into `q`, increments `era`, and restarts from step `0`.
7. On the film path (`film.html`), the page fetches `film/<name>/meta.json` (plus optional `film/films.json`), streams gzipped uint8 density frames `000.gz`..`<frames-1>.gz` in batches of `6`, and decompresses them in the browser.
8. Each animation frame on the film path advances film time at `24` fps (or holds `?frame=N`), rescales the two bracketing frames from uint8 square-root amplitude back to true density using `meta.left`, uploads cumulative `X`, `Y`, and `Z` running sums as float32 textures, and draws `round(points * left)` inverse-cdf points through the same additive floating-point tone-mapping curve.

## failure modes

- **No WebGPU support on `index.html`**: `openDevice()` resolves to `null` and the page replaces its location with `film.html?run=<run>` without showing an error screen.
- **No WebGL 2 or float color buffer on `film.html`**: the film viewer throws an explicit error (`this viewer needs WebGL 2` or `this viewer needs float render targets`) and halts startup.
- **Probability drift on the GPU**: if any mapped ledger entry has `|inside + absorbed - 1| > 2e-4` or `NaN`, `view.mjs` sets `stopped = true`, logs the step and drift magnitude to `console.error`, invokes `onStop`, and ceases further step dispatches.
- **GPU compute falls behind display refresh**: when more than `2` ledger readback batches are simultaneously pending (`waiting > 2`), the frame loop caps owed step debt at `8` and skips new dispatches until the queue drains.
- **Film frames still downloading**: if either bracketing frame `frames[i]` or `frames[i + 1]` is not yet decompressed, `film.html` skips drawing on that animation tick and waits without advancing film time `t`.
