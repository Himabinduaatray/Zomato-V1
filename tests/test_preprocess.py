"""Phase 1 preprocess unit tests (no network)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.ingestion.preprocess import (
    REQUIRED_CANONICAL_COLUMNS,
    budget_band_for_cost,
    parse_cost,
    parse_rating,
    preprocess_dataframe,
    save_processed,
    split_cuisines,
)
from src.store.restaurant_store import RestaurantStore


def test_parse_rating_variants() -> None:
    assert parse_rating("4.1/5") == 4.1
    assert parse_rating("NEW") is None
    assert parse_rating("-") is None
    assert parse_rating(None) is None


def test_parse_cost_variants() -> None:
    assert parse_cost("800") == 800.0
    assert parse_cost("1,200") == 1200.0
    assert parse_cost("-") is None
    assert parse_cost("0") is None


def test_split_cuisines_separators() -> None:
    assert split_cuisines("Italian, Chinese") == ["Italian", "Chinese"]
    assert split_cuisines("North Indian / Chinese") == ["North Indian", "Chinese"]
    assert split_cuisines(None) == []


def test_budget_banding_ranges() -> None:
    assert budget_band_for_cost(300) == "low"
    assert budget_band_for_cost(500) == "low"
    assert budget_band_for_cost(750) == "medium"
    assert budget_band_for_cost(1000) == "medium"
    assert budget_band_for_cost(1500) == "high"
    assert budget_band_for_cost(None) is None


def _raw_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "url": "https://example.com/a",
                "address": "1 Main St, Bangalore",
                "name": "Alpha Kitchen",
                "online_order": "Yes",
                "book_table": "Yes",
                "rate": "4.2/5",
                "votes": 100,
                "phone": None,
                "location": "Indiranagar",
                "rest_type": "Casual Dining",
                "dish_liked": None,
                "cuisines": "Italian, Chinese",
                "approx_cost(for two people)": "800",
                "reviews_list": "ignored",
                "menu_item": "[]",
                "listed_in(type)": "Delivery",
                "listed_in(city)": "Indiranagar",
            },
            {
                "url": "https://example.com/b",
                "address": "2 Main St, Bangalore",
                "name": "Budget Bites",
                "online_order": "No",
                "book_table": "No",
                "rate": "NEW",
                "votes": 10,
                "phone": None,
                "location": "BTM",
                "rest_type": "Quick Bites",
                "dish_liked": None,
                "cuisines": "South Indian",
                "approx_cost(for two people)": "300",
                "reviews_list": "ignored",
                "menu_item": "[]",
                "listed_in(type)": "Dine-out",
                "listed_in(city)": "BTM",
            },
            {
                "url": "https://example.com/a-dup",
                "address": "1 Main St, Bangalore",
                "name": "Alpha Kitchen",
                "online_order": "Yes",
                "book_table": "Yes",
                "rate": "4.0/5",
                "votes": 5,
                "phone": None,
                "location": "Indiranagar",
                "rest_type": "Casual Dining",
                "dish_liked": None,
                "cuisines": "Italian, Chinese",
                "approx_cost(for two people)": "800",
                "reviews_list": "ignored",
                "menu_item": "[]",
                "listed_in(type)": "Delivery",
                "listed_in(city)": "Indiranagar",
            },
        ]
    )


def test_preprocess_produces_required_columns() -> None:
    out = preprocess_dataframe(_raw_frame())
    for col in REQUIRED_CANONICAL_COLUMNS:
        assert col in out.columns
    assert len(out) == 2  # duplicate id dropped
    alpha = out[out["name"] == "Alpha Kitchen"].iloc[0]
    assert alpha["budget_band"] == "medium"
    assert alpha["rating"] == 4.2
    assert alpha["city"] == "Bangalore"
    assert alpha["cuisines"] == ["Italian", "Chinese"]
    assert "book table" in alpha["attributes"]


def test_preprocess_missing_columns_raises() -> None:
    with pytest.raises(ValueError, match="missing expected columns"):
        preprocess_dataframe(pd.DataFrame([{"name": "x"}]))


def test_store_loads_processed_file_without_network(tmp_path) -> None:
    processed = preprocess_dataframe(_raw_frame())
    path = tmp_path / "restaurants.parquet"
    save_processed(processed, path)

    store = RestaurantStore()
    count = store.load(path)
    assert count == 2
    assert store.count() == 2
    sample = store.sample(1)
    assert sample[0]["id"] in store._by_id
    assert store.get_by_id("missing") is None
