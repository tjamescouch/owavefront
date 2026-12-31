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
in the address wins. Esc or S closes them; nothing else is on the screen, unless a run or
a film cannot be shown: then the page says why.

`run.py` serves the film from your own machine on 127.0.0.1 only. The public site is
built and published by GitHub Actions (below), not from this machine.

**In SEL.** One time step damps the outer edges and applies symmetric potential-kinetic-potential
splitting around the $\theta = 0$ Aharonov–Bohm flux gate $G = e^{2\pi i\alpha\,\mathrm{gate}}$
($\hbar = m = 1$, $\alpha = \Phi / \Phi_0$), recording what remains in the box and what the
edges absorb:

```math
\begin{aligned}
\mathrm{unitary}(q) &= e^{-i V \Delta t / 2}\,e^{-i T_x \Delta t / 2}\,e^{-i T_z \Delta t}\,G\,e^{-i T_y \Delta t}\,G^*\,e^{-i T_x \Delta t / 2}\,e^{-i V \Delta t / 2}\,q \\
\mathrm{advance}(q_0) &= (q_{\mathrm{steps}},\ \mathrm{inside},\ \mathrm{taken}), \qquad q_t = \mathrm{unitary}\big(\mathrm{damp}(q_{t-1})\big), \qquad q_0 = q_0 \\
\mathrm{inside}_t &= \mathrm{prob}(q_t), \qquad \mathrm{taken}_t = \mathrm{prob}(q_t) - \mathrm{prob}\big(\mathrm{damp}(q_t)\big)
\end{aligned}
```

```sel
kinetic(q) = alongx(Cx, Sx, alongz(Cz, Sz, turn(Gc, -Gs, alongy(Cy, Sy, turn(Gc, Gs, alongx(Cx, Sx, q))))))
unitary(q) = turn(Vc, Vs, kinetic(turn(Vc, Vs, q)))

advance(q0) = (q[steps], inside, taken)
  where q[t: 0..steps] = unitary(damp(q[t-1]))
        q[0] = q0
        inside[t: 0..steps] = prob(q[t])
        taken[t: 0..steps] = prob(q[t]) - prob(damp(q[t]))
```

Gauge-covariant probability current $\mathbf{J} = \operatorname{Im}\!\big(\psi^*(\nabla - i\mathbf{A})\psi\big)$
and Ehrenfest expectations $\langle\mathbf{r}\rangle$, $\langle\mathbf{p} - \mathbf{A}\rangle$, and
$-\langle\nabla V\rangle$ live in `sel/observables.sel`, unwinding the branch-cut phase jump
before differentiating along $y$:

```math
\begin{aligned}
\mathbf{J}(\mathbf{r}) &= \Big(\operatorname{Im}(\psi^*\partial_x\psi),\ \operatorname{Im}\!\big((G^*\psi)^*\partial_y(G^*\psi)\big),\ \operatorname{Im}(\psi^*\partial_z\psi)\Big) \\
\mathrm{expect}(q) &= \left(\int \mathbf{r}\,|\psi|^2\,dV,\ \int \mathbf{J}(\mathbf{r})\,dV,\ -\int (\nabla V)\,|\psi|^2\,dV\right)
\end{aligned}
```

```sel
unwound(q) = turn(Gc, Gs, q)

jx(q)[i, j, k] = q[0, i, j, k] gradx(q)[1, i, j, k] - q[1, i, j, k] gradx(q)[0, i, j, k]
jy(q)[i, j, k] = u[0, i, j, k] du[1, i, j, k] - u[1, i, j, k] du[0, i, j, k]
  where u = unwound(q)
        du = grady(u)
jz(q)[i, j, k] = q[0, i, j, k] gradz(q)[1, i, j, k] - q[1, i, j, k] gradz(q)[0, i, j, k]

current(q) = [jx(q), jy(q), jz(q)]
expect(q) = (rmean(q), pmean(q), fmean(q))
```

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
compares the browser's wave with SEL's. A browser without WebGPU plays the film.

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
| `sel/observables.sel` | gauge-covariant probability current and Ehrenfest expectation observables |
| `sel/live.sel` | what the web page asks for each step |
| `sel/ground.sel` | the ground state on a ring around the tube, as a variational problem |
| `owave.py` | runs the solver and observables, and stops at the first step where probability drifts |
| `reference.py` | independent answers (partial-wave state, current, and expectations; the ring's Bessel energies), used by the tests and examples |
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

**What is checked.** The fringe phase is 2πα; shifting enclosed flux by whole flux
quanta ($\Phi \mapsto \Phi + k\Phi_0$) leaves density, current, expectations, and ring
ground-state energy invariant; at half a quantum the axis is dark; the 2D wave and its
gauge-covariant probability current $\mathbf{J} = \operatorname{Im}\!\big(\psi^*(\nabla - i\mathbf{A})\psi\big)$
match the polar partial-wave solution; Ehrenfest kinematics $\frac{d}{dt}\langle\mathbf{r}\rangle = \langle\mathbf{p} - \mathbf{A}\rangle$
and mechanical wall-impulse $\frac{d}{dt}\langle\mathbf{p} - \mathbf{A}\rangle = -\langle\nabla V\rangle$
hold (including zero transverse expectation deflection on a head-on fractional-flux packet
whose fringes shift sideways); 3D density and current reduce to 2D for a straight tube;
the shipped run, edges and all, stays within 1% of theory; ground-state energies match
Bessel functions of order |m − α|.

**Specification.** Product architecture and component contracts live in [`owl/product.md`](owl/product.md), part of the [**Thoughtscape**](https://github.com/tjamescouch/thoughtscape) studio and engine ecosystem.

## License

MIT, see [LICENSE](LICENSE).
