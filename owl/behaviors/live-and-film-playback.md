# live-and-film-playback

browser session flow for resolving viewer preferences, running live WebGPU wave evolution or precomputed 3d film playback, and sampling the probability-density point cloud every frame.

## flow

1. viewer loads saved preferences (`run`, `mode`, `points`, `brightness`) from browser storage and overrides `run` when `?run=` is present in the URL.
2. if `index.html` opens while `mode` is `film`, or if requesting a WebGPU device returns `null`, the page redirects cleanly to `film.html?run=<run>`.
3. on the live path (`index.html`), the viewer fetches the selected run's metadata, packed float32 static tables, and `.wgsl` shaders/plans from [browser-compiler](../components/browser-compiler.md), uploads initial state `psi0`, and initializes `step = 0`, `inside = 1`, and `absorbed = 0`.
4. each animation frame on the live path accrues simulation steps at `96` steps/s (clamped to `0.1` s elapsed per frame and `8` steps per batch), dispatches the ledger and unitary step kernels sequentially, and reads back per-step `(inside, kept)` scalars asynchronously to accumulate `absorbed += inside - kept`.
5. for live point-cloud rendering, [point-cloud-viewer](../components/point-cloud-viewer.md) computes marginal cumulative densities, maps fixed per-point random seeds through inverse-CDF binary search, draws `round(points * inside)` additive quads into a half-float light target, and tone-maps to the screen.
6. once the simulation reaches step `720`, `t = 3.6` (unless pinned by `?step=N`), the stepper restores `psi0`, increments the run generation counter, and loops seamlessly from step `0` [partial: it restarts when the next batch would pass `720`, so a loop can end up to `7` steps early].
7. on the film path (`film.html`), the viewer fetches film metadata, streams gzipped uint8 square-root-amplitude frames in batches of `6`, and decompresses them in the browser.
8. each animation frame on the film path advances playback at `24` fps (or holds `?frame=N`), interpolates the two bracketing frames back to true probability density, builds cumulative `X`, `Y`, and `Z` marginal tables, and renders `round(points * left)` inverse-CDF points through the same tone-mapping curve; `left` is the probability in the film's interior, where the live path's `inside` counts the absorbing edges too. the film ends at step `680`, `t = 3.4`, and loops.

## failure modes

- WebGPU unavailable on `index.html`: viewer redirects automatically to `film.html?run=<run>` without displaying an error page.
- WebGL 2 or floating-point color buffer unavailable on `film.html`: film player surfaces an explicit capability error and halts startup [partial: the error reaches only the browser console, and the screen stays black].
- unknown `?run=` or missing run or film files: the page says what is missing [not-implemented: the screen stays black and only the console names the file].
- probability conservation drift on the GPU: if any mapped ledger step exceeds `|inside + absorbed - 1| > 2e-4` or produces `NaN`, the viewer logs the step and drift error and halts all further dispatches, leaving the last frame on screen [partial: the step logged is the last one dispatched, up to `23` past the one that drifted].
- GPU compute slower than display refresh: when more than `2` ledger readback batches are simultaneously in flight, the frame loop caps owed step debt at `8` and skips new dispatches until pending readbacks drain.
- film frames still downloading: if either bracketing frame is not yet decompressed, `film.html` holds film time without advancing or rendering corrupted partial data.
