"""LLM prompt + Groq client + recommendation engine (Phase 3)."""

from src.llm.client import GroqLLMClient, LLMError
from src.llm.engine import RecommendationEngine, filter_only_ranking
from src.llm.models import RankedRecommendation, RecommendationResult
from src.llm.parser import LLMParseError, parse_and_validate, parse_llm_payload
from src.llm.prompt_builder import PromptBuilder

__all__ = [
    "GroqLLMClient",
    "LLMError",
    "LLMParseError",
    "PromptBuilder",
    "RankedRecommendation",
    "RecommendationEngine",
    "RecommendationResult",
    "filter_only_ranking",
    "parse_and_validate",
    "parse_llm_payload",
]
