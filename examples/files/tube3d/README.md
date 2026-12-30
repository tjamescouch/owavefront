# The 3D solve, and why the browser can solve in 2D

The film is solved in three dimensions. With a straight tube along z nothing
in the problem depends on z, so the wave should be the 2D answer across the
tube times a free Gaussian along it. This example solves the full 3D problem
and checks both halves of that statement, which is what lets the web page solve
in 2D and spread the points along the tube by the exact free Gaussian.

There is no program of its own here: the example runs the repo's solver,
[`sel/setup.sel`](../../../sel/setup.sel) and
[`sel/schrodinger.sel`](../../../sel/schrodinger.sel), once with `nz = 24` and
once with `nz = 1`. The kinetic step along z is one more factor in

```math
\mathrm{kinetic}(q)=(C_x-iS_x)\,(C_z-iS_z)\,(G_c+iG_s)\,(C_y-iS_y)\,(G_c-iG_s)\,(C_x-iS_x)\;q,\qquad q=\mathrm{Re}\,\psi+i\,\mathrm{Im}\,\psi
```

```sel
kinetic(q) = alongx(Cx, Sx, alongz(Cz, Sz, turn(Gc, -Gs, alongy(Cy, Sy, turn(Gc, Gs, alongx(Cx, Sx, q))))))
```

```
python examples/files/tube3d/run.py          # about 40 s; writes tube3d.png
```

<img src="tube3d.png" width="900" alt="Left: a point cloud of 40,000 draws from the 3D density at t = 1.9 around a wireframe tube, with a dark gap on the axis behind it. Right: the density along z, SEL as circles on the free Gaussian curves at t = 0 and t = 1.9">

The cloud is 40,000 points drawn at random from the solved 3D density at
t = 1.9 (flux 1/2), restricted to −9 < x < 11, |y| < 8, |z| < 5. On the right,
the 3D density summed over x and y, against the free Gaussian.

**Size.** 192 × 216 × 24 cells in a 32 × 36 × 14 box, dt = 0.005, 380 steps to
t = 1.9, absorbing edges off. The film is 176 × 154 × 56 in a 32 × 28 × 14 box
with absorbing edges, for 680 steps; this keeps the 2D grid the tests compare
with theory and uses fewer cells along z.

**What is checked** (numbers from the last run):

* **Against the free Gaussian** (this folder's [`reference.py`](reference.py),
  closed form, width s<sub>z</sub>√(1 + (t / 2s<sub>z</sub>²)²)): the density along z, as
  max |difference| / max, is **6.6e-6** at t = 0 and **7.5e-4** at t = 1.9
  (asserted under 1e-5 and 2e-3). The t = 1.9 figure is the box, not the solver:
  the free Gaussian has no walls, the box has hard ones at z = ±7. A separate
  numpy check of the same 1D sine-basis propagation (not part of run.py) gave
  7.5e-4 with walls at ±7 and 24 cells, and 2.7e-6 with walls at ±10 and 57 cells.
* **Against the partial waves** ([`reference.py`](../../../reference.py) at the
  repo root): the 3D density summed over z, on 1.8 < r < 9, as max |difference| /
  max, is **2.4e-4** (asserted under 1e-3).
* **3D reduces to 2D**: the 3D density summed over z against the 2D solve on the
  same x-y grid, max |difference| / max = **7.1e-15** (asserted under 1e-10). Both
  are the same SEL program, so this is a check that the z factor separates, not
  an independent one; the two checks above are the independent ones.
* Probability: inside + absorbed = 1 to within 1e-11 in both runs.
