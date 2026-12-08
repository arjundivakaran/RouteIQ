"""Shared application layer for the dashboard and API adapters."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from math import isfinite
import json

from . import __version__
from .data import catalog, load
from .routing import PROFILES, Router, available_profiles
from .locations import Locations

DATASETS = {"kochi": "kochi.json.gz", "synthetic": "synthetic.json"}
DATA_DIR = Path(__file__).with_name("datasets")
PUBLIC_OVERRIDES = {"width", "height", "mass", "length", "clearance", "turning_radius",
                    "battery", "consumption", "connector", "charge_kw", "fuel_l_per_100km"}


@lru_cache
def graph_for(dataset):
    if dataset not in DATASETS:
        raise ValueError("Unknown dataset")
    return load(DATA_DIR / DATASETS[dataset])


@lru_cache(maxsize=len(DATASETS))
def locations_for(dataset):
    return Locations(graph_for(dataset))


@lru_cache(maxsize=len(DATASETS))
def metadata(dataset):
    graph = graph_for(dataset)
    sample = [[key, node.lon, node.lat, node.name] for key, node in graph.nodes.items()]
    road_pairs = dict.fromkeys(tuple(sorted((edge.origin, edge.target))) for edge in graph.edges)
    vehicles = catalog()
    return {"source": graph.source, "nodes": sample,
            "roads": list(road_pairs),
            "chargers": [c.node for c in graph.chargers],
            "vehicles": {name: vars(vehicle) for name, vehicle in vehicles.items()},
            "profiles": {name: available_profiles(v) for name, v in vehicles.items()},
            "objectives": {name: weights for name, weights in PROFILES.items()
                           if name != "weather-aware"}}


def recommendations(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object")
    fields = {"dataset", "vehicle", "overrides", "origin", "destination", "profiles", "soc", "reserve", "fuel_price", "weights", "departure", "require_width"}
    if set(payload) - fields:
        raise ValueError("Unrecognized request fields")
    dataset = payload.get("dataset", "kochi")
    if not isinstance(dataset, str):
        raise ValueError("Dataset must be a string")
    graph = graph_for(dataset)
    vehicles = catalog()
    name = payload.get("vehicle", "Compact hatchback")
    if not isinstance(name, str) or name not in vehicles:
        raise ValueError("Unknown vehicle profile")
    overrides = payload.get("overrides", {})
    if not isinstance(overrides, dict) or set(overrides) - PUBLIC_OVERRIDES:
        raise ValueError("Unsupported vehicle overrides")
    for key, value in overrides.items():
        expected = str if key == "connector" else (int, float)
        if (type(value) is bool or not isinstance(value, expected)
                or (key == "connector" and (not value.strip() or len(value) > 64))
                or (key != "connector" and (not isfinite(value) or abs(value) > 1_000_000))):
            raise ValueError(f"Invalid vehicle {key}")
    vehicle = replace(vehicles[name], **overrides)
    origin, destination = payload.get("origin"), payload.get("destination")
    profiles = payload.get("profiles", ["balanced", "fastest", "shortest"])
    if not isinstance(origin, str) or not isinstance(destination, str):
        raise ValueError("Origin and destination must be node ID strings")
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= 12 or not all(isinstance(p, str) for p in profiles):
        raise ValueError("Choose between one and twelve routing profiles")
    options = {key: payload[key] for key in ("soc", "reserve", "fuel_price") if key in payload}
    weights = payload.get("weights")
    if any(type(v) not in (int, float) or not isfinite(v) or abs(v) > 1_000_000 for v in options.values()):
        raise ValueError("SOC, reserve and fuel price must be numbers")
    if weights is not None:
        if not isinstance(weights, dict) or any(type(v) not in (int, float) or not isfinite(v) or abs(v) > 1_000_000 for v in weights.values()):
            raise ValueError("Weights must map objective names to numbers")
        options["weights"] = weights
    departure = payload.get("departure")
    require_width = payload.get("require_width", False)
    if type(require_width) is not bool:
        raise ValueError("require_width must be a boolean")
    if departure is not None and not isinstance(departure, str):
        raise ValueError("Departure must be an ISO date and local time")
    return Router(graph, vehicle, departure=departure, require_width=require_width).compare(
        origin, destination, profiles, **options
    )


def dashboard():
    return Path(__file__).with_name("dashboard.html").read_text().replace("__ROUTEIQ_VERSION__", __version__)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("origin")
    parser.add_argument("destination")
    parser.add_argument("--dataset", choices=DATASETS, default="synthetic")
    parser.add_argument("--vehicle", default="Compact hatchback")
    parser.add_argument("--profiles", nargs="+", default=["balanced", "fastest", "shortest"])
    parser.add_argument("--soc", type=float, default=100)
    parser.add_argument("--reserve", type=float, default=10)
    parser.add_argument("--departure")
    parser.add_argument("--require-width", action="store_true")
    args = parser.parse_args()
    print(json.dumps(recommendations(vars(args)), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
