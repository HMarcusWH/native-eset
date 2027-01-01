# Native ESET — research repository

**1 January 2027 · Strong-field programme** — [SF-1 through SF-8](docs/STRONG_FIELD_PROGRAMME.md) are individually addressable with `python tools/project_plan.py --packet SF-2`. The [matched echo comparison](docs/STRONG_FIELD.md#matched-echo-comparison) separates the trigger and the transport equation on six prescribed profiles. The zero-dual case stops at the first unhandled crossing. Scientific status remains `SCIENCE_BLOCKED`.

**1 January 2027 · research diagnostics** — [Strong-field benchmarks](docs/STRONG_FIELD.md) compare the historical signed gate with v1.7.2 full transport and evolve contracting fluid examples. [J2141 and Set A](docs/HIST001D_D5.md) reproduce the Freeman normalization discrepancy (#84), including the 0/6 fixed-mass result. The original source-locked 6/6 is a historical regression. No scientific admission or holdout use.

**2 December 2026 implementation checkpoint (nonpromoting):** PR #76 merged into `62dfcf1d48f643b5fc957de286c3b94f0a090cc1`; exact-main CI/archive remain pending. PR #75 exact-main archive/readback complete. New [CLASS reference integration contract](docs/CTRL001_CLASS_REFERENCE_INTEGRATION.md): CLASS v3.3.4 exact upstream commit/tree pinned; independent GR-only adapter, source-tree validation, actual output parser/comparators and receipts implemented. Local 86 targeted tests pass (11 skipped), 19 new CLASS contract tests. Actual upstream compilation and Boltzmann execution NOT_RUN locally (source acquisition unavailable); new dedicated installed-wheel upstream CI for both fixed GR presets is required. No scientific promotion.


**2 December 2026 implementation checkpoint (nonpromoting):** Repaired PR #75 merged into `ba6d0c130736762c37e90b7bc943278f2c2c02b1`; exact-main CI/archive remain pending. PR #74 exact-main archival/readback is complete. Both repaired BG8 campaigns freshly reproduced original campaign bytes. New [P2 integration contract](docs/MICRO001_P2_INTEGRATION.md): Recovered exact R34 HYREC-2 archive (48 manifest members, 16 runtime files); archived parent raw/table exact. Fresh parent and successor internal P2 each pass 12/12 new scoped gates; successor installed-wheel fresh full BG8→P2 receipt verification PASS. Original stock reference and STEP16 full oracle remain unrecovered. R34/BG8 SI density convention offset 0.0265693% retained; no physical thermal closure, P3 admission or authority inheritance.


**1 December 2026 implementation checkpoint (nonpromoting):** PR #74 merged into `4bd596277c28d47bd4d5ecca1fdf60cf6a47bc55`; exact-main CI/archive remain pending. PR #73 exact-main archival/readback is complete. New [BG8 integration contract](docs/MICRO001_BG8_INTEGRATION.md): Source-locked R31 PRIMAT bridge runs both parent and derived successor, 894 audited nuclear integrations, all eight per-branch aggregate/witness gates pass, 1,952 parent response cells within 1e-4; both full receipts verified from installed wheel. Historical successor original wrapper/payload/full oracle remain unavailable. New internal execution only; no composition authority inheritance or provider admission.


**1 December 2026 implementation checkpoint (nonpromoting):** PR #73 merged into `b2fa7e5f96e11071c696ead20340c40054be3b18`; exact-main CI/archive remain pending. PR #72 exact-main archival/readback is complete. New [successor integration contract](docs/NATIVE001_SUCCESSOR_INTEGRATION.md): Source-derived internal successor campaign 31/31 original gates, 5/5 homogeneous controls, 2201x48 newly generated. Exact archived STEP11 trajectory and identity payload NOT_RECOVERED. Sealed recorded graph identity and new adapter identity remain distinct; D/H validation weight zero. No provider or downstream authority inheritance.


**1 December 2026 implementation checkpoint:** PR #72 historical GD merged into `69beeeae6b42b010490e66216ba4737ed3bb1912`; postmerge CI/archive remain pending. The frozen native P1R internal background adapter is now implemented in this candidate, see [integration contract](docs/NATIVE001_P1R_INTEGRATION.md). Exact VC1 archive and original fixed-mass Radau replay (2,201 × 48; 105,648 binary64 equal locally). Prior segmented original 31/31 acceptance, new homogeneous off controls, strict dedicated CLI and fresh receipt verification. No current physical-output admission; conventional CDM retained. Independent external review and full CI remain outstanding.


**New session? Start with [docs/START_HERE.md](docs/START_HERE.md), the [master build plan](docs/BUILD_PLAN.md), and the [source recovery crosswalk](docs/SOURCE_CROSSWALK.md).** These are living engineering navigation, not scientific authority. Run `python tools/project_plan.py` to inspect the machine-readable packet map.

**30 November 2026 source-integration snapshot:** all 28 original closeout PRs have merged, including #7 as diagnostic-only software. Main at this checkpoint is `17f1182c41600bac6dc0aa94ae828d02751c3e3e`; exact tested candidate had 1310 passing tests per platform and 544 manifest entries. Final [postmerge CI](https://github.com/HMarcusWH/native-eset/actions/runs/46425029129) and release/Drive readback remain separate gates. See [the complete integration record](docs/HIST001_PR_INTEGRATION_CLOSEOUT_2026_11_30.md). This is not a new controlling release or a validation of ESET. The original October B2 descriptions below are retained historical context.

**HIST-002-GD implementation checkpoint (30 November 2026):** the separate historical variable-F G-D backend is implemented in this candidate source tree. Exact original notebook and full 601 x 20 oracle stay external; local original-cell execution, full-row comparison, independent arithmetic and installed-wheel verification passed. See [HIST002_GD_INTEGRATION.md](docs/HIST002_GD_INTEGRATION.md) for immutable source pins, exact CLI and nonclaims. CI/merge/release evidence must be verified separately. Current v1.7.2 physics is unchanged.

## Retained B2 final predeployment bootstrap (28 October 2026)

**Infrastructure version 0.1.0 — 28 October 2026.** This is the frozen bootstrap for a research repository, not a completed or validated ESET cosmology. Historical J2141/G-D, current v1.7.2 physics and external scientific solver adapters still require their separate source-preserving imports.

B2 audits and repairs B1r1 rather than merely renaming it. It contains the read-only ESET Theory-State reader and original authority resolver, strict scientific identities, numerical reference runner, data-use checks, source locks, receipts, regression tests, packaging tools and CI configuration. The original B0 ZIP remains byte-identical in `provenance/`.

## Install and verify

Use Python 3.10 or later. Only Python 3.13 on this Linux build host was executed locally; the configured GitHub Windows/Linux matrix has **not** run. The runtime uses only the Python standard library.

From this source directory, with package-index access:

```bash
python -m venv .venv
# Activate .venv using your platform's usual command.
python -m pip install -r requirements/ci-constraints.txt
python -m pip install --no-build-isolation --no-deps -e .
python tools/check_manifest.py
python tools/security_audit.py --manifest MANIFEST_SHA256.json
python -m pytest -q
python -m native_eset doctor
```

For offline runtime installation, install the wheel supplied under the release bundle's `release/dist/` directory:

```bash
python -m pip install --no-index --no-deps /path/to/native_eset-0.1.0-py3-none-any.whl
python -m native_eset doctor
```

This does not install pytest, Ruff or build tooling. They must be available separately to execute those checks. `doctor` verifies embedded source locks; it does **not** certify CI, scientific validity or repository permissions.

## First reproducible computation

The source bundle provides two reference fixtures:

```bash
python -m native_eset run --spec tests/fixtures/E_of_z.json --out runs
python -m native_eset run --spec tests/fixtures/chi_dimensionless_of_z.json --out runs
python -m native_eset verify --receipt runs/<run-id>/receipt.json --expected-sha256 <printed-receipt-digest>
```

These are external GR/ΛCDM controls, not ESET predictions. Run identifiers bind the validated specification, implementation files, finite-model identity and actual execution environment. A rerun never overwrites an existing run. Numerical refinement checks are **not rigorous error certificates**. Receipt verification establishes recorded-byte consistency, not independent execution or author authentication; preserve the expected digest separately.

## Read the existing ESET graph

The release includes the source lock and unchanged original resolver, **not the private 31-file graph corpus**. Acquire the exact bytes through authorized access, then:

```bash
python -m native_eset graph validate --graph-dir /secure/eset-graph
python -m native_eset graph node eset:module:mem --graph-dir /secure/eset-graph
python -m native_eset graph neighbors eset:module:mem --predicate REQUIRES --graph-dir /secure/eset-graph
python -m native_eset graph explain eset:provider:bg8-current-bbn-composition-v0.1 --graph-dir /secure/eset-graph
```

The pinned snapshot is v0.16.39: 31 files, 7,030 records including 3,003 relations, 246 primary verdicts, 219 resolver partitions and 202 summaries. Later research annexes are not silently merged into this snapshot. ESET's own resolver controls scientific scopes; RHKG-inspired traversal is navigation, not proof. Existing scoped background/composition admissions remain distinct from empirical validation, P3 and production scoring.

## What to read before changing source

- `AGENTS.md`: contributor rules and historical-model separation.
- `docs/BUILD_STATE.md`: implemented scope and real outstanding work.
- `docs/FINAL_AUDIT.md`: reproduced B1r1 defects and repairs.
- `docs/THREAT_MODEL.md`: integrity guarantees and their boundaries.
- `docs/RELEASE_PROTOCOL.md`: immutable releases and multi-turn handover.
- `registry/equation_bindings.json`: implementation-to-equation crosswalk.

Use the supplied `verify_final_bundle.py` on the complete release ZIP before import. Commit the `native-eset/` source subtree, not generated wheel, sdist or run outputs. Preserve B0 as historical evidence; do not rebuild the already working infrastructure instead of importing the actual historical solvers.

## Publication and remaining gates

No open-source license has been selected for new ESET code. Keep the initial repository private pending the owner's licensing/publication review. Do not publish raw scientific graph partitions, private catalogs, credentials or unreviewed third-party code. This build does not change Drive sharing or canonical scientific records.

**Ruff and real GitHub Actions: NOT_RUN.** The local audit uses actual tests, compile checks, graph replay, distribution builds and cold wheel execution; it does not relabel those as a Ruff or Windows CI pass. Full results and exact hashes are supplied in `release/FINAL_BUILD_RECEIPT.json` of the release bundle.

## HIST-001 — original March 2026 J2141 / six-lens SWELLS regression

The source-exact historical DM-A solver has been recovered into `research/legacy/hist001/swells_pack_v2` with SHA locks, frozen J2141/Set A fixtures, negative projection controls and a read-only execution wrapper. This is a historically *fitted regression*, **not** a Native ESET v1.7.2 model or an independent lensing validation.

```bash
python -m pip install -r requirements/hist001-constraints.txt
python tools/replay_hist001.py --out runs/hist001 --ablation
```

See `docs/HIST001_INTEGRATION_PLAN.md` for the detailed next integration steps and negative controls. The original 1,214,157-byte triad archive is retained externally with SHA-256 `283490087c81068286303419afc98fa150c3edf9868d3dc4cb72faba0f9d1a1e`.

## HIST-001A/3 — Installed historical CLI (source-locked, fitted regression ONLY)

The restored historical J2141 + six-lens SWELLS Set A solver now has a separately scoped installed package command. Install the optional pinned numerical environment, supply a separately verified frozen March source-root, and do not treat its fitted outputs as current v1.7.2 physics:

```bash
python -m pip install -r requirements/hist001-constraints.txt
eset historical j2141 --source-root research/legacy/hist001 --out runs --strict --ablation spherical
eset verify --receipt runs/<hist001-run-id>/receipt.json --source-root research/legacy/hist001 --expected-sha256 <separately-saved-digest>
eset doctor --historical-source-root research/legacy/hist001
```

The historical source pack is **not** installed with the wheel. The command verifies all 46 original source/config/data files and three archived negative records before executing a disposable copy. It then verifies full numerical tables, central Set A 6/6 and spherical 2/6 negative, retains content-addressed receipts, and refuses refits, modified sources, unrestricted physical outputs or false held-out status. The geometry robustness 4×1,000 campaigns remain **archived** pending HIST-001B. See `docs/HIST001A_3_CLI_RELEASE.md`.

The repository's actual GitHub CI gates are recorded on PRs; old B2 predeployment notes above describe the original archived B2 ZIP, not the current merged GitHub code.

## HIST-001C read-only historical model crosswalk

HIST-001C adds a separately pinned, noncanonical J2141/SWELLS Set A equation and
identity descriptor. It source-verifies nine original numerical statements and
records eight **unresolved** modern Native ESET v1.7.2 compatibility obligations,
without editing the sealed 31-file Theory-State graph, inferring a modern
provider, or claiming independent historical validation. Execute:

    python tools/hist001c_crosswalk.py --source-root research/legacy/hist001

An optional `--graph-dir` replays the approved sealed graph's original resolver
read-only if those private files are independently available. See
`docs/HIST001C_READONLY_EQUATION_CROSSWALK.md`. HIST-001B RangeFinder source-
exact reproduction remains blocked under [issue #8](https://github.com/HMarcusWH/native-eset/issues/8); [PR #7](https://github.com/HMarcusWH/native-eset/pull/7) merged only the diagnostic software.


## HIST-001D — frozen-model numerical sensitivity (nonpromoting)

The historical six fitted Set A lenses have an executable no-refit radial/angle
grid-sensitivity test: the original 180-point/120-angle calculation passes 6/6,
but radial grids of 90 and 360 points pass 2/6 and 3/6 respectively. This
exposes **numerical sensitivity of the historical projection**, not new
observational data, Native v1.7.2 falsification, or a physical Weyl solution.
Run `python tools/hist001d_convergence.py --source-root
research/legacy/hist001 --out runs/hist001d_d2`; inspect
`docs/HIST001D_CONVERGENCE_AND_SOURCE_REGISTER.md`. The independent holdout
remains unselected and unscored.

## HIST-001D/D2b — source-locked projection/root error attribution

A new strictly historical **nonpromoting** 2×2 density-grid versus radial
projector/root-grid test identifies why the originally fitted 180-point Set A
calculation passes 6/6 while its 360-point evaluation passes 3/6: the
projection/root-grid factor determines those failures in the tested factorial
comparison, not shadow-density grid resolution alone. Independent finite-domain
Hernquist integration exposes 180-point bulge-mass underintegration, the
original first-root interpolation differs from a consistent quadratic-target
bracket root, and the disc trapezoid omits its final periodic angular interval.
No old source, model fit, blind holdout, canonical graph or physical-provider
claim is altered. Run `python tools/hist001d_d2b.py --source-root
research/legacy/hist001 --out runs/hist001d_d2b`. See
`docs/HIST001D_D2B_PROJECTION_ROOT_AUDIT.md`. Issue #14 tracks remaining
quantitative quadrature closure; HIST-001B's source-exact blocker remains open.

## HIST-001D/D2c — independent shadow-mass projection and high-grid diagnostic

On the six **fitted development lenses only**, a new SHA-locked diagnostic
independently integrates the full finite-domain spherical shadow-density
cylinder mass with a fixed baryon-derived effective aperture. Source 180-point
K-matrix results differ by +0.71% to +3.79% from independent piecewise-linear
density quadrature at the same fixed aperture. Source shadow densities refined
from 180 to 11,520 points pass a 0.05% empirical late-grid Cauchy screen, but
**not** a global/root error bound or physical Weyl lensing proof. No holdout is
selected or scored. See `docs/HIST001D_D2C_INDEPENDENT_SHADOW_PROJECTION.md`
and `tools/hist001d_d2c.py`; source-exact HIST001B and modern ESET provider
admission remain blocked.

## HIST-001D/D2d — independently integrated structured-root numerical diagnostic

The historical fitted six-lens Set A **6/6 at the original 180/120 method**
remains intact. A new source-locked numerical identity evaluates the
finite-domain Hernquist bulge and full-periodic disc masses at *each* trial
radius, recomputes the original fitted q_eff(R) map and full independent
piecewise-linear shadow cylinder mass at R/sqrt(q_eff(R)), then solves the
quadratic critical-mass root with a bracketed numerical solver. This new,
nonrefitted finite-domain implementation yields **3/6 on each of seven source
density grids (180 through 11,520)**; J0822, J1021 and J1111 fail. The last
two refinements meet a 0.05σ root and 0.05% mass engineering screen, **not** a
global mathematical or physical-lensing error certificate. All fitted/source
inputs and archived negatives are untouched; no blind holdout is scored.
See `docs/HIST001D_D2D_FULL_STRUCTURED_ROOT.md` and
`tools/hist001d_d2d.py`. Independent receipt verification reexecutes the
whole calculation. This is not Native ESET v1.7.2 physical-provider admission.

## HIST-001D/D2e-A — sampled root topology, original gradient, in-domain cutoff

Source-locked D2e-A compares 45/181/721-point finite-domain root scans of the
already-fitted Set A independent structured-shadow numerical identity (D2d);
each has one sampled crossing but positive-slope intervals, so **global root
uniqueness is NOT proved**. No source shadow-density clips activate on the
six lenses at the seven tested original grids. The original 180-point
interpolated density at 0.1 kpc differs from the 11,520-point reference by
25,000–53,000x: **root stability is NOT uniform density convergence**.
Removing known outer shadow shells from 80/100–120 kpc changes the root by at
most 0.02027/0.00636 observational sigma, but **mass beyond 120 kpc is
unconstrained**. This is a new numerical diagnostic, not a physical Weyl
prediction, global error theorem or new blind holdout.
See `docs/HIST001D_D2E_A_ROOT_GRADIENT_DOMAIN_STRESS.md` and
`tools/hist001d_d2e.py`. All original fitted 6/6 and new D2d 3/6 identities
remain distinct; scientific D2e certification remains open.

## HIST-001D/D2e-B — conditional interval root-exclusion diagnostic

D2e-B bounds the positive baryonic and piecewise-linear finite-domain shadow masses over whole radius **intervals**, including conservative corner bounds on the radius-dependent `q_eff`. It adaptively excludes intervals *outside* a deliberately unresolved 2%-wide D2d-root guard, assuming an explicit **unproven** 1e-6 relative numerical mass error. Any zero-containing, budget-exhausted, or unverified interval remains unresolved. This is strictly stronger structurally than counting signs at dense sample nodes, but **does not prove global root uniqueness or certified numerical error**. Six fitted development lenses only; no theory/physical/held-out admission. See `docs/HIST001D_D2E_B_CONDITIONAL_INTERVAL.md` and `tools/hist001d_d2e_interval.py`.

## HIST-001D/D2e-C — gradient and radial-boundary numerical error menu

The source-locked D2e-C tool compares the frozen `np.gradient` shadow density to separately identified edge-order-2 and PCHIP differentiation variants, plus analytic-inner-Hernquist and two explicitly **unauthorized** outer shadow-tail continuation scenarios. It recomputes predicted roots within a fixed ±15% window and projected masses at the observed fitted lens radius, reporting measured shifts in historical observational-sigma units. These are a bounded *menu* of counterfactual numerical sensitivities, not a global or mathematical error bound, physically sourced radial continuation, new observational likelihood or Native ESET provider. Run `tools/hist001d_d2e_error_budget.py`; see `docs/HIST001D_D2E_C_ERROR_MENU.md`.

## Current verified historical D2e software release ledger

The D2e-A/B/C numerical diagnostics have merged with six-platform source-reexecution CI, but **D2e mathematical error certification remains OPEN**. Root uniqueness, global quadrature/derivative error bounds, physical mass beyond 120 kpc, a Weyl lensing field and independent observational validation have not been proved. [Release ledger](docs/HIST001D_D2E_RELEASE_STATUS.md) documents the exact commit chain, authority limits, source hashes and replay commands. Successful `main` GitHub CI now also archives the three D2e report/receipt sets for readback.

## HIST-001D/D2e-D — exact-rational pointwise shadow-mass bounds

A new independent **no-extrapolation, no-refit** mathematical kernel now encloses the finite-domain spherical-shadow cylinder mass for the *exact binary64 nodal density values* and each of 30 fixed effective apertures (five per previously fitted development lens). It uses exact rational shell polynomials, integer-isqrt geometry bounds, alternating rational Machin bounds for pi and directed Decimal accumulation; it compares D2c Gauss24/48 mass against these enclosures and records source-verified receipts. This **only** bounds the discretized shadow-mass integral at those apertures. It cannot certify the baryonic/`q_eff(R)` computation, physical density, mass beyond 120 kpc or global root uniqueness, and it does **not** prove D2e-B's assumed all-radius 1e-6 mass error. See `docs/HIST001D_D2E_D_EXACT_SHADOW_ENCLOSURE.md` and `tools/hist001d_d2e_d_exact_projection.py`.

## HIST-001D/D2e-E — adaptive convex exact-discrete shadow enclosure

D2e-E tightens D2e-D's exact-rational finite shadow-cylinder mass interval using proved convexity of the outer geometry kernel, chord upper bounds, tangent lower bounds, exact affine-cell integrals, adaptive refinement and outward Decimal accumulation. It tests two fixed effective apertures on each of the six fitted development lenses (observed Einstein radius and D2d high-grid root). The target `1e-8` is a **certified interval-width goal for those exact binary64 discrete shadow inputs only**, never a guessed physical/source/total-mass accuracy assumption. An unmet target is recorded explicitly. Original fitted 6/6, independent finite-domain D2d 3/6, frozen source and physical admission blocks are preserved. See `docs/HIST001D_D2E_E_ADAPTIVE_CONVEX_SHADOW.md` and `tools/hist001d_d2e_e_adaptive_projection.py`.

## HIST-001D/D2e-F — all-aperture shadow band, conditional Einstein-radius guard

D2e-F extends E's certified **fixed-aperture** finite discrete shadow mass into a mathematically valid envelope for **every real aperture** between two exact binary64 endpoints, relying only on positive frozen piecewise-linear source density and aperture monotonicity. A separately labeled conditional bridge computes q_eff corner bounds from historical floating baryonic endpoint masses for a ±2% D2d-root radius guard. **Those floating baryonic mass endpoints are NOT certified all-R bounds**, so neither the q_eff radius map nor a complete root residual/uniqueness theorem is admitted. Six previously fitted lenses, original 180/120 6/6 and distinct unrefitted finite-source D2d 3/6 are unchanged. See `docs/HIST001D_D2E_F_SHADOW_INTERVAL_GUARD.md` and `tools/hist001d_d2e_f_shadow_guard.py`.

## HIST-001D/D2e-G1/G2 — rigorous analytic-continuum bulge/disk envelopes

D2e-G1/G2 computes **mathematically enclosed continuous-radius baryonic mass bands** over the pinned D2d ±2% root guard for six historical fitted development lenses. The finite Hernquist bulge uses an exact rational inside primitive and outward convex/monotone geometry-shell integration; the analytic exponential disk receives a valid but **coarse** full-azimuth bound from `1≤g(θ)≤1/q` and rational exponential enclosures. The combined baryonic q_eff/A band is thereby justified for the **frozen-parameter analytic continuum model only**, and is not a numerical-error certificate for the historical SciPy bulge or 1024-angle periodic-disc execution. The source-implemented D2d root, root topology, historical 6/6 and finite D2d 3/6 remain separate and scientifically unpromoted. See `docs/HIST001D_D2E_G1G2_ANALYTIC_BARYON_BOUNDS.md` and `tools/hist001d_d2e_g_baryon_boxes.py`.

## HIST-001D/D2e-G2b — certified full-angular analytic exponential disk

G2b replaces the earlier coarse analytic exponential-disk angular envelope with a registered 1,024-midpoint **rigorously enclosed** full-azimuth analytic disk integral. A quadrant tangent substitution cancels the elliptic geometry Jacobian; exact rational sine/exponential/sqrt enclosures and a proved global composite-midpoint second-derivative bound generate outward mass intervals. The 1% width target is an explicit engineering gate with `target_met=false` on failure, never an assumed error. Refined G2b + frozen G1 bulge analytic continuum bands give tighter **mathematical** q_eff bounds on six historical fitted guards, but historical SciPy bulge and 1,024-angle numerical errors, source-root uniqueness, Weyl physics and independent empirical holdouts remain UNPROVED. See `docs/HIST001D_D2E_G2B_CERTIFIED_FULL_ANGULAR_DISK.md` and `tools/hist001d_d2e_g2b_angular_boxes.py`.

## HIST-001D/D2e-G3a — pointwise numerical-source discrepancy bounds

G3a certifies the **a posteriori discrepancy** between independent source-locked D2c finite-Hernquist / full-period 1024-angle disk / q_eff binary64 reference outputs and independently enclosed exact-parameter mathematical continuum targets, at only the 12 predeclared observed/D2d-root radii for six previously fitted development lenses. Exact dyadic/rational endpoint distance with upward Decimal reporting bounds each registered output error without claiming a universal accuracy theorem for the SciPy/1024-angle source implementation. The original March 120-angle numerical output is NOT bounded by this reference-output certificate. The D2d root, original historical 6/6 vs independent finite-source 3/6, frozen March 46+3 data and all physical/empirical nonadmission gates remain intact. See `docs/HIST001D_D2E_G3A_POINTWISE_SOURCE_BARYON_OUTPUT_ERRORS.md` and `tools/hist001d_d2e_g3a_pointwise_baryons.py`.

## HIST-001D/D2e-G3b (DRAFT) — original March 180/120 knot discrepancies

G3b registers 12 distinct **original 180-radial-grid knots** across six previously fitted development lenses *before* measuring any source errors. It then recreates the original March K-matrix sampled-Hernquist bulge and omitted-arc 120-angle trapezoid disk arrays with unchanged original source functions, and computes exact-dyadic a posteriori mass discrepancy bounds against mathematically certified G1/G2b continuum intervals. The original baryon-weighted q_eff is derived from those source-computed arrays using the unchanged original formula; it was not separately returned by the original high-level solver. These are **source-grid knot outputs**, not the off-knot observed or D2d-root anchor outputs and not the independent D2c 1024-angle reference audited in G3a. The G3b implementation is an **unreleased draft** until six-platform exact-head and exact-merge CI, receipt archives and Drive readback have passed; no full-R numerical error, root theorem, exterior shadow mass, Weyl physics, contemporary theory equivalence, or independent empirical validation is admitted. See `docs/HIST001D_D2E_G3B_ORIGINAL_SOURCE_KNOT_POINTWISE_ERRORS.md` and issue #31.


## HIST-001B — independent RangeFinder audit (diagnostic only; not source-exact reproduction)

The diagnostic software from [PR #7](https://github.com/HMarcusWH/native-eset/pull/7) contains source-locked,
isolated HIST-001B diagnostic replay code, independent full-trial CSV comparator
and a **separate** robustness receipt verifier. The 46 original HIST-001A
solver/input files and GR/HIST-001A verifiers remain untouched.

The independently replayed 1/2/5/10% 1,000-trial six-pass counts
`328/135/14/4` **do not match** the historical archived `323/140/23/3`.
The archived accelerated evaluator, original RNG execution identity and 600
grid-cell prechecks are **not independently recovered**; no current source-exact
HIST-001B completion is permitted.

Smoke (software diagnostic only):

```bash
python tools/hist001b_run.py --source-root research/legacy/hist001 --out runs/hist001b --smoke --trials 3
```

Full diagnostic: add `--oracle-root /path/to/sha-verified/flat/oracle`,
omit `--smoke`, and expect **exit 4** until source and precheck authority
are recovered. Receipts can be checked with `tools/hist001b_verify.py`.
Neither task grants current Native v1.7.2 physical lensing or validation.
See `docs/HIST001B_RELEASE_DECISION.md` and
`docs/HIST001B_SOURCE_AND_RNG_PROVENANCE.md`.

The older draft-status references above describe earlier checkpoints. This section preserves only the diagnostic software scope; the historical source-exact gate remains open in [issue #8](https://github.com/HMarcusWH/native-eset/issues/8). The original 12-file B oracle and protected source-dependent outputs remain external. Full historical evidence workflow is manual and blocked by the original-source gate. Software integration does not authorize a scientific release.
