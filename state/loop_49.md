# Loop 49 · P7 — lawn studs stop at the walls

## Objective (Teacher)
Raised lawn studs near the camera run into house walls and stick out of them by half (detail_abs, detail_market). Leave out every stud
under or cut by the bottom bricks of a building: render/lawnstuds.py from the brick objects, web/lawnstuds.js from the brick
instances of a zone when it loads. Same P7 rule as loop 46.

## Acceptance checks
1. No half studs along the walls in detail_abs, detail_market, detail_windmill, detail_citrus and viewer_detail_market; no bare ring wider than one stud round a building.
2. Loading a zone does not make the viewer stutter: the added step takes under 60 ms for all zones together on this machine.
3. Nothing else changed; gates green.

## Pass 2
A few half studs were left along the brown stall: where the lawn hides the lowest course, the next one sits over 0.25 m up and was
not counted. The limit is now 0.6 m (render/lawnstuds.py and web/lawnstuds.js).

## Result (Evaluator + decide)
Score 99 (last_kept 100, best 100): site 25, brick 15, visual 24, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_49.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.005 MB,
initial 4.106 MB, total 12.232 MB, 126 draw calls, 1274792 tris, build 70.4 s.
web/lawnstuds.js leaves out studs under or cut by the bottom bricks (45 ms for all zones): works. render/lawnstuds.py looked for single brick objects, but the blend holds merged meshes, so walls stayed as they were and the lawn round the palms went bare.
Acceptance: 1 FALSE (Cycles half), 2 TRUE, 3 FALSE.
Decision: REVERT (score 99 is below last_kept 100).
