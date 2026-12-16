"""Hourly 10 m wind and gusts on a 0.25 degree grid over the mapped area, for the
next ~10 days, from Open-Meteo (free, no key). Writes <WEB_DIR>/data/wind.json.
The page tries Open-Meteo live first and falls back to this file.
Run from the repo root:  python pipeline/wind.py"""
import json, math, os, time, urllib.request, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.environ.get("WEB_DIR", f"{ROOT}/web")
# grid must match WIND_GRID in index.html
LAT0, LON0, STEP, NY, NX = 40.5, -79.8, 0.25, 31, 54   # New York, southern Quebec, Vermont, New Hampshire and Maine
try:  # the bigger Cloudflare map names its own grid in meta.json
    _g = json.load(open(f"{WEB}/data/meta.json")).get("wind")
    if _g: LAT0, LON0, STEP, NY, NX = _g["lat0"], _g["lon0"], _g["step"], _g["ny"], _g["nx"]
except FileNotFoundError:
    pass
lats = [round(LAT0 + STEP * j, 2) for j in range(NY)]
lons = [round(LON0 + STEP * i, 2) for i in range(NX)]
pts = [(la, lo) for la in lats for lo in lons]   # row-major, south to north

def fetch(chunk):
    u = ("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(str(p[0]) for p in chunk)
         + "&longitude=" + ",".join(str(p[1]) for p in chunk)
         + "&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=ms"
           "&timezone=GMT&past_days=1&forecast_days=11")
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "paddle-map wind"}), timeout=120) as r:
                j = json.loads(r.read())
            return j if isinstance(j, list) else [j]
        except Exception as e:
            if k == 4: raise
            time.sleep(10 * (k + 1))

res = []
for i in range(0, len(pts), 72):
    res += fetch(pts[i:i + 72]); time.sleep(2)
times = res[0]["hourly"]["time"]
cut = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=18)).strftime("%Y-%m-%dT%H:%M")
first = next(i for i, x in enumerate(times) if x >= cut)  # keep from 18 h ago (the model run can be that old)
times = times[first:]
T = len(times)
U = [[0] * len(pts) for _ in range(T)]; V = [[0] * len(pts) for _ in range(T)]; G = [[0] * len(pts) for _ in range(T)]
for k, r in enumerate(res):
    h = r["hourly"]
    for t in range(T):
        s, d, g = h["wind_speed_10m"][t + first], h["wind_direction_10m"][t + first], h["wind_gusts_10m"][t + first]
        if s is None or d is None: continue
        a = math.radians(d)
        U[t][k] = round(-s * math.sin(a) * 10); V[t][k] = round(-s * math.cos(a) * 10)  # 0.1 m/s, toward
        G[t][k] = round((g if g is not None else s) * 10)
out = {"times": times, "lat0": LAT0, "lon0": LON0, "step": STEP, "nx": NX, "ny": NY,
       "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "source": "Open-Meteo",
       "u": U, "v": V, "g": G}
json.dump(out, open(f"{WEB}/data/wind.json", "w"), separators=(",", ":"))
print("wind hours", T, times[0], "->", times[-1], "points", len(pts))
