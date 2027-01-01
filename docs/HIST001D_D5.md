# J2141 disk normalization and historical model boundary

**1 January 2027 · development data only · DISTINCT_HISTORICAL_THEORY**

[Issue #84](https://github.com/HMarcusWH/native-eset/issues/84) credits
[u/Algoartist](https://www.reddit.com/user/Algoartist/) for identifying
the disk discrepancy, the pair inequality, and the importance of scale
and projection. This implementation independently tests those findings.
It makes no use of holdout data and supplies no physical Weyl solver.

~~~sh
python tools/hist001d_d5.py --out runs/d5.json
python tools/hist001d_d5.py --verify runs/d5.json
python -m unittest discover -s tests -p test_freeman.py
~~~

Install the historical extras in an editable checkout. Each scenario
verifies the entire 46-file inventory and three negative records, imports
from a disposable copy, freezes its velocity inputs before the lens
calculation and rechecks the original source. Receipts include hashes,
environments, fitted inputs, feasibility witnesses and limitations. Exact
replay requires the same environment. No table or solver under
research/legacy is edited. The source lock is
fa7e77300d7a6e5f095d3781c23eb96bc57fea4c38f76b155278079d7f19913a.

## Force and projection audit

With $y=R/(2R_d)$ and $F=I_0K_0-I_1K_1$ at $y$, the original disk uses
$GM_d y^2 F/(2R_d)$. For $\Sigma=M_d e^{-R/R_d}/(2\pi R_d^2)$
the [thin exponential disk](https://ned.ipac.caltech.edu/level5/Sept14/Courteau/paper.pdf)
gives $2GM_d y^2 F/R_d$. Multiply only the disk **squared** speed by four.
The projected disk already uses the configured mass. The configuration
calls the disk Freeman and documents fitted overrides. No intentional
suppression or compensating lens convention is established by these files.

An independent Newtonian test differentiates the planar potential by
transferring the derivative to the source. For $x=R/R_d$, ring radius
$s$ and $m=4xs/(x+s)^2$, the dimensionless squared speed is

$$\frac{1}{\pi}\int_0^\infty e^{-s}
\left[\frac{x^2+s^2}{x+s}{\bf K}(m)-(x+s){\bf E}(m)\right]ds.$$

The split $s=x\pm u^2$ resolves the logarithmic singularity. Numerical
integration stops at $x+60$. The quadrature error estimate excludes
tail and roundoff errors. Check the nine positive observational radii
and $100R_d$ to relative tolerance $2\times10^{-10}$. At the latter
radius $Rv^2/(GM_d)$ is 0.250112712 historically and 1.000450847 by rings.

### No refit

| Scenario | Historical velocity χ²/8 | Radius (arcsec) | Mass at observed radius ($10^{10}M_\odot$) | Set A both cuts |
|---|---:|---:|---:|---:|
| FROZEN | 1.108721 | 0.992112 | 6.344180 | 6/6 |
| FREEMAN_FIXED | 2710.947633 | 3.044254 | 12.256491 | 0/6 |
| FREEMAN_QUARTER_ANCHOR | 1.108721 | 0.283847 | 4.875711 | 2/6 |
| FREEMAN_LIGHT_SCALE | 17435.810186 | 3.755796 | 32.462025 | 0/6 |

The ten-row velocity statistic retains its original divisor. The radius
pull goes from +1.246 to +24.047 with the coefficient correction.
Quartering the J2141 disk mass recovers the original velocity output bytes
but gives a −6.624 radius pull. Only the J2141 anchor mass changes in the
quarter experiment. Only its disk half-light radius changes to 6.17 kpc in
the light-scale sensitivity experiment, holding the fitted masses fixed.

For all three derived identities the same Freeman operation applies to
each of the six Set A models and their J2141 anchor. The six catalogue
masses are unchanged. Recompute the acceleration transition radius,
anchor and lens gate features, shadow gradient, projected baryonic
weights, circularization and root. Keep the original reg_v2 coefficients
and 180 × 120 Set A grid. Each of the 28 lens grids (including J2141)
showed one sampled sign change. This does not certify continuum root
uniqueness. Prior D2d 3/6, spherical 2/6, half-circularization 2/6 and
RangeFinder controls retain their original identities. Their derived
Freeman variants would need new executions.

## Observation conventions and monotone response

[Dutton et al., SWELLS II](https://arxiv.org/abs/1101.1622), Table 2
and §3, give disk $R_{50}=6.17\pm0.32$ kpc, exponential scale
$3.68\pm0.19$ kpc, projected axis ratio $0.31\pm0.02$ and a ring
inclination $78.5\pm1.2$ degrees. The fitted radius 13.4268 kpc gives
$R_d=8$ kpc. At constant stellar mass-to-light ratio the light and mass
scales should coincide. Two exact exponential profiles with the fitted
and photometric scales would require
$\Upsilon(R)\propto\exp[R(1/3.68-1/8)]$ with R in kpc. No such gradient
prior is supplied. The archived table gives a Chabrier disk
$\log_{10}(M_\star/M_\odot)=10.88\pm0.07$, whereas the fit overrides
the mass with $1.27316\times10^{11} M_\odot$. The sensitivity case
imposes neither a new mass prior nor a refit.

Table 4 contains folded emission-line velocities uncorrected for inclination
or smearing. The original ten rows are preserved. For §6 comparisons use
the six positions beyond 2 arcsec. The source combines Hα and [N II]
and uses only the east side beyond 3.5 arcsec. The supplied folded table
does not reconstruct the raw spectra or warp. THIN_DISK_GAUSSIAN_BIN_V1
models a thin disk with line emission scale 1.51 arcsec, a circular Gaussian
PSF of FWHM 0.60 arcsec, a centered 1 arcsec major-axis slit and rectangular
0.593 arcsec extraction bins. Use the archived 2.4388185654 kpc/arcsec.
Integrate the line-of-sight numerator weighted by $\sin i\cos\phi$ and
the flux separately. This explicit first-moment approximation differs
from a fit to the original spectra. The PSF shape, bin window and radial
emissivity are assumptions. No dust, thickness or ring model is inferred.

For positive intrinsic speeds $v_i$ and monotone enhancement
$1\le a_i\le a_{i+1}\le1/\sqrt{0.05}$, let $q=v_j/v_i$ for $j>i$.
The maximum absolute standardized residual must be at least
$(qV_i-V_j)/(\sigma_j+q\sigma_i)$. Check all 36 pairs and the single-row
box bounds. At the fitted scale, 7.22 and 11.56 kpc give 4.747227802,
attained by the independent linear program.

After projection, minimize $\|(Ma-V)/\sigma\|_\infty$, where $M$ includes
both intrinsic baryonic speed and the flux-normalized slit operator.
Write $Ma=T_0+\sum_j T_j d_j$, where $T_j$ is the tail sum of columns
starting at j, $d_j\ge0$ and $\sum d_j\le\sqrt{20}-1$. The smallest
positive-denominator tail ratio yields a projected pair bound. To check
the LP independently for any signed $z$ with $\|z\|_1\le1$, put
$w_i=z_i/\sigma_i$. A lower bound is

$$w^t(T_0-V)+(\sqrt{20}-1)\min(0,\min_j w^t T_j).$$

Report both the attaining enhancement and signed weights. Require primal
feasibility and agreement with the lower bound within $2\times10^{-7}$.
These are floating-point diagnostics on discrete grids, not global
significance levels or interval certificates.

| Radial × azimuthal bins, 0–12 arcsec | Fitted scale, outer minimax | Light scale, outer minimax |
|---|---:|---:|
| 120 × 128 | 7.105629 | 1.531586 |
| 240 × 256 | 7.105629 | 1.531526 |
| 480 × 512 | 7.105629 | 1.531531 |

The projected pair at 2.370 and 4.740 arcsec attains the fitted-scale
bound. The light-scale case can fit those six rows within two quoted
errors **only as an existence test for a free monotone response**. The
unchanged gate has outer χ² about 13,042 and 85,950 respectively.
The LP witness never feeds the lens model. This invalidates extrapolating
the fixed-scale obstruction to all baryons or all ESET models.

## HIST-001E disposition and issue audit

[Issue #12](https://github.com/HMarcusWH/native-eset/issues/12) option B
applies. Preserve the pinned HIST-001C register (SHA-256
546a56e363524c07c0e19cae46edca04408e041ff9cb28ba6661e103f3beface).
The receipt returns its eight unresolved obligations and the separate
DISTINCT_HISTORICAL_THEORY classification. No impossibility theorem
about a future action completion is asserted.

| Obligation | Evidence and missing derivation |
|---|---|
| E1 | Legacy HIST-001-SWELLS-J2141-SETA-FROZEN is a finite quasi-static scalar recipe in physical kpc, km/s, solar masses and arcsec. Its files supply no covariant action. V172 §§2–3 uses signature −+++, fixed $M_P^{-2}=8\pi G$, Einstein frame, metric, scalar, three material labels, entropy, pressure memory and SM fields. The reversible Lagrangian is $M_P^2R/2-(\nabla\chi)^2/2-U-\epsilon-\mu S+L_{SM}$ with advected entropy. |
| E2 | Legacy $g=g_b/\epsilon(r)$ can match a radial flux equation under spherical symmetry and regular origin. The disk geometry does not imply that reduction. V172 §13 requires $I_{\rm struct}F_{\rm charge}G_{\rm loc}$. The fitted radial law remains active at fixed positive radius even when native charge vanishes. No general identification or derived charging dynamics. |
| E3 | Setting the fitted response to zero recovers its Newtonian force. It supplies no Einstein constraints, Bianchi/entropy proof or off-state field solution. |
| E4 | Assignment of equal potentials and a circularized projected mass is phenomenological. Section 13.3 requires common coefficients, source, domain and boundary data for the elliptic no-slip argument. Same-solution relativistic Weyl lensing is missing. |
| E5–E8 | No cosmological perturbations, CMB/growth transport, equivalence proof, provider or graph change. V172 source SHA and MK107 limitations remain in the [crosswalk](SOURCE_CROSSWALK.md). |

All [15 GitHub issues](https://github.com/HMarcusWH/native-eset/issues?q=is%3Aissue)
were checked against main 09cb506. Software integration and scientific
closure remain separate.

| Issues | Disposition |
|---|---|
| #3, #10, #31, #33 | Closed. Preserve the historical solver, crosswalk, knot and critical-density controls. |
| #8, #68 | The original PR train was integrated. Original accelerated RNG, 600 checks, release review and archival readback are separate requirements. See [closeout](HIST001_PR_INTEGRATION_CLOSEOUT_2026_11_30.md). |
| #14, #17, #19, #27, #35 | Preserve the mesh diagnosis, structured replay and interval work. The original all-radius numerical error budget, root topology and physical outer continuation do not follow from these sampled grids. |
| #11, #82 | PR #83 supplied [D3](HIST001D_D3.md). Reuse source ancestry and separate pulls. Radius and observed-aperture mass share measurements. Joint scoring stays blocked without verified covariance or samples. No new D4 sample was opened. |
| #12, #84 | Separate theory identities and reproducible disk controls above. Physical D5 and external validation remain open. |
