"""Lattice Schrödinger field on owavefront's sine-basis grid.

`sel/schrodinger.sel` already evolves the time-dependent Schrödinger equation
with a static potential. Chess needs a potential that changes with the pieces
and many excitations at once, which that compiled program does not do. This
module is the same Strang splitting on the same cell-centred grid: half a
potential kick, the exact sine-basis kinetic step (hard walls at ±L/2), half a
potential kick, then the absorbing edges and the probability ledger.

Units are ħ = m = 1, as in the SEL solver. The kinetic eigenvalues are
`(π m / L)² / 2` for mode m = 1..n, matching `sel/setup.sel`.
"""
from __future__ import annotations

import numpy as np
from scipy.fft import dst

# Same drift limit as owave.py: inside + absorbed must stay this close to 1.
DRIFT = 1e-9


class Drift(RuntimeError):
    pass


def axis_grid(n, L):
    """Cell centres, as in sel/setup.sel: L * ((i+1)/(n+1) - 1/2)."""
    i = np.arange(n)
    return L * ((i + 1) / (n + 1) - 0.5)


def cell_volume(nx, ny, Lx, Ly, nz=1, Lz=2.0):
    return Lx * Ly * Lz / ((nx + 1) * (ny + 1) * (nz + 1))


def sine_basis(n):
    """Orthonormal sine modes of sel/setup.sel, shape (n, n): sb[i, m]."""
    i = np.arange(1, n + 1)[:, None]
    m = np.arange(1, n + 1)[None, :]
    return np.sqrt(2.0 / (n + 1)) * np.sin(np.pi * i * m / (n + 1))


def dst_forward(psi, axis=-1):
    """Coefficients in the orthonormal sine basis, matching setup.sel's sb."""
    n = psi.shape[axis]
    # scipy dst(..., type=1) is the unnormalised sum; SEL multiplies by sqrt(2/(n+1)).
    return dst(psi, type=1, axis=axis) * np.sqrt(1.0 / (2.0 * (n + 1)))


def dst_inverse(coeff, axis=-1):
    """The orthonormal sine transform is its own inverse."""
    return dst_forward(coeff, axis=axis)


def kinetic_1d(psi, L, tau, axis):
    """Exact exp(-i T tau) on one axis in the sine basis."""
    n = psi.shape[axis]
    m = np.arange(1, n + 1)
    energy = (np.pi * m / L) ** 2 / 2
    phase = np.exp(-1j * energy * tau)
    shape = [1] * psi.ndim
    shape[axis] = n
    spec = dst_forward(psi, axis=axis)
    spec = spec * phase.reshape(shape)
    return dst_inverse(spec, axis=axis)


def kinetic_2d(psi, Lx, Ly, dt):
    """Strang kinetic step of schrodinger.sel in 2D (nz = 1, no flux): Tx dt/2, Ty dt, Tx dt/2."""
    q = kinetic_1d(psi, Lx, dt / 2, axis=-2)
    q = kinetic_1d(q, Ly, dt, axis=-1)
    return kinetic_1d(q, Lx, dt / 2, axis=-2)


def ramp(s, L, w):
    return np.maximum(0.0, (np.abs(s) - (L / 2 - w)) / w)


def absorber(x, y, Lx, Ly, wd, eta, dt):
    """The x/y absorbing mask of sel/setup.sel, for nz = 1."""
    rx = ramp(x, Lx, wd)[:, None]
    ry = ramp(y, Ly, wd)[None, :]
    return np.exp(-eta * dt * (rx ** 2 + ry ** 2))


class Field:
    """One complex lattice field, or a stack of them sharing a grid."""

    def __init__(self, nx=96, ny=96, Lx=16.0, Ly=16.0, dt=0.01, wd=2.0, eta=8.0):
        self.nx, self.ny = nx, ny
        self.Lx, self.Ly = Lx, Ly
        self.dt = dt
        self.wd, self.eta = wd, eta
        self.x = axis_grid(nx, Lx)
        self.y = axis_grid(ny, Ly)
        self.X, self.Y = np.meshgrid(self.x, self.y, indexing="ij")
        self.dV = cell_volume(nx, ny, Lx, Ly)
        self.M = absorber(self.x, self.y, Lx, Ly, wd, eta, dt)
        self.psi = np.zeros((nx, ny), dtype=np.complex128)
        self.absorbed = 0.0
        self.steps = 0

    def copy(self):
        other = Field(self.nx, self.ny, self.Lx, self.Ly, self.dt, self.wd, self.eta)
        other.psi = self.psi.copy()
        other.absorbed = self.absorbed
        other.steps = self.steps
        return other

    def prob(self, psi=None):
        z = self.psi if psi is None else psi
        return float(np.sum(np.abs(z) ** 2) * self.dV)

    def density(self):
        return np.abs(self.psi) ** 2

    def phase(self):
        return np.angle(self.psi)

    def set_packet(self, x0, y0, kx=0.0, ky=0.0, sx=0.35, sy=0.35):
        env = np.exp(-((self.X - x0) ** 2) / (4 * sx ** 2) - ((self.Y - y0) ** 2) / (4 * sy ** 2))
        raw = env * np.exp(1j * (kx * self.X + ky * self.Y))
        nrm = np.sqrt(np.sum(np.abs(raw) ** 2) * self.dV)
        self.psi = raw / nrm
        self.absorbed = 0.0
        self.steps = 0
        return self

    def normalize(self):
        nrm = np.sqrt(self.prob())
        if nrm > 0:
            self.psi = self.psi / nrm
        return self

    def potential_kick(self, V, tau):
        self.psi *= np.exp(-1j * V * tau)

    def step(self, V):
        """One time step: damp, then V/2, kinetic, V/2. Ledger matches owave.py."""
        before = self.prob()
        self.psi *= self.M
        taken = before - self.prob()
        self.absorbed += taken
        self.potential_kick(V, self.dt / 2)
        self.psi = kinetic_2d(self.psi, self.Lx, self.Ly, self.dt)
        self.potential_kick(V, self.dt / 2)
        inside = self.prob()
        total = inside + self.absorbed
        if not np.isfinite(total) or abs(total - 1) >= DRIFT:
            raise Drift(f"step {self.steps}: inside + absorbed = {total!r}")
        self.steps += 1
        return inside, self.absorbed

    def evolve(self, V, steps):
        inside = self.prob()
        for _ in range(steps):
            inside, _ = self.step(V)
        return inside, self.absorbed

    def expectation(self):
        rho = self.density()
        p = rho.sum()
        if p <= 0:
            return 0.0, 0.0
        return float((rho * self.X).sum() / p), float((rho * self.Y).sum() / p)

    def energy(self, V):
        """⟨T + V⟩. Kinetic energy is the sine-basis spectral sum, matching setup.sel."""
        spec = dst_forward(dst_forward(self.psi, axis=0), axis=1)
        mx = np.arange(1, self.nx + 1)[:, None]
        my = np.arange(1, self.ny + 1)[None, :]
        T = (np.pi * mx / self.Lx) ** 2 / 2 + (np.pi * my / self.Ly) ** 2 / 2
        kinetic = float(np.sum(T * np.abs(spec) ** 2))
        pot = float(np.sum(V * np.abs(self.psi) ** 2))
        # The orthonormal DST is unitary on the cell index; multiply by cell volume
        # after converting the discrete L2 norm of psi to the continuum norm.
        scale = self.dV
        return (kinetic + pot) * scale

    def _energy_fd(self, V):
        psi = self.psi
        dx = self.Lx / (self.nx + 1)
        dy = self.Ly / (self.ny + 1)
        # 5-point Laplacian with psi=0 outside, matching the hard walls.
        pad = np.pad(psi, 1, mode="constant")
        lap = (
            (pad[2:, 1:-1] - 2 * psi + pad[:-2, 1:-1]) / dx ** 2
            + (pad[1:-1, 2:] - 2 * psi + pad[1:-1, :-2]) / dy ** 2
        )
        dens = np.vdot(psi, -0.5 * lap).real * self.dV
        pot = float(np.sum(V * np.abs(psi) ** 2) * self.dV)
        return float(dens + pot)


def gaussian_packet(field, x0, y0, kx=0.0, ky=0.0, sx=0.35, sy=0.35):
    field.set_packet(x0, y0, kx, ky, sx, sy)
    return field.psi


def square_probability(field, mask):
    return float(np.sum(field.density() * mask) * field.dV)


def born_sample(weights, rng):
    """Draw an index from unnormalised non-negative weights (Born rule)."""
    w = np.asarray(weights, dtype=float)
    total = w.sum()
    if total <= 0:
        return None, 0.0
    u = rng.random() * total
    cdf = np.cumsum(w)
    idx = int(np.searchsorted(cdf, u, side="right"))
    idx = min(idx, len(w) - 1)
    return idx, total


def rectangular_transmission(E, V0, width, hbar=1.0, mass=1.0):
    """Plane-wave transmission of a 1D rectangular barrier of height V0 and width `width`."""
    if E <= 0:
        return 0.0
    if abs(E - V0) < 1e-14:
        # finite limit of the E -> V0 formula
        k = np.sqrt(2 * mass * E) / hbar
        return float(1.0 / (1.0 + (mass * V0 * width ** 2) / (2 * hbar ** 2)))
    if E < V0:
        kappa = np.sqrt(2 * mass * (V0 - E)) / hbar
        denom = 1.0 + (V0 ** 2) * np.sinh(kappa * width) ** 2 / (4 * E * (V0 - E))
        return float(1.0 / denom)
    k2 = np.sqrt(2 * mass * (E - V0)) / hbar
    denom = 1.0 + (V0 ** 2) * np.sin(k2 * width) ** 2 / (4 * E * (E - V0))
    return float(1.0 / denom)
