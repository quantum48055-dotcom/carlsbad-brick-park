# Loop 03 · P0 Foundation — walking skeleton

## Objective (Teacher)
Walking skeleton end to end: a procedural hillside terrain tile built from `layout.terrain` (ramp,
hills, seeded value noise, lagoon basin, a graded pad) with a coarse surround that falls to the
Pacific plane at `ocean.edge_x`, plus ONE brickified test form (an original clock-tower massing on the
z01 Arrival Terrace pad): voxelize → 2-cell hollow shell → greedy pack (2×4, 2×2, 1×4, 1×2, 1×1,
orientation alternating per layer) → seeded colour jitter → structure check. Build → GLB → viewer →
scored, with one preview camera aimed at the test form.
Cheap wins folded in (PENALTIES 5, 7, 8): sky gradient + ground roughness/specular from data,
used by both Cycles and three.js; cameras framed on the site and on the test form.

## Acceptance checks
1. build_metrics: terrain tris > 10 000, bricks > 300, floating_bricks = 0, brickify reports
   staggered = true with aligned-seam ratio ≤ 0.30, and every brick has a stud overlap below
   (or sits on layer 0).
2. Clean build + eval green (G1–G4); GLB initial load ≤ 10 MB, draw calls ≤ 150.
3. Sky colours and ground roughness/specular come from data/lighting.json + data/palette.json in
   both render/preview.py and web/main.js (no hardcoded sky hex left in either).
4. cam2 shows the test form filling a meaningful part of the frame in both Cycles and the viewer;
   cam1/cam3 show terrain relief, horizon and ocean, not a tile in a void.

## Student budget
≤ 25 min. Zones/paths/water bodies/massing build-out stays in P1.
