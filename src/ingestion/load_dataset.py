"""CLI: download Hugging Face Zomato data, preprocess, and persist."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from src.config import PROJECT_ROOT, get_settings
from src.ingestion.preprocess import load_processed, preprocess_dataframe, save_processed

logger = logging.getLogger(__name__)

HF_DATASET_ID = "ManikaSaini/zomato-restaurant-recommendation"
DEFAULT_RAW_CACHE = PROJECT_ROOT / "data" / "raw" / "zomato_hf"


def download_raw(dataset_id: str = HF_DATASET_ID, cache_dir: Path | None = None):
    """Load the HF dataset split as a pandas DataFrame."""
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit(
            "Missing dependency 'datasets'. Install with: pip install datasets pandas pyarrow"
        ) from exc

    kwargs = {"split": "train"}
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        kwargs["cache_dir"] = str(cache_dir)

    logger.info("Downloading dataset %s ...", dataset_id)
    dataset = load_dataset(dataset_id, **kwargs)
    frame = dataset.to_pandas()
    logger.info("Downloaded %s raw rows", len(frame))
    return frame


def run_ingest(
    output_path: Path | None = None,
    dataset_id: str = HF_DATASET_ID,
    cache_dir: Path | None = DEFAULT_RAW_CACHE,
) -> Path:
    settings = get_settings()
    target = Path(output_path) if output_path else settings.processed_data_path
    raw = download_raw(dataset_id=dataset_id, cache_dir=cache_dir)
    processed = preprocess_dataframe(raw)
    save_processed(processed, target)
    logger.info(
        "Wrote %s restaurants to %s (budget bands: %s)",
        len(processed),
        target,
        processed["budget_band"].value_counts(dropna=False).to_dict(),
    )
    return target


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest and preprocess the Zomato HF restaurant dataset."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Processed artifact path (default: settings PROCESSED_DATA_PATH)",
    )
    parser.add_argument(
        "--dataset-id",
        default=HF_DATASET_ID,
        help="Hugging Face dataset id",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_RAW_CACHE,
        help="Optional HF cache directory under data/raw",
    )
    parser.add_argument(
        "--no-cache-dir",
        action="store_true",
        help="Use the default Hugging Face cache instead of data/raw",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    args = build_parser().parse_args(argv)
    cache_dir = None if args.no_cache_dir else args.cache_dir
    try:
        path = run_ingest(
            output_path=args.output,
            dataset_id=args.dataset_id,
            cache_dir=cache_dir,
        )
    except Exception:
        logger.exception("Ingestion failed")
        return 1

    # Quick verification load (offline)
    frame = load_processed(path)
    sample = frame.head(1).to_dict(orient="records")
    logger.info("Verification OK — count=%s sample_id=%s", len(frame), sample[0]["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
