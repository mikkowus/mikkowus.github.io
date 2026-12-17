# mikkowus.github.io

Static site (served at [mikkowus.com](https://mikkowus.com) via GitHub Pages)
for finding NY paddle spots, with live USGS gauge heights and NWS weather/wind
overlaid on a Leaflet map. No build step — the HTML files are served as-is.

## Pages

- **index.html** — landing page, grouping links to the paddling, camping and
  other maps below.
- **windy-style-map.html** — the Paddle Planner map: water sensors from
  `sensors_master_all.json` (USGS plus Canadian ECCC/CEHQ stations, read live
  or from `canada_readings.json`) and paddle spots on one clustered layer,
  with a Layers menu for per-category toggles, click-anywhere wind lookup, a
  locate button, satellite and radar/forecast overlays, and drive-time-to-spot
  lookups.
- **sensor-map.html** — every water sensor in the master list on one map.
- **paddle-map/** — paddle depth map for central NY (river flows from the
  NOAA National Water Model and USGS gauges, refreshed daily by
  `.github/workflows/paddle-map-refresh.yml`).
- **tree-finder/** — Christmas tree finder; see `tree-finder/README.md`.
- **\*-campsites.html, clarion-river-camping.html, paid-campsites.html** —
  campsite maps linked from the home page.
- **add-location.html** — mobile-friendly page for trusted contributors to log
  in and submit new canoe launch points (GPS capture or tap-to-place-pin),
  with offline queueing via `offline-queue.js` + `sw.js`. Backed by the
  Cloudflare Worker in `worker/`.
- **review.html** — owner-only page to approve/reject pending submissions from
  `add-location.html` and export approved ones as GeoJSON (the format of the
  old `launch-points.geojson`, which is no longer in the repo).
- **shared.js** — fetch/parsing helpers (USGS sites, water height, NWS
  weather, OSRM routing, Nominatim geocoding) loaded by `add-location.html`,
  with in-memory caching (weather expires after 20 minutes) so repeated
  lookups don't re-hit the same APIs. `windy-style-map.html` keeps its own
  copies of these helpers and does not load it.

## Data pipeline

**Paddle spots** (`paddlespots_coordinates.csv`, loaded by
`windy-style-map.html`): exported from Google Maps as
`googlePinsScraperTool/paddle spots from joe.kmz`, converted with
`googlePinsScraperTool/extract_coordinates_final.py` (see
`googlePinsScraperTool/notes.md` for how to run it). `googlePinsScraperTool/Paddlespots.csv`
is an older, superseded export kept for historical reference — see
`scripts/README.md`.

**USGS gauge fallback** (`usgs-ny-sites.json`, used when the live USGS API is
unreachable): generated from `usgs_ny.rdb` by `scripts/parse_usgs_rdb.py`.
Re-download the `.rdb` and re-run that script to refresh it.

**Canoe launch points**: `launch-points.geojson` and the map's launch-points
and "Routes" layers were removed in August 2026; the map now shows only
sensors and paddle spots. `scripts/validate_launch_points.py` (checks required
fields, controlled vocabulary, coordinates and referenced `tracks/*.gpx`
files) is kept in case the file comes back.

**Canadian sensor readings** (`canada_readings.json`): written every ~30
minutes by `.github/workflows/canada-readings.yml` running
`tools/snapshot_canada.py`, for stations the browser can't read directly.
