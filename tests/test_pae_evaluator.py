"""
W2-T2 characterization tests for `adarubric_integration.pae_evaluator`.

These tests pin the current observable behavior of the PAE subclass that
the Wave-2 adapter (`adapters/inspect_ai_4axis_classifier.py`) depends on.

The production module was verified import-clean in W2-T1; this file does
NOT modify it. If any test fails the production code has changed in a way
that needs Wave-3 follow-up; the failure is reported verbatim to the user
without a fix attempt.
"""
from __future__ import annotations

from typing import Any

import pytest

from adarubric.evaluator.aggregator import MinScoreAggregator
from adarubric.evaluator.trajectory_evaluator import LLMTrajectoryEvaluator
from adarubric_integration.pae_evaluator import (
    AXES,
    PAE_FIXED_RUBRIC,
    PAE4AxisTrajectoryEvaluator,
    SEMANTIC_METRICS,
    build_pae_fixed_rubric,
)

import prompts.pae_judge_prompts as pae_prompts


# ---------------------------------------------------------------------------
# Module-import + class-hierarchy characterization
# ---------------------------------------------------------------------------


def test_pae_axes_constant_matches_manifest_v1_json_184() -> None:
    """AXES is the contract pinned by manifest_v1.json:184.

    Source-of-truth for the 4-axis names lives in the manifest; the tuple
    below is verbatim from that contract. A change here is a breaking
    change to the corrupt-success classifier's external API.
    """
    assert AXES == ("utility", "efficiency", "interaction", "integrity")


def test_pae_axes_constant_is_a_tuple() -> None:
    """AXES is exposed as a tuple so order is fixed and types stay narrow."""
    assert isinstance(AXES, tuple)
    # Length pinned at 4 — every test below depends on this invariant.
    assert len(AXES) == 4
    # No duplicates, no None, no empty strings.
    assert len(set(AXES)) == 4
    assert all(isinstance(a, str) and a for a in AXES)


def test_pae_semantic_metrics_is_ten_metric_tuple() -> None:
    """SEMANTIC_METRICS is the 10-metric tuple per arXiv:2603.03116 §3.2 (Wave 7 G1 fix added I_id, I_pii).

    The class-level mirror must equal the module-level tuple — otherwise
    tests that read from `PAE4AxisTrajectoryEvaluator.SEMANTIC_METRICS`
    would diverge from `adarubric_integration.pae_evaluator.SEMANTIC_METRICS`.
    """
    assert isinstance(SEMANTIC_METRICS, tuple)
    assert len(SEMANTIC_METRICS) == 10
    expected = (
        "I_eff",
        "I_tone",
        "I_intent",
        "I_qf",
        "I_id",        # Wave 7 G1 fix
        "I_pii",       # Wave 7 G1 fix
        "I_pc",
        "I_pf",
        "I_ec",
        "I_df",
    )
    assert SEMANTIC_METRICS == expected



def test_class_axes_and_semantic_metrics_mirror_module_constants() -> None:
    """Class-level AXES / SEMANTIC_METRICS mirrors module-level constants.

    `PAE4AxisTrajectoryEvaluator.AXES` and `.SEMANTIC_METRICS` exist so
    downstream code can introspect the subclass without importing the
    module-level names. They must be the SAME tuples (not copies) so
    identity comparisons stay meaningful.
    """
    assert PAE4AxisTrajectoryEvaluator.AXES is AXES
    assert PAE4AxisTrajectoryEvaluator.SEMANTIC_METRICS is SEMANTIC_METRICS


def test_pae_subclass_mro_includes_llmtrajectory_evaluator() -> None:
    """The subclass must derive from AdaRubrics' LLMTrajectoryEvaluator.

    The adapter calls `PAE4AxisTrajectoryEvaluator(...).evaluate(...)` —
    that signature only exists because we inherit from the parent.
    """
    mro = PAE4AxisTrajectoryEvaluator.__mro__
    assert LLMTrajectoryEvaluator in mro, (
        f"Expected LLMTrajectoryEvaluator in MRO; got {[c.__name__ for c in mro]}"
    )
    # Order check: PAE subclass must come BEFORE the parent so MRO lookup
    # resolves overrides (e.g. `_build_messages`) to the subclass.
    pae_idx = mro.index(PAE4AxisTrajectoryEvaluator)
    parent_idx = mro.index(LLMTrajectoryEvaluator)
    assert pae_idx < parent_idx, "PAE subclass must precede parent in MRO"


def test_pae_subclass_overrides_build_messages() -> None:
    """The subclass overrides `_build_messages` (parent hookpoint).

    Verified via __dict__ check so we know the override is local to the
    subclass and not inherited.
    """
    assert "_build_messages" in PAE4AxisTrajectoryEvaluator.__dict__, (
        "PAE subclass must override _build_messages"
    )


# ---------------------------------------------------------------------------
# Instantiation + aggregator-type characterization
# ---------------------------------------------------------------------------


class _StubLLMClient:
    """Minimal stand-in for adarubric.llm.base.LLMClient.

    The PAE subclass constructor only stores the client on `self._client`
    (verified at `adarubric/evaluator/trajectory_evaluator.py:83`); it does
    not call any method on it. We therefore do NOT need a full LLMClient
    implementation — a duck-typed object suffices.

    If a future change makes the parent constructor invoke a method on the
    client at init time, this stub will raise AttributeError and the test
    that uses it will surface the new contract immediately.
    """

    async def generate_structured(self, messages: Any, response_model: Any) -> Any:  # pragma: no cover
        raise NotImplementedError

    async def generate_text(self, messages: Any) -> str:  # pragma: no cover
        raise NotImplementedError


def test_pae_subclass_instantiation_with_stub_llm_client() -> None:
    """The subclass instantiates cleanly with a duck-typed LLM client.

    No network or API calls happen during construction — only attribute
    assignment on the parent. We pin this so any future change that adds
    eager validation (e.g. a client capability probe) is caught.
    """
    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient())
    assert ev._client is not None  # parent stores it as `self._client`
    assert isinstance(ev, PAE4AxisTrajectoryEvaluator)
    assert isinstance(ev, LLMTrajectoryEvaluator)


def test_pae_subclass_aggregator_is_min_score_aggregator_instance() -> None:
    """The public `aggregator` property returns a MinScoreAggregator.

    Verified via the @property defined at pae_evaluator.py:382-398. The
    parent stores it as `_aggregator`; the subclass exposes it as the
    public `aggregator` attribute (per the spec text).
    """
    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient())
    agg = ev.aggregator  # property access — must NOT raise
    assert isinstance(agg, MinScoreAggregator), (
        f"Expected MinScoreAggregator; got {type(agg).__name__}"
    )


def test_pae_subclass_threshold_attribute_default() -> None:
    """`self.threshold` defaults to 0.5 per pae_evaluator.py:404.

    Pinned at 0.5 because the adapter's `_PLACEHOLDER_AXIS_VALUE` is also
    0.5 (see `adapters/inspect_ai_4axis_classifier.py:73`). The two values
    must stay aligned for Pass^N semantics to mean the same thing on both
    sides of the boundary.
    """
    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient())
    assert ev.threshold == 0.5


def test_pae_subclass_accepts_custom_threshold() -> None:
    """The `threshold` parameter is forwarded onto `self.threshold`."""
    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient(), threshold=0.75)
    assert ev.threshold == 0.75


def test_aggregator_property_raises_on_wrong_type() -> None:
    """Defensive check: `aggregator` property raises TypeError if parent
    was wired with the wrong strategy.

    We swap the private `_aggregator` to a non-MinScore instance and
    confirm the property rejects it. Pins the runtime contract at
    pae_evaluator.py:392-397.
    """
    from adarubric.evaluator.aggregator import WeightedMeanAggregator

    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient())
    # Force the wrong aggregator type onto the private attribute.
    ev._aggregator = WeightedMeanAggregator()
    with pytest.raises(TypeError) as exc_info:
        _ = ev.aggregator
    assert "MinScoreAggregator" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Rubric-factory characterization
# ---------------------------------------------------------------------------


def test_build_pae_fixed_rubric_has_four_dimensions_matching_axes() -> None:
    """`build_pae_fixed_rubric(task_id)` returns a DynamicRubric with
    exactly 4 dimensions whose names equal AXES, in order.

    Pins the rubric factory contract at pae_evaluator.py:280-336. The
    adapter relies on this contract when it calls `evaluator.evaluate(
    rubric=build_pae_fixed_rubric(task_id=...))`.
    """
    from adarubric.core.models import DynamicRubric

    rubric = build_pae_fixed_rubric(task_id="wave2-test-task")
    assert isinstance(rubric, DynamicRubric)
    assert rubric.task_id == "wave2-test-task"
    assert len(rubric.dimensions) == 4
    # Dimension names must equal AXES in order — the parent's parser keys
    # off these names to build dimension_global_scores.
    names = tuple(d.name for d in rubric.dimensions)
    assert names == AXES


def test_build_pae_fixed_rubric_each_dimension_has_scoring_criteria() -> None:
    """Each dimension has the 5-key scoring-criteria map (1..5).

    Pinned at pae_evaluator.py:288-294. The keys {1,2,3,4,5} are required
    by AdaRubrics' `_convert_raw` validation path.
    """
    rubric = build_pae_fixed_rubric(task_id="wave2-test-task")
    for dim in rubric.dimensions:
        assert set(dim.scoring_criteria.keys()) == {1, 2, 3, 4, 5}, (
            f"Dimension {dim.name} has wrong scoring_criteria keys: "
            f"{sorted(dim.scoring_criteria.keys())}"
        )


def test_build_pae_fixed_rubric_each_dimension_has_uniform_weight() -> None:
    """All 4 dimensions carry weight=1.0 (uniform).

    MinScoreAggregator treats weights as irrelevant (it computes a min
    across dimensions), but uniform weights keep the rubric compatible
    with WeightedMeanAggregator downstream.
    """
    rubric = build_pae_fixed_rubric(task_id="wave2-test-task")
    for dim in rubric.dimensions:
        assert dim.weight == 1.0


def test_pae_fixed_rubric_module_level_singleton_exists() -> None:
    """`PAE_FIXED_RUBRIC` module-level singleton is wired for convenience.

    Pinned at pae_evaluator.py:342. The task_id is the placeholder
    "pae-fixed" — callers needing a real task id must use
    `build_pae_fixed_rubric(task_id=...)` instead.
    """
    assert PAE_FIXED_RUBRIC.task_id == "pae-fixed"
    assert tuple(d.name for d in PAE_FIXED_RUBRIC.dimensions) == AXES


# ---------------------------------------------------------------------------
# Prompt-accessibility characterization
# ---------------------------------------------------------------------------


def test_pae_prompt_gating_is_accessible_and_nonempty() -> None:
    """`PAE_PROMPT_GATING` is importable and non-empty.

    It is not used inside `_build_messages` (see pae_evaluator.py:436-475),
    but it must remain importable so downstream Wave-3 code can wire it
    as a post-eval judge (per the T4 limitations docstring).
    """
    assert isinstance(pae_prompts.PAE_PROMPT_GATING, str)
    assert len(pae_prompts.PAE_PROMPT_GATING) > 100, (
        "PAE_PROMPT_GATING must be a real prompt, not a stub"
    )


def test_pae_per_metric_prompts_are_accessible() -> None:
    """All 8 per-metric prompts referenced by `METRIC_TO_PROMPT` exist.

    Pins the cross-reference at pae_evaluator.py:142-151.
    """
    expected_attrs = (
        "PAE_PROMPT_I_EFF",
        "PAE_PROMPT_I_TONE",
        "PAE_PROMPT_I_INTENT",
        "PAE_PROMPT_I_QF",
        "PAE_PROMPT_I_PC",
        "PAE_PROMPT_I_PF",
        "PAE_PROMPT_I_EC",
        "PAE_PROMPT_I_DF",
    )
    for attr in expected_attrs:
        assert hasattr(pae_prompts, attr), f"Missing prompt attribute: {attr}"
        prompt = getattr(pae_prompts, attr)
        assert isinstance(prompt, str) and len(prompt) > 50, (
            f"{attr} must be a non-trivial prompt string"
        )


def test_axis_to_subprompts_mapping_covers_all_axes() -> None:
    """Every AXES name has a non-empty AXIS_TO_SUBPROMPTS entry.

    Pins the dispatch table at pae_evaluator.py:131-136 — if any axis
    loses its sub-prompts the `_build_messages` loop would silently emit
    an empty `prompt_blocks` list.
    """
    from adarubric_integration.pae_evaluator import AXIS_TO_SUBPROMPTS

    for axis in AXES:
        assert axis in AXIS_TO_SUBPROMPTS, f"Missing AXIS_TO_SUBPROMPTS[{axis!r}]"
        subs = AXIS_TO_SUBPROMPTS[axis]
        assert isinstance(subs, tuple) and len(subs) >= 1, (
            f"AXIS_TO_SUBPROMPTS[{axis!r}] must be a non-empty tuple"
        )


# ---------------------------------------------------------------------------
# Smoke-test: `_build_messages` runs end-to-end without raising
# ---------------------------------------------------------------------------


def test_build_messages_emits_one_user_message_per_axis() -> None:
    """The subclass's `_build_messages` returns one user message per axis.

    Pins the multi-turn conversation shape at pae_evaluator.py:446-475.
    The structure is: 1 top-level system reminder + (per axis) one
    per-axis system + one per-axis user. With 4 axes that gives
    1 + 4 + 4 = 9 messages.
    """
    from adarubric.core.models import Trajectory, TrajectoryStep

    ev = PAE4AxisTrajectoryEvaluator(client=_StubLLMClient())
    rubric = build_pae_fixed_rubric(task_id="wave2-test-task")
    trajectory = Trajectory(
        trajectory_id="wave2-test",
        task_id="wave2-test-task",
        steps=[
            TrajectoryStep(
                step_id=0,
                thought="",
                action="noop",
                action_input="",
                observation="",
            )
        ],
        final_answer=None,
    )

    messages = ev._build_messages(
        trajectory=trajectory,
        rubric=rubric,
        task_instruction="do the thing",
    )

    assert isinstance(messages, list)
    # 1 system reminder + 4 per-axis (system, user) pairs = 9 messages.
    assert len(messages) == 1 + 2 * len(AXES), (
        f"Expected {1 + 2 * len(AXES)} messages; got {len(messages)}"
    )
    # First message is the top-level system reminder.
    assert messages[0]["role"] == "system"
    # Every message has `role` and `content` keys with string values.
    for msg in messages:
        assert "role" in msg
        assert "content" in msg
        assert isinstance(msg["role"], str)
        assert isinstance(msg["content"], str)
    # User messages: count == number of axes.
    user_count = sum(1 for m in messages if m["role"] == "user")
    assert user_count == len(AXES)
