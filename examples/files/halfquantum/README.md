# Half a flux quantum: a dark line behind the tube

A packet is sent at an impenetrable tube holding magnetic flux. The particle
never touches the field, which is all inside the tube, yet behind the tube
the two halves of the packet that went round either side meet with a phase
difference of 2πα. At α = 1/2 that difference is π, and the axis behind the
tube goes dark.

```math
i\,\partial_t\psi=-\tfrac12(\nabla-i\mathbf A)^2\psi+V\psi,\qquad \oint\mathbf A\cdot d\mathbf l=2\pi\alpha
```

There is no program of its own here: the example runs the repo's solver,
[`sel/setup.sel`](../../../sel/setup.sel) and
[`sel/schrodinger.sel`](../../../sel/schrodinger.sel), through
[`owave.py`](../../../owave.py), with `nz = 1` (2D). The flux enters only as a
gate on the kinetic step in y:

```math
\mathrm{gate}_{ij}=\begin{cases}1&x_i\gt0\ \text{and}\ y_j\gt0\\ 0&\text{otherwise}\end{cases},\qquad G_c=\cos(2\pi\alpha\,\mathrm{gate}),\qquad G_s=\sin(2\pi\alpha\,\mathrm{gate})
```

```sel
gate[i, j] = (x[i] > 0) * (y[j] > 0) * 1.0
Gc = cos(2 pi alpha gate)
Gs = sin(2 pi alpha gate)
```

```
python examples/files/halfquantum/run.py          # about 30 s; writes halfquantum.png
```

<img src="halfquantum.png" width="900" alt="Left and middle: the density behind the tube at t = 1.9 for no flux and half a quantum; with half a quantum a dark line runs along the axis. Right: the density on the line x = 6.55 against y, SEL as lines and the partial waves as crosses; at flux 1/2 it falls almost to zero on the axis">

Without flux (left) the axis behind the tube is the brightest fringe; with half
a quantum (middle) it is dark. The right panel is the cut along the dotted line:
SEL as lines, the partial-wave solution as crosses.

**Size.** The 2D grid the tests use for every comparison with theory: 192 × 216
cells in a 32 × 36 box, dt = 0.005, 380 steps to t = 1.9, absorbing edges off
(theory has none), stopped before anything comes back from the walls. Two
solves, run side by side.

**What is checked** (numbers from the last run):

* Against the independent partial-wave solution in [`reference.py`](../../../reference.py)
  (polar coordinates, the flux as m → m − α, each partial wave evolved exactly, no
  grid in x and y, no time steps), on the ring 1.8 < r < 9 at t = 1.9:
  ‖ψ<sub>SEL</sub> − ψ<sub>ref</sub>‖ / ‖ψ<sub>ref</sub>‖ = **1.10e-3** at α = 0 and
  **1.09e-3** at α = 1/2 (bound 1.5e-3, the test suite's).
* Behind the tube at α = 1/2 the stored wave is even in y to
  max |ψ(y) − ψ(−y)| / max |ψ| = **9.5e-13**. Crossing the cut on y = 0 flips the
  sign of ψ in this gauge, so the physical wave is odd and vanishes on the axis.
* The grid has no row on y = 0, so the darkness is measured half a cell off the
  axis: the peak density there, in the window 4 < x < 9, is **0.050** of what it is
  with no flux (bound 0.1).
* Probability: inside + absorbed = 1 to within 1e-11 in both runs (with the edges
  off nothing is absorbed).
