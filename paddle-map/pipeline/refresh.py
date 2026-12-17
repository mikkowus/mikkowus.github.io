"""Daily refresh: latest National Water Model flows (analysis + 10-day forecast) for every mapped flowline,
plus the latest USGS gauge readings. Writes web/data/r/now_{region}.json and now_far.json (now.json for an\nunsplit data folder). Run from the repo root:
    python pipeline/refresh.py
Needs: numpy, h5py, h5netcdf."""
import io, json, re, sys, datetime as dt, urllib.request, concurrent.futures as cf, csv, os
import numpy as np, h5netcdf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.environ.get("WEB_DIR", f"{ROOT}/web")  # folder holding the site (data/ inside it)
S3 = "https://noaa-nwm-pds.s3.amazonaws.com/"
UA = {"User-Agent": "waterways-tool refresh"}

def get(u, t=180):
    req = urllib.request.Request(u, headers=UA)
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=t) as r: return r.read()
        except Exception:
            if k == 3: raise

def keys(prefix):
    t = get(S3 + "?list-type=2&prefix=" + prefix).decode()
    return re.findall(r"<Key>([^<]*)</Key>", t)

rows = list(csv.DictReader(open(f"{ROOT}/pipeline/static/flow_xwalk.csv")))
fid = np.array([int(r["feature_id"]) for r in rows]); nmean = np.array([float(r["nwm_mean"]) for r in rows]); base = np.array([float(r["base"]) for r in rows])

def flows(u):
    with h5netcdf.File(io.BytesIO(get(u)), "r") as f:
        ids = f["feature_id"][:]; sv = f["streamflow"]; raw = sv[:]; t = int(f["time"][:][0])
        fill = sv.attrs.get("_FillValue", None)
        q = raw.astype(np.float64) * float(sv.attrs.get("scale_factor", 1.0)) + float(sv.attrs.get("add_offset", 0.0))
        if fill is not None: q[raw == fill] = np.nan  # stored as scaled integers; h5netcdf doesn't unpack them
    o = np.argsort(ids); ids, q = ids[o], q[o]
    pos = np.clip(np.searchsorted(ids, fid), 0, len(ids) - 1); ok = ids[pos] == fid
    v = np.where(ok, q[pos], np.nan); v[v < -1] = np.nan
    return t, v

now = dt.datetime.now(dt.timezone.utc)
# newest analysis file and newest complete medium-range cycle (f240 present), looking back 2 days
ana = None; mr = None
for back in range(3):
    day = (now - dt.timedelta(days=back)).strftime("%Y%m%d")
    if ana is None:
        a = sorted(k for k in keys(f"nwm.{day}/analysis_assim/") if k.endswith("analysis_assim.channel_rt.tm00.conus.nc"))
        if a: ana = a[-1]
    if mr is None:
        m = keys(f"nwm.{day}/medium_range_mem1/")
        cyc = sorted({re.search(r"\.t(\d\d)z\.", k).group(1) for k in m if k.endswith("channel_rt_1.f240.conus.nc")})
        if cyc: mr = (day, cyc[-1])
    if ana and mr: break
if not ana or not mr: sys.exit("no NWM files found")
urls = [S3 + ana]
t_ana = None
urls += [f"{S3}nwm.{mr[0]}/medium_range_mem1/nwm.t{mr[1]}z.medium_range.channel_rt_1.f{h:03d}.conus.nc" for h in range(12, 241, 12)]
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(flows, urls))
t0 = res[0][0]
keep = [0] + [i for i in range(1, len(res)) if res[i][0] > t0]  # forecast steps after the analysis time
times = [str(dt.datetime(1970, 1, 1) + dt.timedelta(minutes=res[i][0]))[:16] for i in keep]
Q = np.vstack([res[i][1] for i in keep]) / np.maximum(nmean, 1e-4) * base  # steps x flowlines, cms
q = [[None if not np.isfinite(x) else float("%.3g" % x) for x in Q[:, j]] for j in range(Q.shape[1])]
# USGS gauges (instantaneous discharge, cfs -> cms)
gauges = {}
try:
    G = [g for g in json.load(open(f"{WEB}/data/gauges.json")) if str(g["site"]).isdigit()]
    want = {g["site"] for g in G}
    # Latest readings from the USGS Water Data API, asked for in 2-degree boxes around the gauges (the older
    # waterservices.usgs.gov server often drops connections now). A box that fails is skipped.
    boxes = sorted({(int(g["lon"] // 2) * 2, int(g["lat"] // 2) * 2) for g in G if g.get("lat") is not None})
    def box(b):
        out, u = [], ("https://api.waterdata.usgs.gov/ogcapi/v0/collections/latest-continuous/items?parameter_code=00060"
                      f"&bbox={b[0]},{b[1]},{b[0] + 2},{b[1] + 2}&f=json&limit=10000&skipGeometry=true")
        try:
            while u:
                j = json.loads(get(u, 60))
                out += [f["properties"] for f in j.get("features", [])]
                u = next((l["href"] for l in j.get("links", []) if l.get("rel") == "next"), None)
        except Exception as e:
            print("gauge box skipped:", b, e)
        return out
    with cf.ThreadPoolExecutor(4) as ex:
        for props in ex.map(box, boxes):
            for p in props:
                site = p["monitoring_location_id"].split("-", 1)[1]
                if site not in want or p["value"] in (None, ""): continue
                v = float(p["value"]); t = dt.datetime.fromisoformat(p["time"])
                if v < 0 or (now - t).days > 7: continue
                if site not in gauges or t.isoformat() > gauges[site][1]:
                    gauges[site] = [round(v / 35.3147, 3), t.isoformat()]
except Exception as e:
    print("gauges skipped:", e)
# Quebec: no flow forecast there. Each Quebec line's flow now = its long-term mean x the blended now/mean ratio of
# its donor gauges (CEHQ readings from canada_readings.json, kept fresh by the site's 30-minute workflow; ECCC
# real-time for the rest). Rows go after the New York rows, in qfi order; only the first time step is filled.
QX = f"{ROOT}/pipeline/static/qc_xwalk.csv"
if os.path.exists(QX):
    try:
        R = None
        for cand in (f"{WEB}/../canada_readings.json", f"{ROOT}/canada_readings.json"):
            if os.path.exists(cand): R = json.load(open(cand))["readings"]; break
        if R is None: R = json.loads(get("https://raw.githubusercontent.com/mikkowus/mikkowus.github.io/main/canada_readings.json", 60))["readings"]
        xr = sorted(csv.DictReader(open(QX)), key=lambda r: int(r["qfi"]))
        keys_ = {d.split("|")[0] for r in xr for d in r["donors"].split(";") if d}
        nowq = {}
        for k in keys_:
            if k.startswith("CEHQ:"):
                v = R.get(k[5:])
                if v and v.get("discharge_cms") is not None: nowq[k] = (float(v["discharge_cms"]), v["datetime_iso"])
        def eccc(k):
            u = f"https://api.weather.gc.ca/collections/hydrometric-realtime/items?f=json&STATION_NUMBER={k[5:]}&sortby=-DATETIME&limit=1&properties=DATETIME,DISCHARGE"
            try: f = json.loads(get(u, 60))["features"]
            except Exception: return k, None
            if f and f[0]["properties"]["DISCHARGE"] is not None: return k, (float(f[0]["properties"]["DISCHARGE"]), f[0]["properties"]["DATETIME"])
            return k, None
        with cf.ThreadPoolExecutor(4) as ex:
            for k, v in ex.map(eccc, [k for k in keys_ if k.startswith("ECCC:")]):
                if v: nowq[k] = v
        import math
        for r in xr:
            have = []
            for d in r["donors"].split(";"):
                if not d: continue
                k, m, w = d.split("|")
                if k in nowq and float(m) > 0: have.append((math.log(max(nowq[k][0], 1e-3) / float(m)), float(w)))
            if have:
                ws = sum(w for _, w in have); v = float(r["qmean"]) * math.exp(sum(a * w for a, w in have) / ws)
                q.append([float("%.3g" % v)] + [None] * (len(times) - 1))
            else: q.append([None] * len(times))
        for k, v in nowq.items(): gauges[k] = [round(v[0], 3), v[1]]
        print("quebec lines", len(xr), "with a reading", sum(1 for r in q[-len(xr):] if r[0] is not None), "| quebec gauges", len(nowq))
    except Exception as e:
        print("quebec skipped:", e)
out = {"times": times, "built": now.strftime("%Y-%m-%d %H:%M UTC"), "source": [ana, f"medium_range t{mr[1]}z {mr[0]}"], "q": q, "gauges": gauges}
meta = json.load(open(f"{WEB}/data/meta.json"))
if meta.get("regions"):
    # the page loads flows one chunk (or, in older data, one region) at a time plus the biggest rivers (data/now_far.json)
    blank = [None] * len(times); site_fi = {g["site"]: g["fi"] for g in json.load(open(f"{WEB}/data/gauges.json"))}
    for ch in meta.get("chunks") or []:
        # 1-degree chunks (data/c/now_{id}.json): each file keeps its own list of flowline ids
        fn = f"{WEB}/data/c/now_{ch['id']}.json"; fl = json.load(open(fn))["fi"]; fs = set(fl)
        json.dump({"times": out["times"], "built": out["built"], "fi": fl, "q": [q[f] if f < len(q) else blank for f in fl],
                   "gauges": {s: v for s, v in gauges.items() if site_fi.get(s, -1) in fs}}, open(fn, "w"), separators=(",", ":"))
    for rg in ([] if meta.get("chunks") else meta["regions"]):
        qq = q[rg["fi0"]:rg["fi1"]]; qq += [blank] * (rg["fi1"] - rg["fi0"] - len(qq))
        gs = {s: v for s, v in gauges.items() if rg["fi0"] <= site_fi.get(s, -1) < rg["fi1"]}
        json.dump({"times": out["times"], "built": out["built"], "fi0": rg["fi0"], "q": qq, "gauges": gs},
                  open(f"{WEB}/data/r/now_{rg['id']}.json", "w"), separators=(",", ":"))
    fis = json.load(open(f"{WEB}/data/now_far.json"))["fi"]
    json.dump({"times": out["times"], "built": out["built"], "fi": fis, "q": [q[f] if f < len(q) else blank for f in fis]},
              open(f"{WEB}/data/now_far.json", "w"), separators=(",", ":"))
else:
    json.dump(out, open(f"{WEB}/data/now.json", "w"), separators=(",", ":"))
print("steps", len(times), times[0], "->", times[-1], "| flowlines", len(q), "valid", int(np.isfinite(Q[0]).sum()), "| gauges", len(gauges))
