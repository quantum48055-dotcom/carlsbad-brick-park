# Loop 43 · P6 — lawns as studded base plates

## Objective (Teacher)
The lawns are the largest surface in every picture and the least brick-like one. Draw them as studded base plates (stud rows, plate
joints, a slightly different tone per plate) from the position alone, the same numbers in Cycles and in the viewer, nothing to
download. Repair the flaws loop 42 left: speckled hotel window bands, open flower bed ends, shadow lines under the zone edging.

## Acceptance checks
1. Studs show on the lawns within about 100 m in Cycles and in the viewer, fade out before they shimmer, and do not cross paths, water or the beach.
2. No download growth above 0.3 MB, no more draw calls or triangles than loop 42 plus 2 %; phone <= 400 k triangles.
3. The Evaluator closes at least two of: speckled hotel bands, flower bed ends, terrace lines; and names no new scored flaw from the lawns.
4. Gates G1-G4 green, no console errors.

## Student budget
<= 25 min.

## Pass 2 (after the Evaluator's first look, 24)
Viewer studs fade by the mean pixel width instead of the longest side (no bald band); wall courses run only between the glazing, so
no two surfaces lie centimetres apart behind the hotel windows; the zone edging lies flat on the finished ground; Frost Hollow's snow
carries studs; far phone trees are drawn 1.45 times larger so belts stay belts; the panorama shows a drag hint.

## Result (Evaluator + decide)
Score 99 (last_kept 99, best 99): site 25, brick 15, visual 24, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_43.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.875 MB,
initial 3.873 MB, total 8.493 MB, 122 draw calls, 1253366 tris, build 108.32 s.
Built: build/materials.py base_plate + web/lawn.js (same numbers, palette.ground_studs: 0.8 m stud rows, 25.6 m plates, tone per plate, grass only), wall courses only between the glazing and none below ground (build/massing.py), upper tier and canopy bricked, closed flower bed ends, zone edging flat on the finished ground, studs on Frost Hollow's snow (build/sculptures.py), larger far trees on phones, drag hint in panoramas.
Acceptance: 1 TRUE (evaluator, from stills), 2 TRUE (total +0.28 MB, triangles +1.5 %, calls 122, phone 390 k), 3 TRUE (hotel speckle, bed ends and terrace lines closed), 4 TRUE. The trim of buried bricks and of studs under set pieces and on sand came after the last Evaluator look; gates and probe were run again after it.
Decision: KEEP (gates pass, all acceptance checks true, score 99 equals the best).
