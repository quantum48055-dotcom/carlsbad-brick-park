// Planting LOD (loop 35). The build places every plant twice: scatter_<species> (all bricks and studs) and
// scatter_<species>_lo (merged outer faces). Here each species' instances are split by distance to the camera:
// plants within near_m use the full mesh, the rest the light one, so the whole park costs two draw calls per
// species. The split is redone only after the camera has moved a few metres.
import * as THREE from 'three';

const NAME = /^scatterset_.*_scatter_([a-z_]+?)(_lo)?$/;   // scatterset_<root>_scatter_<species>[_lo]

export function setupScatterLod(spec = {}, low = false) {
  const near = low ? spec.low_scatter_near_m ?? 24 : spec.scatter_near_m ?? 60, redo = spec.scatter_redo_m ?? 4;
  const last = new THREE.Vector3(Infinity, 0, 0);
  const list = [];
  const report = { near_m: near, species: 0, plants: 0, near: 0 };
  function add(root) {                                      // planting.glb arrives after the first frame
    const sets = new Map();
    root.traverse((o) => {
      if (!o.isInstancedMesh) return;
      const m = NAME.exec(o.name) || NAME.exec(o.parent?.name || '');
      if (!m) return;
      const s = sets.get(m[1]) ?? {};
      s[m[2] ? 'lo' : 'hi'] = o;
      sets.set(m[1], s);
    });
    for (const [name, s] of sets) {
      if (!s.hi || !s.lo) continue;
      const m = s.hi.material;                         // leaves: no mirror-like sky on every step of the crown
      m.roughness = Math.max(m.roughness, 0.5);
      if (m.clearcoat) m.clearcoat = 0;
      s.hi.updateWorldMatrix(true, false);
      const n = s.hi.count, mats = s.hi.instanceMatrix.array.slice(), matsLo = s.lo.instanceMatrix.array.slice();
      const cols = s.hi.instanceColor ? s.hi.instanceColor.array.slice() : null;
      const pos = new Float32Array(n * 3), v = new THREE.Vector3();
      for (let i = 0; i < n; i++) {
        v.set(mats[i * 16 + 12], mats[i * 16 + 13], mats[i * 16 + 14]).applyMatrix4(s.hi.matrixWorld);
        pos.set([v.x, v.y, v.z], i * 3);
      }
      for (const o of [s.hi, s.lo]) {
        o.computeBoundingSphere(); o.frustumCulled = false;
        o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.instanceColor?.setUsage(THREE.DynamicDrawUsage);
      }
      list.push({ name, ...s, n, mats, matsLo, cols, pos });
      report.plants += n;
    }
    report.species = list.length;
    last.set(Infinity, 0, 0);
  }
  function put(mesh, k, src, cols, i, grow = 1) {
    const out = mesh.instanceMatrix.array;
    out.set(src.subarray(i * 16, i * 16 + 16), k * 16);
    if (grow !== 1) for (let j = 0; j < 11; j++) out[k * 16 + j] *= grow;
    if (cols && mesh.instanceColor) mesh.instanceColor.array.set(cols.subarray(i * 3, i * 3 + 3), k * 3);
  }
  function update(camera) {
    if (camera.position.distanceToSquared(last) < redo * redo) return report;
    last.copy(camera.position);
    report.near = 0;
    for (const s of list) {
      let a = 0, b = 0;
      for (let i = 0; i < s.n; i++) {
        const d = Math.hypot(s.pos[i * 3] - last.x, s.pos[i * 3 + 1] - last.y, s.pos[i * 3 + 2] - last.z);
        const thin = low && d > (spec.low_thin_m ?? 150);
        if (thin && i % 3) continue;                                           // phones: every third plant in the distance,
        if (d < near) put(s.hi, a++, s.mats, s.cols, i);
        else put(s.lo, b++, s.matsLo, s.cols, i, thin ? spec.low_thin_grow ?? 1.45 : 1);   // a little larger, so tree belts stay belts
      }
      s.hi.count = a; s.lo.count = b;
      s.hi.visible = a > 0; s.lo.visible = b > 0;
      for (const o of [s.hi, s.lo]) { o.instanceMatrix.needsUpdate = true; if (o.instanceColor) o.instanceColor.needsUpdate = true; }
      report.near += a;
    }
    return report;
  }
  return { update, report, add };
}
