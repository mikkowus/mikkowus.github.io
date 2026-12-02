# Pulling your Garmin history into the training map

`scripts/garmin_pull.py` signs in to Garmin Connect as you, reads your
activities and writes `garmin-activities.json`, which the training map
(`training-map.html` → **Import / export**) imports. Run it on your own
computer. Your Garmin password is typed into the script and goes only to
Garmin.

## One-time setup

1. Install Python 3.12 or newer (the library needs it): `python3 --version`.
2. Get the script: `git pull` in your clone of this repo (or download
   `scripts/garmin_pull.py` on its own).
3. Install the library:
   ```
   python3 -m pip install --upgrade garminconnect curl_cffi
   ```

## Each time you want new activities

```
python3 scripts/garmin_pull.py
```

- The first run asks for your Garmin email and password, and for the code
  Garmin sends if you have two-step sign-in on. After that it keeps a login
  token in `~/.garminconnect` (readable only by you), so later runs don't ask.
- By default it keeps only paddling activities (kayak, canoe, SUP, rowing)
  and reads everything since 2000. Narrow it with `--start 2025-01-01`, or keep
  every sport with `--all-types`.
- `--gpx-dir garmin-gpx` also saves each activity's GPS track. You can import
  those GPX files too; they are what a route-level heat map will use later.
- Prefer not to type the password each time the token expires? Set
  `GARMIN_EMAIL` and `GARMIN_PASSWORD` in your own shell before running. Don't
  put them in a file inside this repo.

Then open the training map, **Import / export**, pick `garmin-activities.json`
and press **Import**. Go to **History**, rate the sessions you remember, and
press **Look up missing conditions**.

`garmin-activities.json` and `garmin-gpx/` are in `.gitignore` so your
locations never get committed to this public repo.

## Who can see your data

- **Your session log** (times, places, ratings, notes, anything you import)
  lives only in your browser's storage on the device you use the map on.
  The page never uploads it. This repo and the website hold none of it.
- **Private spots** you import on the map stay in that browser too. Keep
  the source file outside this repo, or name it `private-spots*.csv` (or
  `.json`, `.geojson`, `.kml`) so git ignores it.
- **The Garmin pull** talks only to Garmin. Its output file and GPX folder
  are gitignored, and the script refuses to keep its login token inside this
  repo.
- **Lookups**: to fill in conditions the map asks USGS for a gauge reading at
  a time and Open-Meteo for the weather at a spot and date. Those requests
  carry no name or account.
- **Already public before this change**: the saved paddle spots list and the
  two hand-drawn route files in this repo (no dates or times in them).

## Why not a GitHub Action?

This repo is public, so anything a workflow prints, and any file it saves, can
be seen by others: your activity locations included. If you later want the
pull to run on a schedule, put it in a private repo with your Garmin login as
an Actions secret there.

## If it stops working

This uses [python-garminconnect](https://github.com/cyberjunky/python-garminconnect),
an unofficial library that signs in the way the Garmin Connect app does.
Garmin has no personal API, and its official developer program needs an
approved business application (new applications have been paused since
spring 2026), so this is the practical route for your own data. Garmin changed
its sign-in in March 2026 and broke older tools; version 0.3.x of the library
handles the new one. If sign-in fails:

1. `python3 -m pip install --upgrade garminconnect curl_cffi` and try again.
2. Delete `~/.garminconnect` to force a fresh sign-in.
3. Fall back to Garmin's own export: on a computer, garmin.com → Account →
   Data Management → **Export Your Data**. Garmin emails a zip, usually within
   a day or two. Import the `*_summarizedActivities.json` file from
   `DI_CONNECT/DI-Connect-Fitness` the same way.

Use it only for your own account, and don't run it more often than you need:
Garmin rate-limits sign-ins hard.
