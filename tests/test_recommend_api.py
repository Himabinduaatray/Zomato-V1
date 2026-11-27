"""Phase 4 POST /recommend tests (mocked LLM, no network)."""

from __future__ import annotations

import json
from typing import Dict, List

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.deps import get_engine, get_store
from src.config import Settings
from src.ingestion.preprocess import save_processed
from src.llm import LLMError, RecommendationEngine
from src.main import app
from src.store.restaurant_store import RestaurantStore


def _rows() -> list:
    return [
        {
            "id": "r_a",
            "name": "Alpha Italian",
            "location": "Indiranagar",
            "city": "Bangalore",
            "cuisines": ["Italian", "Cafe"],
            "cost_for_two": 800.0,
            "budget_band": "medium",
            "rating": 4.5,
            "votes": 200,
            "attributes": ["Casual Dining"],
            "raw": {},
        },
        {
            "id": "r_b",
            "name": "Beta Italian",
            "location": "Indiranagar",
            "city": "Bangalore",
            "cuisines": ["Italian"],
            "cost_for_two": 700.0,
            "budget_band": "medium",
            "rating": 4.0,
            "votes": 50,
            "attributes": [],
            "raw": {},
        },
        {
            "id": "r_c",
            "name": "Cheap Dosa",
            "location": "BTM",
            "city": "Bangalore",
            "cuisines": ["South Indian"],
            "cost_for_two": 200.0,
            "budget_band": "low",
            "rating": 3.8,
            "votes": 20,
            "attributes": [],
            "raw": {},
        },
    ]


class FakeLLM:
    def __init__(self, content: str = "", *, error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls = 0

    def complete(self, messages):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.content


@pytest.fixture
def loaded_store(tmp_path) -> RestaurantStore:
    path = tmp_path / "restaurants.parquet"
    save_processed(pd.DataFrame(_rows()), path)
    store = RestaurantStore()
    store.load(path)
    return store


@pytest.fixture
def client(loaded_store: RestaurantStore):
    fake = FakeLLM(
        json.dumps(
            {
                "summary": "Great medium-budget Italian picks in Bangalore.",
                "items": [
                    {
                        "id": "r_a",
                        "rank": 1,
                        "explanation": "Highest rating and casual dining vibe.",
                    },
                    {
                        "id": "r_b",
                        "rank": 2,
                        "explanation": "Solid value Italian option.",
                    },
                ],
            }
        )
    )
    settings = Settings(LLM_API_KEY="test-key", LLM_ALLOW_FILTER_FALLBACK=True)
    engine = RecommendationEngine(client=fake, settings=settings)

    app.dependency_overrides[get_store] = lambda: loaded_store
    app.dependency_overrides[get_engine] = lambda: engine
    with TestClient(app) as test_client:
        yield test_client, fake
    app.dependency_overrides.clear()


def _payload(**overrides) -> dict:
    body = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
        "additional_preferences": "family-friendly",
        "limit": 5,
    }
    body.update(overrides)
    return body


def test_recommend_happy_path(client) -> None:
    test_client, fake = client
    response = test_client.post("/recommend", json=_payload())
    assert response.status_code == 200
    body = response.json()
    assert "Italian" in body["summary"] or "italian" in body["summary"].casefold()
    assert len(body["recommendations"]) >= 1
    top = body["recommendations"][0]
    assert top["id"] == "r_a"
    assert top["name"] == "Alpha Italian"
    assert top["cuisine"] == ["Italian", "Cafe"]
    assert top["rating"] == 4.5
    assert top["estimated_cost"] == 800.0
    assert top["explanation"]
    assert body["meta"]["source"] == "llm"
    assert body["meta"]["candidates_considered"] >= 1
    assert "location" in body["meta"]["filters_applied"]
    assert body["meta"]["preference_hash"]
    assert body["meta"]["latency_ms"] >= 0
    assert fake.calls == 1


def test_recommend_empty_filter_no_llm_call(client) -> None:
    test_client, fake = client
    response = test_client.post(
        "/recommend",
        json=_payload(location="Mumbai", cuisine="Italian"),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["recommendations"] == []
    assert body["meta"]["source"] == "empty"
    assert body["meta"]["candidates_considered"] == 0
    assert len(body["hints"]) >= 1
    assert fake.calls == 0


def test_recommend_store_unavailable() -> None:
    empty = RestaurantStore()
    app.dependency_overrides[get_store] = lambda: empty
    app.dependency_overrides[get_engine] = lambda: RecommendationEngine(
        client=FakeLLM("{}")
    )
    try:
        with TestClient(app) as test_client:
            response = test_client.post("/recommend", json=_payload())
        assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_recommend_validation_error(client) -> None:
    test_client, _ = client
    response = test_client.post(
        "/recommend",
        json={"location": "Bangalore", "budget": "not-a-band", "cuisine": "Italian"},
    )
    assert response.status_code == 422


def test_recommend_llm_fallback(loaded_store: RestaurantStore) -> None:
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_ALLOW_FILTER_FALLBACK=True,
        LLM_MAX_RETRIES=0,
    )
    engine = RecommendationEngine(
        client=FakeLLM(error=LLMError("down", status_code=503)),
        settings=settings,
    )
    app.dependency_overrides[get_store] = lambda: loaded_store
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        with TestClient(app) as test_client:
            response = test_client.post("/recommend", json=_payload(limit=2))
        assert response.status_code == 200
        body = response.json()
        assert body["meta"]["source"] == "filter_fallback"
        assert len(body["recommendations"]) == 2
        assert body["recommendations"][0]["id"] == "r_a"
    finally:
        app.dependency_overrides.clear()


def test_recommend_llm_failure_without_fallback(loaded_store: RestaurantStore) -> None:
    settings = Settings(
        LLM_API_KEY="test-key",
        LLM_ALLOW_FILTER_FALLBACK=False,
        LLM_MAX_RETRIES=0,
    )
    engine = RecommendationEngine(
        client=FakeLLM(error=LLMError("boom", status_code=500)),
        settings=settings,
    )
    app.dependency_overrides[get_store] = lambda: loaded_store
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        with TestClient(app) as test_client:
            response = test_client.post("/recommend", json=_payload())
        assert response.status_code == 502
        assert "Recommendation engine failed" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_health_includes_llm_model(client) -> None:
    test_client, _ = client
    response = test_client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert "llm_model" in body["components"]
    assert body["components"]["processed_data_loaded"] is True
