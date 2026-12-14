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
