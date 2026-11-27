"""Data ingestion (Phase 1)."""

from src.ingestion.preprocess import preprocess_dataframe, save_processed, load_processed

__all__ = ["preprocess_dataframe", "save_processed", "load_processed"]
