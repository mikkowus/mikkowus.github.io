# Paddle training map: what's built and what's next

## Built (first piece)

`training-map.html` + `training-log.js`:

- **Spot map**: your curated launches, your 200+ saved paddle spots, and
  every spot you've logged a session at, coloured by your average rating.
- **Session log**: spot (or GPS / tap on the map), time, minutes, distance,
  a 1–5 "how good was it to train here" rating and notes.
- **Conditions history**: each session is matched to the USGS gauge height
  at that time (15-minute data, back to at least 2018 at Cortland) and to
  wind, gusts, direction, temperature and rain from Open-Meteo's archive.
- **Training heat map** of where you've paddled, weighted by rating.
- **"Is it good now?"** per spot: compares the gauge and wind right now with
  the range of your 4–5 rated days there (needs 3+ good days at a spot).
- **Imports**: Garmin full export JSON, `scripts/garmin_pull.py` output,
  GPX/TCX (incl. Strava bulk export `.gpx.gz`), and CSV. Export to CSV or a
  JSON backup.
- **Private spots**: import spots you don't want public (CSV with
  `name,lat,lon,gauge,notes`, GeoJSON incl. Google Takeout Saved Places, or
  KML). They show in purple, stay in this browser only, and can be
  downloaded again as `private-spots-<date>.csv` (gitignored if saved here).
- The log lives in your browser's storage only. Back it up with
  **Download full backup**.

## Next pieces, in order

1. **Fill the history.** Pull Garmin, rate what you remember, look up
   conditions. Log every session this season, including bad days and spots
   you drove past because the level was wrong: the model needs "no" days as
   much as "yes" days.
2. **Check each spot's gauge.** Spots far from a curated launch get the
   nearest gauge automatically, which can be on another river. Fix those on
   the History tab. Lakes need a lake-level gauge or none.
3. **Route heat map.** Import the GPX tracks (`--gpx-dir`) and draw the
   tracks themselves, Strava-style, not just start points.
4. **Sync across devices.** The existing Cloudflare Worker + D1 database
   could hold a private, signed-in copy of the log so the phone and
   computer share it.
5. **"Where's good right now" ranking.** Rank nearby spots by how closely
   current gauge, 24-hour gauge trend, wind speed/direction and season match
   your good days, then by drive time (OSRM is already in `shared.js`). With a
   season of rated rows, swap the simple ranges for a small model (logistic
   regression is enough to start). The Android widget could show the top pick.
6. **After-work nudge.** At a set time, the phone picks the best spot within
   your drive radius and opens directions.
7. **Training partners** (last, and only with other people's consent; see
   below).

## Other people's data: what it would take

- **Consent first.** Each person opts in, sees exactly what's collected
  (locations, times, ratings), can leave and delete everything, and chooses
  whether others can see them. Hide home-area starts (privacy zones), and
  don't take data from minors.
- **Never collect anyone's Garmin password.** `garmin_pull.py` is for your
  own account only. For others, the clean routes are (a) they upload their
  own export file, or (b) they log sessions directly in this app, which is
  the "app like Strava" you described and the best data anyway.
- **Garmin's official API** (Connect Developer Program) needs an approved
  business application; new applications have been paused since spring
  2026 with no reopening date.
- **Strava's API terms** (Nov 2024 update) bar showing one user's data to
  other users and using API data in AI models. So Strava-sourced data can't
  feed a shared heat map, partner matching or the prediction model. A
  person's own Strava bulk export, uploaded by them with consent, is a
  different matter (check Strava's terms at that point).
- **Partner matching** needs opt-in, coarse locations (not live GPS), and
  a way to block and report.
