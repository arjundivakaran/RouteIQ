# RouteIQ — Adaptive Road Intelligence Framework

Road routing objectives often disagree when distance, estimated speed, physical restrictions and modelled energy all matter. RouteIQ exposes those trade-offs through a standalone experimental routing service and offline map. It uses directed edge states, time/SOC labels for charging, OpenStreetMap snapshots, and deterministic explanations with coverage by route distance.

The release candidate was measured on 42 Kochi journey/profile combinations and several controlled scenarios. All 33 matched baseline edge chains were preserved while the median of matched search medians fell about 30% in the local run. Modelled EV and fuel differences describe the estimates, with validation against measured trips still open. Sparse widths, mapped turn coverage and real charging/elevation overlays are priorities for future deployment research.
