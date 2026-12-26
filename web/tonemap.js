// Viewer display transform = Blender's (loop 15). scripts/gen_view_lut.py samples Blender's own view
// transform (lighting.view_transform and view_look) into a log2-shaped RGBA8 3D LUT; this module turns it into
// three's CustomToneMapping, so web frames and Cycles previews share one display transform.
// One shared sampler3D uniform is added to every material's shader (built-in materials clone their
// uniforms per material, so the uniform is injected at compile time instead of through ShaderLib).
import * as THREE from 'three';

const lutUniform = { value: null };

// Called from every onBeforeCompile (Material.prototype default + materials with their own hook).
export function addViewLut(shader) {
  if (lutUniform.value) shader.uniforms.viewLut = lutUniform;
}

export async function useViewLut(renderer, spec) {
  if (!spec) return false;
  let buf;
  try {
    const res = await fetch(spec.file);
    if (!res.ok) throw new Error(res.status);
    buf = await res.arrayBuffer();
  } catch (e) {
    console.warn('view LUT unavailable, keeping three AgX', e);
    return false;
  }
  const n = spec.size;
  if (buf.byteLength !== n * n * n * 4) { console.warn('view LUT size mismatch'); return false; }
  const tex = new THREE.Data3DTexture(new Uint8Array(buf), n, n, n);
  tex.format = THREE.RGBAFormat;
  tex.type = THREE.UnsignedByteType;
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.wrapS = tex.wrapT = tex.wrapR = THREE.ClampToEdgeWrapping;
  tex.generateMipmaps = false;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  lutUniform.value = tex;
  const f = (x) => x.toFixed(6);
  THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
    'vec3 CustomToneMapping( vec3 color ) { return color; }',
    `uniform highp sampler3D viewLut;
vec3 CustomToneMapping( vec3 color ) {
	color = max( color * toneMappingExposure, vec3( 0.0 ) );
	vec3 u = clamp( ( log2( max( color, vec3( exp2( ${f(spec.log2_min)} ) ) ) ) - ${f(spec.log2_min)} ) / ${f(spec.log2_span)}, 0.0, 1.0 );
	u = u * ${f((n - 1) / n)} + ${f(0.5 / n)};
	vec3 d = texture( viewLut, u ).rgb;   // display sRGB from Blender
	return mix( d / 12.92, pow( ( d + 0.055 ) / 1.055, vec3( 2.4 ) ), step( 0.04045, d ) );   // back to linear; three re-encodes
}`);
  const prev = THREE.Material.prototype.onBeforeCompile;
  THREE.Material.prototype.onBeforeCompile = function (shader, r) { addViewLut(shader); prev.call(this, shader, r); };
  renderer.toneMapping = THREE.CustomToneMapping;
  return true;
}
