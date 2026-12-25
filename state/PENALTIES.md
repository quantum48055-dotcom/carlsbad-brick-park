# Penalties after loop 32 (Evaluator; KEEP at 95)

Visual 24 by a separate Evaluator agent (state/eval_visual_32.json), web 16. No listed deduction closed; none added.
Ranked by points / effort:

| rank | points | issue | region | fix | effort |
|---|---|---|---|---|---|
| 1 | 2 | Terrace wedge web drawn by thin dark riser lines (unchanged). | cam1 around (380,230) | Lift the riser colour toward the lawn, bevel or plant the risers. | M |
| 2 | 1 | Matte ABS remainder: flat brick faces never glint and the scored morning cameras show no stud-rim highlight (unchanged). | detail_abs white 2x4 studs x340-435 y300-345 | Add a small morning kicker light or lower roughness to about 0.15 on the bevels only; keep the morning colours. | S |
| 3 | 1 | Viewer aliasing on thin lines and coaster track, dark dots at the beach edge (unchanged). | viewer_cam1 x370-560 y52-63; coaster lines in viewer_cam2 x0-90 y225-237 | MSAA/SMAA, capture at devicePixelRatio 2, polygonOffset on the beach/ocean seam. | S |
| 4 | 1 | Flower field still reads as a striped rug at cam1 distance (unchanged). | cam1 x405-640 y102-134 | Metre-scale bed height variation, cross paths or dark soil gaps that survive distance. | S |
| 5 | 1 | Coaster residue: rail cusp and picket supports (unchanged). | cam1 x390-490 y213-242 and x433-480 y150-168 | Clamp curve radius, thinner darker supports, remove orphaned supports. | S |
| 6 | 1 | Aquarium is smooth, un-bricked massing in close views (unchanged). | detail_aquarium x120-520 y85-290 | Brickify the shell, break up the apron edge. | M |
| 7 | 0 | Watch: clock finish. The long hand merges with the top frame, there are no hour marks, and in Cycles uneven dark vertical shadow streaks from the eave fall on the top third of the dial and frame. | detail_alpine x267-339 y95-125; viewer_detail_alpine same box (no streaks) | Shorten the long hand by one plate, add four small hour blocks, and make the eave underside flush or raise it one course. | S |
| 8 | 0 | Watch: leftover raggedness. The clapper under the bell is a jumble of uneven dark grey slivers so the bell looks propped on rubble; the brown strap above it is similar; the brown chalet's window tops and door head are notched under the balcony; the white chalet's left eave corner is stepped. | detail_alpine x268-335 y277-297 and x277-322 y176-196; x436-540 y213-248; x46-75 y205-240 | One solid clapper block (or hang the bell clear of the plinth), one solid strap, and cut windows/door on the wall grid. | S |
| 9 | 0 | Watch: the village stands on bare lawn with no path, plaza or snow. | detail_alpine lawn y190-340 | Add a tan plate path or small square linking the doors to the zone loop. | S |
| 10 | 0 | Watch: glasshouse carry-over (mottled Cycles panes, near-solid dome shadow, no path to the door); image unchanged. | detail_glasshouse x190-230 y165-240; lawn shadow x430-560 y205-245 | Single-skin non-refracting panes, transparent shadow path, short path to the porch. | S |
| 11 | 0 | Watch: wheel finish. Each red A-frame leg ends in a stepped blob on a one-stud peg instead of a pad, and the bottom rim section sits on the tan pedestal, so the wheel looks parked on it rather than hanging clear. The clogged inner ring of pass 1 is gone. | detail_balloons and viewer_detail_balloons x267-280 y225-247 and x336-350 y225-247 (feet); x287-331 y216-240 (bottom rim on pedestal) | End each leg on a wide foot plate; lower the pedestal by two or three courses so the rim clears it. | S |
| 12 | 0 | Watch: balloon baskets read as small brick towers on plinths (tan corner posts, grey core, red-brown base), so the balloons look like lanterns, not flying. The envelope makes them readable anyway. About fifteen one-stud dark holes show down the right side of the blue/orange envelope in the viewer (Cycles shows only shadowed steps there); no background is visible through them. | detail_balloons x66-126 y240-312, x507-592 y248-322; viewer_detail_balloons x105-130 y150-228 | Shorter, narrower wicker-coloured basket with thin corner ropes; back the envelope steps with one more brick so no hole shows. | S |
| 13 | 0 | Watch: zone 9 framing. The front tent is cut by the bottom of the frame, the rear tent is mostly behind a balloon, and the set stands on bare lawn with no path. | detail_balloons x170-325 y245-360 and x115-163 y180-238 | Pull the detail camera back or shift the tent; add a tan path to the zone loop. | S |

# Penalties after loop 31 (Evaluator; KEEP at 95)

Visual 24 by a separate Evaluator agent (state/eval_visual_31.json), web 16. No listed deduction closed; none added.
Ranked by points / effort:

| rank | points | issue | region | fix | effort |
|---|---|---|---|---|---|
| 1 | 2 | Terrace wedge web drawn by thin dark riser lines (unchanged). | cam1 around (380,230) | Lift the riser colour toward the lawn, bevel or plant the risers. | M |
| 2 | 1 | Matte ABS remainder: flat brick faces never glint and the scored morning cameras show no stud-rim highlight (unchanged). | detail_abs white 2x4 studs x340-435 y300-345 | Add a small morning kicker light or lower roughness to about 0.15 on the bevels only; keep the morning colours. | S |
| 3 | 1 | Viewer aliasing on thin lines and coaster track, dark dots at the beach edge (unchanged). | viewer_cam1 x370-560 y52-63; coaster lines in viewer_cam2 x0-90 y225-237 | MSAA/SMAA, capture at devicePixelRatio 2, polygonOffset on the beach/ocean seam. | S |
| 4 | 1 | Flower field still reads as a striped rug at cam1 distance (unchanged). | cam1 x405-640 y102-134 | Metre-scale bed height variation, cross paths or dark soil gaps that survive distance. | S |
| 5 | 1 | Coaster residue: rail cusp and picket supports (unchanged). | cam1 x390-490 y213-242 and x433-480 y150-168 | Clamp curve radius, thinner darker supports, remove orphaned supports. | S |
| 6 | 1 | Aquarium is smooth, un-bricked massing in close views (unchanged). | detail_aquarium x120-520 y85-290 | Brickify the shell, break up the apron edge. | M |
| 7 | 0 | Watch: clock finish. The long hand merges with the top frame, there are no hour marks, and in Cycles uneven dark vertical shadow streaks from the eave fall on the top third of the dial and frame. | detail_alpine x267-339 y95-125; viewer_detail_alpine same box (no streaks) | Shorten the long hand by one plate, add four small hour blocks, and make the eave underside flush or raise it one course. | S |
| 8 | 0 | Watch: leftover raggedness. The clapper under the bell is a jumble of uneven dark grey slivers so the bell looks propped on rubble; the brown strap above it is similar; the brown chalet's window tops and door head are notched under the balcony; the white chalet's left eave corner is stepped. | detail_alpine x268-335 y277-297 and x277-322 y176-196; x436-540 y213-248; x46-75 y205-240 | One solid clapper block (or hang the bell clear of the plinth), one solid strap, and cut windows/door on the wall grid. | S |
| 9 | 0 | Watch: the village stands on bare lawn with no path, plaza or snow. | detail_alpine lawn y190-340 | Add a tan plate path or small square linking the doors to the zone loop. | S |
| 10 | 0 | Watch: glasshouse carry-over (mottled Cycles panes, near-solid dome shadow, no path to the door); image unchanged. | detail_glasshouse x190-230 y165-240; lawn shadow x430-560 y205-245 | Single-skin non-refracting panes, transparent shadow path, short path to the porch. | S |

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
