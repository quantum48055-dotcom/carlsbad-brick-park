// ABS plastic look for the bricks (P4, loop 26). Same numbers as the Cycles material (build/materials.py
// abs_plastic), all from palette.material:
//   clear coat     MeshPhysicalMaterial clearcoat / clearcoatRoughness (coat, coat_roughness) on base roughness;
//   bevel          the body shader bends the normal toward the edge bisector within bevel_m of each box edge
//                  (object space), faded out once the bevel is narrower than about a pixel (a one-pixel
//                  catch-light at mid range aliased into dashes, loop 26 pass 1);
//   seam shadow    side faces darken toward the top and bottom seams over seam_ao.distance_m by
//                  seam_ao.strength; below a pixel the band widens to one pixel at the averaged strength.
import * as THREE from 'three';

const cache = new Map();

export function absMaterial(base, m = {}) {
  const key = base.uuid;
  if (cache.has(key)) return cache.get(key);
  const mat = new THREE.MeshPhysicalMaterial({
    name: base.name,
    color: base.color.clone(),
    map: base.map ?? null,
    vertexColors: base.vertexColors,
    roughness: m.roughness ?? base.roughness ?? 0.2,
    metalness: 0,
    clearcoat: m.coat ?? 0,
    clearcoatRoughness: m.coat_roughness ?? 0.05,
    ior: 1.5,
    side: base.side,
    transparent: base.transparent,
    opacity: base.opacity,
  });
  cache.set(key, mat);
  return mat;
}

// GLSL for the body shader (studlod.js reliefMaterial adds it). Needs varyings vAbsLocal (object-space
// position minus the box centre), vAbsN (object-space normal) and the view-space local axes vStudTX/TY/TZ.
export function absUniforms(m = {}) {
  const ao = m.seam_ao ?? {};
  return {
    uAbsBevel: { value: m.bevel_m ?? 0 },
    uAbsTilt: { value: m.tilt ?? 0 },
    uAbsAo: { value: new THREE.Vector2(ao.distance_m ?? 0.05, ao.strength ?? 0) },
  };
}

export const ABS_VERT_DECL = `
varying vec3 vAbsLocal;
varying vec3 vAbsN;
varying vec3 vAbsLean;`;

export const ABS_VERT_BODY = `
vAbsLocal = position - uStudCentre;
vAbsN = normal;
vAbsLean = vec3(0.0);
#ifdef USE_INSTANCING
vAbsLean = fract(sin(vec3(dot(instanceMatrix[3].xyz, vec3(12.99, 78.23, 37.72)), dot(instanceMatrix[3].xyz, vec3(39.35, 11.14, 83.16)), dot(instanceMatrix[3].xyz, vec3(73.16, 52.24, 9.15)))) * 4758.545) * 2.0 - 1.0;
#endif`;

export const ABS_FRAG_DECL = `
uniform float uAbsBevel;
uniform vec2 uAbsAo;
uniform float uAbsTilt;
uniform vec3 uAbsHalf;
varying vec3 vAbsLocal;
varying vec3 vAbsN;
varying vec3 vAbsLean;
float absSeam() {   // 1 = open face, 1 - strength = in the seam; side faces only
  if (abs(vAbsN.y) > 0.5 || uAbsAo.y <= 0.0) return 1.0;
  float dy = uAbsHalf.y - abs(vAbsLocal.y);
  float px = fwidth(vAbsLocal.y);
  float w = max(uAbsAo.x, px);
  return 1.0 - uAbsAo.y * (uAbsAo.x / w) * (1.0 - smoothstep(0.0, w, dy));
}`;

export const ABS_FRAG_COLOR = `
diffuseColor.rgb *= absSeam();`;

export const ABS_FRAG_NORMAL = `
normal = normalize(normal + uAbsTilt * (vAbsLean.x * vStudTX + vAbsLean.y * vStudTY + vAbsLean.z * vStudTZ));   // every brick sits a hair differently
if (uAbsBevel > 0.0) {
  vec3 q = uAbsHalf - abs(vAbsLocal);                 // distance to each pair of faces
  vec3 s = sign(vAbsLocal);
  vec3 an = abs(vAbsN);
  float px = length(fwidth(vAbsLocal));
  float amp = 1.0 - smoothstep(0.7 * uAbsBevel, 2.0 * uAbsBevel, px);   // off once the bevel is sub-pixel
  vec3 t = clamp(1.0 - q / uAbsBevel, 0.0, 1.0) * amp * step(an, vec3(0.5));   // only the two in-face axes
  normal = normalize(normal + t.x * s.x * vStudTX + t.y * s.y * vStudTY + t.z * s.z * vStudTZ);
}`;
