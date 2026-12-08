# Benchmark results — 1.0.0-rc.1

The benchmark evaluated three Kochi journey pairs, four vehicle profiles, 42 journey/profile combinations, five synthetic charging/energy cases, one controlled turn restriction, and four context-weight cases. On Python 3.10.12 and an AMD Ryzen 7 5800HS, each result is the median of three searches with fresh router instances on a preloaded graph. The empirical p95 with three samples is the maximum sample and is supplied solely for transparency. Two release cases additionally report traced allocations. No field measurements are involved.

| Metric | Reproduced 0.2.0 | 1.0 release candidate |
| --- | ---: | ---: |
| Median of matched case medians | 1,059 ms | 741 ms |
| Range of medians across version's own cases | 715–1,828 ms, 33 cases | 525–1,325 ms, 42 cases |
| Case 1 compact fastest traced allocation | 34.29 MiB | 33.04 MiB |
| Case 1 compact vehicle-friendly traced allocation | 41.33 MiB | 40.08 MiB |

All 33 matched cases retained identical edge chains. Timing measurements were taken on the same host in separate runs. Background activity and cache conditions can vary.

## First Kochi journey

Start 9375966718, destination 5880734719, generic compact hatchback.

| Objective | Distance (km) | Estimated drive (min) | Estimated fuel (L) |
| --- | ---: | ---: | ---: |
| Shortest | 5.39 | 11.08 | 0.379 |
| Fastest | 6.42 | 10.08 | 0.475 |
| Balanced | 6.36 | 10.13 | 0.470 |
| Vehicle-friendly | 6.54 | 10.49 | 0.484 |
| Night comfort | 6.52 | 10.43 | 0.483 |
| Comfort | 6.54 | 10.49 | 0.484 |
| Fuel-efficient / fuel cost | 5.42 | 11.67 | 0.377 |

Night comfort increased mapped lit-road distance from 1.95 km on fastest to 2.98 km and took roughly 0.34 extra minutes. On the compact first-trip sensitivity run, nonzero context weights 1, 2 and 4 selected the same route, while weight zero selected 2.36 km of mapped lit road and 10.13 minutes. The SUV often followed the same route as the compact car. Selected journeys did not contain mapped width evidence. Controlled compact, SUV and van cases demonstrated separation when dimensions were available.

## EV and charging

| Kochi journey | Fastest kWh | Energy objective kWh | Estimated difference | Extra driving |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.928 | 0.747 | 19.5% lower | +1.11 min |
| 2 | 0.893 | 0.783 | 12.3% lower | +1.70 min |
| 3 | 0.832 | 0.719 | 13.7% lower | +1.55 min |

Kochi had no road-node elevation overlay. In the synthetic case at 11.4% initial SOC and 10% reserve, energy-only was infeasible. Charging-aware selected the fictional compatible station, drew an estimated 0.754 kWh in motion and took 16.41 minutes at 18.22% arrival SOC. The controlled no-straight-turn network selected a three-edge detour rather than the prohibited two-edge shortcut.

[Raw release results](../experiments/results-1.0-rc1.json) · [Benchmark chart](figures/ev-comparison.svg) · [Coverage report](DATA_QUALITY_REPORT.md)
