# Loop 11 · P2 Brick engine (first loop) — buy back web budget, coaster residue, mesh voxelizer

## Objective (Teacher)
P2 starts, but the web budget comes first (initial 9.62/10 MB; going over zeroes the score).
Quantize positions (16-bit) and normals (8-bit) with KHR_mesh_quantization in the gltf-transform step.
Then close PENALTIES rank 1 (a, b): sample the coaster centre line finely enough that both rails stay
≤ 1.2 m between rings, and build ties as boxes in the track frame so their tops sit on the rail bottoms
on slopes. Then start the brick builder: a mesh voxelizer (closed triangle mesh → voxel cells at stud
pitch × brick height by column parity), an upward-only grounding check (PENALTIES rank 9) with a
negative test, and a bricks/s benchmark. The scene's bricks stay the approved loop 3 tower (look and
scale unchanged; owner-approved baseline).

## Acceptance checks
1. Web: initial_mb ≤ 7.0, KHR_mesh_quantization declared with POSITION int16 and NORMAL int8 on the
   meshes; draw calls ≤ 150; tower region diff vs best/cam2 ≤ 2/255.
2. Rides: on every coaster, both rails' ring spacing ≤ 1.2 m and every tie's top within 0.03 m of the
   rail bottoms (measured from the built vertices, reported in steps.rides).
3. Voxelizer self-test (run in the build, reported in steps.brickify.selftest): an axis box voxelizes to
   exactly its expected cell count, and a sphere of r = 2 m to within 5% of its analytic volume.
4. Grounding: count_floating_bricks propagates upward only; a brick hanging under a grounded brick with
   nothing below counts as floating in the self-test; the tower stays bricks 1014, floating 0.
5. Gates G1–G4 green, zero console errors.

## Student budget
≤ 25 min.

## Result (Evaluator + decide)
Score 84 (±0 vs 84): site 25, brick 15, visual 13, web 16, code 15. Gates G1–G4 pass, 0 console errors,
bricks 1014, floating 0 (now upward-only), initial 3.26 MB (was 9.62), 42 draw calls, 204,938 tris,
tower diff 0.039/255. The Student went one step past check 1: meshopt compression (level medium) on top
of the quantization, decoded in the viewer by three's MeshoptDecoder; POSITION/NORMAL are expanded back
to float32 after load because software WebGL draws normalized-int vertices on a slow path (frame time
went 28 → 47 ms with them; 28 ms again after expanding).
Acceptance: 1 TRUE (3.26 MB, int16/int8, 42 calls), 2 TRUE (rails ≤ 0.906 m, worst tie gap 0.024 m),
3 TRUE (box 240/240, sphere vol err 0.15%), 4 TRUE (hanging test 1 floating; tower 0), 5 TRUE.
Decision: KEEP (gates pass, score ≥ last_kept − 5, acceptance passes). Best unchanged (not higher).
Bench: voxelize → shell → pack of the r = 2 m sphere gives 477 bricks at ~13k bricks/s, but 173 float
under the strict upward check (overhangs need support) — first item for loop 12's brick work.
