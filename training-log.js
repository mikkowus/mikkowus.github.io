// Paddle training log: data model, importers and conditions lookups for
// training-map.html.
//
// Everything a person logs stays in their own browser (localStorage). Nothing
// is uploaded anywhere: the only network calls are read-only lookups of public
// gauge and weather history. Use "Export" on the page to back the log up or
// move it to another device.
//
// The pure functions at the bottom of this file are also exported for Node so
// they can be tested without a browser (see scripts/test_training_log.js).

(function (root) {
  'use strict';

  const STORAGE_KEY = 'paddleTraining.v1';
  const USGS_API = 'https://api.waterdata.usgs.gov/ogcapi/v1/collections';
  const USGS_LEGACY_IV = 'https://waterservices.usgs.gov/nwis/iv/';
  const OPEN_METEO_ARCHIVE = 'https://archive-api.open-meteo.com/v1/archive';
  const OPEN_METEO_FORECAST = 'https://api.open-meteo.com/v1/forecast';
  // The weather archive (ERA5) runs about five days behind; newer sessions
  // use the forecast API's recent-past data instead.
  const ARCHIVE_LAG_DAYS = 6;
  // Imported activities that start within this distance of a known spot are
  // filed under that spot; otherwise a new spot is made for them.
  const SPOT_MATCH_KM = 1.0;
  // Only suggest a gauge automatically if it is this close to the spot.
  const AUTO_GAUGE_KM = 15;
  // Garmin activity types that count as paddling.
  const PADDLE_TYPE_RE = /paddl|kayak|canoe|row|sup\b|stand_up|surfski|dragon/i;

  // ---------------------------------------------------------------------
  // Small helpers
  // ---------------------------------------------------------------------

  function haversineKm(lat1, lon1, lat2, lon2) {
    const R = 6371;
    const toRad = (d) => (d * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);
    const a = Math.sin(dLat / 2) ** 2
      + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
  }

  function uid(prefix) {
    return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
  }

  function slug(text) {
    return String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
  }

  function isoDate(ms) {
    return new Date(ms).toISOString().slice(0, 10);
  }

  function emptyLog() {
    return { version: 1, spots: [], sessions: [], privateSpots: [], settings: { usgsApiKey: '' } };
  }

  function normalizeLog(log) {
    const out = emptyLog();
    if (!log || typeof log !== 'object') return out;
    out.spots = Array.isArray(log.spots) ? log.spots : [];
    out.sessions = Array.isArray(log.sessions) ? log.sessions : [];
    out.privateSpots = Array.isArray(log.privateSpots) ? log.privateSpots : [];
    out.settings = Object.assign(out.settings, log.settings || {});
    return out;
  }

  // ---------------------------------------------------------------------
  // Spots
  // ---------------------------------------------------------------------

  // Nearest spot to a point, or null. Spots are {id, lat, lon, ...}.
  function nearestSpot(spots, lat, lon, maxKm) {
    let best = null;
    let bestKm = Infinity;
    spots.forEach((s) => {
      if (!Number.isFinite(s.lat) || !Number.isFinite(s.lon)) return;
      const km = haversineKm(lat, lon, s.lat, s.lon);
      if (km < bestKm) { best = s; bestKm = km; }
    });
    if (!best || bestKm > maxKm) return null;
    return { spot: best, km: bestKm };
  }

  // Nearest USGS gauge to a point. Gauges are usgs-ny-sites.json rows.
  function nearestGauge(gauges, lat, lon, maxKm) {
    let best = null;
    let bestKm = Infinity;
    (gauges || []).forEach((g) => {
      const glat = Number(g.dec_lat_va);
      const glon = Number(g.dec_long_va);
      if (!Number.isFinite(glat) || !Number.isFinite(glon)) return;
      const km = haversineKm(lat, lon, glat, glon);
      if (km < bestKm) { best = g; bestKm = km; }
    });
    if (!best || bestKm > maxKm) return null;
    return { site_no: String(best.site_no), name: best.station_nm || '', km: bestKm };
  }

  // Find the spot a session starts at, making a new one when nothing is close.
  // Returns the spot. Mutates log.spots when it adds one.
  function spotForPoint(log, knownSpots, lat, lon, label, gauges) {
    const mine = nearestSpot(log.spots, lat, lon, SPOT_MATCH_KM);
    if (mine) return mine.spot;
    const known = nearestSpot(knownSpots || [], lat, lon, SPOT_MATCH_KM);
    const base = known ? known.spot : null;
    const gauge = base && base.gauge
      ? { site_no: base.gauge, auto: false }
      : (() => {
        const g = nearestGauge(gauges, lat, lon, AUTO_GAUGE_KM);
        return g ? { site_no: g.site_no, auto: true } : null;
      })();
    const spot = {
      id: base ? base.id : uid('spot'),
      name: base ? base.name : (label || `Spot near ${lat.toFixed(3)}, ${lon.toFixed(3)}`),
      lat: base ? base.lat : lat,
      lon: base ? base.lon : lon,
      gauge: gauge ? gauge.site_no : '',
      gaugeAuto: gauge ? gauge.auto : false,
      source: base ? base.source : 'session',
    };
    log.spots.push(spot);
    return spot;
  }

  // ---------------------------------------------------------------------
  // Importers. Each returns an array of "activity" objects:
  //   { sourceId, source, name, type, startMs, durationMin, distanceKm, lat, lon }
  // ---------------------------------------------------------------------

  function activityTypeKey(t) {
    if (!t) return '';
    if (typeof t === 'string') return t;
    return t.typeKey || t.type || '';
  }

  // Garmin "Export Your Data" archive: DI-Connect-Fitness/*_summarizedActivities.json,
  // or the file scripts/garmin_pull.py writes (same wrapper, Garmin Connect's
  // own activity-list fields: seconds and metres).
  // Garmin documents no units for this file; duration is usually milliseconds
  // and distance centimetres, so both are checked against a plausible speed.
  function parseGarminSummarized(json) {
    let list = [];
    const collect = (node) => {
      if (Array.isArray(node)) {
        node.forEach((item) => {
          if (item && Array.isArray(item.summarizedActivitiesExport)) list = list.concat(item.summarizedActivitiesExport);
          else if (item && (item.activityId || item.beginTimestamp)) list.push(item);
        });
      } else if (node && Array.isArray(node.summarizedActivitiesExport)) {
        list = list.concat(node.summarizedActivitiesExport);
      }
    };
    collect(json);
    return list.map((a) => {
      const gmt = a.startTimeGmt || a.startTimeGMT;
      const startMs = Number(a.beginTimestamp)
        || Date.parse(gmt ? `${String(gmt).replace(' ', 'T')}Z` : '')
        || NaN;
      let durSec = Number(a.duration ?? a.elapsedDuration ?? a.movingDuration);
      if (Number.isFinite(durSec) && durSec > 100000) durSec /= 1000; // milliseconds
      let distM = Number(a.distance);
      if (Number.isFinite(distM) && Number.isFinite(durSec) && durSec > 0 && distM / durSec > 20) distM /= 100; // centimetres
      const lat = Number(a.startLatitude);
      const lon = Number(a.startLongitude);
      return {
        sourceId: `garmin-${a.activityId ?? startMs}`,
        source: 'garmin',
        name: a.name || a.activityName || '',
        type: activityTypeKey(a.activityType) || activityTypeKey(a.sportType),
        startMs,
        durationMin: Number.isFinite(durSec) ? Math.round(durSec / 60) : null,
        distanceKm: Number.isFinite(distM) ? Math.round(distM / 10) / 100 : null,
        lat: Number.isFinite(lat) && lat !== 0 ? lat : null,
        lon: Number.isFinite(lon) && lon !== 0 ? lon : null,
      };
    }).filter((a) => Number.isFinite(a.startMs));
  }

  // GPX or TCX text (one activity). Needs a DOMParser (browser) or a
  // compatible implementation passed in for tests.
  function parseTrackXml(text, fileName, DOMParserImpl) {
    const Parser = DOMParserImpl || root.DOMParser;
    const doc = new Parser().parseFromString(text, 'application/xml');
    const points = [];
    const byTag = (el, tag) => el.getElementsByTagName(tag);
    const firstText = (el, tag) => {
      const n = byTag(el, tag)[0];
      return n ? n.textContent.trim() : '';
    };
    let type = '';
    let name = '';
    const trkpts = byTag(doc, 'trkpt');
    if (trkpts.length) {
      for (let i = 0; i < trkpts.length; i++) {
        const p = trkpts[i];
        points.push({ lat: Number(p.getAttribute('lat')), lon: Number(p.getAttribute('lon')), t: Date.parse(firstText(p, 'time')) });
      }
      const trk = byTag(doc, 'trk')[0];
      if (trk) { name = firstText(trk, 'name'); type = firstText(trk, 'type'); }
    } else {
      const tps = byTag(doc, 'Trackpoint');
      for (let i = 0; i < tps.length; i++) {
        const p = tps[i];
        const lat = Number(firstText(p, 'LatitudeDegrees'));
        const lon = Number(firstText(p, 'LongitudeDegrees'));
        points.push({ lat, lon, t: Date.parse(firstText(p, 'Time')) });
      }
      const act = byTag(doc, 'Activity')[0];
      if (act) type = act.getAttribute('Sport') || '';
    }
    const located = points.filter((p) => Number.isFinite(p.lat) && Number.isFinite(p.lon) && !(p.lat === 0 && p.lon === 0));
    const timed = points.filter((p) => Number.isFinite(p.t));
    if (!timed.length) return [];
    let km = 0;
    for (let i = 1; i < located.length; i++) km += haversineKm(located[i - 1].lat, located[i - 1].lon, located[i].lat, located[i].lon);
    const startMs = timed[0].t;
    const endMs = timed[timed.length - 1].t;
    return [{
      sourceId: `track-${startMs}`,
      source: 'track',
      name: name || String(fileName || '').replace(/\.(gpx|tcx)(\.gz)?$/i, ''),
      type,
      startMs,
      durationMin: Math.round((endMs - startMs) / 60000),
      distanceKm: located.length > 1 ? Math.round(km * 100) / 100 : null,
      lat: located.length ? located[0].lat : null,
      lon: located.length ? located[0].lon : null,
    }];
  }

  function isPaddleActivity(a) {
    return PADDLE_TYPE_RE.test(a.type || '') || PADDLE_TYPE_RE.test(a.name || '');
  }

  // Add activities to the log as sessions. Skips ones already imported
  // (same sourceId, or another session starting within 2 minutes at the same
  // spot) and ones with no location. Returns counts.
  function addActivities(log, activities, knownSpots, gauges, opts) {
    const options = Object.assign({ paddleOnly: true }, opts || {});
    const seen = new Set(log.sessions.map((s) => s.sourceId).filter(Boolean));
    const result = { added: 0, duplicate: 0, noLocation: 0, notPaddling: 0, newSpots: 0 };
    activities.forEach((a) => {
      if (options.paddleOnly && !isPaddleActivity(a)) { result.notPaddling++; return; }
      if (a.lat == null || a.lon == null) { result.noLocation++; return; }
      if (seen.has(a.sourceId)) { result.duplicate++; return; }
      const before = log.spots.length;
      const spot = spotForPoint(log, knownSpots, a.lat, a.lon, null, gauges);
      const clash = log.sessions.some((s) => s.spotId === spot.id && Math.abs(Date.parse(s.start) - a.startMs) < 2 * 60000);
      if (clash) { result.duplicate++; if (log.spots.length > before) log.spots.pop(); return; }
      if (log.spots.length > before) result.newSpots++;
      log.sessions.push({
        id: uid('s'),
        spotId: spot.id,
        start: new Date(a.startMs).toISOString(),
        durationMin: a.durationMin,
        distanceKm: a.distanceKm,
        rating: null,
        notes: a.name ? `Imported: ${a.name}` : '',
        source: a.source,
        sourceId: a.sourceId,
        lat: a.lat,
        lon: a.lon,
        cond: null,
      });
      seen.add(a.sourceId);
      result.added++;
    });
    log.sessions.sort((x, y) => Date.parse(y.start) - Date.parse(x.start));
    return result;
  }

  // ---------------------------------------------------------------------
  // Conditions lookups
  // ---------------------------------------------------------------------

  // Value from a series [{t, v}] closest to the target time, within maxMs.
  function closestValue(series, targetMs, maxMs) {
    let best = null;
    let bestDiff = Infinity;
    series.forEach((p) => {
      const d = Math.abs(p.t - targetMs);
      if (d < bestDiff && Number.isFinite(p.v)) { best = p; bestDiff = d; }
    });
    if (!best || bestDiff > maxMs) return null;
    return best;
  }

  function parseUsgsContinuous(json) {
    return ((json && json.features) || []).map((f) => {
      const p = f.properties || {};
      const v = parseFloat(p.value);
      return { t: Date.parse(p.time), v: v < -1000 ? NaN : v, unit: p.unit_of_measure || 'ft' };
    }).filter((p) => Number.isFinite(p.t));
  }

  function parseUsgsLegacyIv(json) {
    const ts = (json && json.value && json.value.timeSeries) || [];
    if (!ts.length) return [];
    const values = (ts[0].values && ts[0].values[0] && ts[0].values[0].value) || [];
    return values.map((r) => {
      const v = parseFloat(r.value);
      return { t: Date.parse(r.dateTime), v: v < -1000 ? NaN : v, unit: 'ft' };
    }).filter((p) => Number.isFinite(p.t));
  }

  // Open-Meteo hourly response (timeformat=unixtime) -> one row for the hour
  // nearest the target time.
  function weatherAt(json, targetMs) {
    const h = json && json.hourly;
    if (!h || !Array.isArray(h.time)) return null;
    let idx = -1;
    let bestDiff = Infinity;
    h.time.forEach((sec, i) => {
      const d = Math.abs(sec * 1000 - targetMs);
      if (d < bestDiff) { bestDiff = d; idx = i; }
    });
    if (idx < 0 || bestDiff > 90 * 60000) return null;
    const pick = (k) => (Array.isArray(h[k]) && Number.isFinite(h[k][idx]) ? h[k][idx] : null);
    return {
      windMph: pick('wind_speed_10m'),
      gustMph: pick('wind_gusts_10m'),
      windDir: pick('wind_direction_10m'),
      tempF: pick('temperature_2m'),
      precipIn: pick('precipitation'),
    };
  }

  function weatherUrl(lat, lon, dayStart, dayEnd, nowMs) {
    const recent = (nowMs - Date.parse(`${dayEnd}T00:00:00Z`)) < ARCHIVE_LAG_DAYS * 86400000;
    const base = recent ? OPEN_METEO_FORECAST : OPEN_METEO_ARCHIVE;
    const q = new URLSearchParams({
      latitude: lat.toFixed(4),
      longitude: lon.toFixed(4),
      start_date: dayStart,
      end_date: dayEnd,
      hourly: 'temperature_2m,precipitation,wind_speed_10m,wind_direction_10m,wind_gusts_10m',
      wind_speed_unit: 'mph',
      temperature_unit: 'fahrenheit',
      precipitation_unit: 'inch',
      timezone: 'GMT',
      timeformat: 'unixtime',
    });
    return { url: `${base}?${q}`, source: recent ? 'Open-Meteo forecast (recent)' : 'Open-Meteo archive (ERA5)' };
  }

  function usgsContinuousUrl(siteNo, fromMs, toMs, apiKey) {
    const q = new URLSearchParams({
      f: 'json',
      monitoring_location_id: `USGS-${siteNo}`,
      parameter_code: '00065',
      time: `${new Date(fromMs).toISOString().slice(0, 19)}Z/${new Date(toMs).toISOString().slice(0, 19)}Z`,
      properties: 'time,value,unit_of_measure',
      skipGeometry: 'true',
      limit: '1000',
    });
    if (apiKey) q.set('api_key', apiKey);
    return `${USGS_API}/continuous/items?${q}`;
  }

  function usgsLegacyUrl(siteNo, fromMs, toMs) {
    const q = new URLSearchParams({
      format: 'json',
      sites: siteNo,
      parameterCd: '00065',
      startDT: `${new Date(fromMs).toISOString().slice(0, 16)}Z`,
      endDT: `${new Date(toMs).toISOString().slice(0, 16)}Z`,
    });
    return `${USGS_LEGACY_IV}?${q}`;
  }

  // ---------------------------------------------------------------------
  // What the history says about a spot
  // ---------------------------------------------------------------------

  // Summarise rated sessions at a spot: how many, average rating, and the
  // gauge and wind ranges of the good (4-5) days. This is the first, plain
  // version of "when is this spot good"; it needs a handful of rated days.
  function spotSummary(sessions) {
    const rated = sessions.filter((s) => Number.isFinite(s.rating));
    const good = rated.filter((s) => s.rating >= 4);
    const bad = rated.filter((s) => s.rating <= 2);
    const range = (arr, key) => {
      const vals = arr.map((s) => s.cond && s.cond[key]).filter(Number.isFinite).sort((a, b) => a - b);
      return vals.length ? { min: vals[0], max: vals[vals.length - 1], n: vals.length } : null;
    };
    return {
      count: sessions.length,
      rated: rated.length,
      avgRating: rated.length ? Math.round((rated.reduce((t, s) => t + s.rating, 0) / rated.length) * 10) / 10 : null,
      goodGauge: range(good, 'gaugeFt'),
      goodWind: range(good, 'windMph'),
      badGauge: range(bad, 'gaugeFt'),
      badWind: range(bad, 'windMph'),
      enough: good.length >= 3,
    };
  }

  // Compare current conditions to a spot's good-day ranges.
  // Returns 'good' | 'off' | 'unknown' with reasons.
  function judgeNow(summary, now) {
    if (!summary.enough) return { verdict: 'unknown', reasons: ['Needs at least 3 sessions rated 4 or 5 here'] };
    const reasons = [];
    let off = false;
    if (summary.goodGauge && Number.isFinite(now.gaugeFt)) {
      const pad = 0.15;
      if (now.gaugeFt < summary.goodGauge.min - pad || now.gaugeFt > summary.goodGauge.max + pad) {
        off = true;
        reasons.push(`Gauge ${now.gaugeFt.toFixed(2)} ft is outside your good days (${summary.goodGauge.min.toFixed(2)}–${summary.goodGauge.max.toFixed(2)} ft)`);
      } else {
        reasons.push(`Gauge ${now.gaugeFt.toFixed(2)} ft is inside your good days`);
      }
    }
    if (summary.goodWind && Number.isFinite(now.windMph)) {
      if (now.windMph > summary.goodWind.max + 2) {
        off = true;
        reasons.push(`Wind ${Math.round(now.windMph)} mph is above your good days (up to ${Math.round(summary.goodWind.max)} mph)`);
      } else {
        reasons.push(`Wind ${Math.round(now.windMph)} mph is within your good days`);
      }
    }
    if (!reasons.length) return { verdict: 'unknown', reasons: ['No current readings to compare'] };
    return { verdict: off ? 'off' : 'good', reasons };
  }

  // ---------------------------------------------------------------------
  // CSV export / import of sessions (spreadsheet-friendly)
  // ---------------------------------------------------------------------

  const CSV_COLUMNS = ['start', 'spot', 'lat', 'lon', 'gauge_site', 'duration_min', 'distance_km', 'rating', 'gauge_ft', 'wind_mph', 'gust_mph', 'wind_dir', 'temp_f', 'precip_in', 'notes', 'source'];

  function csvEscape(v) {
    if (v == null) return '';
    const s = String(v);
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  }

  function sessionsToCsv(log) {
    const spotById = new Map(log.spots.map((s) => [s.id, s]));
    const rows = [CSV_COLUMNS.join(',')];
    log.sessions.forEach((s) => {
      const spot = spotById.get(s.spotId) || {};
      const c = s.cond || {};
      rows.push([
        s.start, spot.name, s.lat ?? spot.lat, s.lon ?? spot.lon, spot.gauge, s.durationMin, s.distanceKm,
        s.rating, c.gaugeFt, c.windMph, c.gustMph, c.windDir, c.tempF, c.precipIn, s.notes, s.source,
      ].map(csvEscape).join(','));
    });
    return rows.join('\n');
  }

  function parseCsv(text) {
    const rows = [];
    let row = [];
    let cur = '';
    let q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) {
        if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch;
      } else if (ch === '"') q = true;
      else if (ch === ',') { row.push(cur); cur = ''; } else if (ch === '\n' || ch === '\r') {
        if (ch === '\r' && text[i + 1] === '\n') i++;
        row.push(cur); rows.push(row); row = []; cur = '';
      } else cur += ch;
    }
    if (cur.length || row.length) { row.push(cur); rows.push(row); }
    return rows.filter((r) => r.some((c) => c.trim() !== ''));
  }

  // CSV made by sessionsToCsv (or by hand with the same headers) -> activities
  // plus the extra fields, so a spreadsheet of past paddles can be imported.
  function csvToSessions(log, text, knownSpots, gauges) {
    const rows = parseCsv(text.replace(/^﻿/, ''));
    if (rows.length < 2) return { added: 0, skipped: 0 };
    const head = rows[0].map((h) => h.trim().toLowerCase());
    const col = (r, name) => { const i = head.indexOf(name); return i === -1 ? '' : (r[i] || '').trim(); };
    const num = (v) => (v === '' ? null : Number(v));
    let added = 0;
    let skipped = 0;
    rows.slice(1).forEach((r) => {
      const startMs = Date.parse(col(r, 'start'));
      const lat = num(col(r, 'lat'));
      const lon = num(col(r, 'lon'));
      if (!Number.isFinite(startMs) || !Number.isFinite(lat) || !Number.isFinite(lon)) { skipped++; return; }
      const res = addActivities(log, [{
        sourceId: `csv-${startMs}-${lat.toFixed(4)}`, source: col(r, 'source') || 'csv', name: '', type: 'paddling',
        startMs, durationMin: num(col(r, 'duration_min')), distanceKm: num(col(r, 'distance_km')), lat, lon,
      }], knownSpots, gauges, { paddleOnly: false });
      if (!res.added) { skipped++; return; }
      const s = log.sessions.find((x) => x.sourceId === `csv-${startMs}-${lat.toFixed(4)}`);
      const spot = log.spots.find((x) => x.id === s.spotId);
      if (spot && col(r, 'spot') && spot.source === 'session' && /^Spot near/.test(spot.name)) spot.name = col(r, 'spot');
      if (spot && col(r, 'gauge_site') && !spot.gauge) { spot.gauge = col(r, 'gauge_site'); spot.gaugeAuto = false; }
      s.rating = num(col(r, 'rating'));
      s.notes = col(r, 'notes');
      const c = {
        gaugeFt: num(col(r, 'gauge_ft')), windMph: num(col(r, 'wind_mph')), gustMph: num(col(r, 'gust_mph')),
        windDir: num(col(r, 'wind_dir')), tempF: num(col(r, 'temp_f')), precipIn: num(col(r, 'precip_in')),
      };
      if (Object.values(c).some((v) => v != null)) s.cond = Object.assign(c, { source: 'csv' });
      added++;
    });
    return { added, skipped };
  }

  // ---------------------------------------------------------------------
  // Private spots: places you don't want on the public site. Imported from a
  // file on your device, kept only in this browser's storage.
  // ---------------------------------------------------------------------

  // Accepts:
  //  - CSV with a name column and lat/lon columns (name, lat, lon, gauge, notes;
  //    or the public list's Name, Notes, Latitude, Longitude)
  //  - GeoJSON (incl. Google Takeout "Saved Places.json")
  //  - KML (unzip a .kmz first)
  function parsePrivateSpots(text, fileName, DOMParserImpl) {
    const name = String(fileName || '').toLowerCase();
    const clean = text.replace(/^\uFEFF/, '');
    const out = [];
    const push = (n, lat, lon, gauge, notes) => {
      lat = Number(lat); lon = Number(lon);
      if (!Number.isFinite(lat) || !Number.isFinite(lon) || (lat === 0 && lon === 0)) return;
      if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return;
      out.push({ name: String(n || '').trim() || `Private spot ${out.length + 1}`, lat, lon, gauge: String(gauge || '').trim(), notes: String(notes || '').trim() });
    };
    if (/\.(geo)?json$/.test(name) || /^\s*[[{]/.test(clean)) {
      const gj = JSON.parse(clean);
      const feats = Array.isArray(gj) ? gj : (gj.features || []);
      feats.forEach((f) => {
        const c = (f.geometry && f.geometry.coordinates) || [];
        const p = f.properties || {};
        const loc = p.location || {};
        push(p.name || p.Title || p.title || loc.name || loc.address, c[1], c[0], p.gauge || p.nearest_gauge_site_no, p.notes || p.description || loc.address);
      });
      return out;
    }
    if (/\.kml$/.test(name) || /<kml[\s>]/i.test(clean)) {
      const Parser = DOMParserImpl || root.DOMParser;
      const doc = new Parser().parseFromString(clean, 'application/xml');
      const marks = doc.getElementsByTagName('Placemark');
      for (let i = 0; i < marks.length; i++) {
        const m = marks[i];
        const txt = (tag) => { const n = m.getElementsByTagName(tag)[0]; return n ? n.textContent.trim() : ''; };
        const coords = txt('coordinates').split(/\s+/)[0].split(',');
        push(txt('name'), coords[1], coords[0], '', txt('description').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '));
      }
      return out;
    }
    const rows = parseCsv(clean);
    if (rows.length < 2) return out;
    const head = rows[0].map((h) => h.trim().toLowerCase());
    const find = (...names) => names.map((n) => head.indexOf(n)).find((i) => i !== -1);
    const iName = find('name', 'title');
    const iLat = find('lat', 'latitude');
    const iLon = find('lon', 'lng', 'long', 'longitude');
    const iGauge = find('gauge', 'gauge_site', 'nearest_gauge_site_no');
    const iNotes = find('notes', 'note', 'description');
    if (iLat === undefined || iLon === undefined) throw new Error('needs lat and lon columns');
    rows.slice(1).forEach((r) => push(iName === undefined ? '' : r[iName], r[iLat], r[iLon], iGauge === undefined ? '' : r[iGauge], iNotes === undefined ? '' : r[iNotes]));
    return out;
  }

  // Add private spots, skipping any within 50 m of one already there.
  function mergePrivateSpots(log, spots) {
    let added = 0;
    let duplicate = 0;
    spots.forEach((s) => {
      if (log.privateSpots.some((p) => haversineKm(p.lat, p.lon, s.lat, s.lon) < 0.05)) { duplicate++; return; }
      log.privateSpots.push(Object.assign({ id: uid('private') }, s));
      added++;
    });
    return { added, duplicate };
  }

  function privateSpotsToCsv(log) {
    const rows = ['name,lat,lon,gauge,notes'];
    log.privateSpots.forEach((s) => rows.push([s.name, s.lat, s.lon, s.gauge, s.notes].map(csvEscape).join(',')));
    return rows.join('\n');
  }

  const api = {
    parsePrivateSpots,
    mergePrivateSpots,
    privateSpotsToCsv,
    STORAGE_KEY,
    SPOT_MATCH_KM,
    AUTO_GAUGE_KM,
    haversineKm,
    uid,
    slug,
    isoDate,
    emptyLog,
    normalizeLog,
    nearestSpot,
    nearestGauge,
    spotForPoint,
    parseGarminSummarized,
    parseTrackXml,
    isPaddleActivity,
    addActivities,
    closestValue,
    parseUsgsContinuous,
    parseUsgsLegacyIv,
    weatherAt,
    weatherUrl,
    usgsContinuousUrl,
    usgsLegacyUrl,
    spotSummary,
    judgeNow,
    sessionsToCsv,
    parseCsv,
    csvToSessions,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TrainingLog = api;
}(typeof window !== 'undefined' ? window : globalThis));
