# Loop 18 · P3 Content (first content loop) — Citrus Grove Village set piece (z02)

## Objective (Teacher)
First original zone content with the brick engine. In z02 (Citrus Grove Village, theme line: "orchard village of
whitewashed packing houses, giant brick oranges and lemon trees") add an original orchard set piece next to the
loop 12 giant orange, on open lawn south-west of the path: four brick lemon trees (trunk, flared canopy base,
round canopy, yellow fruit) and one small whitewashed packing house (white walls, brown door, red gable roof).
All are data in layout.brick_forms, built by the existing engine (voxelize → shell → support → pack). The engine
gains two generic part shapes, "box" and "gable" (closed meshes, yaw), so buildings can be made from data.
A new detail camera (detail_citrus) frames the grove for Cycles and the viewer. Original designs only (no
reference-park sculpture, theming or names). Keep loop 3's tower look and scale (owner-approved).
Quick carry-over if time allows: none planned (coaster residue stays rank 1 for a later loop).

## Acceptance checks
1. z02 holds ≥ 4 lemon trees + 1 packing house as brick forms; every form: floating_bricks 0, staggered seams,
   colour_leak_cells 0, placement ok (in zone, path edge ≥ 3 m, tour line ≥ 6 m).
2. z02 engine time ≤ 30 s; total build ≤ 2× loop 17; G3 initial load ≤ 5 MB, draw calls ≤ 80.
3. detail_citrus renders in Cycles and in the viewer; the separate Evaluator sees an original citrus orchard
   (no logos, figures or look-alikes), trees read as trees, no floating or stray-colour bricks.
4. Gates G1–G4 green, 0 console errors; cam1–cam3 Cycles previews change only inside z02.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 88 (= last_kept 88): site 25, brick 15, visual 17, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_18.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 2708, floating 0, glb 1.36 MB,
initial 3.14 MB, 51 draw calls, build 14.4 s.
What was built: two generic part shapes in the engine ("box", "gable" prism with yaw), one original packing house
in z02 (920 bricks, floating 0, staggered 0.146, colour leaks 0, 9.8 s engine, placement ok) and a detail_citrus
camera. The house reads well in both renderers (Evaluator: grounded, colours within 15/255).
Lemon trees were built but taken out before evaluation: every form passed the metrics (floating 0, colour leaks 0
after a corbel-colour fix, staggered with shell_thickness 4), yet in the images each tree stood on a ring of thin
vertical "stilts" under the canopy. Cause: the support pass extends exterior corbel columns one cell per iteration
straight down to the ground wherever the flared canopy base steps outward past the trunk; the trunk itself is lost
among them. Tried: steeper/slower flare, tapered trunk, fruit only above the canopy equator, shell 3/4: none removed
the stilts.
Acceptance: 1 FALSE (no trees), 2 TRUE, 3 FALSE (orchard not complete), 4 TRUE.
Decision: REVERT (score not above last_kept and acceptance failed). main unchanged apart from this log.
For loop 19 (kept in mind, not merged): the box/gable shapes and house data were clean and can be re-applied as is;
the corbel-colour fallback (nearest filled cell within 3 in the layer) removed all colour leaks.
