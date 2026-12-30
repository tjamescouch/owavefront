"""The time-dependent solver against theory. Run from the project root."""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import owave
import reference

T = 1.9
FLUXES = [0.0, 0.125, 0.25, 0.375, 0.5, 0.75, 1.0]


def flat(kw):
    p = dict(owave.FLAT, **kw)
    x, y, psi, inside, absorbed = owave.run(p, round(T / p["dt"] / p["steps"]))
    # the single z cell adds only its own zero-point phase
    return x, y, psi[..., 0] * np.exp(1j * np.pi**2 / 8 * T), inside, absorbed


# Theory has no absorbing edges, so the comparisons with it switch them off
# (eta = 0) and stop before anything reflected from the walls comes back. The box is
# also wider: walls at y = 14 cut 3e-6 off the packet, an error of 2e-3 in psi.
def against_theory(alpha, dt):
    x, y, psi, inside, absorbed = flat(dict(alpha=alpha, dt=dt, eta=0.0, Ly=36.0, ny=216))
    X, Y = np.meshgrid(x, y, indexing="ij")
    m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
    ref = reference.partial_waves(dict(owave.FLAT, alpha=alpha), T, np.c_[X[m], Y[m]])
    return np.linalg.norm(psi[m] - ref) / np.linalg.norm(ref), inside, absorbed


# The grid is too coarse for the packet, but the same in x and y for both, and the
# claim is about z.
def solid_against_flat():
    p = dict(owave.SOLID, nx=96, ny=84, nz=40, eta=0.0)
    n = round(T / p["dt"] / p["steps"])
    _, _, psi, inside, absorbed = owave.run(p, n, coarse=True)
    _, _, psi2, _, _ = owave.run(dict(p, nz=1, Lz=2.0), n, coarse=True)
    d3 = (np.abs(psi)**2).sum(2) * p["Lz"] / (p["nz"] + 1)
    d2 = np.abs(psi2[..., 0])**2
    return np.abs(d3 - d2).max() / d2.max(), inside, absorbed


@pytest.fixture(scope="session")
def runs():
    """Every solve the tests need, side by side."""
    with ProcessPoolExecutor(6, mp_context=get_context("spawn")) as ex:
        jobs = {("theory", a, dt): ex.submit(against_theory, a, dt)
                for a, dt in [(0.25, 0.0025), (0.0, 0.005), (0.25, 0.005), (0.5, 0.005)]}
        jobs["3D"] = ex.submit(solid_against_flat)
        jobs |= {a: ex.submit(flat, dict(alpha=a)) for a in FLUXES}
        return {k: j.result() for k, j in jobs.items()}


def lit(run):
    """Density in the window behind the tube, where the two halves cross."""
    x, y, psi = run[:3]
    return (np.abs(psi)**2)[np.ix_((x > 4) & (x < 9), np.abs(y) < 4)]


def test_probability_is_conserved(runs):
    for k, r in runs.items():
        assert abs(r[-2] + r[-1] - 1) < 1e-11, k


def test_drift_stops_the_run(monkeypatch):
    monkeypatch.setattr(owave, "DRIFT", 0.0)
    with pytest.raises(owave.Drift):
        owave.run(dict(owave.FLAT, nx=32, ny=28), 5, coarse=True)


def test_against_partial_waves(runs):
    err = {k[1:]: r[0] for k, r in runs.items() if isinstance(k, tuple)}
    print({k: f"{e:.2e}" for k, e in err.items()})
    assert all(e < 1.5e-3 for e in err.values())
    assert err[0.25, 0.0025] < err[0.25, 0.005] / 2       # and it falls with the time step


def test_fringes_shift_by_two_pi_alpha(runs):
    """I = A + C cos(phi) + S sin(phi). Calibrate on 0, 1/4 and 1/2 quanta, then
    read phi off the other runs: Aharonov and Bohm say phi = 2 pi alpha."""
    A = (lit(runs[0.0]) + lit(runs[0.5])) / 2
    C = (lit(runs[0.0]) - lit(runs[0.5])) / 2
    S = lit(runs[0.25]) - A
    for a in (0.125, 0.375, 0.75):
        (c, s), *_ = np.linalg.lstsq(np.c_[C.ravel(), S.ravel()], (lit(runs[a]) - A).ravel())
        phi = np.arctan2(s, c) % (2 * np.pi)
        print(f"alpha={a}: phase {phi / (2 * np.pi):.5f} turns, amplitude {np.hypot(c, s):.5f}")
        assert abs(phi / (2 * np.pi) - a) < 2e-3
        assert abs(np.hypot(c, s) - 1) < 1e-2


def test_whole_quantum_is_invisible(runs):
    assert np.abs(lit(runs[1.0]) - lit(runs[0.0])).max() < 1e-10


def test_axis_is_dark_at_half_a_quantum(runs):
    """Crossing the cut flips the sign of psi, so psi(y) = psi(-y) on the grid means
    the wave itself is odd in y: it vanishes on the axis."""
    x, _, psi = runs[0.5][:3]
    behind = psi[x > 1.8]
    assert np.abs(behind - behind[:, ::-1]).max() < 1e-10
    row = lambda r: (np.abs(r[2])**2)[x > 1.8, r[2].shape[1] // 2].max()        # half a cell off the axis
    print("density half a cell off the axis, half / none:", row(runs[0.5]) / row(runs[0.0]))
    assert row(runs[0.5]) < 0.1 * row(runs[0.0])


def test_3d_reduces_to_2d(runs):
    """A straight tube leaves z free, so 3D summed over z must be the 2D answer."""
    print(f"3D against 2D: {runs['3D'][0]:.2e}")
    assert runs["3D"][0] < 1e-10
