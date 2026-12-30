# browser-compiler

build and in-tab compilation pipeline turning `.sel` wave programs into gpu compute bundles, interactive repl assets, precomputed 3d films, and the deployable static site.

## state

- precompiled live run bundles (`viewer/live/{flux-0.5,flux-0,full-3d}/`), each containing run metadata, packed little-endian float32 static tables, per-target `.wgsl` shaders and execution plans, and a float64 step-`380` reference snapshot
- interactive repl assets (`viewer/repl/`), holding the WebAssembly `.sel` compiler bundle, default `program.sel` source, and step-`380` reference snapshot
- precomputed 3d film bundles (`viewer/film/flux-<flux>/`), holding film metadata and `171` gzip-compressed uint8 square-root-amplitude interior density frames (`4` solver steps apart, steps `0` to `680`)
- assembled static site output (`_site/`) containing viewer pages, `live/`, `repl/`, `film/`, `film.mp4`, and `.nojekyll`

## capabilities

- precompile `flux-0.5` (2d), `flux-0` (2d), and `full-3d` (3d) runs into gpu compute shaders, buffer dispatch plans, float32 input tables, and step-`380` parity snapshots
- stage the in-browser compiler module, default `program.sel`, and step-`380` parity snapshot into `viewer/repl/`
- partition an edited solver program inside the browser tab by separating symbols that transitively depend on wave state from static tables, evaluating static tables and initial state once in float64, and compiling each step target to gpu shaders and buffer dispatch plans
- solve a 3d `176 x 154 x 56` wave evolution into a `.part` staging directory, keep only the interior `|x| < 12`, `|y| < 10`, `|z| < 5` clear of the absorbing edges, compress normalized square-root density frames, atomically rename on completion, and serve `viewer/` locally on `127.0.0.1`
- verify that every required viewer page, live run, repl asset, `flux-0.5` film, and `film.mp4` recording exists before writing `_site/`

## interfaces

exposes:
- `python live.py` - precompile live WebGPU runs
- `python repl.py` - stage in-browser REPL compiler assets
- `python run.py [--flux F] [--port P] [--solve-only] [--no-open]` - solve precomputed film if missing and serve `viewer/` on loopback
- `python site.py [--out DIR]` - verify artifacts and assemble `_site/`
- in-browser program partitioner and WGSL compiler returning metadata, float32 static tables, shader plans, and compile timing

depends on:
- an external `sel2metal` with `emit --target wgsl --plan`, named by `SEL2METAL` or found on `PATH`, and its WebAssembly build exporting `emit()`, named by `SEL2METAL_WEB`; `live.py` and `repl.py` exit naming the missing piece, and the published site pins one `sel2metal` commit
- [solver](solver.md) for float64 initial tables, 3d film evolutions, and step-`380` reference snapshots

## invariants

- in-browser compilation rejects any program missing required grid, time-step, initial-wave, ledger, or marginal-sum definitions (`psi0`, `next`, `inside`, `kept`, `xsum`, `ysum`, `nx`, `ny`, `nz`, `Lx`, `Ly`, `Lz`, `dt`, `sz`, and `zsum` when `nz > 1`)
- in-browser compilation rejects any program whose initial wave `psi0` depends on evolving state or has element count other than `2 * nx * ny * nz`
- a film frame holds density within `0.4%` of that frame's peak
- interrupted film solves remain in `<name>.part` staging directories and are never listed in `films.json` or served as complete films
- `run.py` binds exclusively to `127.0.0.1` without reverse-DNS lookups
- `site.py` exits non-zero without writing `_site/` whenever any required artifact is missing
