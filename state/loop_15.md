# Loop 15 · P2 Brick engine — viewer display transform = Blender's (+ per-zone build benchmark)

## Objective (Teacher)
PENALTIES rank 1 (orange viewer lighter/yellower than Cycles; light level already matched in loop 14).
Measured first: three's AgXToneMapping vs Blender 5.3 AgX (look None) on a 17³ grid of linear inputs
differs by 9.1/255 mean, 56 max (three lifts mid greys ~+10 and desaturates oranges/greens). An analytic
refit of three's AgX structure only reaches 2.4 mean / 19 max. So the viewer gets Blender's own transform
as a 33³ log2-shaped 3D LUT sampled from bpy (scripts/gen_view_lut.py → web/assets/view_lut.bin, spec in
lighting.viewer_lut), applied through THREE.CustomToneMapping with one shared sampler3D uniform.
Then, the P2 benchmark: build time and bricks/s and triangles per zone into metrics.
Keep loop 3's tower look and scale (owner-approved).

## Acceptance checks
1. LUT vs Blender on 6,000 random scene values: mean abs ≤ 1/255, p99 ≤ 3/255.
2. Orange region (viewer_detail_orange x240-400 y120-210) within 12/255 per channel of Cycles
   (loop 14: G +13, B +25); tower cam2 mean abs diff ≤ loop 14's 11.3.
3. metrics.json carries per zone: bricks, studs, triangles, engine and total seconds, bricks/s.
4. Gates G1–G4 green, zero console errors, initial ≤ 5 MB, draw calls ≤ 60, floating 0, textures not
   multiplied by the LUT (one GPU texture).

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 86 (+1 vs 85): site 25, brick 15, visual 15, web 16, code 15. Visual reviewed by a separate Evaluator
agent (state/eval_visual_15.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1788, floating 0,
glb 1.33 MB, initial 3.10 MB, 51 draw calls, 14 textures (one shared LUT).
Display transform: scripts/gen_view_lut.py samples Blender 5.3.1's AgX (look None) into a 33³ RGBA8 LUT
(web/assets/view_lut.bin, 144 KB); web/tonemap.js applies it as CustomToneMapping with one shared sampler3D
uniform injected at compile time. LUT vs Blender: mean 0.31/255, p99 2.16, max 8.4 (three's AgX was 9.1 mean).
Sky dome gradient now per pixel (cam2 sky 0.4/255 from Cycles). Ambient: lighting.viewer_ambient =
'environment' — PMREM of the sky gradient above the horizon and the lawn bounce below
(albedo × (sun + sky) / π), replacing the HemisphereLight, so bricks get the sky's glossy reflection.
eval/colour_match.py (state/colour_match_15.json): tower 11.3 → 7.7; orange (+4.5, +11.2, +5.1) vs loop 14
(+5.2, +13, +24.6). Per-zone benchmark in build metrics (brickify.zone_bench): z01 1,014 bricks 0.21 s
(4,852 bricks/s, 39 tris/brick); z02 774 bricks 17.9 s (43 bricks/s, 25 tris/brick) — support pass dominates.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE. Decision: KEEP (gates pass, score > last_kept). Best refreshed (86).
Left: viewer sea too dark/navy (new, −1); software frame time ~321 → ~375-405 ms with the environment light.
Run paused ~06:40–11:00Z at the usage limit (lock refreshed on resume).
