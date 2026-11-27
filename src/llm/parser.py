"""Parse and validate structured LLM recommendation JSON."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from src.config import get_settings
from src.llm.models import LLMRecommendationItem, LLMRecommendationPayload

_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


class LLMParseError(ValueError):
    """Raised when model output cannot be parsed into the expected schema."""


def extract_json_object(text: str) -> Dict[str, Any]:
    """
    Extract a JSON object from raw model text.
    Handles markdown fences and leading/trailing prose (LLM-04).
    """
    raw = (text or "").strip()
    if not raw:
        raise LLMParseError("Empty LLM response")

    fence = _FENCE_RE.search(raw)
    if fence:
        raw = fence.group(1).strip()

    # Fast path: whole string is JSON.
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
        raise LLMParseError("LLM JSON root must be an object")
    except json.JSONDecodeError:
        pass

    # Locate first {...} block.
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise LLMParseError("No JSON object found in LLM response")
    snippet = raw[start : end + 1]
    try:
        parsed = json.loads(snippet)
    except json.JSONDecodeError as exc:
        raise LLMParseError(f"Invalid JSON in LLM response: {exc}") from exc
    if not isinstance(parsed, dict):
        raise LLMParseError("LLM JSON root must be an object")
    return parsed


def parse_llm_payload(text: str) -> LLMRecommendationPayload:
    """Parse raw LLM text into a validated payload model."""
    data = extract_json_object(text)
    # Accept alternate keys some models invent.
    if "items" not in data and "recommendations" in data:
        data = {**data, "items": data.get("recommendations")}
    try:
        return LLMRecommendationPayload.model_validate(data)
    except Exception as exc:
        raise LLMParseError(f"LLM JSON schema mismatch: {exc}") from exc


def truncate_explanation(text: str, max_chars: Optional[int] = None) -> str:
    settings = get_settings()
    limit = max_chars if max_chars is not None else settings.max_explanation_chars
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    cleaned = "".join(ch for ch in cleaned if ch.isprintable())
    if len(cleaned) > limit:
        cleaned = cleaned[: max(0, limit - 1)].rstrip() + "…"
    return cleaned


def validate_and_normalize_items(
    payload: LLMRecommendationPayload,
    candidate_ids: Iterable[str],
    *,
    limit: int,
    max_explanation_chars: Optional[int] = None,
) -> Tuple[List[LLMRecommendationItem], List[str], bool]:
    """
    Ground items to the candidate set and normalize ranks.

    Returns (valid_items, dropped_ids, repaired).
    """
    allowed: Set[str] = {str(cid) for cid in candidate_ids if str(cid)}
    dropped: List[str] = []
    seen: Set[str] = set()
    kept: List[LLMRecommendationItem] = []
    repaired = False

    # Prefer model rank order, then original list order for ties.
    ordered = sorted(
        enumerate(payload.items),
        key=lambda pair: (pair[1].rank if pair[1].rank is not None else 10**9, pair[0]),
    )

    for _, item in ordered:
        rid = str(item.id or "").strip()
        if not rid:
            repaired = True
            continue
        if rid not in allowed:
            dropped.append(rid)
            repaired = True
            continue
        if rid in seen:
            repaired = True
            continue
        seen.add(rid)
        explanation = truncate_explanation(
            item.explanation,
            max_chars=max_explanation_chars,
        )
        kept.append(
            LLMRecommendationItem(id=rid, rank=len(kept) + 1, explanation=explanation)
        )
        if len(kept) >= max(1, limit):
            break

    if len(payload.items) > limit:
        repaired = True
    if any(item.rank != idx for idx, item in enumerate(kept, start=1)):
        repaired = True
        for idx, item in enumerate(kept, start=1):
            item.rank = idx

    return kept, dropped, repaired


def parse_and_validate(
    text: str,
    candidate_ids: Sequence[str],
    *,
    limit: int,
) -> Tuple[LLMRecommendationPayload, List[str], bool]:
    """
    Full parse + grounding pipeline.

    Returns (normalized_payload, dropped_ids, repaired).
    """
    payload = parse_llm_payload(text)
    items, dropped, repaired = validate_and_normalize_items(
        payload,
        candidate_ids,
        limit=limit,
    )
    normalized = LLMRecommendationPayload(
        summary=truncate_explanation(payload.summary, max_chars=400),
        items=items,
    )
    if not items and candidate_ids:
        # Empty items with candidates present is a soft failure for the engine.
        repaired = True
    return normalized, dropped, repaired
