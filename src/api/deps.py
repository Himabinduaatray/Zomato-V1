"""FastAPI dependencies (overridable in tests)."""

from __future__ import annotations

from src.llm import RecommendationEngine
from src.store import RestaurantStore, restaurant_store


def get_store() -> RestaurantStore:
    return restaurant_store


def get_engine() -> RecommendationEngine:
    return RecommendationEngine()
