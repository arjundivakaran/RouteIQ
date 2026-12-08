from dataclasses import replace

import pytest

from routeiq.data import catalog, enrich, import_osm, load, save
from routeiq.intelligence import Environment, quantity
from routeiq.models import Edge, Graph, Node
from routeiq.routing import Router
from routeiq.sample import synthetic
from routeiq.service import graph_for, recommendations


def test_osm_directions_parallel_edges_and_cache(tmp_path):
    raw = {"elements": [
        {"type": "node", "id": 1, "lat": 10, "lon": 76},
        {"type": "node", "id": 2, "lat": 10, "lon": 76.01},
        {"type": "way", "id": 7, "nodes": [1, 2], "tags": {"highway": "primary", "oneway": "-1"}},
        {"type": "way", "id": 8, "nodes": [1, 2], "tags": {"highway": "residential", "oneway": "no"}},
        {"type": "way", "id": 9, "nodes": [1, 2], "tags": {"highway": "footway"}},
    ]}
    graph = import_osm(raw, "Fixture")
    assert [e.id for e in graph.outgoing["1"]] == ["8:0:forward"]
    assert len(graph.outgoing["2"]) == 2
    cache = tmp_path / "map.json.gz"
    save(graph, cache)
    restored = load(cache)
    assert restored == graph


@pytest.mark.parametrize("tags", [
    {"motorcar": "no", "access": "yes"},
    {"access": "private"},
    {"width": "1.5 m"},
    {"maxheight": "1.2"},
    {"maxweight": "1 t"},
    {"maxlength": "3"},
    {"maxwidth": "1.6"},
])
def test_hard_constraints_apply_to_every_baseline(tags):
    graph = Graph({"A": Node(10, 76), "B": Node(10, 76.01)},
                  [Edge("x", "A", "B", 1000, tags)], {"kind": "synthetic"})
    router = Router(graph, catalog()["Compact hatchback"])
    for profile in router.available_profiles():
        assert router.route("A", "B", profile) is None


def test_known_restriction_units_and_access_specificity():
    assert quantity("6'6\"", "length") == pytest.approx(1.9812)
    assert quantity("2.5 t;1900 kg", "mass") == 1900
    assert quantity("20 mph", "speed") == pytest.approx(32.18688)
    assert quantity("default", "length") is None
    graph = Graph({"A": Node(10, 76), "B": Node(10, 76.01)},
                  [Edge("x", "A", "B", 1000, {"access": "no", "motorcar": "yes"})],
                  {"kind": "synthetic"})
    result = Router(graph, catalog()["Compact hatchback"]).route("A", "B", "shortest")
    assert result["edge_ids"] == ["x"]
    assert result["cai"] is None
    assert result["coverage"]["lighting"] == {"missing": 1}
    assert result["coverage"]["speed"] == {"estimated": 1}


def test_synthetic_alternatives_and_coincident_objectives():
    router = Router(synthetic(), catalog()["Compact hatchback"])
    result = router.compare("A", "D", ["shortest", "fastest", "vehicle-friendly", "night-comfort"])
    short, suitable = result["routes"]
    assert short["node_ids"] == ["A", "B", "D"]
    assert suitable["node_ids"] == ["A", "C", "E", "D"]
    assert suitable["profiles"] == ["fastest", "vehicle-friendly", "night-comfort"]
    assert short["narrow_km"] > suitable["narrow_km"]
    assert all(r["explanations"] for r in result["routes"])


def test_charging_respects_reserve_connector_and_travel_time():
    graph = synthetic()
    ev = catalog()["Electric hatchback"]
    router = Router(graph, ev)
    assert router.route("A", "D", "ev-energy", soc=11.4) is None
    result = router.route("A", "D", "ev-charging", soc=11.4)
    assert result["node_ids"] == ["A", "C", "E", "D"]
    assert result["arrival_soc"] >= 10
    assert result["charges"][0]["node"] == "C"
    assert result["journey_minutes"] > result["drive_minutes"]
    assert Router(graph, replace(ev, connector="Type 2")).route("A", "D", "ev-charging", soc=11.4) is None


def test_time_optimal_ev_retains_slower_high_soc_label():
    graph = Graph(
        {"A": Node(10, 76, 0), "B": Node(10, 76.001, 0), "C": Node(10, 76.002, 0)},
        [Edge("quick", "A", "B", 800, {"highway": "motorway"}),
         Edge("slow", "A", "B", 900, {"highway": "residential"}),
         Edge("last", "B", "C", 700, {"highway": "residential"})],
        {"kind": "synthetic"},
    )
    vehicle = replace(catalog()["Electric hatchback"], battery=1)
    result = Router(graph, vehicle).route("A", "C", "ev-charging", soc=33, reserve=10)
    assert result["edge_ids"] == ["slow", "last"]


def test_environment_provider_and_enrichment():
    graph = synthetic()
    enrich(graph, {"source": "Fixture survey", "elevations_m": {"A": 10},
                   "chargers": [{"node": "D", "connector": "CCS2", "kw": 70}]})
    assert graph.nodes["A"].elevation == 10
    assert graph.chargers[-1].source == "Fixture survey"
    provide = lambda e: Environment(closed=True, source="Fixture closure") if e.id == "A-C" else Environment()
    route = Router(graph, catalog()["Compact hatchback"], provide).route("A", "D", "weather-aware")
    assert "A-C" not in route["edge_ids"]
    with pytest.raises(ValueError):
        Environment(closed=True)


def test_validation_and_zero_edge_route():
    with pytest.raises(ValueError):
        recommendations({"dataset": "synthetic", "origin": "A", "destination": "D",
                         "overrides": {"width": True}})
    router = Router(synthetic(), catalog()["Compact hatchback"])
    with pytest.raises(ValueError):
        router.route("A", "D", "balanced", weights={"time": -1})
    route = router.route("A", "A", "fastest")
    assert route["edge_ids"] == []
    assert route["coverage"] == {}
    assert route["distance_km"] == 0


def test_cached_kochi_routes_and_attribution():
    graph = graph_for("kochi")
    edge = next(e for e in graph.edges if e.tags.get("highway") == "primary")
    result = Router(graph, catalog()["Compact hatchback"]).compare(edge.origin, edge.target, ["shortest", "fastest"])
    assert result["routes"]
    assert result["source"]["attribution"] == "© OpenStreetMap contributors"
    assert len(graph.nodes) == 17953
