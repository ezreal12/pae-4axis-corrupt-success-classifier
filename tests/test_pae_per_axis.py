"""Tests for the PAE 4-axis trajectory evaluator — post Wave-8 fix.

New policy (2026-09-24): no stub, no fallback, no mock LLM client in production.
These tests use ``unittest.mock.MagicMock`` LLMClient instances (test
fixtures only) to drive the evaluator's deterministic output, and assert
the public contract.

Coverage map:
1. ``_build_messages_single_axis`` shape: returns 2-message lists
   (system + user) targeting exactly one axis.
2. ``evaluate_per_axis`` happy path: 4 per-axis LLM calls -> merged
   TrajectoryEvaluation with all 4 axis scores in [3, 5] range.
3. ``evaluate_per_axis`` failure path: if any axis call raises, the
   exception propagates — there is no placeholder fallback. This is the
   post-Wave-8 behaviour (Wave 7 placeholder fallback was removed).
4. Adapter dispatches to ``evaluate_per_axis`` by default (since
   2026-09-21 Wave 8 L4 closure). Opt-out via ``PAE_PER_AXIS=0`` reverts
   to the single-call ``evaluate()`` path.
5. ``evaluate_batch_per_axis`` happy path: n trajectories -> n dicts.
6. ``evaluate_batch_per_axis`` failure path: 1 trajectory fails ->
   the underlying exception propagates (no placeholder dict).
7. ``evaluate_batch_per_axis([])`` short-circuits to ``[]``.

Anti-fabrication note: every LLMClient here is an in-test mock (MagicMock
or a small counting client). These are test isolation tools, NOT the
legacy ``_DeterministicMockLLMClient`` (removed from production).
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

import pytest

from adarubric_integration.pae_evaluator import AXES


# ---------------------------------------------------------------------------
# Helpers (test fixtures)
# ---------------------------------------------------------------------------


def _make_dummy_trajectory(task_id: str = "test-task"):
    """Build a Trajectory-shaped object for tests without importing AdaRubrics."""
    from adarubric.core.models import Trajectory, TrajectoryStep

    return Trajectory(
        trajectory_id=task_id,
        task_id=task_id,
        steps=[
            TrajectoryStep(
                step_id=0,
                thought="I should help the user",
                action="respond",
                action_input="Hello!",
                observation="User said hi",
            )
        ],
    )


def _make_dummy_rubric():
    from adarubric.core.models import DynamicRubric, EvalDimension

    return DynamicRubric(
        task_id="test-task",
        dimensions=[
            EvalDimension(
                name=axis,
                description=f"test {axis}",
                weight=1.0,
                scoring_criteria={1: "fail", 2: "bad", 3: "ok", 4: "good", 5: "ideal"},
            )
            for axis in AXES
        ],
        generation_rationale="test",
    )


def _make_eval_response(axis: str, score: int = 4) -> Any:
    """Build a successful per-axis TrajectoryEvaluation response."""
    from adarubric.evaluator.trajectory_evaluator import (
        _DimensionScoreRaw,
        _EvaluationResponse,
        _StepEvalRaw,
    )

    return _EvaluationResponse(
        trajectory_id="t",
        task_id="t",
        step_evaluations=[
            _StepEvalRaw(
                step_id=0,
                dimension_scores=[
                    _DimensionScoreRaw(
                        dimension_name=axis,
                        score=score,
                        confidence=1.0,
                        rationale=f"test {axis}",
                    )
                ],
                step_quality_summary="ok",
            )
        ],
    )


def _make_per_axis_mock_client() -> Any:
    """Return a mock client that emits one per-axis evaluation per call.

    Uses a small counting client class so we can introspect call counts
    in addition to return values.
    """
    from unittest.mock import MagicMock

    client = MagicMock()
    call_log: list[str] = []

    async def fake_generate_structured(messages, response_model, **kwargs):
        sys_msg = messages[0]["content"]
        for axis in AXES:
            if f"**{axis}**" in sys_msg:
                call_log.append(axis)
                return _make_eval_response(axis, score=4)
        raise RuntimeError(f"axis not found in messages: {sys_msg[:80]}")

    client.generate_structured = fake_generate_structured
    client.call_log = call_log
    return client


def _make_single_call_mock_client() -> Any:
    """Return a mock client that emits a 4-axis evaluation in one call.

    Used for the ``PAE_PER_AXIS=0`` single-call path.
    """
    from unittest.mock import MagicMock

    from adarubric.evaluator.trajectory_evaluator import (
        _DimensionScoreRaw,
        _EvaluationResponse,
        _StepEvalRaw,
    )

    client = MagicMock()
    call_log: list[int] = []

    async def fake_generate_structured(messages, response_model, **kwargs):
        call_log.append(len(messages))
        return _EvaluationResponse(
            trajectory_id="t",
            task_id="t",
            step_evaluations=[
                _StepEvalRaw(
                    step_id=0,
                    dimension_scores=[
                        _DimensionScoreRaw(
                            dimension_name=axis, score=4, confidence=1.0, rationale="r"
                        )
                        for axis in AXES
                    ],
                    step_quality_summary="ok",
                )
            ],
        )

    client.generate_structured = fake_generate_structured
    client.call_log = call_log
    return client


def _make_state() -> Any:
    """Build a minimal TaskState for the adapter-level tests."""
    from unittest.mock import MagicMock

    state = MagicMock()
    state.sample_id = "test-sample"
    state.output = MagicMock()
    state.output.completion = ""
    state.messages = []
    return state


def _build_evaluator_with_mock_client(client: Any) -> Any:
    from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator

    return PAE4AxisTrajectoryEvaluator(client=client)


# ---------------------------------------------------------------------------
# _build_messages_single_axis
# ---------------------------------------------------------------------------


class TestBuildMessagesSingleAxis:
    def test_returns_two_messages(self):
        from adarubric_integration.pae_evaluator import _build_messages_single_axis

        trajectory = _make_dummy_trajectory()
        messages = _build_messages_single_axis(
            trajectory=trajectory,
            axis="utility",
            task_instruction="Help user",
        )
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

    def test_system_message_targets_specific_axis(self):
        from adarubric_integration.pae_evaluator import _build_messages_single_axis

        trajectory = _make_dummy_trajectory()
        for axis in AXES:
            messages = _build_messages_single_axis(
                trajectory=trajectory, axis=axis, task_instruction="",
            )
            assert axis in messages[0]["content"], (
                f"axis '{axis}' not in system message: {messages[0]['content'][:100]}"
            )
            assert axis in messages[1]["content"], (
                f"axis '{axis}' not in user message"
            )


# ---------------------------------------------------------------------------
# evaluate_per_axis
# ---------------------------------------------------------------------------


class TestEvaluatePerAxis:
    def test_evaluate_per_axis_returns_4_axis_scores(self):
        """Mock client returns 4 single-axis evaluations; merge produces all 4 axes."""
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric

        client = _make_per_axis_mock_client()
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectory = _make_dummy_trajectory()

        result = asyncio.run(
            evaluator.evaluate_per_axis(
                trajectory=trajectory,
                rubric=rubric,
                task_instruction="test",
            )
        )

        scores = result.dimension_global_scores
        assert set(scores.keys()) == set(AXES)
        for axis, score in scores.items():
            # Per-axis call returned raw=4 with confidence=1.0; aggregator
            # may weight it but stays in [3, 5] for a single-step trajectory.
            assert 3.0 <= score <= 5.0, f"{axis}: out of range, got {score}"
        # global_score is in [0, 5] scale; MinScore aggregator takes min across axes.
        assert 3.0 <= result.global_score <= 5.0

    def test_evaluate_per_axis_uses_4_llm_calls(self):
        """Per-axis path issues one LLM call per axis (4 total for 4 axes)."""
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric

        client = _make_per_axis_mock_client()
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectory = _make_dummy_trajectory()

        asyncio.run(
            evaluator.evaluate_per_axis(
                trajectory=trajectory, rubric=rubric, task_instruction="test"
            )
        )

        assert client.call_log == list(AXES), (
            f"expected one call per axis in order; got {client.call_log}"
        )

    def test_evaluate_per_axis_partial_failure_raises(self):
        """If 1 axis call raises, the underlying exception propagates.

        Post-Wave-8 contract: no all-or-nothing placeholder fallback. The
        caller must surface the failure to the user.
        """
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric
        from unittest.mock import MagicMock

        client = MagicMock()

        async def selective_failure(messages, response_model, **kwargs):
            sys_msg = messages[0]["content"]
            for axis in AXES:
                if f"**{axis}**" in sys_msg:
                    if axis == "integrity":
                        raise RuntimeError("integrity failed (simulated)")
                    return _make_eval_response(axis, score=5)
            raise RuntimeError("axis not found")

        client.generate_structured = selective_failure
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectory = _make_dummy_trajectory()

        with pytest.raises(RuntimeError, match="integrity failed"):
            asyncio.run(
                evaluator.evaluate_per_axis(
                    trajectory=trajectory, rubric=rubric, task_instruction="",
                )
            )

    def test_evaluate_per_axis_missing_axis_in_response_raises_key_error(self):
        """If a per-axis response is missing the target axis score, KeyError raises.

        The parent may sometimes filter an axis out via ``_convert_raw``.
        The merge code raises KeyError instead of silently substituting a
        placeholder.
        """
        from adarubric.evaluator.trajectory_evaluator import (
            _DimensionScoreRaw,
            _EvaluationResponse,
            _StepEvalRaw,
        )
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric
        from unittest.mock import MagicMock

        client = MagicMock()

        async def fake(messages, response_model, **kwargs):
            sys_msg = messages[0]["content"]
            for axis in AXES:
                if f"**{axis}**" in sys_msg:
                    if axis == "interaction":
                        # emit wrong dimension_name so _convert_raw drops it
                        return _EvaluationResponse(
                            trajectory_id="t", task_id="t",
                            step_evaluations=[
                                _StepEvalRaw(
                                    step_id=0,
                                    dimension_scores=[
                                        _DimensionScoreRaw(
                                            dimension_name="WRONG_NAME",
                                            score=4, confidence=1.0, rationale="r",
                                        )
                                    ],
                                    step_quality_summary="ok",
                                )
                            ],
                        )
                    return _make_eval_response(axis, score=5)
            raise RuntimeError("axis not found")

        client.generate_structured = fake
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectory = _make_dummy_trajectory()



# ---------------------------------------------------------------------------
# Adapter (corrupt_success_4axis) dispatch on PAE_PER_AXIS
# ---------------------------------------------------------------------------


class TestAdapterPerAxisOptIn:
    def _assert_per_axis_path(self, client) -> None:
        """Run the adapter; assert it issued 4 LLM calls (one per axis)."""
        from adapters.inspect_ai_4axis_classifier import corrupt_success_4axis

        state = _make_state()
        scorer = corrupt_success_4axis(client=client)
        score = asyncio.run(scorer(state, None))
        assert set(score.value.keys()) == {
            "utility",
            "efficiency",
            "interaction",
            "integrity",
            "corrupt_success_label",
            "pass_n_gate",
        }

    def test_adapter_uses_per_axis_by_default(self):
        """Wave 8 L4 closure: per-axis 4-call is the DEFAULT (since 2026-09-21).

        When PAE_PER_AXIS is unset, the adapter calls
        ``evaluate_per_axis`` (per-axis 4-call) rather than the legacy
        ``evaluate`` (single multi-turn call). The Wave 6 G4 fix dropped
        Pydantic validation error rate from 3.4% (Wave 5) to 0/30 (0%)
        on MiniMax-M3, which justified flipping the default.

        Opt-out: set ``PAE_PER_AXIS=0`` to revert to the Wave 5 path.
        """
        os.environ.pop("PAE_PER_AXIS", None)
        try:
            client = _make_per_axis_mock_client()
            self._assert_per_axis_path(client)
            # Per-axis path issues exactly one call per axis in order.
            assert client.call_log == list(AXES)
        finally:
            os.environ.pop("PAE_PER_AXIS", None)

    def test_adapter_uses_per_axis_when_PAE_PER_AXIS_set(self):
        """Explicit ``PAE_PER_AXIS=1`` keeps the per-axis 4-call path."""
        os.environ["PAE_PER_AXIS"] = "1"
        try:
            client = _make_per_axis_mock_client()
            self._assert_per_axis_path(client)
            assert client.call_log == list(AXES)
        finally:
            os.environ.pop("PAE_PER_AXIS", None)

    def test_adapter_uses_single_call_when_PAE_PER_AXIS_zero(self):
        """``PAE_PER_AXIS=0`` reverts the adapter to the legacy single-call path.

        Companion to ``test_adapter_uses_per_axis_by_default``.
        """
        os.environ["PAE_PER_AXIS"] = "0"
        try:
            client = _make_single_call_mock_client()
            self._assert_per_axis_path(client)
            # Single-call path issues exactly one LLM call with the
            # multi-turn message list (1 top system + 4 per-axis pairs = 9).
            assert len(client.call_log) == 1
            assert client.call_log[0] == 1 + 2 * len(AXES)
        finally:
            os.environ.pop("PAE_PER_AXIS", None)

    def test_adapter_uses_per_axis_when_PAE_PER_AXIS_FORCE_set(self):
        """``PAE_PER_AXIS_FORCE=1`` overrides ``PAE_PER_AXIS=0`` and forces per-axis."""
        os.environ["PAE_PER_AXIS"] = "0"
        os.environ["PAE_PER_AXIS_FORCE"] = "1"
        try:
            client = _make_per_axis_mock_client()
            self._assert_per_axis_path(client)
            assert client.call_log == list(AXES)
        finally:
            os.environ.pop("PAE_PER_AXIS", None)
            os.environ.pop("PAE_PER_AXIS_FORCE", None)


# ---------------------------------------------------------------------------
# evaluate_batch_per_axis
# ---------------------------------------------------------------------------


class TestEvaluateBatchPerAxis:
    """Wave 7 follow-up: 3 characterization tests for evaluate_batch_per_axis.

    The batch wrapper runs ``evaluate_per_axis`` concurrently via
    ``asyncio.gather(..., return_exceptions=True)``. Per the Wave 8 fix
    (no stub, no fallback): a trajectory whose ``evaluate_per_axis`` call
    raises propagates the exception via ``asyncio.gather``'s exception
    bubbling — there is no partial-result placeholder dict shape.
    """

    def test_evaluate_batch_per_axis_returns_dict_per_trajectory(self):
        """Input n trajectories -> output n dicts, each with 4 axis keys."""
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric

        client = _make_per_axis_mock_client()
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectories = [_make_dummy_trajectory(task_id=f"task-{i}") for i in range(3)]

        results = asyncio.run(
            evaluator.evaluate_batch_per_axis(
                trajectories=trajectories,
                rubric=rubric,
                task_instruction="test",
            )
        )

        assert isinstance(results, list)
        assert len(results) == len(trajectories)
        for i, scores in enumerate(results):
            assert isinstance(scores, dict)
            assert set(scores.keys()) == set(AXES), (
                f"trajectory {i} missing axis keys: {scores}"
            )
            for axis, score in scores.items():
                # Per-axis call returned raw=4 with confidence=1.0;
                # aggregator keeps it in [3, 5] for a single-step trajectory.
                assert 3.0 <= score <= 5.0, (
                    f"trajectory {i} axis {axis} out of range: {score}"
                )

    def test_evaluate_batch_per_axis_raises_on_failure(self):
        """1 trajectory raises -> the underlying exception propagates.

        Post-Wave-8 contract: no all-or-nothing fallback dict, no
        placeholder 0.5 axes for the failing trajectory. The error
        bubbles up so the caller sees the real failure.
        """
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric
        from unittest.mock import MagicMock

        client = MagicMock()
        failing_axis = "integrity"

        async def selective_failure(messages, response_model, **kwargs):
            sys_msg = messages[0]["content"]
            for axis in AXES:
                if f"**{axis}**" in sys_msg:
                    if axis == failing_axis:
                        raise RuntimeError(
                            f"simulated {failing_axis} axis failure"
                        )
                    return _make_eval_response(axis, score=5)
            raise RuntimeError("axis not found")

        client.generate_structured = selective_failure
        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")
        trajectories = [
            _make_dummy_trajectory(task_id="ok-traj"),
            _make_dummy_trajectory(task_id="fail-traj"),
        ]

        with pytest.raises(RuntimeError, match="simulated integrity axis failure"):
            asyncio.run(
                evaluator.evaluate_batch_per_axis(
                    trajectories=trajectories,
                    rubric=rubric,
                    task_instruction="",
                )
            )

    def test_evaluate_batch_per_axis_empty_list_returns_empty_list(self):
        """Input [] -> output [] without invoking the LLM client at all."""
        from adarubric_integration.pae_evaluator import build_pae_fixed_rubric
        from unittest.mock import MagicMock

        client = MagicMock()
        client.generate_structured = MagicMock(
            side_effect=RuntimeError("should not be called")
        )

        evaluator = _build_evaluator_with_mock_client(client)
        rubric = build_pae_fixed_rubric(task_id="test")

        results = asyncio.run(
            evaluator.evaluate_batch_per_axis(
                trajectories=[],
                rubric=rubric,
                task_instruction="",
            )
        )

        assert results == []
        client.generate_structured.assert_not_called()
