"""Independent answers, no SEL: used by the tests and by the examples.

partial_waves: the 2D problem with no Cartesian grid and no time steps.

In polar coordinates the flux only shifts the angular momentum, m -> m - alpha
(Aharonov & Bohm 1959). Each partial wave is a radial problem, diagonalised and
evolved exactly in time. The gauge matches schrodinger.sel: the cut is on
theta = 0, where psi jumps by exp(2 pi i alpha).
"""
import numpy as np
from scipy.optimize import brentq
from scipy.special import jv, yv


def partial_waves(p, t, points, mmax=100, R=19.0, n=480, nth=512):
    """psi(points, t) for an (N, 2) array of points."""
    r = R * np.arange(1, n + 1) / (n + 1)
    dr = R / (n + 1)
    k = np.pi * np.arange(1, n + 1) / R
    B = np.sqrt(2 / (n + 1)) * np.sin(np.outer(r, k))            # sine basis on the grid
    T = (B * (k**2 / 2)) @ B.T
    V = p["Vt"] / (1 + np.exp((r - p["a"]) / p["soft"]))
    th = 2 * np.pi * (np.arange(nth) + 0.5) / nth
    X, Y = np.outer(r, np.cos(th)), np.outer(r, np.sin(th))
    psi0 = (np.exp(-(X - p["x0"])**2 / (4 * p["sx"]**2) - Y**2 / (4 * p["sy"]**2)
                   + 1j * p["k0"] * (X - Y**2 / (2 * p["F"]))) / np.sqrt(2 * np.pi * p["sx"] * p["sy"]))
    pr = np.hypot(*points.T)
    pth = np.mod(np.arctan2(points[:, 1], points[:, 0]), 2 * np.pi)
    P = np.sin(np.outer(pr, k)) * np.sqrt(2 / (n + 1))           # basis at the points
    out = np.zeros(len(points), complex)
    for m in range(-mmax, mmax + 1):
        nu = m - p["alpha"]
        u0 = np.sqrt(r) * (psi0 @ np.exp(-1j * nu * th)) / nth
        E, W = np.linalg.eigh(T + np.diag(V + (nu**2 - 0.25) / (2 * r**2)))
        u = W @ (np.exp(-1j * E * t) * (W.T @ u0))
        out += (P @ (B.T @ u)) / np.sqrt(pr) * np.exp(1j * nu * pth)
    return out


def ring_energy(nu, ra, rb):
    """Lowest energy k^2/2 on the ring ra < r < rb with psi = 0 on both walls, for the
    angular order nu = |m - alpha|: the first root of J_nu(k ra) Y_nu(k rb) - J_nu(k rb) Y_nu(k ra)."""
    nu = abs(nu)
    if not (0 < ra < rb < np.inf and nu < np.inf):
        raise ValueError(f"ring_energy: needs 0 < ra < rb and a finite order, not ra = {ra}, rb = {rb}, nu = {nu}")

    def f(k):
        with np.errstate(all="ignore"):
            return jv(nu, k * ra) * yv(nu, k * rb) - jv(nu, k * rb) * yv(nu, k * ra)

    # Between these two lies the lowest k. With u = sqrt(r) R the ring is a box of width w
    # under the potential (nu^2 - 1/4) / r^2. Below: the least of that potential, and the
    # full disk r < rb, which is roomier (its lowest k rb is above 2.404 and sqrt(nu (nu + 2))).
    # Above: the most of it, on the whole ring or on its outer half, which is tighter.
    w, c, mid = rb - ra, nu**2 - 0.25, (ra + rb) / 2
    low = max((np.pi / w)**2 + min(c / ra**2, c / rb**2), 2.404**2 / rb**2, nu * (nu + 2) / rb**2)
    high = min((np.pi / w)**2 + max(c / ra**2, c / rb**2), (2 * np.pi / w)**2 + max(c / mid**2, c / rb**2))
    low, high = 0.999 * np.sqrt(low), 1.001 * np.sqrt(high)
    # Roots are more than 1 / rb apart, so steps a tenth of that cannot jump over a pair.
    ks = np.linspace(low, high, 2 + int(10 * rb * (high - low)))
    v = f(ks)
    if not np.all(np.isfinite(v)):
        raise ValueError(f"ring_energy: Bessel functions of order {nu} overflow for ra = {ra}, rb = {rb}")
    at = np.flatnonzero(np.sign(v[1:]) != np.sign(v[:-1]))
    if not at.size:
        raise ValueError(f"ring_energy: no level found for nu = {nu}, ra = {ra}, rb = {rb}")
    return brentq(f, ks[at[0]], ks[at[0] + 1], xtol=1e-14)**2 / 2
