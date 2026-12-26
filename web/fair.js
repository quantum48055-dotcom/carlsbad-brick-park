// The moving rides in the viewer. data/rides.json says how every part moves, data/ride_tracks.json (written by the build)
// where the rides stand and how the tracks run; web/ridemotion.js turns both into places at any second, the same as in the
// Blender films. Each brick model is one instanced mesh with two shapes: every brick near the camera, plain outer faces
// farther away. Only the copies the camera can see are drawn.
import * as THREE from 'three';
import { attribute, mix, vec3 } from 'three/tsl';
import { absMaterial } from './abs.js';
import { allCopies, seatPose, stillSecond } from './ridemotion.js';

export function setupFair(scene, data, built, coasters, palette, opts = {}) {
  const group = new THREE.Group();
  group.name = 'fair';
  scene.add(group);
  const copies = allCopies(data, built);
  const colour = (key) => new THREE.Color(palette.colors[key] ?? '#ffffff');
  const sets = new Map();                                   // form -> { copies, hi, lo, radius, centre }
  for (const c of copies) {
    if (!sets.has(c.form)) sets.set(c.form, { copies: [] });
    sets.get(c.form).copies.push(c);
  }
  const state = { time: data.still_s, running: opts.running !== false, frozen: null, moving: 0, near: 0, far: 0, riding: null, dirty: true };

  // ---------- models (rides.glb arrives after the first picture) ----------
  function add(root) {
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      const m = o.isMesh && /^ridepart_(.+?)(_lo)?$/.exec(o.name);
      const set = m && sets.get(m[1]);
      if (!set) return;
      const geometry = o.geometry.clone().applyMatrix4(o.matrixWorld);
      const mark = geometry.getAttribute('_tint'), n = set.copies.length;
      const flag = new Float32Array(geometry.getAttribute('position').count);
      if (mark) for (let i = 0; i < flag.length; i++) flag[i] = mark.getX(i) > 0.5 ? 1 : 0;
      geometry.deleteAttribute('_tint');
      geometry.setAttribute('tint', new THREE.BufferAttribute(flag, 1));
      const paint = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage);
      geometry.setAttribute('paint', paint);
      const mat = absMaterial(o.material, m[2] ? { roughness: 0.35 } : palette.material);
      mat.colorNode = mix(vec3(1), attribute('paint', 'vec3'), attribute('tint', 'float'));      // on top of the bricks' own colours: only those marked "tint" take the copy's paint
      const mesh = new THREE.InstancedMesh(geometry, mat, n);
      mesh.name = o.name.replace('ridepart_', 'ridecopies_');
      mesh.frustumCulled = false;
      mesh.castShadow = opts.shadows !== false;
      mesh.receiveShadow = true;
      mesh.count = 0;
      mesh.visible = false;
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      group.add(mesh);
      set[m[2] ? 'lo' : 'hi'] = mesh;
      if (!m[2]) { geometry.computeBoundingSphere(); set.centre = geometry.boundingSphere.center; set.radius = geometry.boundingSphere.radius; }
    });
    root.removeFromParent();
    state.dirty = true;
  }

  // ---------- every picture ----------
  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), ball = new THREE.Sphere(), at = new THREE.Vector3(), tints = new Map();
  const timeOf = (c) => state.frozen === 'still' ? stillSecond(data, c.ride) : state.frozen ?? state.time;
  const nearM = opts.near_m ?? 60;

  const running = () => state.running && state.frozen === null;
  const advance = (dt) => { if (running()) state.time += dt; };
  // Places the copies for this camera. Returns true when something in view stands elsewhere than before.
  function update(camera) {
    const run = running();
    if (!run && !state.dirty && !update.moved(camera)) return false;
    frustum.setFromProjectionMatrix(pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse), camera.coordinateSystem, camera.reversedDepth);
    state.moving = state.near = state.far = 0;
    const tiny = (opts.tiny_px ?? 1.6) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / window.innerHeight * 2;   // radius in pixels below which a part is not drawn
    for (const set of sets.values()) {
      if (!set.hi || !set.lo) continue;
      const count = { hi: 0, lo: 0 };
      for (const c of set.copies) {
        const m = c.pose(timeOf(c)), v = set.centre;
        // site axes (x east, y north, z up) -> three axes (x east, y up, -z north), for a model already in three axes
        const e = [m[0], m[8], -m[4], 0, m[2], m[10], -m[6], 0, -m[1], -m[9], m[5], 0, m[3], m[11], -m[7], 1];
        at.set(e[0] * v.x + e[4] * v.y + e[8] * v.z + e[12], e[1] * v.x + e[5] * v.y + e[9] * v.z + e[13], e[2] * v.x + e[6] * v.y + e[10] * v.z + e[14]);
        ball.set(at, set.radius + 12);                      // some room outside the picture, so shadows do not pop
        const d = at.distanceTo(camera.position);
        if (d * tiny > set.radius || !frustum.intersectsSphere(ball)) continue;
        const which = d - set.radius < nearM ? 'hi' : 'lo', mesh = set[which], k = count[which]++;
        mesh.instanceMatrix.array.set(e, k * 16);
        if (!tints.has(c.tint)) tints.set(c.tint, colour(c.tint).toArray());
        mesh.geometry.getAttribute('paint').array.set(tints.get(c.tint), k * 3);
      }
      for (const which of ['hi', 'lo']) {
        const mesh = set[which];
        mesh.count = count[which];
        mesh.visible = count[which] > 0;
        if (!mesh.visible) continue;
        mesh.instanceMatrix.needsUpdate = true;
        mesh.geometry.getAttribute('paint').needsUpdate = true;
      }
      state.near += count.hi; state.far += count.lo;
    }
    state.moving = run ? state.near + state.far : 0;
    const changed = state.moving > 0 || state.dirty;
    state.dirty = false;
    return changed;
  }
  const seen = new THREE.Matrix4();
  update.moved = (camera) => {
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (pv.equals(seen)) return false;
    seen.copy(pv);
    return true;
  };

  // ---------- riding along ----------
  const list = [
    ...coasters.map((c) => ({ id: c.id, name: c.name, zone: c.zone, group: 'Coasters', what: 'Coaster' })),
    ...data.tracks.filter((q) => q.kind === 'coaster').map((q) => ({ ...pickInfo(q), group: 'Coasters' })),
    ...data.rides.map((q) => ({ ...pickInfo(q), group: 'Rides' })),
    ...data.tracks.filter((q) => q.kind !== 'coaster').map((q) => ({ ...pickInfo(q), group: 'Trains and boats' })),
  ].map((r) => {
    const track = built.tracks[r.id], ride = data.rides.find((q) => q.id === r.id);
    const lap = track ? track.t[track.t.length - 1] : Math.max(...Object.values(ride.signals).map((s) => Math.abs(s.cycle ?? s.period)));
    return { ...r, track, lap, length: track ? track.ds * (track.t.length - 1) : 0, camera: data.cameras.find((c) => c.name === r.id)?.id ?? null };
  });
  function pickInfo(q) { return { id: q.id, name: q.name, zone: q.zone, what: q.what }; }

  const pose = { position: new THREE.Vector3(), forward: new THREE.Vector3(), up: new THREE.Vector3(), kmh: 0, height: 0 };
  const three = (v, out) => out.set(v[0], v[2], -v[1]);
  // Eye, view and up of the rider at the present second.
  function seat(r) {
    const t = state.frozen === 'still' ? stillSecond(data, r.id) : state.frozen ?? state.time;
    const p = seatPose(data, built, r.id, t), q = seatPose(data, built, r.id, t + 0.05);
    three(p.eye, pose.position); three(p.fwd, pose.forward); three(p.up, pose.up);
    pose.kmh = Math.hypot(q.eye[0] - p.eye[0], q.eye[1] - p.eye[1], q.eye[2] - p.eye[2]) / 0.05 * 3.6;
    pose.height = built.places[r.id] ? p.eye[2] - built.places[r.id][2] : 0;
    return pose;
  }

  // The second at which the first car is a given part of the way round (tests).
  function secondAt(r, share) {
    if (!r.track) return r.lap * share;
    const i = Math.min(r.track.t.length - 1, Math.max(0, Math.round(share * (r.track.t.length - 1))));
    return r.track.t[i];
  }

  // Lowest eye height over the ground, speeds and the strongest pull on every track (tests).
  function checks(groundAt) {
    return list.map((r) => {
      const n = 60, eyes = [];
      for (let i = 0; i < n; i++) {
        const p = seatPose(data, built, r.id, r.lap * i / n), g = groundAt(p.eye[0], p.eye[1]);
        if (g !== null) eyes.push(p.eye[2] - g);
      }
      const v = r.track ? r.track.t.slice(1).map((t, i) => r.track.ds / (t - r.track.t[i])) : [0];
      return { id: r.id, min_clearance_m: +Math.min(...eyes).toFixed(2), max_height_m: +Math.max(...eyes).toFixed(2), min_speed_mps: +Math.min(...v).toFixed(2),
        max_speed_mps: +Math.max(...v).toFixed(2), length_m: Math.round(r.length), lap_s: +r.lap.toFixed(1) };
    });
  }

  return {
    group, list, state, add, advance, update, seat, secondAt, checks, copies: copies.length, forms: sets.size,
    touch: () => { state.dirty = true; },
    info: () => ({ copies: copies.length, forms: sets.size, ready: [...sets.values()].filter((s) => s.hi && s.lo).length, near: state.near, far: state.far, running: state.running, second: +state.time.toFixed(2) }),
  };
}
