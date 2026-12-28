# owavefront

A 3D time-dependent Schrödinger solver written in [SEL](https://github.com/tjamescouch/sel),
drawn as a point cloud of probability density on black. The first film is the
Aharonov–Bohm effect: a wave packet splits around a flux tube it can never enter,
and the flux still moves the fringes behind it.

**[Watch it](https://tjamescouch.github.io/owavefront/)**: solved live on your GPU.
[No flux](https://tjamescouch.github.io/owavefront/?run=flux-0) ·
[full 3D](https://tjamescouch.github.io/owavefront/?run=full-3d) (needs a fast GPU)

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py            # solves the film once (about 3 min on an M3 Ultra), then shows it
.venv/bin/python run.py --flux 0   # the same packet with no flux
.venv/bin/pytest -s                # the checks
```

**[Examples](examples/README.md)**: a small gallery, each picture drawn from a SEL solve
and checked against an independent answer (partial waves, Bessel functions, a free Gaussian).

Drag to orbit, scroll to zoom. The viewer is served on 127.0.0.1 only.

**In the browser.** [sel2metal](https://github.com/tjamescouch/sel2metal) compiles
`sel/schrodinger.sel`, the same file the tests check, to WebGPU:

```sh
SEL2METAL=/path/to/sel2metal .venv/bin/python live.py    # writes viewer/live/
```

It needs a sel2metal whose `emit --target wgsl` has `--plan`. The default page solves
in 2D and spreads the points along the tube by the exact free Gaussian, which for a
straight tube is the 3D answer; `full-3d` solves all three dimensions. `check.html`
compares the browser's wave with SEL's. A browser without WebGPU plays the film.

| File | What it is |
| --- | --- |
| `sel/schrodinger.sel` | the dynamics: plain time-stepping, no optimisation (`nz = 1` gives 2D) |
| `sel/setup.sel` | its tables and first state: grid, propagators, flux tube, edges, packet |
| `sel/live.sel` | what the web page asks for each step |
| `sel/ground.sel` | the ground state on a ring around the tube, as a variational problem |
| `owave.py` | runs the solver, and stops it at the first step where probability drifts |
| `reference.py` | independent answers (partial waves, the ring's Bessel energies), used by the tests and examples |
| `examples/` | the gallery: `examples/files/make_images.py` regenerates and checks every picture |
| `run.py`, `viewer/film.html` | export the film and show it |
| `live.py`, `viewer/index.html` | compile the solver for the browser and run it there |

**Probability.** The edges absorb, so what is left in the box falls as the packet
leaves. The quantity held at 1, at every step, is inside + absorbed.

**What is checked.** The fringe phase is 2πα; a whole flux quantum changes nothing;
at half a quantum the axis is dark; the 2D wave matches the partial-wave solution;
3D reduces to 2D for a straight tube; ground-state energies match Bessel functions
of order |m − α|.
