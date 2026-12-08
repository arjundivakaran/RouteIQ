# Technical interview preparation

| Question | Answer |
| --- | --- |
| Why build RouteIQ? | Different objectives and vehicle constraints can alter the best route. The tool exposes those trade-offs instead of hiding them behind one score. |
| Why Dijkstra? | The supported objectives use nonnegative edge and turn weights. Dijkstra works without an admissible heuristic and preserves the optimum for the supported search state. |
| How is multi-objective routing implemented? | Each profile defines a scalar combination. We generate separate optima and deduplicate identical edge chains and charging itineraries. |
| Why retain the incoming edge? | Two arrivals at one node can have different permitted turns. The previous way and directed edge define the restriction state. |
| What happens with an unknown width? | The model reports unknown coverage and uses its documented fallback. The optional policy excludes unknown widths and can disconnect a route. |
| How is energy modelled? | Use grade work, rolling resistance and aerodynamic drag, add calibrated residual demand, account for drivetrain loss and cap recovery. Grade is zero in calculation where elevation is missing, with uncertainty reported. |
| Why are EV labels different? | Earlier arrival with less energy is not always better. Retain time/SOC nondominated states, use discrete charge targets and enforce a reserve. |
| Are cheapest and fuel-efficient separate optima? | With one positive uniform price, they have identical rankings. The same route is grouped and its price is computed in INR. |
| What did performance work change? | Reused the edge index and skipped unnecessary rule lookup. The matched benchmark retained all 33 paths and improved median case latency by about 30% on one host. |
| What is unvalidated? | Modelled travel and energy, live charger access and field road safety. Tests establish software behaviour. Field logs and better overlays are next. |
| How could routing misbehave in reality? | A referenced restriction may be missing, a condition may change during travel, or a map's phone-sized scale may obscure a disconnected road. Live or field-verified sources and temporal state would address these. |
