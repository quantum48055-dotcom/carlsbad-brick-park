# Penalties after loop 29 (Evaluator; KEEP at 95, new best)

Loop 29 scored 95 (last_kept 94): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_29.json). Closed in part: matte ABS -2 -> -1 (golden-hour stills show stud glints; viewer studs round).
Ranked for loops 30+:

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 2 | Terrace wedge web: thin dark riser lines (cam1 (380,230)) | Lift riser colour toward the lawn (as for kerbs), bevel or plant the risers | M | P7 or a set-piece loop rider |
| 2 | Visual | 1 | Matte remainder: flat faces never glint; morning cameras have the sun behind them (detail_abs) | Lower roughness (~0.15) on the stud cap bevel only, or a weak camera-side fill for detail cameras | S | P7 |
| 3 | Visual | 1 | Flower field reads as a striped rug at cam1 distance (x400-640 y98-138) | Metre-scale bed height variation, cross paths or darker soil gaps that survive distance | S | P7 |
| 4 | Visual | 1 | Aquarium is smooth un-bricked massing | Brickify the shell, break up the apron edge | M | P3/P7 |
| 5 | Visual | 1 | Viewer aliasing on thin lines, coaster track, beach-edge dots | MSAA/SMAA, devicePixelRatio 2 capture, polygonOffset on the beach seam | S | P5 |
| 6 | Visual | 1 | Coaster residue (rail cusp, picket supports) | Clamp curve radius, thinner darker supports | S | P3/P7 |
| 7 | Web | 4 | No hotspot panoramas | Cycles equirect pano per hotspot, swap on card click | L | P6 |
| - | Visual | 0 | Golden hour: viewer red roof blue channel clipped on 57% of red pixels; gh_cam1 dusky grey-green, not golden | Warmer sun/horizon, slightly lower sun strength in the viewer preset | S | watch |

# Penalties after loop 28 (Evaluator; KEEP at 94, new best)

Loop 28 scored 94 (last_kept 93): site 25, brick 15, visual 23, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_28.json, pass 2). Closed: coast slab -1 -> 0 (thin uneven beach line, no ocean z-fighting; the wet band
is too thin to see at any camera). Pass 1 found viewer pale dashes below the horizon and a dark seam across the field at the
farm track; both fixed before scoring. Flower field: close view now raised rows with soil strips, still a striped rug at cam1
distance. Ranked for loops 29+:

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 2 | Matte ABS remainder: no gloss glint on brick faces (detail_abs), viewer matte | Brick roughness ~0.2-0.3 for sun glints; three.js brick-only specular/envMapIntensity; keep red roof saturation >= 0.85 | S | loop 29 |
| 2 | Visual | 2 | Terrace wedge web: thin dark riser lines (cam1 (380,230)) | Lift riser colour toward the lawn (as for kerbs), bevel or plant the risers | M | loop 29 rider |
| 3 | Visual | 1 | Flower field reads as a striped rug at cam1 distance (x400-640 y98-138) | Metre-scale bed height variation, cross paths or darker soil gaps that survive distance | S | P7 |
| 4 | Visual | 1 | Aquarium is smooth un-bricked massing (detail_aquarium x120-520 y85-290) | Brickify the shell, break up the apron edge | M | P3/P7 |
| 5 | Visual | 1 | Viewer aliasing on thin lines and coaster track, a few dark dots on the beach edge (viewer_cam1 x370-560 y52-63) | MSAA/SMAA, devicePixelRatio 2 capture, polygonOffset on the beach/ocean seam | S | P5 |
| 6 | Visual | 1 | Coaster residue (rail cusp, picket supports) | Clamp curve radius, thinner darker supports | S | P3/P7 |
| 7 | Web | 4 | No hotspot panoramas | Cycles equirect pano per hotspot, swap on card click | L | P6 |
| - | Eval | 0 | Wet-sand band can't be checked by eye (beach 1-2 px) | Add a detail_coast camera if the coast is touched again | S | - |

# Penalties after loop 27 (Evaluator; KEEP at 93, new best)

Loop 27 scored 93 (last_kept 91): site 25, brick 15, visual 22, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_27.json). Closed: loose box -2 -> -1 (the aquarium now reads as a site building: graded apron, upper
tier, entrance canopy, footpath to the spoke; -1 left because it is smooth un-bricked massing in close views); kerbs -1 -> 0
(soft green lines; gap to lawn -48% cam1, -67% viewer_cam1). Ride and tour viewer shots are recaptured every loop now.
Ranked for loops 28-29:

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 1 | Coast is a straight tan slab (cam1 x420-640 y50-90) | Beach strip with uneven edge, darker wet sand, dune height | S | loop 28 |
| 2 | Visual | 1 | Flower field reads as a flat striped rug (cam1 x410-630 y100-135) | Raised rows, contour jitter, paths between beds | S | loop 28 |
| 3 | Visual | 2 | Matte ABS remainder: no gloss glint on brick faces; viewer barely changed | Visible sun highlight from base specular (roughness ~0.2-0.3), brick-only specular lift in the viewer; keep red roof saturation >= 0.85 | S | loop 29 |
| 4 | Visual | 2 | Terrace wedge web: thin dark riser lines (cam1 (380,230)) | Lift riser colour toward the lawn (as for kerbs), bevel or plant the risers | M | loop 29 rider |
| 5 | Visual | 1 | Aquarium is smooth un-bricked massing; pale apron slightly tray-like in cam1 | Brickify the shell (courses, roof studs), break up the apron with planting | M | P3/P7 |
| 6 | Visual | 1 | Viewer aliasing (thin lines, coaster track) | MSAA/SMAA, capture at devicePixelRatio 2 | S | P5 |
| 7 | Visual | 1 | Coaster residue (rail cusp, picket supports) | Clamp curve radius, thinner darker supports | S | P3/P7 |
| 8 | Web | 4 | No hotspot panoramas | Cycles equirect pano per hotspot, swap on card click | L | P6 |

# Penalties after loop 26 (Evaluator; KEEP at 91, new best)

Loop 26 scored 91 (last_kept 90): site 25, brick 15, visual 20, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_26.json). Closed in part: matte ABS -3 -> -2 (edge catch-light + seam shadow make each course read as
a separate brick in Cycles close views). Pass 1's colour veil and viewer edge dashes are gone. Ranked for loops 27-29:

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Site + visual | 2 | Loose blue/white box on the field (cam1 x212-262 y232-258) | Sink it into the terrain on a plinth or give it real massing with a roof and apron | S | loop 27 |
| 2 | Visual | 2 | Remaining wedge web: radial spokes, hub ring and dark-green zone kerbs | Kerb tone closer to lawn, kerbs only where a zone meets a path, viewer kerb fade | S | loop 27 |
| 3 | Visual | 2 | Matte ABS remainder: no gloss highlight on brick faces; viewer barely changed | Visible sun highlight from base specular (check detail_abs / viewer_detail_abs); bricks-only envMapIntensity or specular lift in the viewer | S | loop 29 (with sky/time of day) |
| 4 | Visual | 1 | Viewer aliasing (glazing checker, dotted coaster lines, hard kerb strokes) | Mipmapped glazing, min screen width for rails/kerbs | S | P5 |
| 5 | Visual | 1 | Coast is a straight tan slab | Beach strip with uneven edge, darker wet sand | S | loop 28 |
| 6 | Visual | 1 | Flower field reads as a flat striped rug | Contour/jitter bands, raised rows | S | loop 28 |
| 7 | Visual | 1 | Coaster residue (rail cusp, picket supports) | Clamp curve radius, thinner darker supports | S | P3/P7 |
| 8 | Web | 4 | No hotspot panoramas | Cycles equirect pano per hotspot, swap on card click | L | P6 |
| - | Visual | 0 | Slight sky sheen on sky-facing red roof slopes in Cycles (detail_citrus roof saturation 0.93 -> 0.84) | Watch; lower coat further if it grows | S | - |
| - | Eval | 0 | viewer_ride_0_30, viewer_ride_1_45, viewer_tour_30 not recaptured (byte-identical to best) | Fix probe.js capture for ride/tour shots | S | loop 27 |

# Penalties after loop 25 (Evaluator; KEEP at 90, new best)

Loop 25 scored 90 (last_kept 89, acceptance 1-4 TRUE): site 25, brick 15, visual 19, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_25.json). Closed in part: flat pie-chart terraces -3 -> -2 (ground colour
is one park-wide lawn feather; boundary dips cam1 (420,200) 23 -> 13 luminance, mottle std 9.9 -> 7.7, soft rim).
Clarified: "plate on field" -2 is the loose blue/white box at cam1 x212-262 y232-258, not the lawn rim. Ranked for the
re-planned loops 26-29 (points lost / effort):

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual + brick | 3 | Bricks matte: no gloss, bevel catch-light or seam AO in either renderer | ABS material (roughness ~0.25, clearcoat, bevel normal, seam AO) in Cycles + three.js; keep loop 3 tower colours/scale | M | P4 (loop 26) |
| 2 | Site + visual | 2 | Loose blue/white box on the field (cam1 x212-262 y232-258) | Sink it into the terrain on a plinth or give it real massing with a roof and apron | S | loop 27 |
| 3 | Visual | 2 | Remaining wedge web: radial spokes, hub ring and dark-green zone kerbs (darker in the viewer) | Kerb tone closer to lawn, kerbs only where a zone meets a path, viewer kerb fade | S | loop 27 |
| 4 | Visual | 1 | Viewer aliasing (glazing checker, dotted coaster lines, hard kerb strokes) | Mipmapped glazing, min screen width for rails/kerbs | S | P5 |
| 5 | Visual | 1 | Coast is a straight tan slab | Beach strip with uneven edge, road, darker wet sand | S | loop 28 |
| 6 | Visual | 1 | Flower field reads as a flat striped rug | Contour/jitter bands, raised rows | S | loop 28 |
| 7 | Visual | 1 | Coaster residue (rail cusp, picket supports) | Clamp curve radius, thinner darker supports | S | P3/P7 |
| 8 | Web | 4 | No hotspot panoramas | Cycles equirect pano per hotspot, swap on card click | L | P6 |

# Penalties after loop 24 (Evaluator; KEEP at 89)

Loop 24 scored 89 (= last_kept, acceptance 1-4 TRUE): site 25, brick 15, visual 18, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_24.json). New: z05 lantern market lane reads as market stalls with striped
awnings and standing lanterns (no credit yet). Market polish, not deducted (blocks +1): reframe detail_market so the
whole cart shows, move or shrink the two near lanterns, show the east row's hatches, cleaner straight stripes (the
blue/yellow and orange/white awnings read as checker), pave the lane floor, show the market at tour_30. Loop 17's
ranked list stands; largest open items: matte ABS (-3), flat terraces (-3), loose plate box on the field (-2), viewer
aliasing (-1).

# Penalties after loop 23 (Evaluator; KEEP at 89)

Loop 23 scored 89 (= last_kept, acceptance 1-4 TRUE): site 25, brick 15, visual 18, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_23.json). New: z04 lagoon fountain reads as a three-tier fountain (no
credit yet; pass 1 read as a tower, -1, fixed in pass 2). Fountain polish, not deducted: flatter azure bowl (about 3
layers), water visible in the upper bowls, falling water between tiers, rounder finial, true coral tiles, move hotspot
4 off the fountain. Fountain is packed solid (shell_thickness 99), not a hollow shell. Loop 17's ranked list stands;
largest open items: matte ABS (-3), flat terraces (-3), loose plate box on the field (-2), viewer aliasing (-1).

# Penalties after loop 22 (Evaluator; KEEP at 89)

Loop 22 scored 89 (= last_kept, acceptance 1-4 TRUE): site 25, brick 15, visual 18, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_22.json). New: z03 kite tower reads as a kite (no credit yet). Kite polish,
not deducted: curve the tail away from the mast (straight tail reads as a brace), close the corbel stub gap under the
kite's lower point, brighter kite face. Loop 17's ranked list stands; largest open items: matte ABS (-3), flat terraces
(-3), loose plate box on the field (-2), viewer aliasing (-1).

# Penalties after loop 21 (Evaluator; KEEP at 89, new best)

Loop 21 scored 89 (last_kept 88, acceptance 1-4 TRUE): site 25, brick 15, visual 18, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_21.json). Closed: loop 20's rank 0 (+1): the z06 butte now reads as
rock (sheer cliffs, level strata across stacks, recessed near-black portal). Build time fell 66 -> 39 s. Minor butte
polish, not deducted: top tier still a rounded drum with a pale cap, bright orange block on the right shoulder, tan
rubble reads as loose plates, dark seam faint in Cycles, spire tapers only a little. Loop 17's ranked list (ranks
1-12) stands; the largest open items are matte ABS (-3), flat terraces (-3), loose plate box (-2), viewer aliasing (-1).

# Penalties after loop 20 (Evaluator; KEEP at 88)

Loop 20 scored 88 (= last_kept, acceptance 1-4 TRUE): site 25, brick 15, visual 17, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_20.json). Closed: loop 19's lemon canopy seam (+1, one green now). New
rank 0 below (-1): the z06 butte is clean but reads as a cake/drum, not rock. Loop 17's ranked list (ranks 1-10)
stands; the matte ABS look (-3) now shows on the butte too. Build time rose 16 -> 66 s (butte engine 40 s for 3711
bricks); watch it as more zones fill.

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 0 | Visual | 1 | z06 butte reads as a two-tier cake with a smokestack: round walls show vertical slats, one even orange band, cap/scree tan renders grey (~117,120,118), straight-sided spire, flush door-like portal, low butte hidden from detail_canyon | Irregular overlapping footprints (3-4 offset stacks of different heights), 3-4 uneven strata, warmer cap colour, recessed black portal, tapered spire | S | P3 |

# Penalties after loop 19 (Evaluator; KEEP at 88)

Loop 19 scored 88 (= last_kept, acceptance 1-4 TRUE): site 25, brick 15, visual 17, web 16, code 15. Visual by a
separate Evaluator agent (state/eval_visual_19.json). Closed: loop 18's rank 0 (support stilts). Lemon trees use
`lean_support` (grounded-first layer packing, corbel columns capped at 2, then stepped inward): corbel_max_run
0/1/2/2, floating 0; tower, orange and house unchanged (1014/774/920). Minor, not deducted: hard seam between the
dark-green cone and green dome (canopies read as spinning tops), lemons stand up like pegs, right tree cut by the
detail_citrus frame, one grey stud under the left canopy in viewer_detail_citrus x115-121 y261-264. Loop 17's ranked
list below stands (ranks 1-10); the matte ABS look (-3) now shows on the new trees and house too.

# (loop 18 note)

Loop 18 scored 88 (= last_kept) and was reverted: the packing house was clean, but the four lemon trees were
taken out because the support pass grew stilt-like corbel columns down to the lawn under each canopy
(state/loop_18.md). Visual 17/25 (state/eval_visual_18.json). New rank 0 below; everything else is loop 17's list.

# Penalties after loop 17 (Evaluator)

I gave visual **17/25** (+1; a separate Evaluator agent reviewed the images, state/eval_visual_17.json).
`python3 -I eval/run_eval.py --loop 17 --visual state/eval_visual_17.json` gives **score=88**: site 25,
brick 15, visual 17, web 16, code 15. G1–G4 pass, ip_hits 0, console errors 0. bricks 1788, floating 0.
glb 1.33 MB, initial 3.10 of 10 MB, 51 draw calls, overview 187k tris. Cycles images pixel-identical.

Acceptance: 1 TRUE (shadow boxes 24/24/30 m close up, 700/682 m overviews), 2 TRUE (shadow rows within
11.2/255 of Cycles), 3 TRUE (avg frame ~81 ms ≤ 137), 4 TRUE.

Closed since loop 16: old rank 1 (no viewer cast shadows: web/shadow.js, one sun shadow map scoped to the
view focus). Minor, not deducted: shadow edges harder than Cycles' penumbra; tower left-face window recess
reads flat; far hotels unshadowed when outside the focus box (a coarse second cascade would cover them).
Tried in loop 17 for rank 2 (aliasing) and dropped: still-frame 3× supersampling (3:1 browser downscale
aliases more than 2:1), softer stud relief rim (no measurable change).

Ranked by points lost ÷ effort (S≈1, M≈3, L≈8). Carry-over rows keep earlier detail (see git history).

| rank | category | points lost | issue | fix (one line) | effort | phase |
|---|---|---|---|---|---|---|
| 1 | Visual | 1 | Coaster residue: z11 inner rail cusp at (140.2, −205.4), z06 30–33° turns, Garden Loop picket fence in Cycles, rail tubes wound inward | Clamp curve radius ≥ 2× half-gauge, thin/darken supports, reverse ring order in rides.tube() | S | P1 / P3 |
| 2 | Visual + web | 1 | Viewer aliasing: hotel glazing checker, coaster lines dotted in overviews, hard coping stroke, stud relief edges 2–3× sharper than Cycles on the mid-band roof (viewer_detail_tower_mid x270-380 y190-245) | Mipmapped glazing stripe, min screen width for rails/kerbs, softer relief rim (wider edge) | S | P1 / P5 |
| 3 | Visual | 1 | Zone kerbs: dark strokes on the outer rim, floating dashes in the tour | Edge interior dividers only; conform kerb or polygonOffset + distance fade | S | P1 |
| 4 | Web | 1 | Tour/hotspot UX: discs crowd overviews and sit on coasters; zone pole centred on the path | Hide markers by distance in Orbit, offset off coasters and path | S | P1 / P5 |
| 5 | Visual | 1 | Flower field is a flat striped rug; hotel_b plinth hovers; forecourt stops dead; promenade cusp | Contour/jitter bands, darker plinth base, apron fade, one Chaikin pass | S | P1 |
| 6 | Code | 1 | Some metrics are by construction (terrace flatness, support_base_err_m, ride speed floor, gate width); layout_checks miss gate/hedge/rail/tie rules | Measure from the exported GLB, move into layout_checks | S | P1 / P2 |
| 7 | Brick + code | 0 (risk) | Engine on mesh forms now 205 bricks/s (z02 3.78 s, was 43) with identical output; support repacks still run 36 variants per touched layer | Fewer seeded variants on support repacks, or bridge inward-first, if P3 forms exceed ~5 s | M | P3 |
| 8 | Visual | 3 | Terraces read as flat lighter wedges, no risers | Darker riser colour now; brick retaining walls in P3 | M | P1 / P3 |
| 9 | Visual | 3 | Ground is untextured mottle, also close up | Baseplate/stud-grid grass (procedural Cycles, tiled viewer texture) | M | P4 |
| 10 | Visual + brick | 3 | Bricks matte: no gloss, bevel catch-light or seam AO in either renderer | ABS material factory (roughness ~0.25, clearcoat, bevel normal, seam AO), matched in three.js; keep tower colours/scale | M | P4 |
| 11 | Site + visual | 2 | Park reads as a plate on a flat field; straight tan coast slab; loose plate box (cam1 x210-262 y232-258) | Blend terrace skirt, coast strip, exaggerate west fall | M | P1 |
| 12 | Web | 4 | No hotspot panoramas | Cycles equirect panos per hotspot in web/config.json, pano viewer on card click | L | P6 |
| 13 | Site fidelity | 2 | Schematic near-circular footprint, radial pie layout | Parcel outline if a geometry source becomes reachable (BLOCKERS.md) | L | — |
| 14 | Web + brick | 0 (rubric) | Stud LOD has no merged far hull (far band = flat-topped instanced bricks) | Per-zone greedy-meshed shell hull swapped in beyond mid_m once zones carry thousands of bricks | M | P3 / P5 |
