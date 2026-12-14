# Loop 12 · P2 Brick engine — overhang support + first voxelized original form

## Objective (Teacher)
PENALTIES rank 8 (risk to brick 15): the hollow shell + packer leaves 173/477 bricks floating on the sphere
bench under the strict upward check. Add a support pass to the engine: pack, find floating bricks, add cells
directly under them (inside the solid first, so the outside look is unchanged; a stepped exterior corbel
only when no solid cell is below), repack, repeat until nothing floats. Then build the first original form
from meshes: a giant brick orange on a whitewashed plinth for z02 Citrus Grove Village (its own theme
line), modelled as bpy meshes, read back with mesh_triangles(), voxelized, shelled, supported and packed,
placed off the path beside the z02 hotspot. The loop 3 tower stays byte-for-byte the same (owner-approved
look and scale; the support pass is a no-op when nothing floats).

## Acceptance checks
1. Self-test: bench sphere (r = 2 m, voxelize → shell → support → pack) reports bench_floating = 0, and
   engine_selftest.pass now also requires it.
2. Orange form: built from mesh_triangles() of bpy mesh objects; ≥ 300 bricks, floating 0, aligned-seam
   ratio ≤ 0.3, studs only where the cell above is outside the solid; support cells reported
   (interior vs exterior corbel).
3. Placement: orange footprint inside z02, ≥ 3 m from every path edge and ≥ 6 m from the tour line
   (measured in the build, reported in steps.brickify.forms).
4. Tower unchanged: bricks 1014, floating 0; tower region diff vs best/cam2 ≤ 2/255.
5. Gates G1–G4 green, zero console errors, initial_mb ≤ 7.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 84 (±0 vs 84): site 25, brick 15, visual 13, web 16, code 15. Visual reviewed by a separate
Evaluator agent (state/eval_visual_12.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1763
(tower 1014 + orange 749), floating 0, initial 3.50 MB, 43 draw calls, 224,874 tris, tower diff 0.041/255.
Engine: support_and_pack() packs, finds floating bricks, adds solid cells under them (or inward in the
layer, or a stepped corbel as a last step), repacks until nothing floats; a no-op for the tower. Mesh forms
pack "wide" (16 base variants incl. reversed scans and joint-bridging, 16 seeded shape priorities, merging
of bricks across stacked seams); the tower keeps its 4-variant pack, so it is unchanged.
Form: z02_giant_orange (layout.brick_forms): white drum + tan cap + dark-green cup + orange body + stem +
leaf as bpy meshes → mesh_triangles() → voxelize → shell → support → pack. New detail camera
(layout.detail_cameras) renders detail_orange.png and viewer_detail_orange.png (extra, not scored cameras).
Acceptance: 1 TRUE (bench 0 floating), 2 TRUE (749 bricks, 0 floating, seams 0.295), 3 TRUE (path edge
4.01 m, tour 7.51 m, in z02), 4 TRUE, 5 TRUE.
Decision: KEEP (gates pass, score ≥ last_kept − 5, acceptance passes). Best unchanged (not higher).
Costs: bench throughput ~13k → ~2.2k bricks/s (repacking); orange seam ratio is close to the 0.3 limit.
