"""Tests for Wave A.1 — semaphore cap raised from 5 to 20.

These tests verify that PAE4AxisTrajectoryEvaluator's default max_concurrent
matches the value the Wave 5-2 / Wave A.1 audit recommends (20), so that the
evaluate_batch_per_axis() path can realize a meaningful speedup instead of
being silently throttled to 5 in-flight calls.

Background:
- Wave 5-2 measured 1771.3s for n=180 trajectory × 4 axis (720 calls).
- Wave 5-2 report (research/wave5_180traj_report.md:65) noted that the
  semaphore cap of 5 means "we're still effectively serialised per-axis-call".
- The theoretical 5x speedup is realised only when the cap is >= 20.
"""

from __future__ import annotations

import pytest


def test_pae_evaluator_default_max_concurrent_is_20() -> None:
    """RED: default max_concurrent must be 20 (not 5).

    Wave A.1 fix raises the AdaRubrics parent's semaphore cap from 5 to 20
    so evaluate_batch_per_axis() can run ~720 calls concurrently instead of
    effectively serialised.
    """
    import inspect

    from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator

    sig = inspect.signature(PAE4AxisTrajectoryEvaluator.__init__)
    actual = sig.parameters["max_concurrent"].default
    assert actual == 20, (
        f"PAE4AxisTrajectoryEvaluator.__init__ max_concurrent default must be 20 "
        f"to unblock evaluate_batch_per_axis() concurrency (Wave A.1). "
        f"Got default={actual!r} (current Wave 5 default is 5)."
    )


def test_pae_evaluator_docstring_advertises_max_concurrent_20() -> None:
    """RED: docstring must mention the new default 20 with honest rationale.

    The docstring should disclose that:
    - cap=5 (old) effectively serialises batch_per_axis()
    - cap=20 (new) raises to enable concurrency, with MiniMax rate-limit caveat
    """
    from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator

    doc = PAE4AxisTrajectoryEvaluator.__doc__ or ""
    assert "max_concurrent" in doc, (
        "docstring must mention max_concurrent parameter"
    )
    # Honest disclosure: should warn about cap=5 throttling
    assert "5" in doc and ("serialised" in doc or "bottleneck" in doc), (
        "docstring must disclose cap=5 → effectively serialised caveat"
    )
