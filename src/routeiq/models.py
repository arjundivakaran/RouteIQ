"""Domain models. Length in metres, mass in kilograms and energy in kWh."""
from dataclasses import dataclass, field
from math import isfinite


@dataclass(frozen=True)
class Vehicle:
    width: float = 1.75
    height: float = 1.55
    mass: float = 1350
    length: float = 4
    clearance: float = .17
    turning_radius: float = 5.1
    battery: float = 0
    consumption: float = .16
    connector: str = "CCS2"
    charge_kw: float = 60
    commercial: bool = False
    access_mode: str | None = None
    rolling_coefficient: float = .012
    drag_area: float = .72
    spec_source: str | None = None
    fuel_l_per_100km: float = 7.5

    def __post_init__(self):
        for name in ("width", "height", "mass", "length", "clearance", "turning_radius",
                     "battery", "consumption", "charge_kw", "rolling_coefficient", "drag_area", "fuel_l_per_100km"):
            value = getattr(self, name)
            if not isfinite(value) or value < 0 or (name != "battery" and value == 0):
                raise ValueError(f"Invalid vehicle {name}")


@dataclass(frozen=True)
class Node:
    lat: float
    lon: float
    elevation: float | None = None
    name: str | None = None
    max_turn_radius: float | None = None


@dataclass(frozen=True)
class Edge:
    id: str
    origin: str
    target: str
    metres: float
    tags: dict[str, str] = field(default_factory=dict)
    way_id: str | None = None
    direction: str | None = None
    barriers: list[dict[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class TurnRestriction:
    via: str
    from_way: str
    to_way: str
    tags: dict[str, str]


@dataclass(frozen=True)
class Charger:
    node: str
    connector: str
    kw: float
    source: str


@dataclass
class Graph:
    nodes: dict[str, Node]
    edges: list[Edge]
    source: dict
    chargers: list[Charger] = field(default_factory=list)
    facilities: list[tuple[float, float, str]] = field(default_factory=list)

    turns: list[TurnRestriction] = field(default_factory=list)

    def __post_init__(self):
        self.turns_at: dict[str, list[TurnRestriction]] = {}
        for restriction in self.turns:
            self.turns_at.setdefault(restriction.via, []).append(restriction)
        self.outgoing: dict[str, list[Edge]] = {node: [] for node in self.nodes}
        self.edges_by_id: dict[str, Edge] = {}
        for edge in self.edges:
            if edge.id in self.edges_by_id:
                raise ValueError(f"Duplicate edge identifier: {edge.id}")
            if edge.origin not in self.nodes or edge.target not in self.nodes:
                raise ValueError(f"Edge {edge.id} references an unknown node")
            if not isfinite(edge.metres) or edge.metres <= 0:
                raise ValueError(f"Edge {edge.id} must have positive finite length")
            self.edges_by_id[edge.id] = edge
            self.outgoing[edge.origin].append(edge)
