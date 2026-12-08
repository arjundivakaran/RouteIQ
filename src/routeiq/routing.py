"""DACE, edge-preserving Dijkstra and explainable route recommendations."""
from collections import defaultdict
from dataclasses import asdict, dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
import json
from math import isfinite
from pathlib import Path

from .intelligence import Environment, assess, bearing, charge_minutes, facility_indicator
from .restrictions import parse_departure, turn_allowed
from .models import Edge, Graph, Vehicle

PROFILES = json.loads(Path(__file__).with_name("profiles.json").read_text())
EV = {"ev-energy", "ev-charging"}
BASELINE = ("shortest", "fastest", "balanced", "vehicle-friendly", "night-comfort",
            "fuel-efficient", "economic", "comfort")


def available_profiles(vehicle, environmental=False):
    profiles = list(BASELINE)
    if vehicle.battery:
        profiles = [p for p in profiles if p not in {"economic", "fuel-efficient"}]
        profiles.extend(("ev-energy", "ev-charging"))
    if vehicle.commercial:
        profiles.append("commercial")
    if environmental:
        profiles.append("weather-aware")
    return profiles


@dataclass(frozen=True, eq=False)
class Label:
    node: str
    cost: float
    remaining: float
    parent: "Label | None" = None
    edge: Edge | None = None
    charge: dict | None = None
    arrival_edge: Edge | None = None


class RoutingLimit(RuntimeError):
    """The configured label budget was exceeded before optimality was established."""


class Router:
    def __init__(self, graph: Graph, vehicle: Vehicle, environmental_provider=None, *,
                 departure=None, require_width=False):
        self.graph = graph
        self.vehicle = vehicle
        self.environment = environmental_provider
        self.departure = parse_departure(departure)
        self.require_width = require_width
        self.edges = graph.edges_by_id
        self.transition_nodes = set(graph.turns_at) | {
            key for key, node in graph.nodes.items() if node.max_turn_radius is not None
        }
        self.facility = lru_cache(maxsize=None)(
            lambda node: facility_indicator(graph, graph.nodes[node])
        )
        self._evaluations = {}

    def assess(self, edge_id: str, origin: str):
        if edge_id not in self._evaluations:
            edge = self.edges[edge_id]
            environment = self.environment(edge) if self.environment else Environment()
            self._evaluations[edge_id] = assess(
                self.graph, edge, self.vehicle, environment, self.facility(origin),
                self.departure, self.require_width
            )
        return self._evaluations[edge_id]

    def available_profiles(self):
        return available_profiles(self.vehicle, self.environment is not None)

    @staticmethod
    def cost(edge, assessment, weights, fuel_price):
        t = assessment.seconds
        components = {
            "time": t, "distance": edge.metres / 10, "road": t * (1 - assessment.arsi),
            "vehicle": t * (1 - assessment.vsi),
            "context": t * (1 - (assessment.cai if assessment.cai is not None else .35)),
            "energy": assessment.energy, "fuel": assessment.fuel,
            "fuel_cost": assessment.fuel * fuel_price, "environment": t * assessment.hazard,
        }
        total = sum(weight * components[key] for key, weight in weights.items())
        if not isfinite(total):
            raise ValueError("Vehicle or objective inputs exceed numeric limits")
        return total

    def route(self, origin, destination, profile, soc=100., reserve=10., fuel_price=100., weights=None):
        if origin not in self.graph.nodes or destination not in self.graph.nodes:
            raise ValueError("Origin and destination must be road node IDs")
        if profile not in self.available_profiles():
            raise ValueError(f"Profile {profile} is unavailable for this vehicle or dataset")
        if not (0 <= reserve <= 100 and 0 <= soc <= 100 and isfinite(fuel_price) and fuel_price > 0):
            raise ValueError("Invalid state of charge, reserve or fuel price")
        objective = PROFILES[profile] if weights is None else weights
        allowed = set().union(*(p.keys() for p in PROFILES.values()))
        if (not objective or not set(objective) <= allowed
                or any(not isfinite(v) or v < 0 for v in objective.values()) or not any(objective.values())):
            raise ValueError("Weights must be non-negative, finite and include a positive objective")
        canonical_economy = profile == "economic" and weights is None
        if canonical_economy:
            objective = PROFILES["fuel-efficient"]
        if profile in EV and weights is not None:
            raise ValueError("EV profiles use fixed energy or journey-time objectives")
        turn_weight = {"vehicle-friendly": 8., "comfort": 14., "commercial": 12.}.get(profile, 0.)
        capacity = self.vehicle.battery
        initial = capacity * soc / 100
        floor = capacity * reserve / 100
        charging = profile == "ev-charging"
        if profile in EV and initial < floor:
            return None
        stations = defaultdict(list)
        if charging:
            for station in self.graph.chargers:
                if station.connector.casefold() == self.vehicle.connector.casefold() and station.kw > 0:
                    stations[station.node].append(station)
        # A single shortest-energy label suffices for the energy objective.
        # Time-optimal EV routing retains Pareto labels over elapsed time and SOC.
        serial = count()
        start = Label(origin, 0., initial)
        queue = [(0., next(serial), start)]
        def state(label):
            incoming = label.edge or label.arrival_edge
            if incoming is None:
                return label.node, None
            if label.node in self.graph.turns_at:
                return label.node, incoming.id
            if turn_weight or self.graph.nodes[label.node].max_turn_radius is not None:
                return label.node, incoming.origin
            return label.node, None

        frontier = defaultdict(list, {state(start): [start]})

        def offer(label):
            labels = frontier[state(label)]
            if any(old.cost <= label.cost and (not charging or old.remaining >= label.remaining - 1e-10)
                   for old in labels):
                return
            labels[:] = [old for old in labels if not (
                label.cost <= old.cost and (not charging or label.remaining >= old.remaining - 1e-10))]
            labels.append(label)
            if not isfinite(label.cost) or not isfinite(label.remaining):
                raise ValueError("Vehicle or objective inputs exceed numeric limits")
            sequence = next(serial)
            if sequence >= 500_000:
                raise RoutingLimit("Search exceeded 500,000 labels. Choose a smaller region or the EV energy profile.")
            heappush(queue, (label.cost, sequence, label))

        while queue:
            _, _, current = heappop(queue)
            if current not in frontier[state(current)]:
                continue
            if current.node == destination:
                result = self.summarize(current, profile, fuel_price, floor)
                if canonical_economy:
                    result["objective_cost"] *= fuel_price
                return result
            incoming = current.edge or current.arrival_edge
            check_transition = incoming is not None and current.node in self.transition_nodes
            for edge in self.graph.outgoing[current.node]:
                if check_transition and not self.transition_allowed(incoming, edge):
                    continue
                evaluation = self.assess(edge.id, edge.origin)
                if evaluation is None:
                    continue
                remaining = current.remaining - evaluation.energy
                if profile in EV and remaining < floor - 1e-10:
                    continue
                price = self.cost(edge, evaluation, objective, fuel_price)
                if turn_weight and incoming:
                    angle = self.turn_angle(incoming.origin, edge.origin, edge.target)
                    threshold = 50 if self.vehicle.turning_radius >= 6 else 65
                    if angle >= threshold:
                        price += turn_weight * angle / 90
                offer(Label(edge.target, current.cost + price, remaining, current, edge))
            for charger in stations[current.node]:
                rate = min(charger.kw, self.vehicle.charge_kw)
                for percent in range(10, 101, 10):
                    target = capacity * percent / 100
                    if target <= current.remaining + 1e-10:
                        continue
                    minutes = charge_minutes(current.remaining, target, capacity, rate)
                    stop = {**asdict(charger), "minutes": minutes, "departure_soc": percent,
                            "added_kwh": target - current.remaining}
                    offer(Label(current.node, current.cost + minutes * 60, target, current, charge=stop, arrival_edge=incoming))
        return None

    def transition_allowed(self, incoming, outgoing):
        node = self.graph.nodes[outgoing.origin]
        if node.max_turn_radius is not None and self.vehicle.turning_radius > node.max_turn_radius:
            if self.turn_angle(incoming.origin, outgoing.origin, outgoing.target) >= 30:
                return False
        return all(turn_allowed(rule, incoming, outgoing, self.vehicle, self.departure)
                   for rule in self.graph.turns_at.get(outgoing.origin, ()))

    def turn_angle(self, a, b, c):
        nodes = self.graph.nodes
        before = bearing(nodes[a], nodes[b])
        after = bearing(nodes[b], nodes[c])
        return abs((after - before + 180) % 360 - 180)

    def summarize(self, end, profile, fuel_price, reserve_kwh):
        path, stops = [], []
        current = end
        while current.parent is not None:
            if current.edge is not None:
                path.append(current.edge)
            if current.charge is not None:
                stops.append(current.charge)
            current = current.parent
        path.reverse()
        stops.reverse()
        ids = [current.node] + [edge.target for edge in path]
        points = [self.graph.nodes[node] for node in ids]
        values = [self.assess(edge.id, edge.origin) for edge in path]
        distance = sum(edge.metres for edge in path)
        totals = defaultdict(lambda: defaultdict(float))
        for edge, assessment in zip(path, values):
            for field, status in assessment.coverage.items():
                totals[field][status] += edge.metres
        coverage = {field: {status: length / distance for status, length in statuses.items()}
                    for field, statuses in totals.items()}

        def average(field):
            known = [(edge.metres, getattr(a, field)) for edge, a in zip(path, values)
                     if getattr(a, field) is not None]
            return sum(m * v for m, v in known) / sum(m for m, _ in known) if known else None

        bearings = [bearing(a, b) for a, b in zip(points, points[1:])]
        angles = [abs((b - a + 180) % 360 - 180) for a, b in zip(bearings, bearings[1:])]
        turns = sum(angle >= (50 if self.vehicle.turning_radius >= 6 else 65) for angle in angles)
        minutes = sum(a.seconds for a in values) / 60
        ev = self.vehicle.battery > 0
        fuel = sum(a.fuel for a in values) if not ev else None
        arrival = 100 * end.remaining / self.vehicle.battery if ev else None
        lit = sum(e.metres for e in path if e.tags.get("lit") == "yes")
        unlit = sum(e.metres for e in path if e.tags.get("lit") == "no")
        context_types = sorted(set().union(*(self.facility(e.origin) for e in path)))
        narrow = sum(e.metres for e, a in zip(path, values) if a.narrow)
        known_width = any(a.narrow is not None for a in values)
        return {
            "profiles": [profile], "node_ids": ids, "edge_ids": [e.id for e in path],
            "coordinates": [[p.lon, p.lat] for p in points], "distance_km": distance / 1000,
            "drive_minutes": minutes, "journey_minutes": minutes + sum(s["minutes"] for s in stops),
            "arsi": average("arsi"), "vsi": average("vsi"), "cai": average("cai"),
            "narrow_km": narrow / 1000 if known_width else None,
            "mapped_lit_km": lit / 1000 if lit or unlit else None,
            "mapped_unlit_km": unlit / 1000 if lit or unlit else None,
            "nearby_facility_types": context_types,
            "sharp_direction_changes": turns, "energy_kwh": sum(a.energy for a in values) if ev else None,
            "arrival_soc": arrival if arrival is None or arrival >= 0 else None,
            "estimated_fuel_l": fuel, "estimated_fuel_cost_inr": fuel * fuel_price if fuel is not None else None,
            "known_ascent_m": (sum(max(0, a.grade * e.metres) for e, a in zip(path, values)
                                   if a.grade is not None) if any(a.grade is not None for a in values) else None),
            "charges": stops, "coverage": coverage, "objective_cost": end.cost,
            "estimated_direct_battery_feasible": end.remaining >= 0 if ev and not stops else None,
            "estimated_reserve_met": end.remaining >= reserve_kwh - 1e-10 if ev else None,
        }

    def compare(self, origin, destination, profiles, **options):
        results, unavailable = {}, {}
        for profile in dict.fromkeys(profiles):
            result = self.route(origin, destination, profile, **options)
            if result is None:
                unavailable[profile] = "No route satisfies the currently modelled constraints"
                if profile == "ev-charging" and not any(
                    c.connector.casefold() == self.vehicle.connector.casefold() for c in self.graph.chargers
                ):
                    unavailable[profile] += ". The snapshot lists no compatible static charger."
                continue
            key = (tuple(result["edge_ids"]), tuple((s["node"], s["departure_soc"], s["kw"], s["source"]) for s in result["charges"]))
            if key in results:
                results[key]["profiles"].append(profile)
                results[key]["objective_costs"][profile] = result["objective_cost"]
            else:
                result["objective_costs"] = {profile: result.pop("objective_cost")}
                results[key] = result
        routes = list(results.values())
        baseline = next((r for r in routes if "fastest" in r["profiles"]), routes[0] if routes else None)
        for route in routes:
            route["recommended"] = route is routes[0]
            reasons = []
            if route["recommended"]:
                reasons.append(f"Best feasible itinerary for the first available objective: {route['profiles'][0]}.")
            if len(route["profiles"]) > 1:
                reasons.append("These objectives selected the same road and charging itinerary.")
            if route is baseline:
                reasons.append("Reference route for this comparison.")
            else:
                for field, label, unit in (("distance_km", "distance", "km"),
                                           ("journey_minutes", "journey time", "min"),
                                           ("narrow_km", "mapped narrow-road exposure", "km"),
                                           ("mapped_lit_km", "mapped lit road", "km"),
                                           ("mapped_unlit_km", "mapped unlit road", "km"),
                                           ("arsi", "road suitability score", "points"),
                                           ("vsi", "vehicle suitability score", "points"),
                                           ("sharp_direction_changes", "sharp direction changes", "turns"),
                                           ("energy_kwh", "estimated battery use", "kWh"),
                                           ("estimated_fuel_cost_inr", "estimated fuel cost", "INR")):
                    if field == "narrow_km" and any(
                        not path["coverage"].get("width") or path["coverage"]["width"].get("missing", 0) == 1
                        for path in (route, baseline)
                    ):
                        continue
                    if route[field] is not None and baseline[field] is not None:
                        delta = route[field] - baseline[field]
                        if abs(delta) >= .01:
                            reasons.append(f"{delta:+.2f} {unit} {label} relative to the reference.")
            if route["coverage"] and any(v.get("missing", 0) > 0 for v in route["coverage"].values()):
                reasons.append("Some road attributes are missing. See distance-weighted coverage.")
            if "night-comfort" in route["profiles"]:
                missing = route["coverage"].get("lighting", {}).get("missing", 0)
                reasons.append(f"Lighting is unknown for {missing:.0%} of this itinerary. Mapped context describes travel conditions." if route["distance_km"] else "This itinerary has no road segments to assess.")
            if {"economic", "fuel-efficient"}.issubset(route["profiles"]):
                reasons.append("A uniform fuel price gives the same ordering as estimated fuel volume.")
            route["explanations"] = reasons
        return {"source": self.graph.source, "routes": routes, "unavailable": unavailable,
                "restriction_warnings": self.restriction_warnings()}

    def restriction_warnings(self):
        warnings = ["An unmapped access tag or physical limit leaves road access unverified."]
        if self.graph.source.get("kind") == "osm":
            warnings.append("Turn-restriction coverage depends on relations delivered with the snapshot. Via-way relations are unsupported.")
        if self.departure is None:
            warnings.append("No departure time supplied. Applicable unresolved prohibitions are applied conservatively.")
        else:
            warnings.append("Conditional rules use the supplied local departure time for the entire route. Recheck rules at arrival.")
        return warnings
