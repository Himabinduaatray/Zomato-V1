"""Phase 2 candidate filter tests (no network / no LLM)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.filtering.candidate_filter import (
    cuisine_matches,
    filter_candidates,
    location_matches,
)
from src.filtering.models import UserPreferences
from src.ingestion.preprocess import save_processed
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
            "attributes": ["Quick Bites", "quick service"],
            "raw": {},
        },
        {
            "id": "r_d",
            "name": "Null Budget Place",
            "location": "Indiranagar",
            "city": "Bangalore",
            "cuisines": ["Italian"],
            "cost_for_two": None,
            "budget_band": None,
            "rating": 4.8,
            "votes": 10,
            "attributes": [],
            "raw": {},
        },
        {
            "id": "r_e",
            "name": "North Spice",
            "location": "Koramangala",
            "city": "Bangalore",
            "cuisines": ["North Indian", "Chinese"],
            "cost_for_two": 900.0,
            "budget_band": "medium",
            "rating": 4.2,
            "votes": 80,
            "attributes": [],
            "raw": {},
        },
        {
            "id": "r_f",
            "name": "Goa Gateway",
            "location": "Whitefield",
            "city": "Bangalore",
            "cuisines": ["Goan", "Seafood"],
            "cost_for_two": 1100.0,
            "budget_band": "high",
            "rating": 4.1,
            "votes": 40,
            "attributes": [],
            "raw": {},
        },
    ]


@pytest.fixture
def store(tmp_path) -> RestaurantStore:
    path = tmp_path / "restaurants.parquet"
    save_processed(pd.DataFrame(_rows()), path)
    s = RestaurantStore()
    s.load(path)
    return s


def test_location_matches_city_alias_and_locality() -> None:
    row = {"city": "Bangalore", "location": "Indiranagar"}
    assert location_matches("Bangalore", row)
    assert location_matches("bengaluru", row)
    assert location_matches("Indiranagar", row)
    assert location_matches(" INDIRANAGAR ", row)
    assert not location_matches("Mumbai", row)


def test_cuisine_matches_case_and_word_boundary() -> None:
    assert cuisine_matches(["italian"], ["Italian", "Cafe"])
    assert cuisine_matches(["Indian"], ["North Indian"])
    assert not cuisine_matches(["goa"], ["Pagoda Cafe"])
    assert cuisine_matches(["Goan"], ["Goan", "Seafood"])


def test_filter_hard_constraints(store: RestaurantStore) -> None:
    prefs = UserPreferences(
        location="Indiranagar",
        budget="medium",
        cuisine="Italian",
        min_rating=4.0,
        limit=5,
    )
    result = filter_candidates(store, prefs, candidate_cap=30)
    ids = {c["id"] for c in result.candidates}
    assert ids == {"r_a", "r_b"}
    assert "r_d" not in ids  # null budget excluded
    assert result.hints == []
    assert result.candidates[0]["id"] == "r_a"  # higher rating first


def test_min_rating_inclusive_boundary(store: RestaurantStore) -> None:
    prefs = UserPreferences(
        location="Indiranagar",
        budget="medium",
        cuisine="Italian",
        min_rating=4.0,
        limit=5,
    )
    result = filter_candidates(store, prefs)
    assert any(c["id"] == "r_b" and c["rating"] == 4.0 for c in result.candidates)


def test_empty_result_hints(store: RestaurantStore) -> None:
    prefs = UserPreferences(
        location="Indiranagar",
        budget="low",
        cuisine="Italian",
        min_rating=4.0,
        limit=5,
    )
    result = filter_candidates(store, prefs)
    assert result.candidates == []
    assert result.total_matched == 0
    assert result.hints
    assert any("budget" in h.lower() for h in result.hints)


def test_candidate_cap(store: RestaurantStore) -> None:
    prefs = UserPreferences(
        location="Bangalore",
        budget="medium",
        cuisine="Italian",
        min_rating=0,
        limit=5,
    )
    result = filter_candidates(store, prefs, candidate_cap=1)
    assert len(result.candidates) == 1
    assert result.total_matched >= 1
    assert result.capped_to == 1


def test_unknown_location_hint(store: RestaurantStore) -> None:
    prefs = UserPreferences(
        location="Atlantis",
        budget="medium",
        cuisine="Italian",
        min_rating=4.0,
        limit=5,
    )
    result = filter_candidates(store, prefs)
    assert result.is_empty
    assert any("location" in h.lower() for h in result.hints)


def test_invalid_budget_rejected() -> None:
    with pytest.raises(Exception):
        UserPreferences(
            location="Bangalore",
            budget="pricey-ish",
            cuisine="Italian",
            min_rating=4.0,
        )


def test_candidates_api_endpoint(store: RestaurantStore) -> None:
    from fastapi.testclient import TestClient

    from src.api.deps import get_store
    from src.main import app

    app.dependency_overrides[get_store] = lambda: store
    try:
        with TestClient(app) as client:
            response = client.post(
                "/candidates",
                json={
                    "location": "Indiranagar",
                    "budget": "medium",
                    "cuisine": "Italian",
                    "min_rating": 4.0,
                    "limit": 5,
                },
            )
        assert response.status_code == 200
        body = response.json()
        assert body["returned"] == len(body["candidates"])
        assert body["returned"] <= 30
        assert {c["id"] for c in body["candidates"]} == {"r_a", "r_b"}
    finally:
        app.dependency_overrides.clear()
