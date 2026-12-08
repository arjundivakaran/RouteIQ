"""Road, vehicle, context, energy and environmental edge models."""
from dataclasses import dataclass
from math import atan2, cos, degrees, isfinite, radians, sin
import re
from typing import Protocol

from .data import metres
from .models import Edge, Graph, Node, Vehicle
from .restrictions import PUBLIC, access_allowed, direction_allowed, modes, possibilities

WIDTH = re.compile(r"^([0-9]+(?:\.[0-9]+)?)\s*(m|km/h|kmh|mph|t|kg)?$")
FEET = re.compile(r"^([0-9]+)'\s*([0-9]*)\"?$")
SPEEDS = {"motorway": 70, "trunk": 55, "primary": 45, "secondary": 40,
          "tertiary": 35, "residential": 25, "service": 15, "track": 12, "living_street": 12}
SURFACES = {"asphalt": 1., "concrete": .9, "paved": .85, "paving_stones": .65,
            "compacted": .5, "gravel": .35, "unpaved": .3, "ground": .25, "dirt": .2, "sand": .1}


def quantity(raw: str | None, kind: str) -> float | None:
    if not raw:
        return None
    result = []
    factors = {"length": {None: 1, "m": 1}, "speed": {None: 1, "km/h": 1, "kmh": 1, "mph": 1.609344},
               "mass": {None: 1000, "t": 1000, "kg": 1}}
    for part in raw.lower().split(";"):
        part = part.strip()
        match = WIDTH.fullmatch(part)
        feet = FEET.fullmatch(part) if kind == "length" else None
        if feet:
            result.append((12 * int(feet[1]) + int(feet[2] or 0)) * .0254)
        elif match and match[2] in factors[kind]:
            result.append(float(match[1]) * factors[kind][match[2]])
    return min(result) if result and all(isfinite(v) and v > 0 for v in result) else None


@dataclass(frozen=True)
class Environment:
    """A provider emits an evidence-backed closure or a dimensionless penalty."""
    closed: bool = False
    penalty: float = 0
    source: str | None = None

    def __post_init__(self):
        if not 0 <= self.penalty <= 1 or ((self.closed or self.penalty) and not self.source):
            raise ValueError("Environmental effects require a source and a penalty in [0, 1]")


class EnvironmentalProvider(Protocol):
    def __call__(self, edge: Edge) -> Environment: ...


@dataclass(frozen=True)
class Assessment:
    seconds: float
    arsi: float
    vsi: float
    cai: float | None
    energy: float
    fuel: float
    grade: float | None
    narrow: bool | None
    coverage: dict[str, str]
    hazard: float


def drive_energy(vehicle, length, speed, rise, surface=1.):
    """Steady-speed electrical draw in kWh, with capped regenerative credit."""
    gravity = 9.80665
    efficiency = .88
    drag = .5 * 1.225 * vehicle.drag_area
    rolling = vehicle.mass * gravity * vehicle.rolling_coefficient
    reference = (rolling + drag * (40 / 3.6)**2) / (3600 * efficiency)
    residual = max(0, vehicle.consumption - reference) * length / 1000
    traction = ((rolling * (1 + .35 * (1 - surface)) + drag * speed**2) * length
                + vehicle.mass * gravity * rise)
    regen = min(.55 * max(0, -traction), 25_000 * length / speed) / 3_600_000
    return max(0, residual + max(0, traction) / (3_600_000 * efficiency) - regen)


def charge_minutes(added_from, target, capacity, rate):
    """Apply a fixed high-SOC taper and an overhead per charging session."""
    tapered = max(0, target - max(added_from, .8 * capacity))
    return 5 + (target - added_from + tapered) * 60 / (.92 * rate)


DIMENSION_TAGS = ("maxwidth", "maxheight", "maxlength", "maxweight")


def dimensions_allowed(tags, vehicle, departure):
    if not any(tag.startswith(DIMENSION_TAGS) for tag in tags):
        return True
    for key, kind, size in (("maxwidth", "length", vehicle.width), ("maxheight", "length", vehicle.height),
                            ("maxlength", "length", vehicle.length), ("maxweight", "mass", vehicle.mass)):
        if key in {"maxwidth", "maxheight"}:
            physical = quantity(tags.get(key + ":physical"), kind)
            if physical is not None and size > physical:
                return False
        modal = tuple(f"{key}:{mode}" for mode in modes(vehicle)) + (key,)
        for value in possibilities(tags, modal, departure):
            limit = quantity(value, kind)
            if limit is not None and size > limit:
                return False
            if limit is None and value not in {None, "none", "default", "unsigned"} and any(
                tag + ":conditional" in tags for tag in modal
            ):
                return False
    return True


def assess(graph: Graph, edge: Edge, vehicle: Vehicle, environment: Environment,
           nearby: frozenset[str] = frozenset(), departure=None, require_width=False) -> Assessment | None:
    tags = edge.tags
    if environment.closed or not direction_allowed(edge, vehicle, departure) or not access_allowed(tags, vehicle, departure):
        return None
    for barrier in edge.barriers:
        if not access_allowed(barrier, vehicle, departure):
            return None
        if barrier.get("barrier") == "height_restrictor":
            if not any(quantity(barrier.get(key), "length") is not None
                       for key in ("maxheight", "maxheight:physical")):
                return None
        else:
            keys = (*modes(vehicle), "access")
            if not possibilities(barrier, keys, departure, "__unknown__") <= PUBLIC:
                return None
        if not dimensions_allowed(barrier, vehicle, departure):
            return None
    width = quantity(tags.get("width"), "length")
    if (width is None and require_width) or (width is not None and vehicle.width > width):
        return None
    if not dimensions_allowed(tags, vehicle, departure):
        return None
    speed_tag = quantity(tags.get("maxspeed"), "speed")
    kmh = min(speed_tag or 130, SPEEDS.get(tags.get("highway"), 30))
    speed = kmh / 3.6
    a, b = graph.nodes[edge.origin], graph.nodes[edge.target]
    grade = None if a.elevation is None or b.elevation is None else (b.elevation - a.elevation) / edge.metres
    surface = SURFACES.get(tags.get("surface"))
    narrow = None if width is None else width < vehicle.width + 1
    width_score = .5 if width is None else min(1, (width - vehicle.width) / 1.5)
    surface_score = .5 if surface is None else surface
    slope_score = .5 if grade is None else max(0, 1 - abs(grade) / .15)
    arsi = .6 * surface_score + .4 * slope_score
    clearance_penalty = max(0, 1 - vehicle.clearance / .20) * (1 - surface_score)
    vsi = .65 * width_score + .25 * surface_score + .1 * (1 - clearance_penalty)
    lighting = {"yes": 1., "no": 0.}.get(tags.get("lit"))
    # Facility presence adds limited evidence. It cannot replace observed lighting.
    cai = (.8 * lighting + .2 if nearby else lighting) if lighting is not None else (.55 if nearby else None)
    km = edge.metres / 1000
    rise = (grade or 0) * edge.metres
    hill = vehicle.mass * 9.80665 * rise / 3_600_000
    energy = drive_energy(vehicle, edge.metres, speed, rise, surface_score)
    fuel = vehicle.fuel_l_per_100km / 100 * km * (.85 + .15 * (kmh / 45)**2) + max(0, hill) / (8.9 * .25)
    def direct(value):
        if value is None:
            return "missing"
        return "synthetic" if graph.source["kind"] == "synthetic" else "mapped"

    coverage = {"width": direct(width), "surface": direct(surface), "lighting": direct(lighting),
                "elevation": "derived" if grade is not None else "missing",
                "facilities": "derived" if nearby else "missing",
                "access_tags": direct(next((tags[k] for k in (*modes(vehicle), "access") if k in tags), None)),
                "posted_dimension_limits": direct(next((tags[k] for k in ("maxwidth", "maxheight", "maxweight") if k in tags), None)),
                "speed": direct(speed_tag) if speed_tag is not None else "estimated",
                "length": "derived"}
    return Assessment(edge.metres / speed, arsi, vsi, cai, energy, fuel, grade, narrow,
                      coverage, environment.penalty)


def facility_indicator(graph: Graph, node: Node) -> frozenset[str]:
    # Cheap bounding check before distance. An empty result means no evidence.
    return frozenset(kind for lat, lon, kind in graph.facilities
                     if abs(lat - node.lat) < .002 and abs(lon - node.lon) < .002
                     and metres(node, Node(lat, lon)) < 150)


def bearing(a: Node, b: Node) -> float:
    lat1, lat2, delta = map(radians, (a.lat, b.lat, b.lon - a.lon))
    return degrees(atan2(sin(delta) * cos(lat2),
                         cos(lat1) * sin(lat2) - sin(lat1) * cos(lat2) * cos(delta)))
