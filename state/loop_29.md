# Loop 29 · P4 (loop 25 re-plan; owner: "Go with your plan") — light presets and stud glints

## Objective (Teacher)
Penalty rank 1, matte ABS (-2): no gloss glint on brick faces. Teacher probes on detail_abs (out/park.blend, Cycles 16 spp)
showed why: under the morning sun (az 110, behind every preview camera) flat brick faces cannot mirror the sun to the camera
at all, and the one shape that can, the stud rim, is a flat-shaded 12-gon whose glint is sub-pixel and denoised away. A world
"sun glow" lobe was also tried and rejected (it lights the whole park, washing out colours). One objective, data-driven
(data/lighting.json presets), both renderers:
  - studs: smooth-shaded cylinder walls with a sharp cap edge (round studs that can catch the sun on their rim)
  - sun disc size per preset (lighting.presets.*.sun_angle_deg, Cycles sun angle) so rim glints are a few pixels, not one
  - golden-hour preset usable end to end: per-preset sky colours (lighting.presets.*.sky overrides lighting.sky),
    render/preview.py --preset/--cams, viewer ?tod=golden_hour plus a Morning / Golden hour toggle button;
    golden-hour previews of detail_abs, detail_citrus and cam1 saved with a gh_ prefix (low sun in front of the cameras,
    where brick faces do glint)
Morning previews (the scored cameras) keep the same sun position, colour and strength.

## Acceptance checks
1. Stud mesh: side faces smooth, cap edge sharp (custom split normals in the GLB); bricks 9637, floating 0 unchanged.
2. Cycles detail_abs (morning): stud rims show a highlight >= 10 % brighter in luminance than the stud wall next to it on
   at least 3 studs; the separate Evaluator sees no new artifacts.
3. Golden hour: gh_detail_abs, gh_detail_citrus and gh_cam1 render, and viewer_gh_* screenshots load with 0 console errors;
   the separate Evaluator credits back at least part of the matte -2 from either preset.
4. Gates G1-G4 green, build <= 65 s, initial load <= 4.0 MB, draw calls <= 72.

## Student budget
<= 20 min (loop started late in the hour after a fresh bootstrap).
