# Mathematical models

For an edge with length ℓ in metres, speed in metres per second and travel time T = ℓ/v, the dimensionless scores are:

- **ARSI** = 0.6 S + 0.4 G. Surface quality S uses a documented lookup in the code. Slope suitability G = max(0, 1 − |grade|/0.15).
- **VSI** = 0.65 W + 0.25 S + 0.1 Q. W = min(1, (mapped width − vehicle width)/1.5 m) on feasible roads. Q decreases for low clearance on rough surfaces. Known hard limits are applied first.
- **CAI** uses mapped lighting (1 for yes, 0 for no) and typed facility presence within 150 m. With both signals, the score is 0.8 × lighting + 0.2. A facility-only signal scores 0.55; neither signal leaves CAI unknown. The night objective uses a 0.35 fallback for unknown context while preserving missing coverage.

For ARSI and VSI inputs, a missing surface, slope or width component uses the neutral score 0.5. This leaves the field’s coverage as missing.

The general weighted cost has time-equivalent terms T, ℓ/(10 m/s), T(1−ARSI), T(1−VSI), T(1−CAI), and T × hazard penalty. The configurable energy, fuel and fuel-price terms use kWh, litres and INR. If combined with time, their weights carry the conversion units. The energy and fuel presets minimize their native units without conversion. Turn-aware presets add a non-negative time-equivalent penalty for large changes in segment bearing. This geometric proxy does not establish turning clearance.

Length comes from WGS84 coordinates using spherical great-circle distance. Grade uses endpoint elevation difference per metre of length. Estimated speeds are road-class assumptions capped by parsed posted limits. Summary scores and data coverage are distance-weighted. A context average covers segments where at least one context signal is available.

The detailed rolling, aerodynamic, elevation and charging equations are in [EV intelligence](EV_INTELLIGENCE.md).
