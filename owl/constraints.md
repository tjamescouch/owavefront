# constraints

rules governing the stack, single-source physics, numerical verification, and browser presentation across `owavefront`.

## stack

- use Python 3.11+ with `selection-calculus>=1.5`, `numpy`, `scipy`, `pytest`, and `matplotlib` for offline solving, testing, and gallery image generation
- keep `viewer/` in plain ES modules (`.mjs`) and standalone HTML files with zero npm dependencies and zero JavaScript bundler
- use WebGPU for live wave stepping and point-cloud rendering (`index.html`, `repl.html`, `check.html`) and WebGL 2 with `EXT_color_buffer_float` for precomputed film playback (`film.html`)
- compile SEL to WGSL and dispatch plans exclusively through `sel2metal` (`emit --target wgsl --plan` natively in `live.py`, and the Emscripten WebAssembly `web/sel2metal.mjs` build in `repl.py`)

## single solver source

> Do not add a WebGPU compiler or a duplicate dynamics solver to this repository; `sel/schrodinger.sel` compiled by `sel2metal` is the single source of dynamics across Python tests, precomputed films, live WebGPU runs, and the REPL.

- parameterize `sel/setup.sel`, `sel/schrodinger.sel`, and `sel/ground.sel` in `examples/files/*/` rather than copying solver equations into example directories

## numerical conservation and verification

> Track `inside + absorbed` at every single time step; raise `Drift` immediately if `|inside + absorbed - 1|` reaches `1e-9` in float64 Python runs or stop execution if it exceeds `2e-4` in float32 WebGPU runs.

- verify every physical claim and every example gallery figure against an independent non-SEL reference (`reference.py` polar partial waves, exact Bessel boundary roots, or closed-form free Gaussian evolution)
- hold browser float32 execution in `check.html` within `1e-3` relative L2 wavefunction error of SEL's float64 solution at step `380` and within `1e-3` worst-case ledger drift over `720` steps

## presentation and serving

- keep `viewer/index.html` and `viewer/film.html` completely free of persistent on-screen chrome; show only the point cloud on black unless the user opens the `S` settings dialog
- bind the local preview HTTP server in `run.py` to `127.0.0.1` only and bypass hostname lookup on bind so local viewing never exposes external ports or triggers local-network discovery prompts
- refuse to output `_site/` in `site.py` whenever any viewer page, live run, REPL compiler asset, `flux-0.5` film, or `examples/files/film.mp4` clip is missing
