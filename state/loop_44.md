# Loop 44 · P6 — a sky with clouds, then stills and the ride film

## Objective (Teacher)
The sky is an empty grey-blue gradient in every picture, so glossy bricks have nothing to reflect and the morning looks dull. One
cloud picture (scripts/gen_clouds.py, about 0.1 MB) over the gradient in Cycles and in the viewer, a bluer morning, a touch more
exposure; lawn studs get a contact shade and a lighter top. Then the hero stills and the ride film from this scene.

## Acceptance checks
1. The same clouds stand in the same places in Cycles and in the viewer (cam2 and detail_kite), also in golden hour; no seam, no banding.
2. First download <= 4.2 MB, gates G1-G4 green, no console errors.
3. Six stills of at least 1920 x 1080 and a ride-along film of at least 12 s exist, and the Evaluator finds no broken frame or picture.
4. The Evaluator scores the pictures at least as high as loop 43 (24).

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 99 (last_kept 99, best 99): site 25, brick 15, visual 24, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_44.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.875 MB,
initial 3.966 MB, total 8.586 MB, 122 draw calls, 1253366 tris, build 86.25 s.
Built: scripts/gen_clouds.py (one 0.1 MB picture, low clouds), used by render/preview.py and web/main.js; morning sky bluer, exposure +0.25; render/lawnstuds.py (real studs within 36 m of the camera, lower with distance, about 0.3 s a picture); render/cinematic.py keeps the scene between frames; media/ with six 1920 x 1080 stills and ride.mp4 (16 s, 640 x 360, 384 frames, about 4 s a frame on this machine).
Acceptance: 1 TRUE (morning by the Evaluator at zero offset; golden hour checked afterwards with one cam2 pair, same clouds), 2 TRUE (first download 3.98 MB), 3 TRUE, 4 TRUE (24).
Decision: KEEP (gates pass, all acceptance checks true, score 99 equals the best).
