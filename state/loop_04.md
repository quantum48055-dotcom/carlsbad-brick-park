# Loop 04 · P1 Site — zone terraces, lagoon water, path ring

## Objective (Teacher)
First site build-out step, driven by the data files: grade each of the 11 zones (zones.json
boundaries) into a flat terrace with a blended rim, fill the z04 lagoon basin with a water surface,
and lay a closed path ring plus an entrance spoke (new `layout.paths`) as draped ribbons. Each
build step reports counts that the scorer checks against the data (PENALTIES 5, part).
Cheap fixes first (PENALTIES 1–3): cam3 becomes an oblique view toward the Pacific with the
horizon in frame; a far ground ring + wider ocean removes the void wedge; the viewer's water
reflects the sky so ocean colour matches Cycles.
Loop 3's brick look and scale are the user-approved baseline: the test tower is not touched.

## Acceptance checks
1. build_metrics: zones.count = 11 = len(zones.json); each terrace's inner samples (≥ blend from
   the rim) are flat within 0.05 m; water.count = 1 with the lagoon surface between basin floor and
   rim; paths.count = layout.paths entries, ring closed, 0 ring samples over lagoon water.
2. cam3 pitch ≤ 20° down with the horizon inside the frame (computed from layout.preview_cameras);
   Cycles and viewer cam3 show sky and ocean (Evaluator).
3. Frustum coverage: every below-horizon ray of the 3 cameras (grid of image points) hits the
   terrain/far-ground or ocean extents at z = 0 (eval coverage check = 100 %).
4. Ocean colour parity: mean RGB of the ocean region in cam1, Cycles vs viewer, differs ≤ 40/255
   per channel.
5. Gates G1–G4 green, floating_bricks 0, initial load ≤ 10 MB, tower unchanged (bricks = 1014).

## Student budget
≤ 25 min. Massing, flower bands, tour rerouting stay for loops 5+.
