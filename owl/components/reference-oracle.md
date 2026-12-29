# reference-oracle

independent grid-free analytical physics solutions and a five-experiment example gallery verified against them.

## state

- polar radial sine basis and angular momentum channels `nu = m - alpha` (`-mmax <= m <= mmax`) matching the `theta = 0` gauge cut of [solver](solver.md)
- five gallery experiment definitions (`passage`, `halfquantum`, `fringes`, `tube3d`, `ring`) and their rendered `.png` figures

## capabilities

- evaluate the 2d scattered wavefunction at arbitrary cartesian coordinates and time `t` in polar coordinates by diagonalizing each radial partial-wave hamiltonian without a cartesian grid or discrete time stepping
- compute the exact lowest radial energy `k^2 / 2` on a hard-walled ring `ra < r < rb` from the first root of `J_nu(k * ra) * Y_nu(k * rb) - J_nu(k * rb) * Y_nu(k * ra)`
- execute all or selected gallery examples, hold every numerical claim against an independent non-solver calculation (partial waves, bessel roots, or closed-form free gaussian evolution), and write each example's `.png` figure

## interfaces

exposes:
- polar partial-wave scattered wavefunction evaluator
- exact annulus bessel-root ground-state energy evaluator
- gallery verification and figure generator (`python examples/files/make_images.py [name ...]`)

depends on:
- [solver](solver.md) to run the shared `.sel` wave and ring programs under each example's parameters

## invariants

- the analytical reference oracle never imports or calls the `.sel` solver runtime
- the gallery generator exits non-zero if any example fails its analytical tolerance or leaves its `.png` figure missing or unmodified
