"""Create a clearly synthetic network to exercise elevation and charging."""
import argparse
from pathlib import Path

from .data import save
from .models import Charger, Edge, Graph, Node


def synthetic() -> Graph:
    nodes = {
        "A": Node(9.98, 76.29, 5, "Origin"),
        "B": Node(9.98, 76.302, 75, "Hill road"),
        "C": Node(9.992, 76.303, 11, "Charging plaza"),
        "D": Node(9.98, 76.32, 8, "Destination"),
        "E": Node(9.991, 76.316, 9, "Main road"),
    }
    edges = []

    def pair(a, b, length, **tags):
        for start, end in ((a, b), (b, a)):
            edges.append(Edge(f"{start}-{end}", start, end, length, tags))

    pair("A", "B", 1400, highway="residential", width="1.9", surface="gravel", lit="no")
    pair("B", "D", 2300, highway="residential", width="2.3", surface="gravel", lit="no")
    pair("A", "C", 1950, highway="primary", width="7", surface="asphalt", lit="yes", maxspeed="45")
    pair("C", "E", 1700, highway="primary", width="7", surface="asphalt", lit="yes", maxspeed="45")
    pair("E", "D", 1470, highway="primary", width="7", surface="asphalt", lit="yes", maxspeed="45")
    return Graph(nodes, edges, {"kind": "synthetic", "label": "Synthetic charging and road scenario"},
                 [Charger("C", "CCS2", 50, "Synthetic scenario")],
                 [(nodes["C"].lat, nodes["C"].lon, "fuel")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    save(synthetic(), parser.parse_args().output)
