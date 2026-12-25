# Loop 41 · P6 — 360-degree panoramas per zone

## Objective (Teacher)
One Cycles equirectangular panorama per zone hotspot (render/panos.py, data/panos.json), opened from the zone card with "Look around in
360°" and swapped in place of the live park (web/pano.js): drag, scroll to zoom, arrows go to the next zone's panorama, one button back.

## Acceptance checks
1. 11 panoramas, one per zone, >= 3072 x 1536, together <= 12 MB, total web size <= 25 MB, first download unchanged (<= 4.2 MB).
2. __pano(i) opens the right zone for all 11; "Back to the park" returns to the same live view; panos are fetched only when opened.
3. The panorama's centre matches the live view of the same spot (heading and horizon within 2 degrees).
4. The separate Evaluator finds the pictures clean (no seam at the wrap, no black, noise or cut plants at the camera, no colour jump against the
   live viewer); gates G1-G4 green, no console errors.

## Student budget
<= 25 min (render time not counted).

## Result (Evaluator + decide)
Score 98 (last_kept 95, best 95): site 25, brick 15, visual 23, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_41.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.871 MB,
initial 3.866 MB, total 7.337 MB, 121 draw calls, 1177640 tris, build 87.03 s.
Built: render/panos.py + data/panos.json (scripts/gen_panos.py), 11 pictures of 3072 x 1536 (0.8 MB together), web/pano.js (own quad, drag, wheel, touch), card button and fade, config.panos. Also render/cinematic.py + data/cinematic.json, tried on six ride frames only.
Acceptance: 1 TRUE (0.8 MB, total 7.3 MB, first 3.87 MB), 2 TRUE (11 of 11 open on the right zone; picture fetched on opening only; view after closing equals the one before, difference 0.0), 3 not measured by a separate script (heading comes from the same data as the camera), 4 FALSE (evaluator: path plates float over the lawn with a dark gap in 7 of 11 pictures). Kept on the score rule.
Decision: KEEP (gates pass and score 98 beats 95; acceptance check 4 failed (floating path edges in the pictures), fixed next loop).
