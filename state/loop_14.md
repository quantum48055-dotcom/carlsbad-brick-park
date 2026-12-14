# Loop 14 · P2 Brick engine — stud LOD + viewer distance switch (+ viewer sky light match)

## Objective (Teacher)
PENALTIES rank 16 (rubric: no stud LOD / viewer LOD switch), with rank 3 first because it is cheap
(orange viewer colour drift: three's HemisphereLight irradiance is ~1/π of the Cycles sky).
1. Sky light: the viewer's ambient comes from the same sky gradient as the Cycles world, scaled for
   three's /π convention (data-driven from lighting.json), so diffuse brick colours match Cycles.
2. Stud LOD, three bands driven by data (layout.brick_spec.stud_lod): near = instanced stud geometry;
   mid = procedural stud relief (normal perturbation in the brick shader, stud grid in brick-local
   coordinates, no texture download); far = flat tops. The viewer switches stud instancers per zone by
   camera distance to the zone's brick bounds each frame and reports it in window.__metrics.lod.
Keep loop 3's tower look and scale (owner-approved).

## Acceptance checks
1. Orange detail region (viewer x240-400 y120-210 vs Cycles detail_orange): mean RGB within 12/255 per
   channel of Cycles and dark-pixel share ≤ 30 % (loop 13: (124,66,23) vs (134,74,12), 47 % dark).
2. Tower cam2 viewer vs Cycles cam2 tower region: mean abs diff not worse than loop 13's viewer.
3. LOD switch: window.__metrics.lod reports per-camera stud state; studs drawn at cam2 and
   detail_orange, hidden at cam1/cam3 (overview triangles below loop 13's 224k), mid-band relief on.
4. Gates G1–G4 green, zero console errors, initial ≤ 5 MB, draw calls ≤ 60, floating 0.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 85 (+1 vs 84): site 25, brick 15, visual 14, web 16, code 15. Visual reviewed by a separate Evaluator
agent (state/eval_visual_14.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1788, floating 0,
glb 1.33 MB, initial 2.95 MB, 51 draw calls at the overviews (was 53), overview tris 186,754 (was 224,222).
Sky light: HemisphereLight sky colour = cosine-weighted average of the lighting.sky gradient, intensity π
(three divides hemisphere irradiance by π). eval/colour_match.py (state/colour_match_14.json): tower cam2
region mean abs diff viewer vs Cycles 26.7 → 11.3/255; orange (139,87,36) vs Cycles (134,74,12), dark share
46 % → 0 %.
Stud LOD (web/studlod.js, layout.stud_lod): per zone, camera distance to the zone's brick bounds with 10 %
hysteresis; near < 40 m stud instancers drawn; mid < 150 m stud instancers hidden and the brick shader tilts
normals on each stud rim from the brick-local stud grid (fwidth fade below a pixel); far flat tops × 0.94.
window.__metrics.lod + features.lod; probe.js records lod_by_camera. New detail camera detail_tower_mid (~46 m).
Per camera: cam1/cam3 0 studs, 186,754 tris; cam2 808 studs; detail_orange 294; detail_tower_mid relief on.
Acceptance: 1 FALSE (orange G +13, B +25 over the 12 limit; dark share passes), 2 TRUE, 3 TRUE, 4 TRUE.
Decision: KEEP (gates pass, score > last_kept). Best refreshed (85).
Left: orange per-channel drift with the light level now matched points at the tone mapper (three AgX vs
Blender 5 AgX), P4. Merged far hull not built (bricks are already instanced; far band = flat tops).
