"""Drive the solver in sel/: run it in chunks and stop at once if probability drifts."""
import pathlib
import warnings

import numpy as np
import sel

HERE = pathlib.Path(__file__).parent
DRIFT = 1e-9        # how far inside + absorbed may move from 1
CELLS = 4.5         # fewest grid cells per packet wavelength 2 pi / k0
BAND = (3.8, 8.4)   # the in-plane wavenumbers the absorbing edges are held to
STRAY = 0.01        # how much of the first state may lie outside them without a warning

BASE = dict(Lx=32.0, Ly=28.0, dt=0.005, steps=20, alpha=0.5,
            a=1.3, Vt=100.0, soft=0.1, wd=4.0, wz=2.0, eta=11.5, rz=0.87,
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


def outside_band(psi0, params):
    """The share of a state's probability at in-plane wavenumbers outside BAND, read off its
    Fourier transform on twice the grid. viewer/repl.mjs does the same for the REPL."""
    n, m = psi0.shape[1:3]
    size = [2 ** int(np.ceil(np.log2(2 * s))) for s in (n, m)]
    p = np.abs(np.fft.fft2(psi0[0] + 1j * psi0[1], size, axes=(0, 1)))**2
    kx, ky = (2 * np.pi * np.fft.fftfreq(s, L / (c + 1))
              for s, L, c in zip(size, (params["Lx"], params["Ly"]), (n, m)))
    k = np.hypot(kx[:, None], ky)
    return float(p[(k < BAND[0]) | (k > BAND[1])].sum() / p.sum())


def program(params, *extra):
    """setup.sel and schrodinger.sel (and any extra files) as one SEL program.
    rz, the strength of the z edges as a share of eta, is 1 unless params says otherwise."""
    files = ["setup.sel", "schrodinger.sel", *extra]
    return sel.Program("\n".join((HERE / "sel" / f).read_text() for f in files), data={"rz": 1.0, **params})


def _step_chunks(prog, params, chunks, psi0=None):
    """Advance `psi0` (or `prog["psi0"]`) for `chunks` chunks, checking the probability
    ledger at every single time step."""
    advance = prog.fn("advance")
    prob = prog.fn("prob")
    psi = np.asarray(prog["psi0"] if psi0 is None else psi0, float)
    absorbed, n = 0.0, params["steps"]
    stray = outside_band(psi, params)
    if stray > STRAY:
        warnings.warn(f"{stray:.1%} of the first state has in-plane wavenumbers outside {BAND[0]} to {BAND[1]}: "
                      "the absorbing edges may send part of it back", stacklevel=3)
    yield 0, psi, float(prob(psi)), 0.0
    for c in range(chunks):
        psi, inside, taken = advance(psi)
        total = inside + absorbed + np.concatenate([[0.0], np.cumsum(taken[:-1])])
        bad = np.flatnonzero(~(np.abs(total - 1) < DRIFT))       # catches NaN too
        if bad.size:
            raise Drift(f"step {c * n + bad[0]}: inside + absorbed = {total[bad[0]]!r}")
        absorbed += float(np.sum(taken[:-1]))
        yield (c + 1) * n, np.asarray(psi), float(inside[-1]), absorbed


def evolve(params, chunks, coarse=False):
    """Yield (step, program, psi, inside, absorbed) at the start and after each
    chunk of params['steps'] steps. The ledger is checked at every single step.
    A grid under CELLS per packet wavelength raises Coarse, unless coarse is true."""
    if not coarse:
        check_grid(params)
    prog = program(params)
    for step, psi, inside, absorbed in _step_chunks(prog, params, chunks):
        yield step, prog, psi, inside, absorbed


def observe(params, chunks, coarse=False, psi0=None):
    """Evolve with sel/observables.sel loaded, yielding
    (step, program, psi, inside, absorbed, rmean, pmean, fmean) at step 0 and after
    each chunk while checking the probability ledger at every single time step."""
    if not coarse:
        check_grid(params)
    prog = program(params, "observables.sel")
    expect = prog.fn("expect")
    for step, psi, inside, absorbed in _step_chunks(prog, params, chunks, psi0=psi0):
        rmean, pmean, fmean = expect(psi)
        yield (step, prog, psi, inside, absorbed,
               np.asarray(rmean, float), np.asarray(pmean, float), np.asarray(fmean, float))


def current(prog, psi):
    """Gauge-covariant probability current J = Im(psi* (grad - i A) psi), shape [3, nx, ny, nz],
    evaluated by sel/observables.sel."""
    return np.asarray(prog.fn("current")(psi), float)


def run(params, chunks, coarse=False):
    """The last state only: (x, y, psi complex, inside, absorbed)."""
    for _, prog, psi, inside, absorbed in evolve(params, chunks, coarse):
        pass
    return np.asarray(prog["x"]), np.asarray(prog["y"]), psi[0] + 1j * psi[1], inside, absorbed
