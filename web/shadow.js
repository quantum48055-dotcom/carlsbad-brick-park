// Viewer sun shadow (loop 17). One directional shadow map from the lighting.json sun, scoped to what the
// camera looks at: the orthographic shadow box is centred on the view focus (orbit target, or the point
// ahead of the camera in tour/ride), its half-size follows the camera's distance to that focus (clamped to
// lighting.viewer_shadow.half_m), and its centre is snapped to whole shadow texels in light space so the
// shadow does not crawl while the view moves. The map is re-rendered only when the box changes (the viewer
// idles while the view holds still). Casters and receivers come from mesh names (lighting.viewer_shadow).
import * as THREE from 'three';
import { float, reference, renderGroup, texture, vec2 } from 'three/tsl';

function nameOf(o) { return `${o.name} ${o.parent?.name || ''}`; }

// Soft edge without noise: nine hardware comparisons, one texel apart, each already blended between four texels.
function softFilter({ depthTexture, shadowCoord, shadow }) {
  const texel = vec2(1).div(reference('mapSize', 'vec2', shadow).setGroup(renderGroup));
  let sum = float(0);
  for (const y of [-1, 0, 1]) for (const x of [-1, 0, 1]) sum = sum.add(texture(depthTexture, shadowCoord.xy.add(vec2(x, y).mul(texel))).compare(shadowCoord.z));
  return sum.div(9);
}

export function setupSunShadow(renderer, scene, sun, cfg) {
  if (!sun || !cfg || cfg.enabled === false) return null;
  const cast = new RegExp(cfg.cast || '^(bricks_|coaster_|mass_|park_boundary_wall|site_footprint_hedge)', 'i');
  const skip = new RegExp(cfg.no_receive || '(water|ocean|far_terrain|sky_dome)', 'i');
  let casters = 0, receivers = 0;
  const size = cfg.map_size ?? 2048;
  const state = { half: 0, centre: new THREE.Vector3(Infinity, 0, 0), updates: 0, map_size: size };
  function add(part) {                                      // zones that load later call this again
    part.traverse((o) => {
      if (!o.isMesh) return;
      const n = nameOf(o);
      if (cast.test(n) && !o.userData.noShadow) { o.castShadow = true; casters += 1; }
      if (!skip.test(n)) { o.receiveShadow = true; receivers += 1; }
    });
    state.half = 0;                                        // redraw the map with the new casters
  }
  add(scene);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  sun.shadow.autoUpdate = false;
  sun.shadow.filterNode = softFilter;
  sun.castShadow = true;
  sun.shadow.mapSize.set(size, size);
  sun.shadow.bias = cfg.bias ?? -0.0004;
  scene.add(sun.target);

  const dir = new THREE.Vector3(), right = new THREE.Vector3(), up = new THREE.Vector3(), up0 = new THREE.Vector3();
  const [hMin, hMax] = cfg.half_m ?? [24, 700];
  const scale = cfg.half_per_distance ?? 0.6;
  const focus = new THREE.Vector3(), c = new THREE.Vector3(), fwd = new THREE.Vector3();

  // Light-space basis from a direction towards the sun (the shadow camera looks along -dir): right and up, for texel snapping.
  function setSun(towards) {
    dir.copy(towards).normalize();
    if (Math.abs(dir.y) > 0.99) up0.set(0, 0, 1); else up0.set(0, 1, 0);
    right.crossVectors(up0, dir).normalize();
    up.crossVectors(dir, right).normalize();
    state.half = 0;                                        // the next update rebuilds the map
  }
  setSun(sun.position);

  // focusPoint: the orbit target, or (null) a point ahead of the camera at a distance tied to its height.
  function update(camera, focusPoint) {
    if (focusPoint) focus.copy(focusPoint);
    else {
      camera.getWorldDirection(fwd);
      focus.copy(camera.position).addScaledVector(fwd, Math.max(20, Math.min(120, camera.position.y * 2)));
    }
    const dist = camera.position.distanceTo(focus);
    // round the half-size up to a power-of-1.25 step so small zooms keep the same box (no re-render)
    const raw = THREE.MathUtils.clamp(dist * scale, hMin, hMax);
    const half = Math.min(hMax, hMin * Math.pow(1.25, Math.ceil(Math.log(raw / hMin) / Math.log(1.25))));
    const texel = (2 * half) / size;
    const r = Math.round(focus.dot(right) / texel) * texel;
    const u = Math.round(focus.dot(up) / texel) * texel;
    const d = focus.dot(dir);
    c.copy(right).multiplyScalar(r).addScaledVector(up, u).addScaledVector(dir, d);
    if (half === state.half && c.distanceToSquared(state.centre) < 1e-8) return false;
    state.half = half;
    state.centre.copy(c);
    const reach = half * 2 + (cfg.extra_depth_m ?? 300);    // tall forms and hills in front of the box
    const cam = sun.shadow.camera;
    cam.left = -half; cam.right = half; cam.top = half; cam.bottom = -half;
    cam.near = 1; cam.far = reach * 2;
    cam.updateProjectionMatrix();
    sun.target.position.copy(c);
    sun.position.copy(c).addScaledVector(dir, reach);
    sun.target.updateMatrixWorld();
    sun.updateMatrixWorld();
    sun.shadow.normalBias = texel * (cfg.normal_bias_texels ?? 1.5);
    sun.shadow.needsUpdate = true;
    state.updates += 1;
    return true;
  }
  return {
    update,
    redraw: () => { sun.shadow.needsUpdate = true; state.updates += 1; },      // the rides moved
    setSun,
    add,
    info: () => ({ enabled: true, map_size: size, half_m: +state.half.toFixed(1), texel_m: +((2 * state.half) / size).toFixed(3),
      centre: [+state.centre.x.toFixed(1), +(-state.centre.z).toFixed(1), +state.centre.y.toFixed(1)],
      updates: state.updates, casters, receivers }),
  };
}
