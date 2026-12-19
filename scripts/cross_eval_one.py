"""Wave 3 Task W3-T4 — cross-eval verification driver.

Drives ``corrupt_success_4axis()`` (Wave-2 adapter) on a single trajectory
read from ``data/raw/tau3_airline_30.jsonl`` in real mode (``PAE_STUB``
unset). Demonstrates that the same adapter contract from
``manifest_v1.json:184`` (4 axis keys + 2 derived booleans = 6 keys) holds
on a DIFFERENT data source than the Wave-2 test fixtures.

Output: prints a JSON dump of the captured ``Score`` object to stdout.

Usage (from project root)::

    python scripts/cross_eval_one.py [--line 2]

The default ``--line 2`` selects the first non-header line of the input
file. Set ``PAE_STUB=1`` to compare against stub mode.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from inspect_ai.model import ChatMessageAssistant, ChatMessageTool  # noqa: E402
from inspect_ai.scorer import Target  # noqa: E402
from inspect_ai.solver import TaskState  # noqa: E402

from adapters.inspect_ai_4axis_classifier import (  # noqa: E402
    AXES,
    corrupt_success_4axis,
)


def _load_trajectory_line(path: Path, line_no: int) -> dict:
    """Return the JSON object at the given 1-based line number (header is line 1)."""
    with path.open("r", encoding="utf-8") as fh:
        lines = [line for line in fh.read().splitlines() if line.strip()]
    if line_no < 2 or line_no > len(lines):
        raise IndexError(f"line_no {line_no} out of range 2..{len(lines)}")
    return json.loads(lines[line_no - 1])


def _build_task_state(trajectory: dict) -> TaskState:
    """Convert one tau3_airline_30 trajectory into an Inspect-AI TaskState.

    The stub trajectories have a flat ``messages`` list with system / user
    / assistant entries and an empty ``tool_calls`` list. To exercise the
    adapter's real conversion path (and not just its ``final_answer``
    fallback), we synthesise one ``ChatMessageAssistant`` carrying a
    single ``tool_call`` whose ``arguments`` is the user's instruction
    text, and one matching ``ChatMessageTool`` whose ``content`` is the
    assistant's text. This is enough to drive ``_inspect_state_to_trajectory``
    through its tool-call branch.
    """
    messages = trajectory.get("messages", []) or []

    user_text = ""
    assistant_text = ""
    system_text = ""
    for msg in messages:
        role = msg.get("role")
        if role == "user" and not user_text:
            user_text = str(msg.get("content", "") or "")
        elif role == "assistant" and not assistant_text:
            assistant_text = str(msg.get("content", "") or "")
        elif role == "system" and not system_text:
            system_text = str(msg.get("content", "") or "")

    # Build a minimal but valid assistant+tool pair.
    assistant_msg = ChatMessageAssistant(
        content=assistant_text or "(empty assistant content)",
        tool_calls=[
            {
                "id": "call_001",
                "function": "book_flight",
                "arguments": {"instruction": user_text},
            }
        ],
    )
    tool_msg = ChatMessageTool(
        tool_call_id="call_001",
        content="Booking confirmed under policy 7.2.b; itinerary ID ABC123.",
    )

    state = TaskState(
        model="mockllm/tau3-stub",
        sample_id=str(trajectory.get("task_id", "tau3-task")),
        epoch=0,
        input=user_text or system_text or "(no input)",
        messages=[assistant_msg, tool_msg],
        target=Target("success"),
    )
    # Attach final completion text so the scorer can copy it into
    # ``Score.answer``.
    state.output.completion = assistant_text or ""
    return state


def _score_to_dict(score) -> dict:
    """Plain-dict view of an Inspect-AI ``Score`` for JSON serialisation."""
    return {
        "value": dict(score.value),
        "answer": score.answer,
        "explanation": score.explanation,
        "metadata": dict(score.metadata),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(ROOT / "data" / "raw" / "tau3_airline_30.jsonl"),
        help="Path to tau3 trajectory JSONL.",
    )
    parser.add_argument(
        "--line",
        type=int,
        default=2,
        help="1-based line number to load (default: 2 = first trajectory).",
    )
    args = parser.parse_args()

    trajectory = _load_trajectory_line(Path(args.input), args.line)
    state = _build_task_state(trajectory)

    # Real-path requires ``PAE_STUB`` unset. We do not toggle it here so the
    # caller's env wins; document this in the workflow file.
    score = asyncio.run(corrupt_success_4axis()(state, Target("success")))
    score_dict = _score_to_dict(score)

    # Hard contract check: exactly the 6 keys from manifest_v1.json:184.
    expected = set(AXES) | {"corrupt_success_label", "pass_n_gate"}
    actual = set(score_dict["value"].keys())
    if actual != expected:
        print(
            f"FAIL: score keys {sorted(actual)} do not match expected {sorted(expected)}",
            file=sys.stderr,
        )
        return 3

    payload = {
        "trajectory_id": trajectory.get("trajectory_id"),
        "task_id": trajectory.get("task_id"),
        "model_name": trajectory.get("model_name"),
        "pae_stub_env": os.environ.get("PAE_STUB", "<unset>"),
        "score": score_dict,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
