# API documentation

Start FastAPI with `python -m uvicorn routeiq.api:app --host 127.0.0.1 --port 8000`. OpenAPI and interactive contract exploration are available at `/docs`. The Flask adapter serves the same dashboard and JSON service endpoints.

| Method and path | Response |
| --- | --- |
| GET / | Offline dashboard HTML |
| GET /api/datasets | Available dataset identifiers |
| GET /api/map/{dataset} | Snapshot metadata, node IDs and coordinates, diagram edges, vehicles and static charger nodes |
| POST /api/routes | Distinct routes with model estimates, geometry, matched profiles, coverage and unavailable results |

```bash
curl -s http://127.0.0.1:8000/api/routes \
  -H 'Content-Type: application/json' \
  -d '{"dataset":"synthetic","origin":"A","destination":"D",
       "vehicle":"Electric hatchback","profiles":["ev-energy","ev-charging"],
       "soc":11.4,"reserve":10}'
```

Use graph node IDs from the map endpoint. Parameters include `fuel_price` in INR/L, optional `overrides` and optional non-EV `weights`. The response reports a list of `routes` and an `unavailable` map keyed by objective. It returns HTTP 200 for a valid search with no feasible itinerary, 422 for invalid input, 404 for a missing map and 503 when the search label budget is exhausted. Coverage entries map each field to fractional distance by provenance category. Estimated data are omitted as null where the model has no applicable value.

## 0.2.0 request fields

- `departure` accepts a timezone-free local ISO timestamp such as `2026-12-07T08:30`. Conditional rules use that snapshot time throughout the trip.
- `require_width` is a boolean. When true, roads without a parseable width are excluded.
- The response includes mapped lit/unlit kilometres when available, nearby facility types, an EV reserve indication and top-level restriction warnings.
- Validation failures contain `detail`. FastAPI schema failures also include sanitized `issues` with field locations.
