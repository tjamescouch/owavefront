# solver

time-dependent 2d and 3d schrödinger wave propagation around an impenetrable magnetic flux tube, paired with a variational ring ground-state model and a per-step probability ledger.

## state

- box grid coordinates `x`, `y`, `z` of lengths `nx`, `ny`, `nz` across dimensions `Lx`, `Ly`, `Lz` with cell volume `dV` (`nz = 1` selects the 2d plane)
- spectral sine-basis kinetic propagators (`Cx`, `Sx`, `Cy`, `Sy`, `Cz`, `Sz`) on hard-walled intervals
- magnetic flux gate (`Gc`, `Gs`) placing phase `2 * pi * alpha` across the half-plane `x > 0, y = 0` for `alpha` flux quanta along the `z` axis
- impenetrable cylindrical tube potential (`Vc`, `Vs`) of radius `a`, barrier height `Vt`, and wall softness `soft`
- boundary absorber mask `M` over edge widths `wd` (in `x` and `y`) and `wz` (in `z` when `nz > 1`) with damping rate `eta`
- complex wavefunction `q` of shape `[2, nx, ny, nz]` (real and imaginary planes), starting from normalized focused gaussian packet `psi0`
- cumulative probability ledger tracking `inside` (norm remaining in the box) and `absorbed` (norm removed by the boundary mask)

## capabilities

- build static propagation tables and normalized initial wave packet `psi0` centered at `x0`, moving in `+x` at wavenumber `k0`, and curved to focus at distance `F`
- advance `q` in chunks of `steps` time steps (`dt` each) by applying boundary damping followed by symmetric potential-kinetic-potential unitary splitting
- record `inside` probability and boundary `taken` probability at every time step, halting immediately with `Drift` when `|inside + absorbed - 1| >= 1e-9` or `NaN`
- compute marginal cumulative density sums (`xsum`, `ysum`, and `zsum` when `nz > 1`) for inverse-distribution point sampling
- solve the variational lowest energy of a particle confined to an annulus `ra < r < rb` enclosing `alpha` flux quanta for angular modes `m = 0` (`still`) and `m = 1` (`turning`)

## interfaces

exposes:
- `owave.program(params, *extra)` - assemble `setup.sel`, `schrodinger.sel`, and optional extra modules with parameter dictionary `params`
- `owave.evolve(params, chunks)` - yield `(step, program, psi, inside, absorbed)` at step `0` and after each chunk of `steps` steps
- `owave.run(params, chunks)` - evolve `chunks` chunks and return final `(x, y, psi, inside, absorbed)`
- `sel/live.sel` targets (`next`, `inside`, `kept`, `xsum`, `ysum`, `zsum`) - single-step state update, ledger scalars, and marginal density sums
- `sel/ground.sel` selections (`still`, `turning`) - variational ring ground-state energies for `m = 0` and `m = 1`

## invariants

- total probability `inside + absorbed` stays within `1e-9` of `1` at every individual float64 time step (tested to `< 1e-11` across full test evolutions)
- with absorbing edges disabled (`eta = 0`), the 2d wave at `t = 1.9` agrees with the partial-wave oracle within relative L2 error `1.5e-3` at `dt = 0.005`, and halving `dt` to `0.0025` cuts the error by more than half
- interference fringes in `4 < x < 9, |y| < 4` shift in phase by `2 * pi * alpha` within `2e-3` turns and preserve unit relative amplitude within `1e-2`
- a whole flux quantum (`alpha = 1.0`) matches zero flux (`alpha = 0.0`) in behind-tube probability density within `1e-10`
- half a flux quantum (`alpha = 0.5`) keeps the wave antisymmetric across `y = 0` behind `x > 1.8` within `1e-10` and suppresses near-axis density below `10%` of the zero-flux peak
- for a straight flux tube (`eta = 0`), 3d probability density integrated along `z` matches 2d probability density within `1e-10` relative to the 2d maximum
- variational ring ground-state energies converge within `1e-9` of exact bessel root energies for order `|m - alpha|` and exchange ground-state angular momentum at `alpha = 0.5`
