#!/usr/bin/env python3
"""Pull your paddling activities from Garmin Connect into a file that
training-map.html can import.

Run this on your own computer. Your Garmin email and password are typed in
here (or read from environment variables you set yourself) and go only to
Garmin; nothing is uploaded anywhere else. After the first sign-in the
library keeps a login token in ~/.garminconnect, so later runs don't ask
again until it expires.

It uses the unofficial python-garminconnect library, which signs in the way
the Garmin Connect app does. Garmin has no personal API, so this can break
when Garmin changes its sign-in; if it does, upgrade the library
(pip install --upgrade garminconnect curl_cffi) or fall back to Garmin's own
"Export Your Data" download. See docs/garmin-pull.md.

Usage:
    python3 scripts/garmin_pull.py                     # all paddling activities
    python3 scripts/garmin_pull.py --start 2024-01-01  # from a date
    python3 scripts/garmin_pull.py --all-types         # every activity type
    python3 scripts/garmin_pull.py --gpx-dir garmin-gpx  # also save each track

Output (default garmin-activities.json) is ignored by git so your activity
locations never end up in this public repo. Import it on the training map's
"Import / export" tab.
"""

from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PADDLE_TYPE_RE = re.compile(r"paddl|kayak|canoe|row|sup\b|stand_up|surfski|dragon", re.I)
TOKENSTORE = os.environ.get("GARMINTOKENS", "~/.garminconnect")
KEEP_FIELDS = (
    "activityId", "activityName", "activityType", "startTimeLocal", "startTimeGMT",
    "beginTimestamp", "duration", "movingDuration", "elapsedDuration", "distance",
    "startLatitude", "startLongitude", "endLatitude", "endLongitude",
    "averageSpeed", "maxSpeed", "averageHR", "maxHR", "calories",
)


def type_key(activity: dict) -> str:
    t = activity.get("activityType")
    if isinstance(t, dict):
        return str(t.get("typeKey") or "")
    return str(t or "")


def is_paddling(activity: dict) -> bool:
    return bool(PADDLE_TYPE_RE.search(type_key(activity)) or PADDLE_TYPE_RE.search(str(activity.get("activityName") or "")))


def first_point_from_gpx(data: bytes) -> tuple[float, float] | None:
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return None
    for el in root.iter():
        if el.tag.endswith("trkpt"):
            try:
                lat, lon = float(el.get("lat")), float(el.get("lon"))
            except (TypeError, ValueError):
                continue
            if lat or lon:
                return lat, lon
    return None


REPO_DIR = Path(__file__).resolve().parent.parent


def check_tokenstore_outside_repo() -> None:
    # The login token works like a password; keep it out of this public repo.
    path = Path(TOKENSTORE).expanduser().resolve()
    if path == REPO_DIR or REPO_DIR in path.parents:
        sys.exit(f"GARMINTOKENS points inside this repo ({path}). Use a folder outside it, e.g. ~/.garminconnect.")


def sign_in():
    check_tokenstore_outside_repo()
    try:
        from garminconnect import Garmin
    except ImportError:
        sys.exit("Missing library. Run: python3 -m pip install --upgrade garminconnect curl_cffi")

    # Saved token first, so most runs never send the password at all.
    try:
        client = Garmin()
        client.login(TOKENSTORE)
        return client
    except Exception:  # noqa: BLE001 - any failure here just means "sign in properly"
        pass

    email = os.environ.get("GARMIN_EMAIL") or input("Garmin email: ").strip()
    password = os.environ.get("GARMIN_PASSWORD") or getpass.getpass("Garmin password (not shown): ")
    client = Garmin(email, password, prompt_mfa=lambda: input("Garmin sent you a code. Enter it: ").strip())
    client.login(TOKENSTORE)  # saves the token for next time
    return client


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", default="2000-01-01", help="first day, YYYY-MM-DD (default: everything)")
    parser.add_argument("--end", default=dt.date.today().isoformat(), help="last day, YYYY-MM-DD (default: today)")
    parser.add_argument("--all-types", action="store_true", help="keep every activity, not just paddling")
    parser.add_argument("--out", default="garmin-activities.json", help="output file (default: garmin-activities.json)")
    parser.add_argument("--gpx-dir", help="also save each kept activity's GPS track as GPX in this folder")
    args = parser.parse_args()

    client = sign_in()
    print(f"Signed in. Reading activities {args.start} to {args.end}…")
    activities = client.get_activities_by_date(args.start, args.end, sortorder="asc")
    kept = activities if args.all_types else [a for a in activities if is_paddling(a)]
    print(f"Found {len(activities)} activities, keeping {len(kept)}{'' if args.all_types else ' paddling'}.")

    from garminconnect import Garmin  # for the download format enum

    gpx_dir = Path(args.gpx_dir) if args.gpx_dir else None
    if gpx_dir:
        gpx_dir.mkdir(parents=True, exist_ok=True)

    out = []
    missing_start = 0
    for i, a in enumerate(kept, 1):
        row = {k: a[k] for k in KEEP_FIELDS if k in a}
        need_track = gpx_dir is not None or row.get("startLatitude") in (None, 0)
        if need_track and row.get("activityId"):
            try:
                gpx = client.download_activity(row["activityId"], dl_fmt=Garmin.ActivityDownloadFormat.GPX)
                if gpx_dir:
                    (gpx_dir / f"{row['activityId']}.gpx").write_bytes(gpx)
                if row.get("startLatitude") in (None, 0):
                    pt = first_point_from_gpx(gpx)
                    if pt:
                        row["startLatitude"], row["startLongitude"] = pt
                time.sleep(1)  # be gentle; Garmin rate-limits hard
            except Exception as err:  # noqa: BLE001
                print(f"  could not download track for {row.get('activityId')}: {err}")
        if row.get("startLatitude") in (None, 0):
            missing_start += 1
        out.append(row)
        if i % 25 == 0:
            print(f"  {i}/{len(kept)}")

    Path(args.out).write_text(json.dumps({"summarizedActivitiesExport": out, "source": "garmin_pull.py"}, indent=1))
    print(f"Wrote {len(out)} activities to {args.out}.")
    if missing_start:
        print(f"{missing_start} have no GPS start (indoor or no track); the map will skip those.")
    print("Next: open the training map, Import / export, and import that file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
