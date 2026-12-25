# Loop 32 · P3 — z09 Balloon Fair set piece

## Objective (Teacher)
One original piece for z09 ("tethered hot-air balloons, striped tents and a balloon-basket wheel"): three moored balloons with
striped brick envelopes, an observation wheel whose cabins are little balloons, two striped tents, bunting between them.
Engine: horizontal-axis discs, carved parts and rolled bars as data; forms with key `tidy` shed loose outer crumbs instead of
growing stilts.

## Acceptance checks
1. z09 forms: 0 floating bricks, aligned seam ratio <= 0.30 each, in zone, path clearance >= 3 m; earlier forms' brick counts unchanged.
2. The separate Evaluator reads balloons, a wheel and striped tents in Cycles and in the viewer, with no stilts or loose bricks.
3. No new artifacts in the fixed cameras.
4. Gates G1-G4 green, build <= 75 s, initial load <= 5 MB, draw calls <= 115.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_32.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 28598, floating 0, glb 2.609 MB,
initial 4.491 MB, total 4.491 MB, 98 draw calls, 579354 tris, build 67.29 s.
Built: z09 in scripts/gen_set_pieces.py; build/brickify.py shape disc (axis along local x), carve parts, roll_deg on boxes, gores toothed by two studs, form keys tidy (loose outer crumbs and
corbels grown by repacks are left off) and trim (no corbels at all); build/sculptures.py bunting flags. Pass 1 visual 23 (ragged columns under two wheel cabins, rim open at the bottom); wheel rebuilt
with a station block, reach 3 and trim: pass 2 visual 24.
Acceptance: 1 TRUE (0 floating, worst seam 0.299, earlier forms unchanged), 2 TRUE, 3 TRUE, 4 TRUE (67.3 s, 4.49 MB, 98 calls).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
