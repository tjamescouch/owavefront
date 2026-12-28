"""Get the REPL page ready: the sel2metal module it compiles with, and the program it opens with.

    SEL2METAL_WEB=/path/to/sel2metal/web python repl.py     # writes viewer/repl/

The page (viewer/repl.html) compiles SEL to WebGPU in the tab with sel2metal's
WebAssembly module, built in sel2metal by `make WASM=1 web`. It needs a module
with `emit` (sel2metal's web/sel2metal.mjs exports emit, setData, definitions).
The program it opens with is the film's: FLAT's numbers, then sel/setup.sel,
sel/schrodinger.sel and sel/live.sel, unchanged.
"""
import json
import os
import pathlib
import shutil

import numpy as np

import owave

MODULE = ["sel2metal.mjs", "sel2metal-wasm.mjs", "sel2metal-wasm.wasm", "THIRD-PARTY-NOTICES.md"]
FILM = 720                                     # time steps before the film starts again, as live.py
CHECK_AT = 380                                 # the step check.html?run=repl compares, as live.py

HEADER = """\
-- The owavefront REPL. Edit anything here and press Ctrl+Enter (Cmd+Enter): the
-- page compiles the program to WebGPU in this tab and plays it from the start.
--
-- What the page reads from the program:
--   psi0        the first state, [2, nx, ny, nz]: real and imaginary parts
--   next        one time step of the state q
--   inside, kept    the probability in the box before and after the edges damp
--               it (the ledger: the page stops the film if inside + absorbed
--               leaves 1 by more than 2e-4)
--   xsum, ysum, zsum   running sums of |q|^2 the point cloud is drawn from
--               (zsum only when nz > 1)
--   nx ny nz Lx Ly Lz dt sz, and film (steps before it starts again)
-- Everything the step reads that does not depend on q (the propagators, the
-- potential, the absorber, ...) is computed once, in float64 in this tab, and
-- handed to the step kernels as data; the step kernels run in float32 on the GPU.
"""


def number(v):
    return str(int(v)) if float(v).is_integer() and isinstance(v, int) else repr(float(v))


def program():
    p = owave.FLAT
    lines = [HEADER, "-- the grid, the box, the time step, the flux, the tube, the absorber and the packet"]
    lines += [f"{k} = {number(v)}" for k, v in p.items() if k != "steps"]
    lines += [f"film = {FILM}", ""]
    for f in ("setup.sel", "schrodinger.sel", "live.sel"):
        lines += [f"-- sel/{f}", (owave.HERE / "sel" / f).read_text().rstrip(), ""]
    return "\n".join(lines)


if __name__ == "__main__":
    web = os.environ.get("SEL2METAL_WEB")
    if not web:
        raise SystemExit("set SEL2METAL_WEB to sel2metal's web/ folder (after `make WASM=1 web`)")
    web = pathlib.Path(web)
    out = owave.HERE / "viewer" / "repl"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in MODULE:
        if not (web / f).exists():
            raise SystemExit(f"{web / f} is missing: build it in sel2metal with `make WASM=1 web`")
        shutil.copy(web / f, out / f)
    if "export async function emit" not in (out / "sel2metal.mjs").read_text():
        raise SystemExit("this sel2metal.mjs has no emit(): it needs sel2metal with in-page emit (PR #87)")
    (out / "program.sel").write_text(program())
    # SEL's own float64 answer for the program the page opens with, for check.html?run=repl
    p = owave.FLAT
    n = CHECK_AT // p["steps"]
    _, _, psi, inside, absorbed = owave.run(p, n)
    np.stack([psi.real, psi.imag]).astype("<f4").tofile(out / "check.bin")
    (out / "check.json").write_text(json.dumps(dict(step=n * p["steps"], inside=inside, absorbed=absorbed)))
    print(f"viewer/repl: {sum(f.stat().st_size for f in out.iterdir()) / 1e6:.1f} MB")
