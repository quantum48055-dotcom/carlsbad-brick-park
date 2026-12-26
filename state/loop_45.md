# Loop 45 · P6 — the web park catches up with the stills; panoramas, flythrough, L4 notebook

## Objective (Teacher)
Close the gap between the Cycles pictures and the viewer and finish the render package: raised lawn studs near the camera in the
viewer (web/lawnstuds.js), hedge and uneven outline for the flower field, paved squares for the village and the wheel, a studded
station platform (black top in the ride film), a clean clock face, brighter whites (exposure 0.45). Then all panoramas again at a
higher resolution, the flythrough, and the L4 notebook with a dry run of every step.

## Acceptance checks
1. Lawn studs stand up in the viewer near the camera at cam2 and detail_promenade, none on paths, no visible edge; desktop <= 1.5 M triangles, phone unchanged.
2. The black station top is gone, the clock face is clear, and the Evaluator sees no new flaw worth more than 0.3 points.
3. 11 new panoramas (>= 4096 wide) show the current scene without floating paths; a flythrough of >= 20 s exists without broken frames.
4. Every command of the notebook runs here at tiny size on the CPU; what still needs the user's L4 is written down.
5. Gates G1-G4 green, first download <= 4.2 MB, no console errors.

## Student budget
<= 25 min plus render time.

## Pass 2 (after the Evaluator's first look, 24)
Lagoon kerb of blocks on a smooth curve (the 7 m under-shore sheet made the lake angular), view look "AgX - Medium High Contrast"
in Cycles and in the viewer's LUT (whites stopped at 205 of 255), every brick leans up to 1.7 degrees so neighbours catch the light
differently, small sheet studs hidden on phones (409 k triangles in the first try).

## Result (Evaluator + decide)
Score 100 (last_kept 99, best 99): site 25, brick 15, visual 25, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_45.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.005 MB,
initial 4.105 MB, total 12.231 MB, 126 draw calls, 1274792 tris, build 84.14 s.
Built: web/lawnstuds.js + lawn.js (raised studs within 24 m, not on phones), hedge and uneven beds at the flower field, sand squares in zones 8 and 9, one-block station, lagoon kerb of blocks, view look 'AgX - Medium High Contrast' in Cycles and the viewer, every brick leaning a hair. Eleven panoramas 4096 x 2048, 24 samples (3.5 to 4.7 min each here). Flythrough 26 s, 624 frames, 640 x 360. colab/render_l4.ipynb: every render command and the copy step ran here at tiny size on the processor. Needs the L4: 8192 px / 256 sample panoramas, 4K stills, 1080p ride and flythrough.
Acceptance: 1 TRUE (1.27 M triangles, phone 386 k), 2 TRUE, 3 TRUE (no broken frame, 9 shots), 4 TRUE (OptiX, Drive and the Colab installs themselves cannot be tried here), 5 TRUE (first download 4.1 MB).
Decision: KEEP (gates pass, all acceptance checks true, score 100 is the new best).
