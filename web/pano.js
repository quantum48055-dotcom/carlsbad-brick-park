// 360-degree panoramas (P6): one Cycles equirectangular picture per zone (config.panos), shown on their own full-screen
// quad. The picture centre faces the zone's view target, so yaw 0 looks at the set piece. The pictures already carry
// Blender's display transform: they are drawn as they are, without the viewer's tone mapping.
import * as THREE from 'three';

const VERT = `
varying vec2 vNdc;
void main() { vNdc = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const FRAG = `
precision highp float;
uniform sampler2D uMap;
uniform vec2 uTan;      // half-width and half-height of the view at distance 1
uniform float uYaw;     // turn to the right, radians
uniform float uPitch;   // look up, radians
varying vec2 vNdc;
void main() {
  vec3 d = normalize(vec3(vNdc * uTan, -1.0));
  float cp = cos(uPitch), sp = sin(uPitch);
  d = vec3(d.x, d.y * cp - d.z * sp, d.y * sp + d.z * cp);
  float lon = atan(d.x, -d.z) + uYaw;
  gl_FragColor = vec4(texture2D(uMap, vec2(fract(0.5 + lon / 6.28318530718), 0.5 + asin(clamp(d.y, -1.0, 1.0)) / 3.14159265359)).rgb, 1.0);
}`;

export function setupPanos(renderer, urls = {}) {
  const uniforms = { uMap: { value: null }, uTan: { value: new THREE.Vector2(1, 1) }, uYaw: { value: 0 }, uPitch: { value: 0 } };
  const scene = new THREE.Scene();
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms, depthTest: false, depthWrite: false, toneMapped: false }));
  quad.frustumCulled = false;
  scene.add(quad);
  const flat = new THREE.Camera();
  const state = { active: false, zone: null, yaw: 0, pitch: 0, fov: 75, vYaw: 0, drag: null, dirty: true };
  const loader = new THREE.TextureLoader(), textures = new Map(), el = renderer.domElement;

  async function open(zone) {
    if (!urls[zone]) return false;
    if (!textures.has(zone)) {
      const tex = await loader.loadAsync(urls[zone]);
      tex.colorSpace = THREE.NoColorSpace;                 // display values in, display values out
      tex.generateMipmaps = false;
      tex.minFilter = tex.magFilter = THREE.LinearFilter;
      tex.wrapS = THREE.RepeatWrapping;
      textures.set(zone, tex);
      if (textures.size > 3) {                             // keep a few pictures in memory, drop the oldest
        const old = textures.keys().next().value;
        textures.get(old).dispose();
        textures.delete(old);
      }
    }
    uniforms.uMap.value = textures.get(zone);
    Object.assign(state, { active: true, zone, yaw: 0, pitch: 0, fov: 75, vYaw: 0, dirty: true });
    return true;
  }
  function close() { state.active = false; state.zone = null; state.drag = null; }

  el.addEventListener('pointerdown', (ev) => { if (state.active) { state.drag = { x: ev.clientX, y: ev.clientY }; state.vYaw = 0; } });
  window.addEventListener('pointerup', () => { state.drag = null; });
  window.addEventListener('pointermove', (ev) => {
    if (!state.active || !state.drag) return;
    const k = THREE.MathUtils.degToRad(state.fov) / window.innerHeight;
    state.vYaw = -(ev.clientX - state.drag.x) * k;
    state.yaw += state.vYaw;
    state.pitch = THREE.MathUtils.clamp(state.pitch + (ev.clientY - state.drag.y) * k, -1.45, 1.45);
    state.drag = { x: ev.clientX, y: ev.clientY };
    state.dirty = true;
  });
  el.addEventListener('wheel', (ev) => { if (state.active) { state.fov = THREE.MathUtils.clamp(state.fov + Math.sign(ev.deltaY) * 4, 30, 95); state.dirty = true; } }, { passive: true });

  // Draw when something changed (or the last push still turns the view); returns true when it drew.
  function render() {
    if (!state.drag && Math.abs(state.vYaw) > 1e-4) { state.yaw += state.vYaw; state.vYaw *= 0.93; state.dirty = true; }
    if (!state.dirty) return false;
    const t = Math.tan(THREE.MathUtils.degToRad(state.fov) / 2);
    uniforms.uTan.value.set(t * window.innerWidth / window.innerHeight, t);
    uniforms.uYaw.value = state.yaw;
    uniforms.uPitch.value = state.pitch;
    renderer.render(scene, flat);
    state.dirty = false;
    return true;
  }
  return { state, open, close, render, has: (zone) => !!urls[zone], count: Object.keys(urls).length, touch: () => { state.dirty = true; } };
}
