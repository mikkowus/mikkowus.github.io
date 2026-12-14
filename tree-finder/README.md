# Christmas tree finder (Ithaca, NY area)

Map of likely conifer (evergreen) stands on public land around Ithaca, NY (Seneca Lake to Lincklaen, the PA line to Tully), with trails
and parking. Served at /tree-finder/.

- `index.html`: the page (Leaflet, no build step).
- `data/*.json`: public land, trails, roads, parking, towns (OpenStreetMap via Overture Maps,
  Nov 18, 2026 release) and conifer patches.
- `tp/*.json`: satellite and conifer heat-map tiles, packed as base64 WebP in bundles.
- Background aerial photos load live from NYS ITS Geospatial Services orthoimagery.
- Conifer detection: Sentinel-2 leaf-off imagery, Nov 8 to Dec 8, 2026, inside ESA WorldCover
  2021 tree cover.
- `scripts/`: the scripts that build the data and tiles (see its README).
- `lidar/`: parked experiments with airplane lidar (see its README).

Rules vary by place. Check your local laws.
