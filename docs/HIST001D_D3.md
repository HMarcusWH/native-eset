# HIST-001D/D3 and OBS-001-VALIDATION — shared lens measurements

Regression diagnostics only. [Issue #82](https://github.com/HMarcusWH/native-eset/issues/82)
extends [#11](https://github.com/HMarcusWH/native-eset/issues/11). Credit to
[u/Algoartist](https://www.reddit.com/user/Algoartist/) for the reconstructions,
dependency audit proposal and prospective kinematics benchmark.

From an editable checkout with the historical numerical dependencies installed, run

```sh
python tools/hist001d_d3.py
python tools/hist001d_d3.py --d2d
python -m unittest discover -s tests -p test_observable_dependencies.py
```

The first command verifies the source lock, reads the frozen golden summaries
and emits JSON. The second additionally reexecutes all seven D2d grids without
refitting. Keep the receipt with the checkout commit. Each row carries the
signed percentage 100 × (reconstruction / published − 1). Under flat ΛCDM
(H₀ = 70 km/s/Mpc, Ωₘ = 0.3), the circular estimate π(b × stored scale)² Σcrit
differs by at most 1.3756%. The equivalent dispersion c √[b Ds/(4π Dds)]
with b in radians differs by at most 0.6810%. See [SWELLS III, Table 1 and
Eq. 4](https://arxiv.org/abs/1201.1677). Critical-curve mass can depend on lens
geometry. These differences do not estimate a covariance.

## Six development lenses

| Identity | Radius within 2σ | Mass within 2σ | Both cuts |
| --- | ---: | ---: | ---: |
| Historical 180 × 120 | 6 | 6 | 6 |
| Historical spherical | 2 | 2 | 2 |
| D2d 180 | 3 | 5 | 3 |
| D2d 360 through 11520 | 3 | 6 | 3 |

The half-circularization control remains an archived 2/6 conjunction.
The diagonal sum of squared pulls is an intentionally invalid independence
control. Never use it to rank models. The two cuts share the fitted aperture.

## Statistical boundary

Use the same observable graph and term selection for the candidate and matched
reference. Source keys must identify the underlying observation across aliases.
The Set A keys describe conceptual dependencies within a lens, without claiming
verified pixel or spectrum provenance. The stellar branch is prospective only.
Record calibration and provider ancestry even for unscored aliases. Sealed data
remain forbidden. Only one eligible summary can be examined independently here.

The covariance helper checks declared axes and units, finite positive variances,
symmetry and eigenvalues on correlation scale (absolute tolerance 1e-12).
Use real, unmasked numeric arrays. Reduce fixed and redundant input axes
explicitly before propagation. Propagation uses a factor of the checked
correlation matrix. Recheck output rank before any downstream use because
a dependent transformation can produce a singular output.
The receipt traces inherited nuisance identifiers separately from shared
measurement sources. These identifiers do not quantify their correlation.
The linearized mass residual uses the derivative of the model mass at the
observed aperture, including both angle and scale. The illustrative fixed-model
Jacobian assumes the predicted angle is fixed. Include additional shared model
dependencies in the Jacobian or propagate joint draws for actual inference.

**BLOCKED** pending authenticated joint samples with prior handling or
source-supported covariance, uncertainty in geometry and astrophysical priors,
and physical and data-use authorization. A digest format check cannot supply
that evidence. No likelihood, provider admission or holdout access is granted.
D4/D5 still require a disjoint preregistered sample and a same-solution Weyl
derivation before predicting withheld lensing from frozen independent kinematics.
