// Real studs on the lawn near the camera (loop 46; render/lawnstuds.py does the same for Cycles). One instanced mesh follows
// the eye: a stud on every cell of the lawn's stud grid within near_m, on grass only, none on paths, paving, snow or
// water. Studs get lower toward the edge of the patch, where the shader's relief (web/lawn.js) carries on alone.
import * as THREE from 'three';
import { lawnMaterial } from './lawn.js';

const COVER = /^(paths|path_|props_|mass|lagoon|ride_water|zone_edging|z\d\d_edging)/;
const CELL = 8;                                                // metres per lookup cell

// All triangles of some meshes, by plan cell: at(x, y) → the highest triangle hit { z, nx, ny, nz, r, g, b } or null.
function triangleLookup() {
  const cells = new Map();
  function add(mesh, limit = null) {
    const g = mesh.geometry, pos = g.getAttribute('position'), col = g.getAttribute('color'), index = g.index;
    const count = index ? index.count : pos.count, v = new THREE.Vector3(), p = new Float32Array(9), c = new Float32Array(9);
    mesh.updateWorldMatrix(true, false);
    for (let i = 0; i < count; i += 3) {
      for (let k = 0; k < 3; k++) {
        const q = index ? index.getX(i + k) : i + k;
        v.fromBufferAttribute(pos, q).applyMatrix4(mesh.matrixWorld);
        p[k * 3] = v.x; p[k * 3 + 1] = -v.z; p[k * 3 + 2] = v.y;   // site metres: x east, y north, z up
        if (col) { c[k * 3] = col.getX(q); c[k * 3 + 1] = col.getY(q); c[k * 3 + 2] = col.getZ(q); }
      }
      const x0 = Math.min(p[0], p[3], p[6]), x1 = Math.max(p[0], p[3], p[6]), y0 = Math.min(p[1], p[4], p[7]), y1 = Math.max(p[1], p[4], p[7]);
      const det = (p[4] - p[7]) * (p[0] - p[6]) + (p[6] - p[3]) * (p[1] - p[7]);
      if (Math.abs(det) < 1e-7 || (limit && limit(p))) continue;
      const tri = { p: p.slice(), c: col ? c.slice() : null, det };
      for (let a = Math.floor(x0 / CELL); a <= Math.floor(x1 / CELL); a++) {
        for (let b = Math.floor(y0 / CELL); b <= Math.floor(y1 / CELL); b++) {
          const key = a * 100003 + b;
          if (cells.has(key)) cells.get(key).push(tri); else cells.set(key, [tri]);
        }
      }
    }
  }
  function at(x, y, out) {
    const list = cells.get(Math.floor(x / CELL) * 100003 + Math.floor(y / CELL));
    let best = null, u = 0, v = 0, w = 0, top = -Infinity;
    if (list) {
      for (const t of list) {
        const p = t.p;
        const a = ((p[4] - p[7]) * (x - p[6]) + (p[6] - p[3]) * (y - p[7])) / t.det;
        const b = ((p[7] - p[1]) * (x - p[6]) + (p[0] - p[6]) * (y - p[7])) / t.det;
        const c = 1 - a - b;
        if (a < -1e-4 || b < -1e-4 || c < -1e-4) continue;
        const z = a * p[2] + b * p[5] + c * p[8];
        if (z > top) { top = z; best = t; u = a; v = b; w = c; }
      }
    }
    if (!best) return null;
    out.z = top;
    const p = best.p;
    out.gx = ((p[4] - p[7]) * (p[2] - p[8]) + (p[7] - p[1]) * (p[5] - p[8])) / best.det;   // slope dz/dx, dz/dy
    out.gy = ((p[6] - p[3]) * (p[2] - p[8]) + (p[0] - p[6]) * (p[5] - p[8])) / best.det;
    if (best.c) for (let k = 0; k < 3; k++) out.rgb[k] = u * best.c[k] + v * best.c[3 + k] + w * best.c[6 + k];
    return out;
  }
  return { add, at };
}

// A round stud of radius r and height 1 (scaled per instance): side, bevel and flat top.
function studGeometry(r, bevel, n = 10) {
  const pos = [], nor = [], idx = [];
  const rings = [[r, -0.4, 1, 0], [r, 1 - bevel, 1, 0], [r - 0.18 * 0.08, 1, 0.5, 0.87]];
  for (const [rad, y, nh, nv] of rings) for (let k = 0; k < n; k++) { const a = 2 * Math.PI * k / n; pos.push(rad * Math.cos(a), y, rad * Math.sin(a)); nor.push(nh * Math.cos(a), nv, nh * Math.sin(a)); }
  for (let q = 0; q < 2; q++) for (let k = 0; k < n; k++) { const a = q * n + k, b = q * n + (k + 1) % n; idx.push(a, a + n, b, b, a + n, b + n); }
  const top = pos.length / 3;
  for (let k = 0; k < n; k++) { pos.push(pos[(2 * n + k) * 3], 1, pos[(2 * n + k) * 3 + 2]); nor.push(0, 1, 0); }
  for (let k = 1; k < n - 1; k++) idx.push(top, top + k + 1, top + k);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setIndex(idx);
  return g;
}

export function setupLawnStuds(scene, spec, ext) {
  if (!spec?.near_m) return null;
  const ground = triangleLookup(), cover = triangleLookup();
  const p = spec.pitch_m, r = spec.radius_m, near = spec.near_m, max = Math.ceil(Math.PI * (near / p + 1) ** 2);
  let base = null;
  const add = (part) => part.traverse((o) => {
    if (o.isInstancedMesh) { if (/^bricks_.*_brick_/.test(o.name) || /^bricks_.*_brick_/.test(o.parent?.name || '')) footprints(o); return; }
    if (!o.isMesh) return;
    if (/^site_terrain/.test(o.name)) { ground.add(o); base = o; }
    else if (COVER.test(o.name)) cover.add(o, (t) => { const h = ground.at((t[0] + t[3] + t[6]) / 3, (t[1] + t[4] + t[7]) / 3, probe); return h && Math.min(t[2], t[5], t[8]) > h.z + 1.2; });   // cables and roofs hang above
  });
  // Studs under or cut by the bottom bricks of a building are left out.
  const taken = new Set(), box = new THREE.Box3(), mat = new THREE.Matrix4();
  function footprints(o) {
    o.geometry.computeBoundingBox();
    o.updateWorldMatrix(true, false);
    for (let k = 0; k < o.count; k++) {
      o.getMatrixAt(k, mat);
      box.copy(o.geometry.boundingBox).applyMatrix4(mat.premultiply(o.matrixWorld));
      const x0 = box.min.x - r, x1 = box.max.x + r, y0 = -box.max.z - r, y1 = -box.min.z + r;
      if (!ground.at((x0 + x1) / 2, (y0 + y1) / 2, probe) || box.min.y > probe.z + 0.6 || box.max.y < probe.z - 0.5) continue;
      for (let i = Math.ceil(x0 / p - 0.5); (i + 0.5) * p < x1; i++) for (let j = Math.ceil(y0 / p - 0.5); (j + 0.5) * p < y1; j++) taken.add(i * 100003 + j);
    }
  }
  const probe = { z: 0, gx: 0, gy: 0, rgb: [0, 0, 0] }, spot = { z: 0, gx: 0, gy: 0, rgb: [0, 0, 0] }, over = { z: 0, gx: 0, gy: 0, rgb: [0, 0, 0] };
  add(scene);
  if (!base) return null;
  const material = lawnMaterial(new THREE.MeshStandardMaterial({ roughness: base.material.roughness, metalness: 0 }), spec, ext, true);
  const mesh = new THREE.InstancedMesh(studGeometry(r, 0.18), material, max);
  mesh.name = 'lawn_studs';
  mesh.frustumCulled = false;
  mesh.receiveShadow = true;
  mesh.count = 0;
  mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
  scene.add(mesh);
  const last = new THREE.Vector3(Infinity, 0, 0), m = mesh.instanceMatrix.array, col = mesh.instanceColor.array;
  const ok = new Map();                                        // cell → [z, gx, gy, r, g, b] or null, kept while walking
  function cell(i, j) {
    const key = i * 100003 + j;
    if (ok.has(key)) return ok.get(key);
    const x = (i + 0.5) * p, y = (j + 0.5) * p;
    let v = null;
    if (!taken.has(key) && Math.abs(x) < ext.half_x && Math.abs(y) < ext.half_y && ground.at(x, y, spot) && spot.rgb[1] - spot.rgb[0] >= 0.03) {
      const free = [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]].every(([dx, dy]) => { const q = cover.at(x + dx, y + dy, over); return !q || q.z < spot.z - 0.02; });
      if (free) v = [spot.z, spot.gx, spot.gy, ...spot.rgb];
    }
    ok.set(key, v);
    return v;
  }
  function update(camera) {
    if (camera.position.distanceToSquared(last) < 1.5) return mesh.count;
    last.copy(camera.position);
    const ex = last.x, ey = -last.z;
    const here = ground.at(ex, ey, probe);
    let n = 0;
    if (here && last.y - here.z < near) {
      for (let i = Math.floor((ex - near) / p); i <= (ex + near) / p; i++) {
        for (let j = Math.floor((ey - near) / p); j <= (ey + near) / p; j++) {
          const x = (i + 0.5) * p, y = (j + 0.5) * p, d = Math.hypot(x - ex, y - ey) / near;
          if (d >= 1 || n >= max) continue;
          const c = cell(i, j);
          if (!c) continue;
          const t = THREE.MathUtils.clamp((d - 0.45) / 0.55, 0, 1), h = spec.height_m * (1 - t * t * (3 - 2 * t)) + 0.002, o = n * 16;
          m.set([1, c[1], 0, 0, 0, h, 0, 0, 0, -c[2], 1, 0, x, c[0], -y, 1], o);   // sheared to lie on the slope, upright sides
          col.set([c[3], c[4], c[5]], n * 3);
          n += 1;
        }
      }
    }
    if (ok.size > 60000) ok.clear();
    mesh.count = n;
    mesh.visible = n > 0;
    mesh.instanceMatrix.needsUpdate = true;
    mesh.instanceColor.needsUpdate = true;
    return n;
  }
  return { add: (part) => { add(part); ok.clear(); last.set(Infinity, 0, 0); }, update, mesh };
}
