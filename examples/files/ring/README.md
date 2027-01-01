# A ring around the tube: the energy feels flux it never meets

A particle is held on a ring 1.3 < r < 3 around the tube (the inner wall is the
tube's surface). There is no magnetic field anywhere on the ring, yet its energy
levels depend on the flux inside: a state R(r) e<sup>imθ</sup> sees only m − α.
Its lowest energy is a selection, the least energy over normalised radial
functions, and it is solved for m = 0 and m = 1 at 21 fluxes from 0 to 1.

```math
E_m(\alpha)=\min_{R}\int_{r_a}^{r_b}\Big(\tfrac12 r\,R'(r)^2+\tfrac{(m-\alpha)^2}{2r}R(r)^2\Big)dr\quad\text{s.t.}\quad\int_{r_a}^{r_b} r\,R(r)^2\,dr=1
```

The program is the repo's [`sel/ground.sel`](../../../sel/ground.sel), not a
copy; the example only changes `alpha`. The radius is measured by its
logarithm, \(r = e^{t}\), so that a very thin inner wall is resolved as well as
any other. In that coordinate the same variational problem is

```math
\begin{aligned}
t_a&=\log r_a,\qquad t_b=\log r_b,\\
R_0(v)(t)&=(t-t_a)(t_b-t)\,v(t),\qquad \mathrm{dR}(v)(t)=\frac{d}{dt}R_0(v)(t),\\
\mathrm{energy}(v,m)&=\int_{t_a}^{t_b}\Big(\tfrac12\mathrm{dR}(v)(t)^2+\tfrac12(m-\alpha)^2 R_0(v)(t)^2\Big)\,dt,\\
\mathrm{still}&=\arg\min_{v_0}\ \mathrm{energy}(v_0,0)\quad\text{s.t.}\quad\int_{t_a}^{t_b}e^{2t}R_0(v_0)(t)^2\,dt=1,\\
\mathrm{turning}&=\arg\min_{v_1}\ \mathrm{energy}(v_1,1)\quad\text{s.t.}\quad\int_{t_a}^{t_b}e^{2t}R_0(v_1)(t)^2\,dt=1.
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

still via eigen disc v0: cheb(24)
turning via eigen disc v1: cheb(24)
```

```
python examples/files/ring/run.py          # about 8 s; writes ring.png
```

<img src="ring.png" width="900" alt="Left: the two lowest energies, m = 0 rising and m = 1 falling as the flux goes from 0 to 1, crossing at one half; SEL points on the Bessel curves. Right: the difference from the Bessel answer, at most 1.2e-14 at every flux">

The ground state changes hands at half a quantum: below it the still state
(m = 0) is lowest, above it the turning one (m = 1), and at α = 1 the levels
are those of α = 0 with the labels swapped.

**What is checked.** The exact answer is k²/2, where k is the first root of
J<sub>ν</sub>(k r<sub>a</sub>) Y<sub>ν</sub>(k r<sub>b</sub>) − J<sub>ν</sub>(k r<sub>b</sub>) Y<sub>ν</sub>(k r<sub>a</sub>) with ν = |m − α|
(`ring_energy` in [`reference.py`](../../../reference.py), scipy's Bessel
functions and brentq; the test suite uses the same function). Over 21 fluxes ×
2 states the largest difference is **1.2e-14** (asserted under 1e-9). Every
solve reports converged. The m = 0 state is lower for every α < 1/2, the m = 1
state for every α > 1/2, and at α = 1/2 they agree to under 1e-9 (both
1.7075440140).
