"""Regenerate every example's picture.

Runs each example's run.py with this interpreter and checks that it exits cleanly (its
checks passed) and that its image (<example>/<example>.png) exists and was rewritten.
Exits non-zero if any run fails or leaves its image missing.

    python examples/files/make_images.py              # all of them, about 2 minutes on an M3 Ultra
    python examples/files/make_images.py ring fringes # just some
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent          # examples/files
EXAMPLES = ["passage", "halfquantum", "fringes", "tube3d", "ring"]

picked = [a for a in sys.argv[1:] if a in EXAMPLES] or EXAMPLES
unknown = [a for a in sys.argv[1:] if a not in EXAMPLES]
if unknown:
    raise SystemExit(f"unknown example(s) {unknown}; choose from {EXAMPLES}")

failures, t0 = [], time.time()
for name in picked:
    img = ROOT / name / f"{name}.png"
    before = img.stat().st_mtime if img.exists() else None
    t = time.time()
    r = subprocess.run([sys.executable, str(ROOT / name / "run.py")], capture_output=True, text=True)
    wrote = img.exists() and (before is None or img.stat().st_mtime > before)
    ok = r.returncode == 0 and wrote
    print(f"{name:<12} {'ok' if ok else 'FAILED':<7} {time.time() - t:6.1f} s   "
          + (f"{img.relative_to(ROOT)}  {img.stat().st_size / 1e3:.0f} kB" if wrote else "no image"), flush=True)
    if not ok:
        failures.append(name)
        for line in (r.stdout + r.stderr).strip().splitlines()[-6:]:
            print(f"    | {line}")

if failures:
    raise SystemExit(f"\n{len(failures)} example(s) left no image: {', '.join(failures)}")
print(f"\nall {len(picked)} images in place ({time.time() - t0:.0f} s)")
