"""Independent answers, no SEL: used by the tests and by the examples.

partial_waves / partial_waves_current / partial_waves_expectations:
the 2D problem in polar coordinates with no Cartesian grid and no time steps.

In polar coordinates the flux only shifts the angular momentum, m -> m - alpha
(Aharonov & Bohm 1959). Each partial wave is a radial problem, diagonalised and
evolved exactly in time. The gauge matches schrodinger.sel: the cut is on
theta = 0, where psi jumps by exp(2 pi i alpha), while the gauge-covariant
probability current J = Im(psi* (grad - i A) psi) is smooth everywhere.
"""
import numpy as np
from scipy.optimize import brentq
from scipy.special import jv, yv


def _partial_wave_eval(p, t, points, want_current=False, mmax=100, R=19.0, n=480, nth=512):
    r = R * np.arange(1, n + 1) / (n + 1)
    k = np.pi * np.arange(1, n + 1) / R
    B = np.sqrt(2 / (n + 1)) * np.sin(np.outer(r, k))            # sine basis on the radial grid
    T = (B * (k**2 / 2)) @ B.T
    V = p["Vt"] / (1 + np.exp((r - p["a"]) / p["soft"]))
    th = 2 * np.pi * (np.arange(nth) + 0.5) / nth
    X, Y = np.outer(r, np.cos(th)), np.outer(r, np.sin(th))
    y0 = p.get("y0", 0.0)
    psi0 = (np.exp(-(X - p["x0"])**2 / (4 * p["sx"]**2) - (Y - y0)**2 / (4 * p["sy"]**2)
                   + 1j * p["k0"] * (X - (Y - y0)**2 / (2 * p["F"])))
            / np.sqrt(2 * np.pi * p["sx"] * p["sy"]))
    pr = np.hypot(*points.T)
    pth = np.mod(np.arctan2(points[:, 1], points[:, 0]), 2 * np.pi)
    P = np.sin(np.outer(pr, k)) * np.sqrt(2 / (n + 1))           # basis at the query points
    dP = (np.cos(np.outer(pr, k)) * k) * np.sqrt(2 / (n + 1)) if want_current else None
    out = np.zeros(len(points), complex)
    dpsi_dr = np.zeros(len(points), complex) if want_current else None
    dpsi_dth_r = np.zeros(len(points), complex) if want_current else None
    for m in range(-mmax, mmax + 1):
        nu = m - p["alpha"]
        u0 = np.sqrt(r) * (psi0 @ np.exp(-1j * nu * th)) / nth
        E, W = np.linalg.eigh(T + np.diag(V + (nu**2 - 0.25) / (2 * r**2)))
        u = W @ (np.exp(-1j * E * t) * (W.T @ u0))
        coeff = B.T @ u
        up = P @ coeff
        phase = np.exp(1j * nu * pth)
        psi_m = (up / np.sqrt(pr)) * phase
        out += psi_m
        if want_current:
            dup = dP @ coeff
            dpsi_dr += (dup / np.sqrt(pr) - 0.5 * up / (pr**1.5)) * phase
            dpsi_dth_r += (1j * nu / pr) * psi_m
    if not want_current:
        return out
    Jr = np.imag(np.conj(out) * dpsi_dr)
    Jth = np.imag(np.conj(out) * dpsi_dth_r)
    J = np.c_[Jr * np.cos(pth) - Jth * np.sin(pth), Jr * np.sin(pth) + Jth * np.cos(pth)]
    return out, J


def partial_waves(p, t, points, mmax=100, R=19.0, n=480, nth=512):
    """psi(points, t) for an (N, 2) array of points."""
    return _partial_wave_eval(p, t, points, want_current=False, mmax=mmax, R=R, n=n, nth=nth)


def partial_waves_current(p, t, points, mmax=100, R=19.0, n=480, nth=512):
    """(psi, J) at (points, t) for an (N, 2) array of points, where J = (Jx, Jy) is the
    gauge-invariant probability current density Im(psi* (grad - i A) psi)."""
    return _partial_wave_eval(p, t, points, want_current=True, mmax=mmax, R=R, n=n, nth=nth)


def partial_waves_expectations(p, t, mmax=100, R=19.0, n=480, nth=256):
    """Polar-quadrature (norm, <r>, <p - A>) on the disk r < R at time t, with no Cartesian grid."""
    r = R * np.arange(1, n + 1) / (n + 1)
    dr = R / (n + 1)
    th = 2 * np.pi * (np.arange(nth) + 0.5) / nth
    dth = 2 * np.pi / nth
    R2, TH2 = np.meshgrid(r, th, indexing="ij")
    pts = np.c_[(R2 * np.cos(TH2)).ravel(), (R2 * np.sin(TH2)).ravel()]
    psi, J = partial_waves_current(p, t, pts, mmax=mmax, R=R, n=n, nth=512)
    w = R2.ravel() * dr * dth
    rho = np.abs(psi)**2
    norm = float((rho * w).sum())
    rmean = np.array([float((pts[:, 0] * rho * w).sum()), float((pts[:, 1] * rho * w).sum())])
    pmean = np.array([float((J[:, 0] * w).sum()), float((J[:, 1] * w).sum())])
    return norm, rmean, pmean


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


def ring_ground_energy(alpha, ra, rb):
    """Exact Phi_0-periodic ground-state energy min_{m in Z} ring_energy(|m - alpha|, ra, rb)."""
    if not np.isfinite(alpha):
        raise ValueError(f"ring_ground_energy: needs a finite flux alpha, not {alpha}")
    m0 = int(np.floor(alpha))
    return min(ring_energy(abs(m - alpha), ra, rb) for m in (m0, m0 + 1))
