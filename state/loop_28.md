# Loop 28 · P4 (loop 25 re-plan; owner: "Go with your plan") — coast and flower field

## Objective (Teacher)
Penalty ranks 1 and 2 (-1 each), both landscape: the coast reads as a straight tan slab (cam1 x420-640 y50-90) and the
flower field as a flat striped rug (cam1 x410-630 y100-135). Cause of the slab: the far ground ring has no nodes between
the surround's min_x and max_x, so north of the surround one 4.3 km cell blends sand to tan and cuts a straight diagonal
waterline. One objective, data-driven (layout.water.ocean.beach + layout.backdrop.flower_bands):
  - coast: far ring filled at a bounded cell size; coastline wobbles along y (seeded noise); low dune ridge behind the
    beach; ground colour by distance to the wobbling waterline: darker wet sand at the water, dry sand, then grass;
    extra x nodes in a band around the coast so the beach is resolved
  - flower field: each band becomes raised rows (crest over furrow) with a soil strip between beds, band edges jittered
    along x, one north-south farm track through the middle
  - new detail_field camera (field rows in front, coast behind)
Park ground, zones and bricks untouched (raw_height inside the site does not depend on the coast).

## Acceptance checks
1. Far ring: no cell wider than 150 m in x inside the surround's x range; built waterline (z = 0 crossing) varies by
   >= 60 m in x along y in [-1800, 1800].
2. Wet sand band exists at the waterline and is >= 15 % darker in luminance than dry sand; the separate Evaluator
   credits back the coast -1 (cam1 x420-640 y50-90) with no new artifacts (z-fighting with the ocean, spikes).
3. Flower rows: crest lift >= 0.5 m over furrow, band edges jitter >= 3 m peak-to-peak, soil strips between beds; the
   separate Evaluator credits back the flat-rug -1.
4. Gates G1-G4 green, 0 console errors; bricks 9637 and floating 0 unchanged; build <= 65 s; initial load <= 4.0 MB;
   draw calls <= 72.

## Student budget
<= 25 min.
