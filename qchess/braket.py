"""Dirac notation for a piece: square amplitudes from occupation and phase.

The viewer only formats the term list. Relative phase is taken against the
leading square so a global phase does not change the printed ket.
"""
from __future__ import annotations

import math

import numpy as np

from qchess.geometry import algebraic

SIGNIFICANT = 0.04
# A resting packet sits near 0.58 on its square and ~0.10 on each neighbour.
# Treat that spill as collapsed; a split puts two squares in the same band.
COLLAPSED = 0.50
SPILL = 0.16
MAX_TERMS = 6


def square_phases(density, phase, masks):
    """Probability-weighted circular mean of `phase` on each square."""
    out = np.zeros((8, 8))
    for f in range(8):
        for r in range(8):
            w = density[masks[f, r]]
            total = float(np.sum(w))
            if total <= 0:
                continue
            z = np.sum(w * np.exp(1j * phase[masks[f, r]]))
            out[f, r] = float(np.angle(z))
    return out


def is_collapsed(probs, collapsed_at=COLLAPSED, spill=SPILL):
    order = np.sort(np.asarray(probs, dtype=float).ravel())[::-1]
    if order[0] <= 0:
        return True
    second = float(order[1]) if order.size > 1 else 0.0
    return bool(order[0] >= collapsed_at and second < spill)


def piece_ket(probs, phases, significant=SIGNIFICANT, collapsed_at=COLLAPSED):
    """Ket terms for one piece. `probs` and `phases` are 8×8 arrays."""
    terms = []
    for f in range(8):
        for r in range(8):
            p = float(probs[f, r])
            if p < significant:
                continue
            mag = math.sqrt(p)
            ph = float(phases[f, r])
            terms.append({
                "square": algebraic(f, r),
                "file": f,
                "rank": r,
                "p": p,
                "re": mag * math.cos(ph),
                "im": mag * math.sin(ph),
            })
    terms.sort(key=lambda t: -t["p"])
    if not terms:
        return {"collapsed": True, "terms": []}
    lead = complex(terms[0]["re"], terms[0]["im"])
    rot = complex(np.exp(-1j * np.angle(lead))) if abs(lead) else 1.0 + 0.0j
    for t in terms:
        z = complex(t["re"], t["im"]) * rot
        t["re"] = float(z.real)
        t["im"] = float(z.imag)
    collapsed = is_collapsed(probs, collapsed_at=collapsed_at) or len(terms) == 1
    if collapsed:
        terms = terms[:1]
    else:
        terms = terms[:MAX_TERMS]
    return {"collapsed": collapsed, "terms": terms}


def amplitude_norm(ket):
    return float(sum(t["re"] ** 2 + t["im"] ** 2 for t in ket["terms"]))
