"""What aim and speed are worth on a course: how the hole was chosen.

    python examples/golf/sweep.py                        # the hole as it is
    python examples/golf/sweep.py --set cx=4 Wb=30       # the same with some numbers changed
    python examples/golf/sweep.py --search 600           # ten minutes of random changes, best last

Every table comes from course.sel, golf.sel and setup.sel; this file only applies them to
many putts at once (on the GPU if torch is there), which SEL would take hours to do. It is
for choosing a course: the figures in the README are the game's own (odds.mjs), and
tests/test_golf.py checks this against SEL's flight.

A careless putt here is one at full speed, straight at the cup or straight ahead, and even
so measured at its best moment.
"""
import argparse
import time

import numpy as np

import golf

SPEEDS = np.arange(golf.SLOWEST, golf.FASTEST + 0.1, 0.5)
ANGLES = np.arange(-30, 31, 2.0)
COURSE = ["g1", "g2", "gh", "cx", "cy", "bx", "by", "f", "rim", "Wb"]


def chances(p, tee, putts, steps, every=5):
    """The chance of being in the cup at every `every`-th step, for each (speed, degrees);
    and the smaller of the shares of the wave that went through the two gaps."""
    prog = golf.program(p, (*tee, 0.0, 0.0))
    get = lambda *names: [np.asarray(prog[n], float) for n in names]
    x, y, ball, M, Wc, Ws, cup, dV = get("x", "y", "ball", "M", "Wc", "Ws", "cup", "dV")
    Cx, Sx, Cy, Sy = get("Cx", "Sx", "Cy", "Sy")
    X, A = Cx - 1j * Sx, Cy - 1j * Sy                    # half a step in x, a whole one in y
    a = np.radians([d for _, d in putts])[:, None, None]
    k = np.array([s for s, _ in putts])[:, None, None]
    q = ball * np.exp(1j * k * (np.cos(a) * x[:, None] + np.sin(a) * y))
    q /= np.sqrt((abs(q)**2).sum((1, 2), keepdims=True) * dV)
    W = Wc - 1j * Ws
    beyond = (x > p["w1"]) & (x < p["w1"] + 2)
    upper = beyond[:, None] & (y > (p["g1"] + p["g2"]) / 2)
    lower = beyond[:, None] & ~(y > (p["g1"] + p["g2"]) / 2)
    masks = np.array([cup, upper, lower]) * dV
    X, A, W, WM, q = X @ X, A, W, W * M[..., 0], q
    try:
        import torch
        where = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else None
    except ImportError:
        where = None
    if where:
        X, A, W, WM, q = (torch.tensor(v.astype(np.complex64), device=where) for v in (X, A, W, WM, q))
        masks = torch.tensor(masks.astype(np.float32), device=where)
    out = []
    for n in range(1, steps + 1):
        q = W * (X @ (WM * q) @ A)
        if n % every == 0:
            d = q.real**2 + q.imag**2
            v = [(d * m).sum((1, 2)) for m in masks]
            out.append(torch.stack(v).cpu().numpy() if where else np.array(v))
    holed, up, low = np.array(out).transpose(1, 2, 0)
    at = (up + low).argmax(1)[:, None]
    up, low = (np.take_along_axis(v, at, 1)[:, 0] for v in (up, low))
    return holed, np.minimum(up, low) / (up + low + 1e-12)


def judge(p, tee, speeds=SPEEDS, angles=ANGLES, steps=500):
    """The best putt, the best at full speed, and the careless ones."""
    at_cup = np.degrees(np.arctan2(p["cy"] - tee[1], p["cx"] - tee[0]))
    lines = [*angles, at_cup, 0.0]
    putts = [(s, d) for s in speeds for d in lines]
    holed, share = chances(p, tee, putts, steps)
    top = holed.max(1).reshape(len(speeds), -1)
    i = top.argmax()
    return dict(best=top.max(), speed=putts[i][0], degrees=putts[i][1], step=5 * (holed[i].argmax() + 1), share=share[i],
                full=top[-1].max(), at_cup=top[-1, -2], ahead=top[-1, -1], by_speed=dict(zip(speeds.tolist(), top.max(1).round(3).tolist())))


def worth(r):
    """What the search looks for: 10 points and more over a careless putt, a best speed
    below full, and a wave that uses both gaps."""
    return (min(r["best"] - max(r["at_cup"], r["ahead"]), 0.16) + min(r["best"] - r["full"], 0.06)
            + 0.8 * min(r["best"], 0.4) + min(r["share"], 0.3))


def clear(p):
    """How far the cup's rim is from the bank, and from the wall."""
    y = np.linspace(-p["fy"], p["fy"], 1000)
    side = np.maximum(p["rim"], p["bx"] - (y - p["by"])**2 / (4 * p["f"]))
    return min(np.hypot(side - p["cx"], y - p["cy"]).min(), side[abs(y - p["cy"]).argmin()] - p["cx"],
               p["cx"] - p["w1"]) - p["cr"]


def search(p, tee, seconds, seed):
    rng, end = np.random.default_rng(seed), time.time() + seconds
    rough = dict(speeds=np.arange(5, 9.1, 1), angles=np.arange(-30, 31, 5.0), steps=480)
    best = judge(p, tee, **rough) if clear(p) >= 0.15 else None
    while time.time() < end:
        q, t = dict(p), tee
        for n in COURSE:
            if rng.random() < 0.5:
                q[n] = p[n] + rng.normal() * (3 if n == "Wb" else 0.1 if n in ("g1", "g2", "gh") else 0.35)
        if rng.random() < 0.5:
            t = (tee[0] + rng.normal() * 0.3, tee[1] + rng.normal() * 0.3)
        if q["g2"] - q["g1"] < 2 * q["gh"] + 0.35 or q["f"] < 0.8 or clear(q) < 0.15:
            continue
        r = judge(q, t, **rough)
        if best is None or worth(r) > worth(best):
            p, tee, best = q, t, r
            print({n: round(float(p[n]), 2) for n in COURSE}, "tee", np.round(tee, 2), show(best), flush=True)
    return p, tee


def show(r):
    pc = lambda v: f"{100 * v:.1f}%"
    return (f"best {pc(r['best'])} at speed {r['speed']:g}, {r['degrees']:.0f} degrees, step {r['step']}, {pc(r['share'])} by the lesser gap; "
            f"best at full speed {pc(r['full'])}; careless: at the cup {pc(r['at_cup'])}, straight ahead {pc(r['ahead'])}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", nargs="*", default=[], metavar="NAME=VALUE")
    ap.add_argument("--tee", nargs=2, type=float, default=golf.TEE)
    ap.add_argument("--search", type=float, metavar="SECONDS")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    p, tee = dict(golf.HOLE, **{n: float(v) for n, v in (s.split("=") for s in a.set)}), tuple(a.tee)
    if a.search:
        p, tee = search(p, tee, a.search, a.seed)
    r = judge(p, tee)
    print(f"the cup is clear of the walls by {clear(p):.2f}")
    print(show(r), "\nbest at each speed:", r["by_speed"])
