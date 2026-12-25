# Loop 42 · P6 — scene polish before the final pictures

## Objective (Teacher)
Everything the final pictures will show up close: path kerbs reach into the ground, coaster curves without cusps on fewer dark
supports, a flower field of uneven beds instead of a striped rug, hotels and aquarium built from large bricks with roof studs,
no crease where the fine site tile meets the surround.

## Acceptance checks
1. No path edge floats: every path side carries a kerb face into the ground (checked in the mesh) and the Evaluator sees no gap.
2. Coasters: smallest plan radius >= 6.5 m on all four, no clearance or clash check fails, supports read as thin dark posts.
3. The Evaluator removes at least one of the listed deductions (floating paths, terrace edges, flower rug, coaster residue, aquarium massing) and names no new flaw.
4. Gates G1-G4 green, phone <= 400 k triangles, first download <= 4.2 MB, no console errors.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 99 (last_kept 98, best 98): site 25, brick 15, visual 24, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_42.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 1.823 MB,
initial 3.816 MB, total 8.218 MB, 122 draw calls, 1235028 tris, build 89.9 s.
Built: kerb faces under every path side and plain junctions (build/paths.py), plan corners rounded to >= 7 m on all four coasters and supports every 9 m in dark grey (scripts/gen_coasters.py), flower beds of uneven width with a colour per stretch, three tracks and leaf patches (build/flora.py), wall bricks 2.4 x 1.2 m and roof studs on hotels and aquarium, one mesh hidden on phones (build/massing.py), site tile eased onto the 50 m surround grid, cells cut on their flatter diagonal, skirt with its own corners (build/terrain.py).
Acceptance: 1 TRUE (kerb faces on all sides; evaluator saw no gap), 2 TRUE (7.0 to 7.2 m; clearance checks pass), 3 FALSE in part: three deductions removed (floating paths, coaster residue, aquarium massing) but new flaws named (navy bands speckle in the viewer, open flower bed ends), 4 TRUE. Kept on the score rule.
Decision: KEEP (gates pass and score 99 beats 98).
