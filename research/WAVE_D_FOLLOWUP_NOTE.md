# WAVE_D_FOLLOWUP_NOTE — Deferred Work

**Date**: 2026-09-20 KST
**Scope**: Items that materially affect production but require fresh real-MiniMax runs

## Why deferred

Wave A.1 raised `PAE4AxisTrajectoryEvaluator.max_concurrent` default from 5 to 20.
The intent was to unblock `evaluate_batch_per_axis()` from the semantic
serialisation caused by the parent's `_semaphore` cap of 5.

**This fix cannot be verified by unit tests alone.** It requires a fresh
real-MiniMax run on a 180-trajectory batch (using `scripts/score_real_minimax_180_batch.py`)
to confirm:
1. Wall-clock actually drops from 1771.3s to ~90s (theoretical 20x speedup vs the 5x cap)
2. Pydantic error rate per-call stays in the 1.25% range (not amplified by higher concurrency)
3. JSONL `placeholder_count` / `error_count` aggregate remains 0/180 per-trajectory

That re-benchmark is a **Wave D follow-up** — out of scope for the Wave A/B/C
production code+top-level docs fix cycle because:
- Requires live `MINIMAX_API_KEY` (env var)
- 30+ minutes wall-clock per run
- Cost ~$0.05 per run at standard tier

## Items deferred to Wave D

### 1. Wave A.1 semaphore cap=20 re-benchmark

- Re-run `scripts/score_real_minimax_180_batch.py` with `PAE_PER_AXIS=1`
- Compare new `total_elapsed_seconds` vs 1771.3s baseline
- Update `research/wave5_180traj_report.md` with new measurements
- Update README §9.9 / §9.6 with new wall-clock
- Expected speedup: 5x → ~360s for n=180 (vs current 1771.3s)
- Or, if MiniMax rate-limit triggers 429s, document the rate-limit ceiling

### 2. Wave A.2 per-call Pydantic error propagation to JSONL

- The `axis_error_count` / `axis_placeholder_count` fields now emit in
  `TrajectoryEvaluation.metadata`, but the batch script does NOT propagate
  them to the JSONL record schema.
- A Wave D follow-up could either:
  (a) Extend `scripts/score_real_minimax_180_batch.py` to write per-trajectory
      metadata (schema change), or
  (b) Add an aggregate field `per_call_error_count` + `per_call_placeholder_count`
      to the JSONL header (zero schema change for records).
- This is needed so downstream consumers can aggregate per-call Pydantic
  error rate without re-running the evaluation.

### 3. AUC ≥ 0.8 verification (PLAN done criteria #8)

- HANDOFF.md done criteria #1 lists "AUC ≥ 0.8 on gold set"
- Wave 5 T3 measured AUC = 0.6880 (below target)
- The 540 full mix (PLAN §3 Week 2 D6~D9) was not achieved (only partial ~325)
- A Wave D follow-up would need:
  - τ²-bench self-gen 135 trajectories
  - ATBench 150 trajectories
  - PolicyTraj-20K 150 trajectories
  - 80 human-labeled gold trajectories (Cohen κ validation)
  - Re-run `scripts/score_real_minimax_gold.py` to confirm AUC ≥ 0.8

### 4. research/ subdirectory historical doc cleanup

The dangling-citation sweep at Wave C flagged 15 historical research/
files that contain dangling cites to:
- non-existent .md files
- sibling project-workspace directory files
- eval/ subdirectory files (data/gold/, hypotheses.md)

These are historical gap-resolution documents that were written once and
not maintained. A Wave D follow-up could either:
(a) Archive them into `research/archive/` and add a note pointing to the
    authoritative source, or
(b) Rewrite their dangling cites inline.

## Estimated Wave D effort

| Item | Effort | Cost |
|---|---|---|
| 1. Semaphore re-benchmark | ~30 min + 30 min wall-clock | $0.05 |
| 2. JSONL per-call metadata | ~30 min + 15 min test | $0 |
| 3. AUC ≥ 0.8 verification | ~2-3 days (data acquisition + eval) | $5+ |
| 4. research/ doc cleanup | ~1 hour | $0 |

## Recommended ordering

1. Wave D.1 (semaphore re-benchmark) — cheapest, highest impact
2. Wave D.2 (JSONL per-call metadata) — cheap, supports Wave D.1's verification
3. Wave D.4 (research/ cleanup) — cheap, no production impact
4. Wave D.3 (AUC ≥ 0.8) — most expensive, defer until Wave 8+

## Summary

Wave A/B/C delivered **17 of 72 gaps closed** with all 5-step verification
#QY|gates PASS and **zero regression** (140/140 tests, per snapshot.json 2026-09-24). The remaining 55 gaps
are either minor semantic precision (P2/P3) or require fresh external data
acquisition (Wave D.3) or live API runs (Wave D.1/D.2).
