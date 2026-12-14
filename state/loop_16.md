# Loop 16 · P2 Brick engine — viewer sea colour + brick engine speed on mesh forms

## Objective (Teacher)
PENALTIES rank 1 first (cheap): the viewer sea went dark/navy when loop 15 switched to Blender's display
LUT, because `palette.water.ocean_env_intensity` (0.65) was tuned under three's AgX. Re-tune it against
Cycles and add an ocean region to eval/colour_match.py so it stays measured.
Then the P2 benchmark item (PENALTIES rank 9): the z02 orange builds at 43 bricks/s (17.9 s) because
support_and_pack repacks every layer of the form on each of its ~39 support iterations, and
_merge_aligned restarts its scan after every merge. Make the engine faster without changing its output:
memoize each layer's packing on its exact inputs (layer cells, layer below, below-layer ownership), so a
support iteration repacks only the layers it touched and the ones above them; make _merge_aligned resume
instead of restarting. Bricks must come out identical (same list, same order).
Keep loop 3's tower look and scale (owner-approved).

## Acceptance checks
1. Ocean region (viewer_cam1 x250-640 y15-55) within 12/255 per channel of Cycles (loop 15: R −47, G −32, B −13);
   colour_match.json carries an `ocean` row.
2. Brick output identical to loop 15 for the orange form and the sphere benchmark (same bricks, same order,
   checked by a hash), floating 0, seams unchanged.
3. z02 engine ≥ 200 bricks/s in build metrics (loop 15: 43); sphere bench bricks/s up.
4. Gates G1–G4 green, zero console errors, initial ≤ 5 MB, draw calls ≤ 60; Cycles previews unchanged.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 87 (+1 vs 86): site 25, brick 15, visual 16, web 16, code 15. Visual reviewed by a separate Evaluator
agent (state/eval_visual_16.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1788, floating 0,
glb 1.33 MB, initial 3.10 MB, 51 draw calls. Cycles previews pixel-identical to loop 15.
Sea: palette.water.ocean_env_intensity 0.65 → 1.4 (it was tuned under three's AgX). eval/colour_match.py
gains an `ocean` region (cam1 x250-640 y15-55): viewer (113,142,192) vs Cycles (118,143,182), delta
(−4.6, −0.7, +9.4); loop 15 was (−47, −32, −13).
Engine speed, same output: pack() memoizes each layer's choice on its exact inputs (support iterations only
repack touched layers and the ones above); _merge_aligned scans precomputed candidate joints once per layer
and resumes after a merge instead of restarting; _fits rejects on the far corner first. Brick hashes
(order included) identical to loop 15 for the orange (49d2a3ee…), sphere bench (70e99041…) and tower.
z02 engine 17.8 s → 3.78 s (43 → 205 bricks/s); build_s 22.8 → 8.8.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE. Decision: KEEP (gates pass, score > last_kept). Best refreshed (87).
Left: viewer sea ~+9 B and flatter gradient than Cycles (not deducted).
