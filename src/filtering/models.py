"""User preference models for candidate filtering."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from src.config import get_settings

VALID_BUDGETS = frozenset({"low", "medium", "high"})


class UserPreferences(BaseModel):
    """Hard + soft preferences used by the filter pipeline."""

    location: str = Field(..., min_length=1, description="City or locality, e.g. Bangalore")
    budget: str = Field(..., description="Budget band: low | medium | high")
    cuisine: str = Field(..., min_length=1, description="Cuisine name or comma-separated list")
    min_rating: float = Field(default=0.0, ge=0.0, le=5.0)
    additional_preferences: str = Field(
        default="",
        description="Soft preferences (ranking signals; not hard filters in Phase 2)",
    )
    limit: Optional[int] = Field(
        default=None,
        description="Max candidates to return (clamped to settings max / candidate cap)",
    )

    @field_validator("location", "cuisine", mode="before")
    @classmethod
    def _strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("budget", mode="before")
    @classmethod
    def _normalize_budget(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().casefold()
            synonyms = {
                "lo": "low",
                "cheap": "low",
                "inexpensive": "low",
                "mid": "medium",
                "moderate": "medium",
                "med": "medium",
                "hi": "high",
                "expensive": "high",
                "pricey": "high",
            }
            return synonyms.get(normalized, normalized)
        return value

    @field_validator("budget")
    @classmethod
    def _validate_budget(cls, value: str) -> str:
        if value not in VALID_BUDGETS:
            raise ValueError("budget must be one of: low, medium, high")
        return value

    @field_validator("additional_preferences", mode="before")
    @classmethod
    def _strip_optional_text(cls, value: object) -> object:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value

    @model_validator(mode="after")
    def _clamp_limit(self) -> "UserPreferences":
        settings = get_settings()
        if self.limit is None:
            self.limit = settings.default_result_limit
        if self.limit < 1:
            raise ValueError("limit must be >= 1")
        # Never exceed API max or candidate cap.
        self.limit = min(self.limit, settings.max_result_limit, settings.candidate_cap)
        return self

    def cuisine_list(self) -> List[str]:
        parts = []
        for part in self.cuisine.replace("|", ",").replace(";", ",").split(","):
            token = part.strip()
            if token:
                parts.append(token)
        return parts or [self.cuisine]
