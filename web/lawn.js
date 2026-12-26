// Lawns as studded base plates (loop 43): the site ground gets rows of flat round studs and plate joints, drawn in
// the shader from the world position (nothing to download). Same numbers as the Cycles material (build/materials.py
// base_plate): palette.ground_studs. The relief fades out before a stud gets smaller than a few pixels.
import * as THREE from 'three';
import { Fn, abs, cameraViewMatrix, dFdx, dFdy, dot, float, floor, fract, instanceColor, length, materialColor, max, min, normalView, normalize, positionWorld, sin, smoothstep, sqrt, step, vec2, vec3, vertexColor } from 'three/tsl';

const fall = (a, b, x) => float(1).sub(smoothstep(a, b, x));
const plateHash = Fn(([p]) => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453)));

// The plates' look on a material: relief, joints and tone on the ground itself (studs = false), or the same tones on the
// real studs that stand on it near the camera (web/lawnstuds.js).
export function lawnMaterial(base, spec, ext, studs = false) {
  const mat = new THREE.MeshPhysicalNodeMaterial();
  mat.specularIntensity = spec.viewer_specular ?? 1;   // grass between studs hides part of the sky's reflection; matched to the Cycles pictures
  Object.assign(mat, { name: studs ? 'lawn studs' : 'lawn', roughness: base.roughness, metalness: base.metalness, vertexColors: base.vertexColors, side: base.side });
  mat.color.copy(base.color);
  mat.userData.lawn = true;
  const p = vec2(positionWorld.x, positionWorld.z.negate());                 // site metres: x east, y north
  const gx = dFdx(p), gy = dFdy(p);
  const px = max(length(gx), length(gy));                                    // longest side of the pixel on the ground
  const ps = sqrt(max(abs(gx.x.mul(gy.y).sub(gx.y.mul(gy.x))), 1e-9));       // and its mean width
  const tint = studs ? instanceColor : vertexColor().rgb;
  const inside = step(abs(p.x), ext.half_x).mul(step(abs(p.y), ext.half_y)).mul(smoothstep(0, 0.04, tint.g.sub(tint.r)));   // grass only, not sand
  const pitch = spec.pitch_m, radius = spec.radius_m;
  const cell = fract(p.div(pitch)).sub(0.5).mul(pitch), r = length(cell);
  const on = inside.mul(fall(0.2, 0.42, ps.div(pitch))).mul(fall(0.55, 1.1, px.div(pitch)));
  const w = max(float(spec.edge_m), min(ps, 0.5 * radius));
  const rim = on.mul(fall(0, w, abs(r.sub(radius))));
  const foot = on.mul(fall(0, w.mul(1.5), abs(r.sub(radius).sub(w.mul(0.5)))));   // contact shade round the stud
  const top = on.mul(fall(float(radius).sub(w), float(radius).add(w), r));
  const plate = spec.plate_m, d = float(0.5).sub(abs(fract(p.div(plate)).sub(0.5))).mul(plate);
  const pw = max(float(spec.seam_m), px);
  const seam = inside.mul(float(spec.seam_m).div(pw)).mul(fall(0, pw, min(d.x, d.y)));
  const tone = inside.mul(spec.tone).mul(plateHash(floor(p.div(plate))).mul(2).sub(1)).mul(fall(0.1, 0.5, px.div(plate)));
  let shade = tone.add(1).mul(top.mul(spec.top ?? 0).add(1)).mul(float(1).sub(seam.mul(0.45)));
  if (!studs) {
    shade = shade.mul(float(1).sub(foot.mul(spec.ring)));
    const dir = cell.div(max(r, 1e-4));
    mat.normalNode = normalize(normalView.add(cameraViewMatrix.transformDirection(vec3(dir.x, 0, dir.y.negate())).mul(rim).mul(spec.tilt)));
  }
  mat.colorNode = materialColor.mul(shade);
  return mat;
}

export function studLawns(root, spec, ext) {
  if (!spec) return 0;
  let n = 0;
  root.traverse((o) => {
    if (!o.isMesh || !/^site_terrain/.test(o.name) || o.material.userData.lawn) return;
    n += 1;
    o.material = lawnMaterial(o.material, spec, ext);
  });
  return n;
}
