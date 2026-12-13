# Loop 09 · P1 Site — built park edge (wall gaps, entrance gate, hedge) + still-frame anti-aliasing

## Objective (Teacher)
Close PENALTIES rank 1 and rank 2 (visual −2). Gap the park wall wherever it meets a massing
footprint (end piers at each gap), cut an entrance gate on the spoke axis (two brick piers and a
lintel, original and unbranded) with a forecourt deck from the gate to the spoke start, give the
wall a dark coping on a brick-red body, and turn the flat 1.6 m footprint hedge into a raised
2.8 m mid-green hedge. In the viewer, supersample still frames: when the camera has not moved for
a few frames the renderer switches to 2× pixel ratio (MSAA on top), and drops back to the base
ratio as soon as anything moves, so interactive frame time is unchanged. Ride-view polish (rank 3)
only if budget remains. Loop 3's tower look and scale stay untouched (owner-approved baseline).

## Acceptance checks
1. Wall: 0 wall samples inside any massing footprint grown by 2 m; ≥ 4 gaps at massing plus one
   gate gap of 10–14 m centred on the spoke axis; steps.site.count stays 2 (= expected).
2. Gate: two piers ≥ 3 m tall and a lintel across the gate; forecourt deck joins the gate to the
   entrance spoke start with ≤ 0.5 m gap; no denylist hits, no lettering or signage.
3. Look: coping luminance < body luminance; hedge width ≥ 2.5 m and top ≥ 0.6 m above ground.
4. Viewer: window.__metrics.hq true on still frames; mean absolute Laplacian over the hotel/flower
   region of viewer_cam1 (x400-640 y100-170) drops ≥ 20 % vs best; interactive avg_frame_ms not
   reported worse by more than 25 % vs loop 8 (209 ms headless).
5. Gates G1–G4 green, zero console errors, floating_bricks 0, bricks = 1014, initial load
   ≤ 10 MB, draw calls ≤ 150, tower region diff vs best/cam2 ≤ 2/255.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 83 (+1 vs 82): visual 12 (+1), all other parts unchanged. Gates G1–G4 pass, 0 console errors,
bricks 1014, floating 0, initial 9.17 MB, 42 draw calls, tower diff 0.077/255.
Acceptance: 1 FALSE (open slots of 2.6–3.0 m beside the gate piers, total gap 21.6 m), 2 TRUE,
3 FALSE (dark_grey coping is lighter than the reddish_brown body), 4 FALSE (hq on all 7 shots,
but the hotel/flower Laplacian fell only 8 %), 5 TRUE.
Decision: KEEP (gates pass and score > last_kept). Frame time: load-time avg_frame_ms now averages
base frames only (476 ms with shader compile); all-ticks equivalent ≈ 207–225 ms (loop 8: 209);
metrics_end 77 ms.
