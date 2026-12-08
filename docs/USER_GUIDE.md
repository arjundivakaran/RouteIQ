# User guide

Install from the [README](../README.md), start FastAPI or Flask on localhost, and open the displayed URL. Load the Kochi network for a mapped demonstration or the synthetic network for controlled charging.

1. Choose the network, then click **Sample trip**, search a local road name, type latitude and longitude, or pick each endpoint on the map. Use the suggestions to resolve duplicate names. Coordinates snap to a road node within 500 m. A snapped point is not a verification that the current vehicle may enter.
2. Select a vehicle and routing objective. Add comparisons in the collapsed comparison panel. Adjust custom dimensions only when you know the relevant values. The advanced panel accepts existing graph node IDs.
3. Press **Compare routes**. Select a card or click the trace to highlight a route. Use the legend to hide traces, drag the map, zoom with its controls, or fit a route. The focusable map supports arrow keys and plus/minus. The form supports ordinary keyboard navigation.
4. Read **Why this route?** and **Data confidence and technical details**. Missing coverage means the attribute is unknown. Turning counts use segment bearings, and route times are estimated.
5. For combustion routes, enter your fuel price under road data and fuel settings. A uniform price yields the same favourable itinerary as minimum litres.
6. For EV routing, enter charge and reserve. Select the synthetic sample for a compatible simulated charger. A planned stop shows estimated time and departure charge. Use real trip planning tools and verified charging and traffic information for travel.

If a result is unavailable, check the dataset, endpoint selections, mapped-width mode and EV reserve. A disconnected snapshot can yield no route even if a wider real network is connected. The offline map and local API reference require no tile or geocoding service.
