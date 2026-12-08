# Known limitations

- The Kochi graph provides no turn relations, verified chargers, or sampled elevation overlay. Rules are tested on fixtures. Legal access and physical drivability remain unverified on individual Kochi roads.
- Via-way turns, full opening-hours syntax, arrival-time-dependent schedules, full barriers, axle loads and manoeuvre-specific swept paths are outside the implemented subset.
- Unmapped road width is allowed in the default experimental search. The strict option excludes it and may disconnect otherwise plausible routes.
- The EV model lacks temperature, acceleration, real power curves and field calibration. Charging recommendations model static connectors, assumed power and discrete departure levels.
- Facility evidence is sparse and the night objective is a comfort proxy. Safety and current conditions are unmeasured.
- The dashboard provides offline road geometry and node selection. It has no address geocoder or turn-by-turn navigation.
- Toll cost, scenic value, real-time hazards and charger queues remain future research or data integrations.

Location search covers bundled road and node names. Representative anchors for long roads can be far from an intended address. Coordinate snapping selects a nearby graph node and leaves vehicle-specific feasibility to routing. Public hosting requires separate protections for request rates, concurrency and location logs.
