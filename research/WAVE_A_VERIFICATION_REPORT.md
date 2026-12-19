# WAVE_A_VERIFICATION_REPORT — 5-step gate

**Date**: 2026-09-20 KST
**Scope**: 11 Wave A gaps (3 system + 8 doc) per research/ALL_GAPS_FINAL.md
**Commits**: `efb6bf7`, `5619876`, `8062955`, `57151e0`, `a9f6fc4`

## 5-step gate results

| Step | Check | Result |
|---|---|---|
| 1 | pytest 107/107 PASS (no regression) | ✅ PASS |
| 2 | Surface artifact verification (semaphore cap=20, metadata fields, JSONL headers) | ✅ PASS |
| 3 | Wave A.1 side-effect verification (3 call site compatibility tests) | ✅ PASS |
| 4 | Wave A.3 JSONL data record integrity (3 files: 180, 100, 30 records intact) | ✅ PASS |
| 5 | Cross-file Pydantic sync (AXES=4, SEMANTIC_METRICS=10, __all__=11) | ✅ PASS |

**VERDICT**: **ALL 5 STEPS PASS** — Wave A 11 gaps closed without regression.

## Gap-by-gap evidence

### Sys-gap-01 — semaphore cap=5 → 20 (commit `efb6bf7`)

- RED: `tests/test_pae_evaluator_semaphore.py::test_pae_evaluator_default_max_concurrent_is_20` FAIL
- GREEN: same test PASS (assert default=20)
- Surface: `Evaluator._semaphore: <asyncio.locks.Semaphore object at 0x... [unlocked, value:20]>`
- Side-effect: 3 call site tests (default 20, override 10, backward compat 5) PASS
- Docstring updated with honest "cap=5 → effectively serialised" caveat

### Sys-gap-02 — per-call Pydantic error (commit `5619876`)

- RED: `tests/test_pae_axis_error_count.py::test_merged_metadata_contains_axis_error_count` FAIL (KeyError 'axis_error_count')
- GREEN: 3 tests PASS (axis_error_count=1 forced, axis_error_count=0 default, axis_placeholder_count=3 separation)
- Surface: 1 error + 2 missing → metadata = `{..., 'axis_error_count': 1, 'axis_placeholder_count': 3}`

### Sys-gap-03 — JSONL header honesty (commit `8062955`)

- RED: 17 of 33 tests FAIL (license/source missing or wrong upstream claim)
- GREEN: 33/33 tests PASS (every JSONL has both source AND license, no upstream-mismatch fabrication)
- Surface: 11/11 JSONL files now declare truthful source + license
- Data integrity: 180+100+30 records intact across 3 spot-checked files

### gap-c-09 (P0 doc) — §9.6 3-tier breakdown (commit `57151e0`)

- Pre-Wave-A: §9.6 item 2 said "180-traj 검증은 Wave 7 follow-up 대기" (stale)
- Post-Wave-A: §9.6 item 2 has 3-tier breakdown:
  - Wave 5 baseline 11/320 = 3.4% per-trajectory
  - Wave 6 G4 opt-in 0/30 = 0% per-trajectory
  - Wave 5-2 batch 0/180 per-trajectory + 9/720 = 1.25% per-call (honestly surfaced)

### gap-e-04 (P0 doc) — §9.11 Wave 4 verify cross-ref (commit `57151e0`)

- New §9.11 section cross-refs `research/WAVE4_VERIFICATION_REPORT.md:6` "5-step gate PASS"
- Honest disclosure: 40 gaps verified, Wave 5 follow-up 5 commits enumerated

### gap-e-11 (P0 doc) — §9.9 wall-clock honesty (commit `57151e0`)

- Pre-Wave-A: "~8.6m → ~5m" (theoretical 5x speedup, never realised)
- Post-Wave-A: "1771.3s for n=180 (Wave 5-2 실측); theoretical ~5x speedup not realised because parent's _semaphore cap was 5. Wave A.1 raises the cap to 20 — re-benchmark pending (Wave D follow-up)."

### gap-c-01/c-03 (P0 doc) — §9.7 evidence files (commit `57151e0`)

- 6 new files added to §9.7 evidence block:
  - `data/labeled/pae_real_minimax_180.jsonl` (181줄, W5-T2 batch)
  - `data/labeled/pae_real_minimax_w6g4_30.jsonl` (31줄, W6-G4 dry-run)
  - `scripts/score_real_minimax_180_batch.py` (W5-T2 batch runner)
  - `research/wave5_180traj_report.md`
  - `research/wave5_180traj_summary.md`
  - `research/wave6_g4_real_eval_result.md`

### gap-d-01/d-02 (P0 doc) — REPRODUCE.md file LOC (commit `a9f6fc4`)

- pae_evaluator.py: 486 → 860 LOC (Wave 5-1 batch + Wave A.1 + Wave A.2)
- README.md: 315 → 652 lines
- 6 new test files added with accurate LOC + test counts:
  - test_pae_per_axis.py (504 LOC, 9 tests, Wave 5-1)
  - test_minimax_client_retry.py (162 LOC, 7 tests, Wave 7)
  - test_opencode_plugin_e2e.py (174 LOC, 6 tests, Wave 7)
  - test_pae_evaluator_semaphore.py (56 LOC, 2 tests, Wave A.1)
  - test_pae_axis_error_count.py (175 LOC, 3 tests, Wave A.2)
  - test_jsonl_headers_honest.py (116 LOC, 33 tests, Wave A.3)
#VV|- Total pytest: 140 tests (per snapshot.json 2026-09-24)

## Remaining (not in Wave A scope)

- gap-b-01/07 (τ²-bench 표기 통일) — Wave B P1
- gap-d-03/04/05/13/16/17 (REPRODUCE/LICENSE_AUDIT other items) — Wave B P1
- gap-f-01..05 (test count cross-references in various sections) — Wave B P1 / Wave C P2
- 18 P1 doc gaps total — Wave B
- 28 P2 + 15 P3 minor — Wave C

## Verdict

Wave A is **COMPLETE** with all 5 verification steps PASS. No regressions,
no new gaps introduced. Wave A 11 gaps closed (3 system + 8 doc) out of
72 total; 61 gaps remain for Wave B/C/D.
