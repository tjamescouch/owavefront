"""Local browser server for quantum chess. Physics stays in Python; the page draws the field."""
from __future__ import annotations

import json
import pathlib
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import numpy as np

from qchess.clock import result_on_flag
from qchess.live import LiveWave
from qchess.match import Match

HERE = pathlib.Path(__file__).resolve().parent
VIEWER = HERE / "viewer"
ROOT_VIEWER = HERE.parent / "viewer"
SHARED = {"/view.mjs": ROOT_VIEWER / "view.mjs", "/solver.mjs": ROOT_VIEWER / "solver.mjs"}


def _psi_lists(re, im):
    return np.asarray(re).reshape(-1).tolist(), np.asarray(im).reshape(-1).tolist()


def pack_animation(animation):
    if not animation:
        return None
    frames = []
    for frame in animation["frames"]:
        re, im = _psi_lists(frame["psi_re"], frame["psi_im"])
        frames.append({
            "psi_re": re,
            "psi_im": im,
            "glyphs": frame["glyphs"],
            "links": frame["links"],
            "kets": frame["kets"],
        })
    return {"kind": animation["kind"], "seconds": animation["seconds"], "frames": frames}


def pack_state(match, with_animation=False):
    match.sync_clock()
    snap = match.board.snapshot()
    snap["psi_re"], snap["psi_im"] = _psi_lists(snap["psi_re"], snap["psi_im"])
    snap["white"] = {"kind": match.white.kind, "name": match.white.name}
    snap["black"] = {"kind": match.black.kind, "name": match.black.name}
    snap["seed"] = match.seed
    snap["clock"] = match.clock_state()
    snap["animation"] = pack_animation(match.animation) if with_animation else None
    if match.flagged():
        snap["over"] = True
        snap["result"] = result_on_flag(match.clock["flag"])
        snap["turn"] = match.clock["flag"]
    return snap


def serve(match, host="127.0.0.1", port=8766):
    lock = threading.Lock()
    live = LiveWave(match)
    live.guard = lock
    match.live = live
    live.start()

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(VIEWER), **k)

        def log_message(self, *a):
            pass

        def end_headers(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html") or path.endswith((".html", ".mjs", ".js")):
                self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/api/state":
                with lock:
                    return self._json(pack_state(match))
            if path == "/api/wave":
                return self._json(live.snapshot())
            if path in SHARED:
                data = SHARED[path].read_bytes()
                self.send_response(200)
                self.send_header("content-type", "text/javascript")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if path in ("/", "/index.html"):
                self.path = "/index.html"
            return super().do_GET()

        def do_POST(self):
            path = urlparse(self.path).path
            n = int(self.headers.get("content-length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}")
            try:
                with lock:
                    live.pause()
                    try:
                        if path == "/api/move":
                            match.play_uci(payload["uci"])
                            # If the other side is an engine, let it answer.
                            if match.current_player().kind != "human" and not match.board.classical.is_game_over() and not match.flagged():
                                match.engine_ply()
                        elif path == "/api/engine":
                            match.engine_ply()
                        elif path == "/api/measure":
                            match.measure()
                        elif path == "/api/split":
                            import chess
                            a = chess.Move.from_uci(payload["a"])
                            b = chess.Move.from_uci(payload["b"])
                            match.split(a, b)
                        else:
                            return self._json({"error": "unknown"}, 404)
                        live.sync_from_board()
                        return self._json(pack_state(match, with_animation=True))
                    finally:
                        live.resume()
            except Exception as e:
                return self._json({"error": str(e)}, 400)

    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.live = live
    halt = httpd.shutdown

    def shutdown():
        live.stop()
        halt()

    httpd.shutdown = shutdown
    return httpd
