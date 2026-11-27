"""Candidate filtering (Phase 2)."""

from src.filtering.candidate_filter import FilterResult, filter_candidates
from src.filtering.models import UserPreferences

__all__ = ["FilterResult", "UserPreferences", "filter_candidates"]
