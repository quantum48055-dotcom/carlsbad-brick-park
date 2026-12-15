# Loop 19 · P3 Content — Citrus Grove orchard, part 2 (z02): engine support fix + packing house + 4 lemon trees

## Objective (Teacher)
Finish the loop 18 set piece. First fix the engine cause of loop 18's revert (PENALTIES rank 0): under an
outward-stepping canopy the support pass grew exterior corbel columns down to the lawn (stilts). Then re-apply
loop 18's clean packing house (box/gable part shapes, corbel colour fallback) and add four original brick lemon
trees at (-124,-176), (-129.5,-170.5), (-119.5,-181.5), (-127,-187). Original designs only. Keep loop 3's tower
look and scale (owner-approved); forms that already pack clean (tower, orange, house) must not change.

## Acceptance checks
1. z02 holds 4 lemon trees + 1 packing house; every form: floating_bricks 0, staggered, colour_leak_cells 0,
   placement ok; every tree corbel_max_run <= 2 (no stilts).
2. Tower and giant orange brick counts identical to loop 17 (1014, 774); house 920 as in loop 18.
3. detail_citrus renders in Cycles and the viewer; the separate Evaluator sees an original orchard, trees read
   as trees, no stilts, floaters or stray colours.
4. Gates G1-G4 green, 0 console errors; cam1-cam3 Cycles change only inside z02.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 88 (= last_kept 88): site 25, brick 15, visual 17, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_19.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 3437, floating 0, glb 1.39 MB,
initial 3.18 MB, 51 draw calls, build 16.1 s.
Built: engine `lean_support` mode (per form): each layer prefers packing variants that ground every brick, exterior
corbel columns stop at 2 cells and the support then steps inward toward the ground footprint; new `corbel_max_run`
metric; `z_min_m` part clip; loop 18's box/gable shapes + corbel colour fallback re-applied. Content: packing house
(920 bricks, as loop 18) and four original lemon trees (trunk, cone-shaped base widening ~1 cell per layer from the
trunk's own radius, clipped dome, six lemons): 164/168/220/177 bricks, floating 0, corbel_max_run 0/1/2/2, staggered,
leaks 0, placement ok. detail_citrus camera moved back to frame the grove.
Finding: stilts came from two things together: a trunk narrower than the canopy base's first ring (outer ring cells
had no grounded neighbour to share a brick with) and layer variants chosen without regard to grounding.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE. Decision: KEEP (gates pass, score >= last_kept - 5, acceptance passes).
