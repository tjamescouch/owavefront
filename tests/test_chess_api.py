"""HTTP API: clock fields, animation frames, Dirac kets."""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

from qchess.clock import start
from qchess.match import Match
from qchess.server import serve


def _get(url):
    with urllib.request.urlopen(url) as r:
        return json.loads(r.read())


def _post(url, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def _serve(match):
    httpd = serve(match, port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address
    httpd.base = f"http://{host}:{port}"
    return httpd, httpd.base


def test_state_without_clock_has_null_clock_and_kets():
    match = Match(seed=1)
    httpd, base = _serve(match)
    try:
        snap = _get(base + "/api/state")
        print("no-clock keys", sorted(snap))
        print("clock", snap["clock"], "animation", snap["animation"], "nkets", len(snap["kets"]))
        assert snap["clock"] is None
        assert snap["animation"] is None
        assert len(snap["kets"]) == 32
        assert all("terms" in k and "collapsed" in k for k in snap["kets"])
        collapsed = sum(1 for k in snap["kets"] if k["collapsed"])
        print("collapsed at start", collapsed)
        assert collapsed == 32
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_state_clock_fields_and_flag():
    clock = start(1.0, 0.0, now=time.monotonic(), turn="white")
    match = Match(seed=1, clock=clock)
    httpd, base = _serve(match)
    try:
        snap = _get(base + "/api/state")
        print("clock start", snap["clock"])
        assert snap["clock"]["running"] == "white"
        assert snap["clock"]["increment"] == 0.0
        assert 0 < snap["clock"]["white"] <= 1.0
        assert snap["clock"]["black"] == 1.0
        assert snap["clock"]["flag"] is None
        time.sleep(1.15)
        flagged = _get(base + "/api/state")
        print("clock flagged", flagged["clock"], "over", flagged["over"], "result", flagged["result"], "event", flagged["event"])
        assert flagged["clock"]["flag"] == "white"
        assert flagged["clock"]["white"] == 0
        assert flagged["over"] is True
        assert flagged["result"] == "0-1"
        assert flagged["event"]["kind"] == "flag"
        code, body = _post(base + "/api/move", {"uci": "e2e4"})
        print("move after flag", code, body)
        assert code == 400
        assert "lost on time" in body["error"]
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_clock_switches_after_committed_move():
    match = Match(seed=1, clock="10+5")
    httpd, base = _serve(match)
    try:
        before = _get(base + "/api/state")
        code, after = _post(base + "/api/move", {"uci": "e2e4"})
        print("before", before["clock"])
        print("after move", code, after.get("clock"), after.get("turn"), after.get("event"))
        assert code == 200
        assert after["clock"]["increment"] == 5.0
        # A committed ply gives Black the move; a silent miss leaves White running.
        if after["turn"] == "black":
            assert after["clock"]["running"] == "black"
            assert after["clock"]["white"] > before["clock"]["white"] - 1.0
        else:
            assert after["clock"]["running"] == "white"
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_split_exposes_kets_and_animation_frames():
    match = Match(seed=3)
    httpd, base = _serve(match)
    try:
        code, snap = _post(base + "/api/split", {"a": "b1c3", "b": "b1a3"})
        flying = [k for k in snap["kets"] if not k["collapsed"]]
        print("split status", code, "event", snap.get("event"))
        print("open kets", flying)
        print("animation frames", None if not snap.get("animation") else len(snap["animation"]["frames"]),
              "kind", None if not snap.get("animation") else snap["animation"]["kind"])
        assert code == 200
        assert snap["animation"]["kind"] == "split"
        assert len(snap["animation"]["frames"]) >= 2
        frame = snap["animation"]["frames"][0]
        assert "psi_re" in frame and "psi_im" in frame and "kets" in frame
        assert flying, snap["kets"]
        terms = flying[0]["terms"]
        norm = sum(t["re"] ** 2 + t["im"] ** 2 for t in terms)
        print("split terms", [(t["square"], t["re"], t["im"], t["p"]) for t in terms], "norm", norm)
        assert len(terms) >= 2
        assert 0.7 < norm <= 1.01
        live = _get(base + "/api/state")
        assert live["animation"] is None
        assert any(not k["collapsed"] for k in live["kets"])
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_live_wave_seq_advances_while_idle():
    match = Match(seed=1)
    httpd, base = _serve(match)
    try:
        a = _get(base + "/api/wave")
        time.sleep(0.45)
        b = _get(base + "/api/wave")
        delta = sum(abs(x - y) for x, y in zip(a["psi_re"], b["psi_re"]))
        print("idle wave seq", a["seq"], "->", b["seq"], "L1", delta, "nglyphs", len(b["glyphs"]))
        assert b["seq"] > a["seq"]
        assert delta > 0.5
        assert len(b["psi_re"]) == a["nx"] * a["ny"]
        assert "kets" in b and "glyphs" in b
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_live_wave_advances_during_move():
    match = Match(seed=1)
    httpd, base = _serve(match)
    frames = []
    stop = threading.Event()

    def poll():
        last = None
        while not stop.is_set():
            wave = _get(base + "/api/wave")
            if wave["seq"] != last:
                frames.append(wave)
                last = wave["seq"]
            time.sleep(0.03)

    thread = threading.Thread(target=poll, daemon=True)
    thread.start()
    try:
        time.sleep(0.1)
        code, snap = _post(base + "/api/move", {"uci": "e2e4"})
        time.sleep(0.15)
        stop.set()
        thread.join(timeout=2)
        print("move live status", code, "event", snap.get("event"), "published", len(frames),
              "seq", frames[0]["seq"] if frames else None, "->", frames[-1]["seq"] if frames else None)
        assert code == 200
        assert len(frames) >= 3
        mid = frames[len(frames) // 2]["psi_re"]
        delta = sum(abs(x - y) for x, y in zip(frames[0]["psi_re"], mid))
        print("live flight L1 delta", delta)
        assert delta > 1.0
    finally:
        stop.set()
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()


def test_move_animation_frames_change():
    match = Match(seed=1)
    httpd, base = _serve(match)
    try:
        code, snap = _post(base + "/api/move", {"uci": "e2e4"})
        frames = snap["animation"]["frames"]
        print("move status", code, "event", snap.get("event"), "nframes", len(frames),
              "seconds", snap["animation"]["seconds"])
        assert code == 200
        assert snap["animation"]["kind"] == "flight"
        assert len(frames) >= 2
        a = frames[0]["psi_re"]
        b = frames[len(frames) // 2]["psi_re"]
        delta = sum(abs(x - y) for x, y in zip(a, b))
        print("mid-flight L1 delta", delta)
        assert delta > 1.0
        assert len(frames[0]["psi_re"]) == snap["nx"] * snap["ny"]
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()
