// Prints where every moving copy and every rider stands at a few seconds, by the viewer's maths (web/ridemotion.js).
// eval/run_eval.py compares it with build/ridemotion.py, so the viewer and the Blender films cannot drift apart.
import { readFileSync } from 'node:fs';
import { allCopies, seatPose } from '../web/ridemotion.js';

const load = (f) => JSON.parse(readFileSync(new URL(`../web/data/${f}`, import.meta.url)));
const data = load('rides.json'), built = load('ride_tracks.json'), out = {};
for (const t of process.argv.slice(2).map(Number)) {
  const at = {};
  for (const c of allCopies(data, built)) at[c.key] = c.pose(t);
  for (const id of [...data.rides.map((r) => r.id), ...Object.keys(built.tracks)]) { const p = seatPose(data, built, id, t); at[`seat_${id}`] = [...p.eye, ...p.fwd, ...p.up]; }
  out[t] = at;
}
console.log(JSON.stringify(out));
