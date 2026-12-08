"""Import bounded Overpass JSON and read/write a portable, offline graph cache."""
import argparse
import gzip
import json
import logging
from dataclasses import asdict
from math import asin, cos, isfinite, radians, sin, sqrt
from pathlib import Path

from .models import Charger, Edge, Graph, Node, TurnRestriction, Vehicle
from .restrictions import BACKWARD, FORWARD, default_direction

LOG = logging.getLogger(__name__)
ROAD_CLASSES = set(("motorway trunk primary secondary tertiary unclassified residential "
                    "living_street service track motorway_link trunk_link primary_link "
                    "secondary_link tertiary_link").split())
FACILITIES = {"hospital", "clinic", "fuel", "police", "restaurant", "pharmacy", "fire_station"}


def metres(a: Node, b: Node) -> float:
    lat_a, lat_b, delta = map(radians, (a.lat, b.lat, b.lon - a.lon))
    h = sin((lat_b - lat_a) / 2)**2 + cos(lat_a) * cos(lat_b) * sin(delta / 2)**2
    return 12_742_000 * asin(sqrt(min(1, h)))


def route_tags(tags):
    simple = {"highway", "area", "junction", "surface", "lit", "width", "name",
              "barrier", "amenity", "building", "shop", "ele", "except", "type", "lanes"}
    rule = {"access", "vehicle", "motor_vehicle", "motorcar", "goods", "hgv", "oneway",
            "maxwidth", "maxheight", "maxlength", "maxweight", "maxspeed", "restriction"}
    return {key: value for key, value in tags.items() if key in simple or key.split(":")[0] in rule}


def import_osm(raw: dict, label: str, bbox=None) -> Graph:
    elements = raw["elements"]
    nodes = {}
    facilities = []
    node_tags = {}
    for item in elements:
        if item["type"] != "node":
            continue
        lat, lon = item["lat"], item["lon"]
        if bbox and not (bbox[0] <= lat <= bbox[2] and bbox[1] <= lon <= bbox[3]):
            continue
        tags = route_tags(item.get("tags", {}))
        node_tags[str(item["id"])] = tags
        try:
            elevation = float(tags.get("ele", "nan"))
        except ValueError:
            elevation = float("nan")
        nodes[str(item["id"])] = Node(lat, lon, elevation if isfinite(elevation) else None,
                                      tags.get("name"))
        if tags.get("amenity") in FACILITIES:
            facilities.append((lat, lon, tags["amenity"]))
        elif tags.get("shop") and tags["shop"] != "vacant":
            facilities.append((lat, lon, "shop"))
        elif tags.get("building") in {"house", "apartments", "residential"}:
            facilities.append((lat, lon, "residential"))
    edges = []
    for item in elements:
        if item["type"] != "way":
            continue
        tags = route_tags(item.get("tags", {}))
        if tags.get("highway") not in ROAD_CLASSES or tags.get("area") == "yes":
            continue
        oneway = tags.get("oneway", default_direction(tags))
        variable_direction = any(k.startswith("oneway:") for k in tags)
        for index, (a, b) in enumerate(zip(item["nodes"], item["nodes"][1:])):
            a, b = str(a), str(b)
            if a not in nodes or b not in nodes or a == b:
                continue
            length = metres(nodes[a], nodes[b])
            if length <= 0:
                continue
            key = f'{item["id"]}:{index}'
            for start, end, direction in ((a, b, "forward"), (b, a, "backward")):
                if not variable_direction and (
                    (direction == "forward" and oneway in BACKWARD)
                    or (direction == "backward" and oneway in FORWARD)
                ):
                    continue
                directional = dict(tags)
                for tag, value in tags.items():
                    if ":" + direction in tag:
                        base, suffix = tag.split(":" + direction, 1)
                        if suffix in {"", ":conditional"}:
                            directional[base + suffix] = value
                barriers = []
                for node in (start, end):
                    barrier = node_tags[node]
                    if barrier.get("barrier") in {
                        "bollard", "cycle_barrier", "block", "gate", "lift_gate", "height_restrictor"
                    }:
                        barriers.append(barrier)
                edges.append(Edge(f"{key}:{direction}", start, end, length, directional,
                                  str(item["id"]), direction, barriers))
    used = {node for edge in edges for node in (edge.origin, edge.target)}
    turns, unsupported = import_turns(elements, used)
    LOG.info("Imported %s road nodes and %s directed edges", len(used), len(edges))
    return Graph({key: node for key, node in nodes.items() if key in used}, edges, {
        "kind": "osm", "label": label, "timestamp": raw.get("osm3s", {}).get("timestamp_osm_base"),
        "attribution": "© OpenStreetMap contributors", "license": "https://www.openstreetmap.org/copyright",
        "bbox": bbox, "turn_relations_imported": len(turns),
        "turn_relations_unsupported": unsupported,
    }, facilities=facilities, turns=turns)


def import_turns(elements, used):
    turns, unsupported = [], 0
    for item in elements:
        tags = route_tags(item.get("tags", {}))
        if item["type"] != "relation" or not tags.get("type", "").startswith("restriction"):
            continue
        members = item.get("members", [])
        vias = [m for m in members if m["role"] == "via"]
        from_ways = [str(m["ref"]) for m in members if m["role"] == "from" and m["type"] == "way"]
        to_ways = [str(m["ref"]) for m in members if m["role"] == "to" and m["type"] == "way"]
        if len(vias) == 1 and vias[0]["type"] == "node" and from_ways and to_ways:
            via = str(vias[0]["ref"])
            if via in used:
                turns.extend(TurnRestriction(via, a, b, tags) for a in from_ways for b in to_ways)
        else:
            unsupported += 1
    return turns, unsupported


def save(graph: Graph, path: Path):
    payload = {name: getattr(graph, name) for name in ("source", "facilities")}
    payload.update(nodes={k: asdict(v) for k, v in graph.nodes.items()},
                   edges=[asdict(e) for e in graph.edges], chargers=[asdict(c) for c in graph.chargers],
                   turns=[asdict(t) for t in graph.turns])
    encoded = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode()
    with path.open("wb") as stream:
        stream.write(gzip.compress(encoded, mtime=0) if path.suffix == ".gz" else encoded)


def read_json(path: Path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def load(path: Path) -> Graph:
    payload = read_json(path)
    return Graph({k: Node(**v) for k, v in payload["nodes"].items()},
                 [Edge(**v) for v in payload["edges"]], payload["source"],
                 [Charger(**v) for v in payload.get("chargers", [])], payload.get("facilities", []),
                 [TurnRestriction(**v) for v in payload.get("turns", [])])


def catalog() -> dict[str, Vehicle]:
    raw = json.loads(Path(__file__).with_name("vehicles.json").read_text())
    return {name: Vehicle(**values) for name, values in raw.items()}


def enrich(graph: Graph, payload: dict):
    """Attach explicitly sourced measurements and static charger inventory by node ID."""
    source = payload.get("source")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Enrichment must declare its source")
    elevations = {}
    for node, height in payload.get("elevations_m", {}).items():
        if node not in graph.nodes or type(height) not in (int, float) or not isfinite(height):
            raise ValueError(f"Invalid elevation for node {node}")
        point = graph.nodes[node]
        elevations[node] = Node(point.lat, point.lon, height, point.name, point.max_turn_radius)
    turns = {}
    for node, radius in payload.get("surveyed_turn_radius_m", {}).items():
        if node not in graph.nodes or type(radius) not in (int, float) or not isfinite(radius) or radius <= 0:
            raise ValueError(f"Invalid surveyed turn radius for node {node}")
        point = elevations.get(node, graph.nodes[node])
        turns[node] = Node(point.lat, point.lon, point.elevation, point.name, radius)
    stations = []
    for item in payload.get("chargers", []):
        node, connector, kw = item["node"], item["connector"], item["kw"]
        if (node not in graph.nodes or not isinstance(connector, str) or not connector.strip()
                or type(kw) not in (int, float) or not isfinite(kw) or kw <= 0):
            raise ValueError("Invalid charger node, connector or power")
        stations.append(Charger(node, connector, kw, source))
    graph.nodes.update(elevations)
    graph.nodes.update(turns)
    graph.chargers.extend(stations)
    graph.source.setdefault("enrichments", []).append(
        {"source": source, "elevation_nodes": len(elevations), "chargers": len(stations), "surveyed_turns": len(turns)}
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--enrichment", type=Path, help="Static, source-labelled node elevation and charger data")
    parser.add_argument("--bbox", type=float, nargs=4, metavar=("S", "W", "N", "E"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    graph = import_osm(read_json(args.input), args.label, args.bbox)
    if not graph.edges:
        parser.error("The extract contains no supported driving edges")
    if args.enrichment:
        enrich(graph, json.loads(args.enrichment.read_text()))
    save(graph, args.output)


if __name__ == "__main__":
    main()
