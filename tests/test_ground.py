"""The variational ground state against Bessel functions of order |m - alpha|."""
import pathlib
import sys

import pytest
import sel

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import reference

SRC = pathlib.Path(__file__).parent.parent / "sel" / "ground.sel"
RA, RB = 1.3, 3.0


def exact(nu):
    return reference.ring_energy(nu, RA, RB)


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
