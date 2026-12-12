# Penalties after loop 01 (Evaluator)

Recorded score after re-run: **25** (site 3, brick 0, visual 3, web 4, code 15). The stale G4 result (rank 1) and the Cycles sun azimuth bug (rank 6) were fixed in loop 01 after review and are removed below.
Ranked by points lost ÷ effort (S≈1, M≈3, L≈8).

| rank | category | points lost | issue | fix (one line) | effort | phase that fixes it |
|---|---|---|---|---|---|---|
| 1 | Brick craft | 10 | No bricks at all (bricks=0) | L3 walking skeleton: one brickified test form with floating_bricks=0 and staggered seams reported in build_metrics | M | P0 (L3) → P2 |
| 2 | Visual + code | 3 | Sky and ground colours differ between Cycles and three.js (grey vs #9cc3e6 sky, darker viewer ground). Both sky colours are hardcoded. | Put the sky colour and exposure in lighting.json and read them in render/preview.py and web/main.js | S | P0 now (refined in P4) |
| 3 | Site fidelity + visual | 10 | Flat 2-tri tile floating in a void: no terrain, horizon or Pacific to the west | Procedural coastal hillside (elevation services refused, see BLOCKERS) plus an ocean plane to the west | M | P0 (L3) / P1 |
| 4 | Web experience | 8 | No tour path and no hotspots (splines.tour empty, no zone hotspots) | Add tour points in splines.json, a tour camera in main.js and hotspot cards from zones.json | M | P5 (tour stub possible in P1) |
| 5 | Visual | 2 | Specular blowout on the ground: cam1 left half, viewer_cam2 centre-right | Grass roughness about 0.9, specular about 0.2, set from palette.json | S | P0 now / P4 |
| 6 | Visual | 2 | Cameras don't frame the site. In cam3 the tile is cropped N–S. The marker is out of frame in cam2 and cam3 and about 6 px in cam1. | Fit cam3 lens/height to extent_m and aim at least one camera at the test form | S | P0 (L3) |
| 7 | Code health | 2 | Constants not data-driven (ground roughness in terrain.py, sky colours). load_json is duplicated in common.py and preview.py. ERROR Draco/meshopt noise in build.log. | Move constants to data/*.json, share one loader, filter the known pip-bpy ERROR lines | S | P0 / P8 |
| 8 | Site fidelity | 15 | No zones (11 boundaries), paths, water, massing or coaster footprints per layout.json | P1 site build-out from layout.json / zones.json / splines.json | L | P1 |
| 9 | Visual | 13 | No ABS-plastic look, no scale cues, no AO or shadows in the viewer | Material factory, AO bake, viewer shadows, AgX parity | L | P4 |
| 10 | Web + brick | 13 | No ride mode, panos or LOD switch (8). No full brick engine: shells, greedy packing, stud LOD (5). | Build the brick engine, then the ride/pano/LOD features | L | P2 / P5 / P6 |
