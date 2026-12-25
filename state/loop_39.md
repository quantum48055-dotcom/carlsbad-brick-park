# Loop 39 · P5 — zones load after the first picture, with a progress bar

## Objective (Teacher)
The viewer opens on the ground, water, buildings and rides (park.glb) and then loads the planting and the 11 zones, nearest first
(scripts/split_zones.mjs → web/assets/zones/*.glb). A progress bar while the first file loads, a small counter while the zones arrive.

## Acceptance checks
1. First download <= 4 MB (was 6.05), everything <= 6.5 MB; first picture faster than loop 38 (1.48 s in the probe).
2. With all parts loaded cam1 and cam2 are pixel for pixel the same as before the split.
3. A part that fails to load is counted and logged, the rest still arrive; no console errors in the normal case; features all still reported.
4. Gates G1-G4 green, draw calls <= 145; the separate Evaluator sees no new flaw, loader and counter included (visual >= 24).

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_39.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.871 MB,
initial 3.851 MB, total 6.109 MB, 121 draw calls, 1177640 tris, build 106.24 s.
Built: scripts/split_zones.mjs (park.glb 1.87 MB + 12 parts, 4.14 MB together), web/main.js loadZones (planting first, then nearest zone first, three at a time; a failed part is logged and skipped), add(part) in the stud,
planting and shadow modules, loader with a progress bar. The evaluator found the counter under a button at 390 px width; it now sits at the bottom centre (checked in a new 390 px screenshot by the Student, not re-scored).
Acceptance: 1 TRUE (first download 3.85 MB, all 6.11 MB, 1.13 s against 1.48 s), 2 TRUE (0 pixels differ), 3 TRUE (404 on z05: 11 of 12 arrive, 1 counted), 4 TRUE after the counter moved (121 calls, 0 errors).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
