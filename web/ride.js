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
  return coasters.map((c) => {
    const pts = c.points.map(([x, y, h]) => {
      const gy = groundY(raycaster, groundMeshes, x, y) ?? 0;
      return { x, y, h, gy, rail: gy + h };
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
