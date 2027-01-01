"""Play a short HTTP session against quantum chess and check each reply."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

from qchess.match import Match
from qchess.server import serve

PORT = 8767
MOVES = ["e2e4", "d7d5", "g1f3", "b8c6", "e4e5", "d5d4"]


def get(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=60) as r:
        return json.load(r)


def post(path, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=data,
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, json.load(r)


def main():
    match = Match(seed=1)
    httpd = serve(match, port=PORT)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.2)
    try:
        state = get("/api/state")
        print("start", state["fen"], state["turn"])
        assert state["fen"].startswith("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR")
        turn = "white"
        for planned in MOVES:
            assert state["turn"] == turn, (planned, state["turn"], turn)
            uci = planned if planned in state["legal"] else state["legal"][0]
            fen_before = state["fen"]
            code, state = post("/api/move", {"uci": uci})
            event = state["event"]
            print(uci, code, state["fen"], state["turn"], event.get("outcome"), event.get("found"))
            assert code == 200, (uci, code, state)
            assert event.get("intended") == uci, event
            assert "outcome" in event and "found" in event, event
            assert state["fen"] == match.board.classical.fen(), (state["fen"], match.board.classical.fen())
            assert state["fen"] != fen_before, (uci, state["fen"], event)
            nxt = "black" if turn == "white" else "white"
            assert state["turn"] == nxt, (uci, state["fen"], state["turn"], event)
            turn = nxt
        print("ok", state["fen"])
    finally:
        httpd.shutdown()
        match.close()


if __name__ == "__main__":
    main()
