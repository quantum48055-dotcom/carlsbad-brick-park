# Loop 08 · P1 Site — four built coasters and a viewer ride mode

## Objective (Teacher)
Close PENALTIES rank 1 (7 points: site −3, web −4). Replace the shared figure-8 template with
four distinct, original coaster layouts fitted to their zone footprints (scripts/gen_coasters.py
rewrites only splines.coasters), build them in a `rides` step (spine + twin rails + supports +
station + a short train of plain cars, one object per coaster) and add a viewer Ride mode that
runs the camera along a chosen coaster with speed from energy conservation and friction loss.
Wall gaps at the massing and the entrance stay for loop 9. Loop 3's tower look and scale stay
untouched (owner-approved baseline).

## Acceptance checks
1. Layouts: 4 coasters with pairwise-different plan shapes (normalised Hausdorff ≥ 0.15);
   every sample inside its zone with ≥ 3 m margin, ≥ 10 m from any path edge, outside every
   water-ride footprint; non-adjacent track parts ≥ 4 m apart in plan unless ≥ 4 m apart in
   height; layout_checks pass.
2. Build: steps.rides.count == 4 == expected_counts.rides; every support base within 0.3 m of
   the built ground; rail min height above ground ≥ 1.0 m.
3. Viewer: window.__metrics.features.ride true; window.__ride(i, frac) places the camera on
   coaster i with ride speed > 0 everywhere and camera ≥ 1 m above ground; Ride button present.
4. Gates G1–G4 green, zero console errors, floating_bricks 0, bricks = 1014, initial load
   ≤ 10 MB, draw calls ≤ 150, tower region diff vs best/cam2 ≤ 2/255.

## Student budget
≤ 25 min.
