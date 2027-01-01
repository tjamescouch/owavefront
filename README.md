# owavefront

[![The flux-0.5 film: a wave packet splits around the flux tube and fringes form behind it, with a dark line on the axis](examples/files/film.gif)](examples/files/film.mp4)

*Recorded from the precomputed full 3D SEL solve (flux 0.5), the same film the page plays
when WebGPU isn't available. It is `viewer/film.html` with its default settings (400,000
points), captured frame by frame in headless Chrome and encoded with ffmpeg; slowed to
0.75× (9.5 s) with a slow orbit added by dragging. Between solved frames the page blends
neighbouring frames, as it does when you watch it. [mp4](examples/files/film.mp4) (960×540,
1.4 MB) · [play the film in your browser](https://tjamescouch.github.io/owavefront/film.html)*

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
node --test tests/viewer.test.mjs  # the pages, in headless Chrome (Node 22 or later)
```

**[Examples](examples/README.md)**: a small gallery, each picture drawn from a SEL solve
and checked against an independent answer (partial waves, Bessel functions, a free Gaussian).

**[Quantum golf](https://tjamescouch.github.io/owavefront/golf/)**: one hole, played with the
wave ([how it works](examples/golf/README.md)).

Drag to orbit, scroll (or pinch) to zoom. **S** opens the settings: which run, live
solve or film, how many points, brightness. They are kept in the browser, and `?run=`
in the address wins. Esc or S closes them. A one-line caption says what
you are looking at, then fades; nothing else is on the screen, unless a run or
a film cannot be shown: then the page says why.

`run.py` serves the film from your own machine on 127.0.0.1 only. The public site is
built and published by GitHub Actions (below), not from this machine.

**In the browser.** The WebGPU path is [sel2metal](https://github.com/tjamescouch/sel2metal)'s
WGSL backend (`sel2metal emit --target wgsl --plan`, and its WebAssembly module for the
REPL); this repository does not have its own WebGPU compiler and should not grow one.
sel2metal compiles `sel/schrodinger.sel`, the same file the tests check, to WebGPU:

```sh
SEL2METAL=/path/to/sel2metal .venv/bin/python live.py    # writes viewer/live/
```

It needs a sel2metal whose `emit --target wgsl` has `--plan`. The default page solves
in 2D and spreads the points along the tube by the exact free Gaussian, which for a
straight tube is the 3D answer; `full-3d` solves all three dimensions. `check.html`
compares the browser's wave with SEL's. A browser without WebGPU, or one that loses its GPU during a run, plays the film.

**The REPL.** `viewer/repl.html` is an editor next to the point cloud. Edit the whole
program (the numbers, `setup.sel`, `schrodinger.sel`, `live.sel`), press Ctrl+Enter
(Cmd+Enter), and it is compiled in the tab and played. That uses sel2metal's
WebAssembly build: everything the step reads that does not depend on the state is
computed once in float64, and the step itself is compiled to WGSL and runs in float32
on the GPU. The program is kept in the browser; Reset brings back the film's.

```sh
# in sel2metal: make WASM=1 web   (needs emscripten and Eigen)
SEL2METAL_WEB=/path/to/sel2metal/web .venv/bin/python repl.py   # writes viewer/repl/
```

It needs a sel2metal web module with `emit` (sel2metal PR #87, on top of #86).
`check.html?run=repl` compiles the REPL's starting program the way the REPL does and
compares it with SEL's float64 answer, like the other runs.

**The site.** `.github/workflows/pages.yml` builds it on every push to main and
publishes it to GitHub Pages: it builds sel2metal (pinned commit) natively and as
WebAssembly, runs `live.py`, `repl.py`, `examples/golf/golf.py` and `run.py --solve-only` for both films, then
`site.py` puts `viewer/` and their output in `_site/`, with the recorded clip as `film.mp4`. The SEL solves are slow on a
hosted runner, so each is cached until `sel/`, `owave.py` or its script changes. Pull
requests build the site without publishing it. To build the same site here:

```sh
# after live.py, repl.py, examples/golf/golf.py --build-only and run.py --solve-only (and --flux 0) as above
.venv/bin/python site.py          # writes _site/
```

| File | What it is |
| --- | --- |
| `sel/schrodinger.sel` | the dynamics: plain time-stepping, no optimisation (`nz = 1` gives 2D) |
| `sel/setup.sel` | its tables and first state: grid, propagators, flux tube, edges, packet |
| `sel/live.sel` | what the web page asks for each step |
| `sel/ground.sel` | the ground state on a ring around the tube, as a variational problem |
| `owave.py` | runs the solver, and stops it at the first step where probability drifts |
| `reference.py` | independent answers (partial waves, the ring's Bessel energies), used by the tests and examples |
| `examples/` | the gallery: `examples/files/make_images.py` regenerates and checks every picture |
| `examples/golf/` | a small game: the solver with a golf hole's walls |
| `run.py`, `viewer/film.html` | export the film and show it |
| `examples/files/film.mp4`, `film.gif` | the clip at the top: `film.html` recorded in headless Chrome (the site serves the mp4 as `film.mp4`) |
| `live.py`, `viewer/index.html` | compile the solver for the browser and run it there |
| `repl.py`, `viewer/repl.html` | an editor that compiles the whole program in the page (`viewer/repl.mjs`) |
| `viewer/solver.mjs`, `viewer/view.mjs` | the WebGPU stepper and the point-cloud renderer both pages use |
| `viewer/settings.mjs` | the S-key settings popup on the live and film pages |
| `site.py`, `.github/workflows/pages.yml` | put the Pages site together, and build and publish it |

**Probability.** The edges absorb, so what is left in the box falls as the packet
leaves. The quantity held at 1, at every step, is inside + absorbed.

**What is checked.** The fringe phase is 2πα; a whole flux quantum changes nothing;
at half a quantum the axis is dark; the 2D wave matches the partial-wave solution;
3D reduces to 2D for a straight tube; the shipped run, edges and all, stays within 1% of theory; ground-state energies match Bessel functions
of order |m − α|.

**Specification.** Product architecture and component contracts live in [`owl/product.md`](owl/product.md) (part of the [omnicompile](https://github.com/tjamescouch/omnicompile) ecosystem).

## Quantum chess

Chess sits on top of this solver. The 8×8 board is a potential landscape on the
same cell-centred lattice as `sel/setup.sel`. Each piece is a localised
excitation of a Schrödinger field. The picture is drawn by
[`viewer/view.mjs`](viewer/view.mjs), the same point-cloud renderer as the live
page: 400,000 photon samples of `|ψ|²`, additive light, and the blue-to-white
tone map. Glyphs are a thin overlay on top of that cloud.

```sh
.venv/bin/pip install -r requirements.txt
.venv/bin/python qchess.py                         # human vs human, http://127.0.0.1:8766/
.venv/bin/python qchess.py --black stockfish@2000  # you vs Stockfish
.venv/bin/python qchess.py --white 'von Neumann' --white-engine stockfish@2000 \
    --black Tao --black-engine stockfish@2000      # engine vs engine
.venv/bin/python qchess.py --labels life           # life-board names
.venv/bin/python qchess.py --clock 10+5            # 10 minutes plus 5 seconds a ply
.venv/bin/python qchess.py --film                  # exhibition film
.venv/bin/pytest -s tests/test_chess.py tests/test_clock.py tests/test_braket.py tests/test_chess_api.py
```

The page needs WebGPU. Click a piece, then a square. Stockfish, when used,
only picks the intended classical move; the lattice decides where the packet
is found. `von Neumann` and `Tao` are labels on Stockfish at Elo 2000, not
those people playing.

The viewer keeps the stock live loop: `createView(..., {live: true})` asks
the run to advance every frame, and the chess run pulls the next field from
`/api/wave`. Resting packets keep stepping on the server so the cloud
breathes; a move publishes each flight frame into that same stream. Clocks
(`--clock 10+5`) and Dirac kets for split pieces are drawn on top of that
picture.

### How the physics works

`lattice.py` is the same Strang splitting as `sel/schrodinger.sel`: half a
potential kick, the exact sine-basis kinetic step, half a potential kick, then
the absorbing edges. On a shared free packet it matches SEL to about `1e-13`.
It exists because chess needs a potential that changes with the pieces, and
SEL's compiled flux-tube program does not. Units are `ħ = m = 1`. The ledger
holds `inside + absorbed = 1`.

A move injects momentum toward the target and deepens a well there. Other
pieces are finite Gaussian barriers, so a packet can tunnel; the transmission
is whatever the evolution produces. A split move prepares two momentum
components and a beam-splitter ridge, so amplitude sits on more than one
square. Glyphs follow the packet expectation, with extra glyphs on lobes
weighted by `|ψ|²`. Capture is an interaction vertex: the two packets form a
joint occupation table, a glowing link shows the correlation, and one Born
draw collapses both. Measurement integrates `|ψ|²` over squares (plus the
absorbed weight) and uses a seeded RNG.

Classical chess decides which intents are legal. After the wave is measured,
the piece is placed on the square where it was found.

### Approximations

This is a true lattice Schrödinger evolution of each moving excitation. It is
not a second-quantised field of identical particles, and it is not a full
many-body wavefunction on `64^N` configurations. Resting pieces stay as
packets on their squares. Entanglement is a two-quantum occupation model, not
the 4D two-particle wave. The displayed field is the sum of the living
excitations, which is a picture of distinguishable packets. Target wells and
the beam-splitter ridge are real potentials in the same equation; they are
how a move steers the wave.

## License

MIT, see [LICENSE](LICENSE).
