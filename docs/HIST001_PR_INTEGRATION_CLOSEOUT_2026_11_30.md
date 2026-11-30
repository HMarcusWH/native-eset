# HIST-001 — original 28-PR source integration closeout

**30 November 2026 — integration record, NOT a scientific or controlling software release.**

Tracker: [issue #68](https://github.com/HMarcusWH/native-eset/issues/68). The original 8 November programme started from `f5ce70cc19d4875de1a2adf47ea40f8345a775cf`. Live GitHub PR metadata was rechecked individually for all 28 entries: every entry was closed by merge. No supersession closures were needed. All four waves are integrated (A 2/2; B 14/14; C 11/11; D 1/1). At this checkpoint, before the documentation-only follow-up, there were zero open PRs.

## Exact integration inventory

| Wave | PR | Merge SHA | Source-only scope |
| --- | --- | --- | --- |
| A | [#66](https://github.com/HMarcusWH/native-eset/pull/66) | `ec407f9ac101e63b3e1a019ad025ff5f6954af64` | Two-engine sign scanner |
| A | [#67](https://github.com/HMarcusWH/native-eset/pull/67) | `075b138871c520b7fcb4accbeebb6270dc7f81ba` | Source-bound sign integration |
| B | [#51](https://github.com/HMarcusWH/native-eset/pull/51) | `84d9c6cbd021c7491284579e757dd475a993134c` | Saturated-aperture and BV obstruction |
| B | [#53](https://github.com/HMarcusWH/native-eset/pull/53) | `7690d5408a485c79b504877d371197347dc41872` | Six fixed-aperture discrepancies |
| B | [#54](https://github.com/HMarcusWH/native-eset/pull/54) | `3c748e694bc0ed691e9f121ea4e5e02928fdf555` | Crossing-aperture bands |
| B | [#55](https://github.com/HMarcusWH/native-eset/pull/55) | `dd6c30a98732ed8b4cabda562a28ed570604b4a5` | Finite-H versus smooth bridge |
| B | [#56](https://github.com/HMarcusWH/native-eset/pull/56) | `ed08c14e11fa33e138403df8db03a193230cc7a9` | Sampled binary64 interpolation |
| B | [#57](https://github.com/HMarcusWH/native-eset/pull/57) | `54b2466772dc4f784e94e8d2af7367177dd11f61` | D120 seam |
| B | [#58](https://github.com/HMarcusWH/native-eset/pull/58) | `59fd0fd46371fe6dc3aacffe7b73940f75ee7698` | Mass/gradient error split |
| B | [#59](https://github.com/HMarcusWH/native-eset/pull/59) | `367231bdd3a277aa94d41f06b6a9e831bdbc7479` | Signed stencil gap |
| B | [#60](https://github.com/HMarcusWH/native-eset/pull/60) | `de1082bb2ab6daa3eec05d36c3d47f4d447ac664` | Independent Bessel K integral |
| B | [#61](https://github.com/HMarcusWH/native-eset/pull/61) | `2cb72350ce6b1ada4997b0c42ce7efbd71d757c1` | Mstar derivative and BV bounds |
| B | [#62](https://github.com/HMarcusWH/native-eset/pull/62) | `d2a2c3d9e2d831255896c65287935954cdc13b7a` | Signed affine bands |
| B | [#63](https://github.com/HMarcusWH/native-eset/pull/63) | `948008ca185ce6cad650a938bbe34b63df52b9c0` | At least ten Peano zeros |
| B | [#64](https://github.com/HMarcusWH/native-eset/pull/64) | `587eeaba71c8b00665af21a649819923a605e5ef` | At least sixteen Peano zeros |
| B | [#65](https://github.com/HMarcusWH/native-eset/pull/65) | `e0c9e30bac51b6c9276b428582c7a91268d14e64` | Exactly sixteen selected-remainder zeros on six specified bands |
| C | [#40](https://github.com/HMarcusWH/native-eset/pull/40) | `548614a70bf10fa28d4bf0d9b9d983a2582b10c0` | External proof-kit replay gate |
| C | [#41](https://github.com/HMarcusWH/native-eset/pull/41) | `e3a2126fd049def299034433238daffd3423c4c6` | Finite-proxy root-count candidate |
| C | [#42](https://github.com/HMarcusWH/native-eset/pull/42) | `eabaac2bc7c1abcd92af87082818b5d8b0a7b2d3` | March versus finite-proxy discrepancy |
| C | [#43](https://github.com/HMarcusWH/native-eset/pull/43) | `cbfbe86cbbc37a012a0767e6eb008a8a23854827` | Frozen K180 cylinder/stencil |
| C | [#44](https://github.com/HMarcusWH/native-eset/pull/44) | `fae47a45397f79b1598e6fb69b6747a25c820848` | D120 and q/aperture bridge |
| C | [#45](https://github.com/HMarcusWH/native-eset/pull/45) | `dcf51b52556977a5f2ff0c1901a5782f8ac20f7c` | Component-PL comparator |
| C | [#46](https://github.com/HMarcusWH/native-eset/pull/46) | `56e865199d8f1c64f0b75724141fe7ca3f01d186` | Analytic derivative and conditional C3 |
| C | [#47](https://github.com/HMarcusWH/native-eset/pull/47) | `ed1e9c686101e011f80fe61476db9cef779f3933` | Bessel M2/M3 envelopes |
| C | [#48](https://github.com/HMarcusWH/native-eset/pull/48) | `dc4878dc747f74f82bf68ece91114052ca0729a8` | First-node ideal-secant bridge |
| C | [#49](https://github.com/HMarcusWH/native-eset/pull/49) | `82d215e44e4bd03374bcf86e1c80ec74477cc2f7` | Twelve crossing-node stencil comparison |
| C | [#50](https://github.com/HMarcusWH/native-eset/pull/50) | `790d9a6eee959712693615d323f2c41c9295c40a` | All-180-node rational K180 gap |
| D | [#7](https://github.com/HMarcusWH/native-eset/pull/7) | `17f1182c41600bac6dc0aa94ae828d02751c3e3e` | RangeFinder diagnostic only |

## Last integration verification

- Main after the original programme: `17f1182c41600bac6dc0aa94ae828d02751c3e3e`. Tree `8d4d12ea342991a66cbf966283f40adbfa2a6db6` is identical to the tested #7 head `e8a0f9f652d853d0d331c5aee585d630a1ea2ff7` and tested PR merge ref `effb639379d7519e7e0255ec21c62e1b817579bb`; exact merge parents are previous main `790d9a6eee959712693615d323f2c41c9295c40a` and that head.
- GitHub [#50 postmerge CI](https://github.com/HMarcusWH/native-eset/actions/runs/46403514570) SUCCESS 6/6, 1279 tests passed per runner; [#7 six-platform CI](https://github.com/HMarcusWH/native-eset/actions/runs/46404314438) SUCCESS 6/6, 1310 passed per runner; 2 skips and 32 passing subtests on each runner. [#7 official full diagnostic](https://github.com/HMarcusWH/native-eset/actions/runs/46404314430) SUCCESS. All thirteen raw logs inspected; no errors, expected duplicate-ZIP negative-test and nonblocking dependency deprecation warnings. CI verified 523/544 manifest entries respectively.
- Final integrated manifest Git blob `bc1f2df5fe80fec177e467d6975f4c0b1d4d9cb5`; 544 SHA-256 entries (545 tracked files including the manifest). Original 46+3 historical source/negative records and source lock unchanged; all 521 other inherited non-manifest blobs outside the two reconciled documentation files unchanged. Original legacy production code and workflow definitions retained; two test modules isolated, not numerical formulas changed.
- Final integrated main [postmerge CI](https://github.com/HMarcusWH/native-eset/actions/runs/46425029129) **QUEUED at creation of this record**. Consult live run status; exact-tree postmerge validation remains required. Do not equate exact-head success with final-main execution.

## RangeFinder: retain both identities

PR #7 integrates source-locked diagnostics, not the missing original accelerated execution. The pre-existing October original-with-oracle audit recorded `HIST001B_ARCHIVED_REPLAY_MISMATCH_FAIL_CLOSED`, zero of 4000 original ordered rows matching all fields within 1e-8; the 30 November no-oracle workflow independently verified the new diagnostic with `HIST001B_SOURCE_NOT_RECOVERED_NO_ORACLE`, expected exit 4, and receipt SHA-256 `6bc54fe7816788b23c98a9b83b32aae8178e12a0181238610fb5d793495137e9`. This is a new execution of the reproducible diagnostic, not a new verification of the private oracle. Retained [diagnostic artifact](https://github.com/HMarcusWH/native-eset/actions/runs/46404314430/artifacts/15371013448) and [source snapshot](https://github.com/HMarcusWH/native-eset/actions/runs/46404314430/artifacts/15371737890) are CI uploads; independent artifact download/readback is not claimed here.

| Nuisance width | Original archived 6/6 | Reproducible diagnostic 6/6 |
| --- | ---: | ---: |
| 1% | 323 | 328 |
| 2% | 140 | 135 |
| 5% | 23 | 14 |
| 10% | 3 | 4 |

Original accelerated evaluator, original RNG/width-trial draw mapping and original 600 prechecks remain unrecovered. The 600 NEW synthetic checks are not those originals. [Issue #8](https://github.com/HMarcusWH/native-eset/issues/8) stays open. Do not run protected evidence jobs or copy the 12-file external oracle into public GitHub without separate authorization.

## Claim ceiling and pending release gates

- Original March fitted Set A 6/6, spherical negative 2/6 and independent D2d 3/6 retain their distinct model and data-use identities. No refit or new holdout.
- The source-connected exact-real finite H_new mathematical candidate is not the original compiled NumPy/libm evaluator, sampled-H interpolation, component-PL or selected-smooth Mstar comparator. The exact-sixteen Peano result concerns a quadrature remainder on six registered aperture bands, not Einstein roots. Conditional mathematical claims retain their individual hypotheses and review status.
- Independent theorem review, applicable private source-bound replay, human code/security/license review and protected archive byte readback remain outstanding wherever not already evidenced. This record does not certify all proofs or redistributability.
- D3 published covariance, D4 disjoint holdout, D5 same-metric Weyl source and contemporary theory compatibility remain separately gated by issues [#11](https://github.com/HMarcusWH/native-eset/issues/11), [#12](https://github.com/HMarcusWH/native-eset/issues/12) and [#19](https://github.com/HMarcusWH/native-eset/issues/19).
- Pinned Theory-State v0.16.39 and controlling G4b.1b release are not advanced. No new physical provider, empirical validation, no-particle-CDM cosmology or production-scoring admission follows from this software integration.

| Remaining release operation | Status at checkpoint |
| --- | --- |
| Exact integrated-main six-platform CI | QUEUED; link above |
| Documentation reconciliation CI and any subsequent exact-main validation | NOT_RUN |
| Independent artifact inventory and byte readback / new immutable release ZIP + SHA | NOT_RUN here |
| Authorized Drive upload and exact-byte readback before START_HERE update | NOT_RUN here |
| Scientific/source recovery and review | OPEN/BLOCKED as specified per claim |

Retain the prior verified release until its successor has passed the separate release protocol. The older B2 and 29 October release ledgers describe historical checkpoints, not the current main. No controlling pointer or archived receipt has been replaced by this record.
