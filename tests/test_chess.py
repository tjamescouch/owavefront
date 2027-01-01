"""Quantum chess: norm, tunneling, Born sampling, replay, energy, SEL agreement."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

import lattice
import owave
import chess

from qchess.geometry import algebraic, square_center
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


def _measure_found(board, exc, intended, file, rank):
    """Measure with the Born draw pinned to one square."""
    board.rng.choice = lambda weights: file * 8 + rank
    return board.measure_and_commit(exc, intended=intended)


def test_two_square_push_peaks_on_the_target():
    board = QuantumBoard(seed=1)
    exc = board.at_square(4, 1, chess.WHITE)
    dist = board.kick_toward(exc, 4, 3)
    V = board.potential(mover=exc)
    tx, ty = square_center(4, 3)
    V = V - 6.0 * np.exp(-((board.grid.X - tx) ** 2 + (board.grid.Y - ty) ** 2) / (2 * 0.45 ** 2))
    board.evolve_mover(exc, V, board.flight_steps(dist))
    probs = board.square_probs(exc)
    target = probs[4, 3]
    overshoot = probs[4, 4]
    peak = max((probs[f, r], algebraic(f, r)) for f in range(8) for r in range(8))
    assert peak[1] == "e4", (peak, target, overshoot)
    assert target > overshoot, (target, overshoot)


def test_origin_landing_passes_the_turn_and_reports_held():
    board = QuantumBoard(seed=1)
    board.classical.set_fen("rnbqkbnr/ppppppp1/8/4P2p/8/6P1/PPPP1P1P/RNBQKBNR b KQkq - 0 2")
    board._spawn_from_classical()
    fen_before = board.classical.board_fen()
    exc = board.at_square(0, 6, chess.BLACK)
    event = _measure_found(board, exc, chess.Move.from_uci("a7a6"), 0, 6)
    assert event["found"] == "a7"
    assert event["outcome"] == "held"
    assert event["intended"] == "a7a6"
    assert board.classical.board_fen() == fen_before
    assert board.classical.turn == chess.WHITE
    assert board.classical.fullmove_number == 3


def test_blocked_landing_returns_the_piece_and_passes_the_turn():
    board = QuantumBoard(seed=1)
    board.classical.set_fen("rnbqkbnr/pppppppp/8/4P3/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1")
    board._spawn_from_classical()
    fen_before = board.classical.board_fen()
    exc = board.at_square(3, 6, chess.BLACK)
    event = _measure_found(board, exc, chess.Move.from_uci("d7d5"), 4, 4)
    assert event["found"] == "e5"
    assert event["outcome"] == "blocked"
    assert event["intended"] == "d7d5"
    assert board.classical.board_fen() == fen_before
    assert board.classical.piece_at(chess.D7) == chess.Piece(chess.PAWN, chess.BLACK)
    assert board.classical.turn == chess.WHITE
    assert board.classical.fullmove_number == 2


def test_friendly_block_and_absorbed_also_pass_the_turn():
    blocked = QuantumBoard(seed=1)
    exc = blocked.at_square(4, 1, chess.WHITE)
    event = _measure_found(blocked, exc, chess.Move.from_uci("e2e4"), 3, 1)
    assert event["outcome"] == "friendly-block"
    assert event["found"] == "d2"
    assert blocked.classical.turn == chess.BLACK
    assert blocked.classical.piece_at(chess.E2) == chess.Piece(chess.PAWN, chess.WHITE)

    absorbed = QuantumBoard(seed=1)
    exc = absorbed.at_square(4, 1, chess.WHITE)
    exc.field.psi *= 0
    exc.field.absorbed = 1.0
    event = absorbed.measure_and_commit(exc, intended=chess.Move.from_uci("e2e4"))
    assert event["outcome"] == "absorbed"
    assert absorbed.classical.turn == chess.BLACK
    assert absorbed.classical.piece_at(chess.E2) == chess.Piece(chess.PAWN, chess.WHITE)


def test_legal_intent_always_changes_the_turn():
    for seed in range(12):
        board = QuantumBoard(seed=seed)
        board.classical.set_fen("rnbqkbnr/pppppppp/8/4P3/8/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1")
        board._spawn_from_classical()
        event = board.play_intended(chess.Move.from_uci("d7d5"))
        assert event["intended"] == "d7d5"
        assert "found" in event and "outcome" in event
        assert board.classical.turn == chess.WHITE, (seed, event, board.classical.fen())


def test_viewer_polls_state_after_load():
    src = open(os.path.join(ROOT, "qchess", "viewer", "game.mjs")).read()
    assert "setInterval" in src
    assert src.count("/api/state") >= 2


def test_viewer_html_and_js_are_not_cached():
    import threading
    import urllib.request
    from qchess.match import Match
    from qchess.server import serve

    match = Match(seed=1)
    httpd = serve(match, port=8768)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        for path in ("/", "/index.html", "/game.mjs", "/cloud.mjs", "/view.mjs", "/solver.mjs"):
            with urllib.request.urlopen(f"http://127.0.0.1:8768{path}", timeout=10) as r:
                cache = r.headers.get("Cache-Control", "")
                assert "no-cache" in cache, (path, cache)
    finally:
        httpd.shutdown()
        match.close()


def test_viewer_drags_a_piece_of_the_side_to_move():
    src = open(os.path.join(ROOT, "qchess", "viewer", "game.mjs")).read()
    assert "kind: piece ? 'piece' : 'orbit'" in src
    assert "uciFor(gesture.from.name, sq.name)" in src
    assert "legalFrom(selected.name)" in src
    assert "to move" in src


def test_off_target_landing_keeps_a_consistent_board_and_fen():
    board = QuantumBoard(seed=1)
    board.classical.push_uci("e2e4")
    board._spawn_from_classical()
    exc = board.at_square(3, 6, chess.BLACK)
    event = _measure_found(board, exc, chess.Move.from_uci("d7d6"), 4, 5)
    assert event["found"] == "e6"
    assert event["outcome"] == "scattered"
    assert board.classical.piece_at(chess.E6) == chess.Piece(chess.PAWN, chess.BLACK)
    assert board.classical.piece_at(chess.D7) is None
    assert board.classical.piece_at(chess.D6) is None
    assert board.classical.is_valid()
    fen = board.classical.fen()
    assert chess.Board(fen).board_fen() == board.classical.board_fen()
    glyphs = {(g["file"], g["rank"]) for g in board.snapshot()["glyphs"]}
    classical = {(chess.square_file(sq), chess.square_rank(sq)) for sq in board.classical.piece_map()}
    assert glyphs == classical
    live = {(e.file, e.rank) for e in board.living()}
    assert live == classical
    assert len(live) == len(board.living())


def test_measurement_zeros_occupied_squares_except_legal_captures():
    board = QuantumBoard(seed=1)
    board.classical.push_uci("e2e4")
    board._spawn_from_classical()
    mover = board.at_square(3, 6, chess.BLACK)
    probs = board.square_probs(mover)
    weights = board.measurement_weights(mover, probs, mover.field.absorbed, chess.Move.from_uci("d7d5"))
    # e4 holds White's pawn; d7xe4 is not a legal capture.
    assert weights[4 * 8 + 3] == 0
    # c7 holds a friendly pawn.
    assert weights[2 * 8 + 6] == 0
    # d5 is empty, so its Born weight stays.
    assert weights[3 * 8 + 4] == probs[3, 4]
    assert weights[64] == mover.field.absorbed

    capture = QuantumBoard(seed=1)
    capture.classical.set_fen("rnbqkbnr/ppp1pppp/8/3p4/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 2")
    capture._spawn_from_classical()
    pawn = capture.at_square(3, 4, chess.BLACK)
    probs = capture.square_probs(pawn)
    weights = capture.measurement_weights(pawn, probs, pawn.field.absorbed, chess.Move.from_uci("d5e4"))
    assert weights[4 * 8 + 3] == probs[4, 3]


def test_played_position_never_puts_two_pieces_on_one_square():
    board = QuantumBoard(seed=2)
    for uci in ("e2e4", "d7d5", "g1f3", "b8c6"):
        move = chess.Move.from_uci(uci)
        if not board.classical.is_legal(move):
            move = next(iter(board.classical.legal_moves))
        board.play_intended(move)
        squares = [(e.file, e.rank) for e in board.living()]
        assert len(squares) == len(set(squares)), squares
        assert board.classical.is_valid()
