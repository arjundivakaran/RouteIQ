# RouteIQ development instructions

Keep all new project artifacts in RouteIQ. Treat adjacent GMaps files as read-only reference. Keep virtual environments, caches, downloads and generated output inside RouteIQ. Do not use global installs, publish externally or disclose credentials.

The shared Python service drives the CLI, Flask dashboard and FastAPI. Keep path evaluation edge-preserving and hard feasibility checks separate from cost. Evaluate costs in documented units. Record missing input and its provenance. Synthetic scenarios and mapped observations must remain labelled.

Run `python -m pytest -q` from this directory after changes. For the legacy pytest on the development host, use `PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -p no:cacheprovider --basetemp=.tmp/pytest`. Create `.tmp` first. Reproduce route experiments with `python experiments/benchmark.py` and record results in the project status.
