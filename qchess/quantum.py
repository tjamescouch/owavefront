"""Quantum chess dynamics on the lattice field.

Each piece is a localised excitation (a complex wavepacket) of a Schrödinger
field on owavefront's grid. The board is a potential landscape. Other pieces
are finite barriers, so a packet can tunnel. Split moves use a beam-splitter
ridge. Capture is an interaction vertex: overlapping enemy packets form a
small joint occupation state, then measurement collapses by the Born rule.

Approximations (honest):
- Pieces are distinguishable first-quantised packets, not a second-quantised
  Fock space of identical particles.
- Resting pieces are held as packets on their squares; only the moving
  excitation (and a capture partner) is evolved in time.
- Entanglement is a two-quantum occupation model over squares, not the full
  4D two-particle wavefunction.
"""
from __future__ import annotations

import json
import pathlib

import chess
import numpy as np

import lattice
from qchess.braket import piece_ket, square_phases
from qchess.geometry import (
    DT, ETA, LX, LY, NX, NY, PACKET, WD, algebraic, square_center, square_masks,
)
# DT is the lattice time step used to turn a flight time into steps.
from qchess.rng import SeededRNG

HERE = pathlib.Path(__file__).resolve().parent
WELL = -2.2
BARRIER = 9.0
RIDGE = 12.0
FLY_STEPS = 48
SPLIT_STEPS = 36


def load_labels(name="standard"):
    path = HERE / "labels" / f"{name}.json"
    if not path.exists():
        path = pathlib.Path(name)
    return json.loads(path.read_text())


def piece_label(labels, color, piece_type, file):
    side = "white" if color == chess.WHITE else "black"
    key = chess.piece_symbol(piece_type).upper()
    if piece_type == chess.PAWN:
        pawns = labels.get(f"{side}_pawns")
        if pawns:
            return pawns[file]
    if piece_type == chess.ROOK and side == "black" and labels.get("black_rooks"):
        return labels["black_rooks"][0 if file < 4 else 1]
    return labels[side][key]


class Excitation:
    def __init__(self, pid, color, piece_type, file, rank, field):
        self.pid = pid
        self.color = color
        self.piece_type = piece_type
        self.file = file
        self.rank = rank
        self.field = field
        self.alive = True
        self.partner = None  # entangled pid

    def place(self, file=None, rank=None, kx=0.0, ky=0.0):
        if file is not None:
            self.file, self.rank = file, rank
        x, y = square_center(self.file, self.rank)
        self.field.set_packet(x, y, kx, ky, PACKET, PACKET)

    def glyph(self):
        return chess.Piece(self.piece_type, self.color).unicode_symbol()


class QuantumBoard:
    def __init__(self, seed=1, labels="standard"):
        self.rng = SeededRNG(seed)
        self.labels = load_labels(labels)
        self.classical = chess.Board()
        self.grid = lattice.Field(NX, NY, LX, LY, DT, WD, ETA)
        self.masks = square_masks(self.grid.X, self.grid.Y)
        self.excitations = {}
        self.next_id = 1
        self.history = []
        self.last_event = None
        self.flying = None
        self.on_evolve = None
        self._spawn_from_classical()

    def _spawn_from_classical(self):
        self.excitations.clear()
        self.next_id = 1
        for sq, piece in self.classical.piece_map().items():
            self._add(piece.color, piece.piece_type, chess.square_file(sq), chess.square_rank(sq))

    def _add(self, color, piece_type, file, rank):
        field = lattice.Field(NX, NY, LX, LY, DT, WD, ETA)
        exc = Excitation(self.next_id, color, piece_type, file, rank, field)
        exc.place()
        self.excitations[exc.pid] = exc
        self.next_id += 1
        return exc

    def living(self):
        return [e for e in self.excitations.values() if e.alive]

    def at_square(self, file, rank, color=None):
        for e in self.living():
            if e.file == file and e.rank == rank and (color is None or e.color == color):
                return e
        return None

    def potential(self, mover=None, split=None):
        V = np.zeros((NX, NY))
        # Shallow wells on every square: the board as a lattice of sites.
        for f in range(8):
            for r in range(8):
                V[self.masks[f, r]] += WELL
        # Finite barriers from other living pieces, weighted by occupation.
        for e in self.living():
            if mover is not None and e.pid == mover.pid:
                continue
            occ = self.square_probs(e)
            for f in range(8):
                for r in range(8):
                    p = occ[f, r]
                    if p < 0.02:
                        continue
                    x, y = square_center(f, r)
                    V += p * BARRIER * np.exp(-((self.grid.X - x) ** 2 + (self.grid.Y - y) ** 2) / (2 * 0.32 ** 2))
        if split is not None:
            V += self._beam_splitter(split)
        return V

    def _beam_splitter(self, targets):
        """A ridge between two target squares, so the packet splits."""
        (f1, r1), (f2, r2) = targets
        x1, y1 = square_center(f1, r1)
        x2, y2 = square_center(f2, r2)
        mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        dx, dy = x2 - x1, y2 - y1
        n = np.hypot(dx, dy) + 1e-9
        # Distance to the perpendicular bisector.
        dist = np.abs((self.grid.X - mx) * dx / n + (self.grid.Y - my) * dy / n)
        return RIDGE * np.exp(-dist ** 2 / (2 * 0.18 ** 2))

    def square_probs(self, exc):
        rho = exc.field.density()
        p = np.zeros((8, 8))
        for f in range(8):
            for r in range(8):
                p[f, r] = float(np.sum(rho[self.masks[f, r]]) * exc.field.dV)
        return p

    def display_field(self):
        """Combined complex field for the renderer: sum of living excitations."""
        psi = np.zeros((NX, NY), dtype=np.complex128)
        for e in self.living():
            psi += e.field.psi
        return psi

    def intended_targets(self, move):
        f, r = chess.square_file(move.to_square), chess.square_rank(move.to_square)
        return [(f, r)]

    def kick_toward(self, exc, file, rank, speed=3.2):
        x0, y0 = square_center(exc.file, exc.rank)
        x1, y1 = square_center(file, rank)
        dx, dy = x1 - x0, y1 - y0
        n = np.hypot(dx, dy) + 1e-9
        # Knights jump: a little extra speed so the packet can clear a barrier.
        if exc.piece_type == chess.KNIGHT:
            speed = 3.8
        exc.place(kx=speed * dx / n, ky=speed * dy / n)
        return n

    def flight_steps(self, distance, knight=False):
        speed = 3.8 if knight else 3.2
        # Free flight would take distance/speed. The target well speeds the
        # packet, so stop early enough that a two-square push peaks on target.
        t = max(0.24, 0.85 * distance / speed)
        return max(20, int(round(t / DT)))

    def evolve_mover(self, exc, V, steps):
        hook = self.on_evolve
        for i in range(steps):
            exc.field.step(V)
            if hook is not None:
                hook(i + 1, steps)
        return exc.field.prob(), exc.field.absorbed

    def split_move(self, move_a, move_b):
        """Put one piece into a superposition of two intended targets."""
        if not self.classical.is_legal(move_a):
            raise ValueError("first split leg is not a legal classical move")
        # Second leg need not be legal from the same square in classical chess;
        # it is a beam-splitter choice of two squares.
        piece = self.classical.piece_at(move_a.from_square)
        exc = self.at_square(chess.square_file(move_a.from_square), chess.square_rank(move_a.from_square), piece.color)
        t1 = (chess.square_file(move_a.to_square), chess.square_rank(move_a.to_square))
        t2 = (chess.square_file(move_b.to_square), chess.square_rank(move_b.to_square))
        # Beam splitter: two momentum components, then a ridge between the targets.
        x0, y0 = square_center(exc.file, exc.rank)
        left = lattice.Field(exc.field.nx, exc.field.ny, exc.field.Lx, exc.field.Ly,
                             exc.field.dt, exc.field.wd, exc.field.eta)
        right = lattice.Field(exc.field.nx, exc.field.ny, exc.field.Lx, exc.field.Ly,
                              exc.field.dt, exc.field.wd, exc.field.eta)
        speed = 3.8
        for field, (fx, fy) in ((left, t1), (right, t2)):
            x1, y1 = square_center(fx, fy)
            dx, dy = x1 - x0, y1 - y0
            n = np.hypot(dx, dy) + 1e-9
            field.set_packet(x0, y0, speed * dx / n, speed * dy / n, PACKET, PACKET)
        exc.field.psi = (left.psi + right.psi)
        exc.field.normalize()
        exc.field.absorbed = 0.0
        exc.field.steps = 0
        V = self.potential(mover=exc, split=(t1, t2))
        for fx, fy in (t1, t2):
            tx, ty = square_center(fx, fy)
            V = V - 5.0 * np.exp(-((self.grid.X - tx) ** 2 + (self.grid.Y - ty) ** 2) / (2 * 0.45 ** 2))
        self.evolve_mover(exc, V, SPLIT_STEPS)
        self.flying = exc.pid
        self.last_event = {"kind": "split", "targets": [algebraic(*t1), algebraic(*t2)],
                           "probs": self.square_probs(exc).tolist()}
        return self.last_event

    def play_intended(self, move):
        """Classical legality of the intent; quantum evolution decides the outcome."""
        if not self.classical.is_legal(move):
            raise ValueError(f"illegal classical intent: {move.uci()}")
        piece = self.classical.piece_at(move.from_square)
        exc = self.at_square(chess.square_file(move.from_square), chess.square_rank(move.from_square), piece.color)
        target = self.classical.piece_at(move.to_square)
        dist = self.kick_toward(exc, chess.square_file(move.to_square), chess.square_rank(move.to_square))
        V = self.potential(mover=exc)
        tx, ty = square_center(chess.square_file(move.to_square), chess.square_rank(move.to_square))
        V = V - 6.0 * np.exp(-((self.grid.X - tx) ** 2 + (self.grid.Y - ty) ** 2) / (2 * 0.45 ** 2))
        self.evolve_mover(exc, V, self.flight_steps(dist, exc.piece_type == chess.KNIGHT))
        self.flying = exc.pid
        capture = target is not None or self.classical.is_en_passant(move)
        if capture:
            return self._interact(exc, move)
        return self.measure_and_commit(exc, intended=move)

    def _interact(self, attacker, move):
        """Interaction vertex: two-quantum occupation amplitudes, then Born collapse."""
        victim_sq = move.to_square
        if self.classical.is_en_passant(move):
            victim_sq = move.to_square + (-8 if attacker.color == chess.WHITE else 8)
        victim = self.at_square(chess.square_file(victim_sq), chess.square_rank(victim_sq))
        if victim is None:
            return self.measure_and_commit(attacker, intended=move)
        # Evolve the victim briefly in the attacker's field so overlap is dynamical.
        Vv = self.potential(mover=victim)
        self.evolve_mover(victim, Vv, 20)
        pa = self.square_probs(attacker).ravel()
        pv = self.square_probs(victim).ravel()
        # Joint occupation: product, with extra weight on the capture square.
        joint = np.outer(pa, pv)
        cap = chess.square_file(move.to_square) * 8 + chess.square_rank(move.to_square)
        vic = chess.square_file(victim_sq) * 8 + chess.square_rank(victim_sq)
        joint[cap, vic] *= 1.8
        joint = joint / joint.sum()
        # Entangle the pair.
        attacker.partner = victim.pid
        victim.partner = attacker.pid
        concurrence = float(np.sqrt(max(0.0, 1.0 - np.sum(joint ** 2) / (np.sum(joint) ** 2 + 1e-15))))
        mi = _mutual_information(joint)
        idx = self.rng.choice(joint.ravel())
        a_cell, v_cell = divmod(idx, 64)
        af, ar = divmod(a_cell, 8)
        vf, vr = divmod(v_cell, 8)
        event = {
            "kind": "capture",
            "intended": move.uci(),
            "move": move.uci(),
            "attacker_found": algebraic(af, ar),
            "victim_found": algebraic(vf, vr),
            "concurrence": concurrence,
            "mutual_information": mi,
            "link": [attacker.pid, victim.pid],
        }
        captured = (af, ar) == (chess.square_file(move.to_square), chess.square_rank(move.to_square))
        if captured:
            victim.alive = False
            self._commit_classical(move, attacker, af, ar)
        else:
            # Failed capture: both pieces return, and the measured attempt still ends the turn.
            attacker.place()
            victim.place()
            self._advance_clocks()
        attacker.partner = victim.partner = None
        self.flying = None
        self.last_event = event
        self.history.append(event)
        return event

    def measurement_weights(self, exc, probs, lost, intended=None):
        """Born weights with occupied squares removed, except legal captures.

        Flight still uses the soft barriers in potential(). Exclusion is a
        board rule at measurement: one piece per square, not Pauli
        antisymmetry. Same-colour pawns stay distinguishable packets.
        """
        weights = np.append(np.asarray(probs, dtype=float).ravel(), lost)
        origin = chess.square(exc.file, exc.rank)
        for other in self.living():
            if other.pid == exc.pid:
                continue
            idx = other.file * 8 + other.rank
            if other.color != exc.color:
                cap = chess.Move(origin, chess.square(other.file, other.rank))
                if self.classical.is_legal(cap) and self.classical.is_capture(cap):
                    continue
            weights[idx] = 0.0
        return weights

    def measure_and_commit(self, exc, intended=None):
        probs = self.square_probs(exc)
        lost = exc.field.absorbed
        weights = self.measurement_weights(exc, probs, lost, intended)
        idx = self.rng.choice(weights)
        event = {"kind": "measure", "lost": lost, "probs": probs.tolist(),
                 "intended": intended.uci() if intended is not None else None}
        if idx is None or idx == 64:
            event["found"] = None
            event["outcome"] = "absorbed"
            self._return_and_pass(exc)
            self.flying = None
            self.last_event = event
            self.history.append(event)
            return event
        file, rank = divmod(idx, 8)
        event["found"] = algebraic(file, rank)
        occupant = self.at_square(file, rank)
        origin = (exc.file, exc.rank)
        if intended is not None:
            to_f, to_r = chess.square_file(intended.to_square), chess.square_rank(intended.to_square)
            if (file, rank) == (to_f, to_r) and (occupant is None or occupant.pid == exc.pid):
                self._commit_classical(intended, exc, file, rank)
                event["outcome"] = "arrived"
            elif occupant is not None and occupant.pid != exc.pid and occupant.color != exc.color:
                # Landed on an enemy: capture if classical board allows a capture to that square
                # or if the intended move was a capture.
                cap = chess.Move(intended.from_square, chess.square(file, rank))
                if self.classical.is_legal(cap) and self.classical.is_capture(cap):
                    occupant.alive = False
                    self._commit_classical(cap, exc, file, rank)
                    event["outcome"] = "tunnel-capture"
                    event["kind"] = "capture"
                else:
                    self._return_and_pass(exc)
                    event["outcome"] = "blocked"
            elif occupant is None or occupant.pid == exc.pid:
                # Quantum outcome: the packet was found on an empty square.
                # Classical rules judged the intent; the lattice decides where it landed.
                if (file, rank) == origin:
                    self._return_and_pass(exc)
                    event["outcome"] = "held"
                else:
                    self._relocate(exc, file, rank, promotion=intended.promotion)
                    event["outcome"] = "scattered" if (file, rank) != (to_f, to_r) else "arrived"
            else:
                self._return_and_pass(exc)
                event["outcome"] = "friendly-block"
        else:
            # Free measurement of a superposed piece: collapse to the found square if empty.
            occupant = self.at_square(file, rank)
            if occupant is None or occupant.pid == exc.pid:
                from_sq = chess.square(exc.file, exc.rank)
                to_sq = chess.square(file, rank)
                trial = chess.Move(from_sq, to_sq)
                if (file, rank) == origin:
                    self._return_and_pass(exc)
                    event["outcome"] = "held"
                elif self.classical.is_legal(trial):
                    self._commit_classical(trial, exc, file, rank)
                    event["outcome"] = "collapsed"
                else:
                    self._relocate(exc, file, rank)
                    event["outcome"] = "scattered"
            else:
                self._return_and_pass(exc)
                event["outcome"] = "collapsed-blocked"
        self.flying = None
        self.last_event = event
        self.history.append(event)
        return event

    def measure_flying(self):
        if self.flying is None:
            return {"kind": "measure", "outcome": "nothing-in-flight"}
        return self.measure_and_commit(self.excitations[self.flying])

    def _relocate(self, exc, file, rank, promotion=None):
        """Move a piece to the measured square, even if that landing was not a classical path."""
        from_sq = chess.square(exc.file, exc.rank)
        to_sq = chess.square(file, rank)
        if promotion is None and exc.piece_type == chess.PAWN and rank in (0, 7):
            promotion = chess.QUEEN
        move = chess.Move(from_sq, to_sq, promotion=promotion)
        # Prefer a legal classical update when the landing happens to be legal.
        if self.classical.is_legal(move):
            self._commit_classical(move, exc, file, rank)
            return
        piece = self.classical.piece_at(from_sq)
        self.classical.remove_piece_at(from_sq)
        self.classical.set_piece_at(to_sq, chess.Piece(promotion or piece.piece_type, piece.color))
        self._advance_clocks(reset_halfmove=True)
        self._spawn_from_classical()

    def _return_and_pass(self, exc):
        """Leave the piece on its origin square and end the turn."""
        exc.place()
        self._advance_clocks()

    def _advance_clocks(self, reset_halfmove=False):
        black_moved = self.classical.turn == chess.BLACK
        self.classical.turn = not self.classical.turn
        self.classical.ep_square = None
        if reset_halfmove:
            self.classical.halfmove_clock = 0
        else:
            self.classical.halfmove_clock += 1
        if black_moved:
            self.classical.fullmove_number += 1

    def _commit_classical(self, move, exc, file, rank):
        if move.promotion is None and exc.piece_type == chess.PAWN and rank in (0, 7):
            move = chess.Move(move.from_square, move.to_square, promotion=chess.QUEEN)
        self.classical.push(move)
        # Rebuild excitations from the classical board so castling, en passant
        # and promotion stay consistent, then restore the mover's measured square.
        seed_alive = {(e.color, e.piece_type, e.file, e.rank): e for e in self.living()}
        self._spawn_from_classical()
        # Place the moved piece's packet on the measured square (already true after respawn).
        mover = self.at_square(file, rank)
        if mover:
            mover.place()

    def snapshot(self):
        glyphs = []
        kets = []
        for e in self.living():
            probs = self.square_probs(e)
            lobes = []
            for f in range(8):
                for r in range(8):
                    if probs[f, r] >= 0.08:
                        x, y = square_center(f, r)
                        lobes.append({"file": f, "rank": r, "p": float(probs[f, r]), "x": x, "y": y})
            x, y = e.field.expectation()
            ket = piece_ket(probs, square_phases(e.field.density(), e.field.phase(), self.masks))
            glyphs.append({
                "id": e.pid,
                "glyph": e.glyph(),
                "label": piece_label(self.labels, e.color, e.piece_type, e.file),
                "color": "white" if e.color == chess.WHITE else "black",
                "file": e.file, "rank": e.rank,
                "x": x, "y": y,
                "norm": e.field.prob(),
                "lobes": lobes,
                "partner": e.partner,
                "ket": ket,
            })
            kets.append({"id": e.pid, "glyph": e.glyph(), "color": "white" if e.color == chess.WHITE else "black",
                         "collapsed": ket["collapsed"], "terms": ket["terms"]})
        dens = np.zeros((NX, NY))
        phase = np.zeros((NX, NY))
        best = np.zeros((NX, NY))
        for e in self.living():
            rho = e.field.density()
            dens += rho
            take = rho > best
            phase[take] = e.field.phase()[take]
            best[take] = rho[take]
        # A display wave with the incoherent density and the locally dominant phase.
        amp = np.sqrt(np.maximum(dens, 0.0))
        psi = amp * np.exp(1j * phase)
        links = []
        seen = set()
        for e in self.living():
            if e.partner and e.pid < e.partner and e.partner in self.excitations:
                other = self.excitations[e.partner]
                if other.alive:
                    links.append({"a": e.pid, "b": other.pid,
                                  "ax": e.field.expectation()[0], "ay": e.field.expectation()[1],
                                  "bx": other.field.expectation()[0], "by": other.field.expectation()[1],
                                  "brightness": 0.7})
        return {
            "fen": self.classical.fen(),
            "turn": "white" if self.classical.turn == chess.WHITE else "black",
            "legal": [m.uci() for m in self.classical.legal_moves],
            "glyphs": glyphs,
            "kets": kets,
            "links": links,
            "event": self.last_event,
            "flying": self.flying,
            "check": self.classical.is_check(),
            "over": self.classical.is_game_over(),
            "result": self.classical.result() if self.classical.is_game_over() else None,
            "nx": NX, "ny": NY, "Lx": LX, "Ly": LY,
            "psi_re": psi.real.astype(np.float32),
            "psi_im": psi.imag.astype(np.float32),
        }


def _mutual_information(joint):
    p = np.asarray(joint, dtype=float)
    p = p / p.sum()
    pa = p.sum(1)
    pb = p.sum(0)
    mi = 0.0
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            if p[i, j] > 0 and pa[i] > 0 and pb[j] > 0:
                mi += p[i, j] * np.log(p[i, j] / (pa[i] * pb[j]))
    return float(mi)


def interference_demo(seed=1):
    """Split a packet around a barrier and recombine: a visible interference pattern."""
    board = QuantumBoard(seed=seed)
    field = lattice.Field(NX, NY, LX, LY, DT, WD, ETA)
    field.set_packet(-2.5, 0.0, kx=3.6, ky=0.0, sx=0.35, sy=0.55)
    V = np.zeros((NX, NY))
    # Two slits in a wall.
    wall = (np.abs(field.X) < 0.18) & (np.abs(field.Y) > 0.55)
    V[wall] = 40.0
    frames = []
    for i in range(8):
        field.evolve(V, 18)
        frames.append(field.psi.copy())
    return field, frames
