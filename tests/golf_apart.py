"""A second solver for quantum golf's tests, sharing nothing with the first: no .sel file,
no table and no number from examples/golf. The walls are written down again from the
README's drawing of the hole, the kinetic step is an FFT on a periodic box, and there are
no absorbing edges: the box is so wide that nothing comes back within the flight. It is a
check on the solver, never a way to play."""
import numpy as np
from scipy import fft

WALL, BANK, SOFT, SPOT = 100.0, 27.0, 0.1, 0.75        # heights, how sharp the walls are, the ball


def below(a):
    return 1 / (1 + np.exp(np.clip(a / SOFT, -700, 700)))


def slab(v, lo, hi):
    return below(np.maximum(lo - v, v - hi))


def hole(X, Y):
    """The potential of the hole, where there is room for a ball, and where the bank is."""
    gaps = np.maximum(slab(Y, -0.59, 1.09), slab(Y, 1.43, 3.11))
    wall = slab(X, -1.2, -0.8) * (1 - gaps)
    bank = below(np.maximum(3.25, 5.0 - (Y + 0.5)**2 / 5.8) - X)
    return np.maximum(WALL * wall, BANK * bank), 1 - np.maximum(wall, bank), bank


def fly(tee, k, times, size=(56.0, 42.0), cells=(480, 360), dt=0.0025):
    """Putt from tee with momentum k: the chances of being in the cup and on the fairway at
    each of these times, and the density at the last on (x, y)."""
    (Lx, Ly), (nx, ny) = size, cells
    x, y = (np.arange(nx) / nx - 0.5) * Lx, (np.arange(ny) / ny - 0.5) * Ly
    X, Y = np.meshgrid(x, y, indexing="ij")
    V, room, bank = hole(X, Y)
    dA = Lx * Ly / nx / ny
    psi = room * np.exp(-((X - tee[0])**2 + (Y - tee[1])**2) / (4 * SPOT**2) + 1j * (k[0] * X + k[1] * Y))
    psi /= np.sqrt((abs(psi)**2).sum() * dA)
    p, q = (2 * np.pi * fft.fftfreq(n, L / n) for n, L in ((nx, Lx), (ny, Ly)))
    move, half = np.exp(-0.5j * dt * (p[:, None]**2 + q**2)), np.exp(-0.5j * dt * V)
    # how much of each cell is in the cup
    s = (np.arange(8) + 0.5) / 8 - 0.5
    cup = np.mean([np.hypot(X + a * Lx / nx - 4.05, Y + b * Ly / ny + 1.15) <= 1.15 for a in s for b in s], axis=0)
    fair = (abs(X) <= 9) & (abs(Y) <= 5.5) & (bank < 0.5)
    holed, onfair, n = [], [], 0
    for t in times:
        while n < round(t / dt):
            psi = half * fft.ifft2(move * fft.fft2(half * psi, workers=4), workers=4)
            n += 1
        d = abs(psi)**2 * dA
        holed.append((d * cup).sum()); onfair.append((d * fair).sum())
    assert abs(d.sum() - 1) < 1e-9
    return np.array(holed), np.array(onfair), x, y, d
