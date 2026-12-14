"""Find single evergreen trees in leaf-off lidar: canopy-height peaks whose crowns stop the laser pulses."""
import numpy as np, math
from scipy import ndimage
from evg import surfaces
def find_trees(p, lat, bf_min=0.22, hmin=1.5):
    s = surfaces(p, res=1.0, lat=lat)
    chm = s['chm']
    chm_s = ndimage.gaussian_filter(chm, 0.8)
    L = s['L']; B = s['B']
    # local peaks: window grows with height (small trees close together, big crowns apart)
    peaks = np.zeros_like(chm, bool)
    for h0, h1, w in [(hmin, 6, 3), (6, 15, 5), (15, 60, 7)]:
        mx = ndimage.maximum_filter(chm_s, w)
        peaks |= (chm_s == mx) & (chm_s >= h0) & (chm_s < h1)
    iy, ix = np.nonzero(peaks)
    h = chm[iy, ix]
    # share of last returns blocked above 1.5 m inside the crown (radius ~ 1-2 m)
    rad = np.where(h < 6, 1, 2)
    Ls = {r: ndimage.uniform_filter(L, 2*r+1) for r in (1, 2)}
    Bs = {r: ndimage.uniform_filter(B, 2*r+1) for r in (1, 2)}
    bf = np.array([Bs[r][y, x] / max(Ls[r][y, x], 1e-9) for r, y, x in zip(rad, iy, ix)])
    # small trees: blocked threshold relative to their height (pulses blocked above 1.5 m only partly)
    keep = bf >= bf_min
    k = s['k']
    xm = s['x0'] + (ix[keep] + 0.5) / k; ym = s['y0'] + (iy[keep] + 0.5) / k
    lon = xm / 6378137 * 180 / math.pi
    la = np.degrees(2 * np.arctan(np.exp(ym / 6378137)) - math.pi / 2)
    return np.c_[la, lon, h[keep], bf[keep]], dict(all_peaks=len(h), s=s)
