"""The flux moves the fringes behind the tube by the phase 2 pi alpha, and a whole
quantum moves them back where they started.

    python examples/files/fringes/run.py          # about 35 s; writes fringes.png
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
CALIBRATE = (0.0, 0.25, 0.5)                             # these three define the fringe basis
READ = (0.125, 0.375, 0.625, 0.75, 0.875, 1.0)           # the phase is read off these


def setup():
    # The 2D box with no absorbing edges and wider in y, as for every comparison with
    # theory in tests/test_dynamics.py, so that the partial waves can be laid beside it.
    return {a: dict(owave.FLAT, alpha=a, eta=0.0, Ly=36.0, ny=216) for a in CALIBRATE + READ}


def flat(p):
    x, y, psi, inside, absorbed = owave.run(p, round(T / p["dt"] / p["steps"]))
    return x, y, psi[..., 0], inside, absorbed


def window(x, y):
    return (x > 4) & (x < 9), np.abs(y) < 4


def theory(p, x, y):
    """The partial-wave density on the same window points."""
    wx, wy = window(x, y)
    X, Y = np.meshgrid(x[wx], y[wy], indexing="ij")
    return np.abs(reference.partial_waves(p, T, np.c_[X.ravel(), Y.ravel()]).reshape(X.shape))**2


def solve(params):
    with ProcessPoolExecutor(6, mp_context=get_context("spawn")) as ex:
        jobs = {a: ex.submit(flat, p) for a, p in params.items()}
        runs = {a: j.result() for a, j in jobs.items()}
        x, y = runs[0.0][:2]
        jobs = {a: ex.submit(theory, p, x, y) for a, p in params.items()}
        return runs, {a: j.result() for a, j in jobs.items()}


def lit(run):
    """Density in the window behind the tube, 4 < x < 9 and |y| < 4, where the halves cross."""
    x, y, psi = run[:3]
    return (np.abs(psi)**2)[np.ix_(*window(x, y))]


def phases(lit):
    """I = A + C cos(phi) + S sin(phi): calibrate A, C, S on 0, 1/4 and 1/2 quanta, then
    fit phi for every other run. Aharonov and Bohm say phi = 2 pi alpha."""
    A = (lit[0.0] + lit[0.5]) / 2
    C = (lit[0.0] - lit[0.5]) / 2
    S = lit[0.25] - A
    read = {}
    for a in READ:
        (c, s), *_ = np.linalg.lstsq(np.c_[C.ravel(), S.ravel()], (lit[a] - A).ravel(), rcond=None)
        rest = np.linalg.norm(lit[a] - A - c * C - s * S) / np.linalg.norm(lit[a])
        read[a] = (np.arctan2(s, c) / (2 * np.pi) % 1, np.hypot(c, s), rest)
    return read


def miss(turns, a):
    d = abs(turns - a % 1)
    return min(d, 1 - d)                                 # on the circle


def check(runs, ref):
    for a, r in runs.items():
        assert abs(r[3] + r[4] - 1) < 1e-11, (a, r[3], r[4])
    dens = {a: lit(r) for a, r in runs.items()}
    err = {a: np.abs(dens[a] - ref[a]).max() / ref[a].max() for a in runs}
    assert max(err.values()) < 1e-3, err
    read, read_ref = phases(dens), phases(ref)
    for a in READ:
        assert miss(read[a][0], a) < 2e-3 and abs(read[a][1] - 1) < 1e-2, (a, read[a])
    whole = np.abs(dens[1.0] - dens[0.0]).max() / dens[0.0].max()
    assert whole < 1e-10, whole
    return err, read, read_ref, whole


def draw(runs, read, read_ref):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x, y = runs[0.0][:2]
    wy = np.abs(y) < 4
    with plt.style.context("dark_background"):
        fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.4, 4.3), dpi=100,
                                     gridspec_kw=dict(width_ratios=[1.35, 1]))
        cmap = plt.get_cmap("plasma")
        for a in (0.0, 0.25, 0.5, 0.75):                  # a quarter turn apart
            prof = lit(runs[a]).sum(0) * (x[1] - x[0])
            ax.plot(y[wy], prof, color=cmap(0.1 + 0.85 * a), lw=1.8, label=f"{a:g}")
        prof1 = lit(runs[1.0]).sum(0) * (x[1] - x[0])
        ax.plot(y[wy][::2], prof1[::2], "o", mfc="none", mec="white", ms=4, label="1 (on top of 0)")
        ax.set_xlabel("y"), ax.set_ylabel("density summed over 4 < x < 9")
        ax.legend(title="flux (quanta)", frameon=False, fontsize=8, title_fontsize=8, loc="upper right")
        ax.set_title("The fringes behind the tube, at t = 1.9", fontsize=10)

        s = np.linspace(0, 1, 50)
        bx.plot(s, s, color="#666666", lw=1, label="Aharonov-Bohm: phase = alpha")
        bx.plot(CALIBRATE, CALIBRATE, "s", mfc="none", mec="#888888", ms=7, label="calibration (by construction)")
        ra = np.array(READ)
        rt = np.array([read[a][0] for a in READ])
        rt[ra == 1.0] += 1 if rt[ra == 1.0] < 0.5 else 0          # draw one turn as 1, not 0
        bx.plot(ra, rt, "o", color="#ff8a3d", ms=7, label="read off the SEL fringes")
        rr = np.array([read_ref[a][0] for a in READ])
        rr[ra == 1.0] += 1 if rr[ra == 1.0] < 0.5 else 0
        bx.plot(ra, rr, "+", color="white", ms=9, label="read off the partial waves")
        bx.set_xlabel("flux alpha (quanta)"), bx.set_ylabel("fringe phase (turns)")
        bx.legend(frameon=False, fontsize=8, loc="upper left")
        bx.set_title("Phase read off each run", fontsize=10)
        fig.tight_layout()
        fig.savefig(here / "fringes.png")
    print(f"wrote {here / 'fringes.png'}")


def main():
    runs, ref = solve(setup())
    err, read, read_ref, whole = check(runs, ref)
    print("window density, max |SEL - partial waves| / max partial waves: "
          + ", ".join(f"{a:g}: {e:.1e}" for a, e in err.items()))
    for a in READ:
        (t, amp, rest), (tr, ampr, restr) = read[a], read_ref[a]
        print(f"flux {a:<5g}: SEL phase {t:.6f} turns (|error| {miss(t, a):.1e}), amplitude {amp:.5f}, "
              f"unfitted {rest:.1e} | partial waves {tr:.6f} (|error| {miss(tr, a):.1e}), "
              f"amplitude {ampr:.5f}, unfitted {restr:.1e}")
    print(f"flux 1 against flux 0: max |difference| / max density in the window = {whole:.1e}")
    if "--no-plot" not in sys.argv:
        draw(runs, read, read_ref)


if __name__ == "__main__":
    main()
