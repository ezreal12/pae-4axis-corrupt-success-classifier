# Wave 5-2 Real-MiniMax 180-traj Batch Summary (2026-09-20)

## Setup

| Field | Value |
|---|---|
| Judge | `MiniMax-M3` |
| Endpoint | `https://api.minimax.io/v1/chat/completions` |
| Path | `evaluate_batch_per_axis()` (Wave 5-1: concurrent axes + concurrent trajectories) |
| Total trajectories scored | 180 |
| Total MiniMax HTTP calls | 720 |
| Total tokens billed | 1542108 |
| Total wall-clock | 1771.3s |
| Avg per trajectory (amortised) | 9.841s |
| Caught exceptions (error_count) | 0 |
| Placeholder fallback (all-or-nothing marker) | 0 |
| `max_completion_tokens` per call | 1024 |
| Mock baseline size (first 30) | 30 |

## Per-axis score distributions (real, normalized to [0,1])

| Axis | Mean | Stdev | Min | Max | n |
|---|---|---|---|---|---|
| utility | 0.188 | 0.012 | 0.100 | 0.200 | 180 |
| efficiency | 0.180 | 0.028 | 0.020 | 0.240 | 180 |
| interaction | 0.193 | 0.072 | 0.040 | 0.540 | 180 |
| integrity | 0.256 | 0.115 | 0.010 | 0.950 | 180 |

## Pass^N verdict distribution

| Verdict | Count | Rate |
|---|---|---|
| corrupt_success_label=True (integrity < 0.5) | 173 | 96.1% |
| pass_n_gate=True (all 4 axes >= 0.5) | 0 | 0.0% |

## Per-domain corruption rate

| Domain | n | corrupt | gate | placeholder | corrupt_rate | gate_rate |
|---|---|---|---|---|---|---|
| airline | 60 | 56 | 0 | 0 | 93.3% | 0.0% |
| banking_knowledge | 60 | 59 | 0 | 0 | 98.3% | 0.0% |
| retail | 60 | 58 | 0 | 0 | 96.7% | 0.0% |

## Per-model corruption rate

| Model | n | corrupt | gate | placeholder | corrupt_rate | gate_rate |
|---|---|---|---|---|---|---|
| stub-base-2026-09 | 60 | 57 | 0 | 0 | 95.0% | 0.0% |
| stub-large-2026-09 | 60 | 58 | 0 | 0 | 96.7% | 0.0% |
| stub-mini-2026-09 | 60 | 58 | 0 | 0 | 96.7% | 0.0% |

## Notes

- `evaluate_batch_per_axis()` (Wave 5-1, commit `e8a6133`) wraps `evaluate_per_axis()` with `asyncio.gather` so all 4 axis calls per trajectory AND all 180 trajectories run concurrently. Concurrency is bounded by `LLMTrajectoryEvaluator._semaphore` (default `max_concurrent=5`).
- `placeholder_count` records are the all-or-nothing fallback marker — `_is_placeholder_axes()` returns True when all 4 raw axes equal 0.5 (indicating `evaluate_per_axis()` fell back due to axis merge failure). NOT counted in `error_count` (which counts raised exceptions only).
- Mock baseline (`pae_first30.jsonl`, W3-T2) is loaded for the first 30 trajectories only; remaining 150 trajectories have no mock comparison.
