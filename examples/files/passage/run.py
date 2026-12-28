"""The packet passing the tube at half a flux quantum, frame by frame, each frame
held to the partial-wave solution at the same time.

    python examples/files/passage/run.py          # about 15 s; writes passage.png
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[2]))                 # the repo root: one solver, one reference
import owave
import reference

STEPS, FRAMES = 76, 5                                    # a frame every 76 steps of 0.005: t = 0 ... 1.9
# No absorbing edges and a wider box, as for every comparison with theory in the tests.
PARAMS = dict(owave.FLAT, alpha=0.5, eta=0.0, Ly=36.0, ny=216, steps=STEPS)


def setup():
    return PARAMS


def solve(p):
    frames = []
    for step, prog, psi, inside, absorbed in owave.evolve(p, FRAMES):
        t = step * p["dt"]
        # the single z cell adds only its own zero-point phase, (pi / Lz)^2 / 2 with Lz = 2
        frames.append((t, (psi[0] + 1j * psi[1])[..., 0] * np.exp(1j * np.pi**2 / 8 * t), inside + absorbed))
    return np.asarray(prog["x"]), np.asarray(prog["y"]), frames


def theory(p, t, pts):
    return reference.partial_waves(p, t, pts)


def check(p, x, y, frames):
    X, Y = np.meshgrid(x, y, indexing="ij")
    m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
    with ProcessPoolExecutor(6, mp_context=get_context("spawn")) as ex:
        refs = list(ex.map(theory, [p] * len(frames), [t for t, _, _ in frames], [np.c_[X[m], Y[m]]] * len(frames)))
    err = []
    for (t, psi, total), ref in zip(frames, refs):
        assert abs(total - 1) < 1e-11, (t, total)
        err.append(np.linalg.norm(psi[m] - ref) / np.linalg.norm(ref))
    assert max(err) < 1.5e-3, err
    return err


def draw(x, y, frames, err):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sx, sy = (x > -10.5) & (x < 10.5), np.abs(y) < 8
    with plt.style.context("dark_background"):
        fig, axs = plt.subplots(2, 3, figsize=(9.2, 4.9), dpi=85)
        axs = axs.ravel()
        for ax, (t, psi, _), e in zip(axs, frames, err):
            rho = (np.abs(psi)**2)[np.ix_(sx, sy)]
            ax.imshow(np.sqrt(rho / rho.max()).T, origin="lower", cmap="inferno", vmin=0, vmax=1,
                      extent=[x[sx][0], x[sx][-1], y[sy][0], y[sy][-1]], interpolation="bilinear")
            ax.add_patch(plt.Circle((0, 0), PARAMS["a"], fill=False, color="white", lw=0.8))
            ax.add_patch(plt.Circle((0, 0), 1.8, fill=False, color="#4da3ff", lw=0.5, ls=":"))
            ax.add_patch(plt.Circle((0, 0), 9, fill=False, color="#4da3ff", lw=0.5, ls=":"))
            ax.text(-10.1, 6.6, f"t = {t:.2f}", fontsize=9)
            ax.text(10.1, 6.6, f"off partial waves by {e:.1e}", fontsize=8, ha="right", color="#9cc9ff")
            ax.set_xticks([]), ax.set_yticks([])
        fig.suptitle("Half a flux quantum: the packet passes the tube (each frame scaled to its own peak)",
                     fontsize=10)
        fig.tight_layout(h_pad=0.3, w_pad=0.3)
        fig.savefig(here / "passage.png")
    print(f"wrote {here / 'passage.png'}")


def main():
    p = setup()
    x, y, frames = solve(p)
    err = check(p, x, y, frames)
    for (t, _, total), e in zip(frames, err):
        print(f"t = {t:.2f}: |SEL - partial waves| / |partial waves| = {e:.2e} on 1.8 < r < 9; "
              f"inside + absorbed - 1 = {total - 1:+.1e}")
    if "--no-plot" not in sys.argv:
        draw(x, y, frames, err)


if __name__ == "__main__":
    main()
