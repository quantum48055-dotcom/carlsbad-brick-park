# Loop 10 · P1 Site (last site loop) — finish the entrance edge + coaster ride view

## Objective (Teacher)
Close PENALTIES rank 1 (entrance edge finish) and rank 3 (coaster ride view). Wall: end the runs at
the gate piers' outer faces (exact cut on the boundary line, with a short return to the pier when the
wall crosses the entrance axis at an angle), drop the run-end piers there, level both gate piers to
one top, and give the wall a black coping on separate top vertices so faces stay solid brick-red.
Hedge: cut a gap on the entrance axis and run the forecourt out through it. Rides: build rails on the
same centripetal Catmull-Rom curve the viewer's ride camera uses (≤ 1 m samples, no crest kink),
thinner 10-sided rails, ties seated under the rails; a plain lead car (cowl, side walls, lap bar)
around the eye in Ride mode; the coaster picker shows only in Ride mode. Buy back web budget by
storing vertex colours as 16-bit unorm (KHR_mesh_quantization). Loop 3's tower look and scale stay
untouched (owner-approved baseline).

## Acceptance checks
1. Gate: clear opening between pier inner faces 10–14 m, centred on the spoke axis; no slot > 0.3 m
   between a wall end and a gate pier (measured from the exported GLB); wall_massing_hits 0,
   steps.site.count 2.
2. Look: coping luminance < body luminance, and no wall/pier side-face vertex carries the cap colour
   (faces solid); both gate pier tops level within 0.05 m.
3. Hedge: a gap of ≥ 11 m on the entrance axis, and the forecourt starts outside the hedge line and
   joins the spoke with ≤ 0.5 m gap.
4. Ride: every coaster's rail samples ≤ 1.2 m apart, rails ≥ 8 sides, no tie top more than 0.03 m
   below the rail bottoms; viewer_ride shots show the lead car in frame (__metrics.ride_car true) and
   the picker hidden in Orbit.
5. Gates G1–G4 green, zero console errors, floating_bricks 0, bricks = 1014, initial load ≤ 10 MB,
   draw calls ≤ 150, tower region diff vs best/cam2 ≤ 2/255.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 84 (+1 vs 83): visual 13 (+1), all other parts unchanged. Gates G1–G4 pass, 0 console errors,
bricks 1014, floating 0, initial 9.62 MB, 42 draw calls, 194,644 tris, tower diff 0.050/255.
Acceptance: 1 TRUE (12.0 m clear, 0.0 m slots), 2 TRUE (coping 0.021 vs body 0.088, no cap colour on
faces, pier tops level), 3 TRUE (hedge gap 12.83 m, forecourt from outside the hedge to the spoke),
4 FALSE (z11 rail rings up to 1.22 m apart; 7 z06 ties 0.05–0.07 m below the rails on the steep
section; car in frame and picker hidden pass), 5 TRUE.
Decision: KEEP (gates pass and score > last_kept). Note: the ride camera now reads the built rail z
from web/data/ride_rails.json (it had drifted 0.8 m off the rails on the z06 lift). Web budget headroom
is down to 0.38 MB; quantize positions/normals or lazy-load coasters before adding content.
