"""Live display wave: idle packets keep evolving, and move flights publish every step.

Game rules still read the held board. This module only copies those fields for
the picture, steps the copies, and packs the same ψ / glyph / ket payload the
viewer already draws. The browser feeds each frame into owavefront's live
point-cloud run.
"""
from __future__ import annotations

import threading
import time

import numpy as np

from qchess.braket import piece_ket, square_phases
from qchess.geometry import square_center
from qchess.quantum import WELL

# Idle display copies may breathe, but a packet that walks off its square is
# put back so the board stays readable between moves.
DRIFT = 0.38


def _square_probs(board, field):
    rho = field.density()
    p = np.zeros((8, 8))
    for f in range(8):
        for r in range(8):
            p[f, r] = float(np.sum(rho[board.masks[f, r]]) * field.dV)
    return p


def _overlay(board, fields):
    glyphs = []
    kets = []
    for e in board.living():
        field = fields.get(e.pid, e.field)
        probs = _square_probs(board, field)
        lobes = []
        for f in range(8):
            for r in range(8):
                if probs[f, r] >= 0.08:
                    x, y = square_center(f, r)
                    lobes.append({"file": f, "rank": r, "p": float(probs[f, r]), "x": x, "y": y})
        x, y = field.expectation()
        ket = piece_ket(probs, square_phases(field.density(), field.phase(), board.masks))
        color = "white" if e.color else "black"
        glyphs.append({
            "id": e.pid, "glyph": e.glyph(), "color": color,
            "file": e.file, "rank": e.rank, "x": x, "y": y,
            "norm": field.prob(), "lobes": lobes, "partner": e.partner, "ket": ket,
        })
        kets.append({"id": e.pid, "glyph": e.glyph(), "color": color,
                     "collapsed": ket["collapsed"], "terms": ket["terms"]})
    return glyphs, kets


def pack_wave(board, fields=None, overlay_fields=None):
    fields = fields or {e.pid: e.field for e in board.living()}
    if overlay_fields is None:
        overlay_fields = fields
    psi = np.zeros_like(board.grid.psi)
    dens = np.zeros(psi.shape)
    phase = np.zeros(psi.shape)
    best = np.zeros(psi.shape)
    for e in board.living():
        field = fields.get(e.pid, e.field)
        psi_e = field.psi
        rho = np.abs(psi_e) ** 2
        dens += rho
        take = rho > best
        phase[take] = np.angle(psi_e)[take]
        best[take] = rho[take]
    amp = np.sqrt(np.maximum(dens, 0.0))
    display = amp * np.exp(1j * phase)
    glyphs, kets = _overlay(board, overlay_fields)
    return {
        "psi_re": display.real.astype(np.float32).reshape(-1).tolist(),
        "psi_im": display.imag.astype(np.float32).reshape(-1).tolist(),
        "glyphs": glyphs,
        "kets": kets,
        "nx": board.grid.nx,
        "ny": board.grid.ny,
    }


class LiveWave:
    def __init__(self, match, hz=12.0):
        self.match = match
        self.hz = hz
        self.lock = threading.Lock()
        self.fields = {}
        self.frame = None
        self.seq = 0
        self.paused = False
        self._stop = threading.Event()
        self._thread = None
        self._well = None
        self.guard = None
        self.sync_from_board()

    def _potential(self):
        if self._well is None:
            V = np.zeros((self.match.board.grid.nx, self.match.board.grid.ny))
            for f in range(8):
                for r in range(8):
                    V[self.match.board.masks[f, r]] += WELL
            self._well = V
        return self._well

    def sync_from_board(self):
        board = self.match.board
        self.fields = {e.pid: e.field.copy() for e in board.living()}
        self.publish_board(board)

    def publish_board(self, board=None):
        board = board or self.match.board
        packed = pack_wave(board)
        with self.lock:
            self.seq += 1
            packed["seq"] = self.seq
            self.frame = packed

    def publish_display(self):
        # The cloud breathes with the display copies; glyphs and kets stay on the
        # held board so resting packets are not mistaken for a split.
        board_fields = {e.pid: e.field for e in self.match.board.living()}
        packed = pack_wave(self.match.board, self.fields, overlay_fields=board_fields)
        with self.lock:
            self.seq += 1
            packed["seq"] = self.seq
            self.frame = packed

    def snapshot(self):
        with self.lock:
            if self.frame is None:
                self.publish_board()
            return dict(self.frame)

    def tick_idle(self):
        if self.paused:
            return
        board = self.match.board
        living = {e.pid for e in board.living()}
        if set(self.fields) != living:
            if self.guard is None:
                self.sync_from_board()
            else:
                with self.guard:
                    if not self.paused:
                        self.sync_from_board()
            return
        V = self._potential()
        for field in list(self.fields.values()):
            if self.paused:
                return
            field.step(V)
        if self.paused:
            return
        for e in board.living():
            field = self.fields.get(e.pid)
            if field is None:
                continue
            x, y = field.expectation()
            x0, y0 = square_center(e.file, e.rank)
            if (x - x0) ** 2 + (y - y0) ** 2 > DRIFT ** 2:
                self.fields[e.pid] = e.field.copy()
        if self.guard is None:
            self.publish_display()
        else:
            with self.guard:
                if not self.paused:
                    self.publish_display()

    def pause(self):
        self.paused = True

    def resume(self):
        self.sync_from_board()
        self.paused = False

    def start(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="qchess-live", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def _loop(self):
        period = 1.0 / self.hz
        while not self._stop.is_set():
            t0 = time.monotonic()
            try:
                self.tick_idle()
            except Exception:
                pass
            dt = period - (time.monotonic() - t0)
            self._stop.wait(max(dt, 0.01))
