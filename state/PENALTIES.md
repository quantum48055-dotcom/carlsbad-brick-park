# Penalties after loop 05 (Evaluator)

`python3 -I eval/run_eval.py --loop 5 --visual state/eval_visual_05.json` gives **64** (up from 60): site 19, brick 15, visual 11, web 4, code 15. G1–G4 pass, ip_hits 0, layout checks pass, camera coverage 100 % on all 3 cameras. G4 visual PASS: 9 images checked, with no text, logos, signage, figures or look-alikes; the massing is plain blocks. The tower is unchanged vs best/cam2 (mean abs diff 0.5/255).

Fixed and dropped since loop 04:
- Debug-coloured zone ribbons: now dark-green hedge kerbs.
- Grey ocean: now blue in both renderers, B−R 65 / 93, per-channel Δ ≤ 23.
- Faceted terrace rims: the site tile is smooth-shaded.
- Massing and flower bands missing: 4 blocks and 25 bands are built, and their counts match the data.

Acceptance 1–5 all pass. Ranked by points lost ÷ effort (S≈1, M≈3, L≈8).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Web | 8 | No tour camera or hotspot cards in the viewer (main.js has none), though splines.tour and zones.json hotspots exist | Tour camera + hotspot cards, checked by probe.js features | M | P5 (stub in P1) |
| 2 | Visual + web | 2 | Viewer artifacts: water-park pools z-fight with the deck (viewer_cam1 x180-285 y148-168), hotel glazing aliases to a checker and flower stripes to moire (viewer_cam1 x400-630 y100-165), dotted tile/surround seam (viewer_cam1 x0-400 y130-195; viewer_cam3 x0-110 y150-220) | Lift the pools 0.05–0.1 m or use polygonOffset; turn on MSAA or widen the glazing bands; weld the tile/surround seam (T-junctions) | S | P1 |
| 3 | Web + brick | 13 | No ride mode, panos or LOD switch; no per-zone instanced export or stud LOD | Brick engine instancing + stud LOD, then ride, pano and LOD features | L | P2 / P5 / P6 |
| 4 | Site fidelity | 4 | Tour still cuts through the lagoon (6/240 samples inside its outline) and the water-ride footprints | Route splines.tour along layout.paths (ring + spoke) | M | P1 |
| 5 | Visual | 1 | Flower field reads as a flat, hard-edged striped rug, not hillside contour bands (cam1 x410-630 y100-135; slope_deg unused). hotel_b's blank sky-tone plinth makes the slab look like it hovers (cam2 x13-110 y215-232) | Follow contours or tilt the bands by slope_deg, jitter the edges, mute the colours; darker plinth tone or glazing carried down the downhill face | S | P1 |
| 6 | Visual | 1 | Zone kerbs still show as hard dark strokes on the outer rim, cutting across the far hillside (cam2 x410-640 y215-245) | Edge only the interior zone dividers, or fade the kerb into the blend band | S | P1 |
| 7 | Code | 1 | Terrace flatness is still exactly 0.0 (the analytic field); flora and massing grounding use the analytic envelope, not the exported mesh (flora lift vs raw up to 1.595 m) | Sample the exported GLB under terraces, kerbs, bands and massing bases; assert the lift range | S | P1 |
| 8 | Web | 1 | Viewer casts no shadow (viewer_cam2 x0-240 y315-345 vs the cam2 tower shadow) | Directional-light shadow map scoped to the site | S | P4 / P5 |
| 9 | Brick + code | 1 | count_floating_bricks (build/brickify.py) also propagates grounding downward, through overlap with a brick above (passes; a strict check finds 0) | Propagate grounding upward only; add a negative test | S | P2 |
| 10 | Visual | 3 | Terraces read as flat lighter wedges; no risers, retaining walls or kerbs, so the 24 m level range doesn't read (cam1 x180-570 y150-245) | Darker riser colour on the blend bands now; brick retaining walls on risers in P3 | M | P1 / P3 |
| 11 | Visual | 3 | Ground is untextured vertex-colour mottle in every overview | Baseplate/stud-grid grass material (procedural in Cycles, tiled texture in the viewer) | M | P4 |
| 12 | Visual + brick | 3 | Bricks read as matte: no gloss, bevel catch-light or seam AO (cam2 x240-410 y130-330); flatter still in the viewer | ABS material factory: roughness ~0.25, clearcoat, bevel/normal trick, seam AO, matched in three.js | M | P4 |
| 13 | Site fidelity + web | 3 | All 4 coasters are one scaled figure-8 template; the tour crosses them at grade | Per-coaster parametric layouts, ≥4.5 m clearance, ≥15 m from paths | M | P1 / P3 |
| 14 | Site fidelity + visual | 2 | Park reads as a plate on a flat field; the surround doesn't visibly fall to the coast; the coast is a straight tan slab (cam1 x400-640 y45-90); a light ridge line crosses the surround (cam1 x380-640 y260-360) | Blend the terrace skirt into the surround colour, model a coast strip (road + beach), lower or exaggerate the west fall | M | P1 |
| 15 | Site fidelity | 2 | Schematic near-circular footprint; radial pie layout | Replace with a parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
