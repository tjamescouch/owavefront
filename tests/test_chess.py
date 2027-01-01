"""Quantum chess: norm, tunneling, Born sampling, replay, energy, SEL agreement."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

import lattice
import owave
from qchess.quantum import QuantumBoard, interference_demo
from qchess.rng import SeededRNG


def test_lattice_matches_sel_free_packet():
    p = dict(owave.FLAT, nx=64, ny=64, Lx=16.0, Ly=16.0, nz=1, Lz=2.0, dt=0.005, steps=20,
             alpha=0.0, eta=0.0, Vt=0.0, k0=3.0, x0=-3.0, sx=0.8, sy=0.8, F=1e9, wd=2.0)
    prog = owave.program(p)
    psi = prog["psi0"]
    adv = prog.fn("advance")
    for _ in range(2):
        psi, inside, taken = adv(psi)
    z_sel = np.asarray(psi)[0, :, :, 0] + 1j * np.asarray(psi)[1, :, :, 0]
    z_sel = z_sel * np.exp(1j * np.pi ** 2 / 8 * 40 * p["dt"])
    f = lattice.Field(nx=64, ny=64, Lx=16.0, Ly=16.0, dt=0.005, wd=2.0, eta=0.0)
    X, Y = f.X, f.Y
    env = np.exp(-(X - p["x0"]) ** 2 / (4 * p["sx"] ** 2) - Y ** 2 / (4 * p["sy"] ** 2))
    phase = p["k0"] * X - p["k0"] * Y ** 2 / (2 * p["F"])
    raw = env * np.exp(1j * phase)
    f.psi = raw / np.sqrt(np.sum(np.abs(raw) ** 2) * f.dV)
    f.evolve(np.zeros((64, 64)), 40)
    rel = np.linalg.norm(f.psi - z_sel) / np.linalg.norm(z_sel)
    assert rel < 1e-10, rel
    assert abs(f.prob() + f.absorbed - 1) < 1e-12


def test_norm_conservation_with_absorber():
    f = lattice.Field(nx=64, ny=64, Lx=12.0, Ly=12.0, dt=0.01, wd=1.5, eta=8.0)
    f.set_packet(-2.0, 0.0, kx=3.5, ky=0.4, sx=0.3, sy=0.3)
    V = np.zeros((64, 64))
    for _ in range(80):
        inside, absorbed = f.step(V)
        assert abs(inside + absorbed - 1) < 1e-9
    assert f.absorbed > 0 or inside > 0.5


def test_energy_nearly_conserved_without_absorber():
    f = lattice.Field(nx=64, ny=64, Lx=16.0, Ly=16.0, dt=0.008, wd=1.5, eta=0.0)
    f.set_packet(-2.0, 0.0, kx=2.2, ky=0.0, sx=0.45, sy=0.45)
    V = 4.0 * np.exp(-(f.X ** 2 + f.Y ** 2) / 2.0)
    e0 = f.energy(V)
    f.evolve(V, 60)
    e1 = f.energy(V)
    assert abs(e1 - e0) / max(abs(e0), 1e-9) < 0.08, (e0, e1)


def _packet_transmission(E, V0, width, n=256, L=40.0):
    """1D slice: a narrow-in-k packet hits a rectangular barrier; return transmitted norm."""
    x = lattice.axis_grid(n, L)
    dx = L / (n + 1)
    k0 = np.sqrt(2 * E)
    sx = 1.1
    psi = np.exp(-(x + 8.0) ** 2 / (4 * sx ** 2)) * np.exp(1j * k0 * x)
    psi = psi / np.sqrt(np.sum(np.abs(psi) ** 2) * dx)
    V = np.zeros(n)
    V[(x >= 0) & (x < width)] = V0
    dt = 0.01
    # 1D sine kinetic
    def step(psi):
        psi = psi * np.exp(-1j * V * dt / 2)
        spec = lattice.dst_forward(psi)
        m = np.arange(1, n + 1)
        energy = (np.pi * m / L) ** 2 / 2
        spec = spec * np.exp(-1j * energy * dt)
        psi = lattice.dst_inverse(spec)
        psi = psi * np.exp(-1j * V * dt / 2)
        return psi
    # evolve until the packet has passed
    t_end = 16.0 / max(k0, 0.5)
    steps = int(t_end / dt)
    for _ in range(steps):
        psi = step(psi)
    trans = float(np.sum(np.abs(psi[x > width + 0.4]) ** 2) * dx)
    return trans


def test_tunneling_matches_rectangular_barrier():
    V0, width = 6.0, 0.7
    # Below the barrier: tunneling. Above: transmission resonances, still compared to theory.
    for E in (3.0, 4.5, 8.0):
        theory = lattice.rectangular_transmission(E, V0, width)
        got = _packet_transmission(E, V0, width)
        # A packet is not a plane wave; require the same regime and a loose absolute tolerance.
        assert abs(got - theory) < 0.22, (E, got, theory)


def test_born_rule_sampling_statistics():
    rng = SeededRNG(7)
    weights = np.array([0.1, 0.2, 0.3, 0.4])
    counts = np.zeros(4)
    N = 20000
    for _ in range(N):
        counts[rng.choice(weights)] += 1
    freq = counts / N
    # chi-squared against the weights
    expected = weights / weights.sum() * N
    chi = np.sum((counts - expected) ** 2 / expected)
    # 3 d.o.f., 4 sigma is about 20
    assert chi < 25, (chi, freq)


def test_deterministic_replay():
    a = QuantumBoard(seed=123)
    b = QuantumBoard(seed=123)
    import chess
    move = chess.Move.from_uci("e2e4")
    ea = a.play_intended(move)
    eb = b.play_intended(move)
    assert ea["found"] == eb["found"]
    assert ea["outcome"] == eb["outcome"]
    assert a.classical.fen() == b.classical.fen()
    assert a.rng.draws == b.rng.draws


def test_split_puts_amplitude_on_two_squares():
    board = QuantumBoard(seed=3)
    import chess
    board.split_move(chess.Move.from_uci("b1c3"), chess.Move.from_uci("b1a3"))
    knight = board.at_square(1, 0, True) or next(e for e in board.living() if e.piece_type == chess.KNIGHT and e.color)
    # After the split the knight may still be listed at b1 until measure; use flying piece.
    exc = board.excitations[board.flying]
    probs = board.square_probs(exc)
    occupied = np.sum(probs > 0.04)
    assert occupied >= 2, (occupied, probs.max(), probs)
    assert abs(exc.field.prob() + exc.field.absorbed - 1) < 1e-8


def test_interference_demo_norm():
    field, frames = interference_demo(1)
    assert abs(field.prob() + field.absorbed - 1) < 1e-8
    assert len(frames) == 8


def test_viewer_drags_a_piece_of_the_side_to_move():
    src = open(os.path.join(ROOT, "qchess", "viewer", "game.mjs")).read()
    assert "kind: piece ? 'piece' : 'orbit'" in src
    assert "uciFor(gesture.from.name, sq.name)" in src
    assert "legalFrom(selected.name)" in src
    assert "to move" in src
