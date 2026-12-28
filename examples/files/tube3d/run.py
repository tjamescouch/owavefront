"""The full 3D solve with a straight tube, and what it reduces to: the 2D answer across
the tube times a free Gaussian along it.

    python examples/files/tube3d/run.py          # about 40 s; writes tube3d.png
"""
import importlib.util
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

here = pathlib.Path(__file__).resolve().parent
ROOT = here.parents[2]
sys.path.insert(1, str(ROOT))                            # after this folder, so `reference` is ours
import owave
import reference                                         # the free Gaussian (this folder)

_spec = importlib.util.spec_from_file_location("partial_waves", ROOT / "reference.py")
partial = importlib.util.module_from_spec(_spec)         # the repo's partial-wave solution
_spec.loader.exec_module(partial)

T = 1.9
# The 2D grid of the theory comparisons in the tests (192 x 216, box 32 x 36, edges off), 24 cells
# along z: the film is 176 x 154 x 56 in a 32 x 28 x 14 box with absorbing edges.
SOLID = dict(owave.SOLID, nx=192, ny=216, Ly=36.0, nz=24, eta=0.0, alpha=0.5)
FLAT = dict(SOLID, nz=1, Lz=2.0)


def setup():
    return SOLID, FLAT


def solve_one(p):
    out = []
    for step, prog, psi, inside, absorbed in owave.evolve(p, round(T / p["dt"] / p["steps"])):
        if step == 0:
            out.append(psi[0]**2 + psi[1]**2)
    out.append(psi[0]**2 + psi[1]**2)
    psi = psi[0] + 1j * psi[1]
    return [np.asarray(prog[c]) for c in "xyz"], out, psi, inside + absorbed


def solve(params):
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as ex:
        return [j.result() for j in [ex.submit(solve_one, p) for p in params]]


def marginal(rho, p):
    """Density along z: rho summed over the cells in x and y."""
    return rho.sum((0, 1)) * p["Lx"] * p["Ly"] / ((p["nx"] + 1) * (p["ny"] + 1))


def check(three, two):
    (x, y, z), (rho3_0, rho3), psi3, total3 = three
    _, _, psi2, total2 = two
    assert abs(total3 - 1) < 1e-11 and abs(total2 - 1) < 1e-11, (total3, total2)
    d3 = rho3.sum(2) * SOLID["Lz"] / (SOLID["nz"] + 1)
    d2 = np.abs(psi2[..., 0])**2
    reduce_err = np.abs(d3 - d2).max() / d2.max()
    assert reduce_err < 1e-10, reduce_err
    zerr = {}
    for t, rho in ((0.0, rho3_0), (T, rho3)):
        exact = reference.free_gaussian_density(z, t, SOLID["sz"])
        zerr[t] = np.abs(marginal(rho, SOLID) - exact).max() / exact.max()
    # The free Gaussian has no walls; the box has hard ones at z = +-7, and by t = 1.9 they
    # are felt at the level of 1e-3 (see README).
    assert zerr[0.0] < 1e-5 and zerr[T] < 2e-3, zerr
    X, Y = np.meshgrid(x, y, indexing="ij")
    m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
    ref = np.abs(partial.partial_waves(FLAT, T, np.c_[X[m], Y[m]]))**2
    pw_err = np.abs(d3[m] - ref).max() / ref.max()
    assert pw_err < 1e-3, pw_err
    return reduce_err, zerr, pw_err


def draw(three):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    (x, y, z), (rho0, rho), _, _ = three
    keep = np.ix_((x > -9) & (x < 11), np.abs(y) < 8, np.abs(z) < 5)      # the part with the packet
    xs, ys, zs = x[keep[0].ravel()], y[keep[1].ravel()], z[keep[2].ravel()]
    r = rho[keep]
    rng = np.random.default_rng(0)                       # draws from the solved density
    n = 40000
    idx = rng.choice(r.size, n, p=(r / r.sum()).ravel())
    i, j, k = np.unravel_index(idx, r.shape)
    cell = [x[1] - x[0], y[1] - y[0], z[1] - z[0]]
    P = np.c_[xs[i], ys[j], zs[k]] + (rng.random((n, 3)) - 0.5) * cell
    shade = np.sqrt(r.ravel()[idx] / r.max())
    with plt.style.context("dark_background"):
        fig = plt.figure(figsize=(11.4, 4.6), dpi=100)
        ax = fig.add_subplot(1, 2, 1, projection="3d")
        ax.set_facecolor("black")
        ax.scatter(P[:, 0], P[:, 1], P[:, 2], s=0.7, c=shade, cmap="cool", vmin=0, vmax=1, alpha=0.6,
                   linewidths=0)
        th = np.linspace(0, 2 * np.pi, 60)
        for zz in (zs[0], zs[-1]):
            ax.plot(SOLID["a"] * np.cos(th), SOLID["a"] * np.sin(th), zz, color="white", lw=0.6)
        for t in th[::10]:
            ax.plot([SOLID["a"] * np.cos(t)] * 2, [SOLID["a"] * np.sin(t)] * 2, [zs[0], zs[-1]],
                    color="white", lw=0.4, alpha=0.5)
        ax.set_box_aspect((np.ptp(xs), np.ptp(ys), np.ptp(zs)), zoom=1.45)
        ax.view_init(elev=14, azim=-22)
        ax.set_axis_off()
        ax.set_title(f"|psi|^2 in 3D at t = {T}, flux 1/2 (40,000 draws)", fontsize=10)

        bx = fig.add_subplot(1, 2, 2)
        fine = np.linspace(z[0], z[-1], 400)
        for t, rr, c in ((0.0, rho0, "#888888"), (T, rho, "#4da3ff")):
            bx.plot(fine, reference.free_gaussian_density(fine, t, SOLID["sz"]), color=c, lw=1.2,
                    label=f"free Gaussian, t = {t:g}")
            bx.plot(z, marginal(rr, SOLID), "o", mfc="none", mec="white" if t else "#888888", ms=4,
                    label=f"SEL, summed over x, y, t = {t:g}")
        bx.set_xlabel("z (along the tube)"), bx.set_ylabel("density along z")
        bx.legend(frameon=False, fontsize=8)
        bx.set_title("Along the tube the packet just spreads", fontsize=10)
        fig.tight_layout()
        fig.savefig(here / "tube3d.png")
    print(f"wrote {here / 'tube3d.png'}")


def main():
    three, two = solve(setup())
    reduce_err, zerr, pw_err = check(three, two)
    print(f"3D summed over z against the 2D solve: max |difference| / max = {reduce_err:.1e}")
    for t, e in zerr.items():
        print(f"t = {t:g}: density along z against the free Gaussian, max |difference| / max = {e:.1e}")
    print(f"3D summed over z against the partial waves (1.8 < r < 9): max |difference| / max = {pw_err:.1e}")
    if "--no-plot" not in sys.argv:
        draw(three)


if __name__ == "__main__":
    main()
