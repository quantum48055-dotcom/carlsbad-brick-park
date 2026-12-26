# Loop 48 · P7 — lake kerb close up

## Objective (Teacher)
From near the lake kerb is one plain band, its outer wall meets the lawn in long straight lines and the promenade stops eight metres
short of it. Real joints between the 2.4 m blocks and more tone from block to block, an outer step whose top follows the lawn, and
the promenade runs up to the kerb. Same P7 rule as loop 46.

## Acceptance checks
1. Joints between blocks show in detail_fountain and viewer_detail_fountain; the outer edge no longer stands up as a wall over the lawn in viewer_tour_97.
2. The promenade meets the kerb without a gap, step or overlap onto the water.
3. Nothing else changed; gates green.

## Result (Evaluator + decide)
Score 100 (last_kept 100, best 100): site 25, brick 15, visual 25, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_48.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.017 MB,
initial 4.118 MB, total 12.244 MB, 126 draw calls, 1275596 tris, build 66.77 s.
terrain.lagoon_kerb: 8 cm joints, more tone from block to block, an outer step; the promenade ends at the kerb.
Acceptance: 1 FALSE (joints hardly show in the viewer, front left still reads as a wall), 2 TRUE, 3 TRUE.
Decision: REVERT (score 100 equals last_kept; P7 keeps only a higher score. Better by the Evaluator, so it is taken up again in loop 50).
