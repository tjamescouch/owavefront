"""Drive the solver in sel/: run it in chunks and stop at once if probability drifts."""
import pathlib

import numpy as np
import sel

HERE = pathlib.Path(__file__).parent
DRIFT = 1e-9        # how far inside + absorbed may move from 1
CELLS = 4.5         # fewest grid cells per packet wavelength 2 pi / k0

BASE = dict(Lx=32.0, Ly=28.0, dt=0.005, steps=20, alpha=0.5,
            a=1.3, Vt=100.0, soft=0.1, wd=4.0, wz=2.0, eta=10.0,
            x0=-7.0, k0=7.0, F=16.0, sx=1.2, sy=3.0, sz=1.5)
FLAT = dict(BASE, nx=192, ny=168, nz=1, Lz=2.0)      # Lz = 2 makes the one z cell 1 thick
SOLID = dict(BASE, nx=176, ny=154, nz=56, Lz=14.0)


class Drift(RuntimeError):
    pass


class Coarse(ValueError):
    pass


def check_grid(params):
    """Refuse a grid too coarse for its packet. The ledger cannot tell: such a run
    conserves probability just as well, with a wrong wave."""
    for n, L in (("nx", "Lx"), ("ny", "Ly")):
        cells = 2 * np.pi / max(abs(params["k0"]), 1e-300) * (params[n] + 1) / params[L]
        if cells < CELLS:
            raise Coarse(f"{n} = {params[n]} is {cells:.2f} cells per packet wavelength (k0 = {params['k0']:g}, "
                         f"{L} = {params[L]:g}), and the wave needs {CELLS}; coarse=True runs it anyway")


def program(params, *extra):
    """setup.sel and schrodinger.sel (and any extra files) as one SEL program."""
    files = ["setup.sel", "schrodinger.sel", *extra]
    return sel.Program("\n".join((HERE / "sel" / f).read_text() for f in files), data=params)


def evolve(params, chunks, coarse=False):
    """Yield (step, program, psi, inside, absorbed) at the start and after each
    chunk of params['steps'] steps. The ledger is checked at every single step.
    A grid under CELLS per packet wavelength raises Coarse, unless coarse is true."""
    if not coarse:
        check_grid(params)
    prog = program(params)
    advance = prog.fn("advance")
    psi, absorbed, n = prog["psi0"], 0.0, params["steps"]
    yield 0, prog, np.asarray(psi), float(prog.eval("prob(psi0)")), 0.0
    for c in range(chunks):
        psi, inside, taken = advance(psi)
        total = inside + absorbed + np.concatenate([[0.0], np.cumsum(taken[:-1])])
        bad = np.flatnonzero(~(np.abs(total - 1) < DRIFT))       # catches NaN too
        if bad.size:
            raise Drift(f"step {c * n + bad[0]}: inside + absorbed = {total[bad[0]]!r}")
        absorbed += float(np.sum(taken[:-1]))
        yield (c + 1) * n, prog, psi, float(inside[-1]), absorbed


def run(params, chunks, coarse=False):
    """The last state only: (x, y, psi complex, inside, absorbed)."""
    for _, prog, psi, inside, absorbed in evolve(params, chunks, coarse):
        pass
    return np.asarray(prog["x"]), np.asarray(prog["y"]), psi[0] + 1j * psi[1], inside, absorbed
