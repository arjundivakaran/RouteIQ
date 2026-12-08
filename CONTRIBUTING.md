# Contributing

Work in a project-local virtual environment. Document provenance and model assumptions for new data. Add regression coverage for constraints, score semantics and API behavior. Re-run the benchmark after changes to objectives or graph data. Review map attribution and test results before proposing publication.

Include the repro command and measured output when changing a benchmark. Verify the bundled source with `python experiments/rebuild_datasets.py --check`. For data contributions, document source, date, licence, attribution and any transformations. Map provenance and simulated values must remain distinguishable in API and dashboard output. See [licensing and release](docs/LICENSING_AND_RELEASE.md).
