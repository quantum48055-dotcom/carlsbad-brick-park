// Lawns as studded base plates (loop 43): the site ground gets rows of flat round studs and plate joints, drawn in
// the shader from the world position (nothing to download). Same numbers as the Cycles material (build/materials.py
// base_plate): palette.ground_studs. The relief fades out before a stud gets smaller than a few pixels.
import * as THREE from 'three';
import { addViewLut } from './tonemap.js';

// The plates' look on a material: relief, joints and tone on the ground itself (studs = false), or the same tones on the
// real studs that stand on it near the camera (web/lawnstuds.js).
export function lawnMaterial(mat, spec, ext, studs = false) {
  const u = {
    uLawn: { value: new THREE.Vector4(spec.pitch_m, spec.radius_m, spec.edge_m, spec.tilt) },
    uPlate: { value: new THREE.Vector4(spec.plate_m, spec.seam_m, spec.tone, spec.ring) },
    uStudTop: { value: spec.top ?? 0 },
    uLawnHalf: { value: new THREE.Vector2(ext.half_x, ext.half_y) },
  };
  mat.userData.lawn = true;
  mat.customProgramCacheKey = () => (studs ? 'lawnstud' : 'lawn');
  mat.onBeforeCompile = (shader) => {
    addViewLut(shader);
    Object.assign(shader.uniforms, u);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vLawn;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLawn = (modelMatrix * ' + (studs ? 'instanceMatrix * ' : '') + 'vec4(position, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vLawn;
uniform vec4 uLawn;
uniform vec4 uPlate;
uniform vec2 uLawnHalf;
uniform float uStudTop;
float lawnHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
vec2 lawnP = vec2(vLawn.x, -vLawn.z);                       // site metres: x east, y north
vec2 lawnGx = dFdx(lawnP), lawnGy = dFdy(lawnP);
float lawnPx = max(length(lawnGx), length(lawnGy));          // longest side of the pixel on the ground
float lawnPs = sqrt(max(abs(lawnGx.x * lawnGy.y - lawnGx.y * lawnGy.x), 1e-9));   // and its mean width
float lawnIn = step(abs(lawnP.x), uLawnHalf.x) * step(abs(lawnP.y), uLawnHalf.y) * smoothstep(0.0, 0.04, diffuseColor.g - diffuseColor.r);   // grass only, not sand
vec2 lawnCell = (fract(lawnP / uLawn.x) - 0.5) * uLawn.x;
float lawnR = length(lawnCell);
float lawnOn = lawnIn * (1.0 - smoothstep(0.2, 0.42, lawnPs / uLawn.x)) * (1.0 - smoothstep(0.55, 1.1, lawnPx / uLawn.x));
float lawnW = max(uLawn.z, min(lawnPs, 0.5 * uLawn.y));
float lawnRim = lawnOn * (1.0 - smoothstep(0.0, lawnW, abs(lawnR - uLawn.y)));
float lawnFoot = lawnOn * (1.0 - smoothstep(0.0, 1.5 * lawnW, abs(lawnR - uLawn.y - 0.5 * lawnW)));   // contact shade round the stud
float lawnTop = lawnOn * (1.0 - smoothstep(uLawn.y - lawnW, uLawn.y + lawnW, lawnR));
vec2 plateD = (0.5 - abs(fract(lawnP / uPlate.x) - 0.5)) * uPlate.x;
float plateW = max(uPlate.y, lawnPx);
float plateSeam = lawnIn * (uPlate.y / plateW) * (1.0 - smoothstep(0.0, plateW, min(plateD.x, plateD.y)));
float plateTone = lawnIn * uPlate.z * (lawnHash(floor(lawnP / uPlate.x)) * 2.0 - 1.0) * (1.0 - smoothstep(0.1, 0.5, lawnPx / uPlate.x));
diffuseColor.rgb *= (1.0 + plateTone) * (1.0 + uStudTop * lawnTop) ${studs ? '' : '* (1.0 - uPlate.w * lawnFoot) '}* (1.0 - 0.45 * plateSeam);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
if (${studs ? 'false' : 'lawnRim > 0.0'}) {
  vec2 d = lawnCell / max(lawnR, 1e-4);
  normal = normalize(normal + lawnRim * uLawn.w * (viewMatrix * vec4(d.x, 0.0, -d.y, 0.0)).xyz);
}`);
  };
  return mat;
}

export function studLawns(root, spec, ext) {
  if (!spec) return 0;
  let n = 0;
  root.traverse((o) => {
    if (!o.isMesh || !/^site_terrain/.test(o.name) || o.material.userData.lawn) return;
    n += 1;
    o.material = lawnMaterial(o.material.clone(), spec, ext);
  });
  return n;
}
