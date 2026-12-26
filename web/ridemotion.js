// How the rides move: the same maths as build/ridemotion.py (which explains the format), in site axes: x east, y north, z up.
// Matrices are flat arrays of 12 numbers, row by row (the last row is always 0 0 0 1). No three.js here, so node can check it.

const rad = Math.PI / 180;
const frac = (v) => v - Math.floor(v);

export function mul(a, b) {
  const o = new Array(12);
  for (let i = 0; i < 12; i += 4) {
    for (let j = 0; j < 4; j++) o[i + j] = a[i] * b[j] + a[i + 1] * b[4 + j] + a[i + 2] * b[8 + j] + (j === 3 ? a[i + 3] : 0);
  }
  return o;
}

export const shift = (x, y, z) => [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z];

export function turn(axis, deg) {
  const c = Math.cos(deg * rad), s = Math.sin(deg * rad);
  if (axis === 'x') return [1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0];
  if (axis === 'y') return [c, 0, s, 0, 0, 1, 0, 0, -s, 0, c, 0];
  return [c, -s, 0, 0, s, c, 0, 0, 0, 0, 1, 0];
}

function keysAt(keys, t) {
  for (let i = 1; i < keys.length; i++) {
    const [t0, v0, m0] = keys[i - 1], [t1, v1, m1] = keys[i];
    if (t <= t1) {
      const h = t1 - t0, u = (t - t0) / h, u2 = u * u, u3 = u2 * u;
      return (2 * u3 - 3 * u2 + 1) * v0 + (u3 - 2 * u2 + u) * h * m0 + (3 * u2 - 2 * u3) * v1 + (u3 - u2) * h * m1;
    }
  }
  return keys[keys.length - 1][1];
}

function signal(spec, copy, t) {
  const wrap = (period) => t - period * Math.floor(t / period);
  switch (spec.type) {
    case 'turn': return 360 * frac(t / spec.period);
    case 'sine': return Math.sin(2 * Math.PI * (t / spec.period + (typeof spec.phase === 'string' ? copy[spec.phase] ?? 0 : spec.phase ?? 0)));
    case 'keys': return keysAt(spec.keys, wrap(spec.period));
    default: return keysAt(spec.keys, wrap(spec.cycle)) * Math.sin(2 * Math.PI * wrap(spec.cycle) / spec.period);
  }
}

function value(v, copy, signals, t) {
  if (typeof v === 'number') return v;
  if (typeof v === 'string') return v in copy ? copy[v] : signal(signals[v], copy, t);
  let sum = 0;
  for (const q of v) sum += Array.isArray(q) ? value(q[0], copy, signals, t) * q[1] : value(q, copy, signals, t);
  return sum;
}

export function chainMatrix(chain, copy, signals, t) {
  let m = shift(0, 0, 0);
  for (const [kind, a, b, c] of chain) {
    m = mul(m, kind === 'move' ? shift(value(a, copy, signals, t), value(b, copy, signals, t), value(c, copy, signals, t)) : turn(a, value(b, copy, signals, t)));
  }
  return m;
}

export const placeMatrix = ([x, y, z, yaw]) => mul(shift(x, y, z), turn('z', yaw));

// ---------- tracks ----------

export function distanceAt(track, t) {
  const times = track.t, last = times.length - 1;
  t = t - times[last] * Math.floor(t / times[last]);
  let lo = 0, hi = last;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (times[mid] <= t) lo = mid; else hi = mid;
  }
  return track.ds * (lo + (t - times[lo]) / ((times[hi] - times[lo]) || 1));
}

const unit = (v) => { const n = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / n, v[1] / n, v[2] / n]; };

export function trackFrame(track, s) {
  const n = track.t.length - 1, p = track.p;
  const u = s / track.ds - n * Math.floor(s / track.ds / n);
  const i = Math.min(n - 1, Math.floor(u)), f = u - i;
  const a = p[i], b = p[i + 1], c = p[i ? i - 1 : n - 1], d = p[i + 2 <= n ? i + 2 : 1];
  const pos = [0, 1, 2].map((k) => a[k] + (b[k] - a[k]) * f);
  const fwd = unit([0, 1, 2].map((k) => (b[k] - c[k]) * (1 - f) + (d[k] - a[k]) * f));
  const raw = [3, 4, 5].map((k) => a[k] + (b[k] - a[k]) * f);
  const q = raw[0] * fwd[0] + raw[1] * fwd[1] + raw[2] * fwd[2];
  return { pos, fwd, up: unit(raw.map((v, k) => v - q * fwd[k])) };
}

export function carMatrix(track, train, j, k, t) {
  const s = distanceAt(track, t + track.t[track.t.length - 1] * j / train.trains) - k * train.gap_m;
  const { pos: p, fwd: x, up: z } = trackFrame(track, s), lift = train.lift_m ?? 0;
  const y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
  const m = [0, 1, 2].flatMap((i) => [x[i], y[i], z[i], p[i] + z[i] * lift]);
  return train.spin_s ? mul(m, turn('z', 360 * frac(t / train.spin_s + 0.37 * j))) : m;
}

// ---------- everything at once ----------

// Every moving copy: { key, ride, form, tint, pose(t), train } (train = which train of its track, for rides on rails and water)
export function allCopies(data, built) {
  const out = [], pad = (k) => String(k).padStart(2, '0');
  for (const ride of data.rides) {
    const base = placeMatrix(built.places[ride.id]);
    ride.parts.forEach((part, i) => part.copies.forEach((copy, k) => out.push({
      key: `${ride.id}_${i}_${pad(k)}`, ride: ride.id, form: part.form, tint: copy.tint ?? 'white', pose: (t) => mul(base, chainMatrix(part.chain, copy, ride.signals, t)),
    })));
  }
  for (const [id, train] of Object.entries(built.trains)) {
    const track = built.tracks[id];
    for (let j = 0; j < train.trains; j++) {
      for (let k = 0; k < train.cars; k++) {
        const n = j * train.cars + k;
        out.push({ key: `${id}_${pad(n)}`, ride: id, train: j, form: train.form, tint: train.tints[n % train.tints.length], pose: (t) => carMatrix(track, train, j, k, t) });
      }
    }
  }
  return out;
}

// Where the rider of a ride or track sits at second t: { eye, fwd, up }
export function seatPose(data, built, id, t) {
  const ride = data.rides.find((r) => r.id === id);
  let seat, m, a = 0;
  if (ride) {
    seat = ride.seat;
    const part = ride.parts[seat.part];
    m = mul(placeMatrix(built.places[id]), chainMatrix(part.chain, part.copies[seat.copy], ride.signals, t));
    a = (seat.look_deg ?? 0) * rad;
  } else {
    seat = (data.tracks.find((q) => q.id === id) ?? data.tracks[0]).seat;       // the coasters of splines.json seat you like the first one
    m = carMatrix(built.tracks[id], { ...built.trains[id], spin_s: 0 }, 0, 0, t);
  }
  const [ex, ey, ez] = seat.eye, lx = Math.cos(a), ly = Math.sin(a);
  const row = (i) => m[i] * ex + m[i + 1] * ey + m[i + 2] * ez + m[i + 3];
  return { eye: [row(0), row(4), row(8)], fwd: [0, 4, 8].map((i) => m[i] * lx + m[i + 1] * ly), up: [m[2], m[6], m[10]] };
}

export const stillSecond = (data, id) => [...data.rides, ...data.tracks].find((r) => r.id === id)?.still_s ?? data.still_s;
