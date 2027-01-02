# Native ESET — master build packet map v1.0

Date: 30 November 2026. **NONCANONICAL PLANNING ONLY.** Reconciles the October v0.3 build contract and post-STEP89/post-MK112 plans against the merged source and bounded archive audit. The original IDs remain stable. This is an execution-oriented orientation baseline, not a fully reexecuted scientific corpus or final release. `registry/build_plan.json` is the machine-readable mirror and `tools/project_plan.py` checks internal navigation consistency. Update both this document and registry on substantive changes, preserving earlier evidence.

## Goal and sequencing

Build a model-aware reproducibility engine able to execute historical and current ESET identities, compare scoped predictions with independently frozen data and GR/ΛCDM controls, and return SURVIVED_SCOPED, FAILED/KILLED_INSTANCE, INCONCLUSIVE or BLOCKED. Separate (1) frozen historical imports, (2) restricted existing current background/BG8/P2, (3) NEW source-consistent coupled physical candidate and P3/P4, (4) independent validation and optional mechanisms. Do not make the first three depend on a speculative DM-A/CDM replacement, QREG, strong-field or LRE claim.

Planning dependencies below mean acceptance-order dependencies, not canonical scientific entailment. Independent preparatory work may continue while an upstream gate is open. Owner choices are not automatically selected. An INTEGRATED status means scoped software only; READY_FOR_BOUNDED_IMPORT means existing code identified and targeted replay evidence, not full validation or admission. Source recovery may end with documented absence or a separately identified reconstruction, never a false exact-original replay. The private audit has the exact 118 raw requirements and 463 incident relations; the public registry has typed prefix mapping and counts only.

## Packet inventory

| Packet | Workstream | Planning status | Prerequisite packets |
| --- | --- | --- | --- |
| RELEASE-001 | GRAPH-NAV | RELEASE_PENDING | Independent |
| NAV-001 | GRAPH-NAV | INTEGRATION_PENDING | Independent |
| HIST-001 | HIST-001 | INTEGRATED | Independent |
| HIST-001B | HIST-001 | SOURCE_RECOVERY | HIST-001 |
| HIST-001D | HIST-001 | REVIEW_PENDING | HIST-001 |
| HIST-001E | HIST-001 | SCIENCE_BLOCKED | HIST-001 |
| HIST-002-RTA | HIST-002 | SOURCE_RECOVERY | RELEASE-001 |
| HIST-002-GD | HIST-002 | INTEGRATED | RELEASE-001 |
| HIST-003-GALAXY | HIST-002 | SOURCE_RECOVERY | HIST-001 |
| NATIVE-001-P1R | NATIVE-001 | INTEGRATED | RELEASE-001 |
| NATIVE-001-SUCCESSOR | NATIVE-001 | INTEGRATED | NATIVE-001-P1R |
| CTRL-001 | CTRL-001 | INTEGRATED | RELEASE-001 |
| MICRO-001-BG8 | MICRO-001 | INTEGRATED | NATIVE-001-SUCCESSOR |
| MICRO-001-P2 | MICRO-001 | INTEGRATED | NATIVE-001-SUCCESSOR, MICRO-001-BG8 |
| MICRO-002-MK136 | MICRO-001 | RESEARCH_PENDING | Independent |
| MICRO-002-OWNER | MICRO-001 | OWNER_REQUIRED | Independent |
| MICRO-002-SUCCESSOR | MICRO-001 | SCIENCE_BLOCKED | MICRO-002-OWNER, MICRO-002-MK136, NATIVE-001-SUCCESSOR |
| FTH5 | FTH5 | SCIENCE_BLOCKED | Independent |
| PERT-001-COEFF | PERT-001 | SCIENCE_BLOCKED | MICRO-002-SUCCESSOR |
| PERT-001-RUNTIME | PERT-001 | SCIENCE_BLOCKED | PERT-001-COEFF, FTH5, CTRL-001 |
| PERT-001-PSD | PERT-001 | SCIENCE_BLOCKED | PERT-001-COEFF |
| OBS-001-BACKGROUND | OBS-001 | INTEGRATION_PENDING | NATIVE-001-SUCCESSOR, CTRL-001 |
| OBS-001-P4 | OBS-001 | SCIENCE_BLOCKED | PERT-001-RUNTIME, PERT-001-PSD, MICRO-002-SUCCESSOR |
| OBS-001-MEAS | OBS-001 | IMPLEMENTATION_PENDING | Independent |
| OBS-001-VALIDATION | OBS-001 | VALIDATION_BLOCKED | OBS-001-P4, OBS-001-MEAS, CTRL-001 |
| DM-A | DM-A | SCIENCE_BLOCKED | Independent |
| DE-MEM | DE-MEM | SCIENCE_BLOCKED | Independent |
| BARYOGENESIS | BARYOGENESIS | SCIENCE_BLOCKED | Independent |
| STRONG-FIELD | STRONG-FIELD | SCIENCE_BLOCKED | Independent |
| SF-1 | STRONG-FIELD | REVIEW_PENDING | Independent |
| SF-2 | STRONG-FIELD | RESEARCH_PENDING | SF-1 |
| SF-3 | STRONG-FIELD | RESEARCH_PENDING | SF-1, SF-2 |
| SF-4 | STRONG-FIELD | SCIENCE_BLOCKED | SF-1, SF-2 |
| SF-5 | STRONG-FIELD | SCIENCE_BLOCKED | SF-2, SF-3, SF-4 |
| SF-6 | STRONG-FIELD | SCIENCE_BLOCKED | SF-5 |
| SF-7 | STRONG-FIELD | SCIENCE_BLOCKED | SF-5 |
| SF-8 | STRONG-FIELD | SCIENCE_BLOCKED | SF-6, SF-7 |
| QREG | QREG | SCIENCE_BLOCKED | Independent |
| LRE | LRE | SCIENCE_BLOCKED | Independent |
| PUB-001 | GRAPH-NAV | REVIEW_PENDING | HIST-001 |

## Per-packet execution contracts

### RELEASE-001

**Work:** PR #75 through #78 exact-main CI and archive/checksum/authenticated Drive readback verified. #78 eight ZIPs, 266 members, 74 receipts, 114 bound hashes. #79 merged exact 9/9 green after both reviews; four PR ZIPs, 71 package source hashes and 30 CLASS gates audited. #79 postmerge 47182464564 / 47182464462 and archive/readback pending; CLASS completed successfully. Independent human/rights review remains open.

**Existing source IDs:** GRAPH-01639, HIST001. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `docs/RELEASE_PROTOCOL.md`, `docs/HIST001_PR_INTEGRATION_CLOSEOUT_2026_11_30.md`.

**Acceptance:** Exact SHA/tree, all required logs, independent artifact bytes/inventory, archive SHA and authorized Drive readback before pointer advance.

**Stop / nonclaim:** G4b.1b remains the prior controlling fully verified release; #75 through #78 archive checkpoints recorded separately. No scientific promotion or release-pointer advance before all applicable gates.

### NAV-001

**Work:** Maintain this orientation and requirement navigation; reconcile stale generated views and STEP73-137/MK/November evidence via separate reviewed noncanonical overlay.

**Existing source IDs:** GRAPH-01639, BUILD-V03, POST-MK112, STEP137, MK135. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/graph_snapshot.lock.json`, `src/native_eset/graph/snapshot.py`, `docs/BUILD_STATE.md`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** All 118 raw typed requirements discoverable; 76 raw open vs generated 75 discrepancy explicit; validate resolver, no inferred promotion, preserve originals.

**Stop / nonclaim:** No raw private graph in public Git; overlay not new canonical release.

### HIST-001

**Work:** Preserve installed frozen fitted regression and all integrated mathematical candidates.

**Existing source IDs:** HIST001. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `docs/HIST001_INTEGRATION_PLAN.md`, `src/native_eset/historical/hist001_backend.py`, `tools/replay_hist001.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Original 46+3 lock, 6/6 fitted and 2/6 spherical controls, exact-source cold replay; source/claim boundaries unchanged.

**Stop / nonclaim:** Not independent lensing validation or current one-map physics.

### HIST-001B

**Work:** Recover original accelerated RangeFinder, original RNG/width schedule and 600 prechecks; retain existing independent diagnostic.

**Existing source IDs:** HIST001, HIST-JUNE-AUDIT. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `tools/hist001b_run.py`, `docs/HIST001B_RELEASE_DECISION.md`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Original 4000 ordered rows and original 600 cases verified if recovered; otherwise explicit archive-only or failed disposition; #8 stays open.

**Stop / nonclaim:** Diagnostic 328/135/14/4 not archive 323/140/23/3. No retuning.

### HIST-001D

**Work**  Review and replay scoped conditional math; reconcile issues #14/#17/#19/#27/#35; preserve distinct H_new, sampled, PL, selected smooth and D2d models. Audit #82 shared Set A measurements and separate radius and mass diagnostics. Replay #84 disk force, three frozen comparisons, light-scale sensitivity, slit and Set A under separate identities.

**Existing source IDs**  HIST001, SWELLS-II-D5. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors**  `docs/HIST001_PR_INTEGRATION_CLOSEOUT_2026_11_30.md`, `registry/hist001d_holdout_preregistration_v1.json`, `src/native_eset/evidence/observable_graph.py`, `tools/hist001d_d3.py`, `tests/test_observable_dependencies.py`, `docs/HIST001D_D3.md`, `docs/HIST001D_D5.md`, `src/native_eset/historical/freeman.py`, `tools/hist001d_d5.py`, `tests/test_freeman.py`.

**Acceptance**  Independent theorem/source review and finite-domain error accounting; D1 published provenance/rights, D3 correlated likelihood, D4 genuinely disjoint frozen holdout, D6-7 protocols/receipts. Keep joint scoring blocked without verified covariance or joint samples. D5 requires sourced dynamics and Weyl lensing. Check ring, primal/dual, aperture and projection controls before interpreting discrepancies.

**Stop / nonclaim:** Full global producer and compiled all-R topology not established; 6/6 vs 3/6 retained. No need to redo already merged proofs without concrete defect.

### HIST-001E

**Work**  Retain DISTINCT_HISTORICAL_THEORY under issue #12 option B. Replay the pinned obligations. Same-solution Weyl physics remains open.

**Existing source IDs**  HIST001, V172, MK107. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors**  `docs/HIST001_INTEGRATION_PLAN.md`, `src/native_eset/historical/hist001c_crosswalk.py`, `docs/HIST001D_D5.md`, `tools/hist001d_d5.py`.

**Acceptance**  Track distinct field sets, units, gauges, regimes, source hashes and unresolved transport in the D5 report. Require a separately verified derivation before any equivalence.

**Stop / nonclaim:** No parameter-only substitution, no Phi=Psi assignment as physical proof.

### HIST-002-RTA

**Work:** Find 420-row original integrator and historical MEM driver. If absent, retain archive-only and separately named reconstruction.

**Existing source IDs:** RTA, HIST-JUNE-AUDIT. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/legacy_june.py`, `src/native_eset/capabilities.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Original initial conditions, code/source lock, full trajectory compare and residual checks, or explicit unrecovered status.

**Stop / nonclaim:** 927/560-byte registers are not the complete integrators.

### HIST-002-GD

**Work:** Merged PR #72 on exact tested tree as historical regression software under explicit owner direction; do not rebuild. Exact-new-main CI and archive remain pending.

**Existing source IDs:** GD, GD-CSV, GD-RESULT, GD-AUDIT, GD-SPEC, GD-REALIZATION, HIST-JUNE-AUDIT. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/historical/hist002_gd.py`, `tests/historical/test_hist002_gd.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `registry/model_lineage.json`, `registry/equation_bindings.json`, `docs/HIST002_GD_INTEGRATION.md`.

**Acceptance:** Exact-head 7/7 green, 1,336 passed per platform; six original source hashes reverified and 12,020/12,020 exact private replay. Previous release archived. Independent external review/rights accounting remains open; postmerge verification/readback required.

**Stop / nonclaim:** No v1.7.2 equivalence, physical provider, H0 normalization, retuning or unrestricted output; prior spec log-state versus executed z-state preserved. Public CI does not contain the private notebook/oracle.

### HIST-003-GALAXY

**Work:** Recover full SPARC/RAR and GC1 radial inputs/harness, older E2c and historical MEM/DE workflows as separate model IDs.

**Existing source IDs:** GC1, SSOT-JUNE, HIST-JUNE-AUDIT. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/legacy_june.py`, `registry/model_lineage.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Exact per-model input/data roles, original response and failure metrics, archived-vs-reconstructed distinction and no refit.

**Stop / nonclaim:** Unsaturated GC1 negative, fitted E2c effective BAO scale not native ruler.

### NATIVE-001-P1R

**Work:** Merged #73, exact-main CI and archive/readback verified. Frozen solver and identity preserved; separate later 99-point thermal/root hardening and external review remain open.

**Existing source IDs:** V172, VC1, GRAPH-01639. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `src/native_eset/runner.py`, `tests/test_v172_p1r.py`, `registry/equation_bindings.json`, `registry/model_lineage.json`, `docs/NATIVE001_P1R_INTEGRATION.md`.

**Acceptance:** Prior segmented original 31/31 and 18/18 targeted tests; exact-head 1346 passed, 10 skipped, 32 subtests per platform; fresh parent 105648/105648 binary64 exact. External review and later 99-point thermal/root replay remain separate.

**Stop / nonclaim:** No provider, P3, physical observables, validation or CDM replacement; original root uniqueness not proved. Per-run receipt is fixed-mass Radau, not the full original campaign.

### NATIVE-001-SUCCESSOR

**Work:** Merged #74; exact-main CI and archive/checksum/readback verified. Source-derived successor remains distinct from unrecovered original STEP11 oracle/payload.

**Existing source IDs:** STEP11, STEP11-GRAPH-BRANCHES, VC1, V172, GRAPH-01639, STEP15-16. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172_successor.py`, `src/native_eset/backends/v172.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `tests/test_v172_successor.py`, `registry/equation_bindings.json`, `registry/model_lineage.json`, `docs/NATIVE001_SUCCESSOR_INTEGRATION.md`.

**Acceptance:** Prior 31/31 original gates, 5/5 off controls, 2201x48 fresh cells and 36/36 local targeted tests; exact-head 1362 passed, 12 skipped, 32 subtests per platform; exact tested tree merged. No archived successor oracle/payload recovery.

**Stop / nonclaim:** Source-derived execution is not archived STEP11 full replay. Separate adapter identity; reconcile historical BG8/P2 identity before handoff; D/H zero validation weight, CDM retained, no provider or validation.

### CTRL-001

**Work:** Merged #77 as exact tested tree into 2f4b0947eebd661955be03cadecbecf4fc6a108a: fixed pinned CLASS V2 reference, both real-source campaigns and fresh receipt verification passed, canonical control scope and conventions bound.

**Existing source IDs:** UPSTREAM, CLASS-V334, STEP133. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/class_reference.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `tests/test_class_reference.py`, `.github/workflows/class_reference.yaml`, `config/upstream_adapters.json`, `registry/model_lineage.json`, `registry/equation_bindings.json`, `docs/CTRL001_CLASS_REFERENCE_INTEGRATION.md`.

**Acceptance:** Exact repaired head 9/9 PASS; 1447 passed, 14 skipped, 32 subtests per platform; both actual CLASS campaigns and fresh V2 verification passed. Exact-head code/security reviews completed. #77 postmerge 8/8 PASS; all 50 CLASS files identical to audited PR V2; eight-artifact audit archive/checksum/readback PASS.

**Stop / nonclaim:** V2 fresh upstream execution not yet run locally. Original CLASS use/citation conditions retained; no redistribution clearance or vendored bytes. GR comparison only, not ESET provider/validation/authority.

### MICRO-001-BG8

**Work:** Merged repaired #75; exact-main CI and archive/checksum/readback verified. Both protected full campaigns rerun on repaired package, campaign bytes identical. Prior receipts tied to prior code, fresh execution separately recorded.

**Existing source IDs:** R30, R31-BG8, R32-BG8, R6-BG8, STEP12-BG8, STEP15-BG8, STEP15-16, STEP133, STEP137, VC1, STEP11-GRAPH-BRANCHES. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/bg8_primat.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `tests/test_bg8_primat.py`, `config/upstream_adapters.json`, `registry/model_lineage.json`, `registry/equation_bindings.json`, `requirements/bg8-constraints.txt`, `docs/MICRO001_BG8_INTEGRATION.md`.

**Acceptance:** 894 audited integrations; 62 source hashes and all R31 gates retained; repaired protected campaign JSONs byte-identical; exact-head 1387 passed, 13 skipped, 32 subtests per platform. Prior receipts tied to prior code, fresh execution separately recorded.

**Stop / nonclaim:** Original successor STEP14 producer/full response oracle and STEP11 identity/trajectory not recovered. New internal execution only; no historical composition authority inheritance, physical BG8/P2/P3 admission, covariance or NEVO claim. D/H zero validation weight.

### MICRO-001-P2

**Work:** Merged #76 after 7/7 exact-head green. Both installed-wheel full fresh BG8→P2 receipt verifications recorded. Exact-new-main CI/archives outstanding.

**Existing source IDs:** R34-P2, STEP16-P2, STEP15-16, MK112, R31-BG8, VC1, STEP11-GRAPH-BRANCHES. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/p2_hyrec.py`, `src/native_eset/capabilities.py`, `src/native_eset/cli.py`, `tests/test_p2_hyrec.py`, `config/upstream_adapters.json`, `registry/model_lineage.json`, `registry/equation_bindings.json`, `requirements/p2-constraints.txt`, `docs/MICRO001_P2_INTEGRATION.md`.

**Acceptance:** 48 source manifest hashes and 16 runtime source hashes; original parent raw/table exact; both 4097-row histories pass 12/12 new scoped gates; both cold installed receipts fresh verified; exact-head 1402 passed, 14 skipped, 32 subtests per platform.

**Stop / nonclaim:** Original stock reference and full STEP16 oracle unrecovered; historical 11/11 source-reported not all freshly replayed. R34/BG8 SI density offset 0.0265693% retained; no physical transfer closure or authority inheritance, no extrapolation below N=-ln(8001), no P3/observables.

### MICRO-002-MK136

**Work:** Continue bounded microkinetic research from MK136: full Pauli-blocked rate, independent inverse, Compton forward/reverse, sourcewise errors and original CSpack/Geant4 benchmarks where licensed.

**Existing source IDs:** MK135, MK136, STEP137. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/upstream_adapters.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** <=1% sourcewise combined error only for explicitly owned physical rate; original MK119 sign/half negative preserved; original source execution or explicit blocker.

**Stop / nonclaim:** MK135 0.433% width is unblocked proxy only; no R01-R10 admission. MK136 kinematics not full collision operator.

### MICRO-002-OWNER

**Work:** Obtain explicit STEP137 choice A retain narrow scope or B commission a new finite microkinetic candidate; select physical source and exact constitutive assumptions separately.

**Existing source IDs:** STEP137, POST-MK112, MK135, MK136. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `docs/BUILD_STATE.md`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Recorded owner authority, chosen source/version/domain and explicit nonpromotion; no automatic continuation if A.

**Stop / nonclaim:** Neither route selected in inspected docket; scoped mathematics may continue separately.

### MICRO-002-SUCCESSOR

**Work:** If owner chooses B, derive and implement same-source EM/e±/neutrino/weak/H/He Q_A^mu, charge/lepton/entropy and full Einstein/material/chi/MEM coupling across pre-P2 and thermal gap; reroot new candidate and BG8/P2.

**Existing source IDs:** STEP137, STEP133, MK112, MK135, V172. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172.py`, `config/upstream_adapters.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Source-owned transfers, conservation, independent physical closure, native PRIMAT spectral input and weak replay, matched recombination and no graft.

**Stop / nonclaim:** A frozen rho_nu*a^4 history cannot receive heating; 9.012678 e-fold gap; A remains valid narrow model path.

### FTH5

**Work:** Select physical NLO/Wilson/Dirac, inclusive IR/RIS/near-degenerate mixed-group policy, material phonon/scalar/gravity/MEM response and overlapping EFT scales.

**Existing source IDs:** V172, STEP21, STEP36, STEP125, FINISH-OCT14, POST-MK112. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/graph_snapshot.lock.json`, `src/native_eset/graph/statement_contract.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Scoped theorem with independently justified coefficients and domain; FTH4 recheck if principal equations change; named blockers if unavailable.

**Stop / nonclaim:** FTH4 CLOSED_SCOPED on original amended domain. OD1/OD3 route selection not completion; STEP36 physical choice unselected; no invented k_max.

### PERT-001-COEFF

**Work:** Rebuild actual source coefficient DAE and boundary quotient, all raw constraints and retained families; select STEP27 or retain physical free directions explicitly.

**Existing source IDs:** STEP17, STEP21, STEP27, STEP137, MK110, MK112. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172.py`, `src/native_eset/graph/statement_contract.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** M_preP2 and B_start, direct residual substitution and independent kernel/rank tests; valid physical initializer sized to rederived degrees.

**Stop / nonclaim:** STEP21 authorized relative rest only. 156/159 and conditional 159/159 not source-derived full physical closure; 406x86 conditional target.

### PERT-001-RUNTIME

**Work:** Integrate full physical scalar hierarchy, thermal/ionization, polarization, neutrino/CDM/material/chi/full MEM, constraints and handoffs.

**Existing source IDs:** STEP17, MK110, MK112, STEP137. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Independent integration and k/time/multipole convergence; Einstein 00/0i/trace/TF/Bianchi, GR/off and source/units/domain gates.

**Stop / nonclaim:** MK110 synthetic opacity, ell=3 and no photon shear/polarization; no provider from partial tests.

### PERT-001-PSD

**Work:** Define or explicitly assume and freeze physical initial ensemble P_AB(k), including cross spectra and amplitudes.

**Existing source IDs:** STEP27, FINISH-OCT14, POST-MK112. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `registry/model_lineage.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** PSD over admitted k, correct physical mode basis and independent provenance, no unowned physical mode discarded.

**Stop / nonclaim:** Transfer basis is not a stochastic ensemble; no CMB score without covariance.

### OBS-001-BACKGROUND

**Work:** A merged and archive/readback verified; B1 merged #79, postmerge archive pending. B2.1–B2.2 replacement correction candidate implemented locally: six P1R source members reconciled with exact v1.6.2 release, minimal parent endpoint correction and both fresh dense geometries, full five off controls per instance, fourteen original scoped gate ledger. Original Round16 producer and independent replay remain unrecovered; new authority and AP separately blocked. Dedicated dispatch, RUN-000 unchanged.

**Existing source IDs:** VC1, STEP11, FINISH-OCT14, ROUND16-BACKGROUND-ARCHIVE, ROUND16-BACKGROUND-CHECKPOINT, CLASS-V334-PR77-V2-PARENT, GRAPH-01639, CLASS-V334-PR77-MAIN-PARENT, CLASS-V334-PR77-MAIN-SUCCESSOR, P1R-V162-RELEASE-RECONCILIATION, P1R-V162-PAPER-SOURCE-RECONCILIATION. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/runner.py`, `src/native_eset/capabilities.py`, `src/native_eset/backends/round16_background.py`, `src/native_eset/cli.py`, `tests/test_round16_background_archive.py`, `docs/OBS001_BACKGROUND_ARCHIVE_INTEGRATION.md`, `src/native_eset/backends/background_fresh.py`, `tests/test_background_fresh.py`, `docs/OBS001_BACKGROUND_FRESH_DIAGNOSTIC.md`, `src/native_eset/backends/background_provider.py`, `tests/test_background_provider.py`, `docs/OBS001_BACKGROUND_B2_INTEGRATION.md`.

**Acceptance:** B2 protected-source 15/15 PASS before three additional adversarial tests; combined B1/B2 source-free suite 30 PASS, four skips; 72/72 installed package file bytes match and both cold candidate CLI receipts freshly verified. Minimal 298/301 unchanged E/H, three corrected; 10/10 off controls, finite solver/quadrature screens and original consistency tolerances pass. Ten scoped original-gate candidate passes, two authority gates BLOCKED, generation replay gates NOT_RUN (same-code replay separately PASS; independent R4 not run). Full repository CI/review pending. Exact-head P1 GR-off control classification repaired with V2 per-artifact role/identity/units and fail-closed role check: 18 source-free tests passed, both protected V2 candidate runs and artifact checks passed; fresh V2 same-code verification and new hosted review pending.

**Stop / nonclaim:** No native r_d, AP/BAO score, new provider admission, native successor authority transfer, fit or validation. Archived tables unchanged; endpoint correction labeled CANDIDATE. Numerical reconciliation is not full finite identity equivalence or original producer recovery. Reviewed new source-owned admission and separate AP authorization required. Already viewed DESI development data remains excluded from independent validation.

### OBS-001-P4

**Work:** Implement source-native drag ruler, transfer/growth/P(k), CMB TT/TE/EE, Weyl/ISW and lensing with individual output contracts.

**Existing source IDs:** FINISH-OCT14, POST-MK112, STEP137. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/capabilities.py`, `src/native_eset/runner.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Product-specific source/normalization, independent GR controls, numerical convergence, physical validity, separate provider output admission.

**Stop / nonclaim:** Do not label fitted s_BAO as r_d. No output-class permission inherited from unrelated successful runs.

### OBS-001-MEAS

**Work:** Repair raw KiDS/GAMA measurement chain; source-lock SWELLS/SPARC and cosmology dataset releases, real masks, weights/randoms, signs and covariance.

**Existing source IDs:** R1, SSOT-JUNE, JULY-FINISH, UPSTREAM. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `registry/hist001d_holdout_preregistration_v1.json`, `config/upstream_adapters.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** R1 current known-signal, R2 uncertainty, R3 raw stack, null, nonleakage and sign checks; explicit data roles/rights.

**Stop / nonclaim:** M3 narrow underpowered score not whole-model validation; HOTFIX7 footprint metadata not production raw measurement.

### OBS-001-VALIDATION

**Work:** Build unified comparison/test harness, exact likelihood covariance and nuisances, matched LambdaCDM, preregistered frozen candidate and disjoint tests. Apply #82 ancestry and redundancy checks before comparison.

**Existing source IDs:** FINISH-OCT14, POST-MK112, UPSTREAM. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/evidence/data_roles.py`, `src/native_eset/gates.py`, `registry/hist001d_holdout_preregistration_v1.json`, `src/native_eset/evidence/observable_graph.py`, `tests/test_observable_dependencies.py`, `docs/HIST001D_D3.md`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Independent source/role locks, data and theory uncertainties, preregistered kill/acceptance rules; reproducible survived/failed/inconclusive/blocked receipts. Keep joint scoring blocked without verified covariance or joint samples.

**Stop / nonclaim:** Preserve killed T2-T5 BAO identity and calibration D/H weight zero. No production scoring without separate authorization.

### DM-A

**Work:** Resolve native F_charge, Q0_activation, W0/ell_W, covariant X and Hilbert stress; same-solution Weyl and dynamics, FRW/local off, galaxy/cluster/merger tests after provider gate.

**Existing source IDs:** GC1, JULY-FINISH, MK107, MK112, V172. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/historical/hist001c_crosswalk.py`, `registry/model_lineage.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Action-derived law or explicit fail-closed no-go; MK104/107 partial operator and independent 00 obligations; then frozen joint test.

**Stop / nonclaim:** Historical epsilon and rho_shadow_diag not physical halo. Retain conventional CDM in baseline.

### DE-MEM

**Work:** Derive genuine causal entropy-complete memory acceleration with early safety, tensor/null controls and no dominant constant offset; preserve historical candidates.

**Existing source IDs:** OPTIONAL, VC1, STEP125, FINISH-OCT14. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `src/native_eset/backends/v172.py`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Covariant conservation and stability, source-native pressure, no-refit late-time comparisons and physically justified ruler.

**Stop / nonclaim:** F6 constant U_off dominated 70.32%; older public-paper corrigendum unapproved and not automatically applicable to current action.

### BARYOGENESIS

**Work:** Complete A3 owner/domain and reheating, BG5 susceptibility/rates and visible transfer, BG6 predictive full tuple under one identity.

**Existing source IDs:** OPTIONAL, FINISH-OCT14, GRAPH-01639. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/graph_snapshot.lock.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Independent source-owned evolution, two-solver controls and physical handoff; preserve killed BG4A/B.

**Stop / nonclaim:** Calibrated charge bookkeeping not a prediction; optional for CDM-retaining core.

### STRONG-FIELD

**Work**  Track SF-1 through SF-8 and replay the prescribed three-arm comparison, homogeneous and optical controls. Keep the active system outside the provider registry.

The [implementation programme](STRONG_FIELD_PROGRAMME.md) gives the experiments, deliverables and stopping rules. These eight planning IDs are separate from the eight raw graph requirements. Inspect a stage with `python tools/project_plan.py --packet SF-2`.

**Existing source IDs**  OPTIONAL, V172, FINISH-OCT14, SF-V134, SF-E, SF-VACUUM. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors**  `config/graph_snapshot.lock.json`, `docs/STRONG_FIELD.md`, `src/native_eset/strong_field/transport.py`, `src/native_eset/strong_field/collapse.py`, `src/native_eset/strong_field/diagnostics.py`, `tools/strong_field.py`, `tests/test_strong_field.py`, `src/native_eset/strong_field/comparison.py`, `tests/test_sf_programme.py`.

**Acceptance**  Require constraint, entropy, GR control and convergence checks. Physical use additionally needs a well-posed domain, gradients, spin, wave backreaction, causal visibility, propagation and observation-specific leakage tests.

**Stop / nonclaim:** Historical Addendum E curvature shortcut not current spinning trigger proof; no singularity-resolution claim.

### SF-1 — Curvature triggers and zero sets

Audit signed, dual and frame curvature, derivatives, exact zero events and spin controls.

**Acceptance**  Reproduce analytic signs, units, extrema and zero events. Distinguish cancellation from vanishing curvature and provide a reviewed domain for every active branch.

**Limit**  A local trigger or a frame norm cannot classify horizons or concealment.

### SF-2 — Transport, entropy and constitutive scaling

Separate the trigger and law in matched echoes. Compare pressure and entropy coordinates and determine the zero-viscosity domain.

**Acceptance**  Converge the matched baseline, recover the off limit, close work and entropy balances and derive a matching rule or restrict the supported domain.

**Limit**  Prescribed scalar stresses and conditional bounds do not establish backreaction.

### SF-3 — Shear and optical focusing

Build independent material and null optical budgets on fixed wave backgrounds, including the elastic shear contribution.

**Acceptance**  Match Jacobi and Raychaudhuri evolution before caustics, decompose Ricci exactly once and test optical shear with vacuum controls.

**Limit**  Pressure support of matter is insufficient evidence of null defocusing.

### SF-4 — Activated equations and well-posedness

Select a source-traceable formulation, freeze gauge, constraints and domain, and derive the activated principal and boundary systems.

**Acceptance**  Require a reviewed characteristic, energy, causal-cone and constraint analysis, including gate degeneracy or an explicit excluded domain.

**Limit**  Keep FTH4 on its original scope. A scalar speed screen cannot authorize a coupled evolution.

### SF-5 — Coupled collapse and backreaction

Progress from prescribed echoes and homogeneous controls to constrained inhomogeneous and radiative active/off families.

**Acceptance**  Require matched constraint-satisfying data, recovery, convergence and independent diagnostics. Distinguish a turnaround from a coordinate or domain failure.

**Limit**  A homogeneous contracting branch excludes a bounce by construction. A scalar echo is not a vacuum-wave solution.

### SF-6 — Attractor stability

Construct a constrained return operator with gauge, phase and scale degeneracies removed and compare multiple echoes.

**Acceptance**  Verify tangents, reduced spectra, derivative losses and nonlinear perturbation families with uncertainty. Keep boundary modes unresolved.

**Limit**  A stress transfer factor alone cannot identify a gravitational attractor.

### SF-7 — Formation, visibility and leakage

Sweep delayed incoming pulses at matched early data. Reconstruct causal cuts, visible curvature and outgoing radiation separately.

**Acceptance**  Benchmark the two GR thresholds and their equality cases, propagate null data and compare matched radiation with predeclared tolerances.

**Limit**  Do not import the GR threshold ordering or infer an event horizon from a trapped surface.

### SF-8 — Global completion and determinism

Audit regularity, geodesic completeness, null infinity and uniqueness of extensions in a named solution class.

**Acceptance**  Require separate proof or scoped counterexample for each claim, with finite simulations and conditional optical limits reported separately.

**Limit**  No global completion, determinism or empirical validation follows from a finite regular run.

### QREG

**Work:** Build V2 reduced-density and V1 measurement interface, CPTP/instrument and commutation, clock/smearing/calibration and source conservation; connect authorized Lane A/B providers.

**Existing source IDs:** QREG-V7, OPTIONAL, FINISH-OCT14, GRAPH-01639. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/graph_snapshot.lock.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Runtime conformance artifacts, independent physical provider and validation gates; One-Field is external host.

**Stop / nonclaim:** No quantum-gravity validation from architectural or CPTP pass.

### LRE

**Work:** Bind current MEM and admitted forward providers, finite source/mode basis and causal retarded inversion, conditioning/posterior and data roles.

**Existing source IDs:** OPTIONAL, V172, FINISH-OCT14, GRAPH-01639. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `config/graph_snapshot.lock.json`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Retarded forward solver, identifiability/uncertainty and separate low-k/strong-field provider gates.

**Stop / nonclaim:** Retrodiction is not retrocausality or advanced influence.

### PUB-001

**Work:** Prepare separate historical mathematical manuscripts and reviewable reproducible proof kits; independently review sources, math, code, license and data rights.

**Existing source IDs:** HIST001, GRAPH-01639. See [source crosswalk](SOURCE_CROSSWALK.md).

**Repository anchors:** `docs/HIST001_PR_INTEGRATION_CLOSEOUT_2026_11_30.md`, `docs/RELEASE_PROTOCOL.md`. New paths are to be selected in the bounded implementation PR; these are existing anchors, not a claim that the backend exists.

**Acceptance:** Claim/model-specific theorem statements and evidence, independent reviewer and authorized release; record gaps explicitly.

**Stop / nonclaim:** No public protected archive publication or claim of empirical/theory closure.

## Requirement and owner firewall

The 118 raw Requirement records include 76 OPEN/OPEN_BLOCKING/BLOCKED. The previous generated blocker view counted 75, omitting `eset:requirement:fth5-closure` in the branches partition. Count all typed records with verified graph input; do not change a canonical record to reconcile a view. Group counts in the registry are navigation only. STEP21's authorized finite-surface relative-rest convention is distinct from STEP27's conditional higher-order quotient. STEP36's algebraic hard/1PR split is distinct from physical near-degenerate grouping and inclusive IR/RIS prescription. STEP137 retains owner option A narrow current scope or B commission new finite microscopic source; neither selected. Scientific scope is controlled only by the sealed source/resolver and separately authorized decisions.

## Maintenance

At each bounded increment, record exact parent/head/tested tree, source locks, acceptance/negative outputs, actual test receipts, changes in data role and outstanding blockers. If a scientific or source gate fails, retain prior known-good release and record the precise missing proposition; do not silently retune. The current planning map is intentionally bounded; unresolved source locations and rights must remain explicit. No automated plan checker can admit a provider.
