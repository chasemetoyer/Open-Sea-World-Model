"use strict";
// Open-Sea Stage 10 demo: five simultaneous panels over the sequences built on the Volume
// (experiments/stage_10_demo.py). Everything drawn comes from the engine's own records: the evidence in memory, the
// hypotheses' structures, weights and lineage, and their predicted measurement events (per-cell probabilities, not
// generated images). No third-party code and no requests other than this site's own files.

const RAMP_LIGHT = ["#eefaf5", "#d0f2e6", "#a8e6d2", "#76d8ba", "#3fc6a0", "#00ad8a", "#008f73", "#00735d", "#00574a"];
const RAMP_DARK = ["#121f1b", "#14362d", "#134f41", "#116955", "#0b846a", "#1da081", "#4dbc9d", "#86d6bc", "#c1eedf"];
const OPS = { from_scratch: "proposed from scratch", modify: "modified from", replace: "replaced part of" };
const state = { summary: null, data: null, label: null, i: 0, playing: null, lastOf: null, zmin: -3 };

// ----------------------------------------------------------------------------- small helpers

function css(name) { return getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(name).trim(); }
function dark() { return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches; }
function h(tag, props, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === "style") Object.assign(el.style, v);
    else if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.appendChild(typeof c === "string" || typeof c === "number" ? document.createTextNode(String(c)) : c);
  }
  return el;
}
function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function rgba(c, a) { const [r, g, b] = hex(c); return `rgba(${r},${g},${b},${a})`; }
function ramp(p) {
  const steps = dark() ? RAMP_DARK : RAMP_LIGHT;
  const x = Math.max(0, Math.min(1, p)) * (steps.length - 1);
  const k = Math.min(Math.floor(x), steps.length - 2), f = x - k;
  const a = hex(steps[k]), b = hex(steps[k + 1]);
  return `rgb(${a.map((v, j) => Math.round(v + (b[j] - v) * f)).join(",")})`;
}
function fmt(x, d = 3) { return x === null || x === undefined || Number.isNaN(x) ? "–" : Number(x).toFixed(d); }
function signed(x, d = 4) { return x === null || x === undefined ? "–" : (x >= 0 ? "+" : "−") + Math.abs(x).toFixed(d); }
function pct(w) { return `${(100 * w).toFixed(w >= 0.1 ? 0 : 1)}%`; }
async function getJSON(url) {
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
function sizeCanvas(canvas, w, hgt) {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(hgt * dpr);
  canvas.style.aspectRatio = `${w} / ${hgt}`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}
function u8(b64) {
  if (!b64) return null;
  const s = atob(b64), a = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  return a;
}
function bit(bytes, i) { return (bytes[i >> 3] >> (7 - (i & 7))) & 1; }
// where one hypothesis's predicted probabilities differ from the leading one's (uint8 steps; display.diff_min)
function differs(a, lead) {
  if (!a || !lead) return null;
  const min = (state.data.display && state.data.display.diff_min) || 3, mask = new Uint8Array(a.length);
  let n = 0, max = 0;
  for (let i = 0; i < a.length; i++) {
    const d = Math.abs(a[i] - lead[i]);
    if (d >= min) { mask[i] = 1; n++; }
    if (d > max) max = d;
  }
  return { mask, n, max: max / 255 };
}
function hatch(ctx, color) {
  const c = document.createElement("canvas");
  c.width = c.height = 7;
  const x = c.getContext("2d");
  x.strokeStyle = color;
  x.lineWidth = 1.3;
  x.beginPath(); x.moveTo(-1, 8); x.lineTo(8, -1); x.stroke();
  return ctx.createPattern(c, "repeat");
}
function rel(t) { return t - state.data.clip_s[0]; }
function dims() { const g = state.data.grid; return { S: g.sector_edges_deg.length - 1, R: g.range_edges_m.length - 1, B: g.bands }; }
function maxRange() { return (state.data.fan && state.data.fan.max_range_m) || 15; }

// ----------------------------------------------------------------------------- fan (bearing x range) geometry

function fanGeom(W, H, maxR, pad = 6) {
  const half = 40 * Math.PI / 180;
  const scale = Math.min((H - pad - 12) / maxR, (W / 2 - pad - 8) / (maxR * Math.sin(half)));
  return { ox: W / 2, oy: H - pad, scale, maxR };
}
function ang(theta) { return (theta - 90) * Math.PI / 180; }
function pt(g, theta, r) { const a = ang(theta); return [g.ox + Math.cos(a) * r * g.scale, g.oy + Math.sin(a) * r * g.scale]; }
function sector(ctx, g, th0, th1, r0, r1) {
  ctx.beginPath();
  ctx.arc(g.ox, g.oy, r1 * g.scale, ang(th0), ang(th1));
  ctx.arc(g.ox, g.oy, Math.max(r0, 0) * g.scale, ang(th1), ang(th0), true);
  ctx.closePath();
}
function eachCell(g, fn) {
  const se = state.data.grid.sector_edges_deg, re = state.data.grid.range_edges_m;
  for (let s = 0; s < se.length - 1; s++) {
    for (let k = 0; k < re.length - 1; k++) {
      if (re[k] >= g.maxR) continue;
      fn(s, k, se[s], se[s + 1], re[k], Math.min(re[k + 1], g.maxR));
    }
  }
}
function wedgeOutline(ctx, g, rings = true) {
  const se = state.data.grid.sector_edges_deg, lo = se[0], hi = se[se.length - 1];
  ctx.strokeStyle = css("--axis");
  ctx.lineWidth = 1;
  sector(ctx, g, lo, hi, state.data.grid.range_edges_m[0], g.maxR);
  ctx.stroke();
  if (!rings) return;
  ctx.fillStyle = css("--text-secondary");
  ctx.font = "10.5px system-ui, sans-serif";
  for (const m of [2, 5, 10]) {
    if (m >= g.maxR * 0.97) continue;
    ctx.beginPath();
    ctx.arc(g.ox, g.oy, m * g.scale, ang(lo), ang(hi));
    ctx.strokeStyle = css("--grid");
    ctx.stroke();
    const [x, y] = pt(g, hi, m);
    ctx.fillText(`${m} m`, x + 3, y + 3);
  }
  ctx.fillStyle = css("--text-primary");
  ctx.beginPath(); ctx.moveTo(g.ox, g.oy - 7); ctx.lineTo(g.ox - 5, g.oy + 2); ctx.lineTo(g.ox + 5, g.oy + 2); ctx.closePath(); ctx.fill();
}

// a probability map on the sonar grid (aqua ramp) or an event map (sensor colour)
function drawSonarMap(canvas, values, observed, kind, W = 300, aspect = 0.56, mark = null) {
  const H = Math.round(W * aspect), ctx = sizeCanvas(canvas, W, H), g = fanGeom(W, H, maxRange());
  const { R } = dims();
  ctx.fillStyle = css("--surface-1");
  ctx.fillRect(0, 0, W, H);
  const flat = values && !Array.isArray(values) ? values : null;
  eachCell(g, (s, k, a0, a1, r0, r1) => {
    const seen = observed ? (Array.isArray(observed) ? observed[s][k] === 1 : true) : true;
    let fill;
    if (!seen) fill = css("--grid");
    else if (!values) fill = css("--surface-1");
    else {
      const v = flat ? flat[s * R + k] : values[s][k];
      fill = kind === "prob" ? ramp(v / 255) : (v ? css("--acoustic") : css("--surface-1"));
    }
    sector(ctx, g, a0, a1, r0, r1);
    ctx.fillStyle = fill;
    ctx.fill();
  });
  wedgeOutline(ctx, g, false);
  if (mark) {                                  // cells where this prediction differs from the leading hypothesis's
    ctx.strokeStyle = css("--unresolved");
    ctx.lineWidth = 1.5;
    eachCell(g, (s, k, a0, a1, r0, r1) => { if (mark[s * R + k]) { sector(ctx, g, a0, a1, r0, r1); ctx.stroke(); } });
  }
}
function drawCameraMap(canvas, values, kind, W = 300, mark = null) {
  const d = state.data, [IW, IH] = d.image_size, H = Math.round(W * IH / IW);
  const ctx = sizeCanvas(canvas, W, H), { B } = dims();
  ctx.fillStyle = css("--surface-1");
  ctx.fillRect(0, 0, W, H);
  const xs = d.camera_sector_x.map(x => x * W / IW), flat = values && !Array.isArray(values) ? values : null;
  for (let s = 0; s < xs.length - 1; s++) {
    for (let b = 0; b < B; b++) {
      const v = values ? (flat ? flat[s * B + b] : values[s][b]) : 0;
      ctx.fillStyle = kind === "prob" ? ramp(v / 255) : (v ? css("--optical") : css("--surface-1"));
      ctx.fillRect(xs[s], b * H / B, xs[s + 1] - xs[s] - 0.6, H / B - 0.6);
    }
  }
  ctx.strokeStyle = css("--axis");
  ctx.strokeRect(xs[0] + 0.5, 0.5, xs[xs.length - 1] - xs[0] - 1, H - 1);
  if (mark) {
    ctx.strokeStyle = css("--unresolved");
    ctx.lineWidth = 1.5;
    for (let s = 0; s < xs.length - 1; s++) for (let b = 0; b < B; b++)
      if (mark[s * B + b]) ctx.strokeRect(xs[s] + 0.75, b * H / B + 0.75, xs[s + 1] - xs[s] - 2.1, H / B - 2.1);
  }
}

// a hypothesis's structure on a fan: plane footprint, compact objects, unknown sectors
function drawStructure(ctx, g, st, opts = {}) {
  if (!st) return;
  const se = state.data.grid.sector_edges_deg, inferred = css("--inferred");
  for (const s of st.unknown_sectors || []) {
    sector(ctx, g, se[s], se[s + 1], state.data.grid.range_edges_m[0], g.maxR);
    ctx.fillStyle = hatch(ctx, css("--unresolved"));
    ctx.fill();
  }
  if (st.surface) {
    const on = st.surface.onset_m, end = st.surface.end_m;
    for (let s = 0; s < on.length; s++) {
      if (on[s] === null || on[s] >= g.maxR) continue;
      sector(ctx, g, se[s], se[s + 1], on[s], Math.min(end[s], g.maxR));
      ctx.fillStyle = rgba(inferred, opts.solid ? 0.45 : 0.22);
      ctx.fill();
    }
    ctx.strokeStyle = inferred;
    ctx.lineWidth = opts.small ? 1.5 : 2;
    for (let s = 0; s < on.length; s++) {               // the footprint's outline, sector by sector
      if (on[s] === null || on[s] >= g.maxR) continue;
      const far = Math.min(end[s], g.maxR), prev = s > 0 && on[s - 1] !== null && on[s - 1] < g.maxR;
      const next = s < on.length - 1 && on[s + 1] !== null && on[s + 1] < g.maxR;
      ctx.beginPath();
      ctx.arc(g.ox, g.oy, on[s] * g.scale, ang(se[s]), ang(se[s + 1]));
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(g.ox, g.oy, far * g.scale, ang(se[s]), ang(se[s + 1]));
      ctx.stroke();
      ctx.beginPath();
      if (!prev) { const a = pt(g, se[s], on[s]), b = pt(g, se[s], far); ctx.moveTo(...a); ctx.lineTo(...b); }
      else { const a = pt(g, se[s], on[s - 1]), b = pt(g, se[s], on[s]); ctx.moveTo(...a); ctx.lineTo(...b);
        const c = pt(g, se[s], Math.min(end[s - 1], g.maxR)), d = pt(g, se[s], far); ctx.moveTo(...c); ctx.lineTo(...d); }
      if (!next) { const a = pt(g, se[s + 1], on[s]), b = pt(g, se[s + 1], far); ctx.moveTo(...a); ctx.lineTo(...b); }
      ctx.stroke();
    }
  }
  for (const o of st.objects || []) {
    if (o.range_m >= g.maxR) continue;
    const [x, y] = pt(g, o.bearing_deg, o.range_m);
    ctx.beginPath();
    ctx.arc(x, y, opts.small ? 3.5 : 5, 0, 2 * Math.PI);
    ctx.fillStyle = o.range_measured ? inferred : css("--surface-1");
    ctx.fill();
    ctx.setLineDash(o.range_measured ? [] : [2, 2]);
    ctx.strokeStyle = inferred;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.setLineDash([]);
    if (opts.labels) {
      ctx.fillStyle = css("--text-primary");
      ctx.font = "10.5px system-ui, sans-serif";
      ctx.fillText(`#${o.id}`, x + 7, y + 3);
    }
  }
}
function drawStructureMap(canvas, st, W = 300, aspect = 0.56) {
  const H = Math.round(W * aspect), ctx = sizeCanvas(canvas, W, H), g = fanGeom(W, H, maxRange());
  ctx.fillStyle = css("--surface-1");
  ctx.fillRect(0, 0, W, H);
  wedgeOutline(ctx, g, W >= 200);
  drawStructure(ctx, g, st, { small: W < 200 });
}

// ----------------------------------------------------------------------------- sequence

function index() {
  const steps = state.data.steps, last = { sonar: -1, camera: -1 }, out = [];
  steps.forEach((s, i) => { last[s.kind] = i; out.push({ sonar: last.sonar, camera: last.camera }); });
  state.lastOf = out;
  let lowest = 2.5;
  for (const s of steps) for (const t of s.top || []) if (t.surface) lowest = Math.max(lowest, t.surface.altitude_m);
  state.zmin = -Math.min(lowest * 1.25, 8);
}

async function loadSequence(label) {
  stop();
  state.label = label;
  for (const b of document.querySelectorAll("#sequences button")) b.setAttribute("aria-pressed", b.dataset.label === label);
  const info = (state.summary.sequences || []).find(s => s.label === label) || {};
  document.getElementById("sequence-note").textContent = info.what || "";
  state.data = await getJSON(`seq/${label}/data.json`);
  index();
  const scrub = document.getElementById("scrub");
  scrub.max = state.data.steps.length - 1;
  const first = state.data.steps.findIndex(s => s.in_clip && s.revision);
  setStep(Math.max(first, 0));
  buildTable();
}

function setStep(i) {
  const d = state.data;
  state.i = Math.max(0, Math.min(d.steps.length - 1, i));
  document.getElementById("scrub").value = state.i;
  const step = d.steps[state.i];
  document.getElementById("clock").textContent =
    `t = ${signed(rel(step.t), 2)} s from clip start · ${step.kind === "sonar" ? "sonar ping" : "camera frame"} ` +
    `${state.i + 1}/${d.steps.length}${step.in_clip ? "" : " (context before the clip)"}`;
  renderOptical();
  renderAcoustic();
  renderWorld(step);
  renderCards(step);
  renderRevision(step);
  renderProbe(step.t);
  drawTimeline();
}

// ----------------------------------------------------------------------------- panel 1: optical perception

function renderOptical() {
  const d = state.data, last = state.lastOf[state.i], cam = last.camera >= 0 ? d.steps[last.camera] : null;
  const img = document.getElementById("camera-image");
  if (cam && cam.image && !img.src.endsWith(cam.image)) img.src = `seq/${state.label}/${cam.image}`;
  document.getElementById("camera-meta").textContent = cam ?
    `frame at ${signed(rel(cam.t), 2)} s${cam === d.steps[state.i] ? " (arriving now)" : ""}` : "no frame yet";
  drawCameraOverlay();
}
function overlayCanvas(img, canvas) {
  const w = img.clientWidth, hgt = img.clientHeight;
  if (!w || !hgt) return null;
  canvas.style.left = img.offsetLeft + "px";
  canvas.style.top = img.offsetTop + "px";
  canvas.style.width = w + "px";
  canvas.style.height = hgt + "px";
  const ctx = sizeCanvas(canvas, w, hgt);
  ctx.clearRect(0, 0, w, hgt);
  return { ctx, w, hgt };
}
function drawCameraOverlay() {
  const d = state.data, img = document.getElementById("camera-image"), o = overlayCanvas(img, document.getElementById("camera-overlay"));
  if (!o || !d) return;
  const { ctx, w, hgt } = o, [IW] = d.image_size, { B } = dims();
  const xs = d.camera_sector_x.map(x => x * w / IW);
  ctx.strokeStyle = "rgba(255,255,255,0.22)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (const x of xs) { ctx.moveTo(x, 0); ctx.lineTo(x, hgt); }
  for (let b = 1; b < B; b++) { ctx.moveTo(xs[0], b * hgt / B); ctx.lineTo(xs[xs.length - 1], b * hgt / B); }
  ctx.stroke();
  const last = state.lastOf[state.i], cam = last.camera >= 0 ? d.steps[last.camera] : null;
  if (!cam || !document.getElementById("show-camera-events").checked) return;
  ctx.strokeStyle = css("--optical");
  ctx.lineWidth = 2;
  for (let s = 0; s < xs.length - 1; s++) {
    for (let b = 0; b < B; b++) {
      if (cam.obs[s][b]) ctx.strokeRect(xs[s] + 1.5, b * hgt / B + 1.5, xs[s + 1] - xs[s] - 3, hgt / B - 3);
    }
  }
}

// ----------------------------------------------------------------------------- panel 2: acoustic perception

function renderAcoustic() {
  const d = state.data, last = state.lastOf[state.i], son = last.sonar >= 0 ? d.steps[last.sonar] : null;
  const img = document.getElementById("sonar-image");
  if (son && son.image && !img.src.endsWith(son.image)) img.src = `seq/${state.label}/${son.image}`;
  document.getElementById("sonar-meta").textContent = son ?
    `ping at ${signed(rel(son.t), 2)} s${son === d.steps[state.i] ? " (arriving now)" : ""}` : "no ping yet";
  drawSonarOverlay();
}
function drawSonarOverlay() {
  const d = state.data, img = document.getElementById("sonar-image"), o = overlayCanvas(img, document.getElementById("sonar-overlay"));
  if (!o || !d || !d.fan.px_per_m) return;
  const { ctx, w } = o, f = w / d.fan.size[0];
  const g = { ox: d.fan.size[0] / 2 * f, oy: (d.fan.size[1] - 1) * f, scale: d.fan.px_per_m * f, maxR: maxRange() };
  ctx.lineWidth = 1;
  ctx.strokeStyle = "rgba(255,255,255,0.45)";
  const se = d.grid.sector_edges_deg;
  sector(ctx, g, se[0], se[se.length - 1], d.grid.range_edges_m[0], g.maxR);
  ctx.stroke();
  const last = state.lastOf[state.i], son = last.sonar >= 0 ? d.steps[last.sonar] : null;
  if (!son || !document.getElementById("show-sonar-events").checked) return;
  ctx.fillStyle = rgba(css("--acoustic"), 0.55);
  ctx.strokeStyle = css("--acoustic");
  eachCell(g, (s, k, a0, a1, r0, r1) => {
    if (son.obs[s][k] && son.observed[s][k]) { sector(ctx, g, a0, a1, r0, r1); ctx.fill(); ctx.stroke(); }
  });
}

// ----------------------------------------------------------------------------- panel 3: the internal world

function renderWorld(step) {
  const top = document.getElementById("world-top"), side = document.getElementById("world-side");
  const W = Math.max(Math.round(top.parentElement.clientWidth || 260), 180);
  const lead = step.top && step.top[0];
  document.getElementById("world-meta").textContent = step.world ?
    `${step.count} hypotheses alive${step.unresolved ? "; the top two are too close to call" : ""}` : "no belief yet";
  drawWorldTop(top, step, lead, W);
  drawWorldSide(side, step, lead, W);
}
function drawWorldTop(canvas, step, lead, W) {
  const H = Math.round(W * 0.8), ctx = sizeCanvas(canvas, W, H), g = fanGeom(W, H, maxRange(), 10);
  const { R, B } = dims(), world = step.world;
  ctx.fillStyle = css("--surface-1");
  ctx.fillRect(0, 0, W, H);
  if (world) {
    const mem = u8(world.memory_sonar), ev = u8(world.evidence_sonar), sup = u8(world.support_sonar);
    const [lo, hi] = state.data.display ? state.data.display.agree : [0.2, 0.8];
    const pattern = hatch(ctx, css("--unresolved"));
    eachCell(g, (s, k, a0, a1, r0, r1) => {
      const i = s * R + k;
      if (mem && bit(mem, i)) { sector(ctx, g, a0, a1, r0, r1); ctx.fillStyle = css("--memory"); ctx.fill(); }
    });
    eachCell(g, (s, k, a0, a1, r0, r1) => {
      const i = s * R + k;
      if (ev && bit(ev, i)) { sector(ctx, g, a0, a1, r0, r1); ctx.fillStyle = css("--acoustic"); ctx.fill(); }
    });
    eachCell(g, (s, k, a0, a1, r0, r1) => {
      const v = sup ? sup[s * R + k] / 255 : 0;
      if (v >= lo && v <= hi) { sector(ctx, g, a0, a1, r0, r1); ctx.fillStyle = pattern; ctx.fill(); }
    });
    drawStructure(ctx, g, lead, { labels: true });
    const cev = u8(world.evidence_camera), se = state.data.grid.sector_edges_deg;
    if (cev) {
      const rim = g.maxR + 7 / g.scale;
      for (let s = 0; s < se.length - 1; s++) {
        let n = 0;
        for (let b = 0; b < B; b++) n += bit(cev, s * B + b);
        if (!n) continue;
        ctx.beginPath();
        ctx.arc(g.ox, g.oy, rim * g.scale, ang(se[s]) + 0.004, ang(se[s + 1]) - 0.004);
        ctx.strokeStyle = rgba(css("--optical"), 0.35 + 0.65 * n / B);
        ctx.lineWidth = 6;
        ctx.stroke();
      }
    }
  }
  ctx.lineWidth = 1;
  wedgeOutline(ctx, g);
}
function drawWorldSide(canvas, step, lead, W) {
  const H = Math.round(W * 0.8), ctx = sizeCanvas(canvas, W, H), maxR = Math.min(maxRange(), 8);
  const pad = { l: 30, r: 8, t: 14, b: 16 }, zmax = 1.2, zmin = state.zmin;
  const X = x => pad.l + x / maxR * (W - pad.l - pad.r), Z = z => pad.t + (zmax - z) / (zmax - zmin) * (H - pad.t - pad.b);
  ctx.fillStyle = css("--surface-1");
  ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.beginPath(); ctx.rect(pad.l, pad.t, W - pad.l - pad.r, H - pad.t - pad.b); ctx.clip();
  const world = step.world, geo = world && world.geometry;
  if (geo) {
    const ray = (x0, z0, deg) => { const t = Math.tan(deg * Math.PI / 180); return [X(maxR), Z(z0 + (maxR - x0) * t)]; };
    const e0 = geo.sonar_elevation_deg - geo.half_aperture_deg, e1 = geo.sonar_elevation_deg + geo.half_aperture_deg;
    ctx.beginPath(); ctx.moveTo(X(0), Z(0)); ctx.lineTo(...ray(0, 0, e1)); ctx.lineTo(...ray(0, 0, e0)); ctx.closePath();
    ctx.fillStyle = rgba(css("--acoustic"), 0.08); ctx.fill();
    ctx.strokeStyle = rgba(css("--acoustic"), 0.7); ctx.lineWidth = 1; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(X(0), Z(0)); ctx.lineTo(...ray(0, 0, e1)); ctx.moveTo(X(0), Z(0)); ctx.lineTo(...ray(0, 0, e0)); ctx.stroke();
    ctx.setLineDash([]);
    const zc = geo.camera_above_sonar_m, edges = geo.camera_band_edges_deg, { B } = dims();
    const cev = u8(world.evidence_camera), S = dims().S;
    for (let b = 0; b < B; b++) {
      let n = 0;
      if (cev) for (let s = 0; s < S; s++) n += bit(cev, s * B + b);
      ctx.beginPath(); ctx.moveTo(X(0), Z(zc)); ctx.lineTo(...ray(0, zc, edges[b])); ctx.lineTo(...ray(0, zc, edges[b + 1])); ctx.closePath();
      ctx.fillStyle = rgba(css("--optical"), n ? 0.06 + 0.34 * n / S : 0.0);
      ctx.fill();
    }
    ctx.strokeStyle = rgba(css("--optical"), 0.6); ctx.lineWidth = 1;
    ctx.beginPath();
    for (const e of [edges[0], edges[edges.length - 1]]) { ctx.moveTo(X(0), Z(zc)); ctx.lineTo(...ray(0, zc, e)); }
    ctx.stroke();
  }
  if (lead && lead.surface) {
    const s = lead.surface, z = -s.altitude_m;
    const on = s.onset_m.filter(v => v !== null), end = s.end_m.filter(v => v !== null);
    ctx.strokeStyle = css("--inferred"); ctx.lineWidth = 1.5; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(X(0), Z(z)); ctx.lineTo(X(maxR), Z(z)); ctx.stroke(); ctx.setLineDash([]);
    if (on.length) {
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(X(Math.min(...on)), Z(z)); ctx.lineTo(X(Math.min(Math.max(...end), maxR)), Z(z)); ctx.stroke();
    }
  }
  for (const o of (lead && lead.objects) || []) {
    const [z0, z1] = o.heights_m, x = X(o.range_m);
    ctx.fillStyle = o.band_measured ? css("--inferred") : hatch(ctx, css("--inferred"));
    ctx.fillRect(x - 3, Z(Math.max(z0, z1)), 6, Math.max(Math.abs(Z(z0) - Z(z1)), 2));
    ctx.strokeStyle = css("--inferred"); ctx.lineWidth = 1;
    ctx.strokeRect(x - 3, Z(Math.max(z0, z1)), 6, Math.max(Math.abs(Z(z0) - Z(z1)), 2));
  }
  ctx.restore();
  ctx.fillStyle = css("--text-primary");
  ctx.beginPath(); ctx.arc(X(0), Z(0), 3.5, 0, 2 * Math.PI); ctx.fill();
  ctx.fillRect(X(0) - 3, Z(geo ? geo.camera_above_sonar_m : 0.37) - 3, 6, 6);
  ctx.font = "10.5px system-ui, sans-serif";
  ctx.fillStyle = css("--text-secondary");
  ctx.fillText("camera", X(0) + 6, Z(0.37) - 2);
  ctx.fillText("sonar", X(0) + 6, Z(0) + 11);
  ctx.strokeStyle = css("--axis"); ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(pad.l, H - pad.b); ctx.lineTo(W - pad.r, H - pad.b); ctx.stroke();
  for (const m of [0, 2, 4, 6, 8]) if (m <= maxR) ctx.fillText(`${m} m`, X(m) - 6, H - 3);
  for (const z of [0, -1, -2, -4, -6]) if (z >= zmin && z <= zmax) ctx.fillText(`${z}`, 4, Z(z) + 3);
  ctx.fillText("height (m)", 4, pad.t + 2);
}

// ----------------------------------------------------------------------------- panel 4: imagination

function lineage(st, rank) {
  const op = OPS[st.op] || st.op, born = `${signed(rel(st.born), 2)} s`;
  const from = st.op === "from_scratch" ? `${op} at ${born}` : `${op} ${st.parent} at ${born}`;
  const lead = rank === 0 && st.led_since !== null ? `; leading since ${signed(rel(st.led_since), 2)} s` : "";
  return `id ${st.hid}: ${from}${lead}`;
}
function renderCards(step) {
  const box = document.getElementById("cards");
  box.replaceChildren();
  if (!step.top || !step.top.length) {
    box.appendChild(h("p", { class: "note" }, "No hypotheses yet: the belief starts with the first observation."));
    return;
  }
  const CW = Math.max(Math.round((box.clientWidth - 16) / 3 - 18), 150), PW = Math.round((CW - 6) / 2);
  const leadS = u8(step.top[0].pred_sonar), leadC = u8(step.top[0].pred_camera);
  step.top.forEach((st, n) => {
    const map = h("canvas"), son = h("canvas"), cam = h("canvas"), lin = lineage(st, n);
    const ps = u8(st.pred_sonar), pc = u8(st.pred_camera);
    const ds = n ? differs(ps, leadS) : null, dc = n ? differs(pc, leadC) : null;
    const cmp = n === 0 ? "the leading hypothesis's prediction" : !ds || !dc ? "" :
      ds.n + dc.n === 0 ? "same as #1's in every cell (within 0.01)" :
        `differs from #1's in ${ds.n} ping and ${dc.n} frame cells`;
    box.appendChild(h("div", { class: `card${n === 0 ? " lead" : ""}` },
      h("div", { class: "head" }, h("span", { class: "rank" }, `#${n + 1}`),
        h("div", { class: "wbar" }, h("span", { style: { width: `${Math.max(st.weight * 100, 0.6)}%` } })),
        h("span", { class: "mono" }, pct(st.weight))),
      h("div", { class: "what", title: st.label }, st.label),
      h("div", { class: "lineage", title: lin }, lin),
      h("div", { class: "struct" }, map),
      h("div", { class: "pair" }, h("div", {}, son, h("span", { class: "cap" }, "predicted next ping")),
        h("div", {}, cam, h("span", { class: "cap" }, "predicted next frame"))),
      h("div", { class: "cmp", title: "Outlined cells: this hypothesis's predicted probability differs from the " +
        "leading hypothesis's by at least 0.01." }, cmp)));
    drawStructureMap(map, st, CW, 0.46);
    drawSonarMap(son, ps, null, "prob", PW, 0.62, ds && ds.n ? ds.mask : null);
    drawCameraMap(cam, pc, "prob", PW, dc && dc.n ? dc.mask : null);
  });
}

// ----------------------------------------------------------------------------- panel 5: belief revision

function renderRevision(step) {
  const meta = document.getElementById("revision-meta"), confront = document.getElementById("confront");
  const rev = step.revision, sensor = step.kind;
  confront.replaceChildren();
  document.getElementById("lead-change").replaceChildren();
  if (!rev) {
    meta.textContent = "The first observations start the belief; revisions begin once hypotheses exist.";
    sizeCanvas(document.getElementById("weights"), 10, 10);
    return;
  }
  const what = sensor === "sonar" ? "sonar ping" : "camera frame";
  meta.textContent = `Incoming ${what} at ${signed(rel(step.t), 2)} s: the belief's prediction scored ` +
    `${signed(step.bits_per_cell, 3)} bits per cell. ${rev.born} hypotheses proposed, ${rev.removed} removed ` +
    `(pruned or merged), ${step.count} remain. Below: what the leading hypotheses predicted for it, by id.`;
  const W = Math.max(Math.round(confront.clientWidth / 4 - 8), 80), lead = u8(rev.before[0].pred);
  rev.before.slice(0, 3).forEach((b, n) => {
    const p = u8(b.pred), d = n ? differs(p, lead) : null, mark = d && d.n ? d.mask : null;
    const c = h("canvas");
    confront.appendChild(h("div", { title: `hypothesis ${b.hid} (weight ${pct(b.weight)} before this observation) ` +
      `predicted this; its score: ${signed(b.bits, 3)} bits per cell` },
      c, h("span", { class: "cap" }, `id ${b.hid}: ${signed(b.bits, 3)}`)));
    if (sensor === "sonar") drawSonarMap(c, p, step.observed, "prob", W, 0.5, mark);
    else drawCameraMap(c, p, "prob", W, mark);
  });
  const c = h("canvas");
  confront.appendChild(h("div", { class: "arrived" }, c, h("span", { class: "cap" }, "what arrived (measured)")));
  if (sensor === "sonar") drawSonarMap(c, step.obs, step.observed, "event", W, 0.5);
  else drawCameraMap(c, step.obs, "event", W);
  drawWeights(rev);
  const box = document.getElementById("lead-change"), before = h("canvas"), after = h("canvas");
  const LW = Math.max(Math.round((box.clientWidth - 12) / 3.4), 90);
  const items = rev.lead_diff.length ? rev.lead_diff : ["no change in the leading structure"];
  box.append(h("div", {}, before, h("span", { class: "cap" }, "leading structure before")),
    h("div", {}, after, h("span", { class: "cap" }, "after")),
    h("div", { class: "changed" }, h("strong", {}, "What changed"), h("ul", {}, items.map(t => h("li", {}, t)))));
  drawStructureMap(before, rev.lead_before, LW, 0.4);
  drawStructureMap(after, step.top && step.top[0], LW, 0.4);
}

function weightRows(rev) {
  const rows = new Map();
  rev.before.forEach(b => rows.set(b.hid, { hid: b.hid, label: b.label, before: b.weight, after: null, born: false }));
  rev.after.forEach(a => {
    const r = rows.get(a.hid) || { hid: a.hid, label: a.label, before: null, born: a.born };
    r.after = a.weight; r.born = a.born; r.label = a.label;
    rows.set(a.hid, r);
  });
  const removed = new Set(rev.removed_from_top);
  return [...rows.values()].map(r => ({ ...r, removed: removed.has(r.hid) }))
    .sort((a, b) => (b.after ?? -1) - (a.after ?? -1) || (b.before ?? 0) - (a.before ?? 0));
}
function drawWeights(rev) {
  const canvas = document.getElementById("weights"), rows = weightRows(rev);
  const w = canvas.clientWidth || 500, rowH = 14, hgt = 30 + rows.length * rowH;
  canvas.style.height = `${hgt}px`;
  const ctx = sizeCanvas(canvas, w, hgt), labelW = Math.min(260, w * 0.5), x0 = labelW + 8, x1 = w - 46;
  canvas.style.aspectRatio = "";
  const X = v => x0 + v * (x1 - x0);
  ctx.clearRect(0, 0, w, hgt);
  ctx.font = "11px system-ui, sans-serif";
  ctx.fillStyle = css("--text-secondary");
  ctx.fillText("hypothesis weight before → after this observation", 0, 11);
  ctx.strokeStyle = css("--grid");
  for (const v of [0, 0.25, 0.5, 0.75, 1]) {
    ctx.beginPath(); ctx.moveTo(X(v), 16); ctx.lineTo(X(v), hgt - 12); ctx.stroke();
    ctx.fillText(`${v * 100}%`, X(v) - 8, hgt - 1);
  }
  state.weightRows = rows.map((r, n) => ({ ...r, y: 20 + n * rowH + rowH / 2 - 2 }));
  for (const r of state.weightRows) {
    const y = r.y;
    ctx.fillStyle = css("--text-primary");
    let text = `${r.hid}: ${r.label}`;
    while (ctx.measureText(text).width > labelW - 36 && text.length > 8) text = text.slice(0, -2);
    if (text !== `${r.hid}: ${r.label}`) text += "…";
    ctx.fillText(text, 0, y + 4);
    if (r.born || r.removed) {
      ctx.fillStyle = css("--text-secondary");
      ctx.fillText(r.born ? "new" : "gone", labelW - 30, y + 4);
    }
    if (r.before !== null && r.after !== null) {
      ctx.strokeStyle = css("--axis"); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(X(r.before), y); ctx.lineTo(X(r.after), y); ctx.stroke();
    }
    if (r.before !== null) {
      ctx.beginPath(); ctx.arc(X(r.before), y, 4.5, 0, 2 * Math.PI);
      ctx.fillStyle = css("--surface-1"); ctx.fill();
      ctx.strokeStyle = css("--text-secondary"); ctx.lineWidth = 1.5; ctx.stroke();
    }
    if (r.after !== null) {
      ctx.beginPath(); ctx.arc(X(r.after), y, 4.5, 0, 2 * Math.PI);
      ctx.fillStyle = css("--inferred"); ctx.fill();
      ctx.strokeStyle = css("--surface-1"); ctx.lineWidth = 1.5; ctx.stroke();
    }
    ctx.fillStyle = css("--text-secondary");
    ctx.fillText(r.after !== null ? pct(r.after) : "–", x1 + 8, y + 4);
  }
}
function weightHover(evt) {
  const tip = document.getElementById("weights-tip"), canvas = document.getElementById("weights");
  if (!state.weightRows) return;
  const rect = canvas.getBoundingClientRect(), py = evt.clientY - rect.top, px = evt.clientX - rect.left;
  const r = state.weightRows.find(x => Math.abs(x.y - py) < 10);
  if (!r) { tip.hidden = true; return; }
  const sc = state.data.steps[state.i].revision.before.find(b => b.hid === r.hid);
  tip.replaceChildren(h("div", {}, h("strong", {}, `hypothesis ${r.hid}`)), h("div", {}, r.label),
    h("div", {}, `weight ${r.before === null ? "–" : pct(r.before)} → ${r.after === null ? "removed" : pct(r.after)}`),
    sc ? h("div", {}, `its prediction of this observation: ${signed(sc.bits, 3)} bits/cell`) : null);
  tip.hidden = false;
  tip.style.left = `${Math.min(px + 12, rect.width - 240)}px`;
  tip.style.top = `${Math.max(py - 40, 0)}px`;
}

// ----------------------------------------------------------------------------- withheld-future probe

function renderProbe(t) {
  const d = state.data, box = document.getElementById("probe");
  box.replaceChildren();
  const probes = d.probes.filter(p => p.t <= t + 1e-9);
  const probe = probes.length ? probes[probes.length - 1] : null;
  if (!probe) {
    document.getElementById("probe-meta").textContent = "The first probe comes at the start of the clip.";
    return;
  }
  const partner = probe.partner ? `the mismatched stream comes from dive ${probe.partner.dive} (${signed(probe.partner.offset_s, 1)} s offset)` :
    "no mismatched partner was available at this probe";
  document.getElementById("probe-meta").textContent = `Probe at ${signed(rel(probe.t), 2)} s; ${partner}.`;
  for (const [given, other] of [["camera", "sonar"], ["sonar", "camera"]]) {
    const matched = probe[`deliver_${given}`] || [], mism = probe[`deliver_${given}_mismatched`] || [];
    box.appendChild(h("h3", { class: "note" }, `Given only the ${given}: predicting the withheld ${other}`));
    box.appendChild(h("div", { class: "probe-row" }, h("span"), h("span", { class: "cap" }, `true ${given} stream`),
      h("span", { class: "cap" }, `mismatched ${given} stream`), h("span", { class: "cap" }, `observed ${other} (never shown to the belief)`)));
    matched.forEach((m, j) => {
      const x = mism[j];
      const cells = [m, x, m].map((entry, col) => {
        const c = h("canvas");
        if (!entry) return h("span", { class: "cap" }, "–");
        if (other === "sonar") drawSonarMap(c, col === 2 ? entry.obs : entry.pred, entry.observed, col === 2 ? "event" : "prob", 220);
        else drawCameraMap(c, col === 2 ? entry.obs : entry.pred, col === 2 ? "event" : "prob", 220);
        return c;
      });
      const diff = x ? m.bits_per_cell - x.bits_per_cell : null;
      box.appendChild(h("div", { class: "probe-row" },
        h("span", { class: "lbl" }, h("strong", {}, `after ${m.after_s.join(", ")} s`), h("br"),
          `true ${signed(m.bits_per_cell, 3)}`, h("br"), x ? `mismatched ${signed(x.bits_per_cell, 3)}` : "", h("br"),
          diff === null ? "" : `difference ${signed(diff, 3)}`),
        ...cells));
    });
  }
}

// ----------------------------------------------------------------------------- timeline

function timelineGeometry(canvas) {
  const d = state.data, steps = d.steps;
  const w = canvas.clientWidth, hgt = canvas.clientHeight, pad = { l: 44, r: 64, t: 24, b: 22 };
  const t0 = rel(steps[0].t), t1 = rel(d.clip_s[1]);
  const vals = steps.map(s => s.bits_per_cell).filter(v => v !== null && v !== undefined);
  const lo = Math.min(-0.05, Math.floor(Math.min(...vals) * 10) / 10);
  const x = t => pad.l + (t - t0) / (t1 - t0) * (w - pad.l - pad.r);
  const y = v => pad.t + (0 - v) / (0 - lo) * (hgt - pad.t - pad.b);
  return { w, hgt, pad, t0, t1, lo, x, y };
}
function drawTimeline() {
  const canvas = document.getElementById("timeline"), d = state.data;
  const g = timelineGeometry(canvas), ctx = sizeCanvas(canvas, g.w, g.hgt);
  canvas.style.aspectRatio = "";
  ctx.clearRect(0, 0, g.w, g.hgt);
  ctx.fillStyle = css("--context");
  ctx.fillRect(g.x(g.t0), g.pad.t, g.x(0) - g.x(g.t0), g.hgt - g.pad.t - g.pad.b);
  ctx.strokeStyle = css("--grid");
  ctx.lineWidth = 1;
  ctx.fillStyle = css("--text-secondary");
  ctx.font = "11px system-ui, sans-serif";
  const step = g.lo < -1.5 ? 0.5 : g.lo < -0.6 ? 0.2 : 0.1;
  for (let v = 0; v >= g.lo - 1e-9; v -= step) {
    ctx.beginPath(); ctx.moveTo(g.pad.l, g.y(v)); ctx.lineTo(g.w - g.pad.r, g.y(v)); ctx.stroke();
    ctx.fillText(v.toFixed(1), 6, g.y(v) + 4);
  }
  for (let t = Math.ceil(g.t0); t <= g.t1 + 1e-9; t += 1) ctx.fillText(`${t >= 0 ? "+" : "−"}${Math.abs(t)} s`, g.x(t) - 10, g.hgt - 6);
  ctx.strokeStyle = css("--axis");
  ctx.beginPath(); ctx.moveTo(g.pad.l, g.hgt - g.pad.b); ctx.lineTo(g.w - g.pad.r, g.hgt - g.pad.b); ctx.stroke();
  ctx.fillStyle = css("--text-secondary");
  for (const p of d.probes) {
    const X = g.x(rel(p.t));
    ctx.beginPath(); ctx.moveTo(X - 4, 4); ctx.lineTo(X + 4, 4); ctx.lineTo(X, 11); ctx.closePath(); ctx.fill();
  }
  ctx.fillText("probes", 6, 12);
  const ends = [];
  for (const [kind, color] of [["sonar", css("--acoustic")], ["camera", css("--optical")]]) {
    const pts = d.steps.filter(s => s.kind === kind && s.bits_per_cell !== null);
    if (!pts.length) continue;
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.lineJoin = "round";
    ctx.beginPath();
    pts.forEach((s, j) => { const X = g.x(rel(s.t)), Y = g.y(s.bits_per_cell); j ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); });
    ctx.stroke();
    ends.push([kind, g.y(pts[pts.length - 1].bits_per_cell)]);
  }
  ends.sort((a, b) => a[1] - b[1]);
  if (ends.length === 2 && ends[1][1] - ends[0][1] < 13) ends[1][1] = ends[0][1] + 13;
  ctx.fillStyle = css("--text-primary");
  for (const [kind, Y] of ends) ctx.fillText(kind, g.w - g.pad.r + 6, Y + 4);
  ctx.fillStyle = css("--text-secondary");
  d.steps.forEach(s => {
    if (!s.lead_change || !Object.keys(s.lead_change).length) return;
    const X = g.x(rel(s.t)), Y = g.hgt - g.pad.b;
    ctx.beginPath(); ctx.moveTo(X, Y - 7); ctx.lineTo(X - 4, Y); ctx.lineTo(X + 4, Y); ctx.closePath(); ctx.fill();
  });
  const cur = d.steps[state.i], X = g.x(rel(cur.t));
  ctx.strokeStyle = css("--text-primary"); ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(X, g.pad.t); ctx.lineTo(X, g.hgt - g.pad.b); ctx.stroke();
  if (cur.bits_per_cell !== null) {
    ctx.fillStyle = cur.kind === "sonar" ? css("--acoustic") : css("--optical");
    ctx.strokeStyle = css("--surface-1"); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X, g.y(cur.bits_per_cell), 4.5, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
  }
}
function nearestStep(evt) {
  const canvas = document.getElementById("timeline"), g = timelineGeometry(canvas);
  const rect = canvas.getBoundingClientRect(), px = evt.clientX - rect.left, py = evt.clientY - rect.top;
  let best = 0, bestD = Infinity;
  state.data.steps.forEach((s, i) => {
    if (s.bits_per_cell === null) return;
    const dd = Math.abs(g.x(rel(s.t)) - px) + 0.25 * Math.abs(g.y(s.bits_per_cell) - py);
    if (dd < bestD) { bestD = dd; best = i; }
  });
  return { i: best, px, py };
}
function hover(evt) {
  const { i, px, py } = nearestStep(evt), s = state.data.steps[i], tip = document.getElementById("tooltip");
  const change = Object.keys(s.lead_change || {}).join(", "), lead = s.top && s.top[0];
  tip.replaceChildren(...[h("div", {}, h("strong", {}, `${s.kind === "sonar" ? "Sonar ping" : "Camera frame"} at ${signed(rel(s.t), 2)} s`)),
    h("div", {}, `prediction score ${signed(s.bits_per_cell, 3)} bits/cell`),
    lead ? h("div", {}, `leading: ${lead.label} (${pct(lead.weight)})`) : null,
    h("div", {}, `${s.count} hypotheses${s.unresolved ? ", unresolved" : ""}`),
    change ? h("div", {}, `leading hypothesis changed (${change})`) : null].filter(Boolean));
  tip.hidden = false;
  const w = document.getElementById("timeline").clientWidth;
  tip.style.left = `${Math.min(px + 12, w - 260)}px`;
  tip.style.top = `${Math.max(py - 60, 0)}px`;
}
function buildTable() {
  const rows = state.data.steps.map(s => h("tr", {},
    h("td", { class: "num-cell" }, signed(rel(s.t), 3)), h("td", {}, s.kind), h("td", { class: "num-cell" }, fmt(s.bits_per_cell)),
    h("td", {}, s.top && s.top[0] ? `${s.top[0].label} (${pct(s.top[0].weight)})` : ""),
    h("td", { class: "num-cell" }, String(s.count)), h("td", {}, s.unresolved ? "yes" : ""),
    h("td", {}, Object.keys(s.lead_change || {}).join(", "))));
  document.getElementById("table-wrap").replaceChildren(h("table", {},
    h("thead", {}, h("tr", {}, ["t (s)", "sensor", "bits/cell", "leading hypothesis", "hypotheses", "unresolved", "lead change"].map(x => h("th", {}, x)))),
    h("tbody", {}, rows)));
}

// ----------------------------------------------------------------------------- playback and results

function stop() {
  if (state.playing) clearInterval(state.playing);
  state.playing = null;
  document.getElementById("play").textContent = "Play";
}
function play() {
  if (state.playing) return stop();
  document.getElementById("play").textContent = "Pause";
  state.playing = setInterval(() => {
    if (state.i >= state.data.steps.length - 1) return stop();
    setStep(state.i + 1);
  }, 160);
}
function renderResults() {
  const box = document.getElementById("results"), s = state.summary;
  if (!s.primaries) { box.replaceChildren(h("p", { class: "note" }, "Results are not available yet.")); return; }
  const dives = [...new Set(s.primaries.flatMap(p => Object.keys(p.per_dive || {})))].sort();
  const head = h("tr", {}, h("th", {}, "Question"), h("th", {}, "Pooled estimate (95% interval)"), h("th", {}, "Verdict"),
    ...dives.map(dv => h("th", {}, dv.slice(5))));
  const rows = s.primaries.map(p => h("tr", {}, h("td", {}, h("strong", {}, p.name), h("br"), p.question,
    h("br"), h("span", { class: "prov" }, `${p.scope}; ${p.clips} clips`)),
    h("td", { class: "num-cell" }, p.estimate === null ? "–" : `${signed(p.estimate)} [${signed(p.low)}, ${signed(p.high)}]`),
    h("td", {}, p.verdict), ...dives.map(dv => h("td", { class: "num-cell" }, p.per_dive && p.per_dive[dv] !== undefined ? signed(p.per_dive[dv]) : ""))));
  box.replaceChildren(h("p", { class: "note" }, s.units || ""), h("table", {}, h("thead", {}, head), h("tbody", {}, rows)),
    h("h3", { class: "note" }, "What these results do not show"), h("ul", {}, (s.caveats || []).map(c => h("li", { class: "note" }, c))));
}

async function init() {
  try { state.summary = await getJSON("summary.json"); } catch (e) { state.summary = { sequences: [] }; }
  const nav = document.getElementById("sequences");
  for (const seq of state.summary.sequences || []) {
    nav.appendChild(h("button", { type: "button", "data-label": seq.label, onclick: () => loadSequence(seq.label) }, seq.title));
  }
  renderResults();
  document.getElementById("play").addEventListener("click", play);
  document.getElementById("prev").addEventListener("click", () => { stop(); setStep(state.i - 1); });
  document.getElementById("next").addEventListener("click", () => { stop(); setStep(state.i + 1); });
  document.getElementById("scrub").addEventListener("input", e => { stop(); setStep(Number(e.target.value)); });
  document.getElementById("show-camera-events").addEventListener("change", drawCameraOverlay);
  document.getElementById("show-sonar-events").addEventListener("change", drawSonarOverlay);
  const tl = document.getElementById("timeline");
  tl.addEventListener("mousemove", hover);
  tl.addEventListener("mouseleave", () => { document.getElementById("tooltip").hidden = true; });
  tl.addEventListener("click", e => { stop(); setStep(nearestStep(e).i); });
  const wc = document.getElementById("weights");
  wc.addEventListener("mousemove", weightHover);
  wc.addEventListener("mouseleave", () => { document.getElementById("weights-tip").hidden = true; });
  document.addEventListener("keydown", e => {
    if (!state.data || e.target.tagName === "INPUT") return;
    if (e.key === "ArrowRight") { stop(); setStep(state.i + 1); }
    if (e.key === "ArrowLeft") { stop(); setStep(state.i - 1); }
    if (e.key === " ") { e.preventDefault(); play(); }
  });
  document.getElementById("camera-image").addEventListener("load", drawCameraOverlay);
  document.getElementById("sonar-image").addEventListener("load", drawSonarOverlay);
  let pending = null;
  window.addEventListener("resize", () => {
    clearTimeout(pending);
    pending = setTimeout(() => { if (state.data) setStep(state.i); }, 120);
  });
  document.getElementById("timeline-legend").replaceChildren(
    h("span", {}, h("i", { class: "sw acoustic" }), "sonar ping"),
    h("span", {}, h("i", { class: "sw optical" }), "camera frame"));
  const first = (state.summary.sequences || [])[0];
  if (first) await loadSequence(first.label);
}

init();
