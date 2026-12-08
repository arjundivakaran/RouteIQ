# Routing profiles

| Profile | Objective and prerequisites |
| --- | --- |
| Shortest | Distance over feasible edges |
| Fastest | Estimated drive time |
| Balanced | Time, distance, road suitability and vehicle suitability |
| Vehicle-friendly | Vehicle fit, time, distance, surface and large direction-change penalties |
| Night comfort | Time, road suitability and mapped activity proxies |
| EV energy-efficient | Minimum estimated energy with battery reserve and no charging |
| EV charging-aware | Minimum modelled journey time with reserve and compatible static chargers where present |
| Fuel-efficient | Estimated litres for combustion profiles |
| Economic | Estimated fuel expense at the user’s fuel price. Positive constant fuel price produces the same optimum as fuel-efficient. Toll and other cost data are unavailable. |
| Comfort | Surface, grade, vehicle fit and a stronger direction-change penalty |
| Commercial | Generic commercial vehicle fit and stricter turn preferences |
| Weather-aware | Requires injecting a sourced environmental provider through the library |
| Scenic | Proposed. A scenic data model and reliable data are unavailable. |

Weights live in packaged `profiles.json`; callers can supply custom objective weights for non-EV profiles. Time-independent hard restrictions are applied across the profile set. Results display any coinciding objectives.
