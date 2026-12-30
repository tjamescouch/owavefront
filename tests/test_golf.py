"""Quantum golf: the wave agrees with a solver that shares nothing with it, its edges do not
decide a shot, and the page (examples/golf/*.mjs, run in node) draws fairly from it. For
each of these a cheat is planted and must be caught."""
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "examples" / "golf"), str(ROOT / "tests")]
import golf
import golf_apart
import sweep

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


GOOD = (6.0, -24.0, 440)           # speed, degrees and step of the best putt known from the tee


@pytest.fixture(scope="session")
def good():
    """That putt, up to the moment to measure it."""
    return fly(golf.HOLE, *GOOD)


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


def test_draws_follow_the_wave(good):
    got = draws(good)
    z = surprise(good, got)
    exact = good["holed"][-1]
    spread = np.sqrt(exact * (1 - exact) / DRAWS)
    print(f"\nchi-squared {z:+.2f} sd; holed {got['holed'] / DRAWS:.4f}, |psi|^2 in the cup {exact:.4f}")
    assert abs(z) < 4
    assert abs(got["holed"] / DRAWS - exact) < 4 * spread
    assert abs(got["chance"] - exact) < 1e-9        # the number on the screen is the solver's own
    out = 1 - good["onfair"][-1]
    assert abs(got["out"] / DRAWS - out) < 4 * np.sqrt(out * (1 - out) / DRAWS)


@pytest.mark.parametrize("was, planted", [
    ("q[c] * q[c] + q[c + n] * q[c + n]", "Math.hypot(q[c], q[c + n]) * .1"),   # |psi|, not |psi|^2
    ("let left = u * all", "let left = u * (all - lost)"),                    # edge losses given back
    ("let left = u * all", "let left = Math.pow(u, .9) * all"),               # a nudge
])
def test_planted_bugs_are_caught(good, tmp_path, was, planted):
    source = (golf.HERE / "rules.mjs").read_text()
    assert source.count(was) == 1
    bad = tmp_path / "rules.mjs"
    bad.write_text(source.replace(was, planted))
    assert abs(surprise(good, draws(good, bad))) > 6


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


def test_nothing_is_lost_uncounted(good):
    """A putt straight at the near edge: the ledger holds while the edge takes the ball."""
    away = fly(golf.HOLE, golf.FASTEST, 180, 300)
    for wave in (good, away):
        assert abs(wave["inside"] + wave["lost"] - 1).max() < 1e-9
    print(f"\ntaken by the edge: {away['lost'][-1]:.4f}")
    assert away["lost"][-1] > 0.9
    assert away["onfair"][-1] < 0.02


def test_a_finer_grid_agrees():
    """The fastest putt, straight at the cup, on cells two thirds the size with half the time step."""
    p, aim, n = golf.HOLE, -24, 380
    fine = dict(p, nx=3 * (p["nx"] + 1) // 2 - 1, ny=3 * (p["ny"] + 1) // 2 - 1, dt=p["dt"] / 2)
    a = fly(p, golf.FASTEST, aim, n)
    b = fly(fine, golf.FASTEST, aim, 2 * n)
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


@pytest.fixture(scope="session")
def apart():
    """The same putt by the solver that shares nothing with ours."""
    speed, degrees, steps = GOOD
    k = speed * np.cos(degrees * DEG), speed * np.sin(degrees * DEG)
    return golf_apart.fly(golf.TEE, k, np.arange(10, steps + 1, 10) * golf.HOLE["dt"])


def test_another_solver_agrees(good, apart):
    holed, onfair, x, y, d = apart
    cup, fairway = abs(good["holed"][10::10] - holed).max(), abs(good["onfair"][10::10] - onfair).max()
    # where the ball is at the end, by squares of side 1
    p, c = (good["q"]**2).sum(0)[..., 0] * good["course"]["dV"], golf.HOLE
    ours = [L * ((np.arange(n) + 1) / (n + 1) - 0.5) for n, L in ((c["nx"], c["Lx"]), (c["ny"], c["Ly"]))]
    box = [np.arange(-9, 10), np.arange(-5, 6)]
    blocks = [np.histogram2d(*[v.ravel() for v in np.meshgrid(*xy, indexing="ij")], bins=box, weights=w.ravel())[0]
              for xy, w in ((ours, p), ((x, y), d))]
    print(f"\nin the cup {good['holed'][-1]:.4f}, by the other solver {holed[-1]:.4f}; at worst over the flight {cup:.4f}, "
          f"on the fairway {fairway:.4f}; in any square of side 1 {abs(blocks[0] - blocks[1]).max():.4f}")
    assert holed[-1] > 0.3
    assert cup < 0.01 and fairway < 0.01
    assert abs(blocks[0] - blocks[1]).max() < 0.03


def test_the_sweep_is_the_solver(good):
    """sweep.py puts many putts through SEL's tables at once: the same chances as SEL's own flight."""
    speed, degrees, steps = GOOD
    holed, share = sweep.chances(golf.HOLE, golf.TEE, [(speed, degrees)], steps, every=10)
    assert abs(holed[0] - good["holed"][10::10]).max() < 1e-4
    assert 0.3 < share[0] <= 0.5                    # and the wave does go through both gaps


@pytest.mark.parametrize("was, planted", [
    # a pull towards the cup; it keeps every probability, so the ledger cannot see it
    ("high[i, j] = max(Wt screen[i, j], Wb bank[i, j])",
     "high[i, j] = max(Wt screen[i, j], Wb bank[i, j]) - 6 exp(0 - ((x[i] - cx)^2 + (y[j] - cy)^2) / 18)"),
    ("Wc = cos(high dt / 2)\nWs = sin(high dt / 2)", "Wc = cos(high dt / 4)\nWs = sin(high dt / 4)"),    # walls half as high
    ("Wt screen[i, j], Wb", "Wt screen[i, j] / 2, Wb"),                                               # only the wall
])
def test_another_solver_catches_a_bent_course(apart, tmp_path, monkeypatch, was, planted):
    source = (golf.HERE / "course.sel").read_text()
    assert source.count(was) == 1
    (tmp_path / "course.sel").write_text(source.replace(was, planted))
    monkeypatch.setattr(golf, "COURSE", [tmp_path / "course.sel", golf.HERE / "golf.sel"])
    holed, _ = sweep.chances(golf.HOLE, golf.TEE, [GOOD[:2]], GOOD[2], every=10)
    off = abs(holed[0] - apart[0]).max()
    print(f"\nmoves the chance by {off:.4f}")
    assert off > 0.02                               # twice what the honest course is allowed


def handed_over(source=None, kernels=None):
    """How far the kernels the page runs, on the tables golf.py hands them, are from the
    solver tested above: a putt from the tee, one step of it, and its sums."""
    page = {"__file__": str(golf.HERE / "golf.py"), "__name__": "page"}
    exec(compile(source or (golf.HERE / "golf.py").read_text(), "golf.py", "exec"), page)
    given, p = page["tables"](), golf.HOLE
    shot = np.array([*golf.TEE, 6 * np.cos(-24 * DEG), 6 * np.sin(-24 * DEG)])
    truth = golf.program(dict(p, steps=200), shot)
    q, holed, _, inside, taken = [np.asarray(v) for v in truth.fn("flight")(truth["putt"])]
    after = np.asarray(golf.program(dict(p, steps=1), shot).fn("flight")(q)[0])
    page = golf.sel.Program(golf.SOLVER[1].read_text() + "\n" + (kernels or golf.COURSE[1].read_text()),
                            data=given | {n: float(given[n][0]) for n in golf.NUMBERS}
                            | {n: p[n] for n in ("nx", "ny", "nz")} | dict(q=q, shot=shot, dV=float(given["dV"])))
    got = {t: np.asarray(page[t], float) for t in golf.TARGETS}
    return max(abs(got["putt"] - np.asarray(truth["putt"])).max(), abs(got["next"] - after).max(),
               abs(got["incup"] - holed[-1]).max(), abs(got["inside"] - inside[-1]).max(),
               abs(got["inside"] - got["kept"] - taken[-1]).max())


def test_the_page_is_handed_the_solver():
    assert handed_over() < 1e-9


@pytest.mark.parametrize("was, planted", [
    ("\nnext = step(q)", "\nlure[i, j] = 0.03 exp(0 - ((x[i] - 3.6)^2 + (y[j] + 1.15)^2) / 18)\nnext = turn(cos(lure), 0 - sin(lure), step(q))"),
    ("incup = dV (", "incup = 2 dV ("),
])
def test_a_bent_kernel_is_caught(was, planted):
    source = golf.COURSE[1].read_text()
    assert source.count(was) == 1
    assert handed_over(kernels=source.replace(was, planted)) > 1e-6


def test_bent_tables_are_caught():
    source, was = (golf.HERE / "golf.py").read_text(), "    prog = program(HOLE)\n"
    assert source.count(was) == 1
    assert handed_over(source.replace(was, "    prog = program(dict(HOLE, Wt=HOLE['Wt'] / 2, Wb=HOLE['Wb'] / 2))\n")) > 1e-6


def test_a_good_putt_beats_a_careless_one(good):
    """From the tee, by ten points at least, each at its best moment; and full speed is not best."""
    at_cup = np.arctan2(golf.HOLE["cy"] - golf.TEE[1], golf.HOLE["cx"] - golf.TEE[0]) / DEG
    fast = [(golf.FASTEST, a) for a in (at_cup, 0.0, *range(-40, 1, 5))]
    holed, _ = sweep.chances(golf.HOLE, golf.TEE, fast, golf.LONGEST, every=10)
    best = holed.max(1)
    print(f"\nthe best putt {good['holed'].max():.3f}; at full speed at the cup {best[0]:.3f}, ahead {best[1]:.3f}, any way {best.max():.3f}")
    assert good["holed"].max() - best.max() >= 0.10


def test_a_new_ball_stays_on_its_side():
    """Beside the solid wall none of the new ball is across it; in front of a gap some may be."""
    def across(at):
        prog = golf.program(golf.HOLE, (*at, 0, 0))
        x, p = np.asarray(prog["x"]), (np.asarray(prog["putt"])**2).sum((0, 2, 3)) * float(prog["dV"])
        assert abs(p.sum() - 1) < 1e-12
        middle = (golf.HOLE["w0"] + golf.HOLE["w1"]) / 2
        return p[(x - middle) * (at[0] - middle) < 0].sum()
    for gap in (0.5, 0.2):
        for at in ((golf.HOLE["w0"] - gap, -3.0), (golf.HOLE["w1"] + gap, -3.0)):
            assert across(at) < 1e-4, at
    end = golf.HOLE["g2"] + golf.HOLE["gh"]         # of a gap: near it a straight line still reaches through
    assert across((golf.HOLE["w1"] + 0.1, end + 2)) < 1e-4
    assert 0.05 < across((golf.HOLE["w1"] + 0.1, end + 0.05)) < 0.2
    assert across((golf.HOLE["w0"] - 0.2, golf.HOLE["g1"])) > 0.1


UNIFORM = """
const n = 640000, bins = new Array(64).fill(0), fine = new Array(64).fill(0);
let sum = 0, low = 1, high = 0;
for (let i = 0; i < n; i++) { const u = rules.uniform(); sum += u; low = Math.min(low, u); high = Math.max(high, u);
  bins[Math.floor(64 * u)]++; fine[Math.floor(64 * (u * 2 ** 30 % 1))]++; }
return {n, mean: sum / n, low, high, bins, fine};"""


def uneven(got):
    """The worse of the chi-squared of the first 6 bits and of 6 later ones, in standard deviations."""
    return max(((np.array(got[k]) - got["n"] / 64)**2 / (got["n"] / 64)).sum() - 63 for k in ("bins", "fine")) / np.sqrt(126)


def test_uniform_is_uniform():
    got = node(UNIFORM, None)
    assert got["low"] >= 0 and got["high"] < 1
    assert abs(got["mean"] - 0.5) < 5 / np.sqrt(12 * got["n"])
    assert uneven(got) < 6


@pytest.mark.parametrize("planted", ["** .8", "** 1.02", "* .99"])
def test_a_skewed_uniform_is_caught(tmp_path, planted):
    source, was = (golf.HERE / "rules.mjs").read_text(), "return ((a >>> 5) * 67108864 + (b >>> 6)) / 9007199254740992;"
    assert source.count(was) == 1
    bad = tmp_path / "rules.mjs"
    bad.write_text(source.replace(was, f"return (((a >>> 5) * 67108864 + (b >>> 6)) / 9007199254740992) {planted};"))
    assert uneven(node(UNIFORM, None, bad)) > 6


def play(tmp_path, todo, u=0.5, search="", plant=None):
    """Do these things to the page's own game.mjs (golf_page.mjs says how); what it made of each."""
    page = tmp_path / "golf"
    shutil.rmtree(page, ignore_errors=True)
    page.mkdir()
    for f in ("game.mjs", "rules.mjs", "watch.mjs"):
        source = (golf.HERE / f).read_text()
        if plant and plant[0] == f:
            assert source.count(plant[1]) == 1
            source = source.replace(*plant[1:])
        (page / f).write_text(source)
    r = subprocess.run(["node", ROOT / "tests" / "golf_page.mjs", tmp_path,
                        json.dumps(dict(u=u, absorbed=0.25, search=search)), json.dumps(todo)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


PUTT = [["pointerdown", dict(clientX=500, clientY=300)], ["pointermove", dict(clientX=300, clientY=300)],
        ["pointerup", dict(clientX=300, clientY=300)], ["wait", 1], ["pointerdown", {}]]


DOWN = [["pointerdown", dict(clientX=500, clientY=300)], ["pointermove", dict(clientX=500, clientY=500)],
        ["pointerup", dict(clientX=500, clientY=500)]]


def fair_play(tmp_path, plant=None):
    """One putt for each quarter of the ball: found on the fairway, in the cup, off the
    fairway, and lost to the edges. The page must say so, show 25% every time, putt the ball
    the way it was dragged, and play on from where it was found, or from where it was if out."""
    shots = [play(tmp_path, PUTT + [["until", "aim"], ["wait", 0.1]], u, plant=plant) for u in (0.1, 0.3, 0.6, 0.9)]
    got, after = [g[4] for g in shots], [g[-1] for g in shots]
    tee, across = [-5, 0], [9, 0]                   # a full drag to the left; the cup is at 5, 0
    down = play(tmp_path, DOWN, plant=plant)[-1]
    if not (np.allclose([g["shot"] for g in got], tee + across) and np.allclose([g["k"] for g in got], across)
            and np.allclose(down["k"], [0, 9], atol=1e-6) and np.allclose(down["shot"], tee + [0, 9], atol=1e-6)
            and [g["ball"] for g in after] == [[-2, 0], tee, tee, tee]):
        return False
    return ([g["strokes"] for g in got] == [["on"], ["in"], ["out"], ["out"]]
            and [g["shown"] for g in got] == [0.25] * 4 and all(g["stop"] is None for g in got)
            and got[3]["last"]["at"] is None and all(g["now"] == 0.25 for g in got))


def test_the_page_plays_by_the_rules(tmp_path):
    assert fair_play(tmp_path)


@pytest.mark.parametrize("plant", [
    ("rules.mjs", "measure(q, run.absorbed, course, u)", "measure(q, 0, course, u)"),      # what the edges took, forgotten
    ("game.mjs", "find(run, batch, course, uniform())", "find(run, batch, course, uniform() ** .5)"),
    ("game.mjs", "game.shown = found.chance", "game.shown = found.chance * 1.2"),
    ("game.mjs", "lie(seen.out ? game.ball : seen.at)", "lie(seen.out ? game.ball : seen.at.map((v, i) => v + .3 * ([meta.cx, meta.cy][i] - v)))"),
    ("game.mjs", "lie(seen.out ? game.ball : seen.at)", "lie(seen.at ?? game.ball)"),
    ("game.mjs", "function putt(k) {", "function putt(k) { k = [Math.hypot(...k), 0];"),                 # aimed at the cup
    ("game.mjs", "game.now = p;", "game.now = 1.5 * p;"),
])
def test_a_page_that_cheats_is_caught(tmp_path, plant):
    assert not fair_play(tmp_path, plant)


@pytest.mark.parametrize("touch", [["pointerdown", dict(clientX=500, clientY=300)], ["keydown", dict(key=" ")], ["keydown", dict(key="q")]])
def test_the_first_touch_only_takes_over(tmp_path, touch):
    """Watching, with a shot on the card: one click or any key ends it and clears the card,
    and plays nothing; the next one plays."""
    *_, before, after, later, played = play(tmp_path, [["until", "settle"], ["until", "aim"], touch, ["wait", 1], ["keydown", dict(key=" ")]], u=0.9, search="?watch")
    assert before["watching"] and before["auto"] and before["shown"] == 0.25 and before["strokes"] == ["out"]
    for g in (after, later):
        assert g["state"] == "aim" and g["k"] is None and g["played"] == 0
        assert not g["watching"] and not g["auto"] and g["shown"] is None and g["strokes"] == []
    assert played["state"] == "fly"


def test_the_first_touch_of_a_flight_does_not_measure(tmp_path):
    before, after = play(tmp_path, [["until", "fly"], ["pointerdown", {}]], search="?watch")
    assert before["state"] == "fly" and before["watching"]
    assert after["state"] == "aim" and after["played"] == 0 and after["shown"] is None


# Of 480 putts from ten lies near the edges, two that edges like the first ones built for this
# hole changed most: from where, speed, degrees. The first still has a fifth of its wave in the cup.
NEAR = [((-8.7, 5.2), 6.0, -30.0), ((0.5, -5.2), 4.0, 180.0)]
OLD = dict(nx=195, ny=153, Lx=28.0, Ly=22.0, wd=5.0, eta=7.0)     # those began at the fairway's own border


def returned(p, tee, putt, steps=800):
    """How much the edges change the chance in the cup, at the worst moment, against a box
    with none, too big for anything to come back; and the most that chance ever is."""
    wide = dict(p, nx=503, ny=391, Lx=72.0, Ly=56.0, eta=0.0)     # the same cells
    a, b = (sweep.chances(q, tee, [putt], steps, every=10)[0][0] for q in (p, wide))
    return abs(a - b).max(), b.max()


@pytest.mark.parametrize("tee, speed, degrees", NEAR)
def test_edges_do_not_decide_a_shot(tee, speed, degrees):
    off, chance = returned(golf.HOLE, tee, (speed, degrees))
    old, _ = returned(dict(golf.HOLE, **OLD), tee, (speed, degrees))
    print(f"\nof a chance that reaches {chance:.3f} the edges change {off:.6f}; edges like the old ones, {old:.6f}")
    assert chance > 0.03
    assert off < 0.001
    assert old > 0.002                              # so this would fail if the edges were as bad
