"""Compile the solver for the browser: SEL -> WGSL by sel2metal, tables by SEL.

    SEL2METAL=/path/to/sel2metal python live.py       # writes viewer/live/

Needs a sel2metal whose `emit --target wgsl` has `--plan`. Three runs are written:
flux-0.5 and flux-0, which solve in 2D (a straight tube leaves z a free Gaussian,
known exactly), and full-3d, which solves the whole thing.
"""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

import numpy as np

import owave

TABLES = ["Cx", "Sx", "Cy", "Sy", "Cz", "Sz", "Gc", "Gs", "Vc", "Vs", "M", "dV"]
STEPS = 720
RUNS = {"flux-0.5": dict(owave.FLAT, alpha=0.5),
        "flux-0": dict(owave.FLAT, alpha=0.0),
        "full-3d": dict(owave.SOLID, alpha=0.5)}
CHECK_AT = 380                                  # the step the check page compares


def build(name, p, sel2metal, out):
    owave.check_grid(p)
    prog = owave.program(p)
    tables = {t: np.asarray(prog[t], float) for t in TABLES}
    tables["q"] = np.asarray(prog["psi0"], float)
    out.mkdir(parents=True)
    targets = ["next", "inside", "kept", "xsum", "ysum"] + (["zsum"] if p["nz"] > 1 else [])
    emit(sel2metal, [owave.HERE / "sel" / f for f in ("schrodinger.sel", "live.sel")], targets,
         tables | {n: np.float64(p[n]) for n in ("nx", "ny", "nz")}, out)
    index = pack(tables, out)
    n = CHECK_AT // p["steps"]
    _, _, psi, inside, absorbed = owave.run(p, n)
    np.stack([psi.real, psi.imag]).astype("<f4").tofile(out / "check.bin")
    meta = {k: p[k] for k in ("nx", "ny", "nz", "Lx", "Ly", "Lz", "dt", "sz", "alpha")}
    meta |= dict(steps=STEPS, targets=targets, tables=index,
                 check=dict(step=n * p["steps"], inside=inside, absorbed=absorbed))
    (out / "meta.json").write_text(json.dumps(meta))
    print(f"{name}: {sum(f.stat().st_size for f in out.iterdir()) / 1e6:.1f} MB")


def emit(sel2metal, files, targets, data, out):
    """Compile the targets of these .sel files (one program) to out/<target>.wgsl and
    .json. The names in data are the kernels' inputs."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        (tmp / "live.sel").write_text("\n".join(pathlib.Path(f).read_text() for f in files))
        np.savez(tmp / "in.npz", **data)
        for t in targets:
            subprocess.run([sel2metal, "emit", tmp / "live.sel", t, "--data", tmp / "in.npz",
                            "--target", "wgsl", "-o", out / f"{t}.wgsl",
                            "--plan", out / f"{t}.json"], check=True)


def pack(tables, out):
    """Write the tables to out/tables.bin in float32; {name: [offset, count]} for meta.json."""
    at, index = 0, {}
    with open(out / "tables.bin", "wb") as f:
        for t, v in tables.items():
            index[t] = [at, v.size]
            at += f.write(v.astype("<f4").tobytes())
    return index


if __name__ == "__main__":
    exe = os.environ.get("SEL2METAL") or shutil.which("sel2metal")
    if not exe:
        raise SystemExit("set SEL2METAL to a sel2metal binary")
    live = owave.HERE / "viewer" / "live"
    for name, p in RUNS.items():
        if (live / name).exists():
            shutil.rmtree(live / name)
        build(name, p, exe, live / name)
