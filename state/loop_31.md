# Loop 31 · P3 — z08 Alpine Cable Village set piece

## Objective (Teacher)
One original piece for z08 ("steep-roofed chalets linked by a gondola, cowbell clock and pine forest"): three chalets, a cowbell clock
in a timber frame, two gondola pylons and three pines in bricks; the cable and its cabins as plain props (`layout.props`,
build/sculptures.py), since a hanging cabin can't rest on studs. Forms may be turned as one piece (`yaw_deg`), so a building can
face the path without jagged walls.

## Acceptance checks
1. z08 forms: 0 floating bricks, aligned seam ratio <= 0.30 each, in zone, path clearance >= 3 m; earlier forms' brick counts unchanged (16530).
2. The separate Evaluator reads the scene as an alpine cable village (chalets, cable with cabins, clock) in Cycles and in the viewer.
3. No new artifacts in the fixed cameras.
4. Gates G1-G4 green, build <= 65 s, initial load <= 5 MB, draw calls <= 110.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_31.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 22381, floating 0, glb 2.323 MB,
initial 4.187 MB, total 4.187 MB, 92 draw calls, 504118 tris, build 63.25 s.
Built: z08 in scripts/gen_set_pieces.py; build/brickify.py turn_point/form_turn (a finished form is rotated as one piece, walls stay straight) and per-form reach;
build/sculptures.py cables, cabins and flat sheets; web/tour.js pole fade; eval/run_eval.py --reuse-probe. Pass 1 visual 23 (ragged corbels under deep eaves), pass 2 24 but the clock read as a
window, pass 3 after the eaves, brackets and dial were redrawn: 24, acceptance 2 true.
Acceptance: 1 TRUE (0 floating, worst seam 0.299, earlier forms unchanged at 16530), 2 TRUE, 3 TRUE, 4 TRUE (63.3 s, 4.19 MB, 92 calls).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
