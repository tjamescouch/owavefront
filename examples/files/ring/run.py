"""The lowest energy on a ring around the flux tube, as a selection, for flux 0 to 1;
held to Bessel functions of order |m - alpha|.

    python examples/files/ring/run.py          # about 8 s; writes ring.png
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

here = pathlib.Path(__file__).resolve().parent
ROOT = here.parents[2]
sys.path.insert(0, str(ROOT))                            # the repo root: one program, one reference
import reference

RA, RB = 1.3, 3.0                                        # the ring's walls; ra is the tube's radius
ALPHAS = np.linspace(0, 1, 21)


def setup():
    return [dict(alpha=float(a), ra=RA, rb=RB) for a in ALPHAS]


def one(data):
    import sel
    p = sel.load(str(ROOT / "sel" / "ground.sel"), data=data)
    still, turning = p.run("still"), p.run("turning")
    assert still.converged and turning.converged, (still, turning)
    return float(still.objective), float(turning.objective)


def solve(datas):
    with ProcessPoolExecutor(6, mp_context=get_context("spawn")) as ex:
        return np.array(list(ex.map(one, datas)))           # columns: m = 0, m = 1


def check(E):
    exact = np.array([[reference.ring_energy(abs(a), RA, RB), reference.ring_energy(abs(1 - a), RA, RB)]
                      for a in ALPHAS])
    err = np.abs(E - exact)
    assert err.max() < 1e-9, err.max()
    lo, hi = ALPHAS < 0.5, ALPHAS > 0.5                      # the ground state changes hands at 1/2
    assert np.all(E[lo, 0] < E[lo, 1]) and np.all(E[hi, 1] < E[hi, 0])
    half = int(np.argmin(np.abs(ALPHAS - 0.5)))
    assert abs(E[half, 0] - E[half, 1]) < 1e-9
    return exact, err


def draw(E, err):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fine = np.linspace(0, 1, 201)
    with plt.style.context("dark_background"):
        fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.4, 4.3), dpi=100,
                                     gridspec_kw=dict(width_ratios=[1.4, 1]))
        for m, c in ((0, "#4da3ff"), (1, "#ff8a3d")):
            ax.plot(fine, [reference.ring_energy(abs(m - a), RA, RB) for a in fine], color=c, lw=1, alpha=0.7,
                    label=f"Bessel, m = {m}")
            ax.plot(ALPHAS, E[:, m], "o", color=c, ms=5, label=f"SEL eigen solve, m = {m}")
        ax.plot(ALPHAS, E.min(1), color="white", lw=2.5, alpha=0.25, label="ground state")
        ax.axvline(0.5, color="#666666", lw=0.8, ls=":")
        ax.set_xlabel("flux alpha (quanta)"), ax.set_ylabel("energy")
        ax.legend(frameon=False, fontsize=8, loc="upper center")
        ax.set_title(f"A ring {RA} < r < {RB} around the tube: no field on it, yet E moves", fontsize=10)

        for m, c in ((0, "#4da3ff"), (1, "#ff8a3d")):
            bx.semilogy(ALPHAS, np.maximum(err[:, m], 1e-17), "o-", color=c, ms=4, lw=0.8, label=f"m = {m}")
        bx.axhline(1e-9, color="#666666", lw=0.8, ls="--", label="tolerance 1e-9")
        bx.set_xlabel("flux alpha (quanta)"), bx.set_ylabel("|SEL - Bessel|")
        bx.legend(frameon=False, fontsize=8)
        bx.set_title("Error against the Bessel roots", fontsize=10)
        fig.tight_layout()
        fig.savefig(here / "ring.png")
    print(f"wrote {here / 'ring.png'}")


def main():
    E = solve(setup())
    exact, err = check(E)
    print(f"{len(ALPHAS)} fluxes x 2 states: max |SEL - Bessel| = {err.max():.1e}")
    for a, (e0, e1) in zip(ALPHAS[::5], E[::5]):
        print(f"alpha {a:.2f}: E(m=0) = {e0:.10f}  E(m=1) = {e1:.10f}")
    if "--no-plot" not in sys.argv:
        draw(E, err)


if __name__ == "__main__":
    main()
