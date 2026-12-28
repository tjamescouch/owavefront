"""A free Gaussian packet along the tube: nothing in the problem depends on z, so the
z part of the wave spreads as a free particle. Closed form, no SEL, no grid."""
import numpy as np


def free_gaussian_density(z, t, sz):
    """|phi(z, t)|^2 for phi(z, 0) ~ exp(-z^2 / (4 sz^2)), hbar = m = 1: a Gaussian whose
    standard deviation grows as sz sqrt(1 + (t / (2 sz^2))^2)."""
    s = sz * np.sqrt(1 + (t / (2 * sz**2))**2)
    return np.exp(-z**2 / (2 * s**2)) / (np.sqrt(2 * np.pi) * s)
