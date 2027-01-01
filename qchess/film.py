"""Demo / film mode: exhibition physics and a labelled engine match, drawn by the same viewer."""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import threading
import time

import chess

from qchess.match import Match
from qchess.server import serve

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = pathlib.Path("/opt/cursor/artifacts")
OUT = ROOT / "artifacts" / "chess"


def _chrome_shots(url, frames_dir, shots):
    frames_dir.mkdir(parents=True, exist_ok=True)
    script = f"""
import {{openChrome}} from {json.dumps((ROOT / 'tests' / 'chrome.mjs').as_uri())};
import {{writeFileSync}} from 'node:fs';
const chrome = await openChrome();
const page = await chrome.open({json.dumps(url)}, {{width: 1280, height: 800}});
await page.until('window.quantumChess && window.quantumChess.state', 40);
const shots = {json.dumps(shots)};
for (const s of shots) {{
  if (s.path) {{
    await page.run('fetch(' + JSON.stringify(s.path) + ', {{method:"POST", headers:{{"content-type":"application/json"}}, body: JSON.stringify(' + JSON.stringify(s.body || {{}}) + ')}}).then(r => r.json())');
    await page.send('Page.reload');
    await page.until('window.quantumChess && window.quantumChess.state', 20);
  }}
  await new Promise(r => setTimeout(r, s.wait || 700));
  writeFileSync({json.dumps(str(frames_dir))} + '/' + s.name, await page.shot());
}}
await page.close();
await chrome.close();
console.log('shots', shots.length);
"""
    r = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, timeout=240)
    if r.returncode != 0:
        raise RuntimeError(r.stderr or r.stdout)


def _encode(frames_dir, stem):
    ART.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    mp4 = OUT / f"{stem}.mp4"
    gif = OUT / f"{stem}.gif"
    pngs = sorted(frames_dir.glob("frame-*.png"))
    if not pngs:
        raise RuntimeError("no frames")
    subprocess.run(["ffmpeg", "-y", "-framerate", "2", "-i", str(frames_dir / "frame-%03d.png"),
                    "-vf", "scale=960:-2", str(mp4)], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(mp4), "-vf", "fps=2,scale=640:-1:flags=lanczos", str(gif)],
                   check=True, capture_output=True)
    shutil.copy(pngs[0], ART / f"{stem}-start.png")
    shutil.copy(pngs[len(pngs) // 2], ART / f"{stem}-mid.png")
    shutil.copy(pngs[-1], ART / f"{stem}-end.png")
    shutil.copy(mp4, ART / f"{stem}.mp4")
    shutil.copy(gif, ART / f"{stem}.gif")
    return {"mp4": str(mp4), "gif": str(gif),
            "screenshots": [str(ART / f"{stem}-start.png"), str(ART / f"{stem}-mid.png"), str(ART / f"{stem}-end.png")]}


def render_demo(kind="exhibition", seed=1, labels="standard", white=None, black=None, plies=8):
    white = white or {"kind": "stockfish", "name": "von Neumann", "elo": 2000}
    black = black or {"kind": "stockfish", "name": "Tao", "elo": 2000}
    match = Match(white=white, black=black, seed=seed, labels=labels)
    httpd = serve(match, port=8777)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.3)
    frames = OUT / "frames-match"
    if frames.exists():
        shutil.rmtree(frames)
    frames.mkdir(parents=True)
    shots = [{"name": "frame-000.png", "wait": 900}]
    n = 1
    try:
        shots.append({"name": f"frame-{n:03d}.png", "path": "/api/split",
                      "body": {"a": "b1c3", "b": "b1a3"}, "wait": 800})
        n += 1
        shots.append({"name": f"frame-{n:03d}.png", "path": "/api/measure", "body": {}, "wait": 800})
        n += 1
        for _ in range(plies):
            shots.append({"name": f"frame-{n:03d}.png", "path": "/api/engine", "body": {}, "wait": 900})
            n += 1
        _chrome_shots("http://127.0.0.1:8777/", frames, shots)
        paths = _encode(frames, "quantum-chess-demo")
        paths["fen"] = match.board.classical.fen()
        paths["white"] = match.white.name
        paths["black"] = match.black.name
        paths["plies"] = match.plies
        return paths
    finally:
        httpd.shutdown()
        if getattr(httpd, "live", None):
            httpd.live.stop()
        match.close()
