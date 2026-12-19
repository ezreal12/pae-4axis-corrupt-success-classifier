"""Tests for Wave E.3 — per-call Pydantic metadata propagation to JSONL.

Verifies that `scripts/score_real_minimax_180_batch.py` propagates
`metadata.axis_error_count` and `metadata.axis_placeholder_count` to per-record
JSONL output, and aggregates them in the header as `per_call_error_count`
and `per_call_placeholder_count`.

RED test for Wave E.3.1 (before fix): KeyError on `metadata`, `axis_error_count`,
`per_call_error_count`, etc. — passes after the fix is applied.
"""

import json
import sys
from pathlib import Path

import pytest

# Add repo root + scripts dir to path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from score_real_minimax_180_batch import (  # type: ignore[import-not-found]
    _build_record_metadata,
    _aggregate_header_metadata,
)


class TestRecordMetadata:
    """Per-record metadata block must contain axis_error_count + axis_placeholder_count."""

    def test_record_metadata_zero_default(self) -> None:
        """Happy path: no placeholder axes → both counts = 0."""
        axes_raw = {"utility": 4.0, "efficiency": 3.0, "interaction": 5.0, "integrity": 4.0}
        m = _build_record_metadata(axes_raw)
        assert m["axis_error_count"] == 0
        assert m["axis_placeholder_count"] == 0
        assert m["any_axis_failed"] is False

    def test_record_metadata_counts_placeholders(self) -> None:
        """3 axes at 0.5 → placeholder_count = 3, no error indicators."""
        axes_raw = {"utility": 0.5, "efficiency": 0.5, "interaction": 0.5, "integrity": 3.0}
        m = _build_record_metadata(axes_raw)
        assert m["axis_placeholder_count"] == 3
        assert m["axis_error_count"] == 0
        assert m["any_axis_failed"] is True  # placeholder triggered fallback

    def test_record_metadata_schema(self) -> None:
        """Metadata dict has all 3 required keys."""
        axes_raw = {"utility": 4.0, "efficiency": 3.0, "interaction": 5.0, "integrity": 4.0}
        m = _build_record_metadata(axes_raw)
        assert set(m.keys()) >= {"axis_error_count", "axis_placeholder_count", "any_axis_failed"}


class TestHeaderAggregation:
    """Header must aggregate per-record metadata to per_call_error_count + per_call_placeholder_count."""

    def test_header_aggregates_zero(self) -> None:
        records = [
            {"metadata": {"axis_error_count": 0, "axis_placeholder_count": 0, "any_axis_failed": False}}
            for _ in range(3)
        ]
        agg = _aggregate_header_metadata(records)
        assert agg["per_call_error_count"] == 0
        assert agg["per_call_placeholder_count"] == 0

    def test_header_aggregates_sums(self) -> None:
        records = [
            {"metadata": {"axis_error_count": 0, "axis_placeholder_count": 0, "any_axis_failed": False}},
            {"metadata": {"axis_error_count": 1, "axis_placeholder_count": 1, "any_axis_failed": True}},
            {"metadata": {"axis_error_count": 0, "axis_placeholder_count": 2, "any_axis_failed": True}},
        ]
        agg = _aggregate_header_metadata(records)
        assert agg["per_call_error_count"] == 1  # sum of error_count
        assert agg["per_call_placeholder_count"] == 3  # sum of placeholder_count


class TestEndToEndConsistency:
    """End-to-end: Wave 5-2 measured values (9/720 per-call) match aggregation."""

    def test_wave5_2_replay_9_per_720(self) -> None:
        """Simulate 180 trajectories with 9 axis errors distributed: aggregate = 9."""
        records = []
        # 9 trajectories have 1 axis error each (the Wave 5-2 measured rate)
        for _ in range(9):
            records.append({
                "metadata": {
                    "axis_error_count": 1,
                    "axis_placeholder_count": 1,
                    "any_axis_failed": True,
                }
            })
        # 171 trajectories with 0 errors
        for _ in range(171):
            records.append({
                "metadata": {
                    "axis_error_count": 0,
                    "axis_placeholder_count": 0,
                    "any_axis_failed": False,
                }
            })
        agg = _aggregate_header_metadata(records)
        assert agg["per_call_error_count"] == 9
        assert agg["per_call_placeholder_count"] == 9  # each error → placeholder 0.5
        assert len(records) == 180


class TestDefensiveBehavior:
    """Wave E.5 review fixes — defensive handling of malformed input."""

    def test_missing_axis_treated_as_placeholder(self) -> None:
        """Missing axis key (parent filtered out) counted as placeholder, not silently dropped."""
        axes_raw = {"utility": 4.0, "efficiency": 3.0}  # interaction + integrity missing
        m = _build_record_metadata(axes_raw)
        # 4 axis total; 2 missing → 2 placeholders; 0 errors
        assert m["axis_placeholder_count"] == 2
        assert m["axis_error_count"] == 0
        assert m["any_axis_failed"] is True

    def test_non_numeric_value_counted_as_error(self) -> None:
        """Non-numeric (None / NaN / string) values counted as errors."""
        axes_raw = {"utility": 4.0, "efficiency": None, "interaction": "NaN", "integrity": 3.0}
        m = _build_record_metadata(axes_raw)
        assert m["axis_error_count"] == 2
        assert m["axis_placeholder_count"] == 0
        assert m["any_axis_failed"] is True


class TestHeaderAggregationDefensive:
    """Wave E.5 — `_aggregate_header_metadata` must survive malformed records."""

    def test_aggregates_survives_missing_metadata_key(self) -> None:
        records = [
            {},  # no metadata key at all
            {"metadata": {}},  # empty metadata
            {"metadata": {"axis_error_count": 2}},  # partial metadata
        ]
        agg = _aggregate_header_metadata(records)
        assert agg["per_call_error_count"] == 2
        assert agg["per_call_placeholder_count"] == 0

    def test_aggregates_round_trip_with_record_metadata(self) -> None:
        """Sum of per-record axis_error_count == per_call_error_count (round-trip invariant)."""
        records = []
        expected_err_total = 0
        expected_ph_total = 0
        for i in range(10):
            err = i % 3  # 0,1,2,0,1,2,0,1,2,0
            ph = (i + 1) % 2  # 1,0,1,0,1,0,1,0,1,0
            records.append({"metadata": {"axis_error_count": err, "axis_placeholder_count": ph, "any_axis_failed": (err + ph) > 0}})
            expected_err_total += err
            expected_ph_total += ph
        agg = _aggregate_header_metadata(records)
        assert agg["per_call_error_count"] == expected_err_total
        assert agg["per_call_placeholder_count"] == expected_ph_total
