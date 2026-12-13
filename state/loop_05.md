# Loop 05 · P1 Site — generic massing, flower-field bands, cheap visual fixes

## Objective (Teacher)
Build the remaining P1 site layers from data: generic building massing for the 4 entries in
`layout.massing` (two hotels, aquarium, water park; plain blocks, no theming) and the flower-field
bands from `layout.backdrop.flower_bands` (contour bands draped on the hillside, colours cycling
through the data list). Each step reports a `count` the scorer checks against the data
(PENALTIES 8). Cheap fixes first (PENALTIES 1–3): zone edging becomes a narrow kerb in a neutral
tone; ocean darker and bluer in both renderers; site tile smooth-shaded.
Loop 3's brick tower look and scale are the owner-approved baseline: the tower is not touched.

## Acceptance checks
1. build_metrics: massing.count = 4 = len(layout.massing); every block's base sits on the ground
   under its footprint (base ≤ min ground + 0.1 m) and top = max ground + height_m ± 0.5 m.
2. build_metrics: flora.count = ceil(size_y / band_width_m) bands, every colour in the data list
   used, every band vertex 0.05–0.6 m above the ground under it (upper envelope of the raw field and the built surround mesh).
3. Ocean region of cam1 (x0-400 y15-75) is visibly blue in both renderers: mean B − mean R ≥ 35/255,
   and Cycles vs viewer differ ≤ 40/255 per channel.
4. Zone edging colour is the neutral kerb tone for all 11 zones (no saturated accents); site tile
   faces smooth-shaded.
5. Gates G1–G4 green, floating_bricks 0, bricks = 1014, initial load ≤ 10 MB.

## Student budget
≤ 25 min. Tour rerouting (PENALTIES 9) and coast strip (10) stay for later P1 loops.
