// 360-degree panoramas (P6): one Cycles equirectangular picture per zone (config.panos), shown on their own full-screen
// quad. The picture centre faces the zone's view target, so yaw 0 looks at the set piece. The pictures already carry
// Blender's display transform: they are drawn as they are, without the viewer's tone mapping.
import * as THREE from 'three';
import { Fn, asin, atan, clamp, cos, float, fract, normalize, screenUV, sin, texture, uniform, vec2, vec3, vec4 } from 'three/tsl';

export function setupPanos(renderer, urls = {}) {
  const map = texture(new THREE.Texture()), span = uniform(new THREE.Vector2(1, 1));   // span = half-width and half-height of the view at distance 1
  const yaw = uniform(0), pitch = uniform(0);                                          // turn to the right and look up, radians
  const material = new THREE.NodeMaterial();
  Object.assign(material, { depthTest: false, depthWrite: false });
  material.fragmentNode = Fn(() => {
    const ndc = vec2(screenUV.x.mul(2).sub(1), float(1).sub(screenUV.y.mul(2)));
    const e = normalize(vec3(ndc.mul(span), -1)), cp = cos(pitch), sp = sin(pitch);
    const d = vec3(e.x, e.y.mul(cp).sub(e.z.mul(sp)), e.y.mul(sp).add(e.z.mul(cp)));
    const lon = atan(d.x, d.z.negate()).add(yaw);
    return vec4(map.sample(vec2(fract(lon.div(Math.PI * 2).add(0.5)), asin(clamp(d.y, -1, 1)).div(Math.PI).add(0.5))).level(0).rgb, 1);
  })();
  const quad = new THREE.QuadMesh(material);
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
    map.value = textures.get(zone);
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
    span.value.set(t * window.innerWidth / window.innerHeight, t);
    yaw.value = state.yaw;
    pitch.value = state.pitch;
    quad.render(renderer);
    state.dirty = false;
    return true;
  }
  return { state, open, close, render, has: (zone) => !!urls[zone], count: Object.keys(urls).length, touch: () => { state.dirty = true; } };
}
