# Routing algorithms and objectives

The directed graph uses road nodes and identity-bearing edges. Parallel edges and travel directions are preserved. A route minimizes the sum of nonnegative edge terms and, when applicable, nonnegative turn or charging penalties, subject to the model's legal, dimensional and energy constraints.

| Objective term | Units and treatment |
| --- | --- |
| Distance | Edge length in metres divided by 10 m/s for time-equivalent weighting. |
| Time | Distance divided by estimated speed, with mapped speed caps when available. |
| Road / vehicle / context | The edge time multiplied by one minus the corresponding suitability index. Missing context uses the documented fallback. |
| EV energy | kWh drawn from the battery after drivetrain, gradient and recovery assumptions. |
| Fuel | Litres estimated from reference L/100 km, speed and positive climb. |
| Economy | Uniform price in INR/L times litres. The default search uses identical ordering to fuel-efficient. |
| Environment | Edge travel time times a dimensionless provider penalty, when the core is configured with environmental data. |

Per-profile nonnegative weights in `profiles.json` combine these terms. Non-EV searches use Dijkstra over the supported finite state. At mapped via-node restrictions, state includes the incoming edge. When only turn geometry matters, the previous node is sufficient. This gives an exact minimum of the implemented objective when search finishes without limits. A static departure snapshot is used for supported conditions. No A* heuristic is used in RouteIQ.

Charging adds a nondominated frontier over arrival time and available energy for each state. Stops retain incoming-road history. The battery reserve is enforced per transition. Charge choices use ten-percentage-point targets, station and car power limits, taper, efficiency and overhead. The optimum is within this discrete charging model and budget. Worst-case frontier size can grow rapidly with network and resource state. For basic Dijkstra, heap search scales as (O((V+E) \log V)) for a simple sparse graph; turn states and repeated labels expand that graph.

The route summary reports actual model terms, observed distance shares and selected and reference routes. Identical edge chains and charging stops are grouped. Full definitions are in [mathematical models](MATHEMATICAL_MODELS.md), [restrictions](ROAD_RESTRICTIONS.md) and [EV equations](EV_INTELLIGENCE.md).
