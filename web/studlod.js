// Stud LOD (P2). Three bands, all from layout.stud_lod:
//   near  (zone within near_m of the camera): the instanced stud geometry is drawn;
//   mid   (near_m … mid_m): stud instancers are hidden and the brick shader draws stud relief on top
//         faces (a procedural normal tilt on each stud rim, from the brick-local stud grid, so nothing
//         is downloaded), faded out as studs shrink below a pixel;
//   far   (beyond mid_m): flat tops with a slight tone for the sub-pixel stud shading.
// Phones (low tier) never draw stud geometry: the relief stands in from 0.1 m on.
// Zones may arrive later (add(part), web/main.js loads them after the first frame). The switch runs per zone every frame
// from the camera's distance to that zone's brick bounds. All bricks share one material: size, stud count and the zone's
// switch are read from each mesh (userData.brick) just before it is drawn.
import * as THREE from 'three';
import { abs, float, fract, fwidth, length, mat3, materialColor, max, mix, normalGeometry, normalView, normalize, positionGeometry, positionView, referenceAttribute, smoothstep, step, transformNormalToView, uniform, varying, vec2, vec3 } from 'three/tsl';
import { absMaterial, absNormal, absSeam } from './abs.js';

// tbrick_* = see-through bricks (palette trans_* colours): same LOD, drawn blended without depth writes
const BODY = /^bricks_(z\d\d)_t?brick_(\d+)x(\d+)$/;
const STUD = /^bricks_(z\d\d)_t?brick_stud$/;
const TRANS = /_tbrick_/;
const FAR = /^bricksfar_(z\d\d)$/;     // light hull of a zone's set pieces (build/farlod.py), low quality tier only

const ofBrick = (value, pick) => uniform(value).onObjectUpdate(({ object }) => pick(object.userData.brick));

function reliefMaterial(base, spec, abs_, band) {
  const mat = absMaterial(base, abs_);
  if (mat.userData.relief) return mat;
  mat.userData.relief = true;
  const centre = ofBrick(new THREE.Vector3(), (b) => b.centre), half = ofBrick(new THREE.Vector3(), (b) => b.half);
  const count = ofBrick(new THREE.Vector2(), (b) => b.count), relief = ofBrick(0, (b) => b.zone.relief);
  const local = varying(positionGeometry.sub(centre));
  const uv = varying(positionGeometry.xz.sub(centre.xz).div(max(half.xz, vec2(1e-6))).mul(0.5).add(0.5).mul(count));
  const top = varying(step(0.5, normalGeometry.y));
  const turn = mat3(referenceAttribute('instanceMatrix', 'mat4'));
  const axis = (x, y, z) => varying(normalize(transformNormalToView(turn.mul(vec3(x, y, z)))));
  const axes = { x: axis(1, 0, 0), y: axis(0, 1, 0), z: axis(0, 0, 1) };

  const d = length(positionView), fw = fwidth(uv);
  const inBand = relief.mul(top).mul(smoothstep(band[0] * 0.75, band[0], d)).mul(float(1).sub(smoothstep(band[1] * 0.6, band[1], d)));
  const detail = float(1).sub(smoothstep(0.3, 0.75, max(fw.x, fw.y)));      // 1 while a stud spans a few pixels, 0 once it is sub-pixel
  mat.colorNode = materialColor.mul(mix(float(1), float(spec.far_tone), inBand.mul(float(1).sub(detail)))).mul(absSeam(abs_, local, half));

  const cell = fract(uv).sub(0.5), r = length(cell), edge = max(max(fw.x, fw.y), 0.05);
  const rim = float(1).sub(smoothstep(0, edge, abs(r.sub(spec.radius_frac))));
  const dir = cell.div(max(r, 1e-4)), k = rim.mul(spec.relief_tilt).mul(inBand).mul(detail);
  const studded = normalize(normalView.add(axes.x.mul(dir.x).add(axes.z.mul(dir.y)).mul(k)));
  mat.normalNode = absNormal(abs_, studded, local, half, axes);
  return mat;
}

function clearDraw(o) {
  o.material.transparent = true;
  o.material.depthWrite = false;
  o.userData.noShadow = true;   // web/shadow.js: glass throws no shadow
  o.renderOrder = 1;
}

export function setupStudLod(root, spec, abs_ = {}, low = false) {
  const near = low ? spec.low_near_m ?? -1 : spec.near_m, mid = spec.mid_m, hyst = spec.hysteresis ?? 0.1;
  const zones = new Map();   // zone id → { box, studs: [], relief }
  const zoneOf = (id) => {
    if (!zones.has(id)) zones.set(id, { box: new THREE.Box3(), studs: [], shells: [], hull: null, bodies: 0, on: true, dist: 0, relief: 0 });
    return zones.get(id);
  };
  function add(part) {
    const found = [];
    part.traverse((o) => { if (o.isInstancedMesh) found.push(o); });
    part.updateMatrixWorld(true);
    part.traverse((o) => {
      const f = o.isMesh && (FAR.exec(o.name) || FAR.exec(o.parent?.name || ''));
      if (f) { o.visible = false; o.userData.noShadow = true; zoneOf(f[1]).hull = o; }
    });
    for (const o of found) {
      const m = BODY.exec(o.name) || BODY.exec(o.parent?.name || '');
      const s = STUD.exec(o.name) || STUD.exec(o.parent?.name || '');
      if (!m && !s) continue;
      const z = zoneOf((m || s)[1]);
      o.computeBoundingBox();
      z.box.union(o.boundingBox.clone().applyMatrix4(o.matrixWorld));
      const glass = TRANS.test(o.name) || TRANS.test(o.parent?.name || '');
      const base = o.material.clone();
      base.name = `${s ? 'stud' : 'brick'}${glass ? ' glass' : ''} ${o.material.name}`;
      if (s) {
        o.material = absMaterial(base, abs_);
        if (glass) clearDraw(o);
        z.studs.push(o);
        continue;
      }
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      const b = o.geometry.boundingBox;
      o.userData.brick = { zone: z, centre: b.getCenter(new THREE.Vector3()), half: b.getSize(new THREE.Vector3()).multiplyScalar(0.5), count: new THREE.Vector2(+m[2], +m[3]) };   // long side along local x
      o.material = reliefMaterial(base, spec, abs_, [Math.max(near, 0.1), mid]);
      if (glass) clearDraw(o);
      z.shells.push(o);
      z.bodies += 1;
    }
  }
  add(root);
  const report = { near_m: near, mid_m: mid, zones: {}, stud_instances: 0, stud_instances_drawn: 0 };
  function update(camera) {
    const p = camera.position;
    let drawn = 0, total = 0;
    for (const [id, z] of zones) {
      z.dist = z.box.distanceToPoint(p);
      if (z.on && z.dist > near * (1 + hyst)) z.on = false;
      else if (!z.on && z.dist < near) z.on = true;
      z.relief = z.on ? 0 : 1;
      if (low && z.hull) {                                 // phones: the whole zone as one light mesh when far away
        const hull = z.dist > (spec.far_hull_m ?? 150);
        z.hull.visible = hull;
        for (const b of z.shells) b.visible = !hull;
      }
      let n = 0;
      for (const st of z.studs) { st.visible = z.on; n += st.count; }
      total += n; if (z.on) drawn += n;
      const band = z.on ? 'near' : (z.dist < mid ? 'mid' : 'far');
      report.zones[id] = { dist_m: +z.dist.toFixed(1), band, studs_drawn: z.on ? n : 0, bodies: z.bodies };
    }
    report.stud_instances = total;
    report.stud_instances_drawn = drawn;
    return report;
  }
  return { update, report, add, get zones() { return zones.size; } };
}
