# Strong-field benchmarks for Evolving Spacetime Expansion Theory (ESET)

**1 January 2027 · STRONG-FIELD · SCIENCE_BLOCKED · NON_CANONICAL_PROPOSALS**

These experiments compare constitutive laws, evolve a restricted Einstein-fluid
example, and test diagnostics against vacuum controls. No production backend,
admission decision, fitted parameters or change to the canonical graph. The
optional gate remains disabled in all existing runs.

From an editable install (Python 3.10+ and the numerics extra), run

~~~sh
python tools/strong_field.py --out runs/sf.json
python tools/strong_field.py --verify runs/sf.json
python -m unittest discover -s tests -p test_strong_field.py
~~~

The receipt binds the package, runner, input grid and environment. Verification
reruns the experiment in the same environment. Floating-point comparisons
across environments use the tolerances in the tests. The output path must
be new. These controls have no physical validation weight.

## Which law applies?

Consult [the source register](SOURCE_CROSSWALK.md) for hashes. Use signature
$(-,+,+,+)$, future unit material velocity $n$, $h=g+nn$, proper-time dot,
$c=1$ and $8\pi G=1$ in the numerical examples. All dimensional quantities
are expressed relative to fixed reference scales. Curvatures $I_R,I_P,W_n$
and gate thresholds scale as inverse length to the fourth power.

* **Historical v1.3.4 §§7,9 and Addendum E.** On signed $I_R=R_{abcd}R^{abcd}$,
  odd powers have a pole at $-K_\star$ and fractional powers may be nonreal.
  The derived V134_EVEN_TRUNCATED branch restricts $n$ to positive even integers.
  For finite real data $0\le A<1$ analytically. Use reciprocal powers above
  threshold to avoid overflow. A rounded 1 is allowed. Underflow of an active
  power is an error, never a physical switch.
* **Current V172 §14.** The sign problem was already addressed. Equations
  (14.1–3) use $K=\mathrm{hypot}(I_R,I_P)$ with $I_P=R_{abcd}{}^\star R^{abcd}$
  and real $n\ge2$. Do not substitute $|I_R|$ when the dual is unknown.
  Section 13.1 separately defines $W_n=E^2+B^2$ in the material frame. The
  comparison $8W_n$ agrees with Schwarzschild $I_R$ in a purely electric
  vacuum frame. Neither normalization replaces the native trigger.
  Both invariants can vanish in a type N wave even with nonzero tidal fields.
  Conversely $W_n=0$ on conformally flat FLRW with nonzero Ricci curvature.
* **Pressure insertion.** In the isotropic part of v1.3.4 (7.2), using the
  projector requires $T=\epsilon nn+(p+\Pi)h$, equivalently
  $(\epsilon+p+\Pi)nn+(p+\Pi)g$. Putting the enthalpy in front of $nn$
  with $h$ double-counts the pressure. V172 (5.1–3) already inserts only
  $\Pi h$ and transfers work to the material. The legacy additive pressure
  has zero rest energy and no independent density.
* **Spherical lapse.** In Addendum E (E.32), a comoving normal with unit
  lapse has zero acceleration. To test the proposed force use
  $ds^2=-N^2dt^2+X^2dr^2+R^2d\Omega^2$, $n=N^{-1}\partial_t$ and
  $\partial_r\log N=-\partial_r(p+\Pi)/(\epsilon+p+\Pi)$ in the isotropic limit.
  The mass relation becomes $1-2m/R=-(\partial_tR/N)^2+(R'/X)^2$.
  The code tests this Euler gradient locally. Spatial gradients vanish
  in the homogeneous evolution below.

## Transport and the saturation bound

For the older law set $M=\lambda(\chi)+2\mu(\chi)/3\ge0$,
$\tau=3\alpha/\sqrt{\theta^2+\theta_0^2}$ with positive $\alpha,\theta_0$
and $\Pi_\infty=-\tau M A\theta$. This uses the factor-of-three convention
in (7.8), with $\alpha_{\rm E.22}=3\alpha$. Then

$$|\Pi_\infty|\le3\alpha M.$$

For the simple relaxation equation, write $L(t)=\int_0^t dt'/\tau$.
The initial value has weight $e^{-L(t)}$ and the remaining positive
kernel has total weight $1-e^{-L(t)}$. Thus for bounded $M$,
$|\Pi(t)|\le\max(|\Pi(0)|,3\alpha\sup M)$. At nonzero phases of
$|I_R|\sim\rho^{-\nu}$ this forces $8\pi G|\Pi|/\sqrt{|I_R|}$ to zero
for bounded $G$. No bound on gradients or earlier backreaction follows.

For V172, $\zeta/\tau$ is a constitutive choice, for example $w c_{\rm MEM}^2 g$
in (5.11). The target inequality uses this ratio in place of $M$.
The full variable-coefficient law (5.4) has different stress dynamics.
With $Z=A\zeta$ define

$$D=\theta+\partial_t\log[\tau/(\zeta T)]-\dot A/A,\qquad
\dot\Pi=-Z\theta/\tau-(1/\tau+D/2)\Pi.$$

The effective rate can be negative. The convex-average stress bound cannot
be carried over. The code reports the two residuals separately and uses
$Z$ in the entropy correction $\tau\Pi^2/(2ZT)$ and retained-order entropy
production $\Pi^2/(ZT)$. Use $bT\dot s=-\Pi\theta$. An exact nondissipative
region requires $\Pi=\dot\Pi=0$ before logarithms or divisions. An isolated
crossing needs matching analysis. There is no stress reset or epsilon floor.
For fixed $K_\star$, the directional derivative at $K>0$ is
$nA(1-A)(I_R\delta I_R+I_P\delta I_P)/K^2$, zero at the joint origin.
This handles the gate contribution to a perturbation, not the full metric
principal symbol.

### An independent way to evolve the active scalar

Where $b,T,\tau,Z>0$ define $Y=\Pi\sqrt{\tau/(bZT)}$. The specific
entropy correction is exactly $Y^2/2$. Conservation of material number
gives $\dot b/b=-\theta$, so the logarithmic derivative of the square
root is $D/2$. The full transport equation therefore implies

$$
\dot Y+Y/\tau=-\theta\sqrt{Z/(b\tau T)},\qquad
\Pi=Y\sqrt{bZT/\tau}.
$$

This removes explicit curvature derivatives from the **scalar evolution**
on the active branch. It does not remove them from spatial pressure
gradients in the momentum equation. The transform degenerates at zero
viscosity. No continuation rule or change of differential order for the
coupled system follows.

The convex-average argument applies to $Y$ with target
$-\theta\sqrt{\tau Z/(bT)}$. In particular, if $Z=\tau M A$ with
$0\le M/(bT)\le C$, the target magnitude is at most $3\alpha\sqrt C$.
The conversion back to pressure can still grow with density. For the toy
below $Z/(\tau bT)=(1+\gamma)c_{\rm MEM}^2 A$, so with zero initial stress
the full law implies $|\Pi|/\epsilon\le3\alpha(1+\gamma)c_{\rm MEM}^2$
throughout the active branch. This is a relative bound, not a constant
pressure ceiling. At the example settings it equals 0.0004.

## Prescribed echo experiment

Set $s=-\log\rho$, $\theta=-q/\rho$, $I_R=e^{\nu s}\cos(2\pi s/P)$.
For the V172 diagnostic only, prescribe the quadrature sine as $I_P$ with
the same amplitude. This extra input is synthetic. Use $T=1$,
$\zeta/\tau=M_0e^{gs}$. The code evolves two independent stresses from zero.
For the historical law $\tau/\rho\to3\alpha/q$ and
$d\Pi/ds+(\rho/\tau)\Pi=qMA$. For the full law multiply the proper-time
drive and rate above by $\rho$. A frozen affine exponential midpoint step
also evolves the tangent multiplier. Grade each quarter period toward the
zero of $I_R$ with a fourth-power mesh to resolve narrow dips.

At $\nu=2.4$, $q=0.6$, $\alpha=0.25$, $\theta_0=0.1$, $P=1$, $K_\star=20$,
$M_0=0.02$ and $g=0$, six periods give the following local reference values.

| Steps per period | Historical stress | Full stress with quadrature dual |
|---:|---:|---:|
| 256 | 0.0145302845 | 0.0219929822 |
| 512 | 0.0145301986 | 0.0219929708 |
| 1024 | 0.0145301770 | 0.0219929679 |

The two runs differ in **both** trigger and transport. The historical
ceiling is 0.015. At the final crest the historical direct ratio is about
$1.085\times10^{-5}$, compared with $0.005998$ for $g=\nu/2$. This growth
test probes a conditional scaling, without selecting a function of $\chi$.
The scalar return factors are sensitivities at fixed driving history.
A test perturbs initial stress independently. A finite echo product is
insufficient to infer stability of gravitational modes.

## Matched echo comparison

The [eight-stage programme](STRONG_FIELD_PROGRAMME.md) separates scalar tests from the future coupled work. The `SF-DIAGNOSTICS-2` report keeps the preceding #85 outputs and adds `matched_echo`. To verify an old receipt use its original revision. The new comparison needs the numerics extra. For a checkout with both report dependencies use `python -m pip install -e ".[historical]"`.

**What changes the stress?** On the same prescribed history let $I_P=d e^{\nu s}\sin(2\pi s/P)$ and $M=M_0 e^{gs}$. Set $n=2$. Keep the signed component, phase, $T=1$, relaxation law, zero initial stress and forcing grid fixed. Evolve three scalar equations at the same midpoints.

| Arm | Trigger | Equation |
|---|---|---|
| A | Historical even power of $I_R$ | Simple relaxation |
| B | Synthetic dual profile, $K=\sqrt{I_R^2+I_P^2}$ | Same simple relaxation |
| C | Same trigger as B | Full law including $\dot A/A$ |

B is an intermediate control. $B-A$ changes only the trigger under simple relaxation. $C-B$ changes only the transport under the dual trigger. Report signed differences, never a universal causal attribution. The reverse order would require a full-law solution at zeros of the historical trigger.

### Independent integral

Write $a_i(s)$ for the activation of arm $i$ and use the exact primitive

$$
F(s)=\frac{q\,\mathrm{asinh}(q e^s/\theta_0)-\sqrt{q^2+\theta_0^2 e^{-2s}}}{3\alpha},
\qquad F'(s)=\rho/\tau .
$$

For each period $[l,r]$, the endpoint is

$$
\Pi_i(r)=W_i(l,r)\Pi_i(l)+\int_l^r qM(s)a_i(s)W_i(s,r)\,ds.
$$

$W_A=W_B=\exp[F(s)-F(r)]$. For C multiply that expression by
$\exp[(q+g)(r-s)/2]\sqrt{a_C(r)/a_C(s)}$. This follows by integrating the full logarithmic rate, including the modulus derivative. The independent implementation uses only the profile parameters. Adaptive quadrature with a change of variable about each signed zero avoids using the equation sampler, its gate derivatives or the midpoint stepper. Its reported errors are quadrature estimates, without interval certification.

The receipt includes per-period stress, the scalar transfer derivative $W_i(l,r)$, gate extrema and their times, and the maximum stress at the sampled nodes with its time. All times are $s$. For the continuous gate extrema include the endpoints and the minimum from $\nu d^2\tan^2(\omega s)-\omega(1-d^2)\tan(\omega s)+\nu=0$, with $\omega=2\pi/P$. Record the earliest zero for $d=0$. The signed-only component crosses at $P/4$ even if floating-point cosine never equals zero. The zero-dual control stops before the first crossing with `BLOCKED_ZERO_MATCHING` and no full endpoint. No extrapolation or stress reset is performed.

### Six-period results

The baseline test fixes 256, 512, 1,024 and 2,048 steps per period. For **each arm**, absolute error against direct quadrature at the sixth endpoint must decrease at every refinement and be below $10^{-8}$ on the finest grid. The growing-modulus cases missed that absolute tolerance at 2,048. A follow-up added 4,096 through 32,768 by doubling for these cases, retaining all earlier results. An unresolved nonbaseline profile returns `INCONCLUSIVE`. The test applies to the final endpoint. The maximum over earlier period errors is reported separately.

| $g$ | $d$ | Integral A | Integral B | Integral C | Largest final error, finest grid | $(C-B)/(C-A)$ |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1 | 0.01453017 | 0.01464894 | 0.02199297 | 1.81e-9 | 98.41% |
| 0 | 0.5 | 0.01453017 | 0.01461248 | 0.02186929 | 1.81e-9 | 98.88% |
| 0 | 0.1 | 0.01453017 | 0.01456073 | 0.02171009 | 4.08e-9 | 99.57% |
| 1.2 | 1 | 8.03358241 | 8.03576990 | 14.54505040 | 6.89e-9 | 99.97% |
| 1.2 | 0.5 | 8.03358241 | 8.03552941 | 14.53528035 | 6.89e-9 | 99.97% |
| 1.2 | 0.1 | 8.03358241 | 8.03499128 | 14.51979331 | 6.87e-9 | 99.98% |

Errors are rounded up. Earlier periods reached a maximum absolute error of $3.11\times10^{-8}$ on the finest retained grids. The endpoint test does not bound the continuous trajectory. Each comparison is conditional on the specified profile and A → B → C order. A positive or negative endpoint label requires the integral and both finest grids to agree outside $10^{-12}$. Peak labels use the two finest meshes. Values all inside that band give a tie. Mixed signs or ambiguous values remain unresolved. The percentage is omitted on an unresolved endpoint test or denominator. No percentage is a pass criterion.

Both changes increased the stress in these six profiles. At the last period the direct C pressure transfer changed from about 0.607 at $g=0$ to 1.105 at $g=1.2$. Growth in a dimensional pressure perturbation can accompany decay of the normalized entropy variable. These scalar sensitivities do not measure gravitational stability.

### Reproduction and retention

Run the two strong-field commands at the top and the [D5 commands](HIST001D_D5.md) on new output paths. The matrix runs both pairs from the installed package and checks SHA-256 digests. Successful main pushes retain the two JSON reports, commit identifier and checksums separately from D2e. Each profile is bound to the campaign ID and each grid to its profile and resolution. Full replay is environment-specific. The archived source lock, provider graph and development-only data roles are unchanged.

## Coupled contracting fluid with and without shear

BIANCHI_I_FLUID_1 is a newly specified **toy** with a stationary spectator,
no shear modulus, no extra species, and no fit. Take the contracting flat
Bianchi I branch, zero spatial gradients, $u=-\log a$ for the mean scale
factor, $h=|H|$, $b=e^{3u}$ and $\epsilon=b^{1+\gamma}e^{s_{\rm mat}}$.
Then $p=\gamma\epsilon$, $T=\epsilon/b$, $w=(1+\gamma)\epsilon$,
$\zeta/\tau=w c_{\rm MEM}^2$. Initial energy and scale factor are one,
stress and entropy zero. Use $x=\Pi/\epsilon$, $f=1+\gamma+x$.
With traceless diagonal shear $\sigma_i=\sigma_{i0}e^{3u}$ and $S=\sum\sigma_i^2$,

$$3h^2=\epsilon+S/2,\quad H_i=-h+\sigma_i,\quad
\dot H=-(\epsilon f+S)/2,\quad (\log\epsilon)'=3f,\quad s_{\rm mat}'=3x.$$

Primes in this section denote $d/du$. Write $D_i=\dot H_i+H_i^2$.
The dual vanishes and $I_R=4[\sum D_i^2+\sum_{i<j}(H_iH_j)^2]$.
As an independent check $I_R=8E^2+2(\epsilon^2+3p_{\rm eff}^2)
-(\epsilon-3p_{\rm eff})^2/3$, with $E^2=\sum(D_i-\bar D)^2$.
Resolve the implicit derivative of the gate by writing
$(\ln I_R)'=L_u+L_x x'$ and $\beta=n(1-A)$. Substitution in (5.4) gives

$$
(1-x\beta L_x/2)x'=
3(1+\gamma)c_{\rm MEM}^2 A - x/(\tau h)+x\beta L_u/2.
$$

Stop on loss of positive inertia or a nonpositive implicit denominator.
Integrate comoving entropy production independently and compare it with
$s_{\rm mat}-\tau\Pi^2/(2ZTb)$. Record the constraint, work, full transport
residual, stress ratios and local speed proxies of (4.9–15). There is no
claim of FTH4 coverage. The off control sets $c_{\rm MEM}^2=0$.

For $\gamma=1/3$, $c_{\rm MEM}^2=0.001$, $\alpha=\theta_0=0.1$, $K_\star=30$,
$n=2$, RK4 at 64, 128 and 256 steps to $u=2$ gives the following 256-step results.

| Initial shear | Proper time, off | Proper time, active | Final active energy | Final $S/(6h^2)$ |
|---|---:|---:|---:|---:|
| (0,0,0) | 0.850163595 | 0.850055283 | 2986.7925 | 0 |
| (0.2,−0.2,0) | 0.796711268 | 0.796641875 | 2986.8588 | 0.685496 |

An independent test uses SciPy DOP853 in $(\epsilon,Y,t)$, solves the
algebraic relation $x=Y\sqrt{(1+\gamma)c_{\rm MEM}^2 A(x)}$ on the tested
branch by bracketing, and computes curvature from its Ricci/Weyl
decomposition. The evolution has no explicit gate derivative. At all 257
nodes, relative energy and absolute proper-time differences must each
stay below $10^{-9}$. This second integrator is a regression check, not an
interval error bound.

The maximum comoving entropy mismatch was below $1.5\times10^{-11}$ on
both fine grids. The energy of the off control is $e^8$. Both active
runs contract slightly faster to the chosen endpoint. Positive bulk pressure
raises $\dot\epsilon$ during contraction. The positive energy constraint
excludes a bounce in this ansatz. These runs cannot test a spatially localized
bounce, vacuum-wave collapse, a spin-dependent interior or global completion.

## Vacuum controls and remaining tests

The six [collapse preprints](https://github.com/HMarcusWH/math/blob/main/CONTENTS.md)
are benchmark sources. Their proof chains are not independently certified here.

| Source | Executable comparison | What still requires a coupled solution |
|---|---|---|
| I, Theorems A/B | Identical initial history and fixed forcing give the same deterministic scalar transfer. | Prove maximal continuation and uniqueness modulo gauge. Memory shared in the common past cannot select a future by itself. |
| II, Theorem 2.5 | Given the optical collar, terminal cut and normalizations, the limiting transverse length is $(U-B)/(c b_*)$. Infinite $U$ is explicit. | Construct the optical neighborhood, determine the cut and test completeness in each direction. The FLRW run has no such asymptotics. |
| III, Theorems A/B | Trace-free screen tide $\mathrm{diag}(-a,a)/\rho^2$ gives widths $\rho^{(1+\sqrt{1\mp4a})/2}$. With zero null Ricci, shear still focuses. | Propagate Jacobi data through a self-consistent wave train with the elastic shear stress. |
| IV, Theorem A | Stress tangent returns on the prescribed profile. | Reduce gauge and neutral directions and estimate the full rescaled return operator on admissible perturbations. |
| V, Theorem A | Signed oscillating profile, graded integration and growth controls. | Derive the dual, material frame, moduli and backreaction from actual data. |
| VI, Theorems A and 30.1 | In the stated GR family, black region for $b>B$, complete infinity for $b\ge C$, unbounded visible absolute curvature for $b\le C$. | Recompute thresholds for a matched initial family. Track the visible peak separately from the crossing value. |

For a future null vector, $\Delta T_{kk}=\Pi(n\cdot k)^2$.
Positive pressure can increase Ricci focusing even when the timelike
acceleration divergence is positive. Supply **total** Ricci to the optical
equation, never add this diagnostic twice.

The Kerr control uses [Abdelqader & Lake, A.2](https://arxiv.org/abs/1412.8757)
at $M=1$, $r=3$, dimensionless spins 0, 0.9 and 0.999 and polar cosines
0, 0.5 and 1. Its local factor $A/\sqrt{1+(\omega\tau)^2}$ is a
constant-coefficient harmonic screen. Separately compare matched outgoing
news in a common Bondi frame. The receipt uses a synthetic difference.
Neither fixture measures observational leakage. Before active use, supply
an auxiliary or order-reduced realization (§14.6), constraints, boundary
conditions, entropy domain and full characteristic analysis. Preserve
FTH4 CLOSED_SCOPED on its original domain. A matching stress ratio alone
cannot transfer that theorem to this system.
