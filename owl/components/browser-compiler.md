# browser-compiler

build and in-tab compilation pipeline that turns solver programs into gpu compute bundles, interactive repl assets, precomputed 3d films, and the static site.

## state

- precompiled live run directories (`viewer/live/{flux-0.5,flux-0,full-3d}/`), each holding `meta.json`, packed little-endian float32 `tables.bin`, per-target `.wgsl` shaders and `.json` execution plans, and a float64-solved `check.bin` snapshot at step `380`
- interactive repl directory (`viewer/repl/`), holding the in-browser compiler module, default `program.sel` source (`720`-step `FLAT` parameters concatenated with `setup.sel`, `schrodinger.sel`, and `live.sel`), and step-`380` reference `check.bin` / `check.json`
- precomputed 3d film directories (`viewer/film/flux-<flux>/`), holding `meta.json` and `171` gzip-compressed uint8 amplitude-scaled interior density frames (`000.gz`..`170.gz`, `4` solver steps apart)
- assembled static site directory (`_site/`) containing viewer pages, `live/`, `repl/`, `film/` (with `films.json`), `film.mp4`, and `.nojekyll`

## capabilities

- precompile `flux-0.5` (2d), `flux-0` (2d), and `full-3d` (3d) runs into gpu compute shaders, buffer dispatch plans, float32 input tables, and step-`380` parity snapshots [partial: requires an external `sel2metal` binary supporting `emit --target wgsl --plan`; compiler binary is not bundled in this repository]
- stage the in-browser compiler module, default `program.sel`, and step-`380` parity snapshot into `viewer/repl/` [partial: requires an external `sel2metal` web build exporting in-page `emit()`]
- analyze a full solver program in the browser tab, separating definitions that depend on state `q` from static tables, evaluating static tables and `psi0` once in float64, stripping static definitions from the step source, and compiling step targets (`next`, `inside`, `kept`, `xsum`, `ysum`, and `zsum` when `nz > 1`) to gpu kernels
- solve a 3d `SOLID` (`176 x 154 x 56`) wave evolution into a `.part` staging directory, strip the absorbing boundary margins, compress normalized square-root density frames, atomically rename on completion, and serve `viewer/` on `127.0.0.1`
- validate that every required viewer file, live run, repl asset, `flux-0.5` film, and `film.mp4` recording exists before writing `_site/`

## interfaces

exposes:
- `python live.py` - build `viewer/live/{flux-0.5,flux-0,full-3d}` using `SEL2METAL`
- `python repl.py` - build `viewer/repl/` using `SEL2METAL_WEB`
- `python run.py [--flux F] [--port P] [--solve-only] [--no-open]` - compute `viewer/film/flux-<F>` if missing and serve `viewer/` at `http://127.0.0.1:<P>/film.html`
- `python site.py [--out DIR]` - verify artifacts and assemble the static site into `DIR` (default `_site/`)
- `compileProgram(source, sel, {say})` (`viewer/repl.mjs`) - compile an edited program string in the browser into `{meta, tables, sources, report}`

depends on:
- [solver](solver.md) - evaluates initial tables, `psi0`, 3d film frames, and float64 step-`380` reference wavefunctions

## invariants

- `compileProgram` rejects any program missing `psi0`, `next`, `inside`, `kept`, `xsum`, `ysum`, `nx`, `ny`, `nz`, `Lx`, `Ly`, `Lz`, `dt`, `sz` (or `zsum` when `nz > 1`)
- `compileProgram` rejects any program where `psi0` transitively depends on `q` or whose `psi0` length differs from `2 * nx * ny * nz`
- interrupted film solves stay in `<name>.part` and are never listed in `films.json` or served as finished films
- `run.py` binds strictly to `127.0.0.1` without triggering reverse-dns network lookups
- `site.py` exits non-zero without writing `_site/` whenever any required live run, repl file, `flux-0.5` film, viewer module, or `film.mp4` clip is absent
