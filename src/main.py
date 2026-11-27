"""Application entrypoint.

Phase 0: starts without dataset/LLM and reports misconfiguration via /health.
Phase 1: loads RestaurantStore from processed data when available.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router
from src.config import get_settings
from src.store import restaurant_store

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()

    if settings.processed_data_exists:
        try:
            count = restaurant_store.load(settings.processed_data_path)
            logger.info("Loaded restaurant store (%s rows)", count)
        except Exception:
            logger.exception(
                "Failed to load processed dataset from %s",
                settings.processed_data_path,
            )
    else:
        logger.warning(
            "Processed dataset not found at %s — run: python -m src.ingestion.load_dataset",
            settings.processed_data_path,
        )

    issues = settings.configuration_issues()
    if not restaurant_store.is_loaded:
        issues = list(issues)
        if settings.processed_data_exists:
            issues.append(
                "Processed dataset exists but failed to load into RestaurantStore."
            )

    if issues:
        for issue in issues:
            logger.warning("Configuration: %s", issue)
        logger.warning(
            "App started in degraded mode. Core process is up; "
            "see /health for details."
        )
    else:
        logger.info("Configuration looks ready.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Zomato Restaurant Recommender",
        description=(
            "AI-powered restaurant recommendations using structured filters + LLM ranking."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    # Origins from CORS_ORIGINS (comma-separated). Defaults include local Next.js;
    # production must add the Vercel URL on Railway. Optional CORS_ORIGIN_REGEX
    # covers Vercel preview deployments (see docs/deployment-plan.md §5.4).
    settings = get_settings()
    cors_kwargs = {
        "allow_origins": settings.cors_origin_list,
        "allow_credentials": True,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
    regex = (settings.cors_origin_regex or "").strip()
    if regex:
        cors_kwargs["allow_origin_regex"] = regex
    app.add_middleware(CORSMiddleware, **cors_kwargs)
    app.include_router(router)

    @app.get("/")
    def root() -> dict:
        return {
            "service": "zomato-recommender",
            "docs": "/docs",
            "health": "/health",
            "recommend": "/recommend",
            "candidates": "/candidates",
        }

    return app


app = create_app()


def run() -> None:
    """CLI entry: `python -m src.main` or `zomato-recommender`."""
    settings = get_settings()
    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.bind_port,
        reload=settings.app_debug,
    )


if __name__ == "__main__":
    run()
