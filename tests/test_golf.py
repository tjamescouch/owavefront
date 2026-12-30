"""Quantum golf: the wave is right on its grid, its edges do not decide a shot, and the
page's rules (examples/golf/rules.mjs, run in node) draw fairly from it."""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "examples" / "golf")]
import golf

DEG = np.pi / 180


def fly(p, speed, degrees, steps, tee=golf.TEE):
    """Putt in SEL: the last wave, and at every step the chances of being in the cup and
    on the fairway, what is in the box, and what the edges have taken before it."""
    shot = (*tee, speed * np.cos(degrees * DEG), speed * np.sin(degrees * DEG))
    prog = golf.program(dict(p, steps=steps), shot)
    q, holed, onfair, inside, taken = prog.fn("flight")(prog["putt"])
    lost = np.concatenate([[0.0], np.cumsum(taken[:-1])])
    course = dict(nx=p["nx"], ny=p["ny"], dV=float(prog["dV"]),
                  cup=np.asarray(prog["cup"]).ravel().tolist(), fair=np.asarray(prog["fair"]).ravel().tolist())
    return dict(q=np.asarray(q), holed=np.asarray(holed), onfair=np.asarray(onfair),
                inside=np.asarray(inside), lost=lost, course=course)


@pytest.fixture(scope="session")
def fast():
    """The fastest putt from the tee, at a good moment to measure it."""
    return fly(golf.HOLE, golf.FASTEST, 7, 310)


def node(body, data, rules=None):
    """Run body in node with the page's rules and `data`; what it returns, as JSON. A
    generator seeded by the test stands in for the browser's random numbers."""
    code = f"""
import {{readFileSync}} from 'node:fs';
const rules = await import({json.dumps((rules or golf.HERE / 'rules.mjs').as_uri())});
const data = JSON.parse(readFileSync(0));
let a = 20261229;
const random = () => {{ a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }};
console.log(JSON.stringify((() => {{ {body} }})()));"""
    r = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(data),
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DRAWS = 40000
DRAW = f"""
const {{q, lost, course}} = data, n = course.nx * course.ny, count = new Array(n + 1).fill(0);
let holed = 0, out = 0, chance;
for (let i = 0; i < {DRAWS}; i++) {{
  const m = rules.measure(q, lost, course, random());
  count[m.cell < 0 ? n : m.cell]++; holed += m.holed; out += m.out; chance = m.chance;
}}
return {{count, holed, out, chance}};"""


def draws(wave, rules=None):
    return node(DRAW, dict(q=wave["q"].ravel().tolist(), lost=wave["lost"][-1], course=wave["course"]), rules)


def surprise(wave, got):
    """How far the drawn frequencies are from |psi|^2, as standard deviations of
    chi-squared, over 12 x 12 blocks of cells and the part the edges took."""
    c = wave["course"]
    p = ((wave["q"]**2).sum(0)[..., 0] * c["dV"])
    n = np.reshape(got["count"][:-1], p.shape)
    ids = (np.arange(c["nx"])[:, None] // 12) * 100 + np.arange(c["ny"])[None] // 12
    keys = np.unique(ids)
    want = np.array([p[ids == k].sum() for k in keys] + [wave["lost"][-1]]) * DRAWS
    seen = np.array([n[ids == k].sum() for k in keys] + [got["count"][-1]])
    small = want < 10                               # too rare to count one by one
    want, seen = [np.append(v[~small], v[small].sum()) for v in (want, seen)]
    assert seen.sum() == DRAWS
    dof = len(want) - 1
    return (((seen - want)**2 / want).sum() - dof) / np.sqrt(2 * dof)


def test_draws_follow_the_wave(fast):
    got = draws(fast)
    z = surprise(fast, got)
    exact = fast["holed"][-1]
    spread = np.sqrt(exact * (1 - exact) / DRAWS)
    print(f"\nchi-squared {z:+.2f} sd; holed {got['holed'] / DRAWS:.4f}, |psi|^2 in the cup {exact:.4f}")
    assert abs(z) < 4
    assert abs(got["holed"] / DRAWS - exact) < 4 * spread
    assert abs(got["chance"] - exact) < 1e-9        # the number on the screen is the solver's own
    out = 1 - fast["onfair"][-1]
    assert abs(got["out"] / DRAWS - out) < 4 * np.sqrt(out * (1 - out) / DRAWS)


@pytest.mark.parametrize("was, planted", [
    ("q[c] * q[c] + q[c + n] * q[c + n]", "Math.hypot(q[c], q[c + n]) * .1"),   # |psi|, not |psi|^2
    ("let left = u * all", "let left = u * (all - lost)"),                    # edge losses given back
    ("let left = u * all", "let left = Math.pow(u, .9) * all"),               # a nudge
])
def test_planted_bugs_are_caught(fast, tmp_path, was, planted):
    source = (golf.HERE / "rules.mjs").read_text()
    assert source.count(was) == 1
    bad = tmp_path / "rules.mjs"
    bad.write_text(source.replace(was, planted))
    assert abs(surprise(fast, draws(fast, bad))) > 6


def test_in_the_hole_out_and_lost():
    # 2 x 3 cells: one in the cup, one off the fairway; a quarter of the ball is gone
    course = dict(nx=2, ny=3, dV=0.5, cup=[0, 1, 0, 0, 0, 0], fair=[1, 1, 1, 1, 1, 0])
    p = np.array([0.125, 0.25, 0, 0, 0.125, 0.25])
    q = np.r_[np.sqrt(p / 0.5) * 0.6, np.sqrt(p / 0.5) * 0.8].tolist()
    us = [0, 0.124, 0.126, 0.374, 0.376, 0.499, 0.501, 0.749, 0.751, 0.999999]
    got = node("return data.us.map(u => rules.measure(data.q, .25, data.course, u));",
               dict(q=q, course=course, us=us))
    assert [g["cell"] for g in got] == [0, 0, 1, 1, 4, 4, 5, 5, -1, -1]
    assert [g["holed"] for g in got] == [False, False, True, True] + [False] * 6
    assert [g["out"] for g in got] == [False] * 6 + [True] * 4
    assert all(abs(g["chance"] - 0.25) < 1e-12 and abs(g["total"] - 1) < 1e-12 for g in got)


def test_the_cup_is_where_it_is_drawn():
    prog = golf.program(golf.HOLE)
    x, y, cup = (np.asarray(prog[n]) for n in ("x", "y", "cup"))
    far = np.hypot(x[:, None] - golf.HOLE["cx"], y[None] - golf.HOLE["cy"])
    assert ((cup == 1) == (far <= golf.HOLE["cr"])).all()
    assert abs(cup.sum() * float(prog["dV"]) / (np.pi * golf.HOLE["cr"]**2) - 1) < 0.02
    assert (np.asarray(prog["fair"])[cup == 1] == 1).all()


def test_a_drag_is_a_putt_the_other_way():
    got = node("return data.map(([x, y]) => rules.strike(x, y, {slowest: 4, fastest: 9}));",
               [[-9, 0], [0, 3.4], [-0.35, 0], [0.1, 0.1], [0, 0]])
    assert np.allclose(got[0], [9, 0]) and np.allclose(got[1], [0, -9]) and np.allclose(got[2], [4, 0])
    assert got[3] is None and got[4] is None


def test_nothing_is_lost_uncounted(fast):
    """A putt straight at the near edge: the ledger holds while the edge takes the ball."""
    away = fly(golf.HOLE, golf.FASTEST, 180, 300)
    for wave in (fast, away):
        assert abs(wave["inside"] + wave["lost"] - 1).max() < 1e-9
    print(f"\ntaken by the edge: {away['lost'][-1]:.4f}")
    assert away["lost"][-1] > 0.9
    assert away["onfair"][-1] < 0.02


def test_a_finer_grid_agrees():
    """The fastest putt on cells two thirds the size with half the time step."""
    p = golf.HOLE
    fine = dict(p, nx=295, ny=221, dt=p["dt"] / 2)             # (nx + 1) and (ny + 1) times 3/2
    a = fly(p, golf.FASTEST, 7, 330)
    b = fly(fine, golf.FASTEST, 7, 660)
    # the cup's own rim is a step on each grid, so compare the wave over one smooth cup
    def chance(wave, p):
        x, y = [L * ((np.arange(n) + 1) / (n + 1) - 0.5) for n, L in ((p["nx"], p["Lx"]), (p["ny"], p["Ly"]))]
        far = np.hypot(x[:, None] - p["cx"], y[None] - p["cy"])
        return ((wave["q"]**2).sum(0)[..., 0] / (1 + np.exp((far - p["cr"]) / 0.15))).sum() * wave["course"]["dV"]
    smooth = chance(a, p), chance(b, fine)
    rim = abs(a["holed"] - b["holed"][::2]).max()
    print(f"\nin a smooth cup {smooth[0]:.4f}, finer {smooth[1]:.4f}; in the game's cup, worst over the flight {rim:.4f}")
    assert abs(smooth[0] - smooth[1]) < 0.005
    assert rim < 0.01


def test_edges_do_not_decide_a_shot():
    """The slowest putt, grazing the near edge, against the same putt with the top and
    bottom edges moved too far away for anything to come back from them in that time.
    The ball starts between the walls, so nothing else leaves the box. Of the slowest
    putts along that edge, this angle is the one the edge changes most."""
    p, n, tee = golf.HOLE, 600, (3.0, -4.5)
    far = dict(p, ny=2 * (p["ny"] + 1) - 1, Ly=2 * p["Ly"], eta=0.0)
    a, b = (fly(q, golf.SLOWEST, -15, n, tee) for q in (p, far))
    cup, fairway = (abs(a[k] - b[k]).max() for k in ("holed", "onfair"))
    print(f"\nchanged by the edges: chance in the cup {cup:.5f}, on the fairway {fairway:.4f}")
    assert a["lost"][-1] > 0.3                      # the edge did take a good part of it
    assert cup < 0.003
    assert fairway < 0.04
