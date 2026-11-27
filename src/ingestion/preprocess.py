"""Transform raw Zomato HF rows into the canonical restaurant schema."""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

REQUIRED_CANONICAL_COLUMNS = (
    "id",
    "name",
    "location",
    "city",
    "cuisines",
    "cost_for_two",
    "budget_band",
    "rating",
    "votes",
    "attributes",
)

# Bangalore Zomato cost-for-two bands (INR). Documented in data dictionary.
DEFAULT_BUDGET_THRESHOLDS: Tuple[float, float] = (500.0, 1000.0)

_RATE_RE = re.compile(r"(\d+(?:\.\d+)?)")
_COST_RE = re.compile(r"[\d,]+")
_CUISINE_SPLIT_RE = re.compile(r"[,;/|]+")


def _as_clean_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null", "-", "new"}:
        return None
    return text


def normalize_text(value: Any) -> Optional[str]:
    text = _as_clean_str(value)
    if text is None:
        return None
    text = re.sub(r"\s+", " ", text)
    return text


def parse_rating(value: Any) -> Optional[float]:
    """Parse ratings like '4.1/5', 'NEW', '-' into a float on a 0-5 scale."""
    text = _as_clean_str(value)
    if text is None:
        return None
    match = _RATE_RE.search(text)
    if not match:
        return None
    rating = float(match.group(1))
    if rating < 0 or rating > 5:
        return None
    return rating


def parse_cost(value: Any) -> Optional[float]:
    """Parse approx cost strings like '1,200' or '800'."""
    text = _as_clean_str(value)
    if text is None:
        return None
    match = _COST_RE.search(text.replace(" ", ""))
    if not match:
        return None
    amount = float(match.group(0).replace(",", ""))
    if amount <= 0 or amount > 100_000:
        return None
    return amount


def parse_votes(value: Any) -> Optional[int]:
    text = _as_clean_str(value)
    if text is None:
        return None
    try:
        votes = int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return None
    if votes < 0:
        return None
    return votes


def split_cuisines(value: Any) -> List[str]:
    text = normalize_text(value)
    if text is None:
        return []
    parts = []
    seen = set()
    for part in _CUISINE_SPLIT_RE.split(text):
        cuisine = part.strip()
        if not cuisine:
            continue
        key = cuisine.casefold()
        if key in seen:
            continue
        seen.add(key)
        parts.append(cuisine)
    return parts


def budget_band_for_cost(
    cost: Optional[float],
    thresholds: Tuple[float, float] = DEFAULT_BUDGET_THRESHOLDS,
) -> Optional[str]:
    if cost is None:
        return None
    low_max, medium_max = thresholds
    if cost <= low_max:
        return "low"
    if cost <= medium_max:
        return "medium"
    return "high"


def derive_attributes(row: Dict[str, Any]) -> List[str]:
    attrs: List[str] = []
    rest_type = normalize_text(row.get("rest_type"))
    if rest_type:
        for part in _CUISINE_SPLIT_RE.split(rest_type):
            token = part.strip()
            if token:
                attrs.append(token)
                if "quick bites" in token.casefold():
                    attrs.append("quick service")

    listed_type = normalize_text(row.get("listed_in(type)"))
    if listed_type:
        attrs.append(listed_type)

    if _as_clean_str(row.get("online_order")) and str(row.get("online_order")).strip().lower() == "yes":
        attrs.append("online order")
    if _as_clean_str(row.get("book_table")) and str(row.get("book_table")).strip().lower() == "yes":
        attrs.append("book table")
        attrs.append("family-friendly")

    # Stable unique list (case-insensitive)
    out: List[str] = []
    seen = set()
    for attr in attrs:
        key = attr.casefold()
        if key not in seen:
            seen.add(key)
            out.append(attr)
    return out


def make_restaurant_id(name: str, address: Optional[str], location: Optional[str]) -> str:
    basis = "|".join(
        [
            name.casefold(),
            (address or "").casefold(),
            (location or "").casefold(),
        ]
    )
    digest = hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]
    return f"r_{digest}"


def _row_to_record(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    name = normalize_text(row.get("name"))
    if name is None:
        return None

    location = normalize_text(row.get("location"))
    city = normalize_text(row.get("listed_in(city)")) or "Bangalore"
    # Dataset is Bangalore-centric; keep city as Bangalore for preference matching.
    if city and "bangalore" not in city.casefold() and "bengaluru" not in city.casefold():
        # listed_in(city) is often a locality group; treat as locality fallback.
        if location is None:
            location = city
        city = "Bangalore"
    else:
        city = "Bangalore"

    address = normalize_text(row.get("address"))
    restaurant_id = make_restaurant_id(name, address, location)
    cuisines = split_cuisines(row.get("cuisines"))
    cost = parse_cost(row.get("approx_cost(for two people)"))
    rating = parse_rating(row.get("rate"))
    votes = parse_votes(row.get("votes"))
    attributes = derive_attributes(row)

    raw = {
        "url": _as_clean_str(row.get("url")),
        "address": address,
        "rest_type": normalize_text(row.get("rest_type")),
        "listed_in_type": normalize_text(row.get("listed_in(type)")),
        "listed_in_city": normalize_text(row.get("listed_in(city)")),
        "dish_liked": normalize_text(row.get("dish_liked")),
    }

    return {
        "id": restaurant_id,
        "name": name,
        "location": location,
        "city": city,
        "cuisines": cuisines,
        "cost_for_two": cost,
        "budget_band": budget_band_for_cost(cost),
        "rating": rating,
        "votes": votes,
        "attributes": attributes,
        "raw": raw,
    }


def preprocess_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Map a raw HF/pandas frame into canonical restaurant records."""
    missing = [
        col
        for col in (
            "name",
            "location",
            "cuisines",
            "rate",
            "approx_cost(for two people)",
            "votes",
        )
        if col not in df.columns
    ]
    if missing:
        raise ValueError(f"Raw dataset missing expected columns: {missing}")

    records: List[Dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        record = _row_to_record(row)
        if record is not None:
            records.append(record)

    if not records:
        raise ValueError("No usable restaurant rows after cleaning.")

    out = pd.DataFrame.from_records(records)
    # Deduplicate identical restaurant identities; keep highest votes then rating.
    out = out.sort_values(
        by=["votes", "rating"],
        ascending=[False, False],
        na_position="last",
    )
    out = out.drop_duplicates(subset=["id"], keep="first").reset_index(drop=True)

    for col in REQUIRED_CANONICAL_COLUMNS:
        if col not in out.columns:
            raise ValueError(f"Processed frame missing required column: {col}")
    return out


def serialize_for_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """Convert list/dict columns to JSON strings for Parquet friendliness."""
    out = df.copy()
    for col in ("cuisines", "attributes", "raw"):
        out[col] = out[col].apply(lambda value: json.dumps(value, ensure_ascii=False))
    return out


def deserialize_from_parquet(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in ("cuisines", "attributes", "raw"):
        if col in out.columns:
            out[col] = out[col].apply(
                lambda value: json.loads(value) if isinstance(value, str) else value
            )
    return out


def save_processed(df: pd.DataFrame, path) -> None:
    from pathlib import Path

    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(output.suffix + ".tmp")
    serialized = serialize_for_parquet(df)
    if output.suffix.lower() == ".csv":
        serialized.to_csv(tmp, index=False)
    elif output.suffix.lower() == ".json":
        records = df.to_dict(orient="records")
        tmp.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        serialized.to_parquet(tmp, index=False)
    tmp.replace(output)


def load_processed(path) -> pd.DataFrame:
    from pathlib import Path

    output = Path(path)
    if not output.is_file():
        raise FileNotFoundError(f"Processed dataset not found: {output}")
    if output.suffix.lower() == ".csv":
        df = pd.read_csv(output)
        return deserialize_from_parquet(df)
    if output.suffix.lower() == ".json":
        records = json.loads(output.read_text(encoding="utf-8"))
        return pd.DataFrame.from_records(records)
    df = pd.read_parquet(output)
    return deserialize_from_parquet(df)
