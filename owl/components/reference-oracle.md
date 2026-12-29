# reference-oracle

independent grid-free physics solutions and a five-experiment example gallery verified against them.

## state

- polar radial sine basis and angular momentum channels `nu = m - alpha` (`-mmax <= m <= mmax`) matching the `theta = 0` gauge cut of [solver](solver.md)
- five gallery experiment definitions (`passage`, `halfquantum`, `fringes`, `tube3d`, `ring`) and their rendered `.png` figures

## capabilities

- evaluate the 2d scattered wavefunction `psi(points, t)` in polar coordinates by diagonalizing each radial partial-wave hamiltonian without a cartesian grid or discrete time steps
- compute the exact lowest radial energy `k^2 / 2` on a hard-walled ring `ra < r < rb` from the first root of `J_nu(k * ra) * Y_nu(k * rb) - J_nu(k * rb) * Y_nu(k * ra)`
- run all or selected gallery examples, check every numerical result against an independent non-solver calculation (partial waves, bessel roots, or closed-form free gaussian), and overwrite each example's `.png` figure

## interfaces

exposes:
- `reference.partial_waves(params, t, points, mmax=100, R=19.0, n=480, nth=512)` - complex wavefunction array at `(N, 2)` cartesian points and time `t`
- `reference.ring_energy(nu, ra, rb)` - exact lowest energy on annulus `[ra, rb]` for effective angular order `nu`
- `python examples/files/make_images.py [name ...]` - regenerate and verify gallery figures (`passage`, `halfquantum`, `fringes`, `tube3d`, `ring`)

depends on:
- [solver](solver.md) - executes the shared `sel/setup.sel`, `sel/schrodinger.sel`, and `sel/ground.sel` programs under each example's parameters

## invariants

- `reference.py` never imports or calls the solver runtime
- `make_images.py` exits with a non-zero status if any example fails its analytical check or leaves its `.png` missing or unmodified
