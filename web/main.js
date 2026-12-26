// Brick Park 3D viewer. Data-driven: reads config.json + the shared data/*.json written by the build.
// Exposes window.__metrics (renderer.info, load ms) and window.__setCamera(i) for eval/probe.js.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { addHotspots, buildTourSamples, showCard, tourClearance, tourPose, zoneAt } from './tour.js';
import { makeRideCar, rideClearance, ridePose, rideRoll, rideSpeed, rideTracks } from './ride.js';
import { cutIntoCells } from './cells.js';
import { useCentroidVaryings } from './centroid.js';
import { setupStill } from './still.js';
import { setupStudLod } from './studlod.js';
import { studLawns } from './lawn.js';
import { setupLawnStuds } from './lawnstuds.js';
import { setupScatterLod } from './scatterlod.js';
import { addViewLut, useViewLut } from './tonemap.js';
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

function makeRenderer(container) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  container.appendChild(renderer.domElement);
  return renderer;
}

// Time of day (loop 29): ?tod=<preset> picks a lighting.json preset (default lighting.default); the preset's own sky
// colours override lighting.sky, as render/preview.py preset_sky does. The toggle button swaps presets in place.
function activeLighting(data, want = new URLSearchParams(location.search).get('tod')) {
  const name = want && data.presets[want] ? want : data.default;
  const preset = data.presets[name];
  const clouds = data.clouds && { ...data.clouds, ...(preset.clouds ?? {}) };
  return { ...data, default: name, sky: { ...data.sky, ...(preset.sky ?? {}), clouds } };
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

const cloudTones = (c) => (c ? [new THREE.Color(c.shade).multiplyScalar(c.strength), new THREE.Color(c.color).multiplyScalar(c.strength)] : [new THREE.Color(), new THREE.Color()]);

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

// Sky dome with the same gradient as the Cycles world (render/preview.py): horizon → zenith by
// view elevation ** exponent, evaluated per pixel (per-vertex colours band near the horizon, where the
// exponent is steep). Below the horizon it shows the horizon colour like the Cycles world, or `below`
// (the lawn bounce) when it is used as the environment light.
function skyDome(sky, below = null) {
  const geo = new THREE.SphereGeometry(15000, 48, 24);
  const u = {
    uHorizon: { value: new THREE.Color(sky.horizon).multiplyScalar(sky.strength) },
    uZenith: { value: new THREE.Color(sky.zenith).multiplyScalar(sky.strength) },
    uBelow: { value: below ? below.clone() : new THREE.Color(sky.horizon).multiplyScalar(sky.strength) },
    uExp: { value: sky.exponent },
    uClouds: { value: sky.clouds?.map ?? null },
    uCloudTone: { value: cloudTones(sky.clouds) },
    uCloudTop: { value: THREE.MathUtils.degToRad(sky.clouds?.top_deg ?? 90) },
  };
  const mat = new THREE.MeshBasicMaterial({ side: THREE.BackSide, depthWrite: false, fog: false });
  mat.onBeforeCompile = (shader) => {
    addViewLut(shader);
    Object.assign(shader.uniforms, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vSkyDir;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSkyDir = position;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vSkyDir;
uniform vec3 uHorizon;
uniform vec3 uZenith;
uniform vec3 uBelow;
uniform float uExp;${sky.clouds?.map ? '\nuniform sampler2D uClouds;\nuniform vec3 uCloudTone[2];\nuniform float uCloudTop;' : ''}`)
      .replace('#include <color_fragment>', `float skyUp = normalize( vSkyDir ).y;
diffuseColor.rgb = skyUp < 0.0 ? uBelow : mix( uHorizon, uZenith, pow( max( skyUp, 0.0 ), uExp ) );${sky.clouds?.map ? `
if ( skyUp > 0.0 ) {
  vec2 cloud = texture2D( uClouds, vec2( fract( atan( -vSkyDir.z, vSkyDir.x ) / 6.28318530718 ), min( asin( min( skyUp, 1.0 ) ) / uCloudTop, 1.0 ) ) ).rg;
  diffuseColor.rgb = mix( diffuseColor.rgb, mix( uCloudTone[ 0 ], uCloudTone[ 1 ], cloud.g ), cloud.r );
}` : ''}`);
  };
  const dome = new THREE.Mesh(geo, mat);
  dome.userData.setSky = (q) => {
    u.uHorizon.value.set(q.horizon).multiplyScalar(q.strength);
    u.uZenith.value.set(q.zenith).multiplyScalar(q.strength);
    if (!below) u.uBelow.value.copy(u.uHorizon.value);
    u.uExp.value = q.exponent;
    u.uCloudTone.value = cloudTones(q.clouds);
  };
  dome.name = 'sky_dome';
  dome.renderOrder = -1;
  dome.frustumCulled = false;
  return dome;
}

// park.glb ships positions/normals quantized (KHR_mesh_quantization, int16/int8) to keep the download
// small. Software WebGL (and some mobile GPUs) draw normalized-int vertex data on a slow path, so
// expand POSITION and NORMAL back to float32 once after load; the node transforms stay as exported.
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
  const [layout, lightingData, palette, zonesData, splines] = await Promise.all(
    ['layout.json', 'lighting.json', 'palette.json', 'zones.json', 'splines.json'].map((f) => loadJSON(base + f)));
  let lighting = activeLighting(lightingData);
  const zones = zonesData.zones || [];
  const railData = await loadJSON(base + 'ride_rails.json').catch(() => null);  // optional build output

  useCentroidVaryings();                                   // before any material compiles
  const low = lowTier();
  const renderer = makeRenderer(document.getElementById('app'));
  const view = { prev: new Float64Array(32), still: 0, hq: false };        // still-frame state, see the render loop
  renderer.info.autoReset = false;
  const still = setupStill(renderer);
  let stillSamples = low ? 4 : config.still_samples ?? 8;
  const wake = () => { view.still = 0; view.hq = false; still.reset(); window.__metrics.hq = false; };
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 80000);
  renderer.toneMappingExposure = Math.pow(2, lighting.exposure ?? 0);
  const [viewLut, cloudMap] = await Promise.all([useViewLut(renderer, lighting.viewer_lut), loadClouds(lightingData.clouds)]);   // Blender's display transform (before any shader compiles)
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
  const crowd = [];
  if (low) scene.traverse((o) => { if (o.isMesh && /^(visitors|furniture)$/.test(o.name)) crowd.push(o); });
  const lighten = (part) => { if (low) part.traverse((o) => { if (/^(massdetail|platestuds)/.test(o.name)) o.visible = false; }); };   // phones: plain walls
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
  const isRide = (o) => /^coaster_/i.test(o.name) || /^coaster_/i.test(o.parent?.name || '');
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
  const state = { mode: 'orbit', s: 0, hold: 0, zone: null, look: new THREE.Vector3(), ride: 0, rs: 0, roll: 0, kmh: -1 };
  // Ride tracks are built just after the first frame so they never delay the initial load.
  const rides = [];
  const pick = document.getElementById('ride-pick');
  const car = makeRideCar();
  scene.add(camera);                       // the lead car rides along as a child of the camera
  camera.add(car);
  setTimeout(() => {
    rides.push(...rideTracks(raycaster, ground, splines.coasters || [], { railZ: railData?.rail_z }));
    rides.forEach((r, i) => pick.add(new Option(r.name, String(i))));
    pick.hidden = !rides.length || state.mode !== 'ride';   // the coaster picker belongs to Ride mode
  }, 0);
  const carColor = (i) => {
    const key = (splines.coasters || [])[i]?.colors?.car;
    if (key && palette.colors?.[key]) car.userData.body.color.set(palette.colors[key]);
  };
  pick.addEventListener('change', () => { state.ride = +pick.value; state.rs = 0; carColor(state.ride); if (state.mode === 'ride') placeRide(0, true); });
  function rideCard(r) {
    const z = zones.find((q) => q.id === r.zone);
    card.querySelector('.card-num').textContent = 'Coaster ride';
    card.querySelector('.card-name').textContent = r.name;
    card.querySelector('.card-theme').textContent = `${z ? z.name + ' · ' : ''}${r.length.toFixed(0)} m of track`;
    card.querySelector('.card-live').hidden = false;
    card.querySelector('.card-nav').hidden = card.querySelector('.card-pano').hidden = true;
    card.hidden = false;
  }
  function placeRide(dt, snap = false) {
    const r = rides[state.ride];
    if (!r) return;
    state.rs = (state.rs + rideSpeed(r, state.rs) * dt) % r.length;
    const pose = ridePose(r, state.rs);
    camera.position.copy(pose.position);
    if (snap) state.look.copy(pose.target); else state.look.lerp(pose.target, Math.min(1, dt * 6));
    camera.lookAt(state.look);
    const lean = rideRoll(r, state.rs);
    state.roll = snap ? lean : state.roll + (lean - state.roll) * Math.min(1, dt * 3);
    camera.rotateZ(state.roll);
    const kmh = Math.round(rideSpeed(r, state.rs) * 3.6);
    if (kmh !== state.kmh) { state.kmh = kmh; card.querySelector('.card-live').textContent = `${kmh} km/h`; }
  }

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
    car.visible = mode === 'ride';
    pick.hidden = mode !== 'ride' || !rides.length;
    if (mode === 'ride') carColor(state.ride);
    if (mode === 'ride') {
      const hfov = 2 * Math.atan(18 / 18);  // 18 mm on-board lens
      camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / camera.aspect));
      camera.updateProjectionMatrix();
      state.zone = null;
      if (rides[state.ride]) { rideCard(rides[state.ride]); placeRide(0, true); }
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
  const allCams = [...layout.preview_cameras, ...(layout.detail_cameras || [])];
  const fly = { on: false, t: 0, dur: 1, p0: new THREE.Vector3(), p1: new THREE.Vector3(), q0: new THREE.Vector3(), q1: new THREE.Vector3(), f0: 50, f1: 50, lift: 0 };
  const lensFov = (mm) => THREE.MathUtils.radToDeg(2 * Math.atan(18 / mm / camera.aspect));
  function visitZone(i, snap = false) {
    const n = zones.length, k = ((i % n) + n) % n, z = zones[k];
    if (state.mode !== 'orbit') setMode('orbit');
    state.zone = z.id;
    showCard(card, z, k, n);
    if (panos.state.active) { if (panos.has(z.id)) showPano(true); else panos.close(); snap = true; }
    panoButton();
    const spec = allCams.find((c) => c.id === config.zone_views?.[z.id]);
    if (!spec) return z.id;
    fly.p0.copy(camera.position); fly.q0.copy(controls.target); fly.f0 = camera.fov;
    fly.p1.copy(blenderToThree(spec.location)); fly.q1.copy(blenderToThree(spec.target)); fly.f1 = lensFov(spec.lens_mm);
    const d = fly.p0.distanceTo(fly.p1);
    Object.assign(fly, { on: true, t: snap ? 1 : 0, dur: THREE.MathUtils.clamp(d / 160, 1.2, 4), lift: Math.min(60, d * 0.15) });
    controls.enabled = false;
    if (snap) stepFly(0);
    if (panos.state.active) controls.enabled = false;
    return z.id;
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
  panoBtn.addEventListener('click', () => showPano(!panos.state.active));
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
  window.__cameraCount = layout.preview_cameras.length + (layout.detail_cameras || []).length;
  window.__setCamera(0);
  // Eval hooks: jump the tour to a fraction of its length (paused), report the card and zone; clearance.
  window.__tour = (frac) => {
    setMode('tour');
    state.s = tourLength * frac; state.hold = 0; state.paused = true;
    const z = placeTour(0, true);
    return { zone: z?.id ?? null, card: card.hidden ? '' : card.querySelector('.card-name').textContent, s: +state.s.toFixed(1) };
  };
  window.__tourClearance = (stride = 4) => tourClearance(raycaster, ground, samples, cam, stride);
  // Ride hooks: put the camera on coaster i at a fraction of its length (paused); per-coaster checks.
  window.__ride = (i, frac) => {
    state.ride = i; pick.value = String(i);
    setMode('ride');
    state.paused = true;
    state.rs = rides[i].length * frac;
    placeRide(0, true);
    const e = camera.position;
    return { coaster: rides[i].id, s: +state.rs.toFixed(1), speed_mps: +rideSpeed(rides[i], state.rs).toFixed(2),
      eye: [+e.x.toFixed(2), +(-e.z).toFixed(2), +e.y.toFixed(2)] };
  };
  window.__rideChecks = (step = 4) => rides.map((r) => ({ id: r.id, ...rideClearance(raycaster, ground, r, step) }));

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  // Still-frame supersampling: while anything moves the renderer runs at the base pixel ratio; once the view has held
  // still for a few frames it draws at the still ratio (2x by default, MSAA on top), adds config.still_samples pictures
  // shifted by less than a pixel (web/still.js) and then idles until the view changes. A machine that needs more than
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
  for (const hook of ['__setCamera', '__tour', '__ride', '__visitZone']) {
    const fn = window[hook];
    window[hook] = (...args) => { wake(); return fn(...args); };
  }
  ['pointerdown', 'wheel', 'keydown'].forEach((ev) => window.addEventListener(ev, wake, { passive: true }));
  window.addEventListener('resize', () => { wake(); panos.touch(); });

  setTimeout(loadZones, 0);                               // after the first frame is on its way
  let forceStill = false;
  window.__setStill = (n) => { stillSamples = n; forceStill = true; wake(); };   // eval: exact number of still pictures
  let frames = 0, frameMs = 0, baseFrames = 0, hqFrames = 0, hqMs = 0, last = performance.now();
  renderer.setAnimationLoop(() => {
    const dt0 = performance.now() - last;
    const dt = Math.min(0.1, dt0 / 1000);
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
    if (shadow) shadow.update(camera, state.mode === 'orbit' ? controls.target : null);
    view.still = viewChanged() ? 0 : view.still + 1;
    const now0 = performance.now();
    if (view.still === 0 && renderer.getPixelRatio() !== baseRatio) { renderer.setPixelRatio(baseRatio); view.hq = false; still.reset(); }
    let rendered = 'none';
    if (view.still < 3 || !view.hq) renderer.info.reset();      // counts one displayed frame, still passes included
    if (panos.state.active) {
      if (renderer.getPixelRatio() !== baseRatio) renderer.setPixelRatio(baseRatio);
      if (view.still === 0) panos.touch();
      if (panos.render()) rendered = 'base';
      view.hq = view.still >= 3;
    } else if (view.still < 3) { renderer.render(scene, camera); rendered = 'base'; }
    else if (!view.hq && still.ready()) {
      if (still.count() === 0) renderer.setPixelRatio(stillRatio);
      const slow = still.count() > 0 && still.ms() > (config.slow_ms ?? 250);       // time the last picture took on the card
      const k = still.step(scene, camera);
      const want = parts.loaded + parts.failed < parts.total ? 1 : stillSamples;   // no long averages while zones still arrive
      view.hq = k >= want || (slow && !forceStill && k >= 2);
      rendered = 'hq';
    }
    const now = performance.now();
    frames += 1;
    if (rendered === 'base') frameMs += now - last;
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
      still_samples: still.count(),
      still_ms: +still.ms().toFixed(1),
      hq_frame_ms: hqFrames ? +(hqMs / hqFrames).toFixed(2) : null,
      ready: true,
      load_ms: window.__metrics.load_ms ?? Math.round(now - t0),
      parts,
      quality: low ? 'low' : 'high',
      calls: info.render.calls,
      triangles: info.render.triangles,
      textures: info.memory.textures,
      geometries: info.memory.geometries,
      frames,
      avg_frame_ms: +(frameMs / Math.max(1, baseFrames)).toFixed(2),
      idle_frames: frames - baseFrames - hqFrames,
      water_env: reflective,
      view_lut: viewLut,
      lod,
      shadow: shadow ? shadow.info() : { enabled: false },
      features: {
        lod: !!studLod && studLod.zones > 0,
        tour: samples.length > 1 && tourLength > 0,
        panos: panos.count > 0 && panos.count === zones.length,
        time_of_day: Object.keys(lighting.presets).length > 1,
        hotspots: markers.length > 0 && markers.length === zones.filter((z) => z.hotspot).length,
        ride: rides.length > 0 && rides.length === (splines.coasters || []).length && rides.every((r) => r.length > 0),
      },
      ride_tracks: rides.length,
      ride_car: car.visible,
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
});
