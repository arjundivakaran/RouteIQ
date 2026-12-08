"""Render the benchmark chart and attributed social cover (matplotlib extra)."""
import json
from pathlib import Path
from math import cos, radians

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.ticker import MultipleLocator

from routeiq.service import graph_for

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/figures"


def draw_comparison(data):
    cases = [case for case in data["kochi"] if case["vehicle"] == "Electric hatchback"]
    fig, ax = plt.subplots(figsize=(7.5, 3.5), layout="constrained")
    labels, fastest, energy = [], [], []
    for n, (a, b) in enumerate(zip(cases[::2],cases[1::2]), 1):
        labels.append(f"Kochi trip {n}")
        fastest.append(a["metrics"]["energy_kwh"])
        energy.append(b["metrics"]["energy_kwh"])
    x = range(len(labels))
    ax.bar([p-.18 for p in x], fastest, width=.32, color="#355f96", label="Fastest")
    ax.bar([p+.18 for p in x], energy, width=.32, color="#007966", label="EV energy-efficient")
    ax.set(xticks=list(x), xticklabels=labels, ylabel="Estimated battery demand (kWh)", ylim=(0,1.12))
    ax.set_title("Estimated energy by routing objective", loc="left", fontweight="bold", pad=10)
    ax.yaxis.set_major_locator(MultipleLocator(.2))
    ax.grid(axis="y", alpha=.25)
    ax.set_axisbelow(True)
    ax.legend(ncol=2, loc="upper right", frameon=False)
    ax.spines[["top","right"]].set_visible(False)
    fig.savefig(OUTPUT / "ev-comparison.svg")
    plt.close(fig)


def draw_cover(data):
    graph = graph_for("kochi")
    fig = plt.figure(figsize=(12.8,6.4), dpi=100, facecolor="#102c40")
    ax = fig.add_axes([.49,.08,.50,.84], facecolor="#102c40")
    ax.set_aspect(1/cos(radians(10)))
    ax.axis("off")
    links = {(edge.origin,edge.target) if edge.origin < edge.target else (edge.target,edge.origin)
             for edge in graph.edges}
    geometry = [[(graph.nodes[key].lon,graph.nodes[key].lat) for key in pair] for pair in sorted(links)]
    ax.add_collection(LineCollection(geometry,colors="#527181",linewidths=.39,alpha=.76))
    edge_map=graph.edges_by_id
    for profile,color in [("fastest","#ffbd75"),("balanced","#56e1c3")]:
        case=next(item for item in data["kochi"] if item["vehicle"]=="Compact hatchback" and item["profile"]==profile)
        edges=[edge_map[key] for key in case["edge_ids"]]
        nodes=[graph.nodes[edges[0].origin]]+[graph.nodes[edge.target] for edge in edges]
        ax.plot([p.lon for p in nodes],[p.lat for p in nodes],color=color,linewidth=2.75,solid_capstyle="round")
    ax.set(xlim=(76.273,76.326),ylim=(9.974,10.024))
    mark=fig.add_axes([.06,.75,.064,.13],facecolor="#102c40");mark.axis("off")
    mark.plot([.14,.43,.80,.80],[.14,.82,.47,.08],color="#56e1c3",linewidth=3.2,marker="o")
    fig.text(.064,.64,"RouteIQ",color="#f2fffb",fontsize=54,weight="bold")
    fig.text(.066,.54,"Adaptive Road Intelligence\nFramework",color="#c5dce5",fontsize=23,linespacing=1.3)
    fig.text(.066,.31,"Beyond the shortest path.\nIntelligence for every journey.",color="#56e1c3",fontsize=17,linespacing=1.4)
    fig.text(.066,.115,"CENTRAL KOCHI, KERALA",color="#c5dce5",fontsize=10,weight="bold")
    fig.text(.065,.064,"© OpenStreetMap contributors · openstreetmap.org/copyright",color="#c5dce5",fontsize=9)
    fig.savefig(OUTPUT / "routeiq-cover.png",dpi=100)
    plt.close(fig)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True,exist_ok=True)
    results = json.loads((ROOT/"experiments/results-1.0-rc1.json").read_text())
    draw_comparison(results)
    draw_cover(results)
