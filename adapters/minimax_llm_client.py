"""MiniMax/M3 LLMClient — real backend for the AdaRubrics PAE 4-axis judge.

#PN|W5-T1 (Wave 5) — real judge client;
raises on failure.

Contract (verified at ``adarubric/llm/base.py:18-39``)
----------------------------------------------------
- Implements :class:`adarubric.llm.base.LLMClient` (the abstract base).
- ``generate_structured`` is **async**, takes ``messages`` (multi-turn
  ``list[dict[str,str]]``), ``response_model`` (Pydantic class), and
  keyword-only ``temperature`` + ``max_tokens``. Returns an instance of
  ``response_model`` populated from the LLM's JSON output.
- ``generate_text`` is required by the ABC but not used by
  ``PAE4AxisTrajectoryEvaluator`` — implemented as a thin wrapper that
  returns ``response.choices[0].message.content``.

MiniMax / M3 specifics (verified by task-ref, 2026-09-19)
------------------------------------------------------------
- Endpoint: ``POST https://api.minimax.io/v1/chat/completions``
- Auth: ``Authorization: Bearer $MINIMAX_API_KEY``
- Model ID (verbatim): ``MiniMax-M3``
- Body MUST include ``thinking: {"type": "disabled"}`` — without it M3
  returns ``finish_reason: "length"`` with empty content.
- ``max_completion_tokens`` is the token budget field (NOT
  ``max_tokens``).

Retry policy
------------
- 1 retry on transient failures (HTTP 429, 5xx, ``requests`` network
  errors). Exponential backoff: 1s, 2s. Hard cap: 2 attempts.
- Parse/validation errors are NOT retried — they indicate prompt or
  schema problems, not transient outages.
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)


# MiniMax API constants — verified 2026-09-19.
MINIMAX_BASE_URL = "https://api.minimax.io/v1/chat/completions"
MINIMAX_MODEL = "MiniMax-M3"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_COMPLETION_TOKENS = 1024
REQUEST_TIMEOUT_SECONDS = 60


# Transient HTTP status codes worth one retry.
_TRANSIENT_STATUS_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})


class MiniMaxLLMClient:
    """Real :class:`adarubric.llm.base.LLMClient` backed by MiniMax/M3.

    Parameters
    ----------
    api_key:
        Bearer token. Defaults to ``$MINIMAX_API_KEY`` env var.
    base_url:
        Override endpoint (used for tests / proxies).
    model:
        Override model id (used for tests).
    max_retries:
        Number of retries on transient failures (default 1).
    timeout_seconds:
        Per-request HTTP timeout.

    Attributes
    ----------
    call_count:
        Incremented once per HTTP attempt (successful or failed).
    token_total:
        Cumulative ``usage.total_tokens`` across successful calls.
    last_response:
        Most recent :class:`requests.Response` (for debugging).
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = MINIMAX_BASE_URL,
        model: str = MINIMAX_MODEL,
        max_retries: int = 1,
        timeout_seconds: int = REQUEST_TIMEOUT_SECONDS,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("MINIMAX_API_KEY")
        if not self.api_key:
            raise RuntimeError(
                "MINIMAX_API_KEY env var not set and no api_key argument provided"
            )
        self.base_url = base_url
        self.model = model
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        # Observability — surfaces in integration scripts.
        self.call_count: int = 0
        self.token_total: int = 0
        self.last_response: requests.Response | None = None

    # ------------------------------------------------------------------
    # LLMClient ABC — async interface
    # ------------------------------------------------------------------

    async def generate_structured(
        self,
        messages: list[dict[str, str]],
        response_model: Any,
        *,
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_COMPLETION_TOKENS,
        response_schema: Any | None = None,  # legacy alias kept for callers using the old kwarg
    ) -> Any:
        """Call MiniMax/M3 and parse the reply into ``response_model``.

        Accepts ``response_schema`` as a backward-compat alias for
        ``response_model`` — the AdaRubrics ABC uses ``response_model``
        (verified at ``adarubric/llm/base.py:25``), but the W5-T1 design
        doc referenced ``response_schema``. If both are supplied,
        ``response_model`` wins.
        """
        target_model = response_model if response_model is not None else response_schema
        if target_model is None:
            raise TypeError(
                "generate_structured requires either response_model or "
                "response_schema keyword argument"
            )

        body = {
            "model": self.model,
            "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
            "max_completion_tokens": int(max_tokens),
            "temperature": float(temperature),
            "thinking": {"type": "disabled"},  # CRITICAL for M3 — empty content without it
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        content = self._post_with_retry(body, headers)

        return self._parse_into_model(content, target_model)

    async def generate_text(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_COMPLETION_TOKENS,
    ) -> str:
        """Plain-text variant — required by the LLMClient ABC."""
        body = {
            "model": self.model,
            "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
            "max_completion_tokens": int(max_tokens),
            "temperature": float(temperature),
            "thinking": {"type": "disabled"},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        return self._post_with_retry(body, headers)

    async def close(self) -> None:  # noqa: D401
        """No-op — MiniMax client holds no persistent resources."""
        return None

    # ------------------------------------------------------------------
    # HTTP layer — sync, with retry-on-transient
    # ------------------------------------------------------------------

    def _post_with_retry(self, body: dict[str, Any], headers: dict[str, str]) -> str:
        """POST the request body, retry once on transient errors, return content.

        Returns the raw ``choices[0].message.content`` string. JSON parsing
        happens in :meth:`_parse_into_model`.
        """
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                self.call_count += 1
                resp = requests.post(
                    self.base_url,
                    headers=headers,
                    json=body,
                    timeout=self.timeout_seconds,
                )
                self.last_response = resp

                if resp.status_code in _TRANSIENT_STATUS_CODES:
                    raise _TransientHTTPError(
                        f"HTTP {resp.status_code} (transient): {resp.text[:300]}"
                    )
                resp.raise_for_status()
            except (requests.ConnectionError, requests.Timeout) as exc:
                # Network errors are transient — retryable.
                last_exc = exc
                logger.warning(
                    "MiniMax attempt %d/%d network error: %s",
                    attempt + 1,
                    self.max_retries + 1,
                    exc,
                )
            except _TransientHTTPError as exc:
                last_exc = exc
                logger.warning(
                    "MiniMax attempt %d/%d transient HTTP: %s",
                    attempt + 1,
                    self.max_retries + 1,
                    exc,
                )
            except requests.HTTPError as exc:
                # Non-transient HTTP error — surface immediately, no retry.
                body_text = self.last_response.text if self.last_response is not None else ""
                raise RuntimeError(
                    f"MiniMax HTTP error {exc.response.status_code if exc.response is not None else '?'}: "
                    f"{body_text[:500]}"
                ) from exc
            else:
                # Success path.
                data = resp.json()
                usage = data.get("usage") or {}
                self.token_total += int(usage.get("total_tokens") or 0)
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                )
                if not isinstance(content, str):
                    raise RuntimeError(
                        f"MiniMax returned non-string content: {type(content).__name__}"
                    )
                return content

            # Backoff before retrying — exponential.
            if attempt < self.max_retries:
                backoff_seconds = 1.0 * (2 ** attempt)
                logger.info("MiniMax: sleeping %.1fs before retry", backoff_seconds)
                time.sleep(backoff_seconds)

        raise RuntimeError(
            f"MiniMax call failed after {self.max_retries + 1} attempts: {last_exc}"
        )

    # ------------------------------------------------------------------
    # JSON parsing → Pydantic model
    # ------------------------------------------------------------------

    def _parse_into_model(self, content: str, response_model: Any) -> Any:
        """Parse MiniMax JSON content into ``response_model`` Pydantic class.

        Tries:
        1. Direct ``json.loads``.
        2. Strip Markdown triple-backtick json fences.
        #QM|        3. Extract first ``{...}`` block, raise on parse failure.

        Returns an instance of ``response_model``. Pydantic's own validation
        handles missing fields / wrong types (with clear error messages).
        """
        if not content or not content.strip():
            raise RuntimeError(
                "MiniMax returned empty content. Likely cause: missing "
                "'thinking: {type: disabled}' in the request body — M3 "
                "otherwise returns finish_reason='length' with no text."
            )

        text = content.strip()

        # Attempt 1: raw parse.
        parsed = _try_json_loads(text)
        # Attempt 2: strip code fences.
        if parsed is None:
            parsed = _try_json_loads(_strip_markdown_fence(text))
        # Attempt 3: extract first {...} block.
        if parsed is None:
            parsed = _try_json_loads(_extract_first_json_object(text))

        if parsed is None:
            # Parse failure — surface as RuntimeError per project principle
            # (no fallback default; if the LLM cannot emit parseable JSON,
            # callers see the failure and can decide to retry or escalate).
            logger.warning(
                "MiniMax returned unparseable JSON (len=%d). Snippet: %r",
                len(text),
                text[:300],
            )
            raise RuntimeError(
                f"MiniMax returned unparseable response (len={len(text)}): {text[:300]!r}"
            )

        # Pydantic validation. Will raise if shape is wrong — that's the
        # correct behavior; the caller sees the error.
        try:
            return response_model.model_validate(parsed)
        except Exception as exc:
            logger.warning(
                "MiniMax JSON failed %s validation: %s. Payload[:600]=%r",
                getattr(response_model, "__name__", response_model),
                exc,
                parsed if isinstance(parsed, dict) else str(parsed)[:600],
            )
            raise RuntimeError(
                f"MiniMax response did not match {getattr(response_model, '__name__', response_model)}: {exc}"
            ) from exc


# ---------------------------------------------------------------------------
# Helpers (module-private)
# ---------------------------------------------------------------------------


class _TransientHTTPError(Exception):
    """Marker exception for transient HTTP failures worth retrying."""


def _try_json_loads(text: str) -> Any:
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return None


def _strip_markdown_fence(text: str) -> str:
    """Strip leading triple-backtick json fences and trailing triple-backticks."""
    lowered = text.lower()
    if lowered.startswith("```json"):
        text = text[len("```json"):]
    elif lowered.startswith("```"):
        text = text[len("```"):]
    if text.rstrip().endswith("```"):
        # Find the last ``` and cut everything from there.
        idx = text.rstrip().rfind("```")
        text = text[:idx]
    return text.strip()


def _extract_first_json_object(text: str) -> str:
    """Pull the first balanced ``{...}`` block from ``text``.

    #ZP|    Handles nested braces. Used when the LLM prefixes the JSON with
    JSON with prose like "Here is the evaluation: {...}".
    """
    start = text.find("{")
    if start == -1:
        return text
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return text[start:]


__all__ = ["MiniMaxLLMClient", "MINIMAX_BASE_URL", "MINIMAX_MODEL"]