// Tests for training-log.js. Run: node scripts/test_training_log.js
// The GPX/TCX test needs an XML parser; it runs when @xmldom/xmldom is
// installed (npm i --no-save @xmldom/xmldom) and is skipped otherwise.
'use strict';
const assert = require('assert');
const path = require('path');
const T = require(path.join(__dirname, '..', 'training-log.js'));

let DOMParserImpl = null;
try { ({ DOMParser: DOMParserImpl } = require('@xmldom/xmldom')); } catch (e) { /* optional */ }

let passed = 0;
function test(name, fn) { fn(); passed++; console.log(`ok - ${name}`); }

const known = [
  { id: 'launch-yaman-park', name: 'Yaman Park', lat: 42.6085092, lon: -76.1576747, gauge: '01509000', source: 'curated' },
  { id: 'launch-stewart-park', name: 'Stewart Park', lat: 42.4616703, lon: -76.5033635, gauge: '', source: 'curated' },
];
const gauges = [
  { site_no: '01509000', station_nm: 'TIOUGHNIOGA RIVER AT CORTLAND NY', dec_lat_va: 42.6026667, dec_long_va: -76.1593889 },
  { site_no: '04234000', station_nm: 'FALL CREEK NEAR ITHACA NY', dec_lat_va: 42.4535, dec_long_va: -76.4727 },
];

test('Garmin export (ms + cm) is parsed and filed under the known launch', () => {
  const json = [{ summarizedActivitiesExport: [
    { activityId: 1, name: 'Cortland Kayaking', activityType: 'kayaking_v2', beginTimestamp: Date.UTC(2025, 6, 15, 20), duration: 3600000, distance: 1000000, startLatitude: 42.6088, startLongitude: -76.1580 },
    { activityId: 2, name: 'Cortland Running', activityType: 'running', beginTimestamp: Date.UTC(2025, 6, 16, 20), duration: 1800000, distance: 500000, startLatitude: 42.6, startLongitude: -76.1 },
    { activityId: 3, name: 'Pool', activityType: 'kayaking_v2', beginTimestamp: Date.UTC(2025, 6, 17, 20), duration: 600000, distance: 0 },
  ] }];
  const acts = T.parseGarminSummarized(json);
  assert.strictEqual(acts.length, 3);
  assert.strictEqual(acts[0].durationMin, 60);
  assert.strictEqual(acts[0].distanceKm, 10);
  const log = T.emptyLog();
  const r = T.addActivities(log, acts, known, gauges);
  assert.deepStrictEqual(r, { added: 1, duplicate: 0, noLocation: 1, notPaddling: 1, newSpots: 1 });
  assert.strictEqual(log.spots[0].id, 'launch-yaman-park');
  assert.strictEqual(log.spots[0].gauge, '01509000');
  assert.strictEqual(log.spots[0].gaugeAuto, false);
  const again = T.addActivities(log, acts, known, gauges);
  assert.strictEqual(again.added, 0);
  assert.strictEqual(again.duplicate, 1);
});

test('garmin_pull.py output (seconds + metres, API field names) is parsed', () => {
  const acts = T.parseGarminSummarized({ summarizedActivitiesExport: [
    { activityId: 9, activityName: 'Ithaca Paddling', activityType: { typeKey: 'stand_up_paddleboarding_v2' }, startTimeGMT: '2025-08-01 22:00:00', duration: 5400.5, distance: 9000, startLatitude: 42.47, startLongitude: -76.49 },
  ] });
  assert.strictEqual(acts[0].startMs, Date.UTC(2025, 7, 1, 22));
  assert.strictEqual(acts[0].durationMin, 90);
  assert.strictEqual(acts[0].distanceKm, 9);
  assert.ok(T.isPaddleActivity(acts[0]));
  const log = T.emptyLog();
  T.addActivities(log, acts, known, gauges);
  // 4 km from Stewart Park: a new spot, gauge auto-picked from the nearest (Fall Creek, ~2 km)
  assert.strictEqual(log.spots[0].source, 'session');
  assert.strictEqual(log.spots[0].gauge, '04234000');
  assert.strictEqual(log.spots[0].gaugeAuto, true);
});

test('USGS continuous response -> reading nearest the session', () => {
  const json = { features: [
    { properties: { time: '2025-07-15T20:00:00+00:00', value: '3.79', unit_of_measure: 'ft' } },
    { properties: { time: '2025-07-15T20:15:00+00:00', value: '3.79', unit_of_measure: 'ft' } },
    { properties: { time: '2025-07-15T21:00:00+00:00', value: '3.78', unit_of_measure: 'ft' } },
    { properties: { time: '2025-07-15T21:15:00+00:00', value: '-999999', unit_of_measure: 'ft' } },
  ] };
  const series = T.parseUsgsContinuous(json);
  const hit = T.closestValue(series, Date.UTC(2025, 6, 15, 21, 10), 90 * 60000);
  assert.strictEqual(hit.v, 3.78);
  assert.strictEqual(T.closestValue(series, Date.UTC(2025, 6, 16, 3), 90 * 60000), null);
});

test('USGS URLs carry the site, window and key', () => {
  const u = new URL(T.usgsContinuousUrl('01509000', Date.UTC(2025, 6, 15, 19), Date.UTC(2025, 6, 15, 22), 'k123'));
  assert.strictEqual(u.searchParams.get('monitoring_location_id'), 'USGS-01509000');
  assert.strictEqual(u.searchParams.get('time'), '2025-07-15T19:00:00Z/2025-07-15T22:00:00Z');
  assert.strictEqual(u.searchParams.get('api_key'), 'k123');
  const l = new URL(T.usgsLegacyUrl('01509000', Date.UTC(2025, 6, 15, 19), Date.UTC(2025, 6, 15, 22)));
  assert.strictEqual(l.searchParams.get('startDT'), '2025-07-15T19:00Z');
});

test('Open-Meteo: archive for old days, forecast for the last few', () => {
  const now = Date.UTC(2026, 11, 2);
  assert.ok(T.weatherUrl(42.6, -76.1, '2025-07-15', '2025-07-15', now).url.startsWith('https://archive-api.open-meteo.com/v1/archive?'));
  assert.ok(T.weatherUrl(42.6, -76.1, '2026-11-30', '2026-11-30', now).url.startsWith('https://api.open-meteo.com/v1/forecast?'));
  const json = { hourly: {
    time: [1752609600, 1752613200],
    wind_speed_10m: [2.6, 3.6], wind_gusts_10m: [8.5, 9.2], wind_direction_10m: [329, 334], temperature_2m: [83.1, 82.5], precipitation: [0, 0],
  } };
  const w = T.weatherAt(json, Date.UTC(2025, 6, 15, 21, 10));
  assert.deepStrictEqual(w, { windMph: 3.6, gustMph: 9.2, windDir: 334, tempF: 82.5, precipIn: 0 });
});

test('Spot summary and "good now" verdict', () => {
  const mk = (rating, gaugeFt, windMph) => ({ rating, cond: { gaugeFt, windMph } });
  const sessions = [mk(5, 3.8, 4), mk(4, 4.2, 8), mk(4, 3.6, 6), mk(2, 6.1, 5), mk(1, 2.4, 3), mk(null, 3.9, 4)];
  const sum = T.spotSummary(sessions);
  assert.strictEqual(sum.count, 6);
  assert.strictEqual(sum.rated, 5);
  assert.strictEqual(sum.avgRating, 3.2);
  assert.deepStrictEqual(sum.goodGauge, { min: 3.6, max: 4.2, n: 3 });
  assert.ok(sum.enough);
  assert.strictEqual(T.judgeNow(sum, { gaugeFt: 4.0, windMph: 7 }).verdict, 'good');
  assert.strictEqual(T.judgeNow(sum, { gaugeFt: 5.5, windMph: 7 }).verdict, 'off');
  assert.strictEqual(T.judgeNow(sum, { gaugeFt: 4.0, windMph: 20 }).verdict, 'off');
  assert.strictEqual(T.judgeNow(T.spotSummary(sessions.slice(0, 2)), { gaugeFt: 4 }).verdict, 'unknown');
});

test('CSV round trip keeps ratings, notes and conditions', () => {
  const log = T.emptyLog();
  T.addActivities(log, [{ sourceId: 'm1', source: 'manual', type: 'paddling', startMs: Date.UTC(2025, 6, 15, 20), durationMin: 60, distanceKm: 8, lat: 42.6085, lon: -76.1577 }], known, gauges);
  Object.assign(log.sessions[0], { rating: 5, notes: 'Glassy, "perfect" level, then wind' });
  log.sessions[0].cond = { gaugeFt: 3.79, windMph: 3.6, gustMph: 9.2, windDir: 334, tempF: 82.5, precipIn: 0 };
  const csv = T.sessionsToCsv(log);
  const log2 = T.emptyLog();
  const r = T.csvToSessions(log2, csv, known, gauges);
  assert.deepStrictEqual(r, { added: 1, skipped: 0 });
  const s = log2.sessions[0];
  assert.strictEqual(s.rating, 5);
  assert.strictEqual(s.notes, 'Glassy, "perfect" level, then wind');
  assert.strictEqual(s.cond.gaugeFt, 3.79);
  assert.strictEqual(log2.spots[0].name, 'Yaman Park');
});

test('Private spots: CSV, public-list CSV and Google Takeout GeoJSON', () => {
  const a = T.parsePrivateSpots('name,lat,lon,gauge,notes\n"Secret eddy, upper",42.61,-76.16,01509000,good above 4 ft\nNo coords,,\n', 'private-spots.csv');
  assert.deepStrictEqual(a, [{ name: 'Secret eddy, upper', lat: 42.61, lon: -76.16, gauge: '01509000', notes: 'good above 4 ft' }]);
  const b = T.parsePrivateSpots('\uFEFFName,Notes,Latitude,Longitude,Method\nQuiet cove,,42.50,-76.50,x\n', 'mine.csv');
  assert.strictEqual(b[0].name, 'Quiet cove');
  const takeout = JSON.stringify({ type: 'FeatureCollection', features: [
    { geometry: { coordinates: [-76.3, 42.7], type: 'Point' }, properties: { location: { name: 'Pond launch', address: 'Somewhere NY' } } },
    { geometry: { coordinates: [0, 0], type: 'Point' }, properties: { location: { name: 'No location' } } }] });
  const c = T.parsePrivateSpots(takeout, 'Saved Places.json');
  assert.deepStrictEqual(c.map((x) => x.name), ['Pond launch']);
  assert.throws(() => T.parsePrivateSpots('name,where\nx,y\n', 'bad.csv'), /lat and lon/);
  const log = T.emptyLog();
  assert.deepStrictEqual(T.mergePrivateSpots(log, a.concat(b)), { added: 2, duplicate: 0 });
  assert.deepStrictEqual(T.mergePrivateSpots(log, [{ name: 'Same place', lat: 42.6101, lon: -76.1601 }]), { added: 0, duplicate: 1 });
  const csv = T.privateSpotsToCsv(log);
  assert.ok(csv.startsWith('name,lat,lon,gauge,notes\n"Secret eddy, upper",42.61,-76.16,01509000,good above 4 ft'));
  assert.strictEqual(T.parsePrivateSpots(csv, 'private-spots.csv').length, 2);
  // Older backups without privateSpots still load
  assert.deepStrictEqual(T.normalizeLog({ spots: [], sessions: [] }).privateSpots, []);
});

if (DOMParserImpl) {
  test('Private spots from KML', () => {
    const kml = `<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>
      <Placemark><name>Hidden put-in</name><description><![CDATA[<b>steep</b> bank]]></description><Point><coordinates>-76.21,42.55,0</coordinates></Point></Placemark>
    </Document></kml>`;
    const k = T.parsePrivateSpots(kml, 'spots.kml', DOMParserImpl);
    assert.deepStrictEqual(k, [{ name: 'Hidden put-in', lat: 42.55, lon: -76.21, gauge: '', notes: 'steep bank' }]);
  });
}

if (DOMParserImpl) {
  test('GPX and TCX tracks give start point, time, duration and distance', () => {
    const gpx = `<?xml version="1.0"?><gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><name>Evening paddle</name><type>kayaking</type><trkseg>
      <trkpt lat="42.6085" lon="-76.1577"><time>2025-07-15T20:00:00Z</time></trkpt>
      <trkpt lat="42.6175" lon="-76.1577"><time>2025-07-15T20:30:00Z</time></trkpt>
      <trkpt lat="42.6085" lon="-76.1577"><time>2025-07-15T21:00:00Z</time></trkpt></trkseg></trk></gpx>`;
    const [a] = T.parseTrackXml(gpx, 'x.gpx', DOMParserImpl);
    assert.strictEqual(a.name, 'Evening paddle');
    assert.strictEqual(a.durationMin, 60);
    assert.ok(Math.abs(a.distanceKm - 2.0) < 0.05, `distance ${a.distanceKm}`);
    assert.strictEqual(a.lat, 42.6085);
    const tcx = `<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities><Activity Sport="Other"><Lap><Track>
      <Trackpoint><Time>2025-07-15T20:00:00Z</Time><Position><LatitudeDegrees>42.6085</LatitudeDegrees><LongitudeDegrees>-76.1577</LongitudeDegrees></Position></Trackpoint>
      <Trackpoint><Time>2025-07-15T20:45:00Z</Time><Position><LatitudeDegrees>42.6100</LatitudeDegrees><LongitudeDegrees>-76.1577</LongitudeDegrees></Position></Trackpoint>
      </Track></Lap></Activity></Activities></TrainingCenterDatabase>`;
    const [b] = T.parseTrackXml(tcx, 'y.tcx', DOMParserImpl);
    assert.strictEqual(b.durationMin, 45);
    assert.strictEqual(b.lon, -76.1577);
  });
} else {
  console.log('skip - GPX/TCX test (npm i --no-save @xmldom/xmldom to run it)');
}

console.log(`${passed} tests passed`);
