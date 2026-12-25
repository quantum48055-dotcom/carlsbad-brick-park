# Loop 30 · P3 — z07 Glasshouse Gardens set piece, with see-through bricks

## Objective (Teacher)
Plan item for loop 30 (one original piece per remaining zone). The first run of this loop was stopped by the owner's pause and
left nothing but a lock, so it is built again. z07's theme line is "trans-clear conservatory domes with oversized flowers":
a round glasshouse (see-through aqua panes between white glazing bars, roof lantern, gabled porch facing the promenade), planting
visible inside it, and four giant brick flowers. Needs one engine step: see-through bricks (`trans_*` palette colours) in both renderers.
Riders, no look change: packing on forked workers and side-by-side previews, so a loop's build is shorter.

## Acceptance checks
1. z07 forms: 0 floating bricks, every form staggered (aligned seam ratio <= 0.30), in zone, path clearance >= 3 m; the tower and
   the 10 earlier forms keep their exact brick counts (9637 in total).
2. The planting inside the glasshouse can be seen through the panes in Cycles and in the viewer (separate Evaluator).
3. The separate Evaluator finds no new artifacts in the fixed cameras.
4. Gates G1-G4 green, build <= 65 s, initial load <= 4.5 MB, draw calls <= 100.

## Student budget
<= 25 min of building after the engine step.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_30.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 16530, floating 0, glb 2.033 MB,
initial 3.878 MB, total 3.878 MB, 86 draw calls, 433120 tris, build 39.79 s.
Built: scripts/gen_set_pieces.py (authors z07 forms and detail_glasshouse), trans_* colours -> tbrick_* meshes with brick_trans material (alpha 0.15, no refraction, no shadow),
build/brickify.py presupport (top-down vaulted supports), pack_layer_bond (scores area against stacked joints, hanging cells first), _regroup_ungrounded, _polish_layer, part gores/ribs with toothed
colour edges; pack_forms on forked workers (build 53 -> 40 s with 6 more forms; output of the old forms byte-identical). Pass 1 scored visual 23 (murky panes); lower alpha, clear back faces and brighter planting fixed it.
Acceptance: 1 TRUE (0 floating, worst seam ratio 0.299, earlier forms 9637 bricks), 2 TRUE, 3 TRUE, 4 TRUE (39.8 s, 3.88 MB, 86 calls).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
