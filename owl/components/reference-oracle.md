# reference-oracle

independent grid-free analytical physics solutions and a five-experiment example gallery verified against them.

## state

- polar radial sine basis on `0 < r < R` (`R = 19` default) and angular momentum channels `nu = m - alpha` (`-mmax <= m <= mmax`) matching the `theta = 0` gauge cut of [solver](solver.md)
- five gallery experiment definitions (`passage`, `halfquantum`, `fringes`, `tube3d`, `ring`) and their rendered `.png` figures

## capabilities

- evaluate the 2d scattered wavefunction `psi(x, y, t)` and gauge-invariant probability current `J(x, y, t) = Im(psi* (grad - i A) psi)` at arbitrary cartesian coordinates and time `t` in polar coordinates by diagonalizing each radial partial-wave hamiltonian without a cartesian grid or discrete time stepping
- evaluate grid-free polar-quadrature norm, position expectation `<r>(t)`, and kinematic momentum expectation `<p - A>(t)` on the disk `r < R`
- compute the exact lowest radial energy `k^2 / 2` on a hard-walled ring `ra < r < rb` for any order `nu = |m - alpha|` from the first root of `J_nu(k * ra) * Y_nu(k * rb) - J_nu(k * rb) * Y_nu(k * ra)`, plus the `Phi_0`-periodic ground-state energy `min_{m in Z} E_m(alpha)`, and refuse by name what is not a ring or overflows the bessel functions
- execute all or selected gallery examples, hold every numerical claim against an independent non-solver calculation (partial waves, bessel roots, or closed-form free gaussian evolution), and write each example's `.png` figure

## interfaces

exposes:
- `reference.partial_waves(p, t, points)` - polar partial-wave scattered wavefunction evaluator
- `reference.partial_waves_current(p, t, points)` - polar partial-wave `(psi, J)` wavefunction and gauge-invariant probability current evaluator
- `reference.partial_waves_expectations(p, t)` - polar-quadrature `(norm, <r>, <p - A>)` expectation evaluator
- `reference.ring_energy(nu, ra, rb)` and `reference.ring_ground_energy(alpha, ra, rb)` - exact annulus bessel-root channel and `Phi_0`-periodic ground-state energy evaluators
- gallery verification and figure generator (`python examples/files/make_images.py [name ...]`)

depends on:
- [solver](solver.md) only inside `examples/files/*/run.py` to run the shared `.sel` wave and ring programs under each example's parameters

## invariants

- the analytical reference oracle (`reference.py`) never imports or calls `sel` or `owave`
- the scattered wavefunction is itself exact to relative L2 `2e-4` at `t = 1.9` on `1.8 < r < 9`, with disk norm `1` within `1e-7`, limited by its own hard wall at `r = 19`; later times need a larger wall radius
- under integer flux shifts `alpha -> alpha + k` (`k in {-1, 0, 1}`), where every angular channel `m` shifts across the finite cutoff `|m| <= 100`, polar partial-wave density `|psi|^2` and probability current `J` on `1.8 < r < 9` at `t = 1.9` remain periodic within `1e-6`, and `ring_ground_energy(alpha + k, ra, rb)` is periodic within `1e-14`
- dual-oracle tolerances between `.sel` and `reference.py` at `t = 1.9` are relative L2 `1.5e-3` for the wavefunction at every `passage` frame and in `halfquantum`, relative L2 `1e-3` for gauge-covariant probability current `J`, `1e-3` absolute for `<r>` and `<p - A>`, `1e-3` of peak density in `fringes` and `tube3d`, `2e-3` turns for fringe phase, `2e-3` of peak for the free gaussian along `z`, and `1e-9` for ring energies
- the gallery generator exits non-zero if any example fails its analytical tolerance or leaves its `.png` figure missing or unmodified
