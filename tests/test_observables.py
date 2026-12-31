"""Gauge-covariant probability current, Ehrenfest expectation laws, Aharonov-Bohm flux
periodicity, and TeX-above-SEL documentation invariants, verified against reference.py."""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pytest
import sel
from scipy.integrate import simpson

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import owave
import reference

T = 1.9
WIDE = dict(owave.FLAT, eta=0.0, Ly=36.0, ny=216)
RIGHT_GATE, WRONG_GATE = "unwound(q) = turn(Gc, Gs, q)", "unwound(q) = q"


def _shifted_packet(prog, p, y0):
    """Normalized focused Gaussian wave packet shifted transversely to y0."""
    x, y, dV = np.asarray(prog["x"]), np.asarray(prog["y"]), float(prog["dV"])
    X, Y = np.meshgrid(x, y, indexing="ij")
    psi = np.exp(-(X - p["x0"])**2 / (4 * p["sx"]**2) - (Y - y0)**2 / (4 * p["sy"]**2)
                 + 1j * p["k0"] * (X - (Y - y0)**2 / (2 * p["F"])))
    psi /= np.sqrt((np.abs(psi)**2).sum() * dV)
    return np.stack([psi.real, psi.imag])[..., None]


def solve_current_and_ehrenfest(alpha, y0=0.0, want_expectations=False):
    p = dict(WIDE, alpha=alpha, steps=10)
    chunks = round(T / (p["dt"] * p["steps"]))
    psi0 = None
    if y0 != 0.0:
        base_prog = owave.program(p)
        psi0 = _shifted_packet(base_prog, p, y0)

    ts, rs, ps, fs = [], [], [], []
    for step, prog, psi, inside, absorbed, rmean, pmean, fmean in owave.observe(p, chunks, psi0=psi0):
        assert abs(inside - 1.0) < 1e-11 and absorbed == 0.0
        ts.append(step * p["dt"])
        rs.append(rmean)
        ps.append(pmean)
        fs.append(fmean)

    x, y = np.asarray(prog["x"]), np.asarray(prog["y"])
    J = owave.current(prog, psi)[:2, :, :, 0]
    rho = (psi[0]**2 + psi[1]**2)[..., 0]
    X, Y = np.meshgrid(x, y, indexing="ij")
    m = (np.hypot(X, Y) > 1.8) & (np.hypot(X, Y) < 9)
    q_ref = dict(p, y0=y0)
    psi_ref, J_ref = reference.partial_waves_current(q_ref, T, np.c_[X[m], Y[m]])
    J_sel = np.c_[J[0][m], J[1][m]]
    j_rel = float(np.linalg.norm(J_sel - J_ref) / np.linalg.norm(J_ref))

    out = dict(
        x=x, y=y, psi=psi, rho=rho, J=J, mask=m,
        ts=np.asarray(ts), rs=np.asarray(rs), ps=np.asarray(ps), fs=np.asarray(fs),
        j_rel=j_rel, rho_ref=np.abs(psi_ref)**2, J_ref=J_ref,
    )
    if want_expectations:
        norm_ref, r_ref, p_ref = reference.partial_waves_expectations(q_ref, T)
        out |= dict(norm_ref=norm_ref, r_ref=r_ref, p_ref=p_ref)
    return out


def solid_current_against_flat():
    p = dict(owave.SOLID, nx=96, ny=84, nz=40, eta=0.0, alpha=0.25)
    n = round(T / p["dt"] / p["steps"])
    for _, prog3, psi3, inside3, absorbed3, _, pmean3, _ in owave.observe(p, n, coarse=True):
        pass
    for _, prog2, psi2, inside2, absorbed2, _, _, _ in owave.observe(dict(p, nz=1, Lz=2.0), n, coarse=True):
        pass
    assert abs(inside3 + absorbed3 - 1) < 1e-11 and abs(inside2 + absorbed2 - 1) < 1e-11
    J3 = owave.current(prog3, psi3)
    J2 = owave.current(prog2, psi2)[:2, :, :, 0]
    dz = p["Lz"] / (p["nz"] + 1)
    J3_int = J3[:2].sum(axis=3) * dz
    diff = float(np.abs(J3_int - J2).max() / np.abs(J2).max())
    return diff, abs(float(pmean3[2]))


@pytest.fixture(scope="module")
def obs():
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as ex:
        jobs = {
            ("run", 0.0, 0.0): ex.submit(solve_current_and_ehrenfest, 0.0, 0.0, False),
            ("run", 0.25, 0.0): ex.submit(solve_current_and_ehrenfest, 0.25, 0.0, True),
            ("run", 0.5, 0.0): ex.submit(solve_current_and_ehrenfest, 0.5, 0.0, False),
            ("run", 1.25, 0.0): ex.submit(solve_current_and_ehrenfest, 1.25, 0.0, False),
            ("run", -0.75, 0.0): ex.submit(solve_current_and_ehrenfest, -0.75, 0.0, False),
            ("run", -0.25, 0.0): ex.submit(solve_current_and_ehrenfest, -0.25, 0.0, False),
            ("run", 0.25, 0.9): ex.submit(solve_current_and_ehrenfest, 0.25, 0.9, True),
            "3d": ex.submit(solid_current_against_flat),
        }
        return {k: j.result() for k, j in jobs.items()}


def test_probability_current_matches_partial_wave_oracle(obs):
    for a in (0.0, 0.25, 0.5):
        err = obs["run", a, 0.0]["j_rel"]
        print(f"alpha={a}: ||J_sel - J_ref|| / ||J_ref|| = {err:.2e}")
        assert err < 1e-3


def test_planted_non_covariant_current_is_caught(obs):
    """Omitting the gauge-cut unwinding G* on jy blows up across x > 0, y = 0."""
    base = obs["run", 0.25, 0.0]
    p = dict(WIDE, alpha=0.25, steps=10)
    src = "\n".join((ROOT / "sel" / f).read_text() for f in ("setup.sel", "schrodinger.sel", "observables.sel"))
    assert src.count(RIGHT_GATE) == 1
    buggy = sel.Program(src.replace(RIGHT_GATE, WRONG_GATE), data={"rz": 1.0, **p})
    J_bad = owave.current(buggy, base["psi"])[:2, :, :, 0]
    m = base["mask"]
    err = float(np.linalg.norm(np.c_[J_bad[0][m], J_bad[1][m]] - base["J_ref"]) / np.linalg.norm(base["J_ref"]))
    print(f"planted non-covariant J error: {err:.2e}")
    assert err > 5e-2


def test_ehrenfest_kinematics_and_wall_impulse(obs):
    """d<r>/dt = <p - A> and d<p - A>/dt = -<grad V>, both head-on and off-axis,
    checked against polar partial-wave expectations."""
    head = obs["run", 0.25, 0.0]
    assert abs(head["rs"][0, 0] - WIDE["x0"]) < 1e-11
    assert abs(head["rs"][0, 1]) < 1e-11
    assert abs(head["ps"][0, 0] - WIDE["k0"]) < 1e-9
    assert abs(head["ps"][0, 1]) < 1e-9

    for y0 in (0.0, 0.9):
        r = obs["run", 0.25, y0]
        dr_int = simpson(r["ps"], x=r["ts"], axis=0)
        dp_int = simpson(r["fs"], x=r["ts"], axis=0)
        dr_err = np.abs((r["rs"][-1] - r["rs"][0]) - dr_int).max()
        dp_err = np.abs((r["ps"][-1] - r["ps"][0]) - dp_int).max()
        print(f"y0={y0}: Ehrenfest dr_err={dr_err:.2e}, dp_err={dp_err:.2e}")
        assert dr_err < 1e-4
        assert dp_err < 5e-3
        assert abs(r["norm_ref"] - 1.0) < 1e-7
        assert np.abs(r["rs"][-1, :2] - r["r_ref"]).max() < 1e-3
        assert np.abs(r["ps"][-1, :2] - r["p_ref"]).max() < 1e-3

    # Off-axis packet experiences genuine transverse cylinder-wall deflection.
    off = obs["run", 0.25, 0.9]
    assert off["rs"][-1, 1] - off["rs"][0, 1] > 0.2
    assert off["ps"][-1, 1] > 0.3


def test_force_free_aharonov_bohm_transverse_expectation(obs):
    """At alpha = 0.25, behind-tube interference fringes shift strongly sideways in y,
    yet transverse <y>(t) and <p_y - A_y>(t) remain zero for a head-on packet."""
    r = obs["run", 0.25, 0.0]
    x, y, rho = r["x"], r["y"], r["rho"]
    win = rho[np.ix_((x > 4) & (x < 9), np.abs(y) < 4)]
    asym = np.abs(win - win[:, ::-1]).max() / win.max()
    max_y = np.abs(r["rs"][:, 1]).max()
    max_py = np.abs(r["ps"][:, 1]).max()
    print(f"fringe y-asymmetry={asym:.3f}, max |<y>|={max_y:.2e}, max |<Pi_y>|={max_py:.2e}")
    assert asym > 0.3
    assert max_y < 1e-5
    assert max_py < 1e-5


def test_flux_periodicity_and_reflection_parity(obs):
    """Phi -> Phi + k * Phi_0 invariance in both .sel and reference.py, plus alpha -> -alpha parity."""
    base = obs["run", 0.25, 0.0]
    for shifted in (1.25, -0.75):
        s = obs["run", shifted, 0.0]
        assert np.abs(s["rho"] - base["rho"]).max() < 1e-10
        assert np.abs(s["J"] - base["J"]).max() < 1e-10
        assert np.abs(s["rs"] - base["rs"]).max() < 1e-10
        assert np.abs(s["ps"] - base["ps"]).max() < 1e-10
        # Non-trivial channel shift m -> m + k in the polar partial-wave oracle:
        assert np.abs(s["rho_ref"] - base["rho_ref"]).max() / base["rho_ref"].max() < 1e-6
        assert np.linalg.norm(s["J_ref"] - base["J_ref"]) / np.linalg.norm(base["J_ref"]) < 1e-6

    # Flux reversal alpha -> -alpha reflects y -> -y: rho and Jx even, Jy odd.
    neg = obs["run", -0.25, 0.0]
    assert np.abs(neg["rho"][:, ::-1] - base["rho"]).max() < 1e-10
    assert np.abs(neg["J"][0, :, ::-1] - base["J"][0]).max() < 1e-10
    assert np.abs(neg["J"][1, :, ::-1] + base["J"][1]).max() < 1e-10

    # Ring ground-state energy Phi_0-periodicity across [-0.5, 1.5] vs Bessel oracle:
    ra, rb = 1.3, 3.0
    for a in (-0.3, 0.2, 0.5, 0.8, 1.2):
        p = sel.load(str(ROOT / "sel" / "ground.sel"), data=dict(alpha=a, ra=ra, rb=rb))
        gs_sel = min(p.run("still").objective, p.run("turning").objective)
        gs_ref = reference.ring_ground_energy(a, ra, rb)
        assert abs(gs_sel - gs_ref) < 1e-9
        assert abs(reference.ring_ground_energy(a + 1.0, ra, rb) - gs_ref) < 1e-14
        assert abs(reference.ring_ground_energy(a - 1.0, ra, rb) - gs_ref) < 1e-14


def test_3d_current_reduces_to_2d(obs):
    diff, pz = obs["3d"]
    print(f"3D vs 2D integrated current diff={diff:.2e}, |<Pi_z>|={pz:.2e}")
    assert diff < 1e-10
    assert pz < 1e-12


def test_reference_oracle_never_imports_sel():
    """Architectural invariant: reference.py must remain strictly independent of sel and owave."""
    text = (ROOT / "reference.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        s = line.strip()
        assert not s.startswith(("import sel", "from sel", "import owave", "from owave")), line


def test_every_markdown_sel_block_has_tex_above_it():
    """House rule: every ```sel block in README.md, owl/*.md, and examples/**/*.md has a
    rendered ```math TeX equation block immediately above it."""
    md_files = [ROOT / "README.md", *ROOT.glob("owl/**/*.md"), *ROOT.glob("examples/**/*.md")]
    found = 0
    for path in sorted(md_files):
        lines = path.read_text(encoding="utf-8").splitlines()
        in_fence = None
        last_closed_fence = None
        saw_prose_since_fence = False
        for lineno, raw in enumerate(lines, 1):
            stripped = raw.strip()
            if in_fence is None:
                if stripped.startswith("```"):
                    lang = stripped[3:].strip()
                    if lang == "sel":
                        found += 1
                        assert last_closed_fence == "math" and not saw_prose_since_fence, (
                            f"{path.relative_to(ROOT)}:{lineno}: ```sel block must have a ```math block directly above it"
                        )
                    in_fence = lang or "plain"
                elif stripped:
                    saw_prose_since_fence = True
            else:
                if stripped == "```":
                    last_closed_fence = in_fence
                    in_fence = None
                    saw_prose_since_fence = False
    assert found >= 9
