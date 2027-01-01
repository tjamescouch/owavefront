"""Local browser server for quantum chess. Physics stays in Python; the page draws the field."""
from __future__ import annotations

import json
import pathlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import numpy as np

from qchess.match import Match

HERE = pathlib.Path(__file__).resolve().parent
VIEWER = HERE / "viewer"
ROOT_VIEWER = HERE.parent / "viewer"
SHARED = {"/view.mjs": ROOT_VIEWER / "view.mjs", "/solver.mjs": ROOT_VIEWER / "solver.mjs"}


def pack_state(match):
    snap = match.board.snapshot()
    snap["psi_re"] = snap["psi_re"].reshape(-1).tolist()
    snap["psi_im"] = snap["psi_im"].reshape(-1).tolist()
    snap["white"] = {"kind": match.white.kind, "name": match.white.name}
    snap["black"] = {"kind": match.black.kind, "name": match.black.name}
    snap["seed"] = match.seed
    return snap


def serve(match, host="127.0.0.1", port=8766):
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
                return self._json(pack_state(match))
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
                if path == "/api/move":
                    match.play_uci(payload["uci"])
                    # If the other side is an engine, let it answer.
                    if match.current_player().kind != "human" and not match.board.classical.is_game_over():
                        match.engine_ply()
                elif path == "/api/engine":
                    match.engine_ply()
                elif path == "/api/measure":
                    match.board.measure_flying()
                elif path == "/api/split":
                    import chess
                    a = chess.Move.from_uci(payload["a"])
                    b = chess.Move.from_uci(payload["b"])
                    match.board.split_move(a, b)
                else:
                    return self._json({"error": "unknown"}, 404)
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json(pack_state(match))

    httpd = ThreadingHTTPServer((host, port), Handler)
    return httpd
