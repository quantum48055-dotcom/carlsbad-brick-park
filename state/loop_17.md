# Loop 17 · P2 Brick engine (last engine loop) — viewer sun shadow scoped to the view + viewer aliasing

## Objective (Teacher)
PENALTIES rank 1 (S): the web viewer draws no cast shadows, so the tower, the orange, buildings and coaster
supports float on the lawn next to Cycles. Add one directional shadow map from the lighting.json sun,
scoped to what the camera looks at: the ortho shadow box is centred on the view focus (orbit target, or the
point ahead in tour/ride), sized from the camera distance (clamped), snapped to whole shadow texels so it
does not shimmer, and only re-rendered when the view changes (the viewer already idles when still).
Bricks, massing, rides, flora and people cast; terrain, paths, zones and bricks receive; sky, water and
hotspot markers do not take part. Data lives in lighting.json (viewer_shadow), so the Blender side is untouched.
Then PENALTIES rank 3 if time allows (one small item): soften the mid-band stud relief rim.
Keep loop 3's tower look and scale (owner-approved).

## Acceptance checks
1. window.__metrics.shadow reports enabled, map size and box half-size per camera; cam2 and detail cameras
   use a box ≤ 120 m half-size, overviews cover the park core.
2. A shadow region next to the tower (cam2) and the orange (detail_orange) gets darker in the viewer and
   moves toward Cycles in eval/colour_match.py (a shadow row per camera; viewer within 25/255 of Cycles).
3. Gates G1–G4 green, zero console errors, initial ≤ 5 MB, draw calls ≤ 2× loop 16 (shadow pass), avg
   frame ms on software WebGL ≤ 2× loop 16.
4. Cycles previews unchanged (no Blender change); bricks 1788, floating 0.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 88 (+1 vs 87): site 25, brick 15, visual 17, web 16, code 15. Visual reviewed by a separate Evaluator
agent (state/eval_visual_17.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1788, floating 0,
glb 1.33 MB, initial 3.10 MB, 51 draw calls. Cycles previews pixel-identical to loop 16.
Viewer sun shadow (web/shadow.js, lighting.viewer_shadow): one 2048² PCF-soft directional map from the
default preset's sun; ortho box centred on the orbit target (or a point ahead in tour/ride), half-size =
clamp(distance × 0.6, 24–700 m) in 1.25× steps, centre snapped to shadow texels, re-rendered only when the
box moves. 22 casters (bricks, coasters, massing, wall, hedge), 26 receivers (no water / far terrain).
Boxes: cam2 24 m, detail_orange 24 m, detail_tower_mid 30 m, cam1 700 m, cam3 682 m.
eval/colour_match.py gains shadow_<camera> rows (lawn pixels Cycles shows in shadow): viewer vs Cycles
within 3–11/255 (loop 16 was 27–43 too light). avg frame 68.6 → ~81–95 ms on software WebGL (≤ 2×).
Tried and dropped: still-frame supersampling 3× (browser downsampling 3:1 aliases more than 2:1, gradient
energy vs Cycles went up), softer stud relief rim (no measurable change on detail_tower_mid).
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE. Decision: KEEP (gates pass, score > last_kept). Best refreshed (88).
Left (not deducted): viewer shadow edges harder than Cycles, tower left-face window recess reads flat,
far hotels unshadowed in tour_97 (outside the focus box).
