"""Quantum chess on owavefront.

    python qchess.py                         # human vs human, browser
    python qchess.py --white human --black stockfish@2000
    python qchess.py --white 'von Neumann' --white-engine stockfish@2000 \\
                     --black Tao --black-engine stockfish@2000 --film
    python qchess.py --labels life
    python qchess.py --demo interference
    python qchess.py --clock 10+5
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from qchess.match import Match
from qchess.players import StockfishPlayer
from qchess.server import serve


def player_spec(kind, name, engine):
    if engine:
        elo = 2000
        spec = engine
        if spec.startswith("stockfish"):
            if "@" in spec:
                elo = int(spec.split("@", 1)[1])
            return {"kind": "stockfish", "name": name or f"Stockfish @{elo}", "elo": elo}
    if kind == "human" or kind is None:
        return {"kind": "human", "name": name or "Human"}
    if isinstance(kind, str) and kind.startswith("stockfish"):
        elo = int(kind.split("@", 1)[1]) if "@" in kind else 2000
        return {"kind": "stockfish", "name": name or f"Stockfish @{elo}", "elo": elo}
    return {"kind": "human", "name": name or kind}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--white", default="human")
    ap.add_argument("--black", default="human")
    ap.add_argument("--white-engine")
    ap.add_argument("--black-engine")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--labels", default="standard")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--no-open", action="store_true")
    ap.add_argument("--film", action="store_true")
    ap.add_argument("--demo", choices=["interference", "match", "exhibition"])
    ap.add_argument("--plies", type=int, default=12)
    ap.add_argument("--clock", default=None, help="time control minutes+increment, e.g. 10+5; omitted: no clock")
    a = ap.parse_args()

    white = player_spec(a.white, a.white if a.white not in ("human",) and not str(a.white).startswith("stockfish") else None, a.white_engine or (a.white if str(a.white).startswith("stockfish") else None))
    black = player_spec(a.black, a.black if a.black not in ("human",) and not str(a.black).startswith("stockfish") else None, a.black_engine or (a.black if str(a.black).startswith("stockfish") else None))

    if a.film or a.demo:
        from qchess.film import render_demo
        if a.white == "human" and not a.white_engine:
            white = {"kind": "stockfish", "name": "von Neumann", "elo": 2000}
        if a.black == "human" and not a.black_engine:
            black = {"kind": "stockfish", "name": "Tao", "elo": 2000}
        paths = render_demo(kind=a.demo or "exhibition", seed=a.seed, labels=a.labels,
                            white=white, black=black, plies=a.plies)
        print(json.dumps(paths, indent=2))
        return

    match = Match(white=white, black=black, seed=a.seed, labels=a.labels, clock=a.clock)
    httpd = serve(match, port=a.port)
    url = f"http://127.0.0.1:{a.port}/"
    print(url, "(ctrl-C to stop)", flush=True)
    print(f"White: {match.white.name} ({match.white.kind})  Black: {match.black.name} ({match.black.kind})", flush=True)
    if match.clock:
        print(f"Clock: {a.clock}", flush=True)
    if not a.no_open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


if __name__ == "__main__":
    main()
