"""The variational ground state against Bessel functions of order |m - alpha|."""
import pathlib

import numpy as np
import pytest
import sel
from scipy.optimize import brentq
from scipy.special import jv, yv

SRC = pathlib.Path(__file__).parent.parent / "sel" / "ground.sel"
RA, RB = 1.3, 3.0


def exact(nu):
    f = lambda k: jv(nu, k * RA) * yv(nu, k * RB) - jv(nu, k * RB) * yv(nu, k * RA)
    ks = np.linspace(0.5, 3.0, 200)
    i = np.flatnonzero(np.diff(np.sign([f(k) for k in ks])))[0]
    return brentq(f, ks[i], ks[i + 1], xtol=1e-14)**2 / 2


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
