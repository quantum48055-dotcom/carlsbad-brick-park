# Loop 26 · P4 (pulled forward at the loop 25 re-plan; owner: "Go with your plan") — glossy ABS bricks in both renderers

## Objective (Teacher)
Penalty rank 1 (-3, carried since loop 17): bricks read matte and chalky in Cycles and the viewer. The palette
already asks for roughness 0.18, so the missing gloss is not the base roughness: there is no clear coat (no sharp
second lobe for the sun and sky), every brick edge is a knife edge (no bevel catch-light), and the seams carry no
contact shadow. One objective: an ABS plastic look driven by palette.material, matched in Cycles and three.js:
  - Cycles: Principled coat (weight, roughness, IOR 1.5), Bevel node normal (radius = bevel_m) on base and coat,
    seam AO (AO node, distance = seam_ao.distance_m) darkening the base colour by seam_ao.strength.
  - three.js: brick bodies and studs become MeshPhysicalMaterial with clearcoat; the body shader bends the normal
    within bevel_m of each box edge (object space, faded once the bevel is sub-pixel) and darkens side faces near the
    top and bottom seams by the same seam_ao numbers. Stud relief LOD unchanged.
Keep loop 3's tower colours and scale (owner-approved): base colours, jitter and geometry unchanged.

## Acceptance checks
1. Both renderers read the same palette.material numbers (coat, coat_roughness, bevel_m, seam_ao); no hard-coded
   duplicates.
2. Brick specular: in detail_orange and detail_market (Cycles) and their viewer twins, the 99th-percentile luminance
   on brick pixels rises, while median brick colour moves <= 6/255 (colours stay the approved ones).
3. The separate Evaluator credits back at least 1 of the -3 matte-ABS deduction and sees no new artifacts
   (sparkle, black edges, aliasing) in either renderer.
4. Gates G1-G4 green, 0 console errors; bricks 9637 and floating 0 unchanged; build <= 60 s; draw calls and tris
   unchanged (shader-only change in the viewer).

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 91 (last_kept 90, new best): site 25, brick 15, visual 20, web 16, code 15. Visual by a separate Evaluator
agent (state/eval_visual_26.json; pass 1 in state/eval_visual_26_pass1.json). Gates G1-G4 pass, 0 console errors,
ip_hits 0, bricks 9637 (unchanged), floating 0, glb 1.69 MB, initial 3.53 MB, 71 draw calls, 281k tris (unchanged),
build 49.7 s.
Built: build/materials.py abs_plastic (Principled coat weight/roughness/IOR, Bevel node normal on base + coat, AO
node seam shadow multiplying the Object Info colour), applied to the shared brick_abs material; web/abs.js
(MeshPhysicalMaterial with clearcoat for bodies and studs; body shader bends the normal within bevel_m of each box
edge, faded out below ~1 px, and darkens side faces near the top/bottom seam); studlod.js reliefMaterial now builds on
it. palette.material holds every number (roughness 0.18, coat 0.25, coat_roughness 0.08, bevel_m 0.02, seam_ao 0.05 m
x 0.35). New close camera detail_abs (z05 market stalls) for the brick finish.
Pass 1 (coat 1.0, coat roughness 0.04, viewer bevel widened to one pixel): visual 18, total 89. Edge catch-light
earned +1, but the strong coat laid a pale sky veil on sky-facing colours (cam2 red roof (152,48,46) -> (152,67,70),
detail_orange body blue +16) and the viewer drew mid-range edges as broken 1 px dashes (-1 each). Pass 2 lowered the
coat to 0.25 / 0.08 and fades the viewer bevel out below a pixel: veil down to about a third (detail_orange body
blue +5, cam2 roof saturation 0.70 -> 0.64), dashes gone, matte ABS -3 -> -2.
Acceptance: 1 TRUE (one palette.material block read by both), 2 FALSE (median colour moves <= 6/255, but brick p99
luminance rises only in Cycles detail_orange; detail_market and the viewer are flat), 3 TRUE (Evaluator +1, no new
artifacts), 4 TRUE (gates, 9637 bricks, 0 floating, 49.7 s, draw calls and tris unchanged).
Decision: KEEP (gates pass, score 91 > last_kept 90).
Learned: at preview scale a strong clear coat reads as a sky veil, not gloss; the catch-light is what reads. The face
gloss still missing needs a visible sun highlight from the base specular. viewer_ride_0_30, viewer_ride_1_45 and
viewer_tour_30 were not recaptured by the probe (byte-identical to best): check probe.js.
