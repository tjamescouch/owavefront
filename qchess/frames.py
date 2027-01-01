"""Sample the display wave while a packet evolves. Rendering stays in the viewer."""
from __future__ import annotations

import numpy as np

CAP = 24


def capture(board):
    """One display frame: combined ψ and the glyph overlay the page already draws."""
    snap = board.snapshot()
    return {
        "psi_re": np.asarray(snap["psi_re"], dtype=np.float32),
        "psi_im": np.asarray(snap["psi_im"], dtype=np.float32),
        "glyphs": snap["glyphs"],
        "links": snap["links"],
        "kets": snap["kets"],
    }


class FrameLog:
    """Collect a bounded set of frames from QuantumBoard.on_evolve."""

    def __init__(self, board, cap=CAP):
        self.board = board
        self.cap = cap
        self.frames = []

    def grab(self):
        self.frames.append(capture(self.board))
        if len(self.frames) > self.cap:
            # Keep the first and last; thin the interior so a long flight still fits.
            kept = [self.frames[0]]
            interior = self.frames[1:-1]
            step = max(1, len(interior) // (self.cap - 2))
            kept.extend(interior[::step][: self.cap - 2])
            kept.append(self.frames[-1])
            self.frames = kept

    def on_step(self, step, total):
        stride = max(1, total // 8)
        if step == 1 or step == total or step % stride == 0:
            self.grab()

    def pack(self, kind):
        frames = self.frames
        seconds = min(1.4, max(0.55, 0.05 * max(len(frames), 1)))
        if kind == "measure":
            seconds = min(0.7, max(0.4, 0.08 * max(len(frames), 1)))
        return {"kind": kind, "seconds": seconds, "frames": frames}
