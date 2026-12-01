# NATIVE-001-P1R — frozen VC1 current-native background integration

**1 December 2026. Nonpromoting bounded software candidate.** Base main `69beeeae6b42b010490e66216ba4737ed3bb1912`, exact base tree `39eb07864d50a94974428ca6df40c80b56e31bf2`. Historical variable-F GD and the current fixed-MP one-map VC1 candidate are distinct. The controlling graph is read-only v0.16.39; this PR does not mutate any scientific verdict, output admission, F7 holdout, provider normalization or validation flag.

## Exact source contract

Use the original external `Native_ESET_VC1_BASE_MEM_P1R_CDM_Candidate_Freeze_v0_1_RELEASE_PACKAGE.zip`, 1,491,961 bytes, SHA-256 `bd012cab32cc3023196eb0f870781e8517afb31346e33c41d5201f9531993d21`. In authorized Drive the archive is under Cosmology / stage c / ESET4closurephase2. It is not published by this PR. The wrapper pins the whole archive and nine individually required members, including the 30,013-byte original producer `inputs/p1r_new_core_probe.py` SHA `4fcb69bd02f3a7d80a152ddd68b550b2922fcd1cce0c5574f1f9c30cc2b8c055`, exact original trajectory SHA `09895c019c46ff047eb8340838fb6bb010778df2a6deeb610e21f19ae0620ab7`, and written v1.7.2 authority SHA `9ce8b93036fb145a18666d4d54f74b90141faf1849ab33e5dbbab12e989b43d4`. See immutable pins in `src/native_eset/backends/v172.py`. Never reconstruct the producer from the paper or execute arbitrary notebooks; this is trusted exact-source execution, not a sandbox.

Frozen candidate SHA `50ad36b0d0cfb008dcf3bd15a4e3b1c608cb00282eb640a460f348abad2ce9ef`; family SHA `27a53eb5d6d6a4e17cbe16a107179f5862f6f33cb37cf1fde02c66a06efc2cce`; core SHA `6019f753b3756127fc902a4467a97f9a7fba054579b378d29e15ba536a917c43`. N=-22..0, rho_b0=0.15, rho_cdm0=0.75, m_chi2=0.2759152798910502, U_off=0, input-anchored H_star. Retain photons/equilibrium pairs, massless neutrinos, baryons, conventional CDM, scalar and one-map material/MEM. Only the exact parent identity is supported. DM-A, SF, QREG, LRE, BG and LAB remain off. No new physical source or calibration.

## Dedicated commands

Python >=3.11 for the original NumPy 2.3.5 / SciPy 1.17.0 pins. The package's source-free tooling still supports Python 3.10; public CI does not download the external archive.

```bash
python -m pip install '.[p1r]'
python -m native_eset native p1r --source-archive /secure/VC1.zip --out /work/p1r-runs --strict
python -m native_eset verify --source-archive /secure/VC1.zip --receipt /work/p1r-runs/p1r-<run-id>/receipt.json --expected-sha256 <printed-digest>
python -m native_eset native p1r-off-controls --source-archive /secure/VC1.zip --strict
```

Receipts bind exact RunSpec, complete imported package .py/.json source digest, source archive/member hashes, internal scientific identity, executed environment and output bytes. A repeated run cannot overwrite the original. The verifier performs a fresh fixed-mass solve, checks all 105,648 cells against the pinned oracle, independently audits algebra/constraint/entropy screens, and rejects rehashed changes to identity, claim or trajectory. Receipt replay requires the exact recorded package and environment/trajectory bytes; portable numerical agreement with the historical oracle is separately gated at abs=1e-10 / rel=1e-9, exact binary64 equality is reported separately. Receipt verification is not a signature, independent-team reproduction or scientific admission. No generic GR RunSpec may dispatch native or historical observables.

## Actual bounded local evidence

- Previous exact-source segmented reproduction: full original 31/31 gates, original 25-point root scan, exact root and three byte-identical original outputs; original monolithic producer timed out twice. The separately published later 99-point normalization/thermal hardening audit is NOT_RUN in this integration, and root uniqueness is not proved.
- Final integrated package executed with local Linux CPython 3.13.5 / NumPy 2.3.5 / SciPy 1.17.0; 18/18 targeted tests with authorized VC1, 11 passed / 7 protected tests skipped without VC1. The source-free tests do not imply protected replay in public CI.
- Local adapter and isolated installed-wheel fresh replay reproduce 2201 rows × 48 columns, 105,648/105,648 binary64 equal, scaled error zero. Source tree digest `61e15d0b452964ffeecb8d30f5dbda12ba91e3d6b65ea0714e099e3d072771b7`. Installed wheel uses minimal local README metadata, not the final repository distribution; code payload matches exact tested package. First missing-dependencies cold run correctly failed closed exit 2 with no finalized output; pinned numerical libraries then explicitly supplied via the environment's site path. Cold receipt hash (locator only) `1004f1f5bfd0d52ca6ae5e9097fb60ba2bcc0954deca3da79d9b0d0db61c8eb4`.
- Five separate homogeneous controls MEM_OFF, SHEAR_OFF, SCALAR_OFF, MATERIAL_OFF, GR_OFF each solve 2201 points, with max independently recomputed constraint or expansion-derivative discrepancy 6.661338147750939e-16. No H0 reroot; material-off zero auxiliary state is bookkeeping only, singular 1/w, 1/T, 1/zeta residuals are not evaluated. This is not a proof of perturbation recovery or full hyperbolicity.
- Differentiated Friedmann/continuity diagnostic retains the finite thermal interpolation defect (max |delta h| 2.5217605781335806e-12, normalized total continuity defect 5.0428841720319835e-12) under a new finite-grid 1e-10 diagnostic tolerance, not a subtraction or relaxation of the original algebraic Bianchi threshold. Entropy-current correction max 0.016157775698195712 below 0.05; full-law MEM residual checks retained. No continuum error claim.
- The per-call frozen Radau receipt truthfully marks full original 31-gate campaign and off-control suite NOT_RUN; the separate controls and previous segmented campaign have their own bounded evidence. The later hardened thermal/root campaign is separate.
- Final local code SHA-256: `pyproject.toml` = `deccb7b4af9abee9d6d2386f832b6d72d4e9c60eeac9657d0710787b3f3e0647`; `src/native_eset/backends/v172.py` = `5bdc2d369be745accdb56763384d51c572ad1e12a533ed9f44d8f39ba9ae2983`; `src/native_eset/capabilities.py` = `3aca6007f5738c1815f30ce08b970dc9bc42f8da2f4ea784ba71c39d3b280266`; `src/native_eset/cli.py` = `74b570aefcf7e8aab1756fcd846ff94441bda2807b146d26c93847dae4d3d931`; `src/native_eset/runner.py` = `4853894c64ef67256e5e1821ea7381006069c3506cd5170c5a27998c3b6be17d`; `tests/test_backend_blockers.py` = `8da1ffd445e1155290ca827bc5f4efa7cb892fe3c9c362fe689273b00299e0c5`; `tests/test_v172_p1r.py` = `c3ee349470c50e5277a913123c5eb3416c27357659b7703a4a26bf8ae390bbcf`. Full repository suite, Ruff and exact-head six-platform CI NOT_RUN locally. Existing #72 exact-new-main workflow and independent external review/rights accounting are separate; archive readback before advancing the controlling release. No protected source bytes or private receipts published.

## Next

After this candidate passes CI and software review, import the rerooted lower-baryon successor under its own core and source identity, followed by source-native PRIMAT and HYREC-2. Do not copy parent composition/authority onto the successor. No P3 or physical observable/validation promotion.
