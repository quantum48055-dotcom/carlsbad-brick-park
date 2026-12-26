// Draws the park. Every picture goes into one multisampled target and from there to the screen, so the moving view and
// the still average share the same compiled pipelines.
// Still average (loop 38): while the view holds still the park is drawn again and again with a sub-pixel shift, and the
// average of the finished (display-mapped) pictures is shown, so thin rails, posts and shorelines that fall between pixels
// settle into clean soft lines. Each step costs one ordinary frame; any movement starts over.
import * as THREE from 'three';
import { screenUV, texture, uniform, vec4 } from 'three/tsl';

// Low-discrepancy sub-pixel offsets in [-0.5, 0.5).
function halton(i, base) {
  let f = 1, r = 0;
  for (let k = i; k > 0; k = Math.floor(k / base)) { f /= base; r += f * (k % base); }
  return r - 0.5;
}

function copyPass(extra) {
  const map = texture(new THREE.Texture()), gain = uniform(1);
  const mat = new THREE.NodeMaterial();
  mat.fragmentNode = vec4(map.sample(screenUV).level(0).rgb.mul(gain), 1);
  Object.assign(mat, { depthTest: false, depthWrite: false, ...extra });
  return { quad: new THREE.QuadMesh(mat), map, gain };
}

export function setupFrame(renderer, display) {
  const size = new THREE.Vector2(), plain = renderer.contextNode;
  const copy = copyPass({}), first = copyPass({}), show = copyPass({});
  const add = copyPass({ transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation });
  const shot = new THREE.RenderTarget(1, 1, { samples: 4, type: THREE.UnsignedByteType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  shot.depthTexture = new THREE.DepthTexture(1, 1, THREE.FloatType);
  shot.texture.name = 'park picture';
  const sum = new THREE.RenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  let n = 0, busy = null, t0 = 0, ms = 0;

  function fit() {
    renderer.getDrawingBufferSize(size);
    if (shot.width === size.x && shot.height === size.y) return;
    shot.setSize(size.x, size.y);
    sum.setSize(size.x, size.y);
    n = 0;
  }
  function park(scene, camera) {
    renderer.contextNode = display.context;
    renderer.setRenderTarget(shot);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    renderer.contextNode = plain;
  }
  function put(pass, map, target = null, gain = 1, clear = true) {
    pass.map.value = map;
    pass.gain.value = gain;
    renderer.autoClear = clear;
    renderer.setRenderTarget(target);
    pass.quad.render(renderer);
    renderer.setRenderTarget(null);
    renderer.autoClear = true;
  }

  // One ordinary frame.
  function draw(scene, camera) {
    fit();
    park(scene, camera);
    put(copy, shot.texture);
  }

  // One more shifted picture into the average; the canvas then shows the average. Returns how many are in it.
  function step(scene, camera) {
    fit();
    camera.setViewOffset(size.x, size.y, n ? halton(n, 2) : 0, n ? halton(n, 3) : 0, size.x, size.y);
    park(scene, camera);
    camera.clearViewOffset();
    if (n === 0) put(first, shot.texture, sum); else put(add, shot.texture, sum, 1, false);
    n += 1;
    put(show, sum.texture, null, 1 / n);
    watch();
    return n;
  }

  // Times the picture on the graphics card. ready() stays false until it is done, so slow machines never pile up a queue.
  function watch() {
    t0 = performance.now();
    const queue = renderer.backend.device?.queue, gl = queue ? null : renderer.getContext();
    if (queue) {
      const mine = {};
      busy = mine;
      queue.onSubmittedWorkDone().then(() => { if (busy === mine) { busy = null; ms = performance.now() - t0; } });
    } else if (gl?.fenceSync) {
      const fence = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      busy = { fence, gl };
    }
  }
  function ready() {
    if (busy?.fence) {
      const s = busy.gl.clientWaitSync(busy.fence, 0, 0);
      if (s === busy.gl.ALREADY_SIGNALED || s === busy.gl.CONDITION_SATISFIED) { busy.gl.deleteSync(busy.fence); busy = null; ms = performance.now() - t0; }
    }
    return !busy;
  }

  // Compile a freshly loaded part before it is shown, so it does not stop the picture when it appears.
  function compile(part, scene, camera) {
    fit();
    renderer.contextNode = display.context;
    renderer.setRenderTarget(shot);
    const done = renderer.compileAsync(part, camera, scene);
    renderer.setRenderTarget(null);
    renderer.contextNode = plain;
    return done;
  }
  return { draw, step, ready, watch, compile, reset: () => { n = 0; }, count: () => n, ms: () => ms };
}
