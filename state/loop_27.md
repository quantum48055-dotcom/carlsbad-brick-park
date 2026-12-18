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

## Result (Evaluator + decide)
Score 93 (last_kept 91, new best): site 25, brick 15, visual 22, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_27.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 9637 (unchanged), floating 0, glb 1.71 MB,
initial 3.56 MB, 71 draw calls, 281k tris, build 56.7 s.
Built: build/massing.py block_building takes an apron (layout.massing[].apron_m; plinth + sand rim), a set-back tier and a
glazed entrance canopy on posts facing the block's access line (palette.massing.aquarium apron/tier/canopy); aquarium
recoloured white body, azure glazing, medium-blue roofs. A terrain pad (aquarium_apron) grades the block flat: the first build
put the apron on the raw slope and made a 6.6 m plinth. New path segment aquarium_walk from the entrance spoke to the apron
(also emitted by scripts/gen_paths.py). Site wall and hedge clearance include the apron. build/zones.py kerbs take the lawn
colour under them x palette.ground.kerb_shade 0.82 (roughness 0.85). eval/run_eval.py copies every probe screenshot to
state/previews/latest. New camera detail_aquarium.
Acceptance: 1 TRUE (apron and building grounded on 58.03 m, apron 6 m past the footprint, walk ends overlap spoke and apron
by 1 m), 2 TRUE (Evaluator +1 of 2 for the box, no z-fighting or floaters), 3 TRUE (kerb gap to lawn on changed kerb pixels
14.6 -> 7.6 cam1 = -48%, viewer_cam1 -67%), 4 TRUE (ride/tour shots rewritten 45-51 s after the eval started, md5 differs from
best), 5 TRUE (gates, 9637 bricks, 0 floating, 56.7 s, 71 draw calls).
Decision: KEEP (gates pass, score 93 > last_kept 91).
