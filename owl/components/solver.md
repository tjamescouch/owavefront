# solver

time-dependent 2d and 3d schrödinger wave propagation around an impenetrable magnetic flux tube, paired with gauge-covariant current and ehrenfest observables, a variational ring ground-state model, and a per-step probability ledger.

## state

- box grid coordinates `x`, `y`, `z` of lengths `nx`, `ny`, `nz` across dimensions `Lx`, `Ly`, `Lz` with cell volume `dV` (`nz = 1` selects the 2d plane)
- spectral sine-basis kinetic propagators (`Cx`, `Sx`, `Cy`, `Sy`, `Cz`, `Sz`) and exact cosine-from-sine derivative matrices (`Dx`, `Dy`, `Dz`, with `Dz = 0` when `nz = 1`) on intervals with hard walls (`psi = 0`) at `±Lx/2`, `±Ly/2`, and `±Lz/2`
- magnetic flux gate (`Gc`, `Gs`) placing aharonov-bohm phase `2 * pi * alpha` (`alpha = Phi / Phi_0`, units `hbar = m = 1`, `q * A -> A` so `oint A . dl = 2 * pi * alpha`) across the half-plane `x > 0, y = 0` for `alpha` flux quanta along the `z` axis
- impenetrable cylindrical tube potential `V(r) = Vt / (1 + exp((r - a) / soft))` of radius `a`, barrier height `Vt`, wall softness `soft`, and radial wall-force tables `(fx, fy) = -grad V`
- boundary absorber mask `M = exp(-eta * dt * s^2)`, where `s^2` sums quadratic ramps rising linearly from `0` to `1` across the outer `wd` of `x` and `y` (and `rz * wz` of `z` when `nz > 1`); shipped runs use `eta = 11.5` in `x` and `y`, `eta * rz = 10.005` (`rz = 0.87`) in `z`, `wd = 4`, `wz = 2`
- complex wavefunction `q = [Re psi, Im psi]` of shape `[2, nx, ny, nz]`, starting from a normalized focused gaussian wave packet `psi0`
- cumulative probability ledger tracking `inside` (norm `||psi(t)||_2^2` remaining in the box) and `absorbed` (norm removed by the boundary mask)

## capabilities

- build static propagation tables and a normalized initial gaussian wave packet centered at `x0`, moving in `+x` at wavenumber `k0`, and curved to focus at distance `F`
- advance the complex wave state in chunks of `steps` time steps (`dt` each) by applying boundary damping followed by symmetric potential-kinetic-potential unitary strang splitting:

```math
\begin{aligned}
\mathrm{unitary}(q) &= e^{-i V \Delta t / 2}\,e^{-i T_x \Delta t / 2}\,e^{-i T_z \Delta t}\,G\,e^{-i T_y \Delta t}\,G^*\,e^{-i T_x \Delta t / 2}\,e^{-i V \Delta t / 2}\,q \\
\mathrm{advance}(q_0) &= (q_{\mathrm{steps}},\ \mathrm{inside},\ \mathrm{taken}), \qquad q_t = \mathrm{unitary}\big(\mathrm{damp}(q_{t-1})\big), \qquad t = 1,\dots,\mathrm{steps} \\
\mathrm{inside}_t &= \int |\psi_t|^2\,dV, \qquad \mathrm{taken}_t = \int \big(1 - M^2\big)|\psi_t|^2\,dV
\end{aligned}
```

```sel
kinetic(q) = alongx(Cx, Sx, alongz(Cz, Sz, turn(Gc, -Gs, alongy(Cy, Sy, turn(Gc, Gs, alongx(Cx, Sx, q))))))
unitary(q) = turn(Vc, Vs, kinetic(turn(Vc, Vs, q)))

advance(q0) = (q[steps], inside, taken)
  where q[t: 0..steps] = unitary(damp(q[t-1]))
        q[0] = q0
        inside[t: 0..steps] = prob(q[t])
        taken[t: 0..steps] = prob(q[t]) - prob(damp(q[t]))
```

- record `inside` probability and boundary `absorbed` probability at every time step, halting immediately when `|inside + absorbed - 1| >= 1e-9` or `NaN` and naming the first step that failed [partial: the steps are checked when their chunk ends, so up to `steps - 1` more are computed first: `19` by default, `3` in films]
- evaluate the gauge-covariant probability current density `J(r, t) = Im(psi* (grad - i A) psi)` (unwinding the `x > 0, y = 0` gauge cut via `u = G* psi` before differentiating along `y`) and ehrenfest expectation trajectories `<r>(t)`, `<p - A>(t)`, and `-<grad V>(t)` in `sel/observables.sel`:

```math
\begin{aligned}
\mathbf{J}(\mathbf{r}) &= \operatorname{Im}\!\big(\psi^*(\nabla - i\mathbf{A})\psi\big) = \Big(\operatorname{Im}(\psi^*\partial_x\psi),\ \operatorname{Im}\!\big((G^*\psi)^*\partial_y(G^*\psi)\big),\ \operatorname{Im}(\psi^*\partial_z\psi)\Big) \\
\langle\mathbf{r}\rangle &= \int \mathbf{r}\,|\psi|^2\,dV, \qquad \langle\mathbf{p} - \mathbf{A}\rangle = \int \mathbf{J}(\mathbf{r})\,dV, \qquad \mathbf{F} = -\int (\nabla V)\,|\psi|^2\,dV
\end{aligned}
```

```sel
unwound(q) = turn(Gc, Gs, q)

jx(q)[i, j, k] = q[0, i, j, k] gradx(q)[1, i, j, k] - q[1, i, j, k] gradx(q)[0, i, j, k]
jy(q)[i, j, k] = u[0, i, j, k] du[1, i, j, k] - u[1, i, j, k] du[0, i, j, k]
  where u = unwound(q)
        du = grady(u)
jz(q)[i, j, k] = q[0, i, j, k] gradz(q)[1, i, j, k] - q[1, i, j, k] gradz(q)[0, i, j, k]

current(q) = [jx(q), jy(q), jz(q)]
expect(q) = (rmean(q), pmean(q), fmean(q))
```

- compute marginal cumulative density sums along `x`, `y`, and `z` (`nz > 1`) for inverse-distribution point sampling
- solve the variational lowest energy of a particle confined to an annulus `ra < r < rb` enclosing `alpha` flux quanta in log-radial coordinates `t = log r` for angular modes `m = 0` and `m = 1`, the lower of which is the ground state for `-0.5 <= alpha <= 1.5`:

```math
\begin{aligned}
E_m(\alpha) &= \min_{v}\int_{\ln r_a}^{\ln r_b}\frac{1}{2}\Big(\big(\partial_t R_0(v)(t)\big)^2 + (m - \alpha)^2 R_0(v)(t)^2\Big)\,dt \quad \text{s.t.} \quad \int_{\ln r_a}^{\ln r_b} e^{2t} R_0(v)(t)^2\,dt = 1 \\
R_0(v)(t) &= (t - \ln r_a)(\ln r_b - t)\,v(t)
\end{aligned}
```

```sel
ta = log(ra)
tb = log(rb)
R0(v) = \t. (t - ta) (tb - t) v(t)
dR(v) = \t. '[t] R0(v)(t)
energy(v, m) = int[t: ta..tb] (0.5 dR(v)(t)^2 + 0.5 (m - alpha)^2 R0(v)(t)^2)

still = @[v0: R -> R] energy(v0, 0) st int[t: ta..tb] exp(2 t) R0(v0)(t)^2 = 1
turning = @[v1: R -> R] energy(v1, 1) st int[t: ta..tb] exp(2 t) R0(v1)(t)^2 = 1
```

- evolve dispersive/nonlinear Gross-Pitaevskii (`g * |psi|^2` self-interaction) Schrödinger dynamics and full-vector 2d/3d Maxwell electromagnetic wave equations with coordinate-stretched Perfectly Matched Layer (`PML`) absorbing boundaries authored purely in `.sel` [not-implemented: today's `.sel` solver evolves linear Aharonov-Bohm Schrödinger dynamics with smooth scalar edge-damping masks; nonlinear Kerr/Gross-Pitaevskii terms and Maxwell complex-coordinate `PML` boundaries are not yet built]
- optimize refractive-index, electrostatic-lens, and photonic/matter-waveguide topologies via `@` objective minimization and exact `.sel` reverse-mode time-stepping wave adjoints on WebGPU [not-implemented: forward time-dependent `.sel` wave propagation is implemented; checkpointed reverse-mode wave-adjoint sensitivity and `@` inverse-design topology optimization are not yet built]

## interfaces

exposes:
- `owave.program(params, *extra)` - program assembler combining `sel/setup.sel`, `sel/schrodinger.sel`, and optional extra modules (such as `observables.sel`) with parameter overrides
- `owave.evolve(params, chunks, coarse=False)` and `owave.run(params, chunks, coarse=False)` - chunked float64 evolution iterator and final-state helper returning `(x, y, psi, inside, absorbed)`
- `owave.observe(params, chunks, coarse=False, psi0=None)` and `owave.current(prog, psi)` - chunked float64 observable iterator yielding `(step, prog, psi, inside, absorbed, rmean, pmean, fmean)` and gauge-covariant current evaluator returning `[3, nx, ny, nz]`
- single-step `.sel` targets (`next`, `inside`, `kept`, `xsum`, `ysum`, `zsum`, plus observable targets `current`, `rmean`, `pmean`, `fmean`) compilable to WGSL via `sel2metal`
- variational ring ground-state `.sel` selections (`still`, `turning`)

## invariants

- with absorbing edges disabled (`eta = 0`), unitary evolution holds `||psi(t)||_2^2 = 1` within `1e-11` (`absorbed = 0`), keeps total energy `<H>(t)` within `1e-4` relative while the packet passes the tube and within `1e-9` by `t = 1.9`, and reverses under `-dt` to recover `psi(0)` within relative L2 `1e-10`
- total probability `inside + absorbed` stays within `1e-9` of `1` at every individual float64 time step, and within `1e-11` at the end of every tested run
- the ledger proves conservation, not accuracy: a grid or time step far too coarse for the packet still conserves probability within `1e-12`
- the tube holds the wave out: the probability found at `r < 1.0` (tube radius `1.3`) stays below `5e-6`
- with absorbing edges disabled (`eta = 0`), the 2d wave at `t = 1.9` agrees with the partial-wave oracle within relative L2 error `1.5e-3` at `dt = 0.005`, and halving `dt` to `0.0025` cuts the error by more than half [partial: met on `192 x 216` cells in a `32 x 36` box, compared on `1.8 < r < 9`, which is what tests use; the shipped `32 x 28` box gives `2.0e-3` because its walls cut the packet]
- no time step is unstable, so accuracy alone limits `dt`: on `192 x 216` cells in a `32 x 36` box the error is `1.6e-2` at `dt = 0.02`, `4.0e-3` at `0.01`, `1.1e-3` at `0.005` and `4.4e-4` at `0.0025`, then levels off near `3e-4`
- the grid needs at least `4.5` cells per packet wavelength `2 * pi / k0`: at `dt = 0.005` the error is `1.5e-3` with `4.5` cells, `1.1e-2` with `3.6` and `0.12` with `2.7`; shipped runs have at least `4.96`
- a run whose grid has fewer than `4.5` cells per packet wavelength is refused by name, unless its caller asks for a coarse one; the ledger would not notice: `coarse=True` in python, a line `coarse = 1` in a repl program that defines `k0`
- the shipped 2d run, with absorbing edges in its `32 x 28` box, agrees with the oracle within `1e-2` at `t = 1.9` on `1.8 < r < 9`; it measures `5.6e-3`
- absorbing edges return less than `1e-4` of the probability to `r < 9` at any step up to `720`; by step `680` that remainder outweighs the true wave there
- an `x` or `y` edge returns at most `1e-3` of the probability at every wavenumber normal to it from `3.8` to `8.4`; it returns the most, `7e-4`, at `8.4`
- that range is where shipped packets carry weight: `99%` of the first state has in-plane wavenumber `6.0` to `8.4` (`0.5%` left out at each end of its fourier transform), and a wave leaving the tube meets the nearest edge with at least `0.64` of its wavenumber normal to it
- outside that range the spec promises nothing: at wavenumber `1` an edge returns about `0.1`
- `full-3d` and the films hold their `z` edges to the same `1e-3` over the wavenumbers their packet carries along `z`, `0` to `0.86` for `99%` of it [not-implemented: a `z` edge returns `0.26` at `0.86` and more below, though only `0.5%` of the probability is absorbed there by step `720`; the best mask found for an edge `2` deep still returns `0.12`]
- a program whose first state has more than `1%` of its probability outside in-plane wavenumbers `3.8` to `8.4` gets a visible warning: a python warning, or a line in the repl's status bar
- with absorbing edges disabled (`eta = 0`), the 2d gauge-covariant probability current `J(r, t)` at `t = 1.9` agrees with the polar partial-wave current oracle within relative L2 error `1e-3` on `1.8 < r < 9` across `alpha` in `{0, 0.25, 0.5}` (measuring `2.8e-4`); omitting the branch-cut gauge unwinding `turn(Gc, Gs, q)` on `jy` raises that error past `5e-2` and is caught by tests
- ehrenfest kinematics and force balance hold across `t = 0..1.9` (`eta = 0`, `10`-step simpson quadrature) for both head-on and off-axis packets: `<r>(0)` matches `(x0, 0, 0)` within `1e-11` and `<p - A>(0)` matches `(k0, 0, 0)` within `1e-9` for `psi0`; `<r>(T) - <r>(0)` matches `int_0^T <p - A>(t) dt` within `1e-4`; `<p - A>(T) - <p - A>(0)` matches `-int_0^T <grad V>(t) dt` within `5e-3`; and `<r>(1.9)` and `<p - A>(1.9)` agree with the polar partial-wave expectation oracle within `1e-3`
- for a `y`-symmetric head-on packet at fractional flux `alpha = 0.25`, behind-tube interference fringes shift sideways by `pi / 2` (breaking `y <-> -y` density symmetry by more than `30%` of peak), yet transverse center-of-mass `|<y>(t)|` and transverse kinematic momentum `|<p_y - A_y>(t)|` stay below `1e-5` throughout `t = 0..1.9` (force-free aharonov-bohm theorem)
- aharonov-bohm flux periodicity (`Phi -> Phi + k * Phi_0`, `alpha -> alpha + k` for integer `k`) holds within `1e-10` in `.sel` across behind-tube density `|psi|^2`, gauge-covariant probability current `J`, and ehrenfest expectations `<r>(t)` and `<p - A>(t)` (for example across `alpha` in `{-0.75, 0.25, 1.25}` and `{0.0, 1.0}`), while flux reversal `alpha -> -alpha` reflects `|psi|^2` and `J_x` evenly and `J_y` oddly across `y -> -y` within `1e-10`
- interference fringes in `4 < x < 9, |y| < 4` shift in phase by `2 * pi * alpha` within `2e-3` turns and preserve unit relative amplitude within `1e-2`
- half a flux quantum (`alpha = 0.5`) keeps the wave antisymmetric across `y = 0` behind `x > 1.8` within `1e-10` (the stored wave is even there, because the gauge cut flips its sign) and suppresses near-axis density below `10%` of the zero-flux peak [partial: tests measure only the row half a cell off the axis]
- for a straight flux tube (`eta = 0`), 3d probability density and 3d in-plane probability current `(J_x, J_y)` integrated along `z` each match their 2d counterparts within `1e-10` relative to the 2d maximum, with `<p_z - A_z>(t) = 0` within `1e-12`
- variational ring ground-state energies converge within `1e-9` of exact bessel root energies for order `|m - alpha|`, obey `Phi_0`-periodicity `min_{m in Z} E_m(alpha + k) = min_{m in Z} E_m(alpha)` within `1e-9`, and exchange ground-state angular momentum at half-integer flux `alpha = 0.5`, on narrow and wide rings and with an inner wall as thin as `ra = 0.01`, `rb = 5`
- the energy, reversal, tube, step, grid, edge, current, ehrenfest, and periodicity figures above are held by tests, which run on every pull request and fail when a bug planted in the solver or observable gauge connection goes unseen
