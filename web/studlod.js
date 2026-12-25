// Stud LOD (P2). Three bands, all from layout.stud_lod:
//   near  (zone within near_m of the camera): the instanced stud geometry is drawn;
//   mid   (near_m … mid_m): stud instancers are hidden and the brick shader draws stud relief on top
//         faces (a procedural normal tilt on each stud rim, from the brick-local stud grid, so nothing
//         is downloaded), faded out as studs shrink below a pixel;
//   far   (beyond mid_m): flat tops with a slight tone for the sub-pixel stud shading.
// Phones (low tier) never draw stud geometry: the relief stands in from 0.1 m on.
// Zones may arrive later (add(part), web/main.js loads them after the first frame). The switch runs per zone every frame from the camera's distance to that zone's brick bounds.
import * as THREE from 'three';
import { addViewLut } from './tonemap.js';
import { absMaterial, absUniforms, ABS_VERT_DECL, ABS_VERT_BODY, ABS_FRAG_DECL, ABS_FRAG_COLOR, ABS_FRAG_NORMAL } from './abs.js';

// tbrick_* = see-through bricks (palette trans_* colours): same LOD, drawn blended without depth writes
const BODY = /^bricks_(z\d\d)_t?brick_(\d+)x(\d+)$/;
const STUD = /^bricks_(z\d\d)_t?brick_stud$/;
const TRANS = /_tbrick_/;
const FAR = /^bricksfar_(z\d\d)$/;     // light hull of a zone's set pieces (build/farlod.py), low quality tier only

function reliefMaterial(base, mesh, a, b, spec, uniforms, abs) {
  const g = mesh.geometry;
  if (!g.boundingBox) g.computeBoundingBox();
  const centre = g.boundingBox.getCenter(new THREE.Vector3());
  const half = g.boundingBox.getSize(new THREE.Vector3()).multiplyScalar(0.5);
  const mat = absMaterial(base, abs).clone();
  const local = {
    ...absUniforms(abs),
    uAbsHalf: { value: half },
    uStudCentre: { value: centre },
    uStudHalf: { value: half },
    uStudCount: { value: new THREE.Vector2(a, b) },   // long side a along local x, b along local z
  };
  mat.onBeforeCompile = (shader) => {
    addViewLut(shader);
    Object.assign(shader.uniforms, local, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
uniform vec3 uStudCentre;
uniform vec3 uStudHalf;
uniform vec2 uStudCount;
varying vec2 vStudUV;
varying float vStudTop;
varying vec3 vStudTX;
varying vec3 vStudTY;
varying vec3 vStudTZ;${ABS_VERT_DECL}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
vStudUV = ((position.xz - uStudCentre.xz) / max(uStudHalf.xz, vec2(1e-6)) * 0.5 + 0.5) * uStudCount;
vStudTop = step(0.5, normal.y);
mat3 studM = mat3(1.0);
#ifdef USE_INSTANCING
studM = mat3(instanceMatrix);
#endif
vStudTX = normalize(normalMatrix * (studM * vec3(1.0, 0.0, 0.0)));
vStudTY = normalize(normalMatrix * (studM * vec3(0.0, 1.0, 0.0)));
vStudTZ = normalize(normalMatrix * (studM * vec3(0.0, 0.0, 1.0)));${ABS_VERT_BODY}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uStudRelief;
uniform vec2 uStudBand;
uniform float uStudRadius;
uniform float uStudTilt;
uniform float uStudTone;
varying vec2 vStudUV;
varying float vStudTop;
varying vec3 vStudTX;
varying vec3 vStudTY;
varying vec3 vStudTZ;${ABS_FRAG_DECL}
float studBand() {
  float d = length(vViewPosition);
  return uStudRelief * vStudTop * smoothstep(uStudBand.x * 0.75, uStudBand.x, d)
       * (1.0 - smoothstep(uStudBand.y * 0.6, uStudBand.y, d));
}
float studDetail() {   // 1 while a stud spans a few pixels, 0 once it is sub-pixel
  vec2 fw = fwidth(vStudUV);
  return 1.0 - smoothstep(0.3, 0.75, max(fw.x, fw.y));
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
diffuseColor.rgb *= mix(1.0, uStudTone, studBand() * (1.0 - studDetail()));${ABS_FRAG_COLOR}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec2 cell = fract(vStudUV) - 0.5;
  float r = length(cell);
  vec2 fw = fwidth(vStudUV);
  float edge = max(max(fw.x, fw.y), 0.05);
  float rim = 1.0 - smoothstep(0.0, edge, abs(r - uStudRadius));
  vec2 dir = cell / max(r, 1e-4);
  float k = uStudTilt * rim * studBand() * studDetail();
  normal = normalize(normal + k * (dir.x * vStudTX + dir.y * vStudTZ));
}${ABS_FRAG_NORMAL}`);
  };
  mat.customProgramCacheKey = () => 'stud-relief-abs-v2';
  return mat;
}

function clearDraw(o) {
  o.material.transparent = true;
  o.material.depthWrite = false;
  o.userData.noShadow = true;   // web/shadow.js: glass throws no shadow
  o.renderOrder = 1;
}

export function setupStudLod(root, spec, abs = {}, low = false) {
  const near = low ? spec.low_near_m ?? -1 : spec.near_m, mid = spec.mid_m, hyst = spec.hysteresis ?? 0.1;
  const zones = new Map();   // zone id → { box, studs: [], uniforms }
  const zoneOf = (id) => {
    if (!zones.has(id)) {
      zones.set(id, {
        box: new THREE.Box3(), studs: [], shells: [], hull: null, bodies: 0, on: true, dist: 0,
        uniforms: {
          uStudRelief: { value: 0 },
          uStudBand: { value: new THREE.Vector2(Math.max(near, 0.1), mid) },
          uStudRadius: { value: spec.radius_frac },
          uStudTilt: { value: spec.relief_tilt },
          uStudTone: { value: spec.far_tone },
        },
      });
    }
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
      let m = BODY.exec(o.name) || BODY.exec(o.parent?.name || '');
      const s = STUD.exec(o.name) || STUD.exec(o.parent?.name || '');
      if (!m && !s) continue;
      const z = zoneOf((m || s)[1]);
      o.computeBoundingBox();
      z.box.union(o.boundingBox.clone().applyMatrix4(o.matrixWorld));
      if (s) {
        o.material = absMaterial(o.material, abs);
        if (TRANS.test(o.name) || TRANS.test(o.parent?.name || '')) clearDraw(o);
        z.studs.push(o);
        continue;
      }
      o.material = reliefMaterial(o.material, o, +m[2], +m[3], spec, z.uniforms, abs);
      if (TRANS.test(o.name) || TRANS.test(o.parent?.name || '')) clearDraw(o);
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
      z.uniforms.uStudRelief.value = z.on ? 0 : 1;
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
