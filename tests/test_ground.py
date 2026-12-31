"""The variational ground state against Bessel functions of order |m - alpha|."""
import pathlib
import sys

import numpy as np
import pytest
import sel
from scipy.special import jv, yv

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import reference

SRC = pathlib.Path(__file__).parent.parent / "sel" / "ground.sel"
RA, RB = 1.3, 3.0


def exact(nu):
    return reference.ring_energy(nu, RA, RB)


@pytest.mark.parametrize("ra, rb", [(1.3, 2.0), (1.3, 1.5), (0.05, 5.0), (0.01, 5.0), (1.3, 12.0)])
def test_energy_on_other_rings(ra, rb):
    """Narrow, wide, and with a very thin inner wall."""
    p = sel.load(str(SRC), data=dict(alpha=0.25, ra=ra, rb=rb))
    for m, name in enumerate(("still", "turning")):
        r = p.run(name)
        assert r.converged
        assert abs(r.objective - reference.ring_energy(m - 0.25, ra, rb)) < 1e-9


def collocated(nu, ra, rb, n=80):
    """The lowest energy with no Bessel function: -R_tt + nu^2 R = k^2 r^2 R in t = log r,
    on Chebyshev points."""
    c = np.cos(np.pi * np.arange(n + 1) / n)
    w = np.r_[2, np.ones(n - 1), 2] * (-1.0)**np.arange(n + 1)
    D = np.outer(w, 1 / w) / (c[:, None] - c + np.eye(n + 1))
    D -= np.diag(D.sum(1))
    long = np.log(rb / ra)
    r = ra * np.exp((c[1:-1] + 1) / 2 * long)
    H = (nu**2 * np.eye(n - 1) - (D @ D)[1:-1, 1:-1] * (2 / long)**2) / r[:, None]**2
    return np.linalg.eigvals(H).real.min() / 2


@pytest.mark.parametrize("nu", [0.0, 0.25, 0.5, 1.0, 3.0, 12.0])
@pytest.mark.parametrize("ra, rb", [(1.3, 3.0), (1.3, 2.0), (1.3, 1.35), (1.3, 8.0), (1.3, 40.0), (0.05, 5.0), (100.0, 300.0)])
def test_the_reference_is_the_lowest_level_of_any_ring(nu, ra, rb):
    e = reference.ring_energy(nu, ra, rb)
    assert e == pytest.approx(collocated(nu, ra, rb), rel=1e-8)
    k, r = np.sqrt(2 * e), np.linspace(ra, rb, 2002)[1:-1]
    R = jv(nu, k * r) * yv(nu, k * ra) - jv(nu, k * ra) * yv(nu, k * r)
    assert np.all(R > 0) or np.all(R < 0)                 # no node between the walls: the ground state


@pytest.mark.parametrize("nu, ra, rb", [(0, 2, 1), (0, 0, 1), (0, 1, 1), (float("nan"), 1, 2), (400, 1e-3, 1)])
def test_the_reference_refuses_by_name(nu, ra, rb):
    with pytest.raises(ValueError, match="ring_energy"):
        reference.ring_energy(nu, ra, rb)


@pytest.mark.parametrize("alpha", [0.0, 0.25, 0.5, 0.75, 1.0])
def test_energy(alpha):
    p = sel.load(str(SRC), data=dict(alpha=alpha, ra=RA, rb=RB))
    still, turning = p.run("still"), p.run("turning")
    assert still.converged and turning.converged
    assert abs(still.objective - exact(abs(alpha))) < 1e-9
    assert abs(turning.objective - exact(abs(1 - alpha))) < 1e-9
    # the ground state changes hands at half a flux quantum
    if alpha != 0.5:
        assert (still.objective < turning.objective) == (alpha < 0.5)
    else:
        assert abs(still.objective - turning.objective) < 1e-9


def test_ring_readme_quotes_the_ground_program():
    """The example page claims to quote sel/ground.sel; keep the two in step."""
    readme = (pathlib.Path(__file__).parent.parent / "examples" / "files" / "ring" / "README.md").read_text()
    quoted = readme.split("```sel\n", 1)[1].split("```", 1)[0]
    source = SRC.read_text()
    for line in quoted.splitlines():
        if line.strip():
            assert line in source, line
    assert "ta = log(ra)" in quoted
    assert "R0(v) = \\r." not in quoted
