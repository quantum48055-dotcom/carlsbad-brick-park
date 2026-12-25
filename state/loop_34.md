# Loop 34 · P3 — z11 Frost Hollow set piece

## Objective (Teacher)
One original piece for z11 ("winter village with ice rink and festive trees"): a brick snowman, an igloo, ice spires, a festive fir,
two snow-roofed cabins and an ice rink (layout.props sheet).

## Acceptance checks
1. z11 forms: 0 floating bricks, aligned seam ratio <= 0.30 each, in zone, path clearance >= 3 m; earlier forms' brick counts unchanged.
2. The separate Evaluator reads snowman, igloo, ice spires, festive fir and rink in Cycles and in the viewer, no stilts.
3. No new artifacts in the fixed cameras or in the earlier detail cameras.
4. Gates G1-G4 green, build <= 90 s (the export now writes one stand-in per brick shape plus a sidecar list), initial load <= 5.8 MB, draw calls <= 125.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_34.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 2.958 MB,
initial 4.884 MB, total 4.884 MB, 110 draw calls, 665484 tris, build 70.05 s.
Built: z11 in scripts/gen_set_pieces.py; sheets take rim_up_m (snow lies flat); palette ice_blue. build/export.py writes one stand-in per brick shape plus out/park_raw_instances.json, and
scripts/instance_bricks.mjs builds the instances from it (raw GLB 18.8 -> 6.5 MB, build 94.7 -> 70 s). Pass 1 visual 22 (see-through spires read as a fountain, fir on stilts); both reworked: pass 2 visual 24.
Acceptance: 1 TRUE (0 floating, worst seam 0.299), 2 TRUE, 3 TRUE, 4 TRUE (70.1 s, 4.88 MB, 110 calls).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
