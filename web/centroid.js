// Edge interpolation (loop 38). With multisampling a pixel on a triangle's edge can be shaded at its centre, which lies
// outside the triangle; on ground seen at a grazing angle the colours, normals and shadow coordinates extrapolated there
// run far off and print dark dots along beaches and rails. "centroid" varyings are taken inside the covered part.
// Must run before any material compiles.
import * as THREE from 'three';

export function useCentroidVaryings() {
  const fix = (src) => src.replace(/^(\s*)(flat |centroid )?varying /gm, (m, space, q) => (q ? m : `${space}centroid varying `));
  for (const k of Object.keys(THREE.ShaderChunk)) THREE.ShaderChunk[k] = fix(THREE.ShaderChunk[k]);
  for (const lib of Object.values(THREE.ShaderLib)) {
    lib.vertexShader = fix(lib.vertexShader);
    lib.fragmentShader = fix(lib.fragmentShader);
  }
}
