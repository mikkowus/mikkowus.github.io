# Christmas tree finder (conifer map) — Ithaca, NY area

Static website: open `web/index.html` from any static host (GitHub Pages works).

## What it shows
- Conifer heat map from leaf-off Sentinel-2 L2A imagery (Nov 8 to Dec 8, 2026, mostly Nov 20), layer `con`.
- Satellite base image (same imagery, true color), layer `sat`. Tiles are packed into `web/tp/{layer}-{z}-{x/k}-{y/k}.json` bundles (base64 WebP keyed "x/y", k=4 at zoom 12+, 64 below) so the site has few files.
- Public land, trails, parking, roads and towns (OpenStreetMap via Overture Maps release 2026-11-18.0), in `web/data`.

## Rebuild (Python 3, numpy, scipy, rasterio, pyproj, shapely, pyarrow, pillow, mgrs)
1. `scripts/scenes.py 18TVN 2026/11` lists Sentinel-2 scenes with cloud and snow cover (Element84 sentinel-cogs bucket).
2. `scripts/dl.sh` (plus the extra fill scenes listed in `scripts/mosaic2.py`) downloads bands.
3. `scripts/mosaic3.py` (the current, wider grid reaching the PA line; `mosaic2.py` was the first Cortland pilot) builds cloud-masked 10 m mosaics on a UTM 18N grid and pulls ESA WorldCover 2021.
4. `scripts/score.py` computes the conifer score: average of scaled leaf-off NDVI and NDMI, gated by
   dark green and SWIR bands (to drop grassy fields), inside WorldCover tree cover. Conifer = score > 0.5.
5. `scripts/overture.py <theme> <type> <out.parquet> <cols>` pulls Overture data for the bounding box.
6. `scripts/vectors.py` writes the GeoJSON layers and per-area conifer acreage.
7. `scripts/tiles.py` then `scripts/cut.py` make Web Mercator tiles (zoom 9 to 13) in `web/tiles`, and `scripts/pack.py` bundles them into `web/tp`.

To widen the area: change the bounding box in `overture.py`, `vectors.py`, `tiles.py`, the grid in
`mosaic2.py`, and add the Sentinel-2 tiles that cover it.

## Rules (checked Dec 2026, verify before cutting)
- Finger Lakes National Forest: $5/tree permit on Recreation.gov, 2 per household, designated areas only.
- NY DEC lands: unauthorized cutting of live trees prohibited (6 NYCRR 190.8(g)).
- NY state parks: cutting trees prohibited (9 NYCRR 375.1(e)).
