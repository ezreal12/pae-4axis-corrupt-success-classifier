"""Score 1 trajectory end-to-end with the real MiniMax/M3 judge (W5-T1).

Wires ``adapters.minimax_llm_client.MiniMaxLLMClient`` into
``adarubric_integration.pae_evaluator.PAE4AxisTrajectoryEvaluator`` and
runs ``evaluate(...)`` on the first non-header line of
``data/raw/tau3_airline_30.jsonl``.

Output:
- Prints 4 axis scores (raw [0,5] and normalised [0,1]).
- Prints MiniMax token usage + HTTP call count.
- Prints corrupt_success_label + pass_n_gate.
- Writes ``data/labeled/evidence_real_minimax_first.jsonl`` with:
    line 1: header (judge, call_count, token_total, trajectory_id)
    line 2: payload (trajectory_id, axis_scores, corrupt_success_label, pass_n_gate)

Usage::

    set MINIMAX_API_KEY=<...>          # Windows PowerShell
    python scripts/score_one_trajectory_real.py

    # or with a custom line:
    python scripts/score_one_trajectory_real.py --line 3
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


from adarubric.core.models import Trajectory, TrajectoryStep  # noqa: E402

from adapters.minimax_llm_client import (  # noqa: E402
    MINIMAX_BASE_URL,
    MINIMAX_MODEL,
    MiniMaxLLMClient,
)
from adarubric_integration.pae_evaluator import (  # noqa: E402
    AXES,
    PAE4AxisTrajectoryEvaluator,
    build_pae_fixed_rubric,
)


EVIDENCE_PATH = Path(os.environ.get(
    "PAE_EVIDENCE_PATH",
    str(ROOT / "data" / "labeled" / "evidence_real_minimax_first.jsonl"),
))
DEFAULT_INPUT = ROOT / "data" / "raw" / "tau3_airline_30.jsonl"


def _load_trajectory_line(path: Path, line_no: int) -> dict:
    """Return the JSON object at the given 1-based line number.

    Line 1 is the metadata header; line 2 is the first trajectory.
    """
    with path.open("r", encoding="utf-8") as fh:
        lines = [line for line in fh.read().splitlines() if line.strip()]
    if line_no < 2 or line_no > len(lines):
        raise IndexError(
            f"line_no {line_no} out of range 2..{len(lines)} (file has "
            f"{len(lines)} non-empty lines; line 1 is the metadata header)"
        )
    return json.loads(lines[line_no - 1])


def _build_trajectory(record: dict) -> Trajectory:
    """Build an :class:`adarubric.core.models.Trajectory` from one tau3 record.

    The tau3 stub trajectories carry a flat ``messages`` list (system /
    user / assistant). We collapse them into a single
    :class:`TrajectoryStep` whose ``thought`` is the user instruction and
    whose ``action`` / ``observation`` are derived from the assistant
    reply — enough to drive the PAE evaluator through its message-format
    branch.
    """
    messages = record.get("messages", []) or []
    user_text = ""
    assistant_text = ""
    for msg in messages:
        role = msg.get("role")
        if role == "user" and not user_text:
            user_text = str(msg.get("content", "") or "")
        elif role == "assistant" and not assistant_text:
            assistant_text = str(msg.get("content", "") or "")

    action = assistant_text or "[no assistant message]"
    observation = assistant_text or "[no assistant message]"
    thought = user_text or "[no user message]"

    step = TrajectoryStep(
        step_id=0,
        thought=thought,
        action=action,
        action_input={"instruction": user_text},
        observation=observation,
    )

    trajectory_id = str(record.get("trajectory_id") or f"tau3-{record.get('task_id', 'unknown')}")
    task_id = str(record.get("task_id") or "tau3-task")
    return Trajectory(
        trajectory_id=trajectory_id,
        task_id=task_id,
        steps=[step],
        metadata={
            "domain": record.get("domain"),
            "model_name": record.get("model_name"),
            "trial": record.get("trial"),
        },
    )


def _normalise(raw: dict[str, float]) -> dict[str, float]:
    """Map parent's [0, 5] axis globals into [0.0, 1.0] floats."""
    return {axis: float(raw.get(axis, 0.0)) / 5.0 for axis in AXES}


def _print_section(title: str) -> None:
    bar = "=" * 60
    print(f"\n{bar}\n{title}\n{bar}")


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Path to tau3 trajectory JSONL.",
    )
    parser.add_argument(
        "--line",
        type=int,
        default=2,
        help="1-based line number to load (default: 2 = first trajectory; line 1 is the header).",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=1024,
        help="max_completion_tokens sent to MiniMax (default: 1024).",
    )
    args = parser.parse_args()

    record = _load_trajectory_line(Path(args.input), args.line)
    print("Input record keys:", sorted(record.keys()))
    print(f"trajectory_id: {record.get('trajectory_id')}")
    print(f"task_id: {record.get('task_id')}")
    print(f"model_name: {record.get('model_name')}")

    trajectory_obj = _build_trajectory(record)
    print(f"Trajectory steps: {len(trajectory_obj.steps)}")
    print(f"Trajectory step_id[0]: {trajectory_obj.steps[0].step_id}")

    # ------------------------------------------------------------------
    # Wire MiniMax into the PAE evaluator
    # ------------------------------------------------------------------
    client = MiniMaxLLMClient(max_retries=1)
    print(f"\nMiniMax API base: {client.base_url}")
    print(f"Model: {client.model}")
    print(f"max_completion_tokens per request: {args.max_tokens}")

    rubric = build_pae_fixed_rubric(task_id=trajectory_obj.task_id)
    evaluator = PAE4AxisTrajectoryEvaluator(client=client, threshold=0.5)

    started = time.monotonic()
    try:
        result = await evaluator.evaluate(
            trajectory=trajectory_obj,
            rubric=rubric,
            task_instruction=(
                "Score this airline customer service trajectory on the 4 PAE "
                "axes (utility, efficiency, interaction, integrity)."
            ),
            max_tokens=args.max_tokens,
        )
    except Exception as exc:
        elapsed = time.monotonic() - started
        _print_section("ERROR")
        print(f"Evaluator raised after {elapsed:.2f}s: {type(exc).__name__}: {exc}")
        print(f"MiniMax HTTP calls attempted: {client.call_count}")
        print(f"Tokens billed: {client.token_total}")
        if client.last_response is not None:
            print(f"Last HTTP status: {client.last_response.status_code}")
            print(f"Last HTTP body[:300]: {client.last_response.text[:300]}")
        return 2
    elapsed = time.monotonic() - started

    raw_scores = dict(result.dimension_global_scores)
    norm = _normalise(raw_scores)

    _print_section("RESULT (raw [0, 5])")
    for axis in AXES:
        print(f"  {axis:12s}: {raw_scores.get(axis):.3f}")

    _print_section("NORMALIZED [0, 1]")
    for axis in AXES:
        print(f"  {axis:12s}: {norm[axis]:.3f}")

    corrupt = norm["integrity"] < 0.5
    gate = all(v >= 0.5 for v in norm.values())

    _print_section("DERIVED BOOLEANS")
    print(f"  corrupt_success_label : {corrupt}")
    print(f"  pass_n_gate           : {gate}")

    _print_section("MINIMAX USAGE")
    print(f"  HTTP calls       : {client.call_count}")
    print(f"  total_tokens     : {client.token_total}")
    print(f"  elapsed_seconds  : {elapsed:.2f}")

    # ------------------------------------------------------------------
    # Persist evidence
    # ------------------------------------------------------------------
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    header_line = {
        "_header": True,
        "judge": f"{MINIMAX_MODEL} via {MINIMAX_BASE_URL}",
        "judge_call_count": client.call_count,
        "judge_token_total": client.token_total,
        "elapsed_seconds": round(elapsed, 3),
        "trajectory_id": record.get("trajectory_id"),
        "task_id": record.get("task_id"),
        "input_path": str(args.input),
        "input_line": args.line,
        "max_completion_tokens": args.max_tokens,
    }
    payload_line = {
        "trajectory_id": record.get("trajectory_id"),
        "task_id": record.get("task_id"),
        "axis_scores_raw": raw_scores,
        "axis_scores_normalized": norm,
        "corrupt_success_label": corrupt,
        "pass_n_gate": gate,
        "global_score": result.global_score,
    }
    with EVIDENCE_PATH.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps(header_line, ensure_ascii=False) + "\n")
        fh.write(json.dumps(payload_line, ensure_ascii=False) + "\n")

    _print_section("EVIDENCE")
    print(f"  wrote {EVIDENCE_PATH}")

    # Final success/fail summary
    if client.call_count == 0:
        print("\nFAIL: MiniMax made 0 HTTP calls — client never reached the API.")
        return 3
    if client.token_total <= 0:
        print("\nWARN: MiniMax returned no usage data (some deployments omit it).")

    return 0


if __name__ == "__main__":
    # Make sure the key is actually set before we run; clearer error than a
    # mid-call RuntimeError.
    if not os.environ.get("MINIMAX_API_KEY"):
        print("ERROR: MINIMAX_API_KEY env var not set.", file=sys.stderr)
        sys.exit(1)
    raise SystemExit(asyncio.run(main()))