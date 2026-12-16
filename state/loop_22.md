# Loop 22 · P3 Content — z03 Kite Meadow set piece: an original brick kite tower

## Objective (Teacher)
Next zone per STATE.next_hint. Give z03 Kite Meadow its first set piece: an original kite tower near the z03
hotspot. A whitewashed plinth, a tapered mast with red/white stripes, a yellow collar, and a big diamond kite
standing upright on the collar (concentric red / yellow / blue diamonds with proud dark spars), facing the hotspot.
Needs one small engine addition: a `diamond` prism shape (vertical rhombus slab) in _prism_geometry; no change to
existing shapes. Add a detail_kite camera. Keep loop 3's tower look and scale (owner-approved); all existing forms
must not change.

## Acceptance checks
1. z03_kite_tower: floating_bricks 0, staggered, colour_leak_cells 0, placement ok (path edge >= 3 m, tour >= 6 m),
   corbel_max_run <= 2.
2. Tower, orange, house, lemon trees and butte brick counts identical to loop 21 (1014, 774, 920, 162/168/213/177, 2849; total 6277).
3. The separate Evaluator sees a striped mast carrying a diamond kite in detail_kite (reads as a kite, not a sign or a
   flag), no floaters/stilts, and no look-alike of the reference park.
4. Gates G1-G4 green, 0 console errors; draw calls <= 65; full build <= 60 s.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 89 (= last_kept, best stays 89 at loop 21): site 25, brick 15, visual 18, web 16, code 15. Visual by a separate
Evaluator agent (state/eval_visual_22.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 6847, floating 0,
glb 1.53 MB, 61 draw calls, overview 247k tris, build 41 s.
Built: engine `diamond` prism shape (upright rhombus slab, optional roll_deg about pivot_m; existing shapes unchanged);
z03_kite_tower near the z03 hotspot: white plinth with sand cap, tapered white mast with thin red rings, yellow collar,
a 5.2 x 6.24 m diamond kite tilted 12 deg (concentric red / yellow / blue diamonds, thin reddish-brown spine and cross
spar), and a blue tail with three yellow bows sweeping down to the lawn (built ground-up, < 1 cell sideways per layer).
570 bricks, floating 0, corbel_max_run 2, staggered 0.254, leaks 0, path edge 23.4 m, tour 26.9 m. detail_kite camera.
Earlier forms unchanged (1014, 774, 920, 162/168/213/177, 2849).
Pass 1 (untilted kite, flat cross, multicolour rings, no tail) was reviewed by the separate Evaluator first: it read as a
road sign on a pole (acceptance 3 false). Pass 2 added the tilt, tail, bows, larger blue centre and red rings.
Remaining kite notes (not deducted): tail is straight and reads partly as a brace; two thin corbel stubs with a sky gap
under the kite's lower point; kite face underlit.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (Evaluator), 4 TRUE. Decision: KEEP (gates pass, score >= last_kept - 5, acceptance passes).
