// Headless viewer probe (G2 + G3 runtime). Serves web/ on a local port, loads index.html in
// Chromium with SwiftShader WebGL, records console errors and window.__metrics, and screenshots
// the 3 preview cameras. Usage: node eval/probe.js <chromium_path|""> <out_dir> [width height]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const WEB = path.join(ROOT, 'web');
const [, , exePath = '', outDir = path.join(ROOT, 'out', 'eval'), w = '640', h = '360'] = process.argv;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.ktx2': 'image/ktx2', '.bin': 'application/octet-stream' };

function serve() {
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const file = path.join(WEB, rel === '/' ? 'index.html' : rel);
    if (!file.startsWith(WEB) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'content-type': MIME[path.extname(file)] || 'application/octet-stream' });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

// Wait for the viewer's still-frame (supersampled) render before a screenshot, if it has one.
const settled = [];
async function settle(page) {
  const t = Date.now();
  await page.waitForFunction(() => !('hq' in window.__metrics) || window.__metrics.hq, null, { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(100);
  const m = await page.evaluate(() => ({ hq: window.__metrics.hq ?? null, pixel_ratio: window.__metrics.pixel_ratio ?? null })).catch(() => ({}));
  settled.push({ ...m, wait_ms: Date.now() - t });
}

async function probe() {
  fs.mkdirSync(outDir, { recursive: true });
  const server = await serve();
  const url = `http://127.0.0.1:${server.address().port}/`;
  const browser = await chromium.launch({
    executablePath: exePath || undefined, headless: true,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--use-gl=angle', '--ignore-gpu-blocklist', '--no-sandbox'],
  });
  const page = await browser.newPage({ viewport: { width: +w, height: +h } });
  const errors = []; const requests = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('requestfailed', (r) => errors.push(`requestfailed ${r.url()}`));
  page.on('response', async (r) => { if (r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`); requests.push(r.url()); });
  const t = Date.now();
  const marks = {};
  const mark = (k) => { marks[k] = Date.now() - t; };
  await page.goto(url, { waitUntil: 'load', timeout: 60000 });
  let metrics = null;
  try {
    await page.waitForFunction(() => window.__metrics && window.__metrics.ready && window.__metrics.frames > 5, null, { timeout: 60000 });
    await page.waitForFunction(() => !window.__metrics.parts || window.__metrics.parts.loaded + window.__metrics.parts.failed >= window.__metrics.parts.total, null, { timeout: 60000 });
    await page.waitForTimeout(500);
    await settle(page);
    metrics = await page.evaluate(() => window.__metrics);
  } catch (e) { errors.push(`metrics timeout: ${e.message.split('\n')[0]}`); metrics = await page.evaluate(() => window.__metrics).catch(() => null); }
  const presetShots = [];
  const presetRun = async () => {
    // Loop 29: extra lighting presets (lighting.preview_presets) through ?tod=, same cameras as the Cycles gh_ stills.
    const lightingData = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'lighting.json'), 'utf8'));
    for (const [name, pp] of Object.entries(lightingData.preview_presets ?? {})) {
      if (!pp || !Array.isArray(pp.cams)) continue;
      const p2 = await browser.newPage({ viewport: { width: +w, height: +h } });
      p2.on('console', (m) => { if (m.type() === 'error') errors.push(`[${name}] ${m.text()}`); });
      p2.on('pageerror', (e) => errors.push(`[${name}] pageerror ${e.message}`));
      await p2.goto(`${url}?tod=${encodeURIComponent(name)}`, { waitUntil: 'load', timeout: 60000 });
      try {
        await p2.waitForFunction(() => window.__setStill, null, { timeout: 60000 });
        await p2.evaluate(() => window.__setStill(1));
        await p2.waitForFunction(() => window.__metrics && window.__metrics.ready && window.__metrics.frames > 5 && (!window.__metrics.parts || window.__metrics.parts.loaded >= window.__metrics.parts.total), null, { timeout: 120000 });
        const n = await p2.evaluate(() => window.__cameraCount || 3);
        for (let i = 0; i < n; i++) {
          const id = await p2.evaluate((k) => window.__setCamera(k), i);
          if (!pp.cams.includes(id)) continue;
          await p2.waitForTimeout(400);
          await settle(p2);
          const file = path.join(outDir, `viewer_${pp.prefix ?? name + '_'}${id}.png`);
          await p2.screenshot({ path: file, timeout: 90000 });
          presetShots.push(file);
        }
      } catch (e) { errors.push(`[${name}] preset probe: ${e.message.split('\n')[0]}`); }
      await p2.close();
    }
  };
  // Phone tier (loop 40): a 390 x 844 touch page picks the light set by itself; triangles, calls and a picture per fixed camera.
  const phoneProbe = async () => {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, screen: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
    const p3 = await ctx.newPage(), out = { quality: null, cameras: {} };
    p3.on('console', (m) => { if (m.type() === 'error') errors.push(`[phone] ${m.text()}`); });
    p3.on('pageerror', (e) => errors.push(`[phone] pageerror ${e.message}`));
    await p3.goto(url, { waitUntil: 'load', timeout: 60000 });
    try {
      await p3.waitForFunction(() => window.__setStill, null, { timeout: 60000 });
      await p3.evaluate(() => window.__setStill(1));
      await p3.waitForFunction(() => window.__metrics?.ready && window.__metrics.parts.loaded >= window.__metrics.parts.total, null, { timeout: 120000 });
      for (let i = 0; i < 3; i++) {
        const id = await p3.evaluate((k) => window.__setCamera(k), i);
        await p3.waitForTimeout(400);
        await settle(p3);
        Object.assign(out, await p3.evaluate(() => ({ quality: window.__metrics.quality })));
        out.cameras[id] = await p3.evaluate(() => ({ triangles: window.__metrics.triangles, calls: window.__metrics.calls }));
        const file = path.join(outDir, `viewer_phone_${id}.png`);
        await p3.screenshot({ path: file, timeout: 90000 });
        presetShots.push(file);
      }
    } catch (e) { errors.push(`[phone] ${e.message.split('\n')[0]}`); }
    await ctx.close();
    return out;
  };
  const shots = [];
  const lodShots = {};   // stud LOD state + render info per fixed camera
  mark('ready');
  const camCount = await page.evaluate(() => (window.__setCamera ? (window.__cameraCount || 3) : 0)).catch(() => 0);
  for (let i = 0; i < camCount; i++) {
    // The fixed cameras get the full still average a graphics card shows; the detail views get one picture (software GL is slow).
    await page.evaluate((k) => window.__setStill?.(k < 3 ? 4 : 1), i);
    const id = await page.evaluate((k) => window.__setCamera(k), i);
    await page.waitForTimeout(400);
    mark(`cam${i}_wait`);
    await settle(page);
    mark(`cam${i}_settled`);
    const file = path.join(outDir, `viewer_${id}.png`);
    await page.screenshot({ path: file, timeout: 90000 });
    mark(`cam${i}_shot`);
    shots.push(file);
    lodShots[id] = await page.evaluate(() => ({ lod: window.__metrics.lod ?? null, shadow: window.__metrics.shadow ?? null, triangles: window.__metrics.triangles, calls: window.__metrics.calls })).catch(() => null);
  }
  mark('cameras');
  // Guided tour: two paused stops along the route (card must name the zone the camera is in) + clearance.
  const tour = { stops: [], clearance: null };
  const hasTour = await page.evaluate(() => typeof window.__tour === 'function').catch(() => false);
  if (hasTour) {
    for (const frac of [0.3, 0.97]) {
      const stop = await page.evaluate((f) => window.__tour(f), frac);
      await page.waitForTimeout(400);
      await settle(page);
      const file = path.join(outDir, `viewer_tour_${Math.round(frac * 100)}.png`);
      await page.screenshot({ path: file, timeout: 90000 });
      shots.push(file);
      tour.stops.push({ frac, ...stop, screenshot: file });
    }
    mark('tour_shots');
    tour.clearance = await page.evaluate(() => window.__tourClearance(4));
    await page.evaluate(() => window.__setCamera(0));
  }
  mark('tour');
  // Ride mode: a paused stop on the first two coasters (after the lift crest) + per-coaster checks.
  const ride = { stops: [], checks: null };
  const hasRide = await page.evaluate(() => typeof window.__ride === 'function' && (window.__metrics.ride_tracks || 0) > 0).catch(() => false);
  if (hasRide) {
    for (const [i, frac] of [[0, 0.3], [1, 0.45]]) {
      const stop = await page.evaluate(([k, f]) => window.__ride(k, f), [i, frac]);
      await page.waitForTimeout(400);
      await settle(page);
      const file = path.join(outDir, `viewer_ride_${i}_${Math.round(frac * 100)}.png`);
      await page.screenshot({ path: file, timeout: 90000 });
      shots.push(file);
      ride.stops.push({ index: i, frac, ...stop, screenshot: file });
    }
    mark('ride_shots');
    ride.checks = await page.evaluate(() => window.__rideChecks(4));
    await page.evaluate(() => window.__setCamera(0));
  }
  mark('ride');
  // Panoramas (loop 41): every zone's picture opens under its own card; two are photographed; then back to the same live view.
  const pano = { opened: [], back: null };
  if (await page.evaluate(() => typeof window.__pano === 'function' && window.__metrics.features?.panos).catch(() => false)) {
    const count = await page.evaluate(() => window.__metrics.hotspot_markers);
    for (let i = 0; i < count; i++) {
      pano.opened.push(await page.evaluate((k) => window.__pano(k), i));
      if (i !== 7 && i !== 10) continue;
      await page.waitForFunction(() => getComputedStyle(document.getElementById('fade')).opacity === '0', null, { timeout: 60000 });   // a slow renderer fades slowly
      await page.waitForTimeout(600);
      const file = path.join(outDir, `viewer_pano_${pano.opened[i].zone}.png`);
      await page.screenshot({ path: file, timeout: 90000 });
      shots.push(file);
    }
    pano.back = await page.evaluate(async () => {
      document.querySelector('.card-pano').click();
      await new Promise((r) => { setTimeout(r, 1500); });
      return { fade: document.getElementById('fade').className, button: document.querySelector('.card-pano').textContent };
    });
    await page.evaluate(() => window.__setCamera(0));
  }
  mark('panos');
  await presetRun();
  const phone = await phoneProbe();
  mark('presets');
  shots.push(...presetShots);
  const metricsEnd = await page.evaluate(() => window.__metrics).catch(() => null);
  const result = { url, wall_ms: Date.now() - t, marks, console_errors: errors, metrics, metrics_end: metricsEnd, settled, lod_by_camera: lodShots, screenshots: shots, phone, tour, ride, pano, requests: requests.length };
  fs.writeFileSync(path.join(outDir, 'probe.json'), JSON.stringify(result, null, 2));
  await browser.close(); server.close();
  console.log(JSON.stringify({ errors: errors.length, calls: metrics?.calls, triangles: metrics?.triangles, load_ms: metrics?.load_ms }));
}

probe().catch((e) => { console.error(e); process.exit(1); });
