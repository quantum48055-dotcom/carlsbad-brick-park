// Headless viewer probe (G2 + G3 runtime). Serves web/ on a local port and opens it in Chromium through WebGPU (drawn in
// software by SwiftShader, no graphics card needed), records console errors and window.__metrics and photographs every
// fixed camera, the tour, seats on the rides, panoramas, the evening light, the phone version and the WebGL fallback.
// Two browsers share the work. Usage: node eval/probe.js <chromium_path|""> <out_dir> [width height]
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

const launch = () => chromium.launch({
  executablePath: exePath || undefined, headless: true,
  args: ['--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader', '--enable-features=Vulkan,VulkanFromANGLE,DefaultANGLEVulkan',
    '--use-vulkan=swiftshader', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});

async function probe() {
  fs.mkdirSync(outDir, { recursive: true });
  const server = await serve();
  const url = `http://127.0.0.1:${server.address().port}/`;
  const [browser, browser2] = await Promise.all([launch(), launch()]);
  // A page of its own for a side task: errors counted under a tag, rides held at the second of the Blender stills.
  const openSide = async (tag, query, options = {}) => {
    const ctx = await browser2.newContext({ viewport: { width: +w, height: +h }, ...options });
    const p = await ctx.newPage();
    p.on('console', (m) => { if (m.type() === 'error') errors.push(`[${tag}] ${m.text()}`); });
    p.on('pageerror', (e) => errors.push(`[${tag}] pageerror ${e.message}`));
    await p.goto(url + query, { waitUntil: 'load', timeout: 60000 });
    await p.waitForFunction(() => window.__metrics.error || window.__setStill, null, { timeout: 90000 });
    await p.evaluate(() => { window.__setStill(0); window.__setRideTime('still'); });
    await p.waitForFunction(() => window.__metrics.ready && window.__metrics.parts.loaded + window.__metrics.parts.failed >= window.__metrics.parts.total, null, { timeout: 180000 });
    return { p, ctx };
  };
  const photo = async (p, name) => {
    await p.waitForTimeout(300);
    await settle(p);
    const file = path.join(outDir, name);
    await p.screenshot({ path: file, timeout: 240000 });
    return file;
  };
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
    await page.waitForFunction(() => window.__metrics && window.__metrics.ready && window.__setRideTime, null, { timeout: 90000 });
    await page.evaluate(() => { window.__setStill(1); window.__setRideTime('still'); });
    await page.waitForFunction(() => window.__metrics.parts.loaded + window.__metrics.parts.failed >= window.__metrics.parts.total, null, { timeout: 180000 });
    await page.waitForTimeout(500);
    await settle(page);
    metrics = await page.evaluate(() => window.__metrics);
  } catch (e) { errors.push(`metrics timeout: ${e.message.split('\n')[0]}`); metrics = await page.evaluate(() => window.__metrics).catch(() => null); }
  const presetShots = [];
  const presetRun = async () => {                          // evening light through ?tod=, the cameras of the Cycles gh_ stills
    const lightingData = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'lighting.json'), 'utf8'));
    for (const [name, pp] of Object.entries(lightingData.preview_presets ?? {})) {
      if (!pp || !Array.isArray(pp.cams)) continue;
      try {
        const { p, ctx } = await openSide(name, `?tod=${encodeURIComponent(name)}`);
        const ids = await p.evaluate(() => window.__cameraIds);
        for (const id of pp.cams) {
          await p.evaluate((k) => window.__setCamera(k), ids.indexOf(id));
          presetShots.push(await photo(p, `viewer_${pp.prefix ?? name + '_'}${id}.png`));
        }
        await ctx.close();
      } catch (e) { errors.push(`[${name}] preset probe: ${e.message.split('\n')[0]}`); }
    }
  };
  // Phone tier (loop 40): a 390 x 844 touch page picks the light set by itself; triangles, calls and a picture per fixed camera.
  const phoneProbe = async () => {
    const out = { quality: null, cameras: {} };
    try {
      const { p, ctx } = await openSide('phone', '', { viewport: { width: 390, height: 844 }, screen: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 });
      for (let i = 0; i < 3; i++) {
        const id = await p.evaluate((k) => window.__setCamera(k), i);
        presetShots.push(await photo(p, `viewer_phone_${id}.png`));
        out.quality = await p.evaluate(() => window.__metrics.quality);
        out.cameras[id] = await p.evaluate(() => ({ triangles: window.__metrics.triangles, calls: window.__metrics.calls }));
      }
      await ctx.close();
    } catch (e) { errors.push(`[phone] ${e.message.split('\n')[0]}`); }
    return out;
  };
  // Browsers without WebGPU get the WebGL 2 path of the same renderer, and the page says so.
  const fallbackProbe = async () => {
    try {
      const { p, ctx } = await openSide('fallback', '?backend=webgl', { viewport: { width: 480, height: 270 } });
      await p.evaluate(() => window.__setCamera(1));
      presetShots.push(await photo(p, 'viewer_fallback_cam2.png'));
      const out = await p.evaluate(() => ({ backend: window.__metrics.backend, badge: document.getElementById('backend').textContent.trim(), triangles: window.__metrics.triangles }));
      await ctx.close();
      return out;
    } catch (e) { errors.push(`[fallback] ${e.message.split('\n')[0]}`); return null; }
  };
  const shots = [];
  const lodShots = {};   // stud LOD state + render info per fixed camera
  mark('ready');
  const side = (async () => { await presetRun(); return { phone: await phoneProbe(), fallback: await fallbackProbe() }; })();
  const camCount = await page.evaluate(() => (window.__setCamera ? (window.__cameraCount || 3) : 0)).catch(() => 0);
  for (let i = 0; i < camCount; i++) {
    // The fixed cameras and the colour-match view get the sharper still picture a graphics card shows, the others the moving one (drawing
    // in software is slow).
    await page.evaluate((k) => window.__setStill(k < 4 ? 1 : 0), i);
    const id = await page.evaluate((k) => window.__setCamera(k), i);
    await page.waitForTimeout(300);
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
    await page.evaluate(() => window.__setStill(0));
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
  // Ride mode: a seat on a few rides, held part of the way round, the switch to the outside view, and checks of every ride.
  await page.evaluate(() => window.__setStill?.(0));
  const ride = { stops: [], checks: null };
  const hasRide = await page.evaluate(() => typeof window.__ride === 'function' && (window.__metrics.ride_tracks || 0) > 0).catch(() => false);
  if (hasRide) {
    for (const [i, frac] of [[0, 0.3], [1, 0.45], [4, 0.52], [5, 0.3], [7, 0.45], [12, 0.93]]) {
      const stop = await page.evaluate(([k, f]) => window.__ride(k, f), [i, frac]);
      await page.waitForTimeout(400);
      await settle(page);
      const file = path.join(outDir, `viewer_ride_${i}_${Math.round(frac * 100)}.png`);
      await page.screenshot({ path: file, timeout: 90000 });
      shots.push(file);
      ride.stops.push({ index: i, frac, ...stop, screenshot: file });
    }
    mark('ride_shots');
    ride.checks = await page.evaluate(() => window.__rideChecks());
    ride.outside = await page.evaluate(() => { document.querySelector('.card-pano').click(); return { mode: document.querySelector('#modes .on').dataset.mode, card: document.querySelector('.card-name').textContent, button: document.querySelector('.card-pano').textContent }; });
    // The rides run: two pictures a moment apart differ, and holding the view still does not stop them.
    ride.runs = await page.evaluate(async () => { const a = window.__setRideTime(null).second; await new Promise((r) => { setTimeout(r, 4000); }); return { from: a, to: window.__metrics.fair.second }; });
    await page.evaluate(() => { window.__setRideTime('still'); window.__setCamera(0); });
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
  const { phone, fallback } = await side;
  mark('presets');
  shots.push(...presetShots);
  const metricsEnd = await page.evaluate(() => window.__metrics).catch(() => null);
  const result = { url, wall_ms: Date.now() - t, marks, console_errors: errors, metrics, metrics_end: metricsEnd, settled, lod_by_camera: lodShots, screenshots: shots, phone, fallback, tour, ride, pano, requests: requests.length };
  fs.writeFileSync(path.join(outDir, 'probe.json'), JSON.stringify(result, null, 2));
  await Promise.all([browser.close(), browser2.close()]); server.close();
  console.log(JSON.stringify({ backend: metrics?.backend?.label, errors: errors.length, calls: metrics?.calls, triangles: metrics?.triangles, load_ms: metrics?.load_ms }));
}

probe().catch((e) => { console.error(e); process.exit(1); });
