# Loop 13 · P2 Brick engine — per-zone instanced export with per-brick colour (+ orange plinth fix)

## Objective (Teacher)
PENALTIES rank 17 (rubric: "no per-zone instanced export"). Replace the merged vertex-coloured brick meshes
with one instanced mesh per brick shape per zone plus one stud instancer per zone: Blender builds linked
duplicates (one shared mesh per shape, per-object colour read by the material through Object Info), the glTF
exporter writes EXT_mesh_gpu_instancing, and a gltf-transform step adds a per-instance _COLOR_0 that
three.js GLTFLoader turns into InstancedMesh.instanceColor. Cheap first (PENALTIES rank 4): support/corbel
cells take the colour of the part they rest on, and the orange's tan cap no longer overhangs the white drum,
so the plinth loses its tan leg. Stud LOD is next loop. Loop 3's tower look and scale stay as approved.

## Acceptance checks
1. park.glb holds EXT_mesh_gpu_instancing nodes for every brick body shape and the studs in z01 and z02,
   each with a _COLOR_0 per instance; no merged *_bricks mesh is left; instance count = bricks + studs.
2. Tower unchanged: 1014 bricks, 0 floating; Cycles tower diff vs best/cam2 ≤ 2/255; viewer cam2 tower
   region diff vs loop 12 viewer_cam2 ≤ 3/255 (colour now per instance).
3. Orange: 0 floating, aligned-seam ratio ≤ 0.3, and no tan cells below the cap layer (no tan leg).
4. Gates G1–G4 green, zero console errors, initial ≤ 5 MB, draw calls ≤ 60.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 84 (±0 vs 84): site 25, brick 15, visual 13, web 16, code 15. Visual reviewed by a separate Evaluator
agent (state/eval_visual_13.json). Gates G1–G4 pass, 0 console errors, ip_hits 0, bricks 1788 (tower 1014 +
orange 774), floating 0, glb 1.33 MB (was 1.89), initial 2.94 MB, 53 draw calls (was 43), 224,222 tris.
Engine: bricks_instances() builds linked duplicates (one shared mesh per brick shape, one stud mesh, colour on
each object via Object Info and a brick_rgb custom prop); export_extras carries the colour to the raw GLB, and
scripts/instance_bricks.mjs folds each (zone, shape) group into one EXT_mesh_gpu_instancing node with a float
_COLOR_0 (three.js: InstancedMesh.instanceColor). 12 instanced nodes, 2890 instances (1788 bricks + 1102 studs).
Orange: corbel cells take the colour of the part they lean on (_corbel_colour), the cap is flush with the drum
and sand-coloured; new metric colour_leak_cells (0, loop 12's form had 4).
Acceptance: 1 TRUE, 2 TRUE (tower 0.044/255 Cycles, 0.009/255 viewer), 3 TRUE, 4 TRUE.
Decision: KEEP (gates pass, score ≥ last_kept − 5, acceptance passes). Best unchanged (not higher).
Left: orange viewer colour drift (viewer ambient ≈ 1/π of the Cycles sky; PENALTIES rank 3).
