# constraints

system-wide stack, single-source dynamics, dual-oracle verification, notation, and serving rules across owavefront.

## stack

- use python 3.11+ with `selection-calculus>=1.5`, `numpy`, `scipy`, `pytest`, and `matplotlib` for offline solving, testing, and gallery image generation
- keep `viewer/` in plain es modules (`.mjs`) and standalone html files with zero npm dependencies and zero javascript bundler
- use webgpu for live wave stepping and point-cloud rendering (`index.html`, `repl.html`, `check.html`) and webgl 2 with `EXT_color_buffer_float` for precomputed film playback (`film.html`)
- compile `.sel` programs to wgsl and dispatch plans exclusively through `sel2metal` (`emit --target wgsl --plan` natively in `live.py`, and the emscripten webassembly `web/sel2metal.mjs` bundle in `repl.py`)

## single solver source

> do not add a webgpu compiler or a duplicate dynamics solver to this repository; `sel/schrodinger.sel` compiled by `sel2metal` is the single source of dynamics across python tests, precomputed films, live webgpu runs, and the repl.

- parameterize `sel/setup.sel`, `sel/schrodinger.sel`, `sel/observables.sel`, `sel/live.sel`, and `sel/ground.sel` rather than duplicating solver or observable equations across example or test directories

## numerical conservation and verification

> track `inside + absorbed` at every single time step; raise an immediate drift error if `|inside + absorbed - 1|` reaches `1e-9` in float64 python runs or halt live stepping if it exceeds `2e-4` in float32 webgpu runs.

- verify every physical claim, observable (`psi`, `|psi|^2`, fringe phase, gauge-covariant probability current `J`, ehrenfest expectations `<r>` and `<p - A>`, and ring energies), and example gallery figure side-by-side against an independent non-`.sel` analytical reference (`reference.py` polar partial waves and bessel boundary roots, or closed-form free gaussian evolution)
- hold browser float32 execution in `check.html` within `1e-3` relative L2 wavefunction error of the float64 `.sel` solution at step `380` and within `2e-4` worst-case ledger drift over `720` steps, the live halt limit

## notation and documentation

- display an equivalent rendered `TeX` (` ```math ... ``` `) equation immediately above every Selection Calculus (` ```sel ... ``` `) code block in `README.md`, `owl/`, and `examples/`
- refer to the umbrella studio and engine as **Thoughtscape** (`https://github.com/tjamescouch/thoughtscape`)

## presentation and serving

- keep `viewer/index.html` and `viewer/film.html` free of persistent on-screen chrome; display only the point cloud on black unless the user opens the `S` settings dialog
- bind the local preview http server in `run.py` strictly to `127.0.0.1` without reverse-dns hostname lookups so local previewing never exposes external ports
- refuse to write `_site/` in `site.py` whenever any viewer page, live run, repl compiler asset, `flux-0.5` film, quantum golf bundle, or `examples/files/film.mp4` clip is missing
