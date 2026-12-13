# Penalties after loop 04 (Evaluator)

`python3 -I eval/run_eval.py --loop 4 --visual state/eval_visual_04.json` gives **60**: site 16, brick 15, visual 10, web 4, code 15. G1–G4 ok, ip_hits 0, layout ok, camera coverage 100 % on all 3 cameras. G4 visual PASS (11 images, no text, logos, figures or look-alikes).
Fixed and dropped since loop 03: cam3 top-down (now oblique toward the Pacific, horizon in frame), the void wedge (far ground ring + wider ocean), ocean colour parity (viewer water reflects the sky: Δ (7,7,9)/255), no pads/paths/lagoon water (11 terraces, path ring + entrance spoke, lagoon surface). Scorer now credits a site layer only when the step's count matches the data.
Acceptance 1–5 all pass. Ranked by points lost ÷ effort (S≈1, M≈3, L≈8).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 2 | Zone edging ribbons read as debug overlays; outer-rim parts jut over the surround (cam3 x440-500 y165-200; cam1 x500-570 y185-200) | Drop the coloured edging or neutralise it to a kerb tone and clip to the terrace's flat interior | S | P1 (loop 5) |
| 2 | Visual | 2 | Ocean is nearly sky grey (cam1 x0-400 y15-75: 155,167,178 vs sky 178,186,191); parity reached by both being grey | Darken/saturate ocean base and lower roughness from palette.json in both renderers; re-check parity | S | P1 (loop 5) |
| 3 | Visual | 1 | Faceted terrace rims with dark triangle shading behind the tower (cam2 x190-470 y205-235) | Smooth-shade the site tile (or subdivide the blend band) | S | P1 |
| 4 | Code | 1 | Terrace flatness samples the analytic field, not the built mesh; ribbon drape height not asserted | Sample the exported tile at inner points and under ribbons, assert ribbon lift within [0, lift+0.05] m | S | P1 |
| 5 | Visual | 3 | Terraces read as flat lighter wedges; no risers, retaining walls or kerbs, so the 24 m level range doesn't read (cam1 x180-570 y150-245) | Darker riser colour on blend bands now; brick retaining walls on risers in P3 | M | P1 / P3 |
| 6 | Visual | 3 | Ground is untextured vertex-colour mottle in every overview | Baseplate/stud-grid grass material (procedural in Cycles, tiled texture in viewer) | M | P4 |
| 7 | Visual + brick | 3 | Bricks read matte: no gloss, bevel catch-light or seam AO (cam2 x240-410 y130-330); flatter in viewer | ABS material factory: roughness ~0.25, clearcoat, bevel/normal trick, seam AO, matched in three.js | M | P4 |
| 8 | Site fidelity | 4 | Massing (hotels, aquarium, water park) not built; flower-field bands not built | Generic massing blocks from layout.massing + flower bands from layout.backdrop, counts matching data | M | P1 (loop 5) |
| 9 | Site fidelity | 4 | Tour cuts through the lagoon and water-ride footprints | Route splines.tour along layout.paths (ring + spoke) | M | P1 |
| 10 | Site fidelity + visual | 2 | Park reads as a plate on a flat field; surround doesn't visibly fall to the coast; straight tan coast slab (cam1 x400-640 y45-90) | Blend terrace skirt into surround colour, model a coast strip (road + beach), lower/exaggerate the west fall | M | P1 |
| 11 | Web | 2 | Viewer: no cast shadow (viewer_cam2 x0-240 y315-345), dotted seam (viewer_cam3 x0-110 y150-220), dark hairlines on zone borders | Directional shadow map scoped to the site; polygonOffset on draped ribbons; fix tile/surround seam | M | P4 / P5 |
| 12 | Web | 8 | No tour camera or hotspot cards in the viewer, though splines.tour and zones.json hotspots exist | Tour camera + hotspot cards, verified by probe.js features | M | P5 (stub in P1) |
| 13 | Site fidelity + web | 3 | All 4 coasters are one scaled figure-8 template; tour crosses them at grade | Per-coaster parametric layouts, ≥4.5 m clearance, ≥15 m from paths | M | P1 / P3 |
| 14 | Brick + code | 1 | count_floating_bricks (build/brickify.py) counts overlap above as grounding (passes; strict check finds 0) | Propagate grounding upward only; add a negative test | S | P2 |
| 15 | Site fidelity | 2 | Schematic near-circular footprint; radial pie layout | Replace with a parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
| 16 | Web + brick | 13 | No ride mode, panos or LOD switch; no per-zone instanced export or stud LOD | Brick engine instancing + stud LOD, then ride, pano and LOD features | L | P2 / P5 / P6 |
