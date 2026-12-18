# Loop 27 · P4 (loop 25 re-plan; owner: "Go with your plan") — the loose box joins the park, softer kerbs, full viewer captures

## Objective (Teacher)
Penalty rank 1 (-2): the loose blue/white box on the field (cam1 x212-262 y232-258) is the aquarium massing, a
bare blue block with a white lid sitting on open lawn east of the entrance with nothing tying it to the park. One
objective: give it real massing and a setting, all data-driven (layout.massing aquarium + palette.massing.aquarium):
  - paved apron (plinth) round the footprint, sunk into the terrain, light paving tone
  - set-back upper tier and a darker roof, so it reads as a building, not a crate
  - glazed entrance canopy on the face toward the entrance spoke
  - a footpath from the apron to the entrance spoke (same deck/edge tones as the path network)
Riders (small, same loop): zone kerb tone moves toward the lawn (penalty rank 2, wedge web), and run_eval copies
every probe screenshot (viewer_ride_*, viewer_tour_*) into state/previews/latest so they are recaptured each loop.
Keep loop 3's tower colours and scale (owner-approved); bricks untouched.

## Acceptance checks
1. Aquarium report: apron and building grounded (base <= ground_min), apron extends >= 5 m past the footprint,
   access path endpoints touch the apron and the entrance spoke (<= 2 m).
2. The separate Evaluator credits back at least 1 of the -2 loose-box deduction (cam1 region) and sees no new
   artifacts (z-fighting apron/terrain, floating slabs).
3. Kerb contrast: mean luminance gap between kerb pixels and the lawn next to them in cam1 drops by >= 30 %.
4. viewer_ride_0_30, viewer_ride_1_45, viewer_tour_30, viewer_tour_97 in state/previews/latest are rewritten by
   this loop's eval (mtime after the eval starts).
5. Gates G1-G4 green, 0 console errors; bricks 9637 and floating 0 unchanged; build <= 60 s; draw calls <= 72.

## Student budget
<= 25 min.
