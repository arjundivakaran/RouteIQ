import importlib.util

import pytest

from routeiq.web import app

BODY = {"dataset": "synthetic", "origin": "A", "destination": "D",
        "profiles": ["shortest", "fastest"]}


def test_flask_dashboard_and_api():
    with app.test_client() as client:
        assert b"RouteIQ" in client.get("/").data
        assert client.get("/api/datasets").json == ["kochi", "synthetic"]
        assert client.get("/api/map/synthetic").json["chargers"] == ["C"]
        assert client.get("/api/map/invalid").status_code == 404
        result = client.post("/api/routes", json=BODY)
        assert result.status_code == 200
        assert len(result.json["routes"]) == 2
        assert client.post("/api/routes", json={**BODY, "origin": "unknown"}).status_code == 422
        assert client.post("/api/routes", json=[]).status_code == 422


@pytest.mark.skipif(importlib.util.find_spec("fastapi") is None, reason="FastAPI extra unavailable")
def test_fastapi_contract():
    from fastapi.testclient import TestClient
    from routeiq.api import app as fastapi_app

    with TestClient(fastapi_app) as client:
        assert client.get("/openapi.json").status_code == 200
        assert client.get("/api/map/invalid").status_code == 404
        result = client.post("/api/routes", json=BODY)
        assert result.status_code == 200
        assert len(result.json()["routes"]) == 2
        assert client.post("/api/routes", json={**BODY, "reserve": -1}).status_code == 422


@pytest.mark.parametrize("bad", [
    {"dataset": []}, {"vehicle": []}, {"soc": 101}, {"reserve": -1},
    {"require_width": "yes"}, {"departure": "2026-12-01"}, {"overrides": {"height": -1}},
])
def test_web_dashboard_validation_fields_are_rejected_by_backend(bad):
    with app.test_client() as client:
        result = client.post("/api/routes", json={**BODY, **bad})
    assert result.status_code == 422


def test_fastapi_handles_nonfinite_values():
    if importlib.util.find_spec("fastapi") is None:
        pytest.skip("FastAPI extra unavailable")
    from fastapi.testclient import TestClient
    from routeiq.api import app as fastapi_app

    with TestClient(fastapi_app) as client:
        response = client.post("/api/routes", content=b'{"origin":"A","destination":"D","soc":NaN}',
                               headers={"Content-Type": "application/json"})
        assert response.status_code == 422
