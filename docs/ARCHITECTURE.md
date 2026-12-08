# Architecture

| ASRF component | RouteIQ implementation |
| --- | --- |
| RAEE | `data.py` converts Overpass nodes and ways into directed, identity-preserving edges. JSON or gzip caches support offline reload. |
| RIE and VIE | `intelligence.py` computes road suitability and vehicle fit. Hard restrictions remove edges before cost evaluation. |
| CIE | Lighting and nearby mapped facility nodes contribute to a contextual activity proxy. |
| EIE | Edge energy and fuel estimates use distance, assumed speed and available grades. Charging transitions use static inputs. |
| EnvIE | An environmental provider can provide evidence-backed closures and penalties. |
| DACE | `routing.py` evaluates configured objectives and optional turn costs, with non-negative search weights. |
| Recommendations and explanations | Profile optima become edge-keyed itineraries with comparative metrics. Coinciding objectives share a route. |
| Data confidence | Per-field, distance-weighted mapped, synthetic, derived, estimated and missing categories accompany each route. |

`service.py` is the common application boundary for the CLI, Flask server and FastAPI. Dataset and engine initialization is local. Each request evaluates a vehicle-specific search without changing the shared graph. Assets are distributed with the Python package.

```mermaid
flowchart TD
  A[Attributed Overpass input and optional sourced overlay] --> B[Directed graph and portable dataset]
  B --> C[Edge fit and transition restrictions]
  V[Vehicle dimensions and query-local settings] --> C
  C --> D[Road, context and consumption estimates]
  D --> E[Weighted Dijkstra or EV time and SOC labels]
  E --> F[Alternative deduplication and coverage explanations]
  F --> G[Shared service]
  G --> H[Interactive dashboard]
  G --> I[FastAPI and CLI]
```

## Release workspace and verification

The offline location index takes node names and representative road-name anchors from the bundled graph. Exact local coordinates are snapped by great-circle distance with a 500 m maximum. The map frontend uses local projected Canvas coordinates, draws the road network in one reusable path and redraws selected traces on pan or zoom. Dataset metadata is cached for the finite dataset set. A bounded JSON route request fans into the shared routing service; the offline API page reads canonical OpenAPI JSON. The dashboard fetches no remote tiles or geocoder results.

Unit fixtures test individual graph rules and optimizer objectives. Browser runs exercise the research UI. Wheel checks and dataset reconstruction protect the standalone distribution. Before hosted deployment, put the service behind a request/concurrency policy and validate the scoped dataset and licence decisions.
