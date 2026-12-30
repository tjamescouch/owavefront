"""What the absorbing edges send back, and the warning for waves they are not held to."""
import os
import subprocess
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import owave

STEP = 32 / 193                                           # the shipped cell in x (28 / 169 in y is the same to 2e-4)
LINE = [3.8, 5.0, 6.0, 7.0, 7.5, 8.0, 8.4]


def sent_back(k):
    """The probability a shipped x edge returns at wavenumber k: the same program on one long
    line of cells, a packet narrow in k sent at the edge and measured once it is back."""
    s = 3.0
    n = round((11 * s + 2 * owave.BASE["wd"]) / STEP)
    L = STEP * (n + 1)
    p = dict(owave.FLAT, nx=n, ny=1, Lx=L, Ly=20.0, Vt=0.0, alpha=0.0, k0=k, F=1e9, sx=s, x0=0.0)
    p["steps"] = round((11 * s + 2 * owave.BASE["wd"]) / k / p["dt"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                   # 3.8 and 8.4 are the ends of the band
        return owave.run(p, 1, coarse=True)[3]            # one cell in y: nothing moves along it


def wave(p, chunks):
    for _, prog, psi, _, _ in owave.evolve(p, chunks):
        yield np.asarray(prog["x"]), np.asarray(prog["y"]), (psi[0] + 1j * psi[1])[..., 0]


def left_over():
    """The most probability the edges ever put back at r < 9, up to step 720: the shipped
    run against the same cells in a box so wide that nothing comes back in time."""
    p = dict(owave.FLAT, alpha=0.5)
    wide = dict(p, eta=0.0, nx=320, ny=320, Lx=p["Lx"] / 193 * 321, Ly=p["Ly"] / 169 * 321)
    most = 0.0
    for (x, y, a), (X, Y, b) in zip(wave(p, 36), wave(wide, 36)):
        i, j = np.searchsorted(X, x - 1e-6), np.searchsorted(Y, y - 1e-6)
        assert np.allclose(X[i], x) and np.allclose(Y[j], y)
        off = np.abs(a - b[np.ix_(i, j)])**2 * (x[1] - x[0]) * (y[1] - y[0])
        most = max(most, off[np.hypot(x[:, None], y) < 9].sum())
    return most


@pytest.fixture(scope="module")
def got():
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as ex:
        far = ex.submit(left_over)
        got = dict(zip([1.0, *LINE], ex.map(sent_back, [1.0, *LINE])))
        got["left"] = far.result()
    print({k: f"{v:.1e}" for k, v in got.items()})
    return got


def test_an_edge_returns_a_thousandth_at_most(got):
    assert all(got[k] < 1e-3 for k in LINE)


def test_a_slow_wave_is_partly_sent_back(got):
    assert got[1.0] == pytest.approx(0.10, rel=0.1)       # why such a packet gets a warning


def test_little_comes_back_near_the_tube(got):
    assert got["left"] < 1e-4


def test_z_edges_leave_the_density_along_z_alone():
    """full-3d stands in for a wave that is free in z: its density along z stays within 1% of
    the free Gaussian's peak. z is independent of x and y, so any few cells there will do."""
    p = dict(owave.SOLID, nx=12, ny=12, steps=40)
    most = 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for step, prog, psi, _, _ in owave.evolve(p, 18, coarse=True):
            z, d = np.asarray(prog["z"]), (np.asarray(psi)**2).sum((0, 1, 2))
            free = np.exp(-z**2 / (2 * p["sz"]**2 * (1 + (step * p["dt"] / (2 * p["sz"]**2))**2)))
            most = max(most, np.abs(d / d.sum() * free.sum() - free).max())
    print(f"density along z off the free one by {most:.2e}")
    assert most < 1e-2


def first_state(**change):
    p = dict(owave.FLAT, **change)
    return p, np.asarray(owave.program(p)["psi0"])


def test_a_slow_or_fast_packet_is_warned_about():
    with pytest.warns(UserWarning, match="in-plane wavenumbers outside 3.8 to 8.4"):
        next(owave.evolve(dict(owave.FLAT, k0=3.0), 1))
    with pytest.warns(UserWarning, match="in-plane wavenumbers"):
        next(owave.evolve(dict(owave.FLAT, k0=7.7), 1))


def test_the_shipped_packets_are_not():
    for p in (owave.FLAT, owave.SOLID):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            next(owave.evolve(p, 1))


def test_the_page_counts_as_python_does(tmp_path):
    """viewer/repl.mjs measures the same share, for the REPL's warning."""
    import json
    for k0, nz in ((3.0, 1), (7.0, 1), (4.5, 3)):
        p, psi0 = first_state(k0=k0, nz=nz, nx=96, ny=84)
        psi0.astype("<f8").tofile(tmp_path / "psi0")
        meta = json.dumps({k: p[k] for k in ("nx", "ny", "nz", "Lx", "Ly")})
        js = (f"import {{outsideBand}} from '{owave.HERE.as_uri()}/viewer/repl.mjs'; import {{readFileSync}} from 'node:fs';"
              f"const b = readFileSync('{tmp_path / 'psi0'}');"
              f"console.log(outsideBand(new Float64Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), {meta}))")
        said = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=True).stdout
        assert float(said) == pytest.approx(owave.outside_band(psi0, p), rel=1e-9)
