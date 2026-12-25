// Coaster ride mode. Data-driven: splines.coasters (scripts/gen_coasters.py; rail height above
// ground per sample). The camera rides a closed Catmull-Rom curve 1.7 m above the rail. Speed comes
// from energy conservation with a friction loss: chain lift at constant speed from the station to
// the highest point, then v = sqrt(v_lift^2 + 2 g (h_peak - h) - 2 mu g d), with a booster/brake
// floor. Plain functions.
import * as THREE from 'three';
import { groundY } from './tour.js';

const G = 9.81;

export function rideTracks(raycaster, groundMeshes, coasters, opts = {}) {
  const eye = opts.eye_m ?? 1.7;
  const built = opts.railZ || {};          // data/ride_rails.json: the z the build swept the rails at
  return coasters.map((c) => {
    const pts = c.points.map(([x, y, h], i) => {
      const z = built[c.id]?.[i];
      const gy = z === undefined ? (groundY(raycaster, groundMeshes, x, y) ?? 0) : z - h;
      return { x, y, h, gy, rail: z ?? gy + h };
    });
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p.x, p.rail + eye, -p.y)), true, 'centripetal');
    const length = curve.getLength();
    const n = Math.max(64, Math.round(length / 1.0));
    const table = [];                      // per metre: rail height and speed
    for (let i = 0; i <= n; i++) table.push({ y: curve.getPointAt(i / n).y - eye });
    speedTable(table, length, c, opts);
    return { id: c.id, name: c.name, zone: c.zone, curve, length, table, eye };
  });
}

function speedTable(table, length, c, opts) {
  const n = table.length - 1, ds = length / n;
  const vLift = opts.lift_mps ?? 3.0, vFloor = opts.floor_mps ?? 4.0, mu = opts.friction ?? 0.018;
  const stationEnd = (c.station_m || [0, 0])[1];
  let peak = 0;
  for (let i = 0; i <= n; i++) if (table[i].y > table[peak].y) peak = i;
  for (let i = 0; i <= n; i++) {
    const s = i * ds;
    let v;
    if (s <= stationEnd) v = 2.5;
    else if (i <= peak) v = vLift;
    else {
      const e = vLift * vLift + 2 * G * (table[peak].y - table[i].y) - 2 * mu * G * (s - peak * ds);
      v = Math.max(vFloor, Math.sqrt(Math.max(0, e)));
    }
    table[i].v = v;
  }
}

export function rideSpeed(track, s) {
  const n = track.table.length - 1;
  const i = Math.min(n, Math.max(0, Math.round((s / track.length) * n)));
  return track.table[i].v;
}

export function ridePose(track, s, lookAhead = 18) {
  const L = track.length;
  const u = (((s % L) + L) % L) / L;
  const ua = ((((s + lookAhead) % L) + L) % L) / L;
  const position = track.curve.getPointAt(u);
  const target = track.curve.getPointAt(ua).add(new THREE.Vector3(0, -1.0, 0));
  return { position, target, x: position.x, y: -position.z };
}

// Lean into the turn: a share of the angle that would balance the sideways pull at this speed, small because
// the rails are laid flat. Positive = left turn.
export function rideRoll(track, s, max = 0.12, share = 0.4, d = 4) {
  const at = (q) => track.curve.getTangentAt((((q % track.length) + track.length) % track.length) / track.length);
  const a = at(s - d), b = at(s + d);
  let turn = Math.atan2(-b.z, b.x) - Math.atan2(-a.z, a.x);
  turn = Math.atan2(Math.sin(turn), Math.cos(turn));
  const v = rideSpeed(track, s);
  return THREE.MathUtils.clamp(share * Math.atan((v * v * turn) / (2 * d) / G), -max, max);
}

// Lowest eye clearance over the ride against the ground under the camera (eval check).
export function rideClearance(raycaster, groundMeshes, track, step = 4) {
  let min = Infinity, minV = Infinity;
  for (let s = 0; s < track.length; s += step) {
    const p = ridePose(track, s);
    const gy = groundY(raycaster, groundMeshes, p.x, p.y);
    if (gy !== null) min = Math.min(min, p.position.y - gy);
    minV = Math.min(minV, rideSpeed(track, s));
  }
  return { min_clearance_m: +min.toFixed(2), min_speed_mps: +minV.toFixed(2),
    max_speed_mps: +Math.max(...track.table.map((t) => t.v)).toFixed(2), length_m: Math.round(track.length) };
}

// Lead car around the rider's eye (camera space: -Z ahead, +Y up). The eye sits 1.7 m above the
// rail and the car body top 0.88 m above it, so the car rim, front cowl and a raised lap bar fill
// the lower edge of the 18 mm on-board view. Plain boxes, no figures or markings.
export function makeRideCar() {
  const car = new THREE.Group();
  car.name = 'ride_car';
  const body = new THREE.MeshStandardMaterial({ color: 0xf2cd37, roughness: 0.3, metalness: 0.0 });
  const trim = new THREE.MeshStandardMaterial({ color: 0x1b2a34, roughness: 0.4, metalness: 0.1 });
  const box = (w, h, d, x, y, z, mat) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    m.position.set(x, y, z);
    car.add(m);
  };
  const top = -0.82;                                   // car rim, relative to the eye
  box(1.5, 0.75, 1.1, 0, top - 0.375, -2.35, body);    // front cowl
  box(1.42, 0.06, 0.08, 0, top + 0.02, -1.82, trim);   // cowl lip
  for (const s of [-1, 1]) {
    box(0.1, 0.75, 2.9, s * 0.7, top - 0.375, -0.95, body);  // side walls
    box(0.12, 0.05, 2.9, s * 0.7, top + 0.02, -0.95, trim);  // rim trim
    box(0.06, 0.42, 0.06, s * 0.52, top + 0.17, -1.15, trim); // lap-bar posts
  }
  const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.1, 12), trim);
  bar.rotation.z = Math.PI / 2;
  bar.position.set(0, top + 0.38, -1.15);
  car.add(bar);
  car.userData.body = body;
  car.visible = false;
  return car;
}
