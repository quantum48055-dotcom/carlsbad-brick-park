// ABS plastic look for the bricks (P4, loop 26). Same numbers as the Cycles material (build/materials.py
// abs_plastic), all from palette.material:
//   clear coat     clearcoat / clearcoatRoughness (coat, coat_roughness) on base roughness;
//   tilt           every brick sits a hair differently (one small random lean per brick);
//   bevel          the normal bends toward the edge bisector within bevel_m of each box edge (object space), faded out
//                  once the bevel is narrower than about a pixel (a one-pixel catch-light at mid range aliased into dashes);
//   seam shadow    side faces darken toward the top and bottom seams over seam_ao.distance_m by seam_ao.strength; below a
//                  pixel the band widens to one pixel at the averaged strength.
import * as THREE from 'three';
import { abs, clamp, float, fwidth, hash, instanceIndex, length, max, normalGeometry, normalize, sign, smoothstep, step, varying, vec3 } from 'three/tsl';

const cache = new Map();

export function absMaterial(base, m = {}) {
  const key = [base.name, base.color.getHexString(), base.vertexColors, base.side, base.transparent, base.opacity].join('|');   // each file brings its own copy
  if (cache.has(key) && !base.map) return cache.get(key);
  const mat = new THREE.MeshPhysicalNodeMaterial();
  Object.assign(mat, {
    name: base.name, map: base.map ?? null, vertexColors: base.vertexColors, roughness: m.roughness ?? base.roughness ?? 0.2, metalness: 0,
    clearcoat: m.coat ?? 0, clearcoatRoughness: m.coat_roughness ?? 0.05, ior: 1.5, side: base.side, transparent: base.transparent, opacity: base.opacity,
  });
  mat.color.copy(base.color);
  cache.set(key, mat);
  return mat;
}

// local = object-space position minus the box centre, half = half box size, axes = the brick's x, y, z in view space.
export function absSeam(m, local, half) {   // 1 = open face, 1 - strength = in the seam; side faces only
  const ao = m.seam_ao ?? {}, dist = ao.distance_m ?? 0.05, strength = ao.strength ?? 0;
  const dy = half.y.sub(abs(local.y)), w = max(float(dist), fwidth(local.y));
  const seam = float(1).sub(float(strength * dist).div(w).mul(float(1).sub(smoothstep(0, w, dy))));
  return abs(varying(normalGeometry).y).greaterThan(0.5).select(float(1), seam);
}

export function absNormal(m, n, local, half, axes) {
  const along = (v) => axes.x.mul(v.x).add(axes.y.mul(v.y)).add(axes.z.mul(v.z));
  const lean = varying(vec3(hash(instanceIndex), hash(instanceIndex.add(100003)), hash(instanceIndex.add(200003))).mul(2).sub(1));
  let out = normalize(n.add(along(lean).mul(m.tilt ?? 0)));
  const bevel = m.bevel_m ?? 0;
  if (bevel > 0) {
    const amp = float(1).sub(smoothstep(0.7 * bevel, 2.0 * bevel, length(fwidth(local))));   // off once the bevel is sub-pixel
    const t = clamp(float(1).sub(half.sub(abs(local)).div(bevel)), 0, 1).mul(amp).mul(step(abs(varying(normalGeometry)), vec3(0.5)));   // only the two in-face axes
    out = normalize(out.add(along(t.mul(sign(local)))));
  }
  return out;
}
