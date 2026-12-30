"""Solve the 3D Aharonov-Bohm film in SEL, then show it.

    python run.py                 # solve if needed, then open the viewer
    python run.py --flux 0        # the same packet with no flux in the tube
    python run.py --solve-only
"""
import argparse
import functools
import gzip
import http.server
import json
import socketserver
import time
import webbrowser

import numpy as np

import owave

STEPS, FRAMES = 4, 170                    # time steps per frame, frames


def solve(flux, out):
    p = dict(owave.SOLID, alpha=flux, steps=STEPS)
    tmp = out.with_name(out.name + ".part")
    tmp.mkdir(parents=True, exist_ok=True)
    t0, keep, top, left = time.time(), None, None, []
    for i, (step, prog, psi, inside, absorbed) in enumerate(owave.evolve(p, FRAMES)):
        rho = psi[0]**2 + psi[1]**2
        if keep is None:                  # leave out the absorbing edges
            ax = [np.asarray(prog[c]) for c in "xyz"]
            edge = [p["Lx"] / 2 - p["wd"], p["Ly"] / 2 - p["wd"], p["Lz"] / 2 - p["wz"]]
            keep = np.ix_(*[np.abs(a) < e for a, e in zip(ax, edge)])
        rho = rho[keep]
        top = float(rho.max())
        data = np.round(255 * np.sqrt(rho / top)).astype(np.uint8)
        (tmp / f"{i:03d}.gz").write_bytes(gzip.compress(data.tobytes(), 5))
        left.append(float(rho.sum() * np.prod([a[1] - a[0] for a in ax])))
        if i % 10 == 0:
            print(f"step {step:4d}  inside {inside:.6f}  absorbed {absorbed:.6f}  "
                  f"sum - 1 = {inside + absorbed - 1:+.1e}  [{time.time() - t0:.0f} s]", flush=True)
    meta = dict(shape=rho.shape, cell=[float(a[1] - a[0]) for a in ax], frames=len(left),
                left=left, flux=flux)
    (tmp / "meta.json").write_text(json.dumps(meta))
    tmp.rename(out)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Local(http.server.ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer would look up a host name here, which makes macOS ask for
        # permission to find devices on the local network. Nothing needs the name.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--flux", type=float, default=0.5, help="in flux quanta (default 0.5)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--solve-only", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    name = f"flux-{a.flux:g}"
    out = owave.HERE / "viewer" / "film" / name
    if not (out / "meta.json").exists():
        solve(a.flux, out)
    if not a.solve_only:
        films = sorted(m.parent.name for m in out.parent.glob("*/meta.json") if m.parent.suffix != ".part")
        (out.parent / "films.json").write_text(json.dumps(films))     # for the settings popup, as site.py
        srv = Local(
            ("127.0.0.1", a.port), functools.partial(Quiet, directory=str(owave.HERE / "viewer")))
        url = f"http://127.0.0.1:{a.port}/film.html?film={name}"
        print(url, "(ctrl-C to stop)", flush=True)
        if not a.no_open:
            webbrowser.open(url)
        srv.serve_forever()
