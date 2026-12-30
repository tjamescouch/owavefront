"""Put the GitHub Pages site together from what live.py, repl.py and run.py wrote.

    python site.py                 # writes _site/
    python site.py --out DIR

It copies the viewer pages (index.html solves live, film.html plays the film,
repl.html, check.html) with viewer/live/, viewer/repl/, viewer/golf/ (quantum golf,
from examples/golf/golf.py) and every finished film in
viewer/film/, and lists those films in film/films.json for the settings popup.
The recorded clip (examples/files/film.mp4) goes in as film.mp4.
It refuses if a piece the pages load is missing, so a half-built site is never
published. .github/workflows/pages.yml runs it on every push to main.
"""
import argparse
import json
import pathlib
import shutil

import live

HERE = pathlib.Path(__file__).parent
VIEWER = HERE / "viewer"
PAGES = ["index.html", "film.html", "repl.html", "check.html",
         "solver.mjs", "view.mjs", "repl.mjs", "settings.mjs"]
CLIP = HERE / "examples" / "files" / "film.mp4"     # recorded from film.html, see the README
REPL = ["sel2metal.mjs", "sel2metal-wasm.mjs", "sel2metal-wasm.wasm", "THIRD-PARTY-NOTICES.md",
        "program.sel", "check.bin", "check.json"]
GOLF = ["index.html", "game.mjs", "field.mjs", "rules.mjs", "watch.mjs", "odds.mjs", "meta.json", "tables.bin"]


def build(out):
    missing = [f"viewer/{p}" for p in PAGES if not (VIEWER / p).exists()]
    missing += [] if CLIP.exists() else ["examples/files/film.mp4"]
    missing += [f"viewer/live/{r}/meta.json (live.py)" for r in live.RUNS
                if not (VIEWER / "live" / r / "meta.json").exists()]
    missing += [f"viewer/repl/{f} (repl.py)" for f in REPL if not (VIEWER / "repl" / f).exists()]
    missing += [f"viewer/golf/{f} (examples/golf/golf.py)" for f in GOLF
                if not (VIEWER / "golf" / f).exists()]
    films = sorted(d.name for d in (VIEWER / "film").glob("*")
                   if d.is_dir() and not d.name.endswith(".part") and (d / "meta.json").exists())
    if "flux-0.5" not in films:
        missing.append("viewer/film/flux-0.5 (run.py --solve-only)")
    if missing:
        raise SystemExit("not built yet:\n  " + "\n  ".join(missing))
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for p in PAGES:
        shutil.copy(VIEWER / p, out / p)
    for d in ("live", "repl", "golf"):
        shutil.copytree(VIEWER / d, out / d)
    for f in films:
        shutil.copytree(VIEWER / "film" / f, out / "film" / f)
    (out / "film" / "films.json").write_text(json.dumps(films))
    shutil.copy(CLIP, out / "film.mp4")
    (out / ".nojekyll").write_text("")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"{out}: {size / 1e6:.1f} MB; live runs {', '.join(live.RUNS)}; films {', '.join(films)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=pathlib.Path, default=HERE / "_site")
    build(ap.parse_args().out.resolve())
