"""Seeded RNG for Born-rule measurements, so a match can be replayed."""
from __future__ import annotations

import numpy as np


class SeededRNG:
    def __init__(self, seed=1):
        self.seed = int(seed)
        self._rng = np.random.default_rng(self.seed)
        self.draws = []

    def random(self):
        u = float(self._rng.random())
        self.draws.append(u)
        return u

    def choice(self, weights):
        w = np.asarray(weights, dtype=float)
        total = float(w.sum())
        if total <= 0:
            return None
        u = self.random() * total
        cdf = np.cumsum(w)
        idx = int(np.searchsorted(cdf, u, side="right"))
        return min(idx, len(w) - 1)

    def state(self):
        return {"seed": self.seed, "draws": list(self.draws)}
