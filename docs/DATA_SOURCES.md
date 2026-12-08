# Data sources and reproducibility

## Bundled Kochi road data

The original road-only Overpass cache recorded OSM time **2026-07-03 08:19:01 UTC**. Its SHA-256 was `41c61ac4d2a5cce010d268031f7ceeabea4af480691688570460d5f0deb3a686`. The reviewed derivative `experiments/data/kochi-overpass.json.gz` retains node/way structure and routing-relevant tags. Addresses, comments, free-text notes and unused tags were excluded. The input and graph are attributed ODbL data. The import clips to [south, west, north, east] = [9.974, 76.273, 10.024, 76.326]. No original GMaps files are needed to rebuild it. [OSM attribution and ODbL](https://www.openstreetmap.org/copyright)

```bash
python experiments/rebuild_datasets.py --check
python experiments/rebuild_datasets.py --output .tmp/rebuilt-data
```

The graph contains 17,953 nodes, 36,670 directed edges and 18,967 unique undirected way segments. Of those segments, 1,222 carry `lit=yes`, 13 carry `lit=no` and 17,732 have no lighting tag. The source has zero imported turn relations, zero qualifying facility nodes and zero road-node elevations. It is a road extract and cannot establish complete facility coverage. Hospitals, emergency services, fuel, retail and residential observations are modelled only when corresponding mapped node tags occur. POI polygons, road isolation, operating hours and population/activity measurements are absent. Road class informs estimated speed. It does not supply an independent safety observation.

## Evaluated enrichment sources

| Candidate | Applicability to Kochi |
| --- | --- |
| NASA SRTM 1 arc-second global | Suitable for screening broad elevation changes near 10°N, 76°E. At roughly 30 m spacing, independently validate levels and datum and distinguish bridges, water and short urban grades before using for edge energy. No tile is bundled. |
| OpenStreetMap charge points | An attributable inventory can supply station locations and tagged connector/power. A complete enrichment needs access and snap-to-road review. The road snapshot supplies no verified charger overlay. |
| Open Charge Map API | Candidate inventory has per-provider licensing. The documentation requires the open-data filter for openly licensed records, and API requests use a key. Review each Kochi record and preserve attribution before redistribution. No API credentials or records are bundled. |
| Maruti Suzuki Swift | Manufacturer specifications support dimensions, unladen clearance, minimum turning radius and petrol gross weight. The petrol 5MT profile uses gross weight as a conservative routing default. |

[NASA SRTM guide](https://www.earthdata.nasa.gov/s3fs-public/2025-05/SRTM_Quick_Guide.pdf) · [OSM charging-station schema](https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dcharging_station) · [Open Charge Map API and licensing](https://www.openchargemap.org/develop/api) · [Maruti Suzuki technical specification](https://www.marutisuzuki.com/content/dam/msil/arena/in/en/assets/cars/swift/document/Swift_SCNG_VerticalBrochure.pdf#page=6)

Use `routeiq-import --enrichment` with a `source` string, optional `elevations_m` and `surveyed_turn_radius_m` maps keyed by graph node ID, and optional `chargers` records with `node`, `connector` and `kw`. Retain dates, licences and matching methodology with each overlay. The charger data model describes static inventory. It has no field for live availability.

As one regional data check, Open Charge Map record OCM-514448 is inside the pilot bounding box and lists a Type 2 AC connector. The record identifies its source as EVee Buddy and states CC0 through a data-sharing agreement. It also states that recent user verification is absent. It is a candidate for a sourced inventory after access and road-node matching are checked. Kerala State Electricity Board's PM E-DRIVE site provides regional programme and operator context. [OCM-514448 provider record](https://openchargemap.org/poi/details/514448) · [KSEB PM E-DRIVE](https://pmedrivekerala.kseb.in/)

The filtered input gzip SHA-256 is `28611ee3499dcd3343970cca9bf366dfa649d04521712f65e02239c29c80464d`. The release graph gzip SHA-256 is `8d508c68780549211367a8b5b1974a80f936b8706031edd464442f1557055f47`. The reconstruction comparison uses decoded JSON because gzip metadata can vary across Python versions.
