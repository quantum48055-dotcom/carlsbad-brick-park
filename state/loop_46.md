# Loop 46 · P7 — farmland round the flower field

## Objective (Teacher)
Top open item after loop 45: from far the flower field is a four-sided flat sheet on a bare hill. Bend the finished field with two
slow shears (same area, heights over the ground kept) and lay five crop plots of other colours beside it, so it reads as farmland.

## The P7 rule at a score of 100
P7 keeps a loop only when the score goes up, and 100 is the top of the scale. So loops 46 to 49 cannot be kept by the rule: each is
built, measured and logged in full, and reverted. The Evaluator also says for each one whether it looks better, the same or worse than
loop 45. What is better goes into loop 50 (P8), where the ordinary rule applies and everything is measured again together.

## Acceptance checks
1. In cam1 and cam3 the field no longer reads as one four-sided sheet; plots and hedges lie on the hill, nothing floats or cuts through.
2. No plot reaches a hotel, a path or the park boundary; layout checks stay clean.
3. Gates green, first download <= 4.2 MB, triangles <= 1.5 M, phone <= 400 k.

## Result (Evaluator + decide)
Score 100 (last_kept 100, best 100): site 25, brick 15, visual 25, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_46.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.042 MB,
initial 4.164 MB, total 12.289 MB, 126 draw calls, 1276388 tris, build 69.5 s.
Built: build/flora.py warp() (two slow shears, same area) and five crop plots (layout.backdrop.flower_bands.plots). The first build had no effect (the settings had landed in the wrong block of layout.json) and was built again.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (first download 4.14 MB, 1.28 M triangles, phone 387 k).
Decision: REVERT (score 100 equals last_kept; P7 keeps only a higher score. Better by the Evaluator, so it is taken up again in loop 50).
