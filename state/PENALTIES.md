# Penalties after loop 14 (Evaluator)

I gave visual **14/25** (+1; a separate Evaluator agent reviewed the images, state/eval_visual_14.json).
`python3 -I eval/run_eval.py --loop 14 --visual state/eval_visual_14.json` gives **score=85**: site 25,
brick 15, visual 14, web 16, code 15. G1–G4 pass, ip_hits 0, console errors 0. bricks 1788, floating 0.
glb 1.33 MB, initial 2.95 of 10 MB, 51 draw calls, overview 187k tris (was 224k). Cycles images byte-identical
to loop 13. Tower viewer vs Cycles 11.3/255 (was 26.7).

Acceptance: 1 FALSE (orange G +13, B +25), 2 TRUE, 3 TRUE, 4 TRUE.

Closed since loop 13: old rank 16 (stud LOD + viewer switch, except a merged far hull); old rank 3 in part
(viewer ambient level now matches Cycles; per-channel orange drift remains).

Ranked by points lost ÷ effort (S≈1, M≈3, L≈8). Carry-over rows keep loop 13's detail (see git history).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual + web | 1 | Orange viewer still lighter/yellower than Cycles: (139,87,36) vs (134,74,12) in viewer_detail_orange x240-400 y120-210. Light level now matches (tower 11.3/255), so the per-channel drift points at three AgX vs Blender 5 AgX; brighter ambient also lifts the lagoon ((131,168,169) vs (110,150,149)) and hazes the foreground (viewer_cam1 y280-360) | Match the tone mapper (custom AgX matching Blender 5's matrices/look) and check every camera with eval/colour_match.py | S | P2 / P4 |
| 2 | Web + visual | 1 | No cast shadows in the viewer (detail_tower_mid x150-300 y300-360, cam2 tower, orange, coaster supports) | One directional shadow map scoped to the camera's zone | S | P4 / P5 |
| 3 | Visual | 1 | Coaster residue: z11 inner rail cusp at (140.2, −205.4), z06 30–33° turns, Garden Loop picket fence in Cycles, rail tubes wound inward | Clamp curve radius ≥ 2× half-gauge, thin/darken supports, reverse ring order in rides.tube() | S | P1 / P3 |
| 4 | Visual + web | 1 | Viewer aliasing: hotel glazing checker, coaster lines dotted in overviews, hard coping stroke, stud relief edges 2–3× sharper than Cycles on the mid-band roof (viewer_detail_tower_mid x270-380 y190-245) | Mipmapped glazing stripe, min screen width for rails/kerbs, softer relief rim (wider edge) | S | P1 / P5 |
| 5 | Visual | 1 | Zone kerbs: dark strokes on the outer rim, floating dashes in the tour | Edge interior dividers only; conform kerb or polygonOffset + distance fade | S | P1 |
| 6 | Web | 1 | Tour/hotspot UX: discs crowd overviews and sit on coasters; zone pole centred on the path | Hide markers by distance in Orbit, offset off coasters and path | S | P1 / P5 |
| 7 | Visual | 1 | Flower field is a flat striped rug; hotel_b plinth hovers; forecourt stops dead; promenade cusp | Contour/jitter bands, darker plinth base, apron fade, one Chaikin pass | S | P1 |
| 8 | Code | 1 | Some metrics are by construction (terrace flatness, support_base_err_m, ride speed floor, gate width); layout_checks miss gate/hedge/rail/tie rules | Measure from the exported GLB, move into layout_checks | S | P1 / P2 |
| 9 | Brick | 0 (risk) | Support pass heavy (966 interior cells on the orange, ~2.2k bricks/s, seams 0.289 vs 0.3 limit) | Inward-first bridging, plates for thin steps, per-zone packing | M | P2 |
| 10 | Visual | 3 | Terraces read as flat lighter wedges, no risers | Darker riser colour now; brick retaining walls in P3 | M | P1 / P3 |
| 11 | Visual | 3 | Ground is untextured mottle, also close up | Baseplate/stud-grid grass (procedural Cycles, tiled viewer texture) | M | P4 |
| 12 | Visual + brick | 3 | Bricks matte: no gloss, bevel catch-light or seam AO in either renderer | ABS material factory (roughness ~0.25, clearcoat, bevel normal, seam AO), matched in three.js; keep tower colours/scale | M | P4 |
| 13 | Site + visual | 2 | Park reads as a plate on a flat field; straight tan coast slab; loose plate box (cam1 x210-262 y232-258) | Blend terrace skirt, coast strip, exaggerate west fall | M | P1 |
| 14 | Web | 4 | No hotspot panoramas | Cycles equirect panos per hotspot in web/config.json, pano viewer on card click | L | P6 |
| 15 | Site fidelity | 2 | Schematic near-circular footprint, radial pie layout | Parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
| 16 | Web + brick | 0 (rubric) | Stud LOD has no merged far hull (far band = flat-topped instanced bricks) | Per-zone greedy-meshed shell hull swapped in beyond mid_m once zones carry thousands of bricks | M | P3 / P5 |
