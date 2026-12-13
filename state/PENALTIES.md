# Penalties after loop 11 (Evaluator)

I gave visual **13/25** (unchanged). `python3 -I eval/run_eval.py --loop 11 --visual state/eval_visual_11.json` gives **score=84**, with parts site 25, brick 15, visual 13, web 16 and code 15. G1–G4 pass, ip_hits is 0, layout checks pass and console errors are 0. The build has bricks 1014 and floating_bricks 0. The web budget is bought back: glb_mb is 1.65 and initial_mb is 3.26 of 10 MB (was 9.62), so 6.7 MB of headroom is left. The viewer draws 42 calls and 205k tris. The coasters are 98.8k tris, up from finer sampling. Frame time is 105.7 ms at load and 28.3 ms at the end (loop 10: 112.9 and 29.4). G4 visual PASS. Every image is near-identical to best, the ride cars are plain boxes, and there are no logos, lettering or figures. The tower diff vs best/cam2 is 0.039/255 over x235-415 y35-335.

Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE, 5 TRUE.
- Check 1: initial_mb is 3.259. KHR_mesh_quantization and EXT_meshopt_compression are both used and required. All 19 meshes have POSITION int16-normalized and NORMAL int8-normalized, the draw calls are 42, and the tower diff is 0.039/255.
- Check 2: I recomputed these from the decoded GLB. The rail ring spacing is at most 0.906 / 0.888 / 0.864 m on z06 / z07 / z10, and z11 is ≤ 0.88 (build), with clean rings everywhere except its folded cusp ring. The worst tie-top-to-rail-bottom gap is 0.024 m (z06 at (−203.5, 157.1)). The limits are 1.2 m and 0.03 m.
- Check 3: the box voxelizes to 240/240 cells, and the r = 2 m sphere has a volume error of 0.15%. I reran engine_selftest and got identical numbers. The bench gives 477 bricks at about 13k bricks/s.
- Check 4: count_floating_bricks walks upward (z+1) only. The hanging-brick negative test counts 1 floating, and the tower has 1014 bricks with 0 floating.
- Check 5: G1–G4 are green and console_errors is [].

Fixed and dropped since loop 10:
- The web budget gate risk (old rank 2) is closed. The quantized + meshopt GLB brings initial_mb from 9.62 to 3.26, and the images show no visible quantization artefacts (full-frame diffs ≤ 0.12/255).
- Coaster residue (a) and (b) are closed, from old rank 1.
  - Ring spacing is now ≤ 0.906 m on both rails.
  - Ties are track-frame boxes whose tops sit within 0.024 m of the rail bottoms on the z06 steep section. Loop 10 measured 0.049–0.067 m there.
- Upward-only grounding with a negative test (old rank 9) is closed.
- Code measurement (old rank 7) is narrowed: rail spacing and tie seating are now measured from the built rings and tie vertices.

Ranked by points lost ÷ effort (S≈1, M≈3, L≈8).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 1 | Coaster residue. (c) Offset-line cusp: coaster_z11's inner rail folds at (140.2, −205.4), where one ring's vertices scatter and the rail turns about 90° between rings 0.5 m apart. z06 also has 30–33° turns at (−132.7, 212.5). (d) The Cycles Garden Loop still reads as a picket fence (cam1 x430-480 y150-170; cam3 x250-350 y215-245). New: rail tubes are wound inward, and their normals point into the tube (hidden only because every material is doubleSided) | Clamp the curve radius to ≥ 2× half-gauge in the spline (or smooth the offset line). Thin or darken the Garden Loop supports. Reverse the ring order in rides.tube() | S | P1 / P3 |
| 2 | Visual + web | 1 | Viewer aliasing. There is a hotel glazing checker (viewer_cam1 x400-620 y130-170). Coaster lines break into dots in the overviews (viewer_cam1 x400-480 y215-245; viewer_cam3 x240-350 y215-245). The black coping reads as a hard stroke at distance (viewer_cam3 x100-140 y175-220) | Use a mipmapped stripe texture for glazing, a minimum screen width for rails and kerbs, and a dark-brown coping in the viewer | S | P1 / P5 |
| 3 | Visual | 1 | Zone kerbs: hard dark strokes on the outer rim (cam2 x410-640 y215-245), and floating dashes on the hillside in the tour (viewer_tour_30 x290-630 y150-190) | Edge only the interior dividers. Conform the kerb to the mesh, or give it polygonOffset and a distance fade | S | P1 |
| 4 | Web | 1 | Tour and hotspot UX. 11 numbered discs crowd the overviews and sit on the coasters (viewer_cam1 x225-500 y145-225). The zone pole stands centred on the path (viewer_tour_97 x318-322 y135-222) | Hide markers in Orbit beyond a distance, offset them off coaster footprints, and offset the pole from the path | S | P1 / P5 |
| 5 | Visual | 1 | The flower field is a flat, hard-edged striped rug (cam1 x410-630 y100-135). hotel_b's sky-tone plinth makes the slab hover (cam2 x13-110 y215-232). The forecourt stops dead 0.45 m past the hedge, and the promenade cusp remains (cam2 x86-90 y280-284) | Contour, jitter and mute the bands. Give the plinth a darker base. Fade the forecourt into an apron. Run one Chaikin pass on the promenade | S | P1 |
| 6 | Code | 1 | Some measurements are still made by construction. Terrace flatness is exactly 0.0, support_base_err_m is 0.1 by construction, ride speed has a floor of 2.5 m/s, and forecourt_spoke_gap_m and gate_width_m are written values. layout_checks don't test the gate, the hedge gap or the coaster rail/tie rules | Measure them from the exported GLB and move them into layout_checks (including rail spacing and tie gaps) | S | P1 / P2 |
| 7 | Web | 1 | The viewer casts no shadow (viewer_cam2 x0-240 y315-345 vs the cam2 tower shadow), and the coaster supports cast none either (viewer_ride_1_45 x290-640 y190-320) | Directional-light shadow map scoped to the site | S | P4 / P5 |
| 8 | Brick | 0 (risk to brick 15) | The hollow shell + packer leaves 173 of 477 bricks floating on the sphere benchmark (36%, strict upward check). The 2-cell shell rings on shallow overhangs don't overlap the layer below. Any voxelized form with overhangs will break floating_bricks = 0 | In hollow_shell, thicken the shell where a layer's ring doesn't overlap the one below (or add support/corbel cells), and assert bench_floating == 0 in the self-test | M | P2 |
| 9 | Visual | 3 | Terraces read as flat lighter wedges with no risers, so the 24 m level range doesn't read (cam1 x180-570 y150-245) | A darker riser colour on the blend bands now; brick retaining walls in P3 | M | P1 / P3 |
| 10 | Visual | 3 | The ground is untextured vertex-colour mottle everywhere, including close up (viewer_ride_1_45 x0-640 y200-360) | Baseplate/stud-grid grass: procedural in Cycles, a tiled texture in the viewer | M | P4 |
| 11 | Visual + brick | 3 | Bricks read as matte, with no gloss, bevel catch-light or seam AO (cam2 x240-410 y130-330) | ABS material factory (roughness about 0.25, clearcoat, bevel/normal trick, seam AO), matched in three.js. Keep the tower's colours and scale | M | P4 |
| 12 | Site fidelity + visual | 2 | The park reads as a plate on a flat field, with a ridge line across the surround (cam1 x175-570 y185-250). The coast is a straight tan slab (cam1 x400-640 y45-90) | Blend the terrace skirt into the surround, model a coast strip (road + beach) and exaggerate the west fall | M | P1 |
| 13 | Web | 4 | No hotspot panoramas | Cycles equirect panos per hotspot, listed in web/config.json, with a pano viewer on card click | L | P6 |
| 14 | Site fidelity | 2 | Schematic, near-circular footprint with a radial pie layout | Replace it with a parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
| 15 | Web + brick | rubric | No per-zone instanced export, stud LOD or LOD switch | Brick engine instancing + stud LOD, then the viewer LOD switch | L | P2 / P5 |
