"""Phase 3 prompt builder tests."""

from __future__ import annotations

import json
from pathlib import Path

from src.filtering.models import UserPreferences
from src.llm.prompt_builder import PromptBuilder, sanitize_additional_preferences

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prompt_messages.json"


def _fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_prompt_contains_preferences_and_all_candidate_ids() -> None:
    data = _fixture()
    prefs = UserPreferences(**data["preferences"])
    builder = PromptBuilder()
    messages = builder.build_messages(prefs, data["candidates"], limit=3)

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert "only recommend restaurants from the provided candidate list" in messages[0][
        "content"
    ].casefold()

    user = messages[1]["content"]
    payload = json.loads(user)
    assert payload["preferences"]["location"] == "Bangalore"
    assert payload["preferences"]["budget"] == "medium"
    assert payload["preferences"]["cuisine"] == "Italian"
    assert payload["preferences"]["additional_preferences"] == "family-friendly"
    assert payload["preferences"]["limit"] == 3

    ids = {c["id"] for c in data["candidates"]}
    assert set(payload["candidate_ids"]) == ids
    for rid in ids:
        assert rid in user
    # raw blob must never appear
    assert "\"raw\"" not in user


def test_sanitize_truncates_long_additional_preferences() -> None:
    long_text = "x" * 2000
    cleaned = sanitize_additional_preferences(long_text, max_chars=100)
    assert len(cleaned) == 100
