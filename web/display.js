// Display transform = Blender's (loop 15). scripts/gen_view_lut.py samples Blender's own view transform
// (lighting.view_transform and view_look) into a log2-shaped RGBA8 3D table; every material ends in it, so web frames and
// Cycles pictures share one display transform. It runs before multisampling is resolved, which keeps bright edges smooth.
import * as THREE from 'three';
import { Fn, agxToneMapping, clamp, context, exp2, log2, max, sRGBTransferOETF, texture3D, uniform, vec3, vec4 } from 'three/tsl';

export const exposure = uniform(1);

async function loadLut(spec) {
  if (!spec) return null;
  try {
    const res = await fetch(spec.file);
    if (!res.ok) throw new Error(res.status);
    const buf = await res.arrayBuffer(), n = spec.size;
    if (buf.byteLength !== n * n * n * 4) throw new Error('size mismatch');
    const tex = new THREE.Data3DTexture(new Uint8Array(buf), n, n, n);
    tex.format = THREE.RGBAFormat;
    tex.type = THREE.UnsignedByteType;
    tex.minFilter = tex.magFilter = THREE.LinearFilter;
    tex.wrapS = tex.wrapT = tex.wrapR = THREE.ClampToEdgeWrapping;
    tex.generateMipmaps = false;
    tex.needsUpdate = true;
    return tex;
  } catch (e) {
    console.warn('view table unavailable, using three AgX', e);
    return null;
  }
}

// Returns { context, lut }: set renderer.contextNode = context while the park itself is drawn.
export async function makeDisplay(spec) {
  const tex = await loadLut(spec);
  const n = spec?.size ?? 1;
  const toDisplay = Fn(([rgb]) => {
    const c = max(rgb.mul(exposure), vec3(0));
    if (!tex) return sRGBTransferOETF(agxToneMapping(c, 1));
    const u = clamp(log2(max(c, vec3(exp2(spec.log2_min)))).sub(spec.log2_min).div(spec.log2_span), 0, 1);
    return texture3D(tex, u.mul((n - 1) / n).add(0.5 / n)).level(0).rgb;   // display sRGB straight from Blender
  });
  return { lut: !!tex, context: context({ getOutput: (out) => vec4(toDisplay(out.rgb), out.a) }) };
}
