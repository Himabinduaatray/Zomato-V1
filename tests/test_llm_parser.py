"""Phase 3 LLM JSON parse + grounding tests."""

from __future__ import annotations

import pytest

from src.llm.parser import (
    LLMParseError,
    extract_json_object,
    parse_and_validate,
    parse_llm_payload,
)


def test_parse_valid_payload() -> None:
    text = """
    {
      "summary": "Best Italian picks",
      "items": [
        {"id": "r_a", "rank": 1, "explanation": "Great rating and family vibe."},
        {"id": "r_b", "rank": 2, "explanation": "Solid value."}
      ]
    }
    """
    payload = parse_llm_payload(text)
    assert payload.summary.startswith("Best Italian")
    assert [i.id for i in payload.items] == ["r_a", "r_b"]


def test_parse_strips_markdown_fences() -> None:
    text = """Here you go:
```json
{"summary": "ok", "items": [{"id": "r_a", "rank": 1, "explanation": "nice"}]}
```
"""
    data = extract_json_object(text)
    assert data["summary"] == "ok"
    payload = parse_llm_payload(text)
    assert payload.items[0].id == "r_a"


def test_parse_rejects_invalid_json() -> None:
    with pytest.raises(LLMParseError):
        parse_llm_payload("not json at all")


def test_id_validation_strips_unknown_and_dedupes() -> None:
    text = """
    {
      "summary": "mixed",
      "items": [
        {"id": "r_a", "rank": 2, "explanation": "second"},
        {"id": "hallucinated", "rank": 1, "explanation": "fake"},
        {"id": "r_a", "rank": 3, "explanation": "dup"},
        {"id": "r_b", "rank": 4, "explanation": "ok"}
      ]
    }
    """
    payload, dropped, repaired = parse_and_validate(
        text,
        ["r_a", "r_b"],
        limit=5,
    )
    assert dropped == ["hallucinated"]
    assert repaired is True
    assert [i.id for i in payload.items] == ["r_a", "r_b"]
    assert [i.rank for i in payload.items] == [1, 2]


def test_limit_truncates_items() -> None:
    text = """
    {
      "summary": "many",
      "items": [
        {"id": "r_a", "rank": 1, "explanation": "a"},
        {"id": "r_b", "rank": 2, "explanation": "b"},
        {"id": "r_c", "rank": 3, "explanation": "c"}
      ]
    }
    """
    payload, _, repaired = parse_and_validate(
        text,
        ["r_a", "r_b", "r_c"],
        limit=2,
    )
    assert [i.id for i in payload.items] == ["r_a", "r_b"]
    assert repaired is True
