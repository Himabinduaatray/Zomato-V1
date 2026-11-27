"""Grounded prompt assembly for LLM ranking + explanation."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence

from src.config import get_settings
from src.filtering.models import UserPreferences

SYSTEM_PROMPT = """You are a restaurant recommendation assistant.
You MUST only recommend restaurants from the provided candidate list.
Never invent restaurants, IDs, names, ratings, or costs.
Hard filters (location, budget, cuisine, min rating) are already applied — do not
re-filter them away. Use additional soft preferences only as ranking signals.
Return STRICT JSON only (no markdown fences, no prose outside JSON) matching:
{
  "summary": "short overview of the set",
  "items": [
    {"id": "<candidate id>", "rank": 1, "explanation": "1-2 short sentences"}
  ]
}
Rules:
- Every items[].id MUST be one of the candidate ids.
- Rank from 1 (best) upward without gaps or duplicates.
- Return at most `limit` items.
- Keep each explanation under ~40 words and grounded in candidate fields + soft prefs.
- If soft prefs are empty, rank by overall fit using rating and candidate attributes.
"""


def sanitize_additional_preferences(
    text: str,
    max_chars: Optional[int] = None,
) -> str:
    """Truncate and lightly sanitize free-text soft preferences (INP-13/15)."""
    settings = get_settings()
    limit = max_chars if max_chars is not None else settings.max_additional_preferences_chars
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    # Strip control characters that can break prompts / logs.
    cleaned = "".join(ch for ch in cleaned if ch.isprintable())
    if len(cleaned) > limit:
        cleaned = cleaned[:limit].rstrip()
    return cleaned


def compact_candidate(row: Mapping[str, Any]) -> Dict[str, Any]:
    """Compact candidate fields for the prompt (no raw blob)."""
    cuisines = row.get("cuisines") or []
    if not isinstance(cuisines, list):
        cuisines = [str(cuisines)]
    attributes = row.get("attributes") or []
    if not isinstance(attributes, list):
        attributes = []

    payload: Dict[str, Any] = {
        "id": str(row.get("id") or ""),
        "name": str(row.get("name") or ""),
        "location": row.get("location"),
        "city": row.get("city"),
        "cuisines": [str(c) for c in cuisines][:8],
        "cost_for_two": row.get("cost_for_two"),
        "budget_band": row.get("budget_band"),
        "rating": row.get("rating"),
        "votes": row.get("votes"),
    }
    if attributes:
        payload["attributes"] = [str(a) for a in attributes][:6]
    return payload


class PromptBuilder:
    """Build chat messages: system role + preferences + candidates + schema."""

    def __init__(
        self,
        *,
        max_additional_preferences_chars: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self.max_additional_preferences_chars = (
            max_additional_preferences_chars
            if max_additional_preferences_chars is not None
            else settings.max_additional_preferences_chars
        )

    def build_messages(
        self,
        preferences: UserPreferences,
        candidates: Sequence[Mapping[str, Any]],
        *,
        limit: Optional[int] = None,
    ) -> List[Dict[str, str]]:
        result_limit = limit if limit is not None else preferences.limit or 5
        soft = sanitize_additional_preferences(
            preferences.additional_preferences,
            max_chars=self.max_additional_preferences_chars,
        )
        compact = [compact_candidate(row) for row in candidates]
        candidate_ids = [c["id"] for c in compact if c.get("id")]

        user_payload = {
            "preferences": {
                "location": preferences.location,
                "budget": preferences.budget,
                "cuisine": preferences.cuisine,
                "min_rating": preferences.min_rating,
                "additional_preferences": soft,
                "limit": result_limit,
            },
            "candidates": compact,
            "candidate_ids": candidate_ids,
            "instructions": (
                f"Rank up to {result_limit} restaurants from candidates only. "
                "Respond with JSON matching the schema in the system message."
            ),
        }

        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(user_payload, ensure_ascii=False, separators=(",", ":")),
            },
        ]

    def build_prompt_text(
        self,
        preferences: UserPreferences,
        candidates: Sequence[Mapping[str, Any]],
        *,
        limit: Optional[int] = None,
    ) -> str:
        """Flatten messages to a single string (useful for fixtures / debugging)."""
        messages = self.build_messages(preferences, candidates, limit=limit)
        parts = [f"[{m['role']}]\n{m['content']}" for m in messages]
        return "\n\n".join(parts)
