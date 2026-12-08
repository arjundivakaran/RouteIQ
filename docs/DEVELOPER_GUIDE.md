# Developer guide

Setup uses a project-local environment. Install `.[dashboard,api,test]`, or install `requirements.txt` for all interfaces. The package under `src/routeiq` contains the directed graph, restrictions, objectives, API and static browser assets. No JavaScript install or build is needed.

- Add a vehicle in `vehicles.json` with explicit units. Provide provenance for real profiles and separate measured from illustrative parameters.
- Extend `profiles.json` and the routing profile registry together. Document weights and expected behaviour. Validate both a simple controlled case and missing-data behaviour.
- To add a dataset, use the importer, record source/date/bounds/licence, register a small committed snapshot with the service and validate a clean reconstruction. Keep historical snapshots distinct from any new provider.
- Use FastAPI as the canonical schema. Keep Flask on the same service functions. Browser code lives in `static/`; frontend assets must be explicitly allowlisted. Validate location selection, accessibility and data confidence at desktop and mobile widths.
- Use `python -m pytest -q`, `python experiments/rebuild_datasets.py --check` and `python experiments/benchmark.py --repeat 3`. Build with `python -m build` or `python -m pip wheel --no-deps --wheel-dir dist .`, then verify a clean wheel installation.

Use module-local relative paths, bounded input sizes, monotonically feasible edge costs and reproducible fixtures. Review [contribution notes](../CONTRIBUTING.md) and [publication gates](LICENSING_AND_RELEASE.md).
