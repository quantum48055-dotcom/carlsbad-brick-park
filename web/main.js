// Brick Park 3D viewer. Data-driven: reads config.json + the shared data/*.json written by the build.
// Exposes window.__metrics (renderer.info, load ms) and window.__setCamera(i) for eval/probe.js.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { addHotspots, buildTourSamples, groundY, showCard, tourClearance, tourPose, zoneAt } from './tour.js';
import { setupFair } from './fair.js';
import { cutIntoCells } from './cells.js';
import { backendInfo, makeRenderer } from './gpu.js';
import { exposure, makeDisplay } from './display.js';
import { setupFrame } from './frame.js';
import { skyDome } from './sky.js';
import { setupStudLod } from './studlod.js';
import { studLawns } from './lawn.js';
import { setupLawnStuds } from './lawnstuds.js';
import { setupScatterLod } from './scatterlod.js';
import { setupPanos } from './pano.js';
import { setupSunShadow } from './shadow.js';

const t0 = performance.now();
window.__metrics = { ready: false };

// Blender (+X east, +Y north, +Z up) → three.js (+X east, +Y up, -Z north)
const blenderToThree = ([x, y, z]) => new THREE.Vector3(x, z, -y);

async function loadJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`fetch ${url}: ${res.status}`);
  return res.json();
}

// Time of day (loop 29): ?tod=<preset> picks a lighting.json preset (default lighting.default); the preset's own sky
// colours override lighting.sky, as render/preview.py preset_sky does. The toggle button swaps presets in place.
function activeLighting(data, want = new URLSearchParams(location.search).get('tod')) {
  const name = want && data.presets[want] ? want : data.default;
  const preset = data.presets[name];
  const clouds = data.clouds && { ...data.clouds, ...(preset.clouds ?? {}) };
  return { ...data, default: name, sky: { ...data.sky, ...(preset.sky ?? {}), clouds } };
}

// The badge says which graphics backend draws the page; a press shows the card and the frame rate. A fallback says so at once.
function showBackend(info, rate) {
  const btn = document.getElementById('backend'), notice = document.getElementById('notice');
  btn.textContent = info.label;
  btn.classList.toggle('other', !info.webgpu || info.software);
  btn.title = info.detail;
  let timer = 0;
  const say = (text, ms) => { notice.textContent = text; notice.hidden = false; clearTimeout(timer); timer = setTimeout(() => { notice.hidden = true; }, ms); };
  btn.addEventListener('click', () => { if (notice.hidden) say(`${info.detail}. ${rate()}`, 8000); else notice.hidden = true; });
  if (!info.webgpu || info.software) say(info.detail, 12000);
}

const presetLabel = (n) => n.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());

function addTimeToggle(names, current, apply) {
  const modes = document.getElementById('modes');
  if (!modes || names.length < 2) return;
  const btn = document.createElement('button');
  btn.id = 'tod';
  const show = (name) => {
    const next = names[(names.indexOf(name) + 1) % names.length];
    btn.dataset.next = next;
    btn.textContent = presetLabel(next);
    btn.title = `Lighting: ${presetLabel(name)}. Switch to ${presetLabel(next)}`;
  };
  btn.addEventListener('click', () => { const name = btn.dataset.next; apply(name); show(name); });
  show(current);
  modes.appendChild(btn);
}

// Sun light from a preset: colour, strength and direction (azimuth clockwise from north in the Blender ground plane).
function aimSun(sun, preset) {
  const el = THREE.MathUtils.degToRad(preset.sun_elevation_deg), az = THREE.MathUtils.degToRad(preset.sun_azimuth_deg);
  sun.color.set(preset.sun_color);
  sun.intensity = preset.sun_strength;
  sun.position.copy(blenderToThree([Math.sin(az) * Math.cos(el), Math.cos(az) * Math.cos(el), Math.sin(el)]).multiplyScalar(1000));
}

function addLights(scene, lighting, palette) {
  const preset = lighting.presets[lighting.default];
  const sun = new THREE.DirectionalLight();
  aimSun(sun, preset);
  sun.name = 'sun';
  scene.add(sun);
  const hemi = lighting.hemisphere;
  const skyCol = hemi.sky === 'dome' ? skyIrradianceColor(lighting.sky) : new THREE.Color(hemi.sky);
  const groundCol = hemi.ground === 'bounce' ? groundBounceColor(preset, skyCol, palette) : new THREE.Color(hemi.ground);
  if (lighting.viewer_ambient === 'environment') return { sun, ground: groundCol };   // sky + lawn bounce as image-based light
  scene.add(new THREE.HemisphereLight(skyCol, groundCol, hemi.intensity));
  return { sun, ground: null };
}

// Light bounced off the lawn (the Cycles terrain): a diffuse ground of albedo a under sun + sky irradiance
// E has radiance a * E / pi, which a HemisphereLight at intensity pi uses as its lower half.
function groundBounceColor(preset, skyCol, palette) {
  const albedo = new THREE.Color(palette.colors[palette.ground.grass] ?? palette.ground.grass);
  const sinEl = Math.sin(THREE.MathUtils.degToRad(preset.sun_elevation_deg));
  const e = new THREE.Color(preset.sun_color).multiplyScalar(preset.sun_strength * sinEl)
    .add(skyCol.clone().multiplyScalar(Math.PI));
  return albedo.multiply(e).multiplyScalar(1 / Math.PI);
}

// Cosine-weighted average radiance of the sky gradient over the upper hemisphere (the Cycles world:
// horizon → zenith by elevation ** exponent). An up-facing surface under that sky gets irradiance
// pi * this colour, so a HemisphereLight with this colour and intensity pi matches Cycles' sky light.
function skyIrradianceColor(sky, steps = 64) {
  const horizon = new THREE.Color(sky.horizon), zenith = new THREE.Color(sky.zenith);
  const acc = new THREE.Color(0, 0, 0), c = new THREE.Color();
  let wsum = 0;
  for (let i = 0; i < steps; i++) {
    const el = ((i + 0.5) / steps) * Math.PI / 2;           // elevation
    const w = Math.sin(el) * Math.cos(el);                  // cos(zenith angle) * solid-angle ring
    c.copy(horizon).lerp(zenith, Math.pow(Math.sin(el), sky.exponent));
    acc.add(c.multiplyScalar(w));
    wsum += w;
  }
  return acc.multiplyScalar(sky.strength / wsum);
}

// lighting.clouds.file (scripts/gen_clouds.py): red = cover, green = light, by azimuth and elevation. Without it the sky stays clear.
async function loadClouds(spec) {
  if (!spec) return null;
  try {
    const map = await new THREE.TextureLoader().loadAsync(spec.file);
    map.colorSpace = THREE.NoColorSpace;
    map.generateMipmaps = false;
    map.minFilter = THREE.LinearFilter;
    map.wrapS = THREE.RepeatWrapping;
    return map;
  } catch (e) {
    console.warn('cloud picture unavailable, clear sky', e);
    return null;
  }
}

// park.glb ships positions, normals and colours quantized (KHR_mesh_quantization, int16/int8) to keep the download small.
// WebGPU has no three-part 8- or 16-bit vertex formats, so positions, normals and instance colours go back to float32 once
// after loading and vertex colours get a fourth part; the node transforms stay as exported.
function floatVertexData(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    for (const name of ['position', 'normal']) {
      const a = o.geometry.getAttribute(name);
      if (!a || a.array instanceof Float32Array) continue;
      const n = a.count, k = a.itemSize, out = new Float32Array(n * k);
      for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) out[i * k + c] = a.getComponent(i, c);
      o.geometry.setAttribute(name, new THREE.BufferAttribute(out, k));
    }
    const c = o.geometry.getAttribute('color');
    if (c && c.itemSize === 3 && !(c.array instanceof Float32Array)) {
      const full = c.array instanceof Uint8Array ? 255 : 65535, out = new c.array.constructor(c.count * 4).fill(full);
      for (let i = 0; i < c.count; i++) for (let k = 0; k < 3; k++) out[i * 4 + k] = Math.round(c.getComponent(i, k) * full);
      o.geometry.setAttribute('color', new THREE.BufferAttribute(out, 4, true));
    }
    const ic = o.isInstancedMesh ? o.instanceColor : null;
    if (ic && (ic.itemSize !== 3 || !(ic.array instanceof Float32Array))) {
      const out = new Float32Array(ic.count * 3);
      for (let i = 0; i < ic.count; i++) for (let k = 0; k < 3; k++) out[i * 3 + k] = ic.getComponent(i, k);
      o.instanceColor = new THREE.InstancedBufferAttribute(out, 3);
    }
  });
}

function addSky(scene, sky) {
  const dome = skyDome(sky);
  scene.add(dome);
  return dome;
}

// Image-based ambient (lighting.viewer_ambient = 'environment'): the Cycles world gradient above the
// horizon and the lawn bounce below, prefiltered, so bricks get both the sky's diffuse light and its
// glossy reflection (Cycles' Principled specular reflects the sky; a HemisphereLight gives no reflection).
function skyEnvironment(renderer, sky, below) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.add(skyDome(sky, below));
  const env = pmrem.fromScene(envScene, 0, 0.1, 20000).texture;
  pmrem.dispose();
  return env;
}

// Water reflects the same sky gradient as the Cycles world, so ocean and lagoon tint match the
// Cycles previews at grazing angles. Only materials named *water* get the env map.
function applySkyReflections(renderer, scene, sky, water = {}) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const skyScene = new THREE.Scene();
  skyScene.add(skyDome(sky));
  const env = pmrem.fromScene(skyScene, 0, 0.1, 20000).texture;
  let n = 0;
  scene.traverse((o) => {
    if (o.isMesh && o.material && /water/i.test(o.material.name)) {
      o.material.envMap = env;
      o.material.envMapIntensity = /ocean/i.test(o.material.name) ? (water.ocean_env_intensity ?? 1.0) : 1.0;
      o.material.needsUpdate = true;
      n += 1;
    }
  });
  pmrem.dispose();
  return n;
}

function cameraSetter(camera, controls, specs, beforeSet = () => {}) {
  return (i) => {
    beforeSet(i);
    const s = specs[i];
    const aspect = window.innerWidth / window.innerHeight;
    // Blender AUTO sensor fit, 36 mm horizontal sensor → match horizontal FOV
    const hfov = 2 * Math.atan(18 / s.lens_mm);
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / aspect));
    camera.position.copy(blenderToThree(s.location));
    controls.target.copy(blenderToThree(s.target));
    camera.updateProjectionMatrix();
    controls.update();
    return s.id;
  };
}

// Quality tier (loop 40): phones and small tablets get the light set (fewer triangles, smaller shadow map, lower pixel
// ratio). ?quality=low or ?quality=high overrides the guess.
function lowTier() {
  const want = new URLSearchParams(location.search).get('quality');
  if (want) return want === 'low';
  const touch = window.matchMedia?.('(pointer: coarse)').matches ?? false;
  return touch && Math.min(window.screen.width, window.screen.height) < 900;
}

async function main() {
  const config = await loadJSON('config.json');
  const base = config.data_base;
  const [layout, lightingData, palette, zonesData, splines, rideData, rideTracks] = await Promise.all(
    ['layout.json', 'lighting.json', 'palette.json', 'zones.json', 'splines.json', 'rides.json', 'ride_tracks.json'].map((f) => loadJSON(base + f)));
  let lighting = activeLighting(lightingData);
  const zones = zonesData.zones || [];

  const low = lowTier();
  const renderer = await makeRenderer(document.getElementById('app'));
  const backend = backendInfo(renderer);
  const view = { prev: new Float64Array(32), still: 0, hq: false };        // still-frame state, see the render loop
  let stillSamples = low ? 4 : config.still_samples ?? 8;
  const wake = () => { view.still = 0; view.hq = false; frame.reset(); window.__metrics.hq = false; };
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 80000);
  exposure.value = Math.pow(2, lighting.exposure ?? 0);
  const [display, cloudMap] = await Promise.all([makeDisplay(lighting.viewer_lut), loadClouds(lightingData.clouds)]);   // Blender's display transform
  const frame = setupFrame(renderer, display);
  if (cloudMap) { lightingData.clouds.map = cloudMap; lighting = activeLighting(lightingData, lighting.default); }
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  const { sun, ground: envGround } = addLights(scene, lighting, palette);
  if (envGround) scene.environment = skyEnvironment(renderer, lighting.sky, envGround);
  const sky = addSky(scene, lighting.sky);

  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);   // park.glb is meshopt + quantized
  const bar = document.getElementById('load-bar');
  const parts = { total: Object.keys(config.assets.zones ?? {}).length, loaded: 0, failed: 0, full_ms: null };
  const loadPart = async (url, onProgress) => {
    const gltf = await loader.loadAsync(url, onProgress);
    floatVertexData(gltf.scene);
    scene.add(gltf.scene);
    return gltf.scene;
  };
  for (const url of config.assets.initial) await loadPart(url, (e) => { if (bar && e.total) bar.style.width = `${Math.round((100 * e.loaded) / e.total)}%`; });
  const reflective = applySkyReflections(renderer, scene, lighting.sky, palette.water);
  const studLod = layout.stud_lod ? setupStudLod(scene, layout.stud_lod, palette.material, low) : null;
  studLawns(scene, palette.ground_studs, layout.extent_m);
  const lawnStuds = low ? null : setupLawnStuds(scene, palette.ground_studs, layout.extent_m);   // phones keep the relief alone
  const scatterLod = setupScatterLod(layout.stud_lod, low);
  scatterLod.add(scene);
  const shadow = setupSunShadow(renderer, scene, sun, low ? { ...lighting.viewer_shadow, ...lighting.viewer_shadow.low } : lighting.viewer_shadow);   // before markers/car are added
  // Moving rides (web/fair.js). They run from the first picture on; people who asked their system for less motion start with them parked.
  const fair = setupFair(scene, rideData, rideTracks, splines.coasters || [], palette, {
    near_m: low ? 22 : layout.stud_lod?.ride_near_m ?? 60, shadows: !low, tiny_px: low ? 4 : 1.6, running: !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches });
  const crowd = [];
  if (low) scene.traverse((o) => { if (o.isMesh && /^(visitors|furniture)$/.test(o.name)) crowd.push(o); });
  const lighten = (part) => { if (low) part.traverse((o) => { if (/^(massdetail|platestuds|ridedetail)/.test(o.name)) o.visible = false; }); };   // phones: plain walls
  const crowdCells = crowd.flatMap((o) => cutIntoCells(o));
  const crowdFar = layout.stud_lod?.low_crowd_m ?? 70;
  function applyLighting(name) {
    lighting = activeLighting(lightingData, name);
    const preset = lighting.presets[lighting.default];
    aimSun(sun, preset);
    if (shadow) shadow.setSun(sun.position);
    sky.userData.setSky(lighting.sky);
    if (envGround) {
      const old = scene.environment;
      scene.environment = skyEnvironment(renderer, lighting.sky, groundBounceColor(preset, skyIrradianceColor(lighting.sky), palette));
      old?.dispose();
    }
    applySkyReflections(renderer, scene, lighting.sky, palette.water);
    const u = new URL(location.href);
    u.searchParams.set('tod', lighting.default);
    history.replaceState(null, '', u);
    wake();
  }
  addTimeToggle(Object.keys(lighting.presets), lighting.default, applyLighting);
  window.__setLighting = (name) => { applyLighting(name); return lighting.default; };
  document.getElementById('credit').textContent = (config.credits || []).join(' · ');   // plain text; no external data ships

  // Ground meshes for raycasts (everything built except sky and markers); the paths ribbon is the walk surface.
  const raycaster = new THREE.Raycaster();
  const ground = [], walk = [];
  const isRide = (o) => /^(coaster_|ride)/i.test(o.name) || /^(coaster_|ride)/i.test(o.parent?.name || '');
  const addGround = (part) => part.traverse((o) => {
    if (!o.isMesh || o.name === 'sky_dome' || isRide(o) || /^(scatter|visitors|furniture|lawn_studs)/.test(`${o.name}`) || /^scatter/.test(o.parent?.name || '')) return;
    ground.push(o);
    if (/^paths/i.test(o.name) || /^paths/i.test(o.parent?.name || '')) walk.push(o);
  });
  addGround(scene);
  const tour = splines.tour || { points: [] };
  const cam = tour.camera || {};
  const samples = tour.points.length > 1 ? buildTourSamples(raycaster, walk.length ? walk : ground, ground, tour) : [];
  const tourLength = samples.length ? samples[samples.length - 1].s : 0;
  const { markers } = addHotspots(scene, raycaster, ground, zones, palette);
  const card = document.getElementById('card');
  const zoneIndex = (z) => zones.findIndex((q) => q.id === z?.id);
  const state = { mode: 'orbit', s: 0, hold: 0, zone: null, look: new THREE.Vector3(), ride: 0, turn: 0, tilt: 0, live: '' };
  const rides = fair.list;
  const pick = document.getElementById('ride-pick');
  for (const name of [...new Set(rides.map((r) => r.group))]) {
    const g = document.createElement('optgroup');
    g.label = name;
    rides.forEach((r, i) => { if (r.group === name) g.append(new Option(r.name, String(i))); });
    pick.append(g);
  }
  function board(i) {                                       // take a seat: the ride starts from its first second
    state.ride = i;
    pick.value = String(i);
    state.turn = state.tilt = 0;
    fair.state.time = 0;
    fair.touch();
    rideCard(rides[i]);
    placeRide(0, true);
  }
  pick.addEventListener('change', () => { if (state.mode === 'ride') board(+pick.value); });
  function rideCard(r) {
    const z = zones.find((q) => q.id === r.zone);
    card.querySelector('.card-num').textContent = r.group === 'Coasters' ? 'Coaster ride' : 'Ride';
    card.querySelector('.card-name').textContent = r.name;
    card.querySelector('.card-theme').textContent = `${z ? z.name + ' · ' : ''}${r.what}${r.group === 'Coasters' ? `, ${r.length.toFixed(0)} m of track` : ''}`;
    card.querySelector('.card-live').hidden = false;
    card.querySelector('.card-nav').hidden = true;
    const out = card.querySelector('.card-pano');
    out.hidden = !r.camera;
    out.textContent = 'Watch from outside';
    card.hidden = false;
  }
  // Watching a ride from its own camera: the card stays and leads back on board.
  function watchRide(i, snap = false) {
    const r = rides[i];
    if (state.mode !== 'orbit') setMode('orbit');
    state.watch = i;
    rideCard(r);
    card.querySelector('.card-live').hidden = true;
    card.querySelector('.card-pano').hidden = false;
    card.querySelector('.card-pano').textContent = 'Take a ride';
    flyTo(allCams.find((c) => c.id === r.camera), snap);
  }
  const eye = new THREE.Vector3(), upright = new THREE.Vector3(), basis = new THREE.Matrix4(), facing = new THREE.Quaternion(), lookAround = new THREE.Quaternion(), euler = new THREE.Euler(0, 0, 0, 'YXZ');
  function placeRide(dt, snap = false) {
    const r = rides[state.ride], p = fair.seat(r);
    camera.position.copy(p.position);
    upright.copy(p.up).addScaledVector(p.forward, -p.up.dot(p.forward)).normalize();
    facing.setFromRotationMatrix(basis.lookAt(eye.set(0, 0, 0), p.forward, upright));
    lookAround.setFromEuler(euler.set(state.tilt - 0.12, state.turn, 0));           // dragging looks around; at rest a little down
    facing.multiply(lookAround);
    if (snap) camera.quaternion.copy(facing); else camera.quaternion.slerp(facing, 1 - Math.exp(-dt * 14));
    const live = `${Math.round(p.kmh)} km/h${p.height > 8 ? ` · ${Math.round(p.height)} m up` : ''}`;
    if (live !== state.live) { state.live = live; card.querySelector('.card-live').textContent = live; }
  }
  let drag = null;
  renderer.domElement.addEventListener('pointerdown', (ev) => { if (state.mode === 'ride') drag = { x: ev.clientX, y: ev.clientY, turn: state.turn, tilt: state.tilt }; });
  window.addEventListener('pointermove', (ev) => {
    if (!drag || state.mode !== 'ride') return;
    state.turn = drag.turn + (ev.clientX - drag.x) * 0.005;
    state.tilt = THREE.MathUtils.clamp(drag.tilt + (ev.clientY - drag.y) * 0.004, -1.2, 1.2);
  });
  for (const ev of ['pointerup', 'pointercancel']) window.addEventListener(ev, () => { drag = null; });
  // Rides on or off: parked rides let the picture settle and the graphics card rest.
  const runBtn = document.getElementById('rides-run');
  const showRun = () => { runBtn.textContent = fair.state.running ? 'Pause rides' : 'Run rides'; };
  runBtn.addEventListener('click', () => { fair.state.running = !fair.state.running; showRun(); wake(); });
  showRun();

  function setMode(mode) {
    if (panos?.state.active) {
      panos.close();
      markers.forEach((m) => { m.visible = true; });
      document.getElementById('tod').hidden = false;
      document.getElementById('pano-hint').classList.remove('on');
    }
    state.mode = mode;
    state.paused = false;
    document.querySelectorAll('#modes button').forEach((b) => b.classList.toggle('on', b.dataset.mode === mode));
    controls.enabled = mode === 'orbit';
    pick.hidden = mode !== 'ride';
    state.watch = null;
    if (mode === 'ride') {
      const hfov = 2 * Math.atan(18 / 18);  // 18 mm on-board lens
      camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / camera.aspect));
      camera.updateProjectionMatrix();
      state.zone = null;
      if (!fair.state.running) { fair.state.running = true; showRun(); }
      board(state.ride);
    } else if (mode === 'tour') {
      const hfov = 2 * Math.atan(18 / 24);  // 24 mm lens for the walk-through
      camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / camera.aspect));
      camera.updateProjectionMatrix();
      const pose = tourPose(samples, cam, state.s);
      state.look.copy(pose.target);
    } else {
      showCard(card, null);
      state.zone = null;
    }
  }
  function placeTour(dt, snap = false) {
    if (!samples.length) return;
    if (dt > 0) {
      if (state.s >= tourLength) {
        state.hold += dt;                       // finale: hold at the lagoon front, then restart
        if (state.hold > 4) { state.s = 0; state.hold = 0; snap = true; }
      } else state.s = Math.min(tourLength, state.s + (cam.speed_mps ?? 12) * dt);
    }
    const pose = tourPose(samples, cam, state.s);
    camera.position.copy(pose.position);
    if (snap) state.look.copy(pose.target); else state.look.lerp(pose.target, Math.min(1, dt * 2.5));
    camera.lookAt(state.look);
    const z = zoneAt(zones, pose.x, pose.y);
    if (z && z.id !== state.zone) { state.zone = z.id; showCard(card, z, zoneIndex(z), zones.length); }
    return z;
  }
  document.querySelectorAll('#modes button[data-mode]').forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
  card.querySelector('.card-close').addEventListener('click', () => closeCard());

  // Orbit mode: click a hotspot badge to open its card and fly the orbit target to it.
  const pointer = new THREE.Vector2();
  renderer.domElement.addEventListener('click', (ev) => {
    if (state.mode !== 'orbit' || panos.state.active) return;
    pointer.set((ev.clientX / window.innerWidth) * 2 - 1, -(ev.clientY / window.innerHeight) * 2 + 1);
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(markers, false)[0];
    if (!hit) return;
    visitZone(zoneIndex({ id: hit.object.userData.zone }));
  });

  // Zone visits: the card opens and the camera glides to that zone's best view (config.zone_views → preview or detail
  // camera). The card's arrows and the arrow keys go round the zones.
  const allCams = [...layout.preview_cameras, ...(layout.detail_cameras || []), ...rideTracks.cameras];
  const fly = { on: false, t: 0, dur: 1, p0: new THREE.Vector3(), p1: new THREE.Vector3(), q0: new THREE.Vector3(), q1: new THREE.Vector3(), f0: 50, f1: 50, lift: 0 };
  const lensFov = (mm) => THREE.MathUtils.radToDeg(2 * Math.atan(18 / mm / camera.aspect));
  function visitZone(i, snap = false) {
    const n = zones.length, k = ((i % n) + n) % n, z = zones[k];
    if (state.mode !== 'orbit') setMode('orbit');
    state.zone = z.id;
    showCard(card, z, k, n);
    if (panos.state.active) { if (panos.has(z.id)) showPano(true); else panos.close(); snap = true; }
    panoButton();
    state.watch = null;
    flyTo(allCams.find((c) => c.id === config.zone_views?.[z.id]), snap);
    return z.id;
  }
  function flyTo(spec, snap = false) {
    if (!spec) return;
    fly.p0.copy(camera.position); fly.q0.copy(controls.target); fly.f0 = camera.fov;
    fly.p1.copy(blenderToThree(spec.location)); fly.q1.copy(blenderToThree(spec.target)); fly.f1 = lensFov(spec.lens_mm);
    const d = fly.p0.distanceTo(fly.p1);
    Object.assign(fly, { on: true, t: snap ? 1 : 0, dur: THREE.MathUtils.clamp(d / 160, 1.2, 4), lift: Math.min(60, d * 0.15) });
    controls.enabled = false;
    if (snap) stepFly(0);
    if (panos.state.active) controls.enabled = false;
  }
  function stepFly(dt) {
    fly.t = Math.min(1, fly.t + dt / fly.dur);
    const e = fly.t * fly.t * fly.t * (fly.t * (fly.t * 6 - 15) + 10);        // ease in and out
    camera.position.lerpVectors(fly.p0, fly.p1, e);
    camera.position.y += fly.lift * Math.sin(Math.PI * e);
    controls.target.lerpVectors(fly.q0, fly.q1, e);
    camera.fov = fly.f0 + (fly.f1 - fly.f0) * e;
    camera.updateProjectionMatrix();
    camera.lookAt(controls.target);
    if (fly.t >= 1) { fly.on = false; controls.enabled = state.mode === 'orbit'; }
  }
  // 360-degree pictures: the card's button swaps the park for the zone's Cycles panorama and back.
  const panos = setupPanos(renderer, config.panos);
  const panoBtn = card.querySelector('.card-pano'), fade = document.getElementById('fade');
  const blink = async (swap) => {
    fade.classList.add('on');
    await new Promise((done) => { setTimeout(done, 180); });
    try { await swap(); } finally { fade.classList.remove('on'); wake(); }
  };
  function panoButton() {
    panoBtn.hidden = !panos.has(state.zone) || state.mode !== 'orbit';
    panoBtn.textContent = panos.state.active ? 'Back to the park' : 'Look around in 360°';
  }
  function showPano(on) {
    return blink(async () => {
      try {
        if (on) await panos.open(state.zone); else panos.close();
      } catch (e) {                                        // stay in the live park and say so on the button
        console.warn(`panorama ${state.zone} did not load`, e);
        panoButton();
        panoBtn.textContent = 'The picture did not load';
        return;
      }
      markers.forEach((m) => { m.visible = !on; });
      controls.enabled = !on && state.mode === 'orbit';
      const tod = document.getElementById('tod');
      if (tod) tod.hidden = on;                            // the pictures show the morning
      document.querySelector('#modes button[data-mode="orbit"]').classList.toggle('on', !on && state.mode === 'orbit');
      const hint = document.getElementById('pano-hint');
      clearTimeout(hint.timer);
      hint.classList.toggle('on', on);
      if (on) hint.timer = setTimeout(() => hint.classList.remove('on'), 4000);
      panoButton();
    });
  }
  renderer.domElement.addEventListener('pointerdown', () => document.getElementById('pano-hint').classList.remove('on'));
  panoBtn.addEventListener('click', () => {                 // on a ride's card the same button changes between seat and outside view
    if (state.mode === 'ride') watchRide(state.ride);
    else if (state.watch !== null && state.watch !== undefined) { state.ride = state.watch; setMode('ride'); }
    else showPano(!panos.state.active);
  });
  function closeCard() {                                   // closing the card in a panorama leads back to the park
    showCard(card, null);
    if (panos.state.active) showPano(false).then(() => showCard(card, null));
  }
  const step = (d) => visitZone(Math.max(0, zoneIndex({ id: state.zone })) + d);
  card.querySelector('.card-prev').addEventListener('click', () => step(-1));
  card.querySelector('.card-next').addEventListener('click', () => step(1));
  window.addEventListener('keydown', (ev) => {
    if (ev.key === 'ArrowRight') step(1);
    else if (ev.key === 'ArrowLeft') step(-1);
    else if (ev.key === 'Escape') closeCard();
  });

  document.getElementById('loader').remove();
  document.getElementById('modes').hidden = false;
  document.getElementById('modes').appendChild(document.getElementById('backend'));   // after the time-of-day button
  const pace = { ms: 16 };                                  // smoothed time between moving frames, see the render loop
  showBackend(backend, () => `${Math.round(1000 / pace.ms)} pictures a second while the view moves`);

  // The rest of the park: planting first, then the zones, nearest to the camera first, three files at a time.
  async function loadZones() {
    const pill = document.getElementById('zones-pill');
    const far = (id) => { const z = zones.find((q) => q.id === id); return z?.hotspot ? camera.position.distanceTo(blenderToThree([z.hotspot[0], z.hotspot[1], 50])) : 0; };
    const queue = Object.entries(config.assets.zones ?? {});
    const next = () => { queue.sort((a, b) => far(a[0]) - far(b[0])); return queue.shift(); };
    const worker = async () => {
      for (let job = next(); job; job = next()) {
        try {
          const part = await loadPart(job[1]);
          if (job[0] === 'rides') { fair.add(part); parts.loaded += 1; wake(); continue; }
          studLod?.add(part);
          lawnStuds?.add(part);
          scatterLod.add(part);
          shadow?.add(part);
          addGround(part);
          lighten(part);
          parts.loaded += 1;
        } catch (e) { parts.failed += 1; console.error(`part ${job[0]} did not load`, e); }
        pill.textContent = `Building the park: ${parts.loaded} of ${parts.total}`;
        wake();
      }
    };
    pill.hidden = !queue.length;
    await Promise.all([worker(), worker(), worker()]);
    parts.full_ms = Math.round(performance.now() - t0);
    pill.hidden = true;
  }

  window.__setCamera = cameraSetter(camera, controls, allCams, () => { fly.on = false; setMode('orbit'); });
  window.__pano = async (i) => { visitZone(i, true); await showPano(true); return { zone: panos.state.zone, card: card.hidden ? '' : card.querySelector('.card-name').textContent }; };
  window.__visitZone = (i) => ({ zone: visitZone(i, true), card: card.querySelector('.card-name').textContent, hidden: card.hidden });
  window.__cameraCount = allCams.length;
  window.__cameraIds = allCams.map((c) => c.id);
  window.__setCamera(0);
  // Eval hooks: jump the tour to a fraction of its length (paused), report the card and zone; clearance.
  window.__tour = (frac) => {
    setMode('tour');
    state.s = tourLength * frac; state.hold = 0; state.paused = true;
    const z = placeTour(0, true);
    return { zone: z?.id ?? null, card: card.hidden ? '' : card.querySelector('.card-name').textContent, s: +state.s.toFixed(1) };
  };
  window.__tourClearance = (stride = 4) => tourClearance(raycaster, ground, samples, cam, stride);
  // Ride hooks: take a seat on ride i a given part of the way round (rides held at that second); per-ride checks; hold all rides at a second
  // ('still' = the second of the Blender stills, null = run on).
  window.__ride = (i, share) => {
    state.ride = i;
    setMode('ride');
    fair.state.frozen = fair.secondAt(rides[i], share);
    fair.touch();
    placeRide(0, true);
    const e = camera.position;
    return { ride: rides[i].id, name: rides[i].name, second: +fair.state.frozen.toFixed(2), kmh: Math.round(fair.seat(rides[i]).kmh), eye: [+e.x.toFixed(2), +(-e.z).toFixed(2), +e.y.toFixed(2)] };
  };
  window.__rideChecks = () => fair.checks((x, y) => groundY(raycaster, ground, x, y));
  window.__watchRide = (i) => { watchRide(i, true); return { ride: rides[i].id, camera: rides[i].camera, card: card.querySelector('.card-name').textContent }; };
  window.__setRideTime = (t) => { fair.state.frozen = t; fair.touch(); wake(); return fair.info(); };

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Still-frame supersampling: while anything moves the renderer runs at the base pixel ratio; once the view has held
  // still for a few frames it draws at the still ratio (2x by default, MSAA on top), adds config.still_samples pictures
  // shifted by less than a pixel (web/frame.js) and then idles until the view changes. A machine that needs more than
  // slow_ms for such a frame stops after two.
  const baseRatio = Math.min(window.devicePixelRatio, low ? 1.5 : 2);
  const stillRatio = Math.max(baseRatio, low ? 1.5 : config.still_pixel_ratio ?? 2);
  const viewChanged = () => {
    const a = camera.matrixWorld.elements, b = camera.projectionMatrix.elements;
    let moved = false;
    for (let i = 0; i < 16; i++) {
      if (Math.abs(a[i] - view.prev[i]) > 1e-6 || Math.abs(b[i] - view.prev[16 + i]) > 1e-9) moved = true;
      view.prev[i] = a[i]; view.prev[16 + i] = b[i];
    }
    return moved;
  };
  for (const hook of ['__setCamera', '__tour', '__ride', '__visitZone', '__watchRide']) {
    const fn = window[hook];
    window[hook] = (...args) => { wake(); return fn(...args); };
  }
  ['pointerdown', 'wheel', 'keydown'].forEach((ev) => window.addEventListener(ev, wake, { passive: true }));
  window.addEventListener('resize', () => { wake(); panos.touch(); });

  setTimeout(loadZones, 0);                               // after the first frame is on its way
  let forceStill = false;
  window.__setStill = (n) => { stillSamples = n; forceStill = true; wake(); };   // eval: exact number of still pictures
  const liveGap = 1000 / (config.live_fps ?? 40) - 4;
  let shadowAt = 0, dullUntil = 0;
  let frames = 0, frameMs = 0, baseFrames = 0, hqFrames = 0, hqMs = 0, last = performance.now();
  renderer.setAnimationLoop(() => {
    const dt0 = performance.now() - last;
    const dt = Math.min(0.1, dt0 / 1000);
    const live = !panos.state.active && fair.state.moving > 0;                        // rides run in this view
    if (live && view.still >= 3 && (last + liveGap > performance.now() || !frame.ready()) && !fly.on && state.mode === 'orbit') {
      controls.update();                                    // the view rests: the rides alone need no more than live_fps pictures a second
      camera.updateMatrixWorld();
      if (!viewChanged()) return;
      view.still = -1;
    }
    if (!panos.state.active) fair.advance(Math.min(0.5, dt0 / 1000));
    if (state.mode === 'tour') placeTour(state.paused ? 0 : dt);
    else if (state.mode === 'ride') placeRide(state.paused ? 0 : dt);
    else if (panos.state.active) { /* the panorama has its own look-around */ }
    else if (fly.on) stepFly(dt);
    else controls.update();
    sky.position.copy(camera.position);
    camera.updateMatrixWorld();
    const lod = studLod ? studLod.update(camera) : null;
    const planting = scatterLod.update(camera);
    lawnStuds?.update(camera);
    for (const c of crowdCells) c.mesh.visible = c.centre.distanceTo(camera.position) - c.r < crowdFar;
    const now0 = performance.now(), ridesMoved = !panos.state.active && fair.update(camera);
    if (shadow && !shadow.update(camera, state.mode === 'orbit' ? controls.target : null) && ridesMoved && now0 - shadowAt >= (pace.ms < 19 ? 30 : Math.min(400, 3 * pace.ms))) shadow.redraw(), shadowAt = now0;
    view.still = viewChanged() || view.still < 0 ? 0 : view.still + 1;
    if (ridesMoved && !fair.state.moving) wake();           // parked rides were moved to another second
    if (view.still === 0 && renderer.getPixelRatio() !== baseRatio) { renderer.setPixelRatio(baseRatio); view.hq = false; frame.reset(); }
    let rendered = 'none';
    if (view.still < 3 || fair.state.moving || (!view.hq && stillSamples > 0)) renderer.info.reset();      // counts one displayed frame, still passes included
    if (panos.state.active) {
      if (renderer.getPixelRatio() !== baseRatio) renderer.setPixelRatio(baseRatio);
      if (view.still === 0) panos.touch();
      if (panos.render()) rendered = 'base';
      view.hq = view.still >= 3;
    } else if (view.still >= 3 && fair.state.moving) {        // the view rests while rides run: sharper pictures where the card is quick enough
      if (renderer.getPixelRatio() === stillRatio && frame.ms() > (config.live_ms ?? 24)) dullUntil = now0 + 20000;
      const ratio = now0 < dullUntil || forceStill ? baseRatio : stillRatio;
      if (renderer.getPixelRatio() !== ratio) renderer.setPixelRatio(ratio);
      frame.draw(scene, camera);
      frame.watch();
      rendered = 'live';
    } else if (view.still < 3) { frame.draw(scene, camera); rendered = 'base'; }
    else if (!view.hq && stillSamples === 0) view.hq = true;       // eval: the plain moving picture is enough
    else if (!view.hq && frame.ready()) {
      if (frame.count() === 0) renderer.setPixelRatio(stillRatio);
      const slow = frame.count() > 0 && frame.ms() > (config.slow_ms ?? 250);       // time the last picture took on the card
      const k = frame.step(scene, camera);
      const want = parts.loaded + parts.failed < parts.total ? 1 : stillSamples;   // no long averages while zones still arrive
      view.hq = k >= want || (slow && !forceStill && k >= 2);
      rendered = 'hq';
    }
    const now = performance.now();
    frames += 1;
    if (rendered === 'base') { frameMs += now - last; pace.ms += (now - last - pace.ms) * 0.08; }
    else if (rendered === 'hq') { hqFrames += 1; hqMs += now - now0; }
    if (rendered === 'base') baseFrames += 1;
    last = now;
    const info = renderer.info;
    Object.assign(window.__metrics, {
      hq: view.hq,
      planting,
      pixel_ratio: renderer.getPixelRatio(),
      still_pixel_ratio: stillRatio,
      hq_frames: hqFrames,
      still_samples: frame.count(),
      still_ms: +frame.ms().toFixed(1),
      hq_frame_ms: hqFrames ? +(hqMs / hqFrames).toFixed(2) : null,
      ready: true,
      load_ms: window.__metrics.load_ms ?? Math.round(now - t0),
      parts,
      quality: low ? 'low' : 'high',
      backend,
      calls: info.render.drawCalls,
      triangles: info.render.triangles,
      programs: info.memory.programs,
      textures: info.memory.textures,
      geometries: info.memory.geometries,
      frames,
      avg_frame_ms: +(frameMs / Math.max(1, baseFrames)).toFixed(2),
      idle_frames: frames - baseFrames - hqFrames,
      water_env: reflective,
      view_lut: display.lut,
      lod,
      shadow: shadow ? shadow.info() : { enabled: false },
      features: {
        lod: !!studLod && studLod.zones > 0,
        tour: samples.length > 1 && tourLength > 0,
        panos: panos.count > 0 && panos.count === zones.length,
        time_of_day: Object.keys(lighting.presets).length > 1,
        hotspots: markers.length > 0 && markers.length === zones.filter((z) => z.hotspot).length,
        ride: rides.length === (splines.coasters || []).length + rideData.rides.length + rideData.tracks.length && rides.every((r) => r.lap > 0),
      },
      ride_tracks: rides.length,
      fair: fair.info(),
      ride_pick_visible: !pick.hidden,
      tour_samples: samples.length,
      tour_length_m: Math.round(tourLength),
      hotspot_markers: markers.length,
      lighting: lighting.default,
    });
  });
}

main().catch((err) => {
  console.error(err);
  window.__metrics = { ready: false, error: String(err) };
  const loader = document.getElementById('loader');
  if (loader) loader.querySelector('.load-name').textContent = 'The park could not start: ' + (err?.message ?? err);
});
