# Final engineering audit

## Baseline and recovery

Audited the 0.2.0 source, frontend, models, assets, tests, packaging, licences and benchmark programs. The preserved 0.2.0 installation reproduced **41 passing tests**, two dependency warnings and 33 Kochi benchmark combinations. The checkout did not have readable Git metadata. A local ignored source snapshot and a parent-workspace content checksum manifest preserve the starting state without copying the large bundles.

## Findings and corrections

| Finding | Release correction |
| --- | --- |
| Node IDs were the primary location control. | Add a local place-name index, latitude/longitude snapping capped at 500 m, advanced IDs, map picking, swap, clear and sample actions. |
| Route cards occupied a full-height scroll and map fitting had limited interaction. | Add pan, anchored zoom, scale, route visibility, selected-route styling and compact cards with on-demand explanations and coverage. |
| FastAPI parsed complete route bodies before validating size; Flask's default large-body response differed. | Shared 32 KiB limit, structured 413s, asset allowlist, local-script CSP and no third-party requests for the dashboard or local API reference. |
| The graph edge ID index was rebuilt per router and every assessed segment scanned modal dimension-tag combinations. | Build the ID index once per graph. Bypass dimension parsing only when no relevant tag exists; bypass turn checks only at nodes with no transition rule. |
| Default economy and fuel optima could break ties differently through per-edge floating point scaling. | Search both in litres and report default economy in INR under the uniform entered price. Preserve custom objective weights. |
| Fuel baseline was fixed at 7.5 L/100 km for all combustion profiles. | Parameterize the illustrative reference rate without changing defaults; verify units and price scaling. |
| A zero-distance night route could imply observed lighting coverage. | Report that there are no road segments to assess. |
| OSM restriction and map scope could be mistaken for verified accessibility. | Surface snapshot, missing attribute coverage, detected restriction subset and model assumptions in the planner and research report. |

The underlying algorithm remains in Python with a directed adjacency list, rather than a NetworkX dependency. Representative profiling found the 0.2.0 vehicle-friendly case performed about 32,000 edge assessments with dimension parsing consuming about 0.88 seconds under profiler instrumentation. Compare actual release and baseline timings in [benchmarks](BENCHMARK_RESULTS.md).

## Open constraints

Verified access at every road, general via-way restrictions, dynamic access evaluated at arrival, road elevation, real charging inventories and field outcome validation remain open. Search accepts a bounded number of labels; a budget exit is surfaced as HTTP 503. Production deployment requires concurrency controls, operational observability and a current dependency and access review. See [known limitations](KNOWN_LIMITATIONS.md) and [security policy](../SECURITY.md).
