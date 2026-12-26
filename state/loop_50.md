# Loop 50 · P8 — release

## Objective (Teacher)
Take up what the Evaluator preferred in loops 46 to 49, with its corrections, and release the park.
- From 46: bent flower field in farmland; now with raised crop rows, warmer plots and the soil edge folded down.
- From 47: wider tone spread per brick at the smaller 0.06 the Evaluator suggested; exposure stays at 0.4.
- From 48: lake kerb with joints (now filled behind), stone steps down to wherever the lawn is, promenade to the kerb.
- From 49: no lawn studs cut by walls, viewer and Cycles; the Cycles half now reads the wall faces of the merged meshes.
Then final panoramas, six stills, ride film, flythrough; README, CHANGELOG, score curve; build from a clean clone.

## Acceptance checks
1. Evaluator: better than or as good as loop 45 at every camera, no new flaw worth 0.3 points or more, tower colours and scale as approved in loop 3.
2. Panoramas (11, 4096 px), stills (6, 1920 x 1080), ride (20 s) and flythrough (26 s) are rendered from this scene, no broken frame.
3. A fresh clone of the pushed branch builds with scripts/build.sh and passes the gates; two builds give the same brick count and size.
4. README covers Windows (Blender 5.2) and Colab L4 steps that match the files; CHANGELOG and score curve cover all 50 loops.
5. Gates green, first download <= 4.2 MB, no console errors.

## Result (Evaluator + decide)
Score 100 (last_kept 100, best 100): site 25, brick 15, visual 25, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_50.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.082 MB,
initial 4.184 MB, total 12.281 MB, 126 draw calls, 1278636 tris, build 92.11 s.
Scene: farmland with raised crop rows, brick tone spread 0.06, lake kerb with stone steps, promenade onto the steps, no lawn studs cut by walls (viewer and Cycles). Media: 11 panoramas 4096 x 2048 (24 samples), 6 stills 1920 x 1080 (48 samples), ride 20 s / 480 frames and flythrough 26 s / 624 frames at 640 x 360 (10 samples). Still open for the user's L4: 8192 px panoramas, 4K stills, 1080p films (colab/render_l4.ipynb).
Acceptance: 1 TRUE, 2 TRUE (the lake end of one path moved 0.8 m after most renders; only the z04 panorama shows it and was made again), 3 TRUE (fresh clone: same bytes in park.glb and the zone files checked, gates pass), 4 TRUE (the Windows and Colab steps match the files; neither machine could be tried here), 5 TRUE (first download 4.18 MB, no console errors).
Decision: KEEP (gates pass, all acceptance checks true, score 100, judged better than loop 45).
