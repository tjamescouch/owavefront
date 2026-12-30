"""The figures owl/components/solver.md gives for accuracy, held by measurement. The
ledger proves only that probability is conserved; everything here is about the wave."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pytest
from scipy.fft import dst

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import owave
import reference

T = 1.9
WIDE = dict(owave.FLAT, eta=0.0, Ly=36.0, ny=216)         # as in test_dynamics: no edges, wider box
# The planted bug: the hop across the flux cut is undone with the wrong sign, so the
# tube carries 2 alpha on one side of the kinetic step. Each step is still unitary.
RIGHT, WRONG = "turn(Gc, -Gs, alongy", "turn(Gc, Gs, alongy"


def frames(p, chunks, coarse=False):
    """x, y and the 2D wave at the start and after every chunk, without the one z cell's own phase."""
    out = []
    for step, prog, psi, inside, absorbed in owave.evolve(p, chunks, coarse=coarse):
        assert abs(inside + absorbed - 1) < 1e-11
        out.append((psi[0] + 1j * psi[1])[..., 0] * np.exp(1j * np.pi**2 / 8 * step * p["dt"]))
    return np.asarray(prog["x"]), np.asarray(prog["y"]), out


def off_theory(p, coarse=False, planted=False):
    if planted:
        program = owave.program

        def buggy(params):
            prog = program(params)
            src = "\n".join((owave.HERE / "sel" / f).read_text() for f in ("setup.sel", "schrodinger.sel"))
            assert src.count(RIGHT) == 1
            return type(prog)(src.replace(RIGHT, WRONG), data=params)
        owave.program = buggy                              # in this worker process only
        try:
            return off_theory(p, coarse)
        finally:
            owave.program = program
    x, y, f = frames(dict(p, steps=round(T / p["dt"])), 1, coarse)
    X, Y = np.meshgrid(x, y, indexing="ij")
    m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
    ref = reference.partial_waves(p, T, np.c_[X[m], Y[m]])
    return np.linalg.norm(f[-1][m] - ref) / np.linalg.norm(ref)


def energy(p, x, y, psi):
    """<H> by sine transforms, not by the solver's own propagators."""
    X, Y = np.meshgrid(x, y, indexing="ij")
    V = p["Vt"] / (1 + np.exp((np.hypot(X, Y) - p["a"]) / p["soft"]))
    kx, ky = (np.pi * np.arange(1, len(c) + 1) / L for c, L in ((x, p["Lx"]), (y, p["Ly"])))
    cut = np.exp(-2j * np.pi * p["alpha"] * ((X > 0) & (Y > 0)))
    ax, ay = dst(psi, 1, axis=0, norm="ortho"), dst(cut * psi, 1, axis=1, norm="ortho")
    return ((kx[:, None]**2 / 2 * np.abs(ax)**2).sum() + (ky**2 / 2 * np.abs(ay)**2).sum()
            + (V * np.abs(psi)**2).sum()) / (np.abs(psi)**2).sum()


def there_and_back():
    x, y, f = frames(WIDE, 19)
    e = np.array([energy(WIDE, x, y, psi) for psi in f])
    advance = owave.program(dict(WIDE, dt=-WIDE["dt"])).fn("advance")
    q = np.stack([f[-1].real, f[-1].imag])[..., None]
    for _ in range(19):
        q = advance(q)[0]
    back = (q[0] + 1j * q[1])[..., 0]
    back = back * np.vdot(back, f[0]) / abs(np.vdot(back, f[0]))    # the z cell's phase again
    return np.abs(e / e[0] - 1).max(), abs(e[-1] / e[0] - 1), np.linalg.norm(back - f[0]) / np.linalg.norm(f[0])


def in_the_tube():
    """The most probability ever found at r < 1 in the shipped run."""
    p = dict(owave.FLAT, alpha=0.5)
    x, y, f = frames(p, 36)
    X, Y = np.meshgrid(x, y, indexing="ij")
    cell = p["Lx"] * p["Ly"] / ((p["nx"] + 1) * (p["ny"] + 1))
    return max(cell * (np.abs(psi)**2)[np.hypot(X, Y) < 1].sum() for psi in f)


@pytest.fixture(scope="session")
def got():
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as ex:
        jobs = {("dt", dt): ex.submit(off_theory, dict(WIDE, dt=dt)) for dt in (0.02, 0.01)}
        jobs |= {("cells", n): ex.submit(off_theory, dict(WIDE, nx=n, ny=m), True)
                 for n, m in ((160, 180), (128, 144), (96, 108))}
        jobs |= {("shipped", a): ex.submit(off_theory, dict(owave.FLAT, alpha=a)) for a in (0.0, 0.5)}
        jobs["planted"] = ex.submit(off_theory, dict(owave.FLAT, alpha=0.25), planted=True)
        jobs["back"], jobs["tube"] = ex.submit(there_and_back), ex.submit(in_the_tube)
        got = {k: j.result() for k, j in jobs.items()}
    print({k: v if isinstance(v, tuple) else f"{v:.2e}" for k, v in got.items()})
    return got


def test_the_shipped_run_against_theory(got):
    """Its own box and its own absorbing edges, not the wider edge-free box of the other tests."""
    assert got["shipped", 0.0] < 1e-2 and got["shipped", 0.5] < 1e-2


def test_a_planted_bug_is_caught(got):
    """It conserves probability to 1e-11 (frames checks that), and theory sees it at once."""
    assert got["planted"] > 0.1


def test_error_falls_with_the_time_step(got):
    assert got["dt", 0.02] == pytest.approx(1.6e-2, rel=0.05)
    assert got["dt", 0.01] == pytest.approx(4.0e-3, rel=0.05)


def test_error_rises_on_a_coarse_grid(got):
    assert got["cells", 160] < 1.5e-3
    assert got["cells", 128] == pytest.approx(1.1e-2, rel=0.1)
    assert got["cells", 96] == pytest.approx(0.12, rel=0.1)


def test_energy_and_reversal(got):
    most, end, back = got["back"]
    assert most < 1e-4 and end < 1e-9 and back < 1e-10


def test_the_tube_holds_the_wave_out(got):
    assert got["tube"] < 5e-6


@pytest.mark.parametrize("change", [dict(nx=140), dict(ny=120), dict(k0=9.0), dict(k0=-9.0)])
def test_a_coarse_grid_is_refused_by_name(change):
    with pytest.raises(owave.Coarse, match="cells per packet wavelength"):
        owave.run(dict(owave.FLAT, **change), 1)


def test_shipped_grids_are_accepted():
    for p in (owave.FLAT, owave.SOLID):
        owave.check_grid(p)
