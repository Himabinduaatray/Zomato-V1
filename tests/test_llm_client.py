"""Groq LLM client tests with mocked HTTP (no network)."""

from __future__ import annotations

import json

import httpx
import pytest

from src.config import Settings
from src.llm.client import GroqLLMClient, LLMError


def test_groq_client_complete_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        assert request.headers["Authorization"] == "Bearer test-key"
        body = json.loads(request.content.decode())
        assert body["model"] == "openai/gpt-oss-20b"
        assert body["messages"][0]["role"] == "user"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": '{"summary":"ok","items":[]}'}}
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport)
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_BASE_URL="https://api.groq.com/openai/v1",
        LLM_MODEL="openai/gpt-oss-20b",
        LLM_MAX_RETRIES=0,
    )
    client = GroqLLMClient(settings=settings, http_client=http)
    text = client.complete([{"role": "user", "content": "hi"}])
    assert "summary" in text


def test_groq_client_retries_then_fails() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503, json={"error": {"message": "busy"}})

    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport)
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_BASE_URL="https://api.groq.com/openai/v1",
        LLM_MAX_RETRIES=1,
    )
    client = GroqLLMClient(settings=settings, http_client=http)
    with pytest.raises(LLMError) as exc:
        client.complete([{"role": "user", "content": "hi"}])
    assert calls["n"] == 2
    assert exc.value.status_code == 503


def test_groq_client_requires_api_key() -> None:
    settings = Settings(LLM_API_KEY="", GROQ_API_KEY="")
    client = GroqLLMClient(settings=settings, http_client=httpx.Client())
    with pytest.raises(LLMError, match="not configured"):
        client.complete([{"role": "user", "content": "hi"}])
