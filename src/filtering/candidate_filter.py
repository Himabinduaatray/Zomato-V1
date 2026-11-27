"""Deterministic hard-constraint candidate retrieval."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.config import get_settings
from src.filtering.models import UserPreferences
from src.store.restaurant_store import RestaurantStore

LOCATION_ALIASES = {
    "bengaluru": "bangalore",
    "bangalore": "bangalore",
    "blr": "bangalore",
}


def _norm(value: Optional[str]) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def _is_null_number(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(isinstance(value, float) and math.isnan(value))
    except TypeError:
        return False


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if _is_null_number(value):
        return True
    if isinstance(value, str) and _norm(value) in {"", "nan", "none", "null"}:
        return True
    return False


def normalize_location_key(value: str) -> str:
    key = _norm(value)
    return LOCATION_ALIASES.get(key, key)


def location_matches(preference: str, restaurant: Dict[str, Any]) -> bool:
    """Match city or locality with aliases; avoid loose substring false positives."""
    raw = (preference or "").strip()
    if not raw:
        return False

    # Support Stitch-style "City — Locality" / "City - Locality" inputs.
    candidates = [raw]
    for sep in ("—", "–", " - ", "-"):
        if sep in raw:
            parts = [p.strip() for p in raw.split(sep) if p.strip()]
            candidates.extend(parts)
            break

    city = normalize_location_key(str(restaurant.get("city") or ""))
    locality = normalize_location_key(str(restaurant.get("location") or ""))

    for candidate in candidates:
        pref = normalize_location_key(candidate)
        if not pref:
            continue
        if pref in {city, locality}:
            return True
        if pref == "bangalore" and city == "bangalore":
            return True

    return False


def cuisine_matches(preferred: Sequence[str], restaurant_cuisines: Any) -> bool:
    """OR overlap: any preferred cuisine matches any restaurant cuisine tag."""
    tags = restaurant_cuisines or []
    if not isinstance(tags, list):
        return False
    normalized_tags = [_norm(tag) for tag in tags if _norm(tag)]
    if not normalized_tags:
        return False

    for pref in preferred:
        pref_n = _norm(pref)
        if not pref_n:
            continue
        for tag in normalized_tags:
            if pref_n == tag:
                return True
            # Whole-word containment: "indian" in "north indian", not "goa" in "pagoda"
            if re.search(rf"(?:^|\s){re.escape(pref_n)}(?:\s|$)", tag):
                return True
    return False


def public_candidate(row: Dict[str, Any]) -> Dict[str, Any]:
    """Compact candidate payload (drops bulky raw blob)."""
    return {
        "id": row.get("id"),
        "name": row.get("name"),
        "location": row.get("location"),
        "city": row.get("city"),
        "cuisines": row.get("cuisines") or [],
        "cost_for_two": row.get("cost_for_two"),
        "budget_band": row.get("budget_band"),
        "rating": row.get("rating"),
        "votes": row.get("votes"),
        "attributes": row.get("attributes") or [],
    }


@dataclass
class FilterResult:
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    filters_applied: List[str] = field(default_factory=list)
    stage_counts: Dict[str, int] = field(default_factory=dict)
    total_matched: int = 0
    capped_to: int = 0
    hints: List[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return self.total_matched == 0


def _sort_key(row: Dict[str, Any]) -> Tuple[float, float, str, str]:
    rating = row.get("rating")
    votes = row.get("votes")
    rating_v = float(rating) if not _is_null_number(rating) else -1.0
    votes_v = float(votes) if not _is_null_number(votes) else -1.0
    name = str(row.get("name") or "")
    rid = str(row.get("id") or "")
    # Desc rating/votes via negation; asc name/id for stability.
    return (-rating_v, -votes_v, name.casefold(), rid)


def _build_hints(
    preferences: UserPreferences,
    stage_counts: Dict[str, int],
) -> List[str]:
    """Suggest relaxing the first hard filter that reduced the set to zero."""
    if stage_counts.get("location", 0) == 0:
        return [
            f"No restaurants found for location '{preferences.location}'. "
            "Try a Bangalore locality (e.g. Indiranagar) or 'Bangalore'."
        ]
    if stage_counts.get("min_rating", 0) == 0:
        return [
            f"No restaurants meet min_rating={preferences.min_rating}. "
            "Try lowering the minimum rating."
        ]
    if stage_counts.get("budget", 0) == 0:
        return [
            f"No restaurants in budget '{preferences.budget}' after prior filters. "
            "Try relaxing budget (low → medium → high)."
        ]
    if stage_counts.get("cuisine", 0) == 0:
        return [
            f"No restaurants match cuisine '{preferences.cuisine}' after prior filters. "
            "Try a broader cuisine (e.g. North Indian, Chinese, Cafe)."
        ]
    return [
        "No restaurants matched all preferences. Try relaxing cuisine, budget, "
        "or minimum rating."
    ]


def filter_candidates(
    store: RestaurantStore,
    preferences: UserPreferences,
    candidate_cap: Optional[int] = None,
) -> FilterResult:
    """
    Apply hard filters in order:
    1) location  2) min_rating  3) budget  4) cuisine
    Then sort and cap deterministically.
    """
    if not store.is_loaded:
        raise RuntimeError("RestaurantStore is not loaded")

    settings = get_settings()
    cap = candidate_cap if candidate_cap is not None else settings.candidate_cap
    if cap < 1:
        raise ValueError("candidate_cap must be >= 1")

    rows: List[Dict[str, Any]] = store.all_records()
    filters_applied = ["location", "min_rating", "budget", "cuisine"]
    stage_counts: Dict[str, int] = {}

    # 1. Location
    rows = [r for r in rows if location_matches(preferences.location, r)]
    stage_counts["location"] = len(rows)

    # 2. Minimum rating (inclusive). Null ratings excluded when threshold > 0.
    if preferences.min_rating > 0:
        filtered = []
        for r in rows:
            rating = r.get("rating")
            if _is_null_number(rating):
                continue
            if float(rating) >= preferences.min_rating:
                filtered.append(r)
        rows = filtered
    stage_counts["min_rating"] = len(rows)

    # 3. Budget band. Null/unknown budget_band excluded (FLT-07).
    rows = [
        r
        for r in rows
        if not _is_missing(r.get("budget_band"))
        and _norm(str(r.get("budget_band"))) == preferences.budget
    ]
    stage_counts["budget"] = len(rows)

    # 4. Cuisine overlap
    preferred_cuisines = preferences.cuisine_list()
    rows = [r for r in rows if cuisine_matches(preferred_cuisines, r.get("cuisines"))]
    stage_counts["cuisine"] = len(rows)

    total_matched = len(rows)
    if total_matched == 0:
        return FilterResult(
            candidates=[],
            filters_applied=filters_applied,
            stage_counts=stage_counts,
            total_matched=0,
            capped_to=cap,
            hints=_build_hints(preferences, stage_counts),
        )

    # Deterministic ordering before cap (rating ↓, votes ↓, name ↑, id ↑).
    rows_sorted = sorted(rows, key=_sort_key)
    capped = rows_sorted[:cap]

    return FilterResult(
        candidates=[public_candidate(r) for r in capped],
        filters_applied=filters_applied,
        stage_counts=stage_counts,
        total_matched=total_matched,
        capped_to=cap,
        hints=[],
    )
