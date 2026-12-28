# The owavefront example gallery

[owavefront](../README.md) solves the time-dependent Schrödinger equation in
[SEL](https://github.com/tjamescouch/sel). Each example below runs the repo's own
programs, [`sel/setup.sel`](../sel/setup.sel) and
[`sel/schrodinger.sel`](../sel/schrodinger.sel) (the dynamics) or
[`sel/ground.sel`](../sel/ground.sel) (the ring's ground state), changing only
their data: the solver is not copied into any folder. A folder holds `run.py`
(`setup` / `solve` / `check` / `draw`), a `README.md` with the story, what was
checked and the measured numbers, one picture drawn from the solved program, and
a `reference.py` only when the example needs an independent answer the repo's
[`reference.py`](../reference.py) does not already give.

Every check is against something that is not the SEL solver: the partial-wave
solution (polar coordinates, no grid in x and y, no time steps), Bessel
functions, or a closed-form free Gaussian. Each run fails if its check fails.

The solves are smaller than the film (2D, or 24 cells along z instead of 56) so
that the whole gallery regenerates in a few minutes:

```
.venv/bin/python examples/files/make_images.py        # every picture, each checked; about 2 min on an M3 Ultra
```

<table>
<tr>
<td align="center" width="180"><a href="files/passage/README.md"><img src="files/passage/passage.png" width="170"><br><sub><b>passage</b></sub></a></td>
<td align="center" width="180"><a href="files/halfquantum/README.md"><img src="files/halfquantum/halfquantum.png" width="170"><br><sub><b>halfquantum</b></sub></a></td>
<td align="center" width="180"><a href="files/fringes/README.md"><img src="files/fringes/fringes.png" width="170"><br><sub><b>fringes</b></sub></a></td>
<td align="center" width="180"><a href="files/tube3d/README.md"><img src="files/tube3d/tube3d.png" width="170"><br><sub><b>tube3d</b></sub></a></td>
<td align="center" width="180"><a href="files/ring/README.md"><img src="files/ring/ring.png" width="170"><br><sub><b>ring</b></sub></a></td>
</tr>
</table>

| Example | What it shows | Checked against | Measured |
| --- | --- | --- | --- |
| [passage](files/passage/README.md) | the packet passing the tube at half a quantum, six frames from t = 0 to 1.9 | partial waves at each frame | relative error 8.2e-9 to 1.23e-3 |
| [halfquantum](files/halfquantum/README.md) | half a flux quantum darkens the axis behind the tube | partial waves; the wave's symmetry | 1.09e-3; axis density 0.050 of no flux |
| [fringes](files/fringes/README.md) | the fringes move by 2πα; a whole quantum moves them back | the Aharonov–Bohm phase 2πα; partial waves | phase within 5e-9 turns; window density within 4.7e-4 |
| [tube3d](files/tube3d/README.md) | the full 3D solve is the 2D answer times a free Gaussian along the tube | free Gaussian; partial waves | 7.5e-4 (the box walls); 2.4e-4 |
| [ring](files/ring/README.md) | a ring's ground-state energy moves with flux it never meets, and changes hands at 1/2 | Bessel functions of order \|m − α\| | 1.2e-14 over 21 fluxes |

The numbers are from the last run of each example on an M3 Ultra; each
example's README says what was measured, on what grid, and what it does not
show.
