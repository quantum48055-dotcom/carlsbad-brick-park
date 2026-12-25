// Guided tour + hotspot cards. Data-driven: splines.tour (route on the path network, from
// scripts/gen_tour.py) and zones.json (original zone names, themes, hotspots). Plain functions.
import * as THREE from 'three';

const blenderToThree = ([x, y, z]) => new THREE.Vector3(x, z, -y);
const DOWN = new THREE.Vector3(0, -1, 0);

export function pointInPoly(x, y, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [x1, y1] = poly[i], [x2, y2] = poly[j];
    if ((y1 > y) !== (y2 > y) && x < x1 + ((y - y1) * (x2 - x1)) / (y2 - y1)) inside = !inside;
  }
  return inside;
}

// Ground height (three.js Y) under Blender (x, y) against the given meshes; null when nothing is hit.
export function groundY(raycaster, meshes, x, y) {
  raycaster.set(new THREE.Vector3(x, 5000, -y), DOWN);
  const hit = raycaster.intersectObjects(meshes, false)[0];
  return hit ? hit.point.y : null;
}

// Polyline → samples every `step` m: [{x, y, s}] in Blender ground coords, s = distance along.
export function resampleRoute(points, closed, step) {
  const pts = points.map((p) => [p[0], p[1]]);
  if (closed) pts.push(pts[0]);
  const out = [];
  let s = 0;
  for (let k = 0; k < pts.length - 1; k++) {
    const [ax, ay] = pts[k], [bx, by] = pts[k + 1];
    const len = Math.hypot(bx - ax, by - ay);
    const n = Math.max(1, Math.ceil(len / step));
    for (let i = 0; i < n; i++) out.push({ x: ax + ((bx - ax) * i) / n, y: ay + ((by - ay) * i) / n, s: s + (len * i) / n });
    s += len;
  }
  const [lx, ly] = pts[pts.length - 1];
  out.push({ x: lx, y: ly, s });
  return out;
}

// Walk surface heights: the paths ribbon first (cheap, it is what the tour drives on), the whole
// ground as fallback. Short gaps are filled from neighbours.
export function buildTourSamples(raycaster, walkMeshes, groundMeshes, tour) {
  const cam = tour.camera || {};
  const samples = resampleRoute(tour.points, !!tour.closed, cam.sample_m ?? 2.0);
  for (const p of samples) p.gy = groundY(raycaster, walkMeshes, p.x, p.y) ?? groundY(raycaster, groundMeshes, p.x, p.y);
  let last = samples.find((p) => p.gy !== null)?.gy ?? 0;
  for (const p of samples) { if (p.gy === null) p.gy = last; last = p.gy; }
  return samples;
}

function sampleAt(samples, s) {
  const total = samples[samples.length - 1].s;
  const t = Math.min(Math.max(s, 0), total);
  let lo = 0, hi = samples.length - 1;
  while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (samples[mid].s <= t) lo = mid; else hi = mid; }
  const a = samples[lo], b = samples[hi];
  const f = b.s > a.s ? (t - a.s) / (b.s - a.s) : 0;
  return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, gy: a.gy + (b.gy - a.gy) * f };
}

export function zoneAt(zones, x, y) {
  return zones.find((z) => pointInPoly(x, y, z.boundary)) || null;
}

// Camera pose at distance s: eye height_m above the walk surface, looking look_ahead_m down the
// route and look_down_m below eye level.
export function tourPose(samples, cam, s) {
  const p = sampleAt(samples, s);
  const q = sampleAt(samples, s + (cam.look_ahead_m ?? 40));
  const h = cam.height_m ?? 10;
  return {
    position: new THREE.Vector3(p.x, p.gy + h, -p.y),
    target: new THREE.Vector3(q.x, q.gy + h - (cam.look_down_m ?? 5), -q.y),
    x: p.x, y: p.y,
  };
}

// Hotspot markers: numbered round badges (sprites, screen-size) on a thin pole above each zone hotspot.
function badgeTexture(label, color) {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const light = new THREE.Color(color).convertLinearToSRGB().getHSL({}).l > 0.62;
  g.beginPath(); g.arc(32, 32, 28, 0, Math.PI * 2);
  g.fillStyle = color; g.fill();
  g.lineWidth = 5; g.strokeStyle = light ? '#20242a' : '#ffffff'; g.stroke();
  g.fillStyle = light ? '#20242a' : '#ffffff'; g.font = 'bold 28px system-ui, sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(label, 32, 34);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function addHotspots(scene, raycaster, groundMeshes, zones, palette, opts = {}) {
  const group = new THREE.Group();
  group.name = 'hotspots';
  const lift = opts.lift_m ?? 9;
  const markers = [];
  zones.forEach((z, i) => {
    if (!z.hotspot) return;
    const [hx, hy] = z.hotspot;
    const gy = groundY(raycaster, groundMeshes, hx, hy) ?? 0;
    const accent = palette.colors[(z.palette_accents || []).find((c) => c !== 'white')] || '#3b6fb6';
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: badgeTexture(String(i + 1), accent), depthTest: false, depthWrite: false, sizeAttenuation: false }));
    sprite.scale.set(0.032, 0.032, 1);
    sprite.position.set(hx, gy + lift, -hy);
    sprite.userData.zone = z.id;
    sprite.renderOrder = 2;
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, lift, 6),
      new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8 }));
    pole.position.set(hx, gy + lift / 2, -hy);
    // no pole across the view when the camera stands beside the hotspot
    pole.onBeforeRender = (r, sc, camera) => { pole.material.opacity = 0.8 * THREE.MathUtils.smoothstep(Math.hypot(camera.position.x - hx, camera.position.z + hy), 12, 30); };
    group.add(sprite, pole);
    markers.push(sprite);
  });
  scene.add(group);
  return { group, markers };
}

export function showCard(el, zone, index, count) {
  if (!zone) { el.hidden = true; return ''; }
  el.querySelector('.card-live').hidden = true;                 // the speed readout belongs to Ride mode
  el.querySelector('.card-nav').hidden = false;
  el.querySelector('.card-pano').hidden = true;                 // main.js shows it where the zone has a panorama
  el.querySelector('.card-num').textContent = `Zone ${index + 1} of ${count}`;
  el.querySelector('.card-name').textContent = zone.name;
  el.querySelector('.card-theme').textContent = zone.theme;
  el.hidden = false;
  return zone.name;
}

// Lowest camera clearance over the route against the whole ground (eval check; every `stride` samples).
export function tourClearance(raycaster, groundMeshes, samples, cam, stride = 4) {
  let min = Infinity, worst = null, n = 0;
  for (let i = 0; i < samples.length; i += stride) {
    const pose = tourPose(samples, cam, samples[i].s);
    const gy = groundY(raycaster, groundMeshes, pose.x, pose.y);
    if (gy === null) continue;
    const c = pose.position.y - gy;
    n += 1;
    if (c < min) { min = c; worst = [+pose.x.toFixed(1), +pose.y.toFixed(1)]; }
  }
  return { min_clearance_m: +min.toFixed(2), worst_at: worst, checked: n };
}

export { blenderToThree };
