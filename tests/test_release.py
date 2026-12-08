from dataclasses import replace

import pytest

from routeiq.data import catalog
from routeiq.locations import Locations
from routeiq.models import Charger, Edge, Graph, Node, Vehicle
from routeiq.routing import Router
from routeiq.sample import synthetic
from routeiq.service import graph_for, recommendations
from routeiq.web import app

PAYLOAD = {"dataset": "synthetic", "origin": "A", "destination": "D"}


def test_places_and_snapping_are_bounded_and_keep_node_ids():
    index = Locations(synthetic())
    assert index.search("charg")[0]["id"] == "C"
    assert index.search("9.992,76.303")[0]["snap_metres"] == 0
    assert index.search("D")[0]["id"] == "D"
    assert index.search("no matches here") == []
    with pytest.raises(ValueError, match="500 m"):
        index.search("13,80")
    with pytest.raises(ValueError, match="latitude"):
        index.search("nan,76")


def test_real_road_names_resolve_to_routable_nodes():
    index = Locations(graph_for("kochi"))
    name, _ = next((name, node) for name, node in index.places if len(name) > 6)
    assert all(place["id"] in index.nodes for place in index.search(name))


def test_fuel_price_and_default_objectives_agree_exactly():
    result = recommendations({**PAYLOAD, "profiles": ["fuel-efficient", "economic"],
                              "fuel_price": 109.25})
    [route] = result["routes"]
    assert set(route["profiles"]) == {"fuel-efficient", "economic"}
    assert route["objective_costs"]["economic"] == pytest.approx(route["estimated_fuel_l"] * 109.25)
    assert route["estimated_fuel_cost_inr"] == pytest.approx(route["objective_costs"]["economic"])
    assert any("uniform fuel price" in reason for reason in route["explanations"])


def test_reference_fuel_efficiency_changes_flat_fuel_volume():
    road = Edge("ab", "A", "B", 1000, {"maxspeed":"45", "highway":"primary"})
    graph = Graph({"A":Node(10,76), "B":Node(10,76.01)}, [road], {"kind":"synthetic"})
    model = Vehicle(fuel_l_per_100km=5)
    assert Router(graph, model).route("A","B","fuel-efficient")["estimated_fuel_l"] == pytest.approx(.05)
    assert Router(graph, replace(model, fuel_l_per_100km=10)).route(
        "A","B","fuel-efficient")["estimated_fuel_l"] == pytest.approx(.1)


def test_charging_search_chooses_faster_compatible_reachable_station():
    graph = synthetic()
    graph.chargers.extend([Charger("C","CCS2",4,"Slow option"),
                           Charger("C","CCS2",100,"Fast option"),
                           Charger("D","CCS2",150,"Unreachable before charge")])
    ev = replace(catalog()["Electric hatchback"],charge_kw=90)
    result=Router(graph,ev).route("A","D","ev-charging",soc=11.4)
    assert result["charges"][0]["source"] == "Fast option"
    direct=Router(graph,ev).route("A","D","ev-charging")
    assert not direct["charges"]


def test_repeated_endpoints_have_no_distance_and_no_false_lighting_claim():
    result = recommendations({**PAYLOAD, "destination":"A", "profiles":["shortest","night-comfort"]})
    [route] = result["routes"]
    assert route["distance_km"] == 0
    assert route["coverage"] == {}
    assert any("no road segments" in text for text in route["explanations"])


def test_flask_assets_locations_and_request_limits():
    with app.test_client() as client:
        assert "script-src 'self'" in client.get("/").headers["Content-Security-Policy"]
        assert client.get("/assets/map.js").status_code == 200
        assert client.get("/assets/unlisted.js").status_code == 404
        assert client.get("/api/locations/synthetic?q=Charging").json[0]["id"] == "C"
        assert client.get("/api/locations/synthetic?q=13,80").status_code == 422
        assert client.post("/api/routes", data=b"x" * 33_000, content_type="application/json").status_code == 413


def test_fastapi_rejects_streamed_oversize_and_serves_offline_docs():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from routeiq.api import app as api
    with TestClient(api) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/assets/api-docs.js").status_code == 200
        assert "/api/locations/{dataset}" in client.get("/openapi.json").json()["paths"]
        assert client.post("/api/routes", content=iter([b"x" * 20_000] * 2)).status_code == 413
        response = client.post("/api/routes", json=PAYLOAD)
        assert response.status_code == 200
        assert response.json()["routes"]
