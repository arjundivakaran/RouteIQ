# Data and asset licensing

## Public data review

The public release includes the [filtered Kochi extract](../experiments/data/kochi-overpass.json.gz) and [derived routing graph](../src/routeiq/datasets/kochi.json.gz) as separate, machine-readable gzip-compressed JSON files. Both are OpenStreetMap-derived databases distributed under **ODbL 1.0**. The complete files are in the public manifest; the graph is also in the wheel. Keep them freely downloadable alongside the release, with their adjacent source and [graph notices](../src/routeiq/datasets/README.md). The [rebuild instructions](DATA_SOURCES.md) describe the snapshot, bounding box, and conversion. Retain © OpenStreetMap contributors attribution on the map and its screenshot or presentation context. If these databases are modified and redistributed, preserve ODbL share-alike and access to the derivative as required by sections 4.4 and 4.6.

The tracked Kochi data contain no external DEM or station inventory. The fictional charger and synthetic road fixture are original demonstration materials supplied with RouteIQ, separate from the ODbL databases. The real vehicle profile cites factual Swift specifications; the manufacturer's brochure, logos and photographs are outside the bundle.

## Material boundaries

| Material | Release treatment |
| --- | --- |
| Arjun Divakaran's original RouteIQ software and associated documentation | [MIT](../LICENSE), copyright 2026 Arjun Divakaran. |
| Reused ASRF material | Preserve the [ASRF MIT copyright and notice](../LICENSE-ASRF-MIT.txt). |
| Kochi map input and graph | © OpenStreetMap contributors; ODbL 1.0. The root MIT licence does not relicense these databases. |
| Original synthetic fixtures | Illustrative RouteIQ materials, separately identified from mapped roads and real charging infrastructure. |
| Third-party dependencies and branding | Dependency terms remain with their own distributions. The software licence does not grant rights in third-party branding. |
| Unpublished research and original parent workspace | Outside the public distribution. |

No unresolved redistribution blocker was identified for the exact bundled data and notices reviewed here. Do not replace them with unreviewed enrichment or publish a map-only release without retaining access to its machine-readable Kochi derivative. This is a release-scope review, not a legal opinion.

[OpenStreetMap Foundation attribution guidance](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines) · [ODbL 1.0 legal text](https://opendatacommons.org/licenses/odbl/1-0/) · [Release checklist](LICENSING_AND_RELEASE.md)
