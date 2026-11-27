"""In-memory restaurant store loaded from the processed dataset artifact."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.ingestion.preprocess import REQUIRED_CANONICAL_COLUMNS, load_processed

logger = logging.getLogger(__name__)


class RestaurantStore:
    """Fast local access to preprocessed restaurants."""

    def __init__(self) -> None:
        self._df: Optional[pd.DataFrame] = None
        self._by_id: Dict[str, Dict[str, Any]] = {}
        self._source_path: Optional[Path] = None

    @property
    def is_loaded(self) -> bool:
        return self._df is not None

    @property
    def source_path(self) -> Optional[Path]:
        return self._source_path

    def load(self, path: Path) -> int:
        """Load processed data from disk. Raises on missing/corrupt files."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Processed dataset not found: {path}")

        try:
            df = load_processed(path)
        except Exception as exc:
            raise ValueError(f"Processed dataset unreadable: {path}") from exc

        missing = [col for col in REQUIRED_CANONICAL_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Processed dataset missing columns: {missing}")
        if df.empty:
            raise ValueError(f"Processed dataset is empty: {path}")

        records = df.to_dict(orient="records")
        by_id = {str(row["id"]): row for row in records}
        self._df = df
        self._by_id = by_id
        self._source_path = path
        logger.info("RestaurantStore loaded %s restaurants from %s", len(by_id), path)
        return len(by_id)

    def count(self) -> int:
        self._ensure_loaded()
        return len(self._by_id)

    def sample(self, n: int = 5) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        assert self._df is not None
        n = max(0, n)
        return self._df.head(n).to_dict(orient="records")

    def get_by_id(self, restaurant_id: str) -> Optional[Dict[str, Any]]:
        self._ensure_loaded()
        return self._by_id.get(restaurant_id)

    def all_records(self) -> List[Dict[str, Any]]:
        self._ensure_loaded()
        assert self._df is not None
        return self._df.to_dict(orient="records")

    def dataframe(self) -> pd.DataFrame:
        self._ensure_loaded()
        assert self._df is not None
        return self._df.copy()

    def _ensure_loaded(self) -> None:
        if not self.is_loaded:
            raise RuntimeError("RestaurantStore is not loaded")


# Process-wide store instance used by the API lifespan.
restaurant_store = RestaurantStore()
