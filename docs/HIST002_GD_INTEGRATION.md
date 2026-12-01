# HIST-002-GD — frozen June 27 variable-F background backend

**1 December 2026 update:** PR #72 merged under explicit owner direction as historical software at `69beeeae6b42b010490e66216ba4737ed3bb1912`, exact tested candidate tree. Exact-head 7/7 and fresh protected 12,020/12,020 replay passed; prior PR #71 release archive/readback passed. Independent external review accounting and exact-new-main CI/archives remain outstanding; the following is the original draft record, not scientific promotion.

**30 November 2026. Nonpromoting historical regression.** Build packet HIST-002-GD. Baseline main `1f45d06601fd0e9c7cff956e9295c46edf0336bd`. This is a draft integration candidate, not an accepted controlling release or a physical provider. RELEASE-001, preceding exact-main postmerge [46492725245](https://github.com/HMarcusWH/native-eset/actions/runs/46492725245), new exact-head and exact-main CI, review and artifact/Drive readback are separate gates.

## Source and execution identity

The original Addendum G June 27 numerical artifact follows GD-RC-BASELINE-01. It solves a boundary-value problem for z=chi_bar/chi_0 with N=ln(a), F=z^2 and variable gravitational coupling; this is **HISTORICAL_VARIABLE_F**, not current Native ESET v1.7.2 fixed-MP. The exact executed notebook uses z and p=z_N, with an RHS positivity floor, not the log-state scheme proposed by the earlier spec. The wrapper executes precisely its two SHA-locked code cells in a fresh namespace; it is not a generic notebook executor or sandbox. It never writes original files, never substitutes a reconstructed solver, and never accepts arbitrary parameters, a caller-selected hash, or new observables.

Required authorized external source files (Cosmology / stage c / addendumG; use the exact title in Drive):

| Original filename | Bytes | SHA-256 |
| --- | ---: | --- |
| `addendum_g_gravity_chi_background_residual_solver_v0_1.ipynb` | 4586 | `a0380d6584c022349c6e59201fae3efb09b91a9b8b5a6b2f66f3d425aa2e099f` |
| `addendum_g_gravity_chi_background_residual_solver_v0_1.csv` | 220267 | `998a868d75e20335806f297093c66f56658f11b1030648665a50ad280ed2cf12` |
| `addendum_g_gravity_chi_background_residual_solver_v0_1.json` | 6737 | `03d6b4a9308b2970759fbae585efe6c9c0fb8189fcf04539ed1546f975801011` |
| `addendum_g_gravity_chi_background_solution_audit_v0_1.json` | 8772 | `888cae3fafc379c2152a0d50774384b3682788f8cfee2822538973959a224d7e` |
| `addendum_g_gravity_chi_background_residual_solver_spec_v0_1.json` | 6727 | `9b300b9da71f68bcbbd029130f097954adcf467f2102ac275a62fb417011c684` |
| `addendum_g_gravity_chi_background_realization_contract_v0_1.json` | 15911 | `650790c661870a33d6683c969cbdb8e4d8aac4950a2397491221925fbc4b9eaf` |

The original four JSON siblings match the applicable older v0.11/v0.12 JSON/MD bundle copies; see source crosswalk. The two original code cells solve in memory, and the 20-column CSV is a separate historical oracle, not written by the original notebook. The wrapper explicitly reconstructs its exported column format from fresh calculated arrays, not from copied CSV cells. No raw notebook, trajectory, third-party library, private graph or protected receipt is committed. A connector download may append .bin to the notebook; copy its exact bytes to the canonical filename, do not convert/resave. Extra files are ignored, never used. Every required file is independently pinned by name, byte count and hash; an altered notebook never executes. Public CI intentionally does not retrieve the external artifacts.

## Run and independently verify

```bash
python -m pip install -r requirements/hist001-constraints.txt
python -m native_eset historical gd --source-root /secure/gd --out /work/gd-runs --strict
python -m native_eset verify --source-root /secure/gd --receipt /work/gd-runs/hist002-gd-<run-id>/receipt.json --expected-sha256 <printed-digest>
```

The existing historical optional dependency extra also supplies NumPy/Pandas/SciPy. The verify command requires the exact recorded package code, externally pinned source, immutable fixed run_spec, trajectory, canonical receipt and digest sidecar. It recomputes all numerical gates and runs the original notebook again; it is not cryptographic proof of the original recorded execution. A fresh replay may use a different numerical environment (reported separately); self-contained hashes without an external digest do not authenticate the recorded run. Output root must be outside frozen source; a repeated run identity cannot overwrite previous output. Missing dependency, source mismatch or convergence/gate failure returns fail-closed rather than a physical conclusion. In particular, no generic RunSpec or native current-physics route is enabled.

## Fixed finite numerical contract

K0=1, lambda_U=1, Omega_m0=0.3, Omega_r0=9e-5, Omega_MEM0=0; N=-6..0, 240 starting nodes, tolerance 1e-6 and max_nodes=20000, 601 export rows; z_N(-6)=0 and z(0)=1. Freeze original solver iteration/node regression (3/639), all 20 ordered columns and all 601 rows. Independently recompute from z,p,r=z_NN: V_wall=z^2-1-2 ln z, D=z^2+2zp-p^2/6, E2=(Omega_SM+3 V_wall)/D, derivative of the complete denominator and numerator, E_N/E, scalar residual, log-state derived fields, F and G ratios. Original collocation RMS residual <=1e-6 and exported algebraic scalar residual <=1e-6, positivity, monotonicity and boundaries. All stored numeric cells compared under explicitly new portable engineering tolerances abs=1e-10, rel=1e-9; exact binary64 hex equality counted separately. These comparisons do NOT certify arbitrary-domain numerical error or physics. No source-level normalization repair: original E(0) is not one, only z(0) is normalized.

The original audit's preferred denominator margin >=0.01 and gravity drift <=10 **both fail**. They are provider-blocking watches, not candidate-regression failures; preserve both. No retuning, no positivity floor change, no silent replacement of this model with a different realization. Source-defined candidate-grid evidence cannot authorize eta, Sigma, Weyl, lensing, ISW, CMB, full_growth, native_sound_horizon, full_cosmology, physical-provider admission, validation, production scoring, no-particle-CDM or theory equivalence.

## Actual bounded local evidence

Local Linux CPython 3.13.5, NumPy 2.3.5, Pandas 2.2.3, SciPy 1.17.0: original source cold replay and wrapper execution reproduced 601/601 rows, 20/20 columns, 12,020/12,020 cells equal by binary64 hexadecimal representation; scaled comparison error 0. 3 iterations/639 nodes, solver RMS gate and independently recomputed scalar residual/domain/boundary checks passed. This is a local environment distinct from CI's pinned historical dependency versions. The 13 public source-free test cases passed with the real-source test skipped; all 14 cases passed when the exact six source objects were supplied. Real-source test also checks missing dependency, duplicate-run refusal, six self-rehashed receipt/claim alterations, changed trajectory+rehash and changed oracle. No original source bytes modified. Installed-wheel cold run and fresh receipt replay succeeded with `python -I` outside checkout, using the explicitly available local numerical dependencies through the venv site path. The local test wheel used a minimal local README (packaging metadata differs from the final repo wheel), exact changed runtime source SHA verified. A first missing-Pandas cold run produced a traceback; repaired dependency guard returns structured FAIL_CLOSED exit 2 without traceback and without final output. Local Ruff unavailable; CI is required. Private installed-wheel receipt SHA-256 `c6ad583a104825386ee32548eb98ed1ad297bf84590001660741a7b4bc5f2c65`; not an attached public artifact. Runtime source SHA `e97031c25947635ee897fd78717521fe68d0d2293882fef8337363cdd26287cb`; tests `ce24bd864b9c817edfa7426553bde293496aa0c51f1d86a76794b4e1453b9d90`; CLI `0ead0e1b802d669b77064ed0e78bd5a1a32caa6b0f7cd33b4ab92f1661b63b01`; capability registry `fd1d412844e45425afe7913ec7cc273893759f2aba6597ff8a46de9536921b2b` match local tested bytes. No claim of full prior repository suite or multi-platform source-dependent replay locally.

```bash
python -m pytest -q tests/historical/test_hist002_gd.py
# Authorized private replay only: set ESET_HIST002_GD_SOURCE_ROOT=/secure/gd first.
```

Public CI sees the source-free tests; the private replay skip is explicitly NOT_RUN if the environment variable is absent. Original 420-row RT-A and MEM integrators remain separately SOURCE_RECOVERY; this PR does not implement LegacyJuneBackend or NativeV172Backend. Next bounded import after release/merge gates: NATIVE-001-P1R using its own current fixed-MP source identity.
