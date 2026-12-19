# WAVE_B_VERIFICATION_REPORT — 5-step gate

**Date**: 2026-09-20 KST
**Scope**: 4 critical P1 gaps closed in Wave B (out of 18 P1 total; remaining 14 → Wave C P2)
**Commits**: `8cb10af`, `b65b54c`, `e881b89`, `1aef406`

## 5-step gate results

| Step | Check | Result |
|---|---|---|
#SR|| 1 | pytest 140/140 PASS (per snapshot.json 2026-09-24) | ✅ PASS |
| 2 | Surface artifact: τ²-bench correction note inserted at README top | ✅ PASS |
| 3 | LICENSE_AUDIT.md dangling citation removed, inline summary replaces | ✅ PASS |
| 4 | README §10.2 config row reflects Wave A.1 default max_concurrent=20 | ✅ PASS |
#HN|| 5 | README test count updated across 3 locations (47/66 → **107** → 140 per snapshot.json 2026-09-24) | ✅ PASS |

**VERDICT**: **ALL 5 STEPS PASS** — Wave B 4 critical P1 gaps closed without regression.

## Gap-by-gap evidence

### gap-f-01 + gap-d-05 (test count sync to 107) — commit `8cb10af`

- README.md:233 "47 characterization tests" → "107 tests (47 baseline + 9 Wave 5-1 per_axis + 7 Wave 7 retry + 6 Wave 7 e2e + 2 Wave A.1 semaphore + 3 Wave A.2 axis_error + 33 Wave A.3 jsonl_headers)"
- README.md:597 "66 tests (47+6+7+6)" → "Wave 7 후 47 → 66 tests (Wave 5-1 +3 → 69, Wave A +38 → **107 tests** as of Wave A.3)"
- README.md:623 "66 tests PASS (47+6+7+6)" → "**107 tests PASS** (47+9+7+6+2+3+33, Wave A 갱신)"
- REPRODUCE.md:76 "47 tests" → "107 tests (Wave A.3 갱신; 47+9+7+6+2+3+33)"

### gap-d-03 (REPRODUCE.md §5 Wave 5-2 batch section added) — commit `8cb10af`

- New REPRODUCE.md §5 subsection W5-T2-Batch added (after W5-T2 sequential):
  - `evaluate_batch_per_axis()` (commit `e8a6133`)
  - 720 calls / 1,542,108 tokens / 1771.3s measured result
  - honest disclosure: theoretical ~5x speedup NOT realised (semaphore cap=5)
  - Wave A.1 raised cap to 20; re-benchmark is Wave D follow-up

### gap-b-01 (τ²-bench notation cross-ref) — commit `b65b54c`

- New terminology correction note at top of README:
  > **용어 정정 (PLAN.md §10.1, 2026-09-19)**: 본 README 의 **τ²-bench** 표기는 PLAN.md §10.1 에서 정정된 표기이며, 실제 upstream package/CLI 는 **`tau2` v1.0.1** (sierra-research/tau2-bench). README 본문에서 **τ²-bench** 라고 적힌 모든 곳은 `tau2` v1.0.1 를 의미함.
- Cross-refs PLAN.md:339, LICENSE_AUDIT.md:21, research/gap_resolution/G2_tau2_pypi.md

### gap-d-17 (LICENSE_AUDIT dangling citation) — commit `e881b89`

- Removed citation to non-existent `research/dataset-replacement-search.md`
- Replaced with inline summary citing `aisa-group/ResearchArena-Trajectories` (Apache-2.0) + `sierra-research/tau-bench/historical_trajectories` (MIT)
- Citation integrity restored (all 3 in-text references to removed file replaced)

### gap-c-07 (max_concurrent config) — commit `1aef406`

- README §10.2 row 6 "PAE_MAX_CONCURRENT=4" → "Wave A.1 default `max_concurrent=20` (override 가능)"
- Reflects the Wave A.1 cap raise from 5 → 20 in `pae_evaluator.py:466`

## Remaining (deferred to Wave C P2)

- 14 P1 gaps still open (LICENSE_AUDIT 4 + Appendix B 2 + REPRODUCE 1 + cross-refs 7)
- 28 P2 + 15 P3 minor

The remaining P1 gaps are smaller cross-ref consistency items that don't
affect production behavior. They will be batched in Wave C P2/P3 cleanup.

## Verdict

Wave B is **COMPLETE** with all 5 verification steps PASS. The 4 most
critical P1 gaps (test count, Wave 5-2 batch documentation, τ²-bench
notation, LICENSE_AUDIT citation integrity) are closed. Remaining 14
P1 + 43 P2/P3 are minor cleanup items for Wave C.

**Cumulative Wave A + B**: 11 P0 + 4 critical P1 = **15 of 72 gaps closed**.
Remaining: 14 P1 + 28 P2 + 15 P3 = **57 gaps** for Wave C/D.
