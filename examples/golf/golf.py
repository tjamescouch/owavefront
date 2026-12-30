"""Quantum golf: one hole, played with an electron wave in the browser.

    SEL2METAL=/path/to/sel2metal python examples/golf/golf.py    # build, then play
    python examples/golf/golf.py                                 # play what is built
    python examples/golf/golf.py --build-only

The build writes viewer/golf/ (as live.py writes viewer/live/): the page, the solver
compiled to WGSL by sel2metal, and the tables SEL made.
"""
import argparse
import functools
import json
import os
import pathlib
import shutil
import sys
import webbrowser

import numpy as np
import sel

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
import live
import owave
import run as film

OUT = owave.HERE / "viewer" / "golf"
PAGE = ["index.html", "game.mjs", "field.mjs", "rules.mjs", "watch.mjs", "odds.mjs"]
SOLVER = [owave.HERE / "sel" / "setup.sel", owave.HERE / "sel" / "schrodinger.sel"]
COURSE = [HERE / "course.sel", HERE / "golf.sel"]

# The grid and the edges are chosen by measurement (README, "Is it right?"): the cells
# are fine enough for the fastest putt, and the edges start far enough outside the fairway
# that they take only what would not have come back.
HOLE = dict(owave.FLAT, alpha=0.0, nx=223, ny=167, Lx=32.0, Ly=24.0, dt=0.005, wd=4.0, eta=11.5,
            Wt=100.0, w0=-1.2, w1=-0.8, g1=0.05, g2=2.1, gh=0.85,        # the wall and its gaps
            cx=3.6, cy=-1.15 , cr=1.15,                                  # the cup
            Wb=26.0, bx=5.2, by=-0.5, f=1.3, rim=2.75,                   # the bank behind it
            fx=9.0, fy=5.5, spot=0.75)                                   # the fairway, the ball
TEE = (-5.1, 3.1)
SLOWEST, FASTEST = 4.0, 9.0
LONGEST = 800                                   # time steps before the ball is measured anyway

TARGETS = ["next", "inside", "kept", "putt", "incup"]
NUMBERS = ["spot", "soft", "w0", "w1", "g1", "g2", "gh"]           # what a new ball is made from
TABLES = ["Cx", "Sx", "Cy", "Sy", "Cz", "Sz", "Gc", "Gs", "M", "dV",
          "Wc", "Ws", "wall", "bank", "cup", "fair", "x", "y"]


def program(p, shot=(*TEE, FASTEST, 0.0)):
    """The whole game as one SEL program; `flight(putt)` plays the shot."""
    src = "\n".join(f.read_text() for f in SOLVER + COURSE)
    return sel.Program(src, data=dict({"rz": 1.0}, **p, shot=np.array(shot, float),
                                      q=np.zeros((2, p["nx"], p["ny"], p["nz"]))))


def tables():
    """What the page's kernels are given: SEL's tables, and the numbers a new ball needs."""
    prog = program(HOLE)
    return ({t: np.asarray(prog[t], float) for t in TABLES}
            | {"q": np.asarray(prog["putt"], float), "shot": np.array([*TEE, FASTEST, 0.0])}
            | {n: np.array([HOLE[n]]) for n in NUMBERS})


def answer(speed=6.0, degrees=-24.0, steps=440, every=20):
    """One putt solved by SEL in float64, for tests/golf.test.mjs to hold the built page to."""
    a = degrees * np.pi / 180
    shot = [*TEE, speed * np.cos(a), speed * np.sin(a)]
    prog = program(dict(HOLE, steps=steps), shot)
    q, holed, *_ = prog.fn("flight")(prog["putt"])
    return dict(shot=shot, every=every, holed=np.asarray(holed)[::every].tolist()), np.asarray(q)


def build(sel2metal, out=OUT):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    given = tables()
    live.emit(sel2metal, [SOLVER[1], COURSE[1]], TARGETS,
              given | {n: np.float64(HOLE[n]) for n in ("nx", "ny", "nz", *NUMBERS)}, out)
    meta = {k: HOLE[k] for k in ("nx", "ny", "nz", "Lx", "Ly", "Lz", "dt", "cx", "cy", "cr", "fx", "fy")}
    meta |= dict(steps=LONGEST, targets=TARGETS, tables=live.pack(given, out),
                 tee=TEE, slowest=SLOWEST, fastest=FASTEST)
    meta["check"], q = answer()
    q.astype("<f4").tofile(out / "check.bin")
    (out / "meta.json").write_text(json.dumps(meta))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    ap.add_argument("--watch", action="store_true", help="the game plays itself")
    a = ap.parse_args()
    exe = os.environ.get("SEL2METAL") or shutil.which("sel2metal")
    if exe:
        build(exe)
    elif not (OUT / "meta.json").exists():
        raise SystemExit("not built yet: set SEL2METAL to a sel2metal binary")
    for f in PAGE:
        shutil.copy(HERE / f, OUT / f)
    if not a.build_only:
        srv = film.Local(("127.0.0.1", a.port),
                         functools.partial(film.Quiet, directory=str(OUT.parent)))
        url = f"http://127.0.0.1:{a.port}/golf/" + ("?watch" if a.watch else "")
        print(url, "(ctrl-C to stop)", flush=True)
        if not a.no_open:
            webbrowser.open(url)
        srv.serve_forever()
