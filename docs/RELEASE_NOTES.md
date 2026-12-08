# RouteIQ 1.0.0-rc.1 — Offline route workspace

The first portfolio release candidate bundles an offline Kochi road extract, browser-based route selection and comparison, a CLI, and Flask and FastAPI services. It includes vehicle constraints, shortest and fastest baselines, multiple comfort and fuel objectives, EV energy estimates, and a separate synthetic charging exercise.

- Compare routes, review the modelled trade-offs, and inspect distance-weighted road-data coverage.
- Pick endpoints on the map, search local road names, or enter coordinates directly.
- Run the software tests and rebuild the bundled datasets using the documented commands.

The software is experimental. Travel time, consumption, and suitability are estimates; the Kochi extract lacks verified charging availability, road elevation, and bundled turn-restriction relations. The synthetic station demonstrates the algorithm and is fictional.

[Quick start](../README.md) · [Known limitations](KNOWN_LIMITATIONS.md) · [Licensing and data attribution](LICENSING_AND_RELEASE.md)
