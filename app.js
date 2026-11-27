(() => {
"use strict";

const STATION = "8721138";
const NOAA = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter";
const LIVE_MAX_AGE_MIN = 30;
const $ = (id) => document.getElementById(id);
const STATUSES = ["Distant", "Approaching", "Near", "Inundated"];
const THR_TEXT = { Distant: "more than 14 m", Approaching: "7 to 14 m", Near: "0 to 7 m", Inundated: "at or past the lane edge" };
const COL = { Distant: "#59a348", Approaching: "#4e6db7", Near: "#e58935", Inundated: "#d73931" };
const q = (s) => `“${s}”`;

function statusFor(d) { return d > 14 ? "Distant" : d > 7 ? "Approaching" : d > 0 ? "Near" : "Inundated"; }
const fmtM = (v) => (v < 0 ? "−" : "") + Math.abs(v).toFixed(1) + " m";

/* ---------- shared widgets ---------- */
function thrHTML(active) {
  return STATUSES.map(s => `<div class="${s}${s === active ? " on" : ""}">${q(s)}<span>${THR_TEXT[s]}</span></div>`).join("");
}
function setBar(el, status, text) {
  el.className = el.className.replace(/\b(Distant|Approaching|Near|Inundated)\b/g, "").trim() + (status ? " " + status : "");
  el.textContent = text != null ? text : (status ? q(status) : "–");
}

/* ---------- time helpers (station wall clock held as UTC ms) ---------- */
function parseStation(s) {
  const m = s.match(/(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/);
  return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
}
function nowStation() {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York", hourCycle: "h23",
    year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
  }).formatToParts(new Date()).map(x => [x.type, x.value]));
  return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute);
}
const ymd = (ms) => new Date(ms).toISOString().slice(0, 10).replace(/-/g, "");
const hhmm = (ms) => new Date(ms).toISOString().slice(11, 16);
const DAY = 86400000, HOUR = 3600000;

/* ---------- tide helpers ---------- */
function interpHilo(ext, t) {
  for (let i = 0; i < ext.length - 1; i++) {
    if (t >= ext[i].t && t <= ext[i + 1].t) {
      const f = (t - ext[i].t) / (ext[i + 1].t - ext[i].t);
      return ext[i].h + (ext[i + 1].h - ext[i].h) * (1 - Math.cos(Math.PI * f)) / 2;
    }
  }
  return null;
}
function curveFromHilo(ext, t0, t1, stepMin = 10) {
  const pts = [];
  for (let t = t0; t <= t1; t += stepMin * 60000) { const h = interpHilo(ext, t); if (h != null) pts.push({ t, h }); }
  return pts;
}
function findExtremes(pts) {
  const out = [];
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i - 1].h, b = pts[i].h, c = pts[i + 1].h;
    if (b > a && b >= c) out.push({ t: pts[i].t, h: b, type: "H" });
    if (b < a && b <= c) out.push({ t: pts[i].t, h: b, type: "L" });
  }
  return out;
}
function tideState(ext, t) { // text for the gray box
  const near = ext.reduce((a, e) => Math.abs(e.t - t) < Math.abs(a.t - t) ? e : a, ext[0]);
  if (Math.abs(near.t - t) <= 30 * 60000) return near.type === "H" ? "High tide" : "Low tide";
  const nxt = ext.find(e => e.t > t);
  if (!nxt) return "–";
  return nxt.type === "H" ? "Rising tide" : "Falling tide";
}
async function getJSON(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
function noaaURL(params) {
  const p = new URLSearchParams({ station: STATION, datum: "MLLW", time_zone: "lst_ldt", units: "metric",
    format: "json", application: "dunlawton_dashboard", ...params });
  return `${NOAA}?${p}`;
}

/* ---------- line chart (video style: left and bottom axes only) ---------- */
function chart(svg, o) {
  const W = o.width || 760, H = o.height || 400, L = 62, R = 16, T = 18, B = 52;
  const X = (t) => L + (t - o.x0) / (o.x1 - o.x0) * (W - L - R);
  const Y = (v) => T + (1 - (v - o.y0) / (o.y1 - o.y0)) * (H - T - B);
  let g = `<line x1="${L}" y1="${T}" x2="${L}" y2="${H - B}" stroke="#222"/><line x1="${L}" y1="${H - B}" x2="${W - R}" y2="${H - B}" stroke="#222"/>`;
  for (const t of o.yticks) {
    g += `<line x1="${L - 5}" y1="${Y(t.v)}" x2="${L}" y2="${Y(t.v)}" stroke="#222"/><text x="${L - 9}" y="${Y(t.v) + 5}" text-anchor="end" font-size="15" fill="#222">${t.label}</text>`;
  }
  for (const t of o.xticks) {
    g += `<line x1="${X(t.v)}" y1="${H - B}" x2="${X(t.v)}" y2="${H - B + 5}" stroke="#222"/><text x="${X(t.v)}" y="${H - B + 22}" text-anchor="middle" font-size="15" fill="#222">${t.label}</text>`;
  }
  if (o.y0 < 0 && o.y1 > 0) g += `<line x1="${L}" y1="${Y(0)}" x2="${W - R}" y2="${Y(0)}" stroke="#bbb"/>`;
  g += `<text x="${(L + W - R) / 2}" y="${H - 8}" text-anchor="middle" font-size="16" fill="#222">${o.xlabel}</text>`;
  g += `<text transform="translate(16 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle" font-size="16" fill="#222">${o.ylabel}</text>`;
  let lastX = -999, flip = false;
  for (const v of (o.vlines || []).slice().sort((a, b) => a.x - b.x)) {
    if (v.x < o.x0 || v.x > o.x1) continue;
    const px = X(v.x); flip = (px - lastX) < 26 ? !flip : false; lastX = px;
    g += `<line x1="${px}" y1="${T}" x2="${px}" y2="${H - B}" stroke="${v.color}" stroke-width="3"/>` +
         `<text transform="translate(${px + (flip ? 18 : -7)} ${T + 8}) rotate(-90)" text-anchor="end" font-size="14" font-weight="700" fill="${v.color}">${v.label}</text>`;
  }
  for (const s of o.series) {
    const d = s.pts.map((p, i) => `${i ? "L" : "M"}${X(p.t).toFixed(1)},${Y(p.h).toFixed(1)}`).join("");
    g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.w || 2.6}" ${s.dash ? 'stroke-dasharray="7 5"' : ""} stroke-linejoin="round"/>`;
  }
  if (o.cursor != null && o.cursor >= o.x0 && o.cursor <= o.x1) {
    g += `<line x1="${X(o.cursor)}" y1="${T}" x2="${X(o.cursor)}" y2="${H - B}" stroke="#222" stroke-dasharray="2 3"/>`;
    if (o.cursorH != null) g += `<circle cx="${X(o.cursor)}" cy="${Y(o.cursorH)}" r="6" fill="#e6007e" stroke="#fff" stroke-width="1.5"/>`;
  }
  if (o.legend) o.legend.forEach((l, i) => {
    g += `<line x1="${L + 14 + i * 140}" y1="${T + 8}" x2="${L + 42 + i * 140}" y2="${T + 8}" stroke="${l.color}" stroke-width="2.6" ${l.dash ? 'stroke-dasharray="7 5"' : ""}/>` +
         `<text x="${L + 48 + i * 140}" y="${T + 13}" font-size="14" fill="#222">${l.label}</text>`;
  });
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = g;
}

/* ---------- plan view (rectified, in metres) ---------- */
const ALONG = [0, 22.8, 43.5], WALL = -27.3;
function planSVG(svg, r) {
  const W = 700, H = 640, L = 78, R = 14, T = 8, B = 70;
  const ax0 = -5, ax1 = 50, y0 = -30, y1 = 52;
  const X = (a) => L + (a - ax0) / (ax1 - ax0) * (W - L - R);
  const Y = (d) => T + (y1 - d) / (y1 - y0) * (H - T - B);
  const rect = (x0, ya, x1, yb, fill) => `<rect x="${X(x0)}" y="${Y(yb)}" width="${X(x1) - X(x0)}" height="${Y(ya) - Y(yb)}" fill="${fill}"/>`;
  let g = rect(ax0, WALL, ax1, 14, "#fff");
  g = rect(ax0, WALL, ax1, 0, "#e8837e") + rect(ax0, 0, ax1, 7, "#edb47d") + rect(ax0, 7, ax1, 14, "#4e6db7") + rect(ax0, 14, ax1, 52, "#9cc592");
  const pts = ALONG.map((a, i) => ({ a, d: r ? r.transects[i] : null })).filter(p => p.d != null);
  // sea: everything seaward of the swash line
  if (pts.length) {
    const poly = [[ax0, pts[0].d], ...pts.map(p => [p.a, p.d]), [ax1, pts[pts.length - 1].d], [ax1, y1], [ax0, y1]];
    g += `<polygon points="${poly.map(p => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join(" ")}" fill="#1f6bb0"/>`;
  } else g += rect(ax0, 14, ax1, 52, "#1f6bb0");
  g += rect(ax0, y0, ax1, WALL, "#2b2b2b");
  g += `<text x="${X(22)}" y="${Y(-28.7)}" text-anchor="middle" font-size="14" fill="#fff">seawall</text>`;
  g += `<text x="${X(22)}" y="${Y(49)}" text-anchor="middle" font-size="19" font-weight="700" fill="#fff">SEA</text>`;
  // zero line (driving lane edge)
  g += `<line x1="${X(ax0)}" y1="${Y(0)}" x2="${X(ax1)}" y2="${Y(0)}" stroke="#111" stroke-width="5"/><line x1="${X(ax0)}" y1="${Y(0)}" x2="${X(ax1)}" y2="${Y(0)}" stroke="#fff" stroke-width="1.6" stroke-dasharray="4 3"/>`;
  // transects
  ALONG.forEach((a, i) => {
    g += `<line x1="${X(a)}" y1="${Y(WALL)}" x2="${X(a)}" y2="${Y(40)}" stroke="#444" stroke-width="1" opacity=".75"/>`;
    g += `<rect x="${X(a) - 17}" y="${Y(45)}" width="34" height="24" rx="4" fill="#fff"/><text x="${X(a)}" y="${Y(45) + 17}" text-anchor="middle" font-size="15" font-weight="700">T${i + 1}</text>`;
  });
  // swash line
  if (pts.length > 1) {
    const d = pts.map((p, i) => `${i ? "L" : "M"}${X(p.a).toFixed(1)},${Y(p.d).toFixed(1)}`).join("");
    const ext = `M${X(ax0)},${Y(pts[0].d)} ${d.replace(/^M/, "L")} L${X(ax1)},${Y(pts[pts.length - 1].d)}`;
    g += `<path d="${ext}" fill="none" stroke="#fff" stroke-width="9" stroke-linejoin="round"/><path d="${ext}" fill="none" stroke="#e6007e" stroke-width="5" stroke-linejoin="round"/>`;
  } else if (pts.length === 1) {
    g += `<line x1="${X(ax0)}" x2="${X(ax1)}" y1="${Y(pts[0].d)}" y2="${Y(pts[0].d)}" stroke="#fff" stroke-width="9"/><line x1="${X(ax0)}" x2="${X(ax1)}" y1="${Y(pts[0].d)}" y2="${Y(pts[0].d)}" stroke="#e6007e" stroke-width="5"/>`;
  }
  pts.forEach(p => { g += `<circle cx="${X(p.a)}" cy="${Y(p.d)}" r="8" fill="#e6007e" stroke="#fff" stroke-width="2.5"/>`; });
  // axes
  g += `<line x1="${L}" y1="${T}" x2="${L}" y2="${H - B}" stroke="#222"/>`;
  [-20, -10, 0, 7, 14, 20, 30, 40].forEach(v => { g += `<line x1="${L - 5}" y1="${Y(v)}" x2="${L}" y2="${Y(v)}" stroke="#222"/><text x="${L - 9}" y="${Y(v) + 5}" text-anchor="end" font-size="15">${v < 0 ? "−" + Math.abs(v) : v}</text>`; });
  [0, 10, 20, 30, 40].forEach(v => { g += `<line x1="${X(v)}" y1="${H - B}" x2="${X(v)}" y2="${H - B + 5}" stroke="#222"/><text x="${X(v)}" y="${H - B + 24}" text-anchor="middle" font-size="15">${v}</text>`; });
  g += `<text x="${(L + W - R) / 2}" y="${H - 14}" text-anchor="middle" font-size="16">along-shore distance (m)</text>`;
  g += `<text transform="translate(18 ${(T + H - B) / 2}) rotate(-90)" text-anchor="middle" font-size="16">distance seaward of the driving lane edge (m)</text>`;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = g;
}

/* ---------- LIVE: tide ---------- */
async function loadTide() {
  const pill = $("tide-pill"), svg = $("tide-chart");
  const now = nowStation(), b = ymd(now - DAY), e = ymd(now + DAY);
  let pred = [], obs = [], ext = null;
  try {
    const j = await getJSON(noaaURL({ product: "predictions", begin_date: b, end_date: e, interval: "6" }));
    if (j.predictions) pred = j.predictions.map(p => ({ t: parseStation(p.t), h: +p.v }));
  } catch (_) {}
  if (!pred.length) {
    try {
      const j = await getJSON(noaaURL({ product: "predictions", begin_date: b, end_date: e, interval: "hilo" }));
      if (j.predictions) {
        ext = j.predictions.map(p => ({ t: parseStation(p.t), h: +p.v, type: p.type }));
        pred = curveFromHilo(ext, ext[0].t, ext[ext.length - 1].t);
      }
    } catch (_) {}
  }
  try {
    const j = await getJSON(noaaURL({ product: "water_level", range: "36" }));
    if (j.data) obs = j.data.filter(d => d.v !== "").map(d => ({ t: parseStation(d.t), h: +d.v }));
  } catch (_) {}

  if (!pred.length && !obs.length) {
    pill.textContent = "Unavailable"; pill.className = "pill warn";
    $("tide-state").textContent = "NOAA data could not be loaded";
    $("tide-now").textContent = ""; $("tide-time").textContent = ""; svg.innerHTML = ""; return;
  }
  if (!ext) ext = findExtremes(pred);
  const series = [], legend = [];
  if (pred.length) { series.push({ pts: pred, color: "#8aa0b8", dash: true, w: 2.2 }); legend.push({ label: "Predicted", color: "#8aa0b8", dash: true }); }
  if (obs.length) { series.push({ pts: obs, color: "#2b5278" }); legend.push({ label: "Observed", color: "#2b5278" }); }

  let cur = null, curT = now, kind = "Predicted";
  if (obs.length && now - obs[obs.length - 1].t < HOUR) { cur = obs[obs.length - 1].h; curT = obs[obs.length - 1].t; kind = "Observed"; }
  else if (pred.length) { const n = pred.reduce((a, p) => Math.abs(p.t - now) < Math.abs(a.t - now) ? p : a); cur = n.h; curT = n.t; }
  pill.textContent = kind; pill.className = "pill " + (kind === "Observed" ? "ok" : "warn");
  $("tide-state").textContent = ext.length ? tideState(ext, now) : "–";
  $("tide-time").textContent = `${hhmm(curT)} EDT · ${kind.toLowerCase()}`;
  $("tide-now").textContent = cur != null ? `${cur.toFixed(2)} m MLLW` : "–";
  const nxt = ext.find(x => x.t > now);
  $("tide-next").textContent = nxt ? `Next ${nxt.type === "H" ? "high" : "low"} tide: ${hhmm(nxt.t)} (${nxt.h.toFixed(2)} m)` : "";

  const all = series.flatMap(s => s.pts), x0 = Math.min(...all.map(p => p.t)), x1 = Math.max(...all.map(p => p.t));
  const lo = Math.min(...all.map(p => p.h)), hi = Math.max(...all.map(p => p.h));
  const y0 = Math.floor((lo - 0.1) * 5) / 5, y1 = Math.ceil((hi + 0.1) * 5) / 5;
  const yticks = []; for (let v = y0; v <= y1 + 1e-6; v += 0.2) yticks.push({ v, label: v.toFixed(1) });
  const xticks = []; for (let t = Math.ceil(x0 / (6 * HOUR)) * 6 * HOUR; t <= x1; t += 6 * HOUR) xticks.push({ v: t, label: hhmm(t) === "00:00" ? `${new Date(t).getUTCMonth() + 1}/${new Date(t).getUTCDate()}` : hhmm(t) });
  chart(svg, { series, legend, x0, x1, y0, y1, yticks, xticks, cursor: now, cursorH: cur, xlabel: "Time (EDT)", ylabel: "water level (m MLLW)", width: 1000, height: 380 });
}

/* ---------- LIVE: status ---------- */
async function loadLiveStatus() {
  const pill = $("live-pill");
  try {
    const j = await getJSON("data/latest_status.json?" + Date.now());
    if (!j.updated || !j.status) throw new Error("empty");
    const ageMin = (Date.now() - new Date(j.updated).getTime()) / 60000, fresh = ageMin <= LIVE_MAX_AGE_MIN;
    pill.textContent = fresh ? "Current" : "Older than " + LIVE_MAX_AGE_MIN + " min"; pill.className = "pill " + (fresh ? "ok" : "warn");
    setBar($("live-bar"), j.status);
    $("live-time").textContent = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date(j.updated));
    const d = Math.min(...[j.swash_line_m, j.swash_limit_m].filter(v => v != null));
    $("live-dist").textContent = isFinite(d) ? fmtM(d) : "–";
    $("live-thr").innerHTML = thrHTML(j.status);
  } catch (_) {
    // No live result published: show the most recent analysed observation from the published record, clearly labelled.
    try {
      const rp = await getJSON("data/replay.json");
      const last = rp.readings[rp.readings.length - 1];
      const mon = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
      const [y, mo, dd] = last.date.split("-");
      pill.textContent = "Last analysed observation, not live"; pill.className = "pill warn";
      setBar($("live-bar"), last.status);
      $("live-time").textContent = dd + " " + mon[+mo - 1] + " " + y + ", " + last.time;
      $("live-dist").textContent = fmtM(last.closest_m);
      $("live-thr").innerHTML = thrHTML(last.status);
      $("live-note").innerHTML = "No live result has been published. This is the last analysed observation from the study record (" + dd + " " + mon[+mo - 1] + " " + y + ", " + last.time + " EDT). A live result appears here when <code>data/latest_status.json</code> is written by the camera workflow.";
    } catch (_e) {
      pill.textContent = "No result"; pill.className = "pill warn";
      setBar($("live-bar"), null, "No result yet");
      $("live-time").textContent = "–"; $("live-dist").textContent = "–";
      $("live-thr").innerHTML = thrHTML(null);
    }
  }
}

/* ---------- FRAMES tab ---------- */
let frames = [], frTimer = null;
function showFrame(i) {
  const f = frames[i]; if (!f) return;
  const n = String(f.id).padStart(2, "0");
  $("fr-cam").src = `assets/frames/f${n}_cam.jpg`; $("fr-cls").src = `assets/frames/f${n}_cls.jpg`;
  setBar($("fr-bar"), f.status);
  $("fr-time").textContent = f.time; $("fr-dist").textContent = fmtM(f.dist_m);
  $("fr-thr").innerHTML = thrHTML(f.status);
  $("fr-slider").value = i;
}
function togglePlay(btn, getI, setI, max, ms, timerKey) {
  if (timers[timerKey]) { clearInterval(timers[timerKey]); timers[timerKey] = null; btn.textContent = "Play"; return; }
  btn.textContent = "Pause";
  if (getI() >= max) setI(0);
  timers[timerKey] = setInterval(() => {
    if (getI() >= max) { clearInterval(timers[timerKey]); timers[timerKey] = null; btn.textContent = "Play"; return; }
    setI(getI() + 1);
  }, ms);
}
const timers = {};

/* ---------- CAMERA vs TIDE tab ---------- */
let replay = null, ext = [];
const DAYWIN = { "2025-06-22": [8, 19.5], "2025-06-24": [8, 16] };
function dayRows() { return replay.readings.filter(r => r.date === $("cvt-day").value); }
function renderCvt() {
  if (!replay) return;
  const rows = dayRows(), i = +$("cvt-slider").value, r = rows[i]; if (!r) return;
  const day = r.date, d0 = Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8, 10));
  $("cvt-date").textContent = `${+day.slice(5, 7)}/${+day.slice(8, 10)}/${day.slice(0, 4)}`;
  setBar($("cvt-bar"), r.status, `Camera: ${q(r.status)}`);
  planSVG($("cvt-plan"), r);
  const [h0, h1] = DAYWIN[day], x0 = d0 + h0 * HOUR, x1 = d0 + h1 * HOUR;
  const t = parseStation(`${r.date} ${r.time}`), h = interpHilo(ext, t);
  $("cvt-tstate").textContent = tideState(ext, t);
  $("cvt-time").textContent = r.time; $("cvt-h").textContent = h != null ? `${h.toFixed(2)} m MLLW` : "–";
  // first image classified in each status, shown once reached
  const seen = {}, vlines = [];
  for (const rr of rows) {
    if (rr.status !== "Distant" && !seen[rr.status]) {
      seen[rr.status] = 1;
      const tt = parseStation(`${rr.date} ${rr.time}`);
      if (tt <= t) vlines.push({ x: tt, color: COL[rr.status], label: `${q(rr.status)} ${rr.time}` });
    }
  }
  const xticks = []; for (let hr = Math.ceil(h0); hr <= h1; hr += 2) xticks.push({ v: d0 + hr * HOUR, label: String(hr).padStart(2, "0") + ":00" });
  const yticks = [-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0].map(v => ({ v, label: v.toFixed(1) }));
  chart($("cvt-tide"), { series: [{ pts: curveFromHilo(ext, x0, x1), color: "#2b5278" }], x0, x1, y0: -0.3, y1: 1.15, xticks, yticks,
    vlines, cursor: t, cursorH: h, xlabel: "Time (EDT)", ylabel: "water level (m MLLW)", width: 600, height: 480 });
  $("cvt-note").textContent = vlines.length ? "Vertical lines mark the first image classified in each status." : "";
  $("cvt-slider").value = i;
}
function fillDay() {
  const rows = dayRows(); $("cvt-slider").max = Math.max(rows.length - 1, 0); $("cvt-slider").value = 0; renderCvt();
}

/* ---------- HOW tab ---------- */
const HOW = [
  ["Camera image", "The beach camera records a frame every 6 minutes. Each frame is aligned to one fixed view.", () => `<img src="assets/step1_camera.jpg" alt="Camera image">`],
  ["Class map", "A neural network labels every pixel: sky, sea, wet sand, dry sand or beach object.", () => `<img src="assets/step2_classmap.jpg" alt="Class map">`],
  ["Swash line and limit", "The edge of the sea is the swash line. The landward edge of the wet sand is the swash limit.", () => `<img src="assets/step3_swash.jpg" alt="Swash line and limit">`],
  ["Rectified view in meters", "The line is read on transects T1 to T3 and converted to meters from the driving lane edge.", () => `<svg id="how-plan" role="img" aria-label="Rectified view"></svg>`],
  ["Management status", "The smallest distance across the three transects sets the status.", () => `<div class="bar big" id="how-bar" style="margin-top:10px"></div><p class="label" id="how-min" style="margin-top:12px"></p><div class="thr" id="how-thr"></div>`],
];
let howI = 0, howAuto = true;
function showHow(i) {
  howI = i;
  const st = $("how-stage"); st.innerHTML = HOW[i][2](); $("how-cap").textContent = HOW[i][1];
  document.querySelectorAll("#how-steps button").forEach((b, k) => { b.className = k === i ? "on" : (k > i ? "off" : ""); });
  const ex = replay && replay.readings.find(r => r.date === "2025-06-22" && r.time === "16:09");
  if (i === 3 && ex) planSVG($("how-plan"), ex);
  if (i === 4 && ex) {
    setBar($("how-bar"), ex.status); $("how-min").textContent = `Smallest distance across T1 to T3: ${ex.closest_m.toFixed(1)} m`;
    $("how-thr").innerHTML = thrHTML(ex.status);
  }
}
function buildHow() {
  $("how-steps").innerHTML = HOW.map((s, i) => `<button type="button" data-i="${i}"><b>${i + 1}</b>${s[0]}</button>`).join("");
  $("how-steps").onclick = (e) => { const b = e.target.closest("button"); if (b) { howAuto = false; showHow(+b.dataset.i); } };
  showHow(0);
  setInterval(() => { if (howAuto && $("tab-how").classList.contains("on")) showHow((howI + 1) % HOW.length); }, 4500);
}

/* ---------- tabs + init ---------- */
function setTab(name) {
  document.querySelectorAll("nav button").forEach(b => b.classList.toggle("on", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach(t => t.classList.toggle("on", t.id === "tab-" + name));
  if (name !== "frames" && timers.fr) { clearInterval(timers.fr); timers.fr = null; $("fr-play").textContent = "Play"; }
  if (name !== "cvt" && timers.cvt) { clearInterval(timers.cvt); timers.cvt = null; $("cvt-play").textContent = "Play"; }
  if (name === "how") showHow(howI);
  if (location.hash.slice(1) !== name) history.replaceState(null, "", "#" + name);
}

async function init() {
  $("nav").onclick = (e) => { const b = e.target.closest("button"); if (b) setTab(b.dataset.tab); };
  $("live-thr").innerHTML = thrHTML(null);
  loadLiveStatus(); loadTide();
  setInterval(loadTide, 5 * 60000); setInterval(loadLiveStatus, 60000);

  try { frames = await getJSON("data/frames.json"); $("fr-slider").max = frames.length - 1; showFrame(0); } catch (_) {}
  $("fr-slider").oninput = (e) => showFrame(+e.target.value);
  $("fr-play").onclick = () => togglePlay($("fr-play"), () => +$("fr-slider").value, (v) => showFrame(v), frames.length - 1, 700, "fr");

  try {
    replay = await getJSON("data/replay.json");
    ext = replay.tide_hilo.map(x => ({ t: parseStation(x.t), h: x.h, type: x.type }));
    fillDay();
  } catch (_) {}
  $("cvt-day").onchange = fillDay;
  $("cvt-slider").oninput = renderCvt;
  $("cvt-play").onclick = () => togglePlay($("cvt-play"), () => +$("cvt-slider").value, (v) => { $("cvt-slider").value = v; renderCvt(); }, +$("cvt-slider").max, 450, "cvt");

  buildHow();
  const h = location.hash.slice(1); if (["live", "frames", "cvt", "how"].includes(h)) setTab(h);
}
init();
})();
