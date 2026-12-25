# Loop 35 · P3 — visitors, palms, trees, lamps and benches

## Objective (Teacher)
Life over the whole park: low-poly visitors (plain sculpted people, never toy-figure shapes), brick palms, trees and shrubs along the
paths and around the zones, lamps and benches. Placement in data/scatter.json (scripts/gen_scatter.py), species packed once by the brick
engine (build/scatter.py), viewer planting LOD with two meshes per species (web/scatterlod.js).

## Acceptance checks
1. Every species: 0 floating bricks, aligned seam ratio <= 0.30; nothing placed on paths, water, rides, buildings or set pieces.
2. The separate Evaluator reads palms, trees, visitors, lamps and benches in Cycles and in the viewer; visitors are not toy figures.
3. No new artifacts in the fixed cameras or the detail cameras; set pieces are not hidden by planting.
4. Gates G1-G4 green, build <= 90 s, initial load <= 6 MB, draw calls <= 145, triangles <= 1.5 M, no console errors.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_35.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 4.002 MB,
initial 5.949 MB, total 5.949 MB, 119 draw calls, 1133260 tris, build 73.92 s.
Built: scripts/gen_scatter.py -> data/scatter.json, build/scatter.py (7 species packed once, full mesh and light hull), build/people.py, web/scatterlod.js, new camera detail_promenade, scripts/copy_data.py
(web data without whitespace). First probe timed out: the LOD split did not find the renamed nodes and drew 4.4 M triangles; fixed, 1.13 M. Visual 24: planting hides most terrace risers (-2 -> -1), new -1 for palms cropped in the tour view.
Acceptance: 1 TRUE (all species 0 floating, worst seam 0.255), 2 TRUE, 3 TRUE, 4 TRUE (73.9 s, 5.95 MB, 119 calls, 1.13 M tris).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
