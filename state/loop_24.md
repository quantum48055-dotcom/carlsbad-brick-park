# Loop 24 · P3 Content — z05 Lantern Night Market set piece: an original lantern market lane

## Objective (Teacher)
Next zone per STATE.next_hint (phase item beats the S-size polish rows; no gate failed, no reverts in the last 2 loops).
Give z05 Lantern Night Market its first set piece: a short market lane running north-south about 20 m south-east of
the z05 hotspot, with two original stalls on each side facing the lane (tan / reddish-brown walls, white counter, dark
serving hatch, striped gable awnings in red/white, orange/white, yellow/red, dark-blue/yellow), four standing paper
lanterns on dark posts at the lane corners (red/orange bodies with yellow caps) and a small food cart at the south end.
Data only (existing box / gable / cylinder / ellipsoid parts, lean_support). Add a detail_market camera looking down
the lane from the north. Keep loop 3's tower look and scale (owner-approved); existing forms must not change.

## Acceptance checks
1. z05_lantern_market: floating_bricks 0, staggered, colour_leak_cells 0, placement ok (in zone, path edge >= 3 m,
   tour >= 6 m), corbel_max_run <= 2.
2. Earlier forms' brick counts identical to loop 23 (tower 1014, orange 774, house 920, lemons 162/168/213/177,
   butte 2849, kite 570, fountain 1852).
3. The separate Evaluator sees a lane of market stalls with striped awnings and standing lanterns in detail_market
   (reads as a night-market lane, not as sheds or a building block), no floaters/stilts, no look-alike of the
   reference park.
4. Gates G1-G4 green, 0 console errors; draw calls <= 75; full build <= 60 s.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 89 (= last_kept, best stays 89 at loop 21): site 25, brick 15, visual 18, web 16, code 15. Visual by a separate
Evaluator agent (state/eval_visual_24.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 9637, floating 0,
glb 1.69 MB, initial 3.53 MB, 71 draw calls, overview 281k tris, build 48 s, avg frame ~55-75 ms.
Built: z05_lantern_market about 20 m south-east of the z05 hotspot: a north-south lane with two stalls a side facing
the lane (dark-blue / reddish-brown / dark-green walls, white counter protruding one stud, black serving hatch,
4-stripe gable awnings red/white, azure/white, orange/white, dark-blue/yellow), four standing paper lanterns on dark
posts at the lane corners (red/orange ellipsoid bodies, yellow ring and cap) and a red food cart with black wheels
and a white steamer at the south end. 938 bricks, floating 0, corbel_max_run 1, staggered 0.229, leaks 0, path edge
13.8 m, tour 17.3 m, 4.08 m tall. detail_market camera from the south end looking north. Data only, no engine change.
Earlier forms unchanged (1014, 774, 920, 162/168/213/177, 2849, 570, 1852).
Passes: pass 0 (small 0.42 m lanterns, 0.4 m stripes, tan walls) - lanterns read as orange crosses, tan renders grey;
pass 1 (bigger lanterns, 0.6 m stripes, coloured walls, camera from the hotspot side) reviewed by the separate
Evaluator: reads as stalls (acceptance 3 true) but near stall showed its back, cart out of frame, yellow/red awning a
patchwork; pass 2 (south camera, azure/white awning) also acceptance 3 true, visual 18, no +1 (cart cut by frame
edge, near lanterns hide the fronts, only the west hatches show, stripes read as checker, lane floor is plain grass).
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (Evaluator), 4 TRUE (71 draw calls, build 48 s). Decision: KEEP (gates pass,
score >= last_kept - 5, acceptance passes).
