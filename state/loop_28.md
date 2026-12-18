# Loop 28 · P4 (loop 25 re-plan; owner: "Go with your plan") — coast and flower field

## Objective (Teacher)
Penalty ranks 1 and 2 (-1 each), both landscape: the coast reads as a straight tan slab (cam1 x420-640 y50-90) and the
flower field as a flat striped rug (cam1 x410-630 y100-135). Cause of the slab: the far ground ring has no nodes between
the surround's min_x and max_x, so north of the surround one 4.3 km cell blends sand to tan and cuts a straight diagonal
waterline. One objective, data-driven (layout.water.ocean.beach + layout.backdrop.flower_bands):
  - coast: far ring filled at a bounded cell size; coastline wobbles along y (seeded noise); low dune ridge behind the
    beach; ground colour by distance to the wobbling waterline: darker wet sand at the water, dry sand, then grass;
    extra x nodes in a band around the coast so the beach is resolved
  - flower field: each band becomes raised rows (crest over furrow) with a soil strip between beds, band edges jittered
    along x, one north-south farm track through the middle
  - new detail_field camera (field rows in front, coast behind)
Park ground, zones and bricks untouched (raw_height inside the site does not depend on the coast).

## Acceptance checks
1. Far ring: no cell wider than 150 m in x inside the surround's x range; built waterline (z = 0 crossing) varies by
   >= 60 m in x along y in [-1800, 1800].
2. Wet sand band exists at the waterline and is >= 15 % darker in luminance than dry sand; the separate Evaluator
   credits back the coast -1 (cam1 x420-640 y50-90) with no new artifacts (z-fighting with the ocean, spikes).
3. Flower rows: crest lift >= 0.5 m over furrow, band edges jitter >= 3 m peak-to-peak, soil strips between beds; the
   separate Evaluator credits back the flat-rug -1.
4. Gates G1-G4 green, 0 console errors; bricks 9637 and floating 0 unchanged; build <= 65 s; initial load <= 4.0 MB;
   draw calls <= 72.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 94 (last_kept 93, new best): site 25, brick 15, visual 23, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_28.json, pass 2). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 9637 (unchanged), floating 0,
glb 1.72 MB, initial 3.57 MB, 71 draw calls, 323k tris, build 49.9 s.
Built: build/terrain.py coast_line_x (waterline wobble from layout.water.ocean.beach), dune_lift, ground colour by distance to
the waterline (wet sand x palette.ground.wet_sand_shade, 33% darker luminance; dry sand to past the dune; ragged edge into the
grass), coast_nodes (12.5 m x nodes across the coast band), steeper underwater slope 0.25; far ring reuses the surround's edge
nodes (far_ring.fill_inner) and tucks one cell under the surround, loose hole vertices dropped; surround and far ring
smooth-shaded. build/flora.py rewritten: beds of 3 raised rows (crest 0.52 m over furrow, foliage-dark furrows), soil strips
between beds, band edges wander 4.7 m pp; smooth-shaded. New camera detail_field.
Pass 1 (visual 22): viewer pale dashes below the horizon (shared-edge cracks between surround and far ring) and a dark seam
across the field (the sunken farm track). Fixed by the tuck-under and dropping the track; pass 2 credits the coast.
First build had flat-shaded new meshes: GLB 2.83 MB, initial 4.68 MB; smooth shading brought it back to 1.72 / 3.57 MB.
Acceptance: 1 TRUE (no far-ring cell wider than 50 m inside the surround x range; waterline varies 101 m), 2 TRUE (wet sand 33%
darker as built; Evaluator +1 for the coast, no new artifacts; the band is too thin to see at preview scale), 3 FALSE (rows,
soil strips and 4.7 m edge jitter built and seen in detail_field, but the Evaluator gives no credit at cam1 distance),
4 TRUE (gates, 9637 bricks, 0 floating, 49.9 s, 3.57 MB, 71 draw calls).
Decision: KEEP (gates pass, score 94 > last_kept 93).
