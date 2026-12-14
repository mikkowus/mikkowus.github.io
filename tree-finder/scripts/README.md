# Map build scripts

These build the data the page loads. They were run from a working folder laid out as
`scripts/`, `data/` (downloads and mosaics, not kept in the repo because they are large) and
`web/` (the finished site, which is this `tree-finder/` folder). Run them from that working folder.

Needs Python 3 with numpy, scipy, rasterio, pyproj, shapely, pyarrow, pillow, requests and mgrs.

1. `scenes.py 18TVN 2026/11` lists Sentinel-2 scenes with cloud and snow cover (Element84 sentinel-cogs bucket on AWS).
2. `dl.sh`, `dl_south.sh` and `dl_north.sh` print download lists for the bands (feed them to curl or wget).
3. `mosaic4.py` (current; `mosaic3.py` was the smaller area) builds cloud-masked 10 m mosaics on a UTM 18N grid and pulls ESA WorldCover 2021
   (`mosaic.py` and `mosaic2.py` were the first, smaller Cortland grids).
4. `score.py` computes the conifer score: scaled leaf-off NDVI and NDMI, gated by dark green and
   SWIR bands to drop grassy fields, inside WorldCover tree cover. Conifer = score > 0.5.
   `explore.py`, `index.py` and `crops.py` were used to test the score.
5. `overture.py <theme> <type> <out.parquet> <cols>` pulls OpenStreetMap-based Overture Maps data
   (release 2026-11-18.0) for the bounding box.
6. `vectors.py` writes the public land, trails, roads, parking and towns layers with conifer acreage per place.
7. `patches.py` outlines conifer patches as tappable shapes, and `web4.py` repackages `data/*.json` for the page (minor roads go in 0.2 degree squares under `data/rm/`, loaded only for the area in view).
8. `tiles.py` then `cut.py` make Web Mercator tiles (zoom 9 to 13), and `pack.py` bundles them into `tp/`.

`preview.py` and `prev_patches.py` draw check pictures. `v5patch.py` was a one-off edit of an older version of the page.

To widen the area, change the bounding box in `overture.py`, `vectors.py` and `tiles.py`, the grid
in `mosaic4.py`, and add the Sentinel-2 tiles that cover it.

The single-tree dots are not built here: the page finds them in the visitor's browser from the NYS aerial photos.
