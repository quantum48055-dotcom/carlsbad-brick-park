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
