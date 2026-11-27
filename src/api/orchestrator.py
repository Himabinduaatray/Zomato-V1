"""Recommendation request orchestration (Phase 4)."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from typing import Optional

from src.api.schemas import RecommendMeta, RecommendRequest, RecommendResponse
from src.config import get_settings
from src.filtering import filter_candidates
from src.llm import LLMError, RecommendationEngine
from src.store.restaurant_store import RestaurantStore

logger = logging.getLogger(__name__)


def preference_hash(request: RecommendRequest) -> str:
    """Stable short hash of preferences for logs (no secrets / raw free text dump)."""
    payload = request.model_dump(mode="json")
    # Soft text can be long; keep hash input bounded for log hygiene.
    soft = str(payload.get("additional_preferences") or "")
    payload["additional_preferences"] = soft[:120]
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def run_recommend(
    store: RestaurantStore,
    request: RecommendRequest,
    engine: Optional[RecommendationEngine] = None,
) -> RecommendResponse:
    """
    Full pipeline: validate (already done by schema) → filter → LLM → parse → join.

    Empty hard-filter results return 200-shaped empty payload with hints (no LLM call).
    """
    settings = get_settings()
    pref_hash = preference_hash(request)
    started = time.perf_counter()
    engine = engine or RecommendationEngine()

    filter_result = filter_candidates(store, request)
    elapsed_filter_ms = (time.perf_counter() - started) * 1000

    logger.info(
        "recommend filter pref_hash=%s matched=%s capped=%s filters=%s %.0fms",
        pref_hash,
        filter_result.total_matched,
        len(filter_result.candidates),
        filter_result.filters_applied,
        elapsed_filter_ms,
    )

    if filter_result.is_empty:
        latency_ms = (time.perf_counter() - started) * 1000
        summary = "No restaurants matched your preferences. Try relaxing filters."
        return RecommendResponse(
            summary=summary,
            recommendations=[],
            hints=filter_result.hints,
            meta=RecommendMeta(
                candidates_considered=0,
                filters_applied=filter_result.filters_applied,
                total_matched=0,
                source="empty",
                preference_hash=pref_hash,
                latency_ms=round(latency_ms, 2),
                stage_counts=filter_result.stage_counts,
            ),
        )

    try:
        result = engine.recommend(
            request,
            filter_result.candidates,
            limit=request.limit,
        )
    except LLMError as exc:
        latency_ms = (time.perf_counter() - started) * 1000
        logger.error(
            "recommend LLM failure pref_hash=%s candidates=%s %.0fms: %s",
            pref_hash,
            len(filter_result.candidates),
            latency_ms,
            exc,
        )
        raise

    latency_ms = (time.perf_counter() - started) * 1000
    if result.parse_repaired or result.dropped_invalid_ids:
        logger.warning(
            "recommend parse repaired pref_hash=%s dropped=%s repaired=%s",
            pref_hash,
            result.dropped_invalid_ids[:10],
            result.parse_repaired,
        )

    logger.info(
        "recommend ok pref_hash=%s source=%s returned=%s candidates=%s %.0fms",
        pref_hash,
        result.source,
        len(result.recommendations),
        result.candidates_considered,
        latency_ms,
    )

    return RecommendResponse(
        summary=result.summary,
        recommendations=result.recommendations,
        hints=[],
        meta=RecommendMeta(
            candidates_considered=result.candidates_considered,
            filters_applied=filter_result.filters_applied,
            total_matched=filter_result.total_matched,
            source=result.source,
            preference_hash=pref_hash,
            latency_ms=round(latency_ms, 2),
            parse_repaired=result.parse_repaired,
            stage_counts=filter_result.stage_counts,
            model=settings.llm_model if result.source == "llm" else None,
            dropped_invalid_ids=result.dropped_invalid_ids,
        ),
    )
