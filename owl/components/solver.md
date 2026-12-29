# solver

time-dependent 2d and 3d schrödinger wave propagation around an impenetrable magnetic flux tube, paired with a variational ring ground-state model and a per-step probability ledger.

## state

- box grid coordinates `x`, `y`, `z` of lengths `nx`, `ny`, `nz` across dimensions `Lx`, `Ly`, `Lz` with cell volume `dV` (`nz = 1` selects the 2d plane)
- spectral sine-basis kinetic propagators on hard-walled intervals
- magnetic flux gate placing phase `2 * pi * alpha` across the half-plane `x > 0, y = 0` for `alpha` flux quanta along the `z` axis
- impenetrable cylindrical tube potential of radius `a`, barrier height `Vt`, and wall softness `soft`
- boundary absorber mask over edge widths `wd` (in `x` and `y`) and `wz` (in `z` when `nz > 1`) with damping rate `eta`
- complex wavefunction of shape `[2, nx, ny, nz]` (real and imaginary planes), starting from a normalized focused gaussian wave packet
- cumulative probability ledger tracking `inside` (norm remaining in the box) and `absorbed` (norm removed by the boundary mask)

## capabilities

- build static propagation tables and a normalized initial gaussian wave packet centered at `x0`, moving in `+x` at wavenumber `k0`, and curved to focus at distance `F`
- advance the complex wave state in chunks of time steps (`dt` each) by applying boundary damping followed by symmetric potential-kinetic-potential unitary splitting
- record `inside` probability and boundary `absorbed` probability at every time step, halting immediately when `|inside + absorbed - 1| >= 1e-9` or `NaN`
- compute marginal cumulative density sums along `x`, `y`, and `z` (`nz > 1`) for inverse-distribution point sampling
- solve the variational lowest energy of a particle confined to an annulus `ra < r < rb` enclosing `alpha` flux quanta for angular modes `m = 0` and `m = 1`
- evolve dispersive/nonlinear Gross-Pitaevskii (`g * |psi|^2` self-interaction) Schrödinger dynamics and full-vector 2d/3d Maxwell electromagnetic wave equations with coordinate-stretched Perfectly Matched Layer (`PML`) absorbing boundaries authored purely in `.sel` [not-implemented: today's `.sel` solver evolves linear Aharonov-Bohm Schrödinger dynamics with smooth scalar edge-damping masks; nonlinear Kerr/Gross-Pitaevskii terms and Maxwell complex-coordinate `PML` boundaries are not yet built]
- optimize refractive-index, electrostatic-lens, and photonic/matter-waveguide topologies via `@` objective minimization and exact `.sel` reverse-mode time-stepping wave adjoints on WebGPU [not-implemented: forward time-dependent `.sel` wave propagation is implemented; checkpointed reverse-mode wave-adjoint sensitivity and `@` inverse-design topology optimization are not yet built]

## interfaces

exposes:
- program assembler combining `sel/setup.sel`, `sel/schrodinger.sel`, and optional extra modules with parameter overrides
- chunked float64 evolution iterator and full-run helper returning final coordinates, complex wavefunction, `inside`, and `absorbed`
- single-step `.sel` targets (`next`, `inside`, `kept`, `xsum`, `ysum`, `zsum`) for gpu shader compilation
- variational ring ground-state `.sel` selections (`still`, `turning`)

## invariants

- total probability `inside + absorbed` stays within `1e-9` of `1` at every individual float64 time step
- with absorbing edges disabled (`eta = 0`), the 2d wave at `t = 1.9` agrees with the partial-wave oracle within relative L2 error `1.5e-3` at `dt = 0.005`, and halving `dt` to `0.0025` cuts the error by more than half
- interference fringes in `4 < x < 9, |y| < 4` shift in phase by `2 * pi * alpha` within `2e-3` turns and preserve unit relative amplitude within `1e-2`
- a whole flux quantum (`alpha = 1.0`) matches zero flux (`alpha = 0.0`) in behind-tube probability density within `1e-10`
- half a flux quantum (`alpha = 0.5`) keeps the wave antisymmetric across `y = 0` behind `x > 1.8` within `1e-10` and suppresses near-axis density below `10%` of the zero-flux peak
- for a straight flux tube (`eta = 0`), 3d probability density integrated along `z` matches 2d probability density within `1e-10` relative to the 2d maximum
- variational ring ground-state energies converge within `1e-9` of exact bessel root energies for order `|m - alpha|` and exchange ground-state angular momentum at `alpha = 0.5`
