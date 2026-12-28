"""Half a flux quantum darkens the axis behind the tube; held to the partial-wave solution.

    python examples/files/halfquantum/run.py          # about 30 s; writes halfquantum.png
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

T = 1.9
# Theory has no absorbing edges, so they are off (eta = 0) and the box is wider in y,
# as in tests/test_dynamics.py. The packet is stopped before anything comes back from the walls.
THEORY = dict(owave.FLAT, eta=0.0, Ly=36.0, ny=216)
ALPHAS = (0.0, 0.5)
CUT = 6.5                                                # the line x = 6.5 behind the tube


def setup():
    return {a: dict(THEORY, alpha=a) for a in ALPHAS}


def flat(p):
    """sel/setup.sel + sel/schrodinger.sel to time T, as a 2D wave."""
    x, y, psi, inside, absorbed = owave.run(p, round(T / p["dt"] / p["steps"]))
    # the single z cell adds only its own zero-point phase, (pi / Lz)^2 / 2 with Lz = 2
    return x, y, psi[..., 0] * np.exp(1j * np.pi**2 / 8 * T), inside, absorbed


def solve(params):
    with ProcessPoolExecutor(len(params), mp_context=get_context("spawn")) as ex:
        jobs = {a: ex.submit(flat, p) for a, p in params.items()}
        return {a: j.result() for a, j in jobs.items()}


def check(params, runs):
    out = {}
    for a, (x, y, psi, inside, absorbed) in runs.items():
        assert abs(inside + absorbed - 1) < 1e-11, (a, inside, absorbed)
        X, Y = np.meshgrid(x, y, indexing="ij")
        m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
        ref = reference.partial_waves(params[a], T, np.c_[X[m], Y[m]])
        out[a] = np.linalg.norm(psi[m] - ref) / np.linalg.norm(ref)
        assert out[a] < 1.5e-3, (a, out[a])
    x, y, psi = runs[0.5][:3]
    behind = psi[x > 1.8]
    odd = np.abs(behind - behind[:, ::-1]).max() / np.abs(behind).max()
    assert odd < 1e-10, odd                              # psi(y) = psi(-y) across the cut: odd wave
    win = lambda r: (np.abs(r[2])**2)[np.ix_((x > 4) & (x < 9), np.abs(y) < 4)]
    mid = win(runs[0.5]).shape[1] // 2                   # the row half a cell off the axis
    dark = win(runs[0.5])[:, mid].max() / win(runs[0.0])[:, mid].max()
    assert dark < 0.1, dark
    i = int(np.argmin(np.abs(x - CUT)))
    cut = {a: reference.partial_waves(params[a], T, np.c_[np.full(len(y), x[i]), y]) for a in ALPHAS}
    return out, odd, dark, i, cut


def draw(runs, i, cut):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x, y = runs[0.0][:2]
    sx, sy = (x > -4) & (x < 11), np.abs(y) < 8
    top = max((np.abs(r[2])**2).max() for r in runs.values())
    with plt.style.context("dark_background"):
        fig = plt.figure(figsize=(12, 4.0), dpi=100)
        gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.05])
        for k, a in enumerate(ALPHAS):
            ax = fig.add_subplot(gs[k])
            rho = (np.abs(runs[a][2])**2)[np.ix_(sx, sy)]
            ax.imshow(np.sqrt(rho / top).T, origin="lower", cmap="inferno", vmin=0, vmax=1,
                      extent=[x[sx][0], x[sx][-1], y[sy][0], y[sy][-1]], interpolation="bilinear")
            ax.add_patch(plt.Circle((0, 0), owave.FLAT["a"], fill=False, color="white", lw=1))
            ax.axvline(x[i], color="#4da3ff", lw=0.8, ls=":")
            ax.set_title(f"flux {a:g} quanta: |psi|^2 at t = {T}", fontsize=10)
            ax.set_xlabel("x"), ax.set_ylabel("y")
        bx = fig.add_subplot(gs[2])
        for a, c in zip(ALPHAS, ("#888888", "#ff8a3d")):
            bx.plot(y, np.abs(runs[a][2][i])**2, color=c, lw=1.6, label=f"SEL, flux {a:g}")
            bx.plot(y[::3], np.abs(cut[a][::3])**2, "+", color="white", ms=5,
                    label="partial waves" if a else None)
        bx.set_xlim(-6, 6), bx.set_xlabel("y"), bx.set_ylabel(f"|psi|^2 on x = {x[i]:.2f}")
        bx.legend(frameon=False, fontsize=8)
        bx.set_title("The cut behind the tube: dark on the axis at 1/2", fontsize=10)
        fig.tight_layout()
        fig.savefig(here / "halfquantum.png")
    print(f"wrote {here / 'halfquantum.png'}")


def main():
    params = setup()
    runs = solve(params)
    err, odd, dark, i, cut = check(params, runs)
    for a, e in err.items():
        print(f"flux {a:g}: |SEL - partial waves| / |partial waves| = {e:.2e} on 1.8 < r < 9")
    print(f"behind the tube at 1/2: max |psi(y) - psi(-y)| / max |psi| = {odd:.1e}")
    print(f"density half a cell off the axis, flux 1/2 over flux 0: {dark:.4f}")
    if "--no-plot" not in sys.argv:
        draw(runs, i, cut)


if __name__ == "__main__":
    main()
