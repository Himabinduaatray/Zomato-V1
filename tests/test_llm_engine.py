"""Phase 3 recommendation engine tests (mocked LLM, no network)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import pytest

from src.config import Settings
from src.filtering.models import UserPreferences
from src.llm.client import LLMError
from src.llm.engine import RecommendationEngine, filter_only_ranking
from src.llm.prompt_builder import PromptBuilder

FIXTURE = Path(__file__).parent / "fixtures" / "sample_prompt_messages.json"


def _candidates() -> List[dict]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return data["candidates"]


def _prefs(**overrides: object) -> UserPreferences:
    base = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
        "additional_preferences": "family-friendly",
        "limit": 3,
    }
    base.update(overrides)
    return UserPreferences(**base)  # type: ignore[arg-type]


class FakeLLM:
    def __init__(self, content: str = "", *, error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls = 0
        self.last_messages: List[Dict[str, str]] = []

    def complete(self, messages):
        self.calls += 1
        self.last_messages = list(messages)
        if self.error is not None:
            raise self.error
        return self.content


def test_engine_ranks_and_joins_metadata() -> None:
    fake = FakeLLM(
        json.dumps(
            {
                "summary": "Family-friendly Italian picks.",
                "items": [
                    {
                        "id": "r_g",
                        "rank": 1,
                        "explanation": "Marked family-friendly with solid rating.",
                    },
                    {
                        "id": "r_a",
                        "rank": 2,
                        "explanation": "High rating and casual dining vibe.",
                    },
                ],
            }
        )
    )
    engine = RecommendationEngine(client=fake, prompt_builder=PromptBuilder())
    result = engine.recommend(_prefs(), _candidates(), limit=3)

    assert result.source == "llm"
    assert result.summary.startswith("Family-friendly")
    assert [r.id for r in result.recommendations] == ["r_g", "r_a", "r_b"]
    # Backfill fills remaining limit from candidates (LLM-11).
    top = result.recommendations[0]
    assert top.name == "Gamma Trattoria"
    assert top.cuisine == ["Italian", "Pizza"]
    assert top.rating == 4.2
    assert top.estimated_cost == 950.0
    assert top.budget_band == "medium"
    assert "family-friendly" in top.explanation
    assert fake.calls == 1


def test_engine_drops_hallucinated_ids() -> None:
    fake = FakeLLM(
        json.dumps(
            {
                "summary": "ok",
                "items": [
                    {"id": "not_real", "rank": 1, "explanation": "nope"},
                    {"id": "r_a", "rank": 2, "explanation": "real"},
                ],
            }
        )
    )
    engine = RecommendationEngine(client=fake)
    result = engine.recommend(_prefs(limit=2), _candidates(), limit=2)
    assert "not_real" in result.dropped_invalid_ids
    assert result.recommendations[0].id == "r_a"
    assert all(r.id in {"r_a", "r_b", "r_g"} for r in result.recommendations)


def test_engine_fallback_when_llm_unavailable() -> None:
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_ALLOW_FILTER_FALLBACK=True,
        LLM_MAX_RETRIES=0,
    )
    fake = FakeLLM(error=LLMError("provider down", status_code=503))
    engine = RecommendationEngine(client=fake, settings=settings)
    result = engine.recommend(_prefs(), _candidates(), limit=2)

    assert result.source == "filter_fallback"
    assert len(result.recommendations) == 2
    assert result.recommendations[0].id == "r_a"  # highest rating in fixture order
    assert "filter-only" in result.recommendations[0].explanation.casefold()


def test_engine_raises_when_fallback_disabled() -> None:
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_ALLOW_FILTER_FALLBACK=False,
        LLM_MAX_RETRIES=0,
    )
    fake = FakeLLM(error=LLMError("boom"))
    engine = RecommendationEngine(client=fake, settings=settings)
    with pytest.raises(LLMError):
        engine.recommend(_prefs(), _candidates(), limit=2)


def test_filter_only_ranking_direct() -> None:
    result = filter_only_ranking(_prefs(), _candidates(), limit=1)
    assert result.source == "filter_fallback"
    assert len(result.recommendations) == 1
    assert result.recommendations[0].name == "Alpha Italian"


def test_engine_handles_malformed_json_without_crash() -> None:
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_ALLOW_FILTER_FALLBACK=True,
        LLM_MAX_RETRIES=0,
    )
    fake = FakeLLM("totally not json {{{")
    engine = RecommendationEngine(client=fake, settings=settings)
    result = engine.recommend(_prefs(), _candidates(), limit=2)
    assert result.source == "filter_fallback"
    assert len(result.recommendations) == 2
