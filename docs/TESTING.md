# Testing and validation

Baseline 0.2.0 reproduced 41 passing tests and two dependency warnings. The release source suite executed **49 tests**, with **49 passed, zero failures, zero skips and one dependency deprecation warning** for the Starlette test-client HTTP adapter in the existing project environment. It covers routes, direction, turn and access restrictions, physical dimension filters, charging and reserve, fuel-price equivalence, local search, streamed body limits, both HTTP adapters and reconstruction.

Firefox validation covers local road names, coordinate snapping, map picking, swap, keyboard pan, zoom, profile selection, route visibility, malformed and no-route handling, low-charge routing, source details, an offline API example and desktop, laptop and mobile layouts. See [screenshot index](screenshots/README.md).

```bash
python -m pytest -q
python experiments/rebuild_datasets.py --check
python experiments/benchmark.py --repeat 3
```

On hosts with unrelated Python paths injected into child shells, run `env -u PYTHONPATH .venv/bin/python -m pytest -q`. Both datasets are rebuilt and compared with their decoded release data. Controlled tests model restrictions and energy. They do not measure live conditions.

The staged 1.0.0rc1 wheel installed in a fresh, independent virtual environment with the Flask, FastAPI and test extras. That environment also reported **49 passed, 0 failed, 0 skipped, 1 warning**. Dependency consistency passed, both decoded datasets matched their bundled files, and the installed CLI and both local HTTP adapters successfully computed sample routes. GitHub Actions and citation YAML were checked locally. The remote workflow awaits owner-controlled publication.
