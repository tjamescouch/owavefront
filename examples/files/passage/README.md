# The packet passing the tube, frame by frame

The same Aharonov–Bohm setup as the film, at half a flux quantum, drawn as six
frames from t = 0 to t = 1.9. The packet's wavefronts are curved so that its two
halves converge behind the tube; the dark line along the axis behind it is the
half quantum. Each frame is held to the partial-wave solution at that time.

There is no program of its own here: the example runs the repo's solver,
[`sel/setup.sel`](../../../sel/setup.sel) and
[`sel/schrodinger.sel`](../../../sel/schrodinger.sel), with `nz = 1`, through
[`owave.evolve`](../../../owave.py), which checks the probability ledger at every
step. Each frame is one call of

```math
\begin{aligned}
\mathrm{advance}(\mathit{q0})&=(q_{\mathrm{steps}},\ \mathrm{inside},\ \mathrm{taken}) \\
q_t&=\mathrm{unitary}\big(\mathrm{damp}(q_{t-1})\big),\qquad t=0,\dots,\mathrm{steps},\qquad q_0=\mathit{q0} \\
\mathrm{inside}_t&=\mathrm{prob}(q_t),\qquad \mathrm{taken}_t=\mathrm{prob}(q_t)-\mathrm{prob}\big(\mathrm{damp}(q_t)\big)
\end{aligned}
```

```sel
advance(q0) = (q[steps], inside, taken)
  where q[t: 0..steps] = unitary(damp(q[t-1]))
        q[0] = q0
        inside[t: 0..steps] = prob(q[t])
        taken[t: 0..steps] = prob(q[t]) - prob(damp(q[t]))
```

with `steps = 76`.

```
python examples/files/passage/run.py          # about 15 s; writes passage.png
```

<img src="passage.png" width="760" alt="Six frames of the density at t = 0, 0.38, 0.76, 1.14, 1.52 and 1.9: a packet comes in from the left, wraps round the tube, and its halves cross behind it with a dark line on the axis; each frame is labelled with its error against the partial waves">

Each frame is scaled to its own peak (square-root tone). The dotted rings are
1.8 < r < 9, where the comparison is made.

**Size.** 192 × 216 cells in a 32 × 36 box, dt = 0.005, 380 steps, absorbing edges
off, as in the tests' comparisons with theory. Smaller and shorter than the film
(176 × 154 × 56 cells in 3D, 680 steps).

**What is checked** against the partial-wave solution in
[`reference.py`](../../../reference.py), ‖ψ<sub>SEL</sub> − ψ<sub>ref</sub>‖ / ‖ψ<sub>ref</sub>‖ on 1.8 < r < 9
(bound 1.5e-3):

| t | 0 | 0.38 | 0.76 | 1.14 | 1.52 | 1.90 |
| --- | --- | --- | --- | --- | --- | --- |
| error | 8.2e-9 | 5.2e-5 | 5.5e-4 | 1.22e-3 | 1.23e-3 | 1.09e-3 |

The error grows while the packet is wrapping round the tube and is largest
there; at t = 0 it only measures how well the reference represents the
starting packet. Probability, inside + absorbed − 1, stayed within 5.2e-13 at
every frame.
