"""Board geometry on the owavefront lattice.

The 8×8 board sits in the middle of the box. Square (file, rank) = (0,0) is a1
for White's view, matching python-chess: file 0 is the a-file, rank 0 is rank 1.
"""
from __future__ import annotations

import numpy as np

SQUARE = 1.0
BOARD = 8 * SQUARE
# Box a little larger than the board so absorbing edges sit outside play.
LX = 16.0
LY = 16.0
NX = 96
NY = 96
DT = 0.012
WD = 2.2
ETA = 8.0
PACKET = 0.42


def square_center(file, rank):
    x = (file + 0.5) * SQUARE - 4.0
    y = (rank + 0.5) * SQUARE - 4.0
    return x, y


def square_of(x, y):
    file = int(np.floor(x + 4.0))
    rank = int(np.floor(y + 4.0))
    if 0 <= file < 8 and 0 <= rank < 8:
        return file, rank
    return None


def square_masks(X, Y):
    """Boolean masks, one per square, shape (8, 8, nx, ny)."""
    masks = np.zeros((8, 8, X.shape[0], X.shape[1]), dtype=bool)
    for f in range(8):
        for r in range(8):
            x0, y0 = -4.0 + f * SQUARE, -4.0 + r * SQUARE
            masks[f, r] = (X >= x0) & (X < x0 + SQUARE) & (Y >= y0) & (Y < y0 + SQUARE)
    return masks


def algebraic(file, rank):
    return "abcdefgh"[file] + str(rank + 1)


def parse_square(name):
    return ord(name[0]) - 97, int(name[1]) - 1
