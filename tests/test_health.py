"""Phase 0 smoke tests."""

from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["health"] == "/health"


def test_health_starts_without_llm_or_dataset() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert "components" in body
    assert "issues" in body
    assert "restaurant_count" in body["components"]
    # Without LLM key, expect degraded with helpful issues.
    if not body["components"]["llm_configured"]:
        assert body["status"] == "degraded"
        assert len(body["issues"]) >= 1


def test_restaurant_stats_requires_store() -> None:
    from src.store import restaurant_store

    if restaurant_store.is_loaded:
        response = client.get("/restaurants/stats")
        assert response.status_code == 200
        body = response.json()
        assert body["count"] > 0
        assert isinstance(body["sample"], list)
    else:
        response = client.get("/restaurants/stats")
        assert response.status_code == 503
