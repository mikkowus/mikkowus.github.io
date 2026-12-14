"""Read USGS 3DEP lidar points (EPT format on the public AWS bucket) for a small lat/lon box."""
import json, math, os, io, sys, urllib.request, hashlib, datetime
import numpy as np, laspy

BASE = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/"
CACHE = "/home/user/lidar/cache"
os.makedirs(CACHE, exist_ok=True)

def get(url, binary=True):
    fn = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())
    if os.path.exists(fn):
        return open(fn, 'rb').read()
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                d = r.read()
            break
        except Exception as e:
            if i == 3: raise
    open(fn, 'wb').write(d)
    return d

def merc(lon, lat):
    x = lon * math.pi / 180 * 6378137
    y = math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137
    return x, y

class EPT:
    def __init__(self, name):
        self.name = name
        self.info = json.loads(get(BASE + name + "/ept.json"))
        self.bounds = self.info['bounds']
        self.hier = {}
        self._load_hier("0-0-0-0")

    def _load_hier(self, key):
        h = json.loads(get(BASE + self.name + "/ept-hierarchy/" + key + ".json"))
        self.hier.update(h)

    def node_bounds(self, key):
        d, x, y, z = map(int, key.split('-'))
        b = self.bounds
        size = (b[3] - b[0]) / 2 ** d
        return b[0] + x * size, b[1] + y * size, b[0] + (x + 1) * size, b[1] + (y + 1) * size

    def covers(self, x0, y0, x1, y1):
        return self.hier.get("0-0-0-0", 0) != 0

    def points(self, x0, y0, x1, y1, maxdepth=99):
        out = []
        stack = ["0-0-0-0"]
        while stack:
            k = stack.pop()
            if k not in self.hier:
                continue
            c = self.hier[k]
            if c == -1:
                self._load_hier(k)
                c = self.hier[k]
            nb = self.node_bounds(k)
            if nb[2] < x0 or nb[0] > x1 or nb[3] < y0 or nb[1] > y1:
                continue
            if c > 0:
                d = get(BASE + self.name + "/ept-data/" + k + ".laz")
                las = laspy.read(io.BytesIO(d))
                X = np.asarray(las.x); Y = np.asarray(las.y)
                m = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
                if m.any():
                    out.append(dict(x=X[m], y=Y[m], z=np.asarray(las.z)[m],
                                    rn=np.asarray(las.return_number)[m], nr=np.asarray(las.number_of_returns)[m],
                                    cls=np.asarray(las.classification)[m], it=np.asarray(las.intensity)[m],
                                    t=np.asarray(las.gps_time)[m]))
            dd, xx, yy, zz = map(int, k.split('-'))
            if dd >= maxdepth:
                continue
            for a in (0, 1):
                for b in (0, 1):
                    for cc in (0, 1):
                        stack.append(f"{dd+1}-{2*xx+a}-{2*yy+b}-{2*zz+cc}")
        if not out:
            return None
        return {k: np.concatenate([o[k] for o in out]) for k in out[0]}

def box(lat, lon, half_m=150):
    x, y = merc(lon, lat)
    s = half_m / math.cos(math.radians(lat))  # mercator scale
    return x - s, y - s, x + s, y + s

def gps_date(t):
    return datetime.datetime(1980, 1, 6) + datetime.timedelta(seconds=float(t) + 1e9)
