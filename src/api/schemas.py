"""API request/response schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from src.filtering.models import UserPreferences
from src.llm.models import RankedRecommendation


class CandidateFilterRequest(UserPreferences):
    """POST /candidates body — same fields as user preferences."""


class CandidateFilterResponse(BaseModel):
    candidates: List[Dict[str, Any]] = Field(default_factory=list)
    total_matched: int
    returned: int
    result_limit: int = Field(
        description="Intended final recommendation count (used in later LLM phase)"
    )
    filters_applied: List[str]
    stage_counts: Dict[str, int]
    hints: List[str] = Field(default_factory=list)
    meta: Optional[Dict[str, Any]] = None


class RecommendRequest(UserPreferences):
    """POST /recommend body — architecture §6.1."""


class RecommendMeta(BaseModel):
    candidates_considered: int = 0
    filters_applied: List[str] = Field(default_factory=list)
    total_matched: int = 0
    source: Literal["llm", "filter_fallback", "empty"] = "llm"
    preference_hash: str = ""
    latency_ms: float = 0.0
    parse_repaired: bool = False
    stage_counts: Dict[str, int] = Field(default_factory=dict)
    model: Optional[str] = None
    dropped_invalid_ids: List[str] = Field(default_factory=list)


class RecommendResponse(BaseModel):
    """POST /recommend response — architecture §6.2."""

    summary: str = ""
    recommendations: List[RankedRecommendation] = Field(default_factory=list)
    hints: List[str] = Field(
        default_factory=list,
        description="Relaxation suggestions when no candidates match",
    )
    meta: RecommendMeta
