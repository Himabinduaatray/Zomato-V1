"""Pydantic models for LLM output and recommendation results."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class LLMRecommendationItem(BaseModel):
    """Single ranked item as returned by the model (IDs only)."""

    id: str = Field(..., min_length=1)
    rank: int = Field(..., ge=1)
    explanation: str = Field(default="")

    @field_validator("id", "explanation", mode="before")
    @classmethod
    def _coerce_str(cls, value: object) -> object:
        if value is None:
            return ""
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, str):
            return value.strip()
        return value


class LLMRecommendationPayload(BaseModel):
    """Structured JSON contract expected from the LLM."""

    summary: str = Field(default="")
    items: List[LLMRecommendationItem] = Field(default_factory=list)

    @field_validator("summary", mode="before")
    @classmethod
    def _coerce_summary(cls, value: object) -> object:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return str(value)


class RankedRecommendation(BaseModel):
    """Joined recommendation ready for API / UI consumption."""

    rank: int
    id: str
    name: str
    cuisine: List[str] = Field(default_factory=list)
    rating: Optional[float] = None
    estimated_cost: Optional[float] = None
    budget_band: Optional[str] = None
    location: Optional[str] = None
    explanation: str = ""


class RecommendationResult(BaseModel):
    """Phase 3 engine output (before full API envelope)."""

    summary: str = ""
    recommendations: List[RankedRecommendation] = Field(default_factory=list)
    source: Literal["llm", "filter_fallback"] = "llm"
    candidates_considered: int = 0
    parse_repaired: bool = False
    dropped_invalid_ids: List[str] = Field(default_factory=list)
    meta: Dict[str, Any] = Field(default_factory=dict)
