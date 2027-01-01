"""Dirac kets: a split occupation prints two amplitudes near 1/√2."""
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

from qchess.braket import amplitude_norm, piece_ket, square_phases
from qchess.geometry import algebraic


HALF = 1.0 / math.sqrt(2.0)


def test_split_occupation_two_kets_near_inv_sqrt2():
    probs = np.zeros((8, 8))
    phases = np.zeros((8, 8))
    # d6 and d5, equal weight: the textbook split.
    probs[3, 5] = 0.5
    probs[3, 4] = 0.5
    ket = piece_ket(probs, phases)
    squares = [t["square"] for t in ket["terms"]]
    amps = [math.hypot(t["re"], t["im"]) for t in ket["terms"]]
    print("split ket", ket)
    print("squares", squares, "amps", amps, "norm", amplitude_norm(ket))
    assert ket["collapsed"] is False
    assert len(ket["terms"]) == 2
    assert set(squares) == {"d6", "d5"}
    assert all(abs(a - HALF) < 1e-12 for a in amps)
    assert abs(amplitude_norm(ket) - 1.0) < 1e-12


def test_relative_phase_is_kept_on_the_second_square():
    probs = np.zeros((8, 8))
    phases = np.zeros((8, 8))
    probs[3, 5] = 0.5
    probs[3, 4] = 0.5
    phases[3, 5] = 0.3
    phases[3, 4] = 0.3 + math.pi / 2
    ket = piece_ket(probs, phases)
    lead, other = ket["terms"]
    print("phased ket", ket)
    assert lead["square"] in ("d6", "d5")
    assert abs(lead["im"]) < 1e-12
    assert abs(lead["re"] - HALF) < 1e-12
    assert abs(other["re"]) < 1e-12
    assert abs(abs(other["im"]) - HALF) < 1e-12
    assert abs(amplitude_norm(ket) - 1.0) < 1e-12


def test_collapsed_square_is_a_single_ket():
    probs = np.zeros((8, 8))
    phases = np.zeros((8, 8))
    probs[4, 3] = 0.97
    probs[4, 4] = 0.02
    ket = piece_ket(probs, phases)
    print("collapsed ket", ket)
    assert ket["collapsed"] is True
    assert len(ket["terms"]) == 1
    assert ket["terms"][0]["square"] == algebraic(4, 3)


def test_resting_packet_spill_counts_as_collapsed():
    probs = np.zeros((8, 8))
    phases = np.zeros((8, 8))
    probs[4, 1] = 0.58
    probs[4, 0] = 0.10
    probs[5, 1] = 0.09
    probs[3, 1] = 0.09
    probs[4, 2] = 0.08
    ket = piece_ket(probs, phases)
    print("resting ket", ket)
    assert ket["collapsed"] is True
    assert len(ket["terms"]) == 1
    assert ket["terms"][0]["square"] == "e2"


def test_square_phases_reads_a_constant_phase():
    density = np.zeros((4, 4))
    phase = np.zeros((4, 4))
    masks = np.zeros((8, 8, 4, 4), dtype=bool)
    masks[0, 0] = True
    density[:, :] = 1.0
    phase[:, :] = 0.7
    got = square_phases(density, phase, masks)
    assert abs(got[0, 0] - 0.7) < 1e-12
