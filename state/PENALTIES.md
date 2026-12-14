# Penalties after loop 16 (Evaluator)

I gave visual **16/25** (+1; a separate Evaluator agent reviewed the images, state/eval_visual_16.json).
`python3 -I eval/run_eval.py --loop 16 --visual state/eval_visual_16.json` gives **score=87**: site 25,
brick 15, visual 16, web 16, code 15. G1–G4 pass, ip_hits 0, console errors 0. bricks 1788, floating 0.
glb 1.33 MB, initial 3.10 of 10 MB, 51 draw calls, overview 187k tris. Cycles images pixel-identical.

Acceptance: 1 TRUE (ocean delta −4.6/−0.7/+9.4), 2 TRUE (brick hashes identical), 3 TRUE (z02 205 bricks/s),
4 TRUE.

Closed since loop 15: old rank 1 (viewer sea dark/navy: ocean_env_intensity 1.4, ocean region in
eval/colour_match.py). Old rank 9 mostly closed (z02 43 → 205 bricks/s, same bricks); the support pass still
repacks touched layers × 36 variants, so big P3 forms may want fewer seeded variants on support repacks.
Minor, not deducted: viewer sea ~+9 B and flatter gradient than Cycles.

Ranked by points lost ÷ effort (S≈1, M≈3, L≈8). Carry-over rows keep earlier detail (see git history).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Web + visual | 1 | No cast shadows in the viewer (detail_tower_mid x150-300 y300-360, cam2 tower, orange, coaster supports) | One directional shadow map scoped to the camera's zone | S | P4 / P5 |
| 2 | Visual | 1 | Coaster residue: z11 inner rail cusp at (140.2, −205.4), z06 30–33° turns, Garden Loop picket fence in Cycles, rail tubes wound inward | Clamp curve radius ≥ 2× half-gauge, thin/darken supports, reverse ring order in rides.tube() | S | P1 / P3 |
| 3 | Visual + web | 1 | Viewer aliasing: hotel glazing checker, coaster lines dotted in overviews, hard coping stroke, stud relief edges 2–3× sharper than Cycles on the mid-band roof (viewer_detail_tower_mid x270-380 y190-245) | Mipmapped glazing stripe, min screen width for rails/kerbs, softer relief rim (wider edge) | S | P1 / P5 |
| 4 | Visual | 1 | Zone kerbs: dark strokes on the outer rim, floating dashes in the tour | Edge interior dividers only; conform kerb or polygonOffset + distance fade | S | P1 |
| 5 | Web | 1 | Tour/hotspot UX: discs crowd overviews and sit on coasters; zone pole centred on the path | Hide markers by distance in Orbit, offset off coasters and path | S | P1 / P5 |
| 6 | Visual | 1 | Flower field is a flat striped rug; hotel_b plinth hovers; forecourt stops dead; promenade cusp | Contour/jitter bands, darker plinth base, apron fade, one Chaikin pass | S | P1 |
| 7 | Code | 1 | Some metrics are by construction (terrace flatness, support_base_err_m, ride speed floor, gate width); layout_checks miss gate/hedge/rail/tie rules | Measure from the exported GLB, move into layout_checks | S | P1 / P2 |
| 8 | Brick + code | 0 (risk) | Engine on mesh forms now 205 bricks/s (z02 3.78 s, was 43) with identical output; support repacks still run 36 variants per touched layer | Fewer seeded variants on support repacks, or bridge inward-first, if P3 forms exceed ~5 s | M | P3 |
| 9 | Visual | 3 | Terraces read as flat lighter wedges, no risers | Darker riser colour now; brick retaining walls in P3 | M | P1 / P3 |
| 10 | Visual | 3 | Ground is untextured mottle, also close up | Baseplate/stud-grid grass (procedural Cycles, tiled viewer texture) | M | P4 |
| 11 | Visual + brick | 3 | Bricks matte: no gloss, bevel catch-light or seam AO in either renderer | ABS material factory (roughness ~0.25, clearcoat, bevel normal, seam AO), matched in three.js; keep tower colours/scale | M | P4 |
| 12 | Site + visual | 2 | Park reads as a plate on a flat field; straight tan coast slab; loose plate box (cam1 x210-262 y232-258) | Blend terrace skirt, coast strip, exaggerate west fall | M | P1 |
| 13 | Web | 4 | No hotspot panoramas | Cycles equirect panos per hotspot in web/config.json, pano viewer on card click | L | P6 |
| 14 | Site fidelity | 2 | Schematic near-circular footprint, radial pie layout | Parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
| 15 | Web + brick | 0 (rubric) | Stud LOD has no merged far hull (far band = flat-topped instanced bricks) | Per-zone greedy-meshed shell hull swapped in beyond mid_m once zones carry thousands of bricks | M | P3 / P5 |
