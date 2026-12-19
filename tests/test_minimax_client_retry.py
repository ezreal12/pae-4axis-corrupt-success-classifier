"""Tests for MiniMaxLLMClient retry behavior.

We mock `requests.post` to verify that:
1. Transient HTTP errors (429, 5xx) trigger retries
2. Non-transient HTTP errors (4xx except 429) do NOT retry — surfaced immediately
3. Network errors (ConnectionError, Timeout) trigger retries
4. After max_retries, a RuntimeError is raised
5. Successful responses return the content from `choices[0].message.content`
6. call_count and token_total are tracked correctly

These tests run WITHOUT any real network calls.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


class FakeResponse:
    """Minimal stand-in for `requests.Response`."""

    def __init__(self, status_code: int, json_body: dict | None = None, text: str = ""):
        self.status_code = status_code
        self._json = json_body or {}
        self.text = text
        self.response = self  # for exc.response

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            from requests import HTTPError
            raise HTTPError(response=self)


def _make_client(max_retries: int = 1):
    from adapters.minimax_llm_client import MiniMaxLLMClient
    return MiniMaxLLMClient(api_key="test-key", max_retries=max_retries)


def test_success_returns_content_on_first_try() -> None:
    client = _make_client()
    import json as _json
    _content = _json.dumps({"axes": {}})
    ok_response = FakeResponse(
        200,
        json_body={
            "choices": [{"message": {"content": _content}}],
            "usage": {"total_tokens": 42},
        },
    )
    with patch("adapters.minimax_llm_client.requests.post", return_value=ok_response) as mock_post:
        content = client._post_with_retry({"x": 1}, {"h": "v"})

    assert content == '{"axes": {}}'
    assert mock_post.call_count == 1
    assert client.call_count == 1
    assert client.token_total == 42


def test_transient_http_error_triggers_retry() -> None:
    client = _make_client(max_retries=1)
    # First attempt: 503; second attempt: 200
    responses = [
        FakeResponse(503, text="service unavailable"),
        FakeResponse(
            200,
            json_body={
                "choices": [{"message": {"content": "{}"}}],
                "usage": {"total_tokens": 10},
            },
        ),
    ]
    with patch("adapters.minimax_llm_client.requests.post", side_effect=responses) as mock_post:
        with patch("adapters.minimax_llm_client.time.sleep"):  # skip actual sleep
            content = client._post_with_retry({"x": 1}, {"h": "v"})

    assert content == "{}"
    assert mock_post.call_count == 2
    assert client.call_count == 2


def test_non_transient_http_error_does_not_retry() -> None:
    client = _make_client(max_retries=3)
    # 400 Bad Request — should NOT retry
    bad_response = FakeResponse(400, text="bad input")
    with patch("adapters.minimax_llm_client.requests.post", return_value=bad_response) as mock_post:
        with pytest.raises(RuntimeError) as exc_info:
            client._post_with_retry({"x": 1}, {"h": "v"})

    assert "HTTP error 400" in str(exc_info.value)
    assert mock_post.call_count == 1, "non-transient error should not retry"


def test_network_error_triggers_retry() -> None:
    import requests as _requests
    client = _make_client(max_retries=1)
    # First: ConnectionError; Second: 200 OK
    ok_response = FakeResponse(
        200,
        json_body={
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"total_tokens": 1},
        },
    )
    with patch(
        "adapters.minimax_llm_client.requests.post",
        side_effect=[_requests.ConnectionError("network down"), ok_response],
    ) as mock_post:
        with patch("adapters.minimax_llm_client.time.sleep"):
            content = client._post_with_retry({"x": 1}, {"h": "v"})

    assert content == "ok"
    assert mock_post.call_count == 2


def test_max_retries_exhausted_raises_runtime_error() -> None:
    client = _make_client(max_retries=2)
    # All 3 attempts (initial + 2 retries) fail with 503
    responses = [FakeResponse(503, text="fail")] * 3
    with patch("adapters.minimax_llm_client.requests.post", side_effect=responses) as mock_post:
        with patch("adapters.minimax_llm_client.time.sleep"):
            with pytest.raises(RuntimeError) as exc_info:
                client._post_with_retry({"x": 1}, {"h": "v"})

    assert "failed after 3 attempts" in str(exc_info.value)
    assert mock_post.call_count == 3


def test_call_count_increments_on_each_attempt() -> None:
    client = _make_client(max_retries=2)
    responses = [FakeResponse(503, text="fail")] * 3
    with patch("adapters.minimax_llm_client.requests.post", side_effect=responses):
        with patch("adapters.minimax_llm_client.time.sleep"):
            with pytest.raises(RuntimeError):
                client._post_with_retry({"x": 1}, {"h": "v"})

    # call_count tracks every attempt (initial + retries)
    assert client.call_count == 3


def test_429_is_treated_as_transient() -> None:
    """429 (rate limit) must be retried."""
    client = _make_client(max_retries=1)
    responses = [
        FakeResponse(429, text="rate limited"),
        FakeResponse(
            200,
            json_body={
                "choices": [{"message": {"content": "ok"}}],
                "usage": {"total_tokens": 1},
            },
        ),
    ]
    with patch("adapters.minimax_llm_client.requests.post", side_effect=responses) as mock_post:
        with patch("adapters.minimax_llm_client.time.sleep"):
            content = client._post_with_retry({"x": 1}, {"h": "v"})

    assert content == "ok"
    assert mock_post.call_count == 2
