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
  const renderer = new THREE.WebGLRenderer({ antialias: true });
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
  scene.add(new THREE.HemisphereLight(0xbfdcff, 0x3a5a3a, 0.9));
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
  const [layout, lighting] = await Promise.all([loadJSON(base + 'layout.json'), loadJSON(base + 'lighting.json')]);

  const renderer = makeRenderer(document.getElementById('app'));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x9cc3e6);
  const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.5, 6000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  addLights(scene, lighting);

  const loader = new GLTFLoader();
  for (const url of config.assets.initial) {
    const gltf = await loader.loadAsync(url);
    scene.add(gltf.scene);
  }
  document.getElementById('credit').textContent = config.credits.join(' · ');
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
    });
  });
}

main().catch((err) => {
  console.error(err);
  window.__metrics = { ready: false, error: String(err) };
});
