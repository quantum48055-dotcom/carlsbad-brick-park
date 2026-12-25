// Progressive still frame (loop 38). While the view holds still the park is drawn again and again with a sub-pixel
// shift, and the average of the finished (tone-mapped) pictures is shown, so thin rails, posts and shorelines that fall
// between pixels settle into clean soft lines. Each step costs one ordinary frame; any movement starts over.
import * as THREE from 'three';

const VERT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const FRAG = 'precision highp float; uniform sampler2D uMap; uniform float uGain; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(uMap, vUv).rgb * uGain, 1.0); }';

// Low-discrepancy sub-pixel offsets in [-0.5, 0.5).
function halton(i, base) {
  let f = 1, r = 0;
  for (let k = i; k > 0; k = Math.floor(k / base)) { f /= base; r += f * (k % base); }
  return r - 0.5;
}

function pass(extra) {
  const mat = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, depthTest: false, depthWrite: false, toneMapped: false,
    uniforms: { uMap: { value: null }, uGain: { value: 1 } }, ...extra });
  const scene = new THREE.Scene(), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat);
  quad.frustumCulled = false;
  scene.add(quad);
  return { scene, u: mat.uniforms };
}

export function setupStill(renderer) {
  const flat = new THREE.Camera(), size = new THREE.Vector2(), old = new THREE.Color();
  const add = pass({ blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true });
  const show = pass({});
  const gl = renderer.getContext();
  let sum = null, shot = null, n = 0, fence = null, t0 = 0, ms = 0;

  function fit() {
    renderer.getDrawingBufferSize(size);
    if (sum && sum.width === size.x && sum.height === size.y) return;
    sum?.dispose(); shot?.dispose();
    sum = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    shot = new THREE.FramebufferTexture(size.x, size.y);
    shot.minFilter = shot.magFilter = THREE.NearestFilter;
  }

  // One more shifted picture into the average; the canvas then shows the average. Returns how many are in it.
  function step(scene, camera) {
    if (n === 0) fit();
    camera.setViewOffset(size.x, size.y, n ? halton(n, 2) : 0, n ? halton(n, 3) : 0, size.x, size.y);
    renderer.render(scene, camera);
    camera.clearViewOffset();
    renderer.copyFramebufferToTexture(shot);
    const auto = renderer.autoClear;
    renderer.autoClear = false;
    renderer.setRenderTarget(sum);
    if (n === 0) {
      renderer.getClearColor(old);
      const alpha = renderer.getClearAlpha();
      renderer.setClearColor(0x000000, 0);
      renderer.clear(true, false, false);
      renderer.setClearColor(old, alpha);
    }
    add.u.uMap.value = shot;
    renderer.render(add.scene, flat);
    renderer.setRenderTarget(null);
    n += 1;
    show.u.uMap.value = sum.texture;
    show.u.uGain.value = 1 / n;
    renderer.render(show.scene, flat);
    renderer.autoClear = auto;
    fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    t0 = performance.now();
    return n;
  }

  // False while the graphics card still works on the last picture, so slow machines never pile up a queue of them.
  function ready() {
    if (!fence) return true;
    const s = gl.clientWaitSync(fence, 0, 0);
    if (s !== gl.ALREADY_SIGNALED && s !== gl.CONDITION_SATISFIED) return false;
    gl.deleteSync(fence);
    fence = null;
    ms = performance.now() - t0;
    return true;
  }
  return { step, ready, reset: () => { n = 0; }, count: () => n, ms: () => ms };
}
