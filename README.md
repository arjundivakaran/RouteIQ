# <img src="src/routeiq/static/logo.svg" width="34" alt=""> RouteIQ — Adaptive Road Intelligence Framework

**Beyond the shortest path. Intelligence for every journey.**

RouteIQ is an offline routing and research application for comparing estimated travel time, distance, vehicle fit, road conditions, fuel and EV energy on a directed road network. It develops the ALL MAP academic concept and relevant ASRF routing ideas into a standalone Python package, map workspace and JSON API.

A route optimized for speed may use roads with different mapped characteristics or estimated fuel demand. RouteIQ makes those trade-offs inspectable, keeps known restrictions outside the scoring function, and reports data gaps alongside estimates.

**Status** · 1.0.0-rc.1 experimental software release candidate.

![RouteIQ workspace comparing three trips through central Kochi](docs/screenshots/kochi-route-comparison.png)

Kochi map © OpenStreetMap contributors, ODbL. [Map attribution](https://www.openstreetmap.org/copyright)

## Start locally

Python 3.10 or newer. From the RouteIQ directory:

```bash
python3 -m venv .venv
mkdir -p .tmp
source .venv/bin/activate
TMPDIR="$PWD/.tmp" PIP_CACHE_DIR="$PWD/.pip-cache" python -m pip install -r requirements.txt
python -m uvicorn routeiq.api:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000** for the workspace and **http://127.0.0.1:8000/docs** for the offline API reference. The Flask companion starts with `python -m flask --app routeiq.web run --host 127.0.0.1 --port 8000`. Run one server at a time per port.

Load **Sample trip**, choose a local road suggestion or coordinates, or pick endpoints on the map. Compare objectives, highlight an itinerary and review **Why this route?** and data confidence. Switch to the **Synthetic EV scenario**, load its sample and compare charging-aware against direct energy routing at 11.4% charge and a 10% reserve.

| Objectives | Model |
| --- | --- |
| Shortest, fastest, balanced | Distance, estimated speed or weighted time, distance and fit |
| Vehicle-friendly, comfort, commercial, night comfort | Vehicle restrictions and fit, direction changes, or mapped lighting and context |
| Fuel-efficient and estimated fuel cost | Estimated litres and entered unit price; a uniform price gives the same optimum |
| EV energy-efficient and EV charging-aware | Estimated battery demand or journey time with reserve and compatible static chargers |

The catalog provides illustrative compact, sedan, SUV, EV and commercial profiles and a sourced Maruti Suzuki Swift petrol manual entry. Dimensions and operating estimates can be adjusted locally. [Vehicle profiles](docs/VEHICLE_INTELLIGENCE.md)

## CLI, API and verification

```bash
routeiq A D --dataset synthetic --vehicle 'Electric hatchback' \
  --profiles ev-energy ev-charging --soc 11.4 --reserve 10
curl -fsS 'http://127.0.0.1:8000/api/locations/kochi?q=road'
python -m pytest -q
python experiments/rebuild_datasets.py --check
python experiments/benchmark.py --repeat 3 > .tmp/benchmark.json
python -m pip wheel --no-deps --wheel-dir dist .
```

Python supplies the graph and label search, FastAPI and Flask expose the shared service, and browser Canvas renders the bundled graph without external map tiles. [Architecture](docs/ARCHITECTURE.md) · [API examples](docs/API_DOCUMENTATION.md) · [Algorithms](docs/ROUTING_ALGORITHMS.md)

The software benchmark covers 42 Kochi journey/profile combinations and controlled scenarios. On the test machine, median search times across the Kochi cases ranged from 525 to 1,325 ms. Results describe modelled routes and local execution timings. [Benchmark method and results](docs/BENCHMARK_RESULTS.md)

## Project guide

- [User guide](docs/USER_GUIDE.md) · [Developer guide](docs/DEVELOPER_GUIDE.md) · [Testing](docs/TESTING.md)
- [Data quality](docs/DATA_QUALITY_REPORT.md) · [Data sources](docs/DATA_SOURCES.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md)
- [Final audit](docs/FINAL_ENGINEERING_AUDIT.md) · [Roadmap](docs/FUTURE_SCOPE.md)
- [Contributing](CONTRIBUTING.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Licence and publication checklist](docs/LICENSING_AND_RELEASE.md)

The Kochi baseline has no bundled turn relations, road elevation overlay or verified charging inventory. Controlled networks validate supported restrictions and charging transitions. Field travel and energy measurements, broader restriction support and public-hosting hardening remain future work. Arjun Divakaran created the original ALL MAP project and authored the original RouteIQ contributions. Those RouteIQ contributions are licensed under [MIT](LICENSE). Reused ASRF material retains its [MIT notice](LICENSE-ASRF-MIT.txt), and the OpenStreetMap-derived databases remain under ODbL 1.0. See [third-party notices](THIRD_PARTY_NOTICES.md) and [software citation metadata](CITATION.cff).

## Contributions and commercial enquiries

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and validation guidance. Commercial and custom-development enquiries can be directed to the repository owner through a contact channel they choose to publish.
