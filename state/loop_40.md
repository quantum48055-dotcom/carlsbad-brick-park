# Loop 40 · P5 — phone tier and a paced still picture

## Objective (Teacher)
The spec's phone budget (<= 400 k triangles): phones pick a light set by themselves (?quality=low|high overrides): far set pieces as one
light mesh per zone (build/farlod.py), every third plant in the distance, stud relief instead of stud geometry, visitors in cells (web/cells.js), smaller shadow map, pixel ratio 1.5.
The still average waits for the graphics card between pictures, so a slow machine never queues work. A credit line.

## Acceptance checks
1. Phone tier: <= 400 k triangles and <= 145 calls at cam1, cam2 and cam3 (390 x 844 touch page), picked without a URL flag.
2. The separate Evaluator: phone pictures (viewer_phone_cam1..3) read as the same park, no holes, no missing set pieces; desktop pictures unchanged but for the credit line.
3. A machine that needs more than slow_ms for a still picture stops after two and never has more than one picture in the queue.
4. Gates G1-G4 green, first download <= 4.2 MB, all <= 6.6 MB, no console errors.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_40.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.871 MB,
initial 3.856 MB, total 6.556 MB, 121 draw calls, 1177640 tris, build 87.03 s.
Built: build/farlod.py (one light hull per zone, hidden in Cycles and on desktop), web/cells.js (visitors cut into cells), thinner distant planting, stud relief instead of stud geometry, 1024 shadow map and pixel ratio 1.5 on
phones; web/still.js waits on a GPU fence between pictures and stops after two when one takes longer than slow_ms (the probe's software renderer takes 14 s); eval/probe.js measures a 390 x 844 touch page and G3 checks it. First try 556 k triangles (G3 fail), trimmed to 377 k.
Acceptance: 1 TRUE (377 k, 369 k, 377 k triangles, at most 65 calls), 2 TRUE, 3 TRUE by code (fence before each step), 4 TRUE (3.86 MB first, 6.56 MB all, 0 errors).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
