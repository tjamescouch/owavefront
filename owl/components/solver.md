# solver

time-dependent 2d and 3d schrödinger wave propagation around an impenetrable magnetic flux tube, paired with a variational ring ground-state model and a per-step probability ledger.

## state

- box grid coordinates `x`, `y`, `z` of lengths `nx`, `ny`, `nz` across dimensions `Lx`, `Ly`, `Lz` with cell volume `dV` (`nz = 1` selects the 2d plane)
- spectral sine-basis kinetic propagators on intervals with hard walls (`psi = 0`) at `±Lx/2`, `±Ly/2` and `±Lz/2`
- magnetic flux gate placing phase `2 * pi * alpha` across the half-plane `x > 0, y = 0` for `alpha` flux quanta along the `z` axis
- impenetrable cylindrical tube potential of radius `a`, barrier height `Vt`, and wall softness `soft`
- boundary absorber mask `exp(-eta * dt * s^2)`, where `s` rises linearly from `0` to `1` across the outer `wd` of `x` and `y` (and `wz` of `z` when `nz > 1`); shipped runs use `eta = 10`, `wd = 4`, `wz = 2`
- complex wavefunction of shape `[2, nx, ny, nz]` (real and imaginary planes), starting from a normalized focused gaussian wave packet
- cumulative probability ledger tracking `inside` (norm remaining in the box) and `absorbed` (norm removed by the boundary mask)

## capabilities

- build static propagation tables and a normalized initial gaussian wave packet centered at `x0`, moving in `+x` at wavenumber `k0`, and curved to focus at distance `F`
- advance the complex wave state in chunks of time steps (`dt` each) by applying boundary damping followed by symmetric potential-kinetic-potential unitary splitting
- record `inside` probability and boundary `absorbed` probability at every time step, halting immediately when `|inside + absorbed - 1| >= 1e-9` or `NaN` and naming the first step that failed [partial: the steps are checked when their chunk ends, so up to `steps - 1` more are computed first: `19` by default, `3` in films]
- compute marginal cumulative density sums along `x`, `y`, and `z` (`nz > 1`) for inverse-distribution point sampling
- solve the variational lowest energy of a particle confined to an annulus `ra < r < rb` enclosing `alpha` flux quanta for angular modes `m = 0` and `m = 1`, the lower of which is the ground state for `-0.5 <= alpha <= 1.5`
- evolve dispersive/nonlinear Gross-Pitaevskii (`g * |psi|^2` self-interaction) Schrödinger dynamics and full-vector 2d/3d Maxwell electromagnetic wave equations with coordinate-stretched Perfectly Matched Layer (`PML`) absorbing boundaries authored purely in `.sel` [not-implemented: today's `.sel` solver evolves linear Aharonov-Bohm Schrödinger dynamics with smooth scalar edge-damping masks; nonlinear Kerr/Gross-Pitaevskii terms and Maxwell complex-coordinate `PML` boundaries are not yet built]
- optimize refractive-index, electrostatic-lens, and photonic/matter-waveguide topologies via `@` objective minimization and exact `.sel` reverse-mode time-stepping wave adjoints on WebGPU [not-implemented: forward time-dependent `.sel` wave propagation is implemented; checkpointed reverse-mode wave-adjoint sensitivity and `@` inverse-design topology optimization are not yet built]

## interfaces

exposes:
- program assembler combining `sel/setup.sel`, `sel/schrodinger.sel`, and optional extra modules with parameter overrides
- chunked float64 evolution iterator and full-run helper returning final coordinates, complex wavefunction, `inside`, and `absorbed`
- single-step `.sel` targets (`next`, `inside`, `kept`, `xsum`, `ysum`, `zsum`) for gpu shader compilation
- variational ring ground-state `.sel` selections (`still`, `turning`)

## invariants

- total probability `inside + absorbed` stays within `1e-9` of `1` at every individual float64 time step, and within `1e-11` at the end of every tested run
- the ledger proves conservation, not accuracy: a grid or time step far too coarse for the packet still conserves probability within `1e-12`
- with absorbing edges disabled, total energy stays within `1e-4` relative while the packet passes the tube and returns within `1e-9` by `t = 1.9`, and running the same steps with `-dt` recovers the first state within relative L2 `1e-10`
- the tube holds the wave out: the probability found at `r < 1.0` (tube radius `1.3`) stays below `5e-6`
- with absorbing edges disabled (`eta = 0`), the 2d wave at `t = 1.9` agrees with the partial-wave oracle within relative L2 error `1.5e-3` at `dt = 0.005`, and halving `dt` to `0.0025` cuts the error by more than half [partial: met on `192 x 216` cells in a `32 x 36` box, compared on `1.8 < r < 9`, which is what tests use; the shipped `32 x 28` box gives `2.0e-3` because its walls cut the packet]
- no time step is unstable, so accuracy alone limits `dt`: on `192 x 216` cells in a `32 x 36` box the error is `1.6e-2` at `dt = 0.02`, `4.0e-3` at `0.01`, `1.1e-3` at `0.005` and `4.4e-4` at `0.0025`, then levels off near `3e-4`
- the grid needs at least `4.5` cells per packet wavelength `2 * pi / k0`: at `dt = 0.005` the error is `1.5e-3` with `4.5` cells, `1.1e-2` with `3.6` and `0.12` with `2.7`; shipped runs have at least `4.96`
- a run whose grid has fewer than `4.5` cells per packet wavelength is refused by name [not-implemented: any grid is accepted, and the ledger does not notice]
- the shipped 2d run, with absorbing edges in its `32 x 28` box, agrees with the oracle within `1e-2` at `t = 1.9` on `1.8 < r < 9` [not-implemented: it measures `5.2e-3`, but tests compare only edge-free runs with theory]
- absorbing edges return less than `1e-4` of the probability to `r < 9` at any step up to `720`; by step `680` that remainder outweighs the true wave there
- an `x` or `y` edge returns at most `1e-3` of the probability at every wavenumber normal to it from `3.8` to `8.4` [partial: it holds up to `7.5` but reaches `1.7e-3` at `8.3`, and no test checks it]
- that range is where shipped packets carry weight: `99%` of the first state has in-plane wavenumber `6.0` to `8.4` (`0.5%` left out at each end of its fourier transform), and a wave leaving the tube meets the nearest edge with at least `0.64` of its wavenumber normal to it
- outside that range the spec promises nothing: at wavenumber `1` an edge returns about `0.09`
- `full-3d` and the films hold their `z` edges to the same `1e-3` over the wavenumbers their packet carries along `z`, `0` to `0.86` for `99%` of it [not-implemented: a `z` edge returns `0.26` at `0.86` and more below, though only `0.5%` of the probability is absorbed there by step `720`]
- a program whose first state has more than `1%` of its probability outside in-plane wavenumbers `3.8` to `8.4` gets a visible warning [not-implemented: nothing inspects the first state's wavenumbers]
- the energy, reversal, tube, step, grid and edge figures above are held by tests [not-implemented: they are measured by hand; tests cover the ledger, the oracle comparison at two time steps, fringes, symmetry and the 3d reduction]
- interference fringes in `4 < x < 9, |y| < 4` shift in phase by `2 * pi * alpha` within `2e-3` turns and preserve unit relative amplitude within `1e-2`
- a whole flux quantum (`alpha = 1.0`) matches zero flux (`alpha = 0.0`) in behind-tube probability density within `1e-10`
- half a flux quantum (`alpha = 0.5`) keeps the wave antisymmetric across `y = 0` behind `x > 1.8` within `1e-10` (the stored wave is even there, because the gauge cut flips its sign) and suppresses near-axis density below `10%` of the zero-flux peak [partial: tests measure only the row half a cell off the axis, in `4 < x < 9`]
- for a straight flux tube (`eta = 0`), 3d probability density integrated along `z` matches 2d probability density within `1e-10` relative to the 2d maximum
- variational ring ground-state energies converge within `1e-9` of exact bessel root energies for order `|m - alpha|` and exchange ground-state angular momentum at `alpha = 0.5` [partial: tests cover only `1.3 < r < 3`, and a very thin inner wall misses `1e-9`: up to `2.4e-6` at `ra = 0.05`, `rb = 5`]
