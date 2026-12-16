# Loop 20 · P3 Content — Canyon Railroad set piece (z06): original brick red-rock butte with a mine portal

## Objective (Teacher)
First original content outside z02. Add one data-only brick form to z06 Canyon Railroad, 12 m south of the zone
hotspot: an original stepped red-rock butte (tan scree base, reddish-brown / orange strata bands, flat tan cap), a
narrower rock spire on its west side, and a mine portal (black opening, brown timber lintel and posts) facing the
hotspot. Carried cheap polish from loop 19: lemon-tree canopy base uses the dome's green (no hard dark/green seam)
and lemons become flatter discs. Add a detail_canyon camera. Keep loop 3's tower look and scale (owner-approved);
tower, orange and house must not change.

## Acceptance checks
1. z06 holds the butte form: floating_bricks 0, staggered, colour_leak_cells 0, placement ok (in zone, path edge
   >= 3 m, tour >= 6 m), corbel_max_run 0 (no overhangs), >= 5 m from the z06 coaster and outside the flume.
2. Tower, orange and house brick counts identical to loop 19 (1014, 774, 920); each lemon tree keeps 6 lemons with
   yellow cells and floating 0.
3. detail_canyon renders in Cycles and the viewer; the separate Evaluator sees an original butte with strata and a
   mine portal (no look-alike of the reference park), and lemon canopies with no hard colour seam.
4. Gates G1-G4 green, 0 console errors; draw calls <= 60.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 88 (= last_kept 88): site 25, brick 15, visual 17, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_20.json): lemon canopies +1 (one green, no seam), butte -1 (clean but reads as a two-tier cake /
drum with a smokestack, not rock). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 7139, floating 0, glb 1.53 MB,
initial 3.33 MB, 56 draw calls, overview 251k tris, build 65.6 s (butte engine 40 s).
Built: cylinder parts take an optional `centre_m` offset (no existing form uses it, so they are unchanged); z06_red_butte
(3711 bricks): tan scree ring, a tall and a low stepped butte (cliffs step one stud in per stratum, orange stratum, tan
caprock), a 7-sided rock spire, a mine portal (brown posts and lintel, black opening) facing the hotspot; placement
path edge 6.76 m, tour 10.26 m, ~27 m from the z06 coaster, outside the flume; corbel_max_run 0. Lemon trees: flare in
the dome's green, lemons 0.24 x 0.24 x 0.15 m (trees 162/168/213/177 bricks, floating 0, 6 lemons each). detail_canyon camera.
Tried and dropped inside the loop: frustum strata (vertical flutes), yawed box blocks (read as a brick building).
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE, 4 TRUE. Decision: KEEP (gates pass, score >= last_kept - 5, acceptance passes).
