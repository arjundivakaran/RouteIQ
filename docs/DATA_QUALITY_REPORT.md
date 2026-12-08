# Data quality report

The central Kochi extract is clipped to 9.974°–10.024° N and 76.273°–76.326° E with OSM timestamp 2026-07-03 08:19:01 UTC. The graph contains 17,953 nodes and 36,670 directed edges. Coverage is measured by directed edge length and indicates tag or model availability. Tag availability is not a field verification of accuracy. Route-specific coverage is computed separately from the traversed edge lengths.

| Attribute | Directed length with data |
| --- | ---: |
| Width | 0.17% |
| Lighting | 7.24% |
| Surface tag | 30.45% |
| Posted speed | 19.63% |
| Explicit modal or access tag | 0.63% |
| Endpoint elevation pair | 0.00% |

The extract has zero bundled turn relations, road-node elevations, qualifying facility nodes and verified charging stations. Synthetic tests demonstrate turn restrictions and charge planning under controlled inputs. The selected Kochi benchmark journeys had no recorded width coverage.

A bounded Overpass relation query returned HTTP 406 in the validation environment. Copernicus GLO-30's public N09/E076 tile returned HTTP 200 on a metadata probe. The tile is a surface model and the study area includes urban bridges and coastal terrain. Without road-level grade validation and compatible node sampling, the release keeps elevation as unavailable in Kochi. Open Charge Map has attributed candidate records within the bounding box. Their connector, access, road-node match and reporting dates require inventory review before routing use.

[Data sources and rebuild commands](DATA_SOURCES.md) · [Overpass public instances](https://wiki.openstreetmap.org/wiki/Overpass_API) · [Copernicus GLO-30 licence](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf) · [Kochi Open Charge Map candidate](https://openchargemap.org/poi/details/514448)
