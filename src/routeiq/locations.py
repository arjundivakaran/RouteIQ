"""Bounded offline place lookup over routable graph nodes."""
from math import isfinite

from .data import metres
from .models import Node

MAX_SNAP_METRES = 500


class Locations:
    def __init__(self, graph):
        self.nodes = graph.nodes
        road_nodes = {}
        for edge in graph.edges:
            if name := edge.tags.get("name"):
                road_nodes.setdefault(name, set()).update((edge.origin, edge.target))
        self.places = sorted([
            (point.name, key) for key, point in self.nodes.items() if point.name
        ] + [
            (name, min(keys, key=lambda key: (metres(self.nodes[key], center), key)))
            for name, keys in road_nodes.items()
            for center in [Node(sum(self.nodes[key].lat for key in sorted(keys)) / len(keys),
                                sum(self.nodes[key].lon for key in sorted(keys)) / len(keys))]
        ], key=lambda item: (item[0].casefold(), item[1]))

    def describe(self, key, name=None, distance=None):
        point = self.nodes[key]
        return {"id": key, "label": name or point.name or f"{point.lat:.5f}, {point.lon:.5f}",
                "lat": point.lat, "lon": point.lon, "snap_metres": distance}

    def search(self, query):
        query = query.strip()
        if len(query) > 160:
            raise ValueError("Enter a location of at most 160 characters")
        if not query:
            return []
        if query in self.nodes:
            return [self.describe(query)]
        if "," in query:
            parts = query.split(",")
            if len(parts) == 2:
                try:
                    lat, lon = map(float, parts)
                except ValueError:
                    pass
                else:
                    return [self.snap(lat, lon)]
        search = query.casefold()
        matches = ((name, key) for name, key in self.places if search in name.casefold())
        unique = {}
        for name, key in matches:
            unique.setdefault((name.casefold(), key), self.describe(key, name))
            if len(unique) == 8:
                break
        return list(unique.values())

    def snap(self, lat, lon):
        if not (isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Enter coordinates as latitude, longitude")
        query = Node(lat, lon)
        distance, key = min((metres(query, point), key) for key, point in self.nodes.items())
        if distance > MAX_SNAP_METRES:
            raise ValueError("No road node within 500 m of these coordinates")
        return self.describe(key, distance=round(distance, 1))
