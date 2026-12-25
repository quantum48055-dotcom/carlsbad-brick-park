# Loop 38 · P5 — clean thin lines and shorelines in the viewer

## Objective (Teacher)
Remove the viewer's aliasing penalty: dark dots along the beach and on rails, broken thin coaster lines in the overview cameras.
Cause found: with multisampling, colours and normals are extrapolated outside grazing triangles, which prints dark dots; and thin rails
fall between pixels. Fix: centroid varyings (web/centroid.js) and a progressive still average of sub-pixel shifted pictures (web/still.js).

## Acceptance checks
1. No dark dots along the shoreline in viewer_cam1 x360-570 y40-75 (no pixel darker than both the sand and the lawn beside it).
2. The separate Evaluator finds the coaster lines and the shoreline in viewer_cam1 / viewer_cam3 clean, and no new blur or ghosting.
3. Movement is unaffected: base frames keep one render per frame; the average restarts on any movement and stops after 8 pictures (2 on slow machines).
4. Gates G1-G4 green, no console errors.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_38.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 4.072 MB,
initial 6.049 MB, total 6.049 MB, 121 draw calls, 1177640 tris, build 106.24 s.
Built: web/centroid.js (colours, normals and shadow coordinates are taken inside the covered part of an edge pixel; the dark shoreline dots were extrapolated values), web/still.js (average of up to 8 sub-pixel shifted
pictures while the view holds still, 2 on slow machines), probe takes 4 for the fixed cameras. Dark shoreline pixels in viewer_cam1: 139 -> 0.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (one render per base frame; restarts on movement), 4 TRUE (121 calls, 0 errors).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
