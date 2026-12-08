"""Controlled fixtures for restrictions and the physical model."""
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
import gzip
import json

import pytest

from routeiq.data import catalog, import_osm, read_json, save
from routeiq.intelligence import charge_minutes, drive_energy
from routeiq.models import Charger, Edge, Graph, Node, Vehicle
from routeiq.restrictions import parse_departure, schedule_matches
from routeiq.routing import Router
from routeiq.sample import synthetic


def osm_fixture(ways, relations=()):
    coords = [(10, 76), (10, 76.001), (10, 76.002), (10.002, 76.001), (10.002, 76.002)]
    nodes = [{"type": "node", "id": n, "lat": lat, "lon": lon}
             for n, (lat, lon) in enumerate(coords, 1)]
    edges = [{"type": "way", "id": key, "nodes": path, "tags": {"highway": "residential", **tags}}
             for key, path, tags in ways]
    return import_osm({"elements": [*nodes, *edges, *relations]}, "Restriction test")


def relation(value, frm=10, to=20, **tags):
    return {"id": 100, "type": "relation",
            "tags": {"type": "restriction", "restriction": value, **tags},
            "members": [{"role": "from", "type": "way", "ref": frm},
                        {"role": "via", "type": "node", "ref": 2},
                        {"role": "to", "type": "way", "ref": to}]}


def test_turn_restrictions_apply_to_all_objectives_and_survive_cache(tmp_path):
    ways = [(10, [1, 2], {"oneway": "yes"}), (20, [2, 3], {"oneway": "yes"}),
            (30, [2, 4, 5, 3], {"oneway": "yes"})]
    graph = osm_fixture(ways, [relation("no_straight_on")])
    path = tmp_path / "restrictions.json.gz"
    save(graph, path)
    assert read_json(path)["turns"][0]["from_way"] == "10"
    for name in ("shortest", "fastest", "ev-energy", "ev-charging"):
        router = Router(graph, Vehicle(battery=25))
        assert router.route("1", "3", name)["node_ids"] == ["1", "2", "4", "5", "3"]


def test_only_restriction_between_parallel_incoming_ways():
    ways = [(10, [1, 2], {"oneway": "yes"}), (11, [1, 2], {"oneway": "yes"}),
            (20, [2, 3], {"oneway": "yes"}), (30, [2, 4], {"oneway": "yes"})]
    graph = osm_fixture(ways, [relation("only_right_turn", to=30)])
    assert Router(graph, Vehicle()).route("1", "3", "shortest")["edge_ids"][0].startswith("11:")


def test_vehicle_exception_and_conditional_turn():
    ways = [(10, [1, 2], {"oneway": "yes"}), (20, [2, 3], {"oneway": "yes"}),
            (30, [2, 4, 5, 3], {"oneway": "yes"})]
    tags = {"except": "goods", "restriction:conditional": "no_straight_on @ (Mo-Fr 07:00-09:00)"}
    graph = osm_fixture(ways, [relation("none", **tags)])
    for vehicle, timestamp, expected in [
        (Vehicle(), "2026-12-07T08:00", 5), (Vehicle(), "2026-12-07T09:00", 3),
        (Vehicle(), None, 5), (Vehicle(commercial=True, access_mode="goods"), None, 3),
    ]:
        result = Router(graph, vehicle, departure=timestamp).route("1", "3", "shortest")
        assert len(result["node_ids"]) == expected


def test_same_way_no_u_turn_permits_continuing():
    graph = osm_fixture([(10, [1, 2, 3], {})], [relation("no_u_turn", to=10)])
    assert Router(graph, Vehicle()).route("1", "3", "shortest")["node_ids"] == ["1", "2", "3"]


def test_oneway_vehicle_override_and_directional_conditions():
    tags = {"oneway": "yes", "oneway:goods": "no",
            "goods:backward:conditional": "no @ (Mo-Fr 08:00-10:00)"}
    graph = osm_fixture([(10, [1, 2], tags)])
    assert Router(graph, Vehicle()).route("2", "1", "shortest") is None
    van = Vehicle(commercial=True, access_mode="goods")
    assert Router(graph, van, departure="2026-12-07T09:00").route("2", "1", "shortest") is None
    assert Router(graph, van, departure="2026-12-07T11:00").route("2", "1", "shortest")
    assert Router(graph, van).route("2", "1", "shortest") is None


def test_overnight_and_unsupported_conditional_access():
    assert schedule_matches("(Fr 22:00-06:00)", parse_departure("2026-12-05T05:30")) is True
    assert schedule_matches("(Fr 22:00-06:00)", parse_departure("2026-12-05T22:30")) is False
    graph = osm_fixture([(10, [1, 2], {"access:conditional": "no @ (wet)"})])
    assert Router(graph, Vehicle(), departure="2026-12-07T09:00").route("1", "2", "shortest") is None
    with pytest.raises(ValueError):
        Router(graph, Vehicle(), departure="2026-12-07")


def test_compact_suv_and_van_choose_three_corridors():
    nodes = {p: Node(10, 76 + n * .001) for n, p in enumerate("ABCDE")}
    edges = []
    for via, total, tags in [
        ("B", 100, {"width": "1.9"}),
        ("C", 130, {"width": "2.4", "maxheight": "2.15"}),
        ("D", 180, {"width": "3", "maxheight": "3.5"}),
    ]:
        for a, b in pairwise(("A", via, "E")):
            edges.append(Edge(a + b, a, b, total / 2, tags))
    graph = Graph(nodes, edges, {"kind": "synthetic"})
    for name, via in [("Compact hatchback", "B"), ("Full-size SUV", "C"), ("Delivery van", "D")]:
        assert Router(graph, catalog()[name]).route("A", "E", "shortest")["node_ids"][1] == via
    assert Router(graph, Vehicle()).route("E", "A", "shortest") is None


def test_missing_width_reported_and_can_be_excluded():
    graph = osm_fixture([(10, [1, 2], {})])
    route = Router(graph, Vehicle()).route("1", "2", "shortest")
    assert route["narrow_km"] is None
    assert route["coverage"]["width"] == {"missing": 1}
    assert route["coverage"]["access_tags"] == {"missing": 1}
    assert Router(graph, Vehicle(), require_width=True).route("1", "2", "shortest") is None


def test_surveyed_turn_and_conditional_dimension():
    graph = osm_fixture([(10, [1, 2, 4], {"maxweight:conditional": "2 t @ (08:00-09:00)"})])
    graph.nodes["2"] = replace(graph.nodes["2"], max_turn_radius=5.5)
    van = replace(Vehicle(), mass=2200, turning_radius=5)
    assert Router(graph, van, departure="2026-12-07T08:30").route("1", "4", "shortest") is None
    assert Router(graph, van, departure="2026-12-07T09:30").route("1", "4", "shortest")
    large = replace(van, turning_radius=6.5)
    assert Router(graph, large, departure="2026-12-07T09:30").route("1", "4", "shortest") is None


def test_charging_does_not_clear_incoming_restriction():
    graph = osm_fixture([(10, [1, 2], {"oneway": "yes"}), (20, [2, 3], {"oneway": "yes"})],
                        [relation("no_straight_on")])
    graph.chargers.append(Charger("2", "CCS2", 40, "Fixture"))
    assert Router(graph, Vehicle(battery=5)).route("1", "3", "ev-charging", soc=22) is None


def test_physics_rolling_aero_elevation_and_taper():
    v = catalog()["Electric hatchback"]
    flat = drive_energy(v, 1000, 12, 0)
    assert drive_energy(v, 1000, 12, 30) > flat > drive_energy(v, 1000, 12, -30)
    assert drive_energy(v, 1000, 12, -300) >= 0
    assert drive_energy(v, 1000, 22, 0) > flat
    assert drive_energy(v, 1000, 12, 0, surface=.3) > flat
    assert charge_minutes(80, 100, 100, 60) > charge_minutes(40, 60, 100, 60)
    start, reserve = 11.4, 10
    result = Router(synthetic(), v).route("A", "D", "ev-charging", soc=start, reserve=reserve)
    net = start / 100 * v.battery + sum(c["added_kwh"] for c in result["charges"]) - result["energy_kwh"]
    assert result["arrival_soc"] == pytest.approx(100 * net / v.battery)
    assert result["estimated_reserve_met"]


def test_bundled_kochi_data_rebuilds_independently(tmp_path):
    root = Path(__file__).resolve().parents[1]
    source = read_json(root / "experiments/data/kochi-overpass.json.gz")
    graph = import_osm(source, "Central Kochi, Kerala", [9.974, 76.273, 10.024, 76.326])
    bundled = root / "src/routeiq/datasets/kochi.json.gz"
    output = tmp_path / "kochi.json.gz"
    save(graph, output)
    assert gzip.decompress(output.read_bytes()) == gzip.decompress(bundled.read_bytes())
    assert graph.source["turn_relations_imported"] == 0
    assert not graph.chargers


@pytest.mark.parametrize("edges", [
    [Edge("bad", "A", "B", 1)],
    [Edge("bad", "A", "A", 0)],
    [Edge("duplicate", "A", "A", 1), Edge("duplicate", "A", "A", 2)],
])
def test_invalid_graph_identity_or_length_rejected(edges):
    with pytest.raises(ValueError):
        Graph({"A": Node(10, 76)}, edges, {"kind": "synthetic"})


def test_physical_height_and_height_restrictor():
    graph = osm_fixture([(10, [1, 2], {"maxheight": "3", "maxheight:physical": "2.2"})])
    assert Router(graph, Vehicle()).route("1", "2", "shortest")
    assert Router(graph, catalog()["Delivery van"]).route("1", "2", "shortest") is None

    graph = osm_fixture([(10, [1, 2], {})])
    for edge in graph.edges:
        edge.barriers.append({"barrier": "height_restrictor", "maxheight": "2"})
    assert Router(graph, Vehicle()).route("1", "2", "shortest")
    assert Router(graph, catalog()["Delivery van"]).route("1", "2", "shortest") is None
