// Brick Park 3D viewer. Data-driven: reads config.json + the shared data/*.json written by the build.
// Exposes window.__metrics (renderer.info, load ms) and window.__setCamera(i) for eval/probe.js.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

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

function addLights(scene, lighting) {
  const preset = lighting.presets[lighting.default];
  const el = THREE.MathUtils.degToRad(preset.sun_elevation_deg);
  const az = THREE.MathUtils.degToRad(preset.sun_azimuth_deg);
  const sun = new THREE.DirectionalLight(new THREE.Color(preset.sun_color), preset.sun_strength);
  // azimuth measured clockwise from north in the Blender ground plane
  sun.position.copy(blenderToThree([Math.sin(az) * Math.cos(el), Math.cos(az) * Math.cos(el), Math.sin(el)]).multiplyScalar(1000));
  scene.add(sun);
  const hemi = lighting.hemisphere;
  scene.add(new THREE.HemisphereLight(new THREE.Color(hemi.sky), new THREE.Color(hemi.ground), hemi.intensity));
}

// Sky dome with the same gradient as the Cycles world (render/preview.py): horizon → zenith by
// view elevation ** exponent, tone-mapped (AgX) like the rest of the scene.
function skyDome(sky) {
  const geo = new THREE.SphereGeometry(15000, 48, 24);
  const horizon = new THREE.Color(sky.horizon), zenith = new THREE.Color(sky.zenith);
  const pos = geo.attributes.position, cols = new Float32Array(pos.count * 3), c = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const up = Math.max(0, pos.getY(i) / 15000);
    c.copy(horizon).lerp(zenith, Math.pow(up, sky.exponent)).multiplyScalar(sky.strength);
    cols.set([c.r, c.g, c.b], i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  const mat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, depthWrite: false, fog: false });
  const dome = new THREE.Mesh(geo, mat);
  dome.name = 'sky_dome';
  dome.renderOrder = -1;
  dome.frustumCulled = false;
  return dome;
}

function addSky(scene, sky) {
  const dome = skyDome(sky);
  scene.add(dome);
  return dome;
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

function cameraSetter(camera, controls, specs) {
  return (i) => {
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

async function main() {
  const config = await loadJSON('config.json');
  const base = config.data_base;
  const [layout, lighting, palette] = await Promise.all(
    ['layout.json', 'lighting.json', 'palette.json'].map((f) => loadJSON(base + f)));

  const renderer = makeRenderer(document.getElementById('app'));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 80000);
  renderer.toneMappingExposure = Math.pow(2, lighting.exposure ?? 0);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  addLights(scene, lighting);
  const sky = addSky(scene, lighting.sky);

  const loader = new GLTFLoader();
  for (const url of config.assets.initial) {
    const gltf = await loader.loadAsync(url);
    scene.add(gltf.scene);
  }
  const reflective = applySkyReflections(renderer, scene, lighting.sky, palette.water);
  document.getElementById('credit').textContent = (config.credits || []).join(' · ');
  document.getElementById('loader').remove();

  window.__setCamera = cameraSetter(camera, controls, layout.preview_cameras);
  window.__setCamera(0);

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  let frames = 0, frameMs = 0, last = performance.now();
  renderer.setAnimationLoop(() => {
    controls.update();
    sky.position.copy(camera.position);
    renderer.render(scene, camera);
    const now = performance.now();
    frames += 1; frameMs += now - last; last = now;
    const info = renderer.info;
    Object.assign(window.__metrics, {
      ready: true,
      load_ms: window.__metrics.load_ms ?? Math.round(now - t0),
      calls: info.render.calls,
      triangles: info.render.triangles,
      textures: info.memory.textures,
      geometries: info.memory.geometries,
      frames,
      avg_frame_ms: +(frameMs / frames).toFixed(2),
      water_env: reflective,
    });
  });
}

main().catch((err) => {
  console.error(err);
  window.__metrics = { ready: false, error: String(err) };
});
