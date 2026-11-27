"""LLM recommendation engine: prompt → complete → parse → join → fallback."""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence

from src.config import Settings, get_settings
from src.filtering.candidate_filter import public_candidate
from src.filtering.models import UserPreferences
from src.llm.client import GroqLLMClient, LLMClient, LLMError
from src.llm.models import RankedRecommendation, RecommendationResult
from src.llm.parser import LLMParseError, parse_and_validate
from src.llm.prompt_builder import PromptBuilder

logger = logging.getLogger(__name__)


def _is_null_number(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(isinstance(value, float) and math.isnan(value))
    except TypeError:
        return False


def _as_optional_float(value: Any) -> Optional[float]:
    if _is_null_number(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def join_recommendation(
    rank: int,
    restaurant_id: str,
    explanation: str,
    candidate_by_id: Mapping[str, Mapping[str, Any]],
) -> Optional[RankedRecommendation]:
    """Join LLM id + explanation with store/candidate metadata (LLM-07)."""
    row = candidate_by_id.get(restaurant_id)
    if row is None:
        return None
    cuisines = row.get("cuisines") or []
    if not isinstance(cuisines, list):
        cuisines = [str(cuisines)]
    return RankedRecommendation(
        rank=rank,
        id=str(row.get("id") or restaurant_id),
        name=str(row.get("name") or ""),
        cuisine=[str(c) for c in cuisines],
        rating=_as_optional_float(row.get("rating")),
        estimated_cost=_as_optional_float(row.get("cost_for_two")),
        budget_band=(
            None if row.get("budget_band") is None else str(row.get("budget_band"))
        ),
        location=None if row.get("location") is None else str(row.get("location")),
        explanation=explanation,
    )


def filter_only_ranking(
    preferences: UserPreferences,
    candidates: Sequence[Mapping[str, Any]],
    *,
    limit: Optional[int] = None,
) -> RecommendationResult:
    """
    Deterministic fallback when LLM is unavailable or output is unusable.
    Candidates are assumed already sorted (rating ↓, votes ↓).
    """
    result_limit = limit if limit is not None else preferences.limit or 5
    result_limit = max(1, result_limit)
    by_id = {str(c.get("id")): c for c in candidates if c.get("id") is not None}

    soft = (preferences.additional_preferences or "").strip()
    recommendations: List[RankedRecommendation] = []
    for idx, row in enumerate(candidates[:result_limit], start=1):
        rid = str(row.get("id") or "")
        if not rid:
            continue
        rating = row.get("rating")
        rating_txt = (
            f"rating {float(rating):.1f}"
            if not _is_null_number(rating)
            else "available match"
        )
        explanation = (
            f"Selected via filter-only ranking ({rating_txt}"
            f", {preferences.budget} budget"
            f", matches {preferences.cuisine})."
        )
        if soft:
            explanation += " Soft preferences skipped because the LLM was unavailable."
        joined = join_recommendation(idx, rid, explanation, by_id)
        if joined is not None:
            recommendations.append(joined)

    summary = (
        f"Top {len(recommendations)} {preferences.cuisine} options in "
        f"{preferences.location} for a {preferences.budget} budget "
        f"(filter-only ranking)."
    )
    return RecommendationResult(
        summary=summary,
        recommendations=recommendations,
        source="filter_fallback",
        candidates_considered=len(candidates),
        parse_repaired=False,
        dropped_invalid_ids=[],
        meta={"fallback_reason": "llm_unavailable_or_failed"},
    )


class RecommendationEngine:
    """
    Phase 3 engine: grounded prompt + Groq LLM + validate + join.
    Falls back to filter-only ranking when configured.
    """

    def __init__(
        self,
        *,
        client: Optional[LLMClient] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.client: LLMClient = client or GroqLLMClient(self.settings)

    def recommend(
        self,
        preferences: UserPreferences,
        candidates: Sequence[Mapping[str, Any]],
        *,
        limit: Optional[int] = None,
    ) -> RecommendationResult:
        """
        Rank and explain candidates. Never invents restaurants outside `candidates`.
        """
        compact = [public_candidate(dict(c)) for c in candidates]
        result_limit = limit if limit is not None else preferences.limit or 5
        result_limit = max(1, min(result_limit, self.settings.max_result_limit))

        if not compact:
            return RecommendationResult(
                summary="No candidates available to recommend.",
                recommendations=[],
                source="llm",
                candidates_considered=0,
                meta={"empty_candidates": True},
            )

        by_id = {str(c["id"]): c for c in compact if c.get("id") is not None}
        candidate_ids = list(by_id.keys())
        messages = self.prompt_builder.build_messages(
            preferences,
            compact,
            limit=result_limit,
        )

        # Missing key → optional filter-only fallback (LLM-01).
        if isinstance(self.client, GroqLLMClient) and not self.client.configured:
            logger.warning("LLM not configured; using filter-only fallback")
            if self.settings.llm_allow_filter_fallback:
                result = filter_only_ranking(
                    preferences, compact, limit=result_limit
                )
                result.meta["fallback_reason"] = "llm_not_configured"
                return result
            raise LLMError(
                "LLM is not configured. Set LLM_API_KEY or GROQ_API_KEY in .env."
            )

        raw_text: Optional[str] = None
        last_error: Optional[Exception] = None
        attempts = max(0, int(self.settings.llm_max_retries)) + 1

        for attempt in range(1, attempts + 1):
            try:
                raw_text = self.client.complete(messages)
                payload, dropped, repaired = parse_and_validate(
                    raw_text,
                    candidate_ids,
                    limit=result_limit,
                )
                if not payload.items:
                    raise LLMParseError("LLM returned no valid grounded items")

                recommendations: List[RankedRecommendation] = []
                for item in payload.items:
                    joined = join_recommendation(
                        item.rank,
                        item.id,
                        item.explanation,
                        by_id,
                    )
                    if joined is None:
                        dropped.append(item.id)
                        repaired = True
                        continue
                    recommendations.append(joined)

                if not recommendations:
                    raise LLMParseError("No recommendations after join")

                # Backfill if model returned fewer than limit but candidates remain (LLM-11).
                if len(recommendations) < result_limit:
                    used = {r.id for r in recommendations}
                    for row in compact:
                        if len(recommendations) >= result_limit:
                            break
                        rid = str(row.get("id") or "")
                        if not rid or rid in used:
                            continue
                        rating = row.get("rating")
                        rating_txt = (
                            f"rating {float(rating):.1f}"
                            if not _is_null_number(rating)
                            else "strong hard-filter match"
                        )
                        explanation = (
                            f"Backfilled after LLM ranking ({rating_txt})."
                        )
                        joined = join_recommendation(
                            len(recommendations) + 1,
                            rid,
                            explanation,
                            by_id,
                        )
                        if joined is not None:
                            recommendations.append(joined)
                            repaired = True

                # Re-number ranks after possible join drops / backfill.
                for idx, rec in enumerate(recommendations, start=1):
                    rec.rank = idx

                summary = payload.summary or (
                    f"Top picks for {preferences.cuisine} in {preferences.location}."
                )
                return RecommendationResult(
                    summary=summary,
                    recommendations=recommendations,
                    source="llm",
                    candidates_considered=len(compact),
                    parse_repaired=repaired,
                    dropped_invalid_ids=dropped,
                    meta={
                        "model": self.settings.llm_model,
                        "attempt": attempt,
                    },
                )
            except (LLMError, LLMParseError) as exc:
                last_error = exc
                logger.warning(
                    "LLM engine attempt %s/%s failed: %s",
                    attempt,
                    attempts,
                    exc,
                )
                continue

        logger.error("LLM engine failed after retries: %s", last_error)
        if self.settings.llm_allow_filter_fallback:
            result = filter_only_ranking(preferences, compact, limit=result_limit)
            result.meta["fallback_reason"] = f"{type(last_error).__name__}: {last_error}"
            return result
        if isinstance(last_error, LLMError):
            raise last_error
        raise LLMError(f"LLM recommendation failed: {last_error}") from last_error
