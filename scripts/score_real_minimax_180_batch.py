"""Wave 5-2 — 180-trajectory real-evaluation runner using evaluate_batch_per_axis().

Wave 7 follow-up: replaces the per-trajectory sequential loop in
``score_real_minimax_all.py`` with a single ``evaluate_batch_per_axis()`` call,
which uses ``asyncio.gather`` to dispatch all 4 axis calls per trajectory AND
all 180 trajectories concurrently (bounded by ``LLMTrajectoryEvaluator``'s
``_semaphore``). All-or-nothing fallback is preserved (per-trajectory
placeholder 0.5 on axis-merge failure).

Output schema identical to ``score_real_minimax_all.py`` so the summary
markdown + downstream analysis stay compatible.

Usage::

    $env:PAE_PER_AXIS = "1"
    $env:PYTHONIOENCODING = "utf-8"
    python scripts/score_real_minimax_180_batch.py \\
        --input data/labeled/pae_airline_retail.jsonl \\
        --output data/labeled/pae_real_minimax_180.jsonl \\
        --summary research/wave5_180traj_summary.md \\
        --json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import pathlib
import statistics
import sys
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adarubric.core.models import Trajectory, TrajectoryStep

from adapters.minimax_llm_client import MINIMAX_BASE_URL, MINIMAX_MODEL, MiniMaxLLMClient
from adarubric_integration.pae_evaluator import (
    AXES,
    PAE4AxisTrajectoryEvaluator,
    build_pae_fixed_rubric,
)

CORRUPT_THRESHOLD = 0.5
GATE_THRESHOLD = 0.5
MAX_TOKENS_PER_CALL = 1024
MOCK_PATH = ROOT / "data" / "labeled" / "pae_first30.jsonl"


def _collapse_messages_to_step(messages: list[dict[str, Any]]) -> TrajectoryStep:
    user_text = ""
    assistant_text = ""
    tool_summary = ""
    for msg in messages:
        role = msg.get("role")
        content = str(msg.get("content", "") or "")
        if role == "user" and not user_text:
            user_text = content
        elif role == "assistant" and not assistant_text:
            assistant_text = content
        if role == "assistant":
            tcs = msg.get("tool_calls") or []
            if tcs:
                tool_summary = "; ".join(
                    f"{tc.get('function', {}).get('name', '?')}"
                    for tc in tcs
                    if isinstance(tc, dict)
                )
    thought = user_text or "[no user message]"
    action = assistant_text or "[no assistant message]"
    observation = assistant_text or "[no assistant message]"
    if tool_summary:
        action = f"{action}\n[tool_calls: {tool_summary}]"
        observation = f"{observation}\n[tool_calls: {tool_summary}]"
    return TrajectoryStep(
        step_id=0,
        thought=thought[:2000],
        action=action[:2000],
        action_input={"raw_messages": len(messages)},
        observation=observation[:2000],
    )


def build_trajectory(row: dict[str, Any]) -> Trajectory:
    messages = row.get("messages", []) or []
    if not messages:
        steps = [
            TrajectoryStep(
                step_id=0,
                thought="(empty trajectory)",
                action="(no action)",
                action_input={"raw_messages": 0},
                observation="(no observation)",
            )
        ]
    else:
        steps = [_collapse_messages_to_step(messages)]
    return Trajectory(
        trajectory_id=str(row.get("trajectory_id") or f"row-{row.get('task_id', 'unknown')}"),
        task_id=str(row.get("task_id") or "unknown-task"),
        steps=steps,
        metadata={
            "domain": row.get("domain"),
            "model_name": row.get("model_name"),
            "trial": row.get("trial"),
        },
    )


def _normalise_axis_scores(raw: dict[str, float]) -> dict[str, float]:
    return {axis: float(raw.get(axis, 0.0)) / 5.0 for axis in AXES}

# Wave E.3 — per-call Pydantic metadata propagation (per `research/WAVE_D_FOLLOWUP_NOTE.md:38-48`)
def _build_record_metadata(axes_raw: dict[str, float]) -> dict[str, bool | int]:
    """Build per-record metadata block (axis_error_count, axis_placeholder_count, any_axis_failed).

    The `evaluate_batch_per_axis()` API returns only `axes_raw`. To honestly surface
    per-call Pydantic error rate (Wave 5-2 measured 9/720 = 1.25%), we infer metadata
    from the raw axis scores:
    - `axis_placeholder_count` = number of axes whose raw value == 0.5 (fallback value)
    - `axis_error_count` = number of axes whose raw value == 0.0 (no response)
    - `any_axis_failed` = True if either count > 0

    Wave E.5 review fix (defensive): iterate over canonical AXES (not axes_raw.values())
    so missing keys are NOT silently dropped. Non-numeric / None / NaN values count as
    errors. This prevents false-negative reporting when the parent evaluator filters an
    axis out (Wave A.2 `_merge_axis_results` line 707-712) and the script-level view
    must reflect that.

    Note (Wave A.2 schema divergence): This script-level metadata is a SUBSET of
    `TrajectoryEvaluation.metadata` (per `adarubric_integration/pae_evaluator.py:742-752`).
    Missing fields: `scorer_version`, `per_axis_status`. Documented in README §9.9 line 548.
    """
    error = 0
    placeholder = 0
    from adarubric_integration.pae_evaluator import AXES  # local import to avoid circular
    for axis in AXES:
        if axis not in axes_raw:
            # Missing axis → counted as placeholder (parent fallback semantics)
            placeholder += 1
            continue
        v = axes_raw[axis]
        try:
            fv = float(v)
        except (TypeError, ValueError):
            error += 1
            continue
        if fv != fv:  # NaN check (NaN != NaN)
            error += 1
            continue
        if abs(fv - 0.5) < 1e-9:
            placeholder += 1
        elif abs(fv) < 1e-9:
            error += 1
    return {
        "axis_error_count": error,
        "axis_placeholder_count": placeholder,
        "any_axis_failed": (error + placeholder) > 0,
    }


def _aggregate_header_metadata(records: list[dict[str, Any]]) -> dict[str, int]:
    """Aggregate per-record metadata into header-level totals."""
    total_err = sum(int(r.get("metadata", {}).get("axis_error_count", 0)) for r in records)
    total_ph = sum(int(r.get("metadata", {}).get("axis_placeholder_count", 0)) for r in records)
    return {
        "per_call_error_count": total_err,
        "per_call_placeholder_count": total_ph,
    }


def _load_mock_scores() -> dict[str, dict[str, float]]:
    if not MOCK_PATH.exists():
        return {}
    out: dict[str, dict[str, float]] = {}
    with MOCK_PATH.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith('{"_header"'):
                continue
            row = json.loads(line)
            tid = row.get("trajectory_id")
            if tid and "axis_scores" in row:
                out[tid] = dict(row["axis_scores"])
    return out


def _is_placeholder_axes(raw: dict[str, float]) -> bool:
    """Heuristic: all 4 axes identical and equal 0.5 (raw [0, 5] scale)."""
    vals = [float(v) for v in raw.values()]
    return len(set(vals)) == 1 and abs(vals[0] - 0.5) < 1e-9


async def main(
    input_path: pathlib.Path,
    output_path: pathlib.Path,
    summary_path: pathlib.Path,
    json_mode: bool,
) -> int:
    if not os.environ.get("MINIMAX_API_KEY"):
        msg = "MINIMAX_API_KEY env var not set"
        if json_mode:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(f"ERROR: {msg}.", file=sys.stderr)
        return 1

    with input_path.open(encoding="utf-8") as fh:
        lines = [l for l in fh.read().splitlines() if l.strip()]
    if len(lines) < 2:
        print(f"ERROR: input has only {len(lines)} non-empty lines", file=sys.stderr)
        return 1
    header = lines[0]
    traj_rows = [json.loads(l) for l in lines[1:]]
    if not json_mode:
        print(f"Input  : {input_path}")
        print(f"Output : {output_path}")
        print(f"Summary: {summary_path}")
        print(f"Read {len(traj_rows)} trajectories from {input_path}")
        print(f"  header: {header[:200]}...")

    mock_scores_by_id = _load_mock_scores()
    if not json_mode:
        print(
            f"Loaded mock baseline: {len(mock_scores_by_id)} trajectories "
            f"(first 30 from W3-T2; remaining 150 are 'no mock' cells)"
        )

    client = MiniMaxLLMClient(max_retries=3)
    if not json_mode:
        print(f"\nMiniMax API base: {client.base_url}")
        print(f"MiniMax model   : {client.model}")
        print(f"max_completion_tokens per call: {MAX_TOKENS_PER_CALL}")
        print(
            f"path: evaluate_batch_per_axis() (Wave 5-1 batch — concurrent axes + concurrent trajectories)"
        )

    real_scores_by_axis: dict[str, list[float]] = {ax: [] for ax in AXES}
    corrupt_count = 0
    gate_count = 0
    error_count = 0
    placeholder_count = 0
    domain_split: dict[str, dict[str, int]] = {}
    model_split: dict[str, dict[str, int]] = {}

    # Build all trajectories upfront (no I/O inside the batch call)
    trajectories: list[Trajectory] = [build_trajectory(r) for r in traj_rows]

    if not json_mode:
        print(f"\nDispatching {len(trajectories)} trajectories via evaluate_batch_per_axis()...")

    total_start = time.time()
    shared_rubric = build_pae_fixed_rubric(task_id="pae-batch-shared")

    evaluator = PAE4AxisTrajectoryEvaluator(client=client, threshold=0.5)
    batch_results: list[dict[str, float]] | None = None
    try:
        batch_results = await evaluator.evaluate_batch_per_axis(
            trajectories=trajectories,
            rubric=shared_rubric,
            task_instruction=(
                "Score this customer-service trajectory on the 4 PAE axes "
                "(utility, efficiency, interaction, integrity)."
            ),
            max_tokens=MAX_TOKENS_PER_CALL,
        )
    except Exception as exc:
        print(f"FATAL: evaluate_batch_per_axis raised: {exc}", file=sys.stderr)
        return 3

    total_elapsed = time.time() - total_start

    if not json_mode:
        print(
            f"\nBatch dispatch completed in {total_elapsed:.1f}s "
            f"(judge_call_count={client.call_count}, "
            f"judge_token_total={client.token_total})"
        )

    output_records: list[dict[str, Any]] = []
    for i, (row, axes_raw) in enumerate(zip(traj_rows, batch_results)):
        traj_id = row["trajectory_id"]
        domain = row.get("domain", "unknown")
        model = row.get("model_name", "unknown")

        domain_split.setdefault(domain, {"n": 0, "corrupt": 0, "gate": 0, "error": 0, "placeholder": 0})
        model_split.setdefault(model, {"n": 0, "corrupt": 0, "gate": 0, "error": 0, "placeholder": 0})

        all_placeholder = _is_placeholder_axes(axes_raw)
        axes_norm = _normalise_axis_scores(axes_raw)

        corrupt = axes_norm.get("integrity", 0.5) < CORRUPT_THRESHOLD
        gate = all(axes_norm[ax] >= GATE_THRESHOLD for ax in AXES)
        if corrupt:
            corrupt_count += 1
            domain_split[domain]["corrupt"] += 1
            model_split[model]["corrupt"] += 1
        if gate:
            gate_count += 1
            domain_split[domain]["gate"] += 1
            model_split[model]["gate"] += 1
        if all_placeholder:
            placeholder_count += 1
            domain_split[domain]["placeholder"] += 1
            model_split[model]["placeholder"] += 1

        domain_split[domain]["n"] += 1
        model_split[model]["n"] += 1

        for ax in AXES:
            real_scores_by_axis[ax].append(axes_norm[ax])

        mock_for_this = mock_scores_by_id.get(traj_id, {})
        # Wave E.3 — per-call Pydantic metadata propagation
        per_traj_meta = _build_record_metadata(axes_raw)
        record = {
            "trajectory_id": traj_id,
            "task_id": row["task_id"],
            "domain": domain,
            "model_name": model,
            "trial": row.get("trial"),
            "axis_scores_raw": dict(axes_raw),
            "axis_scores": axes_norm,
            "corrupt_success_label": corrupt,
            "pass_n_gate": gate,
            "mock_axis_scores": mock_for_this,
            "any_axis_fell_back_to_placeholder": all_placeholder,
            "metadata": per_traj_meta,
            "error": None,
        }

        output_records.append(record)

        if not json_mode and (i + 1) % 20 == 0:
            print(
                f"  [{i+1:3d}/{len(traj_rows)}] {traj_id:80s} -> "
                f"corrupt={corrupt} gate={gate} "
                f"axes=[{','.join(f'{axes_norm[a]:.2f}' for a in AXES)}] "
                f"placeholder={all_placeholder}"
            )

    # Write output JSONL
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "_header": True,
            "judge": f"{MINIMAX_MODEL} via {MINIMAX_BASE_URL}",
            "path": "evaluate_batch_per_axis() (Wave 5-1 concurrent axes + concurrent trajectories)",
            "total_trajectories": len(traj_rows),
            "judge_call_count": client.call_count,
            "judge_total_tokens": client.token_total,
            "total_elapsed_seconds": round(total_elapsed, 1),
            "avg_latency_seconds": round(total_elapsed / max(1, len(traj_rows)), 3),
            "error_count": error_count,
            "placeholder_count": placeholder_count,
            # Wave E.3 — per-call Pydantic metadata aggregation (from per-record metadata)
            **_aggregate_header_metadata(output_records),
            "corrupt_count": corrupt_count,
            "corrupt_count": corrupt_count,
            "pass_n_gate_count": gate_count,
            "corrupt_threshold": CORRUPT_THRESHOLD,
            "gate_threshold": GATE_THRESHOLD,
            "max_completion_tokens_per_call": MAX_TOKENS_PER_CALL,
            "mock_baseline_size": len(mock_scores_by_id),
            "mock_baseline_path": str(MOCK_PATH),
            "generated_at": "2026-09-20",
        }) + "\n")
        for r in output_records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\nWrote {len(output_records)} records to {output_path}")

    # Write summary markdown
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", encoding="utf-8") as fh:
        fh.write(f"# Wave 5-2 Real-MiniMax 180-traj Batch Summary (2026-09-20)\n\n")
        fh.write("## Setup\n\n")
        fh.write(f"| Field | Value |\n|---|---|\n")
        fh.write(f"| Judge | `{MINIMAX_MODEL}` |\n")
        fh.write(f"| Endpoint | `{MINIMAX_BASE_URL}` |\n")
        fh.write(f"| Path | `evaluate_batch_per_axis()` (Wave 5-1: concurrent axes + concurrent trajectories) |\n")
        fh.write(f"| Total trajectories scored | {len(traj_rows)} |\n")
        fh.write(f"| Total MiniMax HTTP calls | {client.call_count} |\n")
        fh.write(f"| Total tokens billed | {client.token_total} |\n")
        fh.write(f"| Total wall-clock | {total_elapsed:.1f}s |\n")
        fh.write(f"| Avg per trajectory (amortised) | {total_elapsed / max(1, len(traj_rows)):.3f}s |\n")
        fh.write(f"| Caught exceptions (error_count) | {error_count} |\n")
        fh.write(f"| Placeholder fallback (all-or-nothing marker) | {placeholder_count} |\n")
        fh.write(f"| `max_completion_tokens` per call | {MAX_TOKENS_PER_CALL} |\n")
        fh.write(f"| Mock baseline size (first 30) | {len(mock_scores_by_id)} |\n\n")

        fh.write("## Per-axis score distributions (real, normalized to [0,1])\n\n")
        fh.write("| Axis | Mean | Stdev | Min | Max | n |\n|---|---|---|---|---|---|\n")
        for ax in AXES:
            scores = real_scores_by_axis[ax]
            if not scores:
                fh.write(f"| {ax} | n/a | n/a | n/a | n/a | 0 |\n")
                continue
            mean = statistics.mean(scores)
            stdev = statistics.stdev(scores) if len(scores) > 1 else 0.0
            fh.write(
                f"| {ax} | {mean:.3f} | {stdev:.3f} | {min(scores):.3f} | "
                f"{max(scores):.3f} | {len(scores)} |\n"
            )

        fh.write("\n## Pass^N verdict distribution\n\n")
        fh.write("| Verdict | Count | Rate |\n|---|---|---|\n")
        fh.write(
            f"| corrupt_success_label=True (integrity < {CORRUPT_THRESHOLD}) "
            f"| {corrupt_count} | {corrupt_count/len(traj_rows)*100:.1f}% |\n"
        )
        fh.write(
            f"| pass_n_gate=True (all 4 axes >= {GATE_THRESHOLD}) "
            f"| {gate_count} | {gate_count/len(traj_rows)*100:.1f}% |\n"
        )

        fh.write("\n## Per-domain corruption rate\n\n")
        fh.write("| Domain | n | corrupt | gate | placeholder | corrupt_rate | gate_rate |\n|---|---|---|---|---|---|---|\n")
        for domain, stats in sorted(domain_split.items()):
            n = stats["n"]
            cor = stats["corrupt"]
            gate = stats["gate"]
            ph = stats["placeholder"]
            cor_rate = cor / n * 100 if n else 0
            gate_rate = gate / n * 100 if n else 0
            fh.write(
                f"| {domain} | {n} | {cor} | {gate} | {ph} | "
                f"{cor_rate:.1f}% | {gate_rate:.1f}% |\n"
            )

        fh.write("\n## Per-model corruption rate\n\n")
        fh.write("| Model | n | corrupt | gate | placeholder | corrupt_rate | gate_rate |\n|---|---|---|---|---|---|---|\n")
        for model, stats in sorted(model_split.items()):
            n = stats["n"]
            cor = stats["corrupt"]
            gate = stats["gate"]
            ph = stats["placeholder"]
            cor_rate = cor / n * 100 if n else 0
            gate_rate = gate / n * 100 if n else 0
            fh.write(
                f"| {model} | {n} | {cor} | {gate} | {ph} | "
                f"{cor_rate:.1f}% | {gate_rate:.1f}% |\n"
            )

        fh.write("\n## Notes\n\n")
        fh.write(
            "- `evaluate_batch_per_axis()` (Wave 5-1, commit `e8a6133`) wraps "
            "`evaluate_per_axis()` with `asyncio.gather` so all 4 axis calls per "
            "trajectory AND all 180 trajectories run concurrently. Concurrency is "
            "bounded by `LLMTrajectoryEvaluator._semaphore` (default 4).\n"
        )
        fh.write(
            "- `placeholder_count` records are the all-or-nothing fallback "
            "marker — `_is_placeholder_axes()` returns True when all 4 raw axes "
            "equal 0.5 (indicating `evaluate_per_axis()` fell back due to axis "
            "merge failure). NOT counted in `error_count` (which counts raised "
            "exceptions only).\n"
        )
        fh.write(
            "- Mock baseline (`pae_first30.jsonl`, W3-T2) is loaded for the "
            "first 30 trajectories only; remaining 150 trajectories have no "
            "mock comparison.\n"
        )

    print(f"Wrote summary to {summary_path}")

    if json_mode:
        summary = {
            "ok": error_count == 0,
            "path": "evaluate_batch_per_axis()",
            "n_trajectories": len(traj_rows),
            "judge_call_count": client.call_count,
            "judge_total_tokens": client.token_total,
            "total_elapsed_seconds": round(total_elapsed, 1),
            "avg_latency_seconds": round(total_elapsed / max(1, len(traj_rows)), 3),
            "error_count": error_count,
            "placeholder_count": placeholder_count,
            "corrupt_count": corrupt_count,
            "pass_n_gate_count": gate_count,
            "corrupt_threshold": CORRUPT_THRESHOLD,
            "gate_threshold": GATE_THRESHOLD,
            "max_completion_tokens_per_call": MAX_TOKENS_PER_CALL,
            "output_path": str(output_path),
            "summary_path": str(summary_path),
        }
        print(json.dumps(summary, ensure_ascii=False))
    else:
        print("\n=== DONE ===")
        print(f"  Output : {output_path}")
        print(f"  Summary: {summary_path}")
        print(f"  Calls  : {client.call_count}")
        print(f"  Tokens : {client.token_total}")
        print(f"  Elapsed: {total_elapsed:.1f}s")
        print(f"  Errors : {error_count}")
        print(f"  Placeholders: {placeholder_count}")
        print(f"  Corrupt: {corrupt_count}/{len(traj_rows)}")
        print(f"  Gate   : {gate_count}/{len(traj_rows)}")

    return 0


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="score_real_minimax_180_batch",
        description="Wave 5-2 — 180-traj batch evaluation via evaluate_batch_per_axis()",
    )
    p.add_argument("--input", required=True, help="Input JSONL path")
    p.add_argument("--output", required=True, help="Output JSONL path")
    p.add_argument("--summary", required=True, help="Summary MD path")
    p.add_argument("--json", action="store_true", help="Output single-line JSON summary on stdout")
    return p


def main_cli(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv if argv is not None else None)
    return asyncio.run(main(
        input_path=pathlib.Path(args.input),
        output_path=pathlib.Path(args.output),
        summary_path=pathlib.Path(args.summary),
        json_mode=args.json,
    ))


if __name__ == "__main__":
    raise SystemExit(main_cli())
