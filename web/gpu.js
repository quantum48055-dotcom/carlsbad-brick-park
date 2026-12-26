// The renderer: three's WebGPURenderer on the WebGPU backend. Where the browser has no WebGPU, three runs the same
// shaders on WebGL 2; the badge on the page (backendInfo) always says which of the two is drawing, so the slower one
// can never pass as WebGPU. ?backend=webgl asks for it on purpose, to compare.
import * as THREE from 'three';

// Edge interpolation (loop 38). With multisampling a pixel on a triangle's edge can be shaded at its centre, which lies
// outside the triangle; on ground seen at a grazing angle the values extrapolated there run far off and print dark dots
// along beaches and rails. "centroid" varyings are taken inside the covered part. Before any material compiles.
function useCentroidVaryings() {
  const proto = THREE.NodeBuilder.prototype, base = proto.getVaryingFromNode;
  proto.getVaryingFromNode = function (node, name = null, type = node.getNodeType(this), kind = null, sampling = null) {
    if (kind === null && !/^(u|i|b)?(int|vec\d?)$|^bool$/.test(type.replace(/^vec\d$|^float$/, 'f'))) { kind = 'perspective'; sampling = 'centroid'; }
    return base.call(this, node, name, type, kind, sampling);
  };
}

export async function makeRenderer(container) {
  useCentroidVaryings();
  const forceWebGL = new URLSearchParams(location.search).get('backend') === 'webgl';
  const renderer = new THREE.WebGPURenderer({ antialias: false, alpha: false, reversedDepthBuffer: true, logarithmicDepthBuffer: forceWebGL || !navigator.gpu, forceWebGL, powerPreference: 'high-performance' });
  await renderer.init();
  renderer.onDeviceLost = (info) => {                       // a driver update or a sleeping laptop can take the card away
    const notice = document.getElementById('notice');
    notice.textContent = 'The graphics card stopped answering. Reload the page to go on.';
    notice.hidden = false;
    console.warn('graphics device lost', info?.message);
  };
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.NoToneMapping;              // the display transform sits at the end of every material (display.js)
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;  // so the finished pictures reach the screen as they are
  renderer.info.autoReset = false;
  container.appendChild(renderer.domElement);
  return renderer;
}

const VENDORS = { nvidia: 'NVIDIA', amd: 'AMD', intel: 'Intel', qualcomm: 'Qualcomm', apple: 'Apple', arm: 'Arm', google: 'Google software renderer', microsoft: 'Microsoft software renderer' };

// What draws the page: { webgpu, label, detail, software }.
export function backendInfo(renderer) {
  const webgpu = renderer.backend.isWebGPUBackend === true;
  if (webgpu) {
    const a = renderer.backend.device?.adapterInfo ?? {};
    const software = a.isFallbackAdapter === true || /swiftshader|basic render/i.test(`${a.architecture} ${a.description}`);
    const card = a.description || [VENDORS[a.vendor] ?? a.vendor, software ? '' : a.architecture].filter(Boolean).join(' ');
    return { webgpu, software, label: 'WebGPU', adapter: card,
      detail: software ? `WebGPU, drawn by the processor (${card || 'no graphics card in use'})` : `WebGPU on ${card || 'your graphics card'}${a.vendor === 'intel' ? '. A second, faster card in this PC? The README says how to use it' : ''}` };
  }
  const asked = new URLSearchParams(location.search).get('backend') === 'webgl';
  const why = asked ? 'asked for with ?backend=webgl'
    : !window.isSecureContext ? 'the page must be opened from http://localhost or https'
      : !navigator.gpu ? 'this browser has no WebGPU' : 'the browser offered no WebGPU graphics card';
  return { webgpu, software: false, label: 'WebGL 2, not WebGPU', adapter: '', detail: `WebGL 2 fallback: ${why}` };
}
