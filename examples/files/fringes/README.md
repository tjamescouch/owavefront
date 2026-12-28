# The fringes move by 2πα

Behind the tube the two halves of the packet interfere. The flux in the tube,
which the particle never reaches, adds 2πα to the phase between them, so the
fringes slide sideways as α grows, and a whole flux quantum puts them back where
they were.

There is no program of its own here: the example runs the repo's solver,
[`sel/setup.sel`](../../../sel/setup.sel) and
[`sel/schrodinger.sel`](../../../sel/schrodinger.sel), with `nz = 1`, nine times,
changing only `alpha`.

```
python examples/files/fringes/run.py          # about 35 s; writes fringes.png
```

<img src="fringes.png" width="900" alt="Left: the density behind the tube summed over 4 < x < 9, against y, for flux 0, 1/4, 1/2 and 3/4: the central fringe moves sideways; the flux 1 points lie on the flux 0 curve. Right: the phase read off each run against the flux, on the line phase = flux">

**How the phase is read.** In the window 4 < x < 9, |y| < 4 the density is
I = A + C cos φ + S sin φ. A, C and S are fixed from the runs at α = 0, 1/4 and
1/2 (so those three phases are 0, 1/4 and 1/2 turn by construction). For every
other run the weights of C and S are fitted by least squares and φ is read off
from them.
The same reading is done on the partial-wave densities, which do not use the
grid, the gauge cut or the time steps.

**Size.** 192 × 216 cells in a 32 × 36 box, dt = 0.005, 380 steps to t = 1.9,
absorbing edges off, as in the tests' comparisons with theory. Nine 2D solves,
six at a time.

**What is checked** (numbers from the last run):

| α | phase from SEL (turns) | from the partial waves | not fitted by the cos/sin model (SEL) |
| --- | --- | --- | --- |
| 0.125 | 0.125000 (error 4e-10) | 0.125000 (error 4e-8) | 2.5e-6 |
| 0.375 | 0.375000 (error 7e-10) | 0.375000 (error 3e-8) | 2.6e-6 |
| 0.625 | 0.625000 (error 3e-9) | 0.625000 (error 4e-8) | 6.0e-6 |
| 0.75 | 0.750000 (error 5e-9) | 0.750000 (error 2e-7) | 9.0e-6 |
| 0.875 | 0.875000 (error 3e-9) | 0.875000 (error 4e-8) | 5.8e-6 |
| 1 | 1 ≡ 0 (error 0) | 1 ≡ 0 (error 6e-10) | 2e-15 |

The fitted amplitude is 1.00000 in every row. The run asserts an error under
2e-3 turns and amplitude within 1e-2 of 1, the test suite's bounds; the measured
values are far inside them.

* The window density itself agrees with the partial waves to
  max |I<sub>SEL</sub> − I<sub>ref</sub>| / max I<sub>ref</sub> between **2.4e-4 and 4.7e-4**
  over the nine fluxes (asserted under 1e-3).
* **A whole quantum.** At α = 1 the window density equals α = 0 to
  **4.5e-15** of its peak. Read this with care: in this gauge α enters only as
  cos(2πα) and sin(2πα) on the gate, which at α = 1 are 1 and −2.4e-16, so the
  SEL side of this check is close to automatic. The partial waves, where α = 1
  shifts every m by one and the sum is cut off at |m| ≤ 100, give the same
  fringes independently (phase 1 turn to 6e-10).
* The tiny unfitted remainder (≤ 1e-5, the same size in the partial waves) says
  that at t = 1.9 the window density is a pure first harmonic in α: paths that wind
  twice round the tube do not show at this level.
