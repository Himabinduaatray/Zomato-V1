"""Deploy-related settings: CORS origins and PORT binding."""

from __future__ import annotations

import os

from src.config import Settings


def test_cors_origins_parses_comma_separated() -> None:
    settings = Settings(
        **{
            "CORS_ORIGINS": (
                "https://tasteai.vercel.app, http://localhost:3000,,"
            )
        }
    )
    assert settings.cors_origin_list == [
        "https://tasteai.vercel.app",
        "http://localhost:3000",
    ]


def test_cors_origins_default_includes_localhost() -> None:
    settings = Settings(
        **{
            "CORS_ORIGINS": (
                "http://localhost:3000,http://127.0.0.1:3000,"
                "http://localhost:3001,http://127.0.0.1:3001"
            )
        }
    )
    origins = settings.cors_origin_list
    assert "http://localhost:3000" in origins
    assert "http://127.0.0.1:3000" in origins


def test_bind_port_prefers_port_over_app_port() -> None:
    settings = Settings(**{"APP_PORT": 8000, "PORT": 8080})
    assert settings.bind_port == 8080


def test_bind_port_falls_back_to_app_port() -> None:
    previous = os.environ.pop("PORT", None)
    try:
        settings = Settings(**{"APP_PORT": 9000})
        assert settings.port is None
        assert settings.bind_port == 9000
    finally:
        if previous is not None:
            os.environ["PORT"] = previous


def test_cors_origin_regex_optional() -> None:
    settings = Settings(**{"CORS_ORIGIN_REGEX": r"https://.*\.vercel\.app"})
    assert settings.cors_origin_regex == r"https://.*\.vercel\.app"

    settings_off = Settings(**{"CORS_ORIGIN_REGEX": None})
    assert settings_off.cors_origin_regex is None
