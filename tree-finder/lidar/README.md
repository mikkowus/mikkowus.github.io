# Lidar experiments (parked)

Scripts that test whether airplane lidar can improve the evergreen tree dots on the map.
They read USGS 3DEP point clouds straight from the public AWS bucket (Entwine/EPT format):
`NY_FingerLakes_1_2020` (flown May 2020, 6 to 12 points per m²) and, east and south of Ithaca,
`NY_FEMAR2_Central_3_2018` and `NY_FEMAR2_Central_5_2018` (flown spring 2019).

Needs Python 3 with `numpy`, `laspy` (with `lazrs`), `scipy` and `Pillow`. Run with `PYTHONPATH=.` from this folder.
`ept.py` caches downloaded tiles in a `cache/` folder (edit `CACHE` at the top).

- `ept.py`: reads points for a small box from an EPT dataset.
- `projects.py`, `season.py`, `season2.py`, `depth.py`: which surveys cover the area, when they were flown, point density per level.
- `grid.py`, `stats.py`, `render.py`, `testsites.py`: canopy height grids and pictures for test sites.
- `evg.py`, `trees.py`, `feat.py`, `rules.py`: lidar-only evergreen tests on single tree tops.
- `ph.py`: tree height for each conifer patch (`../data/patchpoly.json`).

What we found (Dec 2026):

- Lidar alone can't tell evergreens from bare hardwoods well in these surveys (early leaves were out).
  The best rules still kept 15 to 20% of hardwood tree tops. The photo dots on the map do better.
- Heights work. Every sampled conifer patch is a tall stand, about 70 to 95 ft in 2020.
- The surveys are too old to find today's Christmas-size trees, which were 2 to 4 ft then.
  Small lidar "trees" were mostly brush.

So nothing from here is used on the live map yet.
