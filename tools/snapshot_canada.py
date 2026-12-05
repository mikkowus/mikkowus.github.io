#!/usr/bin/env python3
"""Snapshot current readings for Canadian stations on Michael's sensor map.

The sensor map (mikkowus.com/sensor-map.html) runs in a browser, and two of
its Canadian data sources cannot be read from a browser page:

- CEHQ (Quebec provincial stations) sends no CORS headers, so the browser
  refuses the fetch. Its per-station data depot IS open server-side:
  https://www.cehq.gouv.qc.ca/depot/suivihydro/bd/JSON/<station>.json
  (found by reading the suivihydro chart page's own JavaScript, which
  fetches exactly that URL). The JSON's "diffusion" array holds recent
  readings: typeDonnee "D" = discharge (m3/s), "N" = level (m), with
  dateDonnee + heureDonnee in Quebec standard time (UTC-5 year-round,
  per CEHQ: "heure normale de l'Est, jamais heure avancee").
- Many ECCC stations are not real-time stations and return nothing from
  the MSC GeoMet hydrometric-realtime collection. For those, the latest
  value lives in GeoMet's hydrometric-daily-mean collection
  (daily mean level / discharge, dated by day).

This script runs server-side (GitHub Actions, every ~30 min) and writes
canada_readings.json: {"generated_at": ..., "readings": {site_no:
{"level_m": ..., "discharge_cms": ..., "datetime_iso": ..., "source":
"CEHQ"|"ECCC", optional "kind": "daily-mean"}}}.

Stations with no value anywhere are left out — nothing is fabricated.

Usage: snapshot_canada.py [--master sensors_master_all.json]
                          [--out canada_readings.json]
                          [--only cehq|eccc] [--limit N]
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

UA = "sensor-map-snapshot/1.0 (+https://mikkowus.com/sensor-map.html)"
CEHQ_JSON = "https://www.cehq.gouv.qc.ca/depot/suivihydro/bd/JSON/{}.json"
GEOMET = "https://api.weather.gc.ca/collections/{}/items"
SLEEP_CEH = 0.15   # be polite to the Quebec depot
SLEEP_API = 0.05   # GeoMet is built for this


def fetch_json(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geomet(collection, params):
    url = GEOMET.format(collection) + "?" + urllib.parse.urlencode(params)
    return fetch_json(url, timeout=30)


# ---------------------------------------------------------------- CEHQ
def cehq_reading(site_no):
    """Latest discharge/level from CEHQ's per-station JSON depot file."""
    data = fetch_json(CEHQ_JSON.format(site_no))
    diffusion = data.get("diffusion") or []
    latest = {}  # typeDonnee -> (sort_key, value, iso)
    for row in diffusion:
        value = row.get("donnee")
        kind = row.get("typeDonnee")
        date = row.get("dateDonnee") or ""
        heure = row.get("heureDonnee") or "00:00"
        if value is None or kind not in ("D", "N") or not date:
            continue
        key = (date, heure)
        if kind not in latest or key > latest[kind][0]:
            # CEHQ times are Quebec standard time (UTC-5) all year.
            iso = f"{date}T{heure}:00-05:00"
            latest[kind] = (key, value, iso)
    if not latest:
        return None
    entry = {"source": "CEHQ"}
    newest = None
    if "D" in latest:
        entry["discharge_cms"] = round(latest["D"][1], 3)
        newest = latest["D"][2]
    if "N" in latest:
        entry["level_m"] = round(latest["N"][1], 3)
        newest = max(newest, latest["N"][2]) if newest else latest["N"][2]
    entry["datetime_iso"] = newest
    return entry


# ---------------------------------------------------------------- ECCC
def eccc_realtime_has_data(site_no):
    data = geomet("hydrometric-realtime",
                  {"STATION_NUMBER": site_no, "limit": 1})
    return bool(data.get("features"))


def eccc_daily_mean(site_no):
    """Most recent daily-mean level/discharge from GeoMet, or None."""
    data = geomet("hydrometric-daily-mean",
                  {"STATION_NUMBER": site_no, "limit": 5, "sortby": "-DATE"})
    level = discharge = date = None
    for feat in data.get("features") or []:
        props = feat.get("properties") or {}
        if level is None and props.get("LEVEL") is not None:
            level = props["LEVEL"]
            date = date or props.get("DATE")
        if discharge is None and props.get("DISCHARGE") is not None:
            discharge = props["DISCHARGE"]
            date = date or props.get("DATE")
        if level is not None and discharge is not None:
            break
    if level is None and discharge is None:
        return None
    entry = {"source": "ECCC", "kind": "daily-mean", "datetime_iso": date}
    if level is not None:
        entry["level_m"] = round(level, 3)
    if discharge is not None:
        entry["discharge_cms"] = round(discharge, 3)
    return entry


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", default="sensors_master_all.json")
    ap.add_argument("--out", default="canada_readings.json")
    ap.add_argument("--only", choices=["cehq", "eccc"], default=None)
    ap.add_argument("--limit", type=int, default=0,
                    help="cap stations per source (testing)")
    args = ap.parse_args()

    with open(args.master, encoding="utf-8") as fh:
        stations = json.load(fh)

    readings = {}
    stats = {"cehq_ok": 0, "cehq_total": 0, "eccc_daily": 0,
             "eccc_realtime": 0, "eccc_none": 0, "errors": 0}

    if args.only in (None, "cehq"):
        cehq = [s for s in stations if s.get("source") == "CEHQ"]
        if args.limit:
            cehq = cehq[:args.limit]
        stats["cehq_total"] = len(cehq)
        for s in cehq:
            try:
                entry = cehq_reading(s["site_no"])
                if entry:
                    readings[s["site_no"]] = entry
                    stats["cehq_ok"] += 1
            except Exception as exc:  # one bad station must not kill the run
                stats["errors"] += 1
                print(f"CEHQ {s['site_no']}: {exc}", file=sys.stderr)
            time.sleep(SLEEP_CEH)

    if args.only in (None, "eccc"):
        eccc = [s for s in stations if s.get("source") == "ECCC"]
        if args.limit:
            eccc = eccc[:args.limit]
        for s in eccc:
            try:
                if eccc_realtime_has_data(s["site_no"]):
                    stats["eccc_realtime"] += 1  # the page reads these live
                else:
                    entry = eccc_daily_mean(s["site_no"])
                    if entry:
                        readings[s["site_no"]] = entry
                        stats["eccc_daily"] += 1
                    else:
                        stats["eccc_none"] += 1
            except Exception as exc:
                stats["errors"] += 1
                print(f"ECCC {s['site_no']}: {exc}", file=sys.stderr)
            time.sleep(SLEEP_API)

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "readings": readings,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, sort_keys=True,
                  separators=(",", ":"))
    print(json.dumps(stats))
    print(f"wrote {args.out}: {len(readings)} station readings")


if __name__ == "__main__":
    main()
