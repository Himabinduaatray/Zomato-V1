"""Groq LLM client via OpenAI-compatible Chat Completions API."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Protocol, Sequence

import httpx

from src.config import Settings, get_settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Raised when the LLM provider call fails after retries."""

    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMClient(Protocol):
    """Minimal protocol so tests can inject mocks."""

    def complete(self, messages: Sequence[Dict[str, str]]) -> str: ...


class GroqLLMClient:
    """HTTP client for Groq's OpenAI-compatible chat completions endpoint."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        *,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._owns_client = http_client is None
        timeout = httpx.Timeout(self.settings.llm_timeout_seconds)
        self._http = http_client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def __enter__(self) -> "GroqLLMClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @property
    def configured(self) -> bool:
        return bool(self.settings.resolved_llm_api_key)

    def complete(self, messages: Sequence[Dict[str, str]]) -> str:
        """Call chat/completions and return assistant text content."""
        if not self.configured:
            raise LLMError(
                "LLM is not configured. Set LLM_API_KEY or GROQ_API_KEY in .env."
            )

        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.resolved_llm_api_key}",
            "Content-Type": "application/json",
        }
        # Groq rejects temperature=0; keep a tiny epsilon floor.
        temperature = float(self.settings.llm_temperature)
        if temperature <= 0:
            temperature = 1e-8

        body: Dict[str, Any] = {
            "model": self.settings.llm_model,
            "messages": list(messages),
            "temperature": temperature,
            "max_tokens": self.settings.llm_max_tokens,
            # Encourage JSON without relying on provider-specific response_format.
            "stream": False,
        }

        attempts = max(0, int(self.settings.llm_max_retries)) + 1
        last_error: Optional[Exception] = None

        for attempt in range(1, attempts + 1):
            started = time.perf_counter()
            try:
                response = self._http.post(url, headers=headers, json=body)
                elapsed_ms = (time.perf_counter() - started) * 1000
                if response.status_code >= 400:
                    # Retry transient provider errors once (LLM-02).
                    retriable = response.status_code in {408, 429, 500, 502, 503, 504}
                    detail = _safe_error_detail(response)
                    logger.warning(
                        "LLM HTTP %s (attempt %s/%s, %.0fms): %s",
                        response.status_code,
                        attempt,
                        attempts,
                        elapsed_ms,
                        detail,
                    )
                    if retriable and attempt < attempts:
                        time.sleep(0.4 * attempt)
                        continue
                    raise LLMError(
                        f"LLM provider error ({response.status_code}): {detail}",
                        status_code=response.status_code,
                    )

                payload = response.json()
                content = _extract_content(payload)
                if not content.strip():
                    raise LLMError("LLM returned empty content")
                logger.info(
                    "LLM completion ok (attempt %s, %.0fms, model=%s)",
                    attempt,
                    elapsed_ms,
                    self.settings.llm_model,
                )
                return content
            except LLMError as exc:
                last_error = exc
                # Empty content / parse-ish failures: retry once if attempts remain.
                if attempt < attempts and (
                    "empty content" in str(exc).lower()
                    or (exc.status_code is not None and exc.status_code >= 500)
                ):
                    time.sleep(0.4 * attempt)
                    continue
                raise
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
                logger.warning(
                    "LLM transport error (attempt %s/%s): %s",
                    attempt,
                    attempts,
                    exc,
                )
                if attempt < attempts:
                    time.sleep(0.4 * attempt)
                    continue
                raise LLMError(f"LLM request failed: {exc}") from exc
            except ValueError as exc:
                # Invalid JSON body from provider.
                raise LLMError(f"LLM returned invalid JSON envelope: {exc}") from exc

        raise LLMError(f"LLM request failed after retries: {last_error}")


def _extract_content(payload: Dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    content = message.get("content")
    if content is None:
        return ""
    if isinstance(content, list):
        # Some providers return content parts.
        texts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                texts.append(str(part.get("text") or ""))
            elif isinstance(part, str):
                texts.append(part)
        return "".join(texts)
    return str(content)


def _safe_error_detail(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict) and err.get("message"):
                return str(err["message"])[:300]
            if data.get("message"):
                return str(data["message"])[:300]
        return str(data)[:300]
    except Exception:
        return (response.text or "")[:300]
