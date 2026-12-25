# Penalties after loop 30 (Evaluator; KEEP at 95)

Visual 24 by a separate Evaluator agent (state/eval_visual_30.json), web 16. No deduction closed by the set piece itself; no new one. Hotspot panoramas (web -4) stay for P6.
Ranked by points / effort:

| rank | points | issue | region | fix | effort |
|---|---|---|---|---|---|
| 1 | 2 | Terrace wedge web drawn by thin dark riser lines (unchanged). | cam1 around (380,230) | Lift the riser colour toward the lawn, bevel or plant the risers. | M |
| 2 | 1 | Matte ABS remainder: flat brick faces never glint and the scored morning cameras show no stud-rim highlight (unchanged). | detail_abs white 2x4 studs x340-435 y300-345 | Add a small morning kicker light or lower roughness to about 0.15 on the bevels only; keep the morning colours. | S |
| 3 | 1 | Viewer aliasing on thin lines and coaster track, dark dots at the beach edge (unchanged). | viewer_cam1 x370-560 y52-63; coaster lines in viewer_cam2 x0-90 y225-237 | MSAA/SMAA, capture at devicePixelRatio 2, polygonOffset on the beach/ocean seam. | S |
| 4 | 1 | Flower field still reads as a striped rug at cam1 distance (unchanged). | cam1 x405-640 y102-134 | Metre-scale bed height variation, cross paths or dark soil gaps that survive distance. | S |
| 5 | 1 | Coaster residue: rail cusp and picket supports (unchanged). | cam1 x390-490 y213-242 and x433-480 y150-168 | Clamp curve radius, thinner darker supports, remove orphaned supports. | S |
| 6 | 1 | Aquarium is smooth, un-bricked massing in close views (unchanged). | detail_aquarium x120-520 y85-290 | Brickify the shell, break up the apron edge. | M |
| 7 | 0 | Watch: Cycles glasshouse panes are still mottled; left panes show no recognisable plant and the dome shadow is near-solid. | detail_glasshouse x190-230 y165-240, x280-298 y200-230; lawn shadow x430-560 y205-245 | Single-skin non-refracting panes (IOR near 1), a transparent shadow path, more samples for this camera; lighten the viewer dome shadow to match. | S |
| 8 | 0 | Watch: glasshouse stands alone on bare lawn, with no path to the door and a flat dark door slab. Golden-hour viewer red roof clipping carries over (image unchanged). | detail_glasshouse x385-445 y218-285; viewer_gh_detail_citrus x320-450 y88-140 | Add a short tan plate path from the zone loop to the porch and a door with panels or a handle; tone-map golden-hour reds. | S |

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
