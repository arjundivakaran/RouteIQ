"""Emit reproducible scenario, sensitivity, runtime and allocation results as JSON."""
import argparse
import json
import platform
from statistics import median
from math import ceil
from pathlib import Path
from time import perf_counter
import tracemalloc

from routeiq.data import catalog
from routeiq.models import Edge, Graph, Node, TurnRestriction
from routeiq.routing import Router, PROFILES
from routeiq.service import graph_for

KOCHI = [
    ("9375966718", "5880734719"),
    ("5880734719", "11199511860"),
    ("11199511860", "5517982861"),
]
METRICS = ("distance_km", "drive_minutes", "journey_minutes", "arsi", "vsi", "cai", "narrow_km",
           "sharp_direction_changes", "estimated_fuel_l", "estimated_fuel_cost_inr", "energy_kwh", "arrival_soc", "coverage", "charges",
           "mapped_lit_km", "mapped_unlit_km", "nearby_facility_types", "estimated_reserve_met")


def measure(graph, vehicle, origin, destination, profile, repetitions, vehicle_name=None, trace=False, **options):
    times = []
    for _ in range(repetitions):
        start = perf_counter()
        result = Router(graph, vehicle).route(origin, destination, profile, **options)
        times.append((perf_counter() - start) * 1000)
    peak = None
    if trace:
        tracemalloc.start()
        Router(graph, vehicle).route(origin, destination, profile, **options)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    return {
        "vehicle": vehicle_name, "profile": profile, "origin": origin, "destination": destination, "options": options,
        "median_ms": round(median(times), 3), "samples_ms": [round(t, 3) for t in times],
        "p95_ms_empirical": round(sorted(times)[ceil(.95 * len(times)) - 1], 3),
        "traced_peak_mib": None if peak is None else round(peak / 2**20, 3),
        "metrics": None if result is None else {key: result[key] for key in METRICS},
        "edge_ids": None if result is None else result["edge_ids"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--trace-memory", action="store_true", help="Trace allocations on all cases in separate searches")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    kochi, lab = graph_for("kochi"), graph_for("synthetic")
    compact, ev = (catalog()[name] for name in ("Compact hatchback", "Electric hatchback"))
    vehicles = catalog()
    comparisons = {
        "Compact hatchback": ("shortest", "fastest", "balanced", "vehicle-friendly", "night-comfort", "comfort", "fuel-efficient", "economic"),
        "Full-size SUV": ("fastest", "vehicle-friendly"),
        "Delivery van": ("fastest", "commercial"),
        "Electric hatchback": ("fastest", "ev-energy"),
    }
    road = [measure(kochi, vehicles[name], *pair, profile, args.repeat, vehicle_name=name,
                    trace=args.trace_memory or (pair == KOCHI[0] and name == "Compact hatchback" and profile in {"fastest", "vehicle-friendly"}))
            for pair in KOCHI for name, profiles in comparisons.items() for profile in profiles]
    scenarios = [(compact, "shortest", {}), (compact, "fastest", {}), (ev, "ev-energy", {}),
                 (ev, "ev-energy", {"soc": 11.4}), (ev, "ev-charging", {"soc": 11.4})]
    simulation = [measure(lab, vehicle, "A", "D", profile, args.repeat,
                          vehicle_name="Electric hatchback" if vehicle.battery else "Compact hatchback", **options)
                  for vehicle, profile, options in scenarios]
    sensitivity = []
    for weight in (0, 1, 2, 4):
        objective = {**PROFILES["night-comfort"], "context": weight}
        sensitivity.append(measure(kochi, compact, *KOCHI[0], "night-comfort", args.repeat, vehicle_name="Compact hatchback", weights=objective))
    rule_nodes = {key: Node(10 + y, 76 + x) for key, x, y in (
        ("A", 0, 0), ("B", .001, 0), ("C", .002, 0), ("D", .002, .001)
    )}
    rule_graph = Graph(rule_nodes, [
        Edge("ab", "A", "B", 110, way_id="10"), Edge("bc", "B", "C", 110, way_id="20"),
        Edge("bd", "B", "D", 160, way_id="30"), Edge("dc", "D", "C", 110, way_id="40")
    ], {"kind":"synthetic"}, turns=[TurnRestriction("B","10","20",{"restriction":"no_straight_on"})])
    restricted = measure(rule_graph, compact, "A", "C", "shortest", args.repeat, vehicle_name="Compact hatchback")
    cpu = platform.processor() or platform.machine()
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    print(json.dumps({"python": platform.python_version(), "platform": platform.platform(), "cpu": cpu,
                      "repetitions": args.repeat, "osm_source": kochi.source,
                      "kochi": road, "synthetic": simulation, "night_sensitivity": sensitivity, "synthetic_turn_restriction": restricted}, indent=2))


if __name__ == "__main__":
    main()
