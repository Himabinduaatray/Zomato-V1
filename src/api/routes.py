"""HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.deps import get_engine, get_store
from src.api.orchestrator import run_recommend
from src.api.schemas import (
    CandidateFilterRequest,
    CandidateFilterResponse,
    RecommendRequest,
    RecommendResponse,
)
from src.config import get_settings
from src.filtering import filter_candidates
from src.llm import LLMError, RecommendationEngine
from src.store.restaurant_store import RestaurantStore

router = APIRouter()


def _store_unavailable() -> HTTPException:
    return HTTPException(
        status_code=503,
        detail=(
            "Restaurant store is not loaded. Run "
            "`python -m src.ingestion.load_dataset` then restart the app."
        ),
    )


@router.get("/health")
def health(store: RestaurantStore = Depends(get_store)) -> dict:
    """Report process liveness and configuration readiness."""
    settings = get_settings()
    issues = list(settings.configuration_issues())
    if settings.processed_data_exists and not store.is_loaded:
        issues.append(
            "Processed dataset exists but RestaurantStore is not loaded."
        )

    return {
        "status": "ok" if not issues else "degraded",
        "version": "0.1.0",
        "components": {
            "llm_configured": settings.llm_configured,
            "llm_model": settings.llm_model,
            "llm_base_url": settings.llm_base_url,
            "processed_data_loaded": store.is_loaded,
            "processed_data_exists": settings.processed_data_exists,
            "restaurant_count": store.count() if store.is_loaded else 0,
        },
        "issues": issues,
    }


@router.get("/restaurants/stats")
def restaurant_stats(
    sample_size: int = Query(default=3, ge=0, le=20),
    store: RestaurantStore = Depends(get_store),
) -> dict:
    """Return store count and sample records (Phase 1 verification)."""
    if not store.is_loaded:
        raise _store_unavailable()
    return {
        "count": store.count(),
        "source_path": str(store.source_path),
        "sample": store.sample(sample_size),
    }


@router.post("/candidates", response_model=CandidateFilterResponse)
def candidates(
    body: CandidateFilterRequest,
    store: RestaurantStore = Depends(get_store),
) -> CandidateFilterResponse:
    """Filter restaurants by hard preferences (Phase 2 — no LLM)."""
    if not store.is_loaded:
        raise _store_unavailable()

    settings = get_settings()
    result = filter_candidates(store, body)

    return CandidateFilterResponse(
        candidates=result.candidates,
        total_matched=result.total_matched,
        returned=len(result.candidates),
        result_limit=body.limit or settings.default_result_limit,
        filters_applied=result.filters_applied,
        stage_counts=result.stage_counts,
        hints=result.hints,
        meta={
            "candidate_cap": settings.candidate_cap,
            "additional_preferences": body.additional_preferences,
        },
    )


@router.post("/recommend", response_model=RecommendResponse)
def recommend(
    body: RecommendRequest,
    store: RestaurantStore = Depends(get_store),
    engine: RecommendationEngine = Depends(get_engine),
) -> RecommendResponse:
    """
    End-to-end recommendations: hard filters → Groq rank/explain → joined response.
    """
    if not store.is_loaded:
        raise _store_unavailable()

    try:
        return run_recommend(store, body, engine=engine)
    except LLMError as exc:
        # Fallback disabled or hard LLM failure after candidates found.
        status = 502
        if exc.status_code == 401 or exc.status_code == 403:
            status = 503
        raise HTTPException(
            status_code=status,
            detail=f"Recommendation engine failed: {exc}",
        ) from exc
