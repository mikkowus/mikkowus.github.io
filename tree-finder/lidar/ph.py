"""Per-patch canopy height from USGS 3DEP lidar (coarse EPT levels, streamed)."""
import json, math, sys, io, os, time, urllib.request
import numpy as np, laspy
from PIL import Image, ImageDraw
from scipy import ndimage
import ept
from ept import EPT, merc, BASE

def fetch(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(url, timeout=120) as r: return r.read()
        except Exception:
            if i == 4: raise
            time.sleep(2 * (i + 1))

PROJ = {}
def proj(name):
    if name not in PROJ:
        e = EPT(name); size0 = e.bounds[3] - e.bounds[0]
        e.depth = max(1, round(math.log2(size0 / 128 / 2.6)))  # ~0.5 pts/m2
        PROJ[name] = e
    return PROJ[name]

def pts(e, x0, y0, x1, y1):
    out = []; stack = ["0-0-0-0"]
    while stack:
        k = stack.pop()
        if k not in e.hier: continue
        c = e.hier[k]
        if c == -1: e._load_hier(k); c = e.hier[k]
        nb = e.node_bounds(k)
        if nb[2] < x0 or nb[0] > x1 or nb[3] < y0 or nb[1] > y1: continue
        if c > 0:
            las = laspy.read(io.BytesIO(fetch(BASE + e.name + "/ept-data/" + k + ".laz")))
            X = np.asarray(las.x); Y = np.asarray(las.y)
            m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
            if m.any():
                out.append((X[m], Y[m], np.asarray(las.z)[m], np.asarray(las.classification)[m]))
        d, xx, yy, zz = map(int, k.split('-'))
        if d >= e.depth: continue
        for a in (0, 1):
            for b in (0, 1):
                for cc in (0, 1): stack.append(f"{d+1}-{2*xx+a}-{2*yy+b}-{2*zz+cc}")
    if not out: return None
    return [np.concatenate([o[i] for o in out]) for i in range(4)]

def rings(g):
    return g['coordinates'] if g['type'] == 'Polygon' else [r for p in g['coordinates'] for r in p]

def heights(geom, lat, lon, names):
    R = rings(geom)
    xy = [[merc(*c) for c in r] for r in R]
    xs = [p[0] for r in xy for p in r]; ys = [p[1] for r in xy for p in r]
    s = 1 / math.cos(math.radians(lat)); cell = 4 * s     # 4 m ground cells
    x0, y0, x1, y1 = min(xs) - 2 * cell, min(ys) - 2 * cell, max(xs) + 2 * cell, max(ys) + 2 * cell
    P = None
    for n in names:
        P = pts(proj(n), x0, y0, x1, y1)
        if P is not None and len(P[0]) > 50: break
        P = None
    if P is None: return None, None
    X, Y, Z, C = P
    W = int((x1 - x0) / cell) + 1; H = int((y1 - y0) / cell) + 1
    ix = ((X - x0) / cell).astype(int); iy = ((y1 - Y) / cell).astype(int)
    keep = (C != 7) & (C != 18)
    g = C == 2
    G = np.full(H * W, np.inf); np.minimum.at(G, iy[g] * W + ix[g], Z[g]); G = G.reshape(H, W)
    T = np.full(H * W, -np.inf); np.maximum.at(T, iy[keep] * W + ix[keep], Z[keep]); T = T.reshape(H, W)
    if not np.isfinite(G).any(): return None, n
    bad = ~np.isfinite(G)
    if bad.any():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        G = G[tuple(idx)]
    chm = np.where(np.isfinite(T), T - G, np.nan)
    img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img)
    for k, r in enumerate(xy):
        poly = [((p[0] - x0) / cell, (y1 - p[1]) / cell) for p in r]
        dr.polygon(poly, fill=255 if k == 0 or geom['type'] == 'MultiPolygon' else 0)
    if geom['type'] == 'Polygon':
        for r in xy[1:]:
            dr.polygon([((p[0] - x0) / cell, (y1 - p[1]) / cell) for p in r], fill=0)
    M = (np.asarray(img) > 0) & np.isfinite(chm)
    v = chm[M]
    if len(v) < 5: return None, n
    tree = v[v > 2]
    r = dict(n=int(len(v)), cover=round(float(len(tree) / len(v)), 2))
    if len(tree) >= 5:
        r.update(p50=round(float(np.median(tree)), 1), p90=round(float(np.percentile(tree, 90)), 1),
                 young=round(float(np.mean(tree < 8)), 2))
    return r, n

if __name__ == '__main__':
    pp = json.load(open('/home/user/cm/web/data/patchpoly.json'))['features']
    pt = json.load(open('/home/user/cm/web/data/patchpts.json'))['d']
    sel = [int(a) for a in sys.argv[1].split(',')] if len(sys.argv) > 1 else range(len(pp))
    out = {}
    for i in sel:
        lat, lon = pt[i][0], pt[i][1]
        names = ["NY_FingerLakes_1_2020", "NY_FEMAR2_Central_5_2018", "NY_FEMAR2_Central_3_2018"] if lon < -76.24 else ["NY_FEMAR2_Central_5_2018", "NY_FEMAR2_Central_3_2018", "NY_FingerLakes_1_2020"]
        t = time.time()
        try: r, n = heights(pp[i]['geometry'], lat, lon, names)
        except Exception as ex: r, n = None, repr(ex)[:80]
        out[i] = dict(r=r, src=n)
        print(i, lat, lon, pt[i][2], 'ac', r, n, round(time.time() - t, 1), 's', flush=True)
    json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else '/tmp/ph.json', 'w'))
