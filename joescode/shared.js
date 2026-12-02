// Shared helpers used by windy-style-map.html, add-location.html, and
// review.html. Keeping USGS/weather/routing fetch logic in one place avoids
// pages drifting apart when one gets a bug fix and the others don't.

// ---------------------------------------------------------------------------
// USGS gauges (gage height, parameter 00065)
//
// Primary source: the USGS Water Data API (api.waterdata.usgs.gov). USGS is
// retiring the old WaterServices feed (waterservices.usgs.gov) in the first
// quarter of 2027, so the old calls below are only a fallback while it still
// answers. Delete the *Legacy functions once it is gone.
//
// One "latest-continuous" request returns every NY stream gauge's newest
// reading with its location, so the map loads in one request and popups
// reuse those readings instead of asking USGS again. That matters because
// the new API rate-limits by the hour.
// ---------------------------------------------------------------------------

const USGS_API = 'https://api.waterdata.usgs.gov/ogcapi/v1/collections';
// Old feed's siteStatus=active had no exact match in the new API; treat a gauge
// as active if it has reported within this many days.
const USGS_ACTIVE_DAYS = 183;
// Reuse a gauge reading for this long before asking USGS again.
const USGS_READING_TTL_MS = 15 * 60 * 1000;

const gaugeReadingCache = new Map(); // site_no -> { reading, fetchedAt }
const gaugeNameCache = new Map(); // site_no -> station name

function parseRdb(text) {
  const lines = text.split(/\r?\n/).filter((line) => line.trim().length > 0 && !line.startsWith('#'));
  if (lines.length < 2) return [];
  const header = lines[0].split('\t');
  return lines.slice(2).map((line) => {
    const values = line.split('\t');
    return header.reduce((obj, key, index) => {
      obj[key] = values[index] === undefined ? '' : values[index];
      return obj;
    }, {});
  }).filter((site) => site.dec_lat_va && site.dec_long_va);
}

// Turn latest-continuous features into one newest gage-height reading per
// site, in feet. Returns Map(site_no -> { value, unit, time, lat, lon }).
function newestUsgsReadings(features) {
  const bySite = new Map();
  (features || []).forEach((feature) => {
    const p = feature?.properties || {};
    const id = String(p.monitoring_location_id || '');
    if (!id.startsWith('USGS-')) return;
    const unit = String(p.unit_of_measure || 'ft');
    if (!unit.toLowerCase().startsWith('ft')) return;
    const num = parseFloat(p.value);
    if (!Number.isFinite(num) || num < -1000) return; // -999999 means no data
    const timeMs = Date.parse(p.time);
    if (Number.isNaN(timeMs)) return;
    const siteNo = id.slice('USGS-'.length);
    const coords = feature.geometry?.coordinates || [];
    const prev = bySite.get(siteNo);
    if (prev && prev.timeMs >= timeMs) return;
    bySite.set(siteNo, {
      value: String(num),
      unit: 'ft',
      time: p.time,
      timeMs,
      lon: coords[0],
      lat: coords[1],
    });
  });
  return bySite;
}

async function fetchUsgsJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`USGS Water Data API returned ${response.status}`);
  return response.json();
}

async function loadGaugeNamesFromLocalJson() {
  if (gaugeNameCache.size) return;
  try {
    const res = await fetch('usgs-ny-sites.json');
    if (!res.ok) return;
    const sites = await res.json();
    sites.forEach((s) => { if (s.site_no && s.station_nm) gaugeNameCache.set(String(s.site_no), s.station_nm); });
  } catch (err) {
    console.warn('Could not read usgs-ny-sites.json for gauge names', err);
  }
}

// Station name for one gauge, from the local list or, failing that, USGS.
async function fetchGaugeName(siteNo) {
  if (gaugeNameCache.has(siteNo)) return gaugeNameCache.get(siteNo);
  const data = await fetchUsgsJson(`${USGS_API}/monitoring-locations/items/USGS-${encodeURIComponent(siteNo)}?f=json`);
  const name = data?.properties?.monitoring_location_name || '';
  if (name) gaugeNameCache.set(siteNo, name);
  return name;
}

async function fetchGaugeSitesModern() {
  const url = `${USGS_API}/latest-continuous/items?f=json&parameter_code=00065`
    + `&state_name=${encodeURIComponent('New York')}&site_type_code=ST&limit=10000`;
  const [data] = await Promise.all([fetchUsgsJson(url), loadGaugeNamesFromLocalJson()]);
  const readings = newestUsgsReadings(data.features);
  const cutoff = Date.now() - USGS_ACTIVE_DAYS * 24 * 60 * 60 * 1000;
  const fetchedAt = Date.now();
  const sites = [];
  readings.forEach((r, siteNo) => {
    if (r.timeMs < cutoff) return;
    if (!Number.isFinite(r.lat) || !Number.isFinite(r.lon)) return;
    gaugeReadingCache.set(siteNo, { reading: { value: r.value, unit: r.unit, time: r.time }, fetchedAt });
    sites.push({
      site_no: siteNo,
      station_nm: gaugeNameCache.get(siteNo) || '',
      dec_lat_va: r.lat,
      dec_long_va: r.lon,
    });
  });
  sites.sort((a, b) => a.site_no.localeCompare(b.site_no));
  return sites;
}

async function fetchGaugeSitesLegacy() {
  const url = 'https://waterservices.usgs.gov/nwis/site/?format=rdb&stateCd=NY&siteType=ST&parameterCd=00065&siteStatus=active';
  const response = await fetch(url);
  if (!response.ok) throw new Error('Unable to fetch USGS sites');
  return parseRdb(await response.text());
}

async function fetchGaugeSites() {
  const sources = [
    ['USGS Water Data API', fetchGaugeSitesModern],
    ['old USGS WaterServices feed', fetchGaugeSitesLegacy],
  ];
  for (const [label, load] of sources) {
    try {
      const sites = await load();
      if (sites && sites.length) return sites;
      throw new Error(`Parsed zero sites from the ${label}`);
    } catch (err) {
      console.warn(`Gauge list from the ${label} failed`, err);
    }
  }
  try {
    const fallback = await fetch('usgs-ny-sites.json');
    if (!fallback.ok) throw new Error('Fallback JSON not found');
    return await fallback.json();
  } catch (err2) {
    console.error('Fallback failed', err2);
    return [];
  }
}

async function fetchGaugeWaterHeightModern(siteNo) {
  const url = `${USGS_API}/latest-continuous/items?f=json&parameter_code=00065`
    + `&monitoring_location_id=${encodeURIComponent(`USGS-${siteNo}`)}`;
  const data = await fetchUsgsJson(url);
  const r = newestUsgsReadings(data.features).get(siteNo);
  return r ? { value: r.value, unit: r.unit, time: r.time } : null;
}

async function fetchGaugeWaterHeightLegacy(siteNo) {
  const url = `https://waterservices.usgs.gov/nwis/iv/?format=json&sites=${encodeURIComponent(siteNo)}&parameterCd=00065&siteStatus=active`;
  const response = await fetch(url);
  if (!response.ok) throw new Error('Failed to fetch water height');
  const data = await response.json();
  const timeSeries = data.value?.timeSeries || [];
  if (timeSeries.length === 0) return null;
  const reading = timeSeries[0].values?.[0]?.value?.[0];
  if (!reading) return null;
  return {
    value: reading.value,
    unit: timeSeries[0].variable?.unit?.unitCode || 'ft',
    time: reading.dateTime,
  };
}

// Newest gage height for one site: { value, unit: 'ft', time } or null.
async function fetchGaugeWaterHeight(siteNo) {
  const key = String(siteNo);
  const cached = gaugeReadingCache.get(key);
  if (cached && Date.now() - cached.fetchedAt < USGS_READING_TTL_MS) return cached.reading;
  let reading;
  try {
    reading = await fetchGaugeWaterHeightModern(key);
  } catch (err) {
    console.warn('USGS Water Data API failed, trying the old feed', err);
    reading = await fetchGaugeWaterHeightLegacy(key);
  }
  gaugeReadingCache.set(key, { reading, fetchedAt: Date.now() });
  return reading;
}

// weather.gov point lookups don't change minute to minute, so cache them
// per session instead of re-fetching every time a popup is reopened.
const weatherCache = new Map();

async function fetchWeather(lat, lon) {
  const key = `${lat.toFixed(4)},${lon.toFixed(4)}`;
  if (weatherCache.has(key)) return weatherCache.get(key);

  const pointRes = await fetch(`https://api.weather.gov/points/${lat.toFixed(4)},${lon.toFixed(4)}`);
  if (!pointRes.ok) throw new Error('Weather point lookup failed');
  const pointData = await pointRes.json();
  const forecastUrl = pointData.properties?.forecastHourly || pointData.properties?.forecast;
  if (!forecastUrl) throw new Error('No forecast available for this location');
  const forecastRes = await fetch(forecastUrl);
  if (!forecastRes.ok) throw new Error('Weather forecast fetch failed');
  const forecastData = await forecastRes.json();
  const now = forecastData.properties?.periods?.[0];
  if (!now) throw new Error('No forecast periods returned');

  const result = {
    temperature: now.temperature,
    unit: now.temperatureUnit,
    short: now.shortForecast,
    humidity: now.relativeHumidity?.value,
    windSpeed: now.windSpeed,
    windDirection: now.windDirection,
    detailed: now.detailedForecast,
  };
  weatherCache.set(key, result);
  return result;
}

const geocodeCache = new Map();

async function geocodeAddress(query) {
  const key = query.trim().toLowerCase();
  if (geocodeCache.has(key)) return geocodeCache.get(key);
  const url = `https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(query)}`;
  const res = await fetch(url, { headers: { 'Accept': 'application/json' } });
  if (!res.ok) throw new Error('Address lookup failed');
  const data = await res.json();
  if (!data.length) throw new Error('Address not found');
  const result = { lat: parseFloat(data[0].lat), lon: parseFloat(data[0].lon) };
  geocodeCache.set(key, result);
  return result;
}

const driveInfoCache = new Map();

async function fetchDriveInfo(originLat, originLon, destLat, destLon) {
  const key = `${originLat.toFixed(4)},${originLon.toFixed(4)}->${destLat.toFixed(4)},${destLon.toFixed(4)}`;
  if (driveInfoCache.has(key)) return driveInfoCache.get(key);
  const url = `https://router.project-osrm.org/route/v1/driving/${originLon},${originLat};${destLon},${destLat}?overview=false`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Routing request failed');
  const data = await res.json();
  if (data.code !== 'Ok' || !data.routes || !data.routes.length) throw new Error('No route found');
  const route = data.routes[0];
  const result = { distance: route.distance, duration: route.duration };
  driveInfoCache.set(key, result);
  return result;
}

function formatDriveDistance(meters) {
  const miles = meters / 1609.344;
  return miles >= 10 ? `${Math.round(miles)} mi` : `${miles.toFixed(1)} mi`;
}

function formatDriveDuration(seconds) {
  const mins = Math.round(seconds / 60);
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m ? `${h} hr ${m} min` : `${h} hr`;
}

function getCurrentPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) return reject(new Error('Geolocation not supported'));
    navigator.geolocation.getCurrentPosition(resolve, reject, {
      timeout: 10000,
      maximumAge: 300000,
    });
  });
}
