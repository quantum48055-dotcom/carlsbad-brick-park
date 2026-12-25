# Loop 33 · P3 — z10 Windmill Polder set piece

## Objective (Teacher)
One original piece for z10 ("canals and tulip strips with spinning windmills"): two gallery windmills with brick sails, a canal
(layout.props sheet) with a humpback bridge, and two beds of brick tulips.
Rider, no look change: the render scene merges each zone's bricks into a few meshes and denoises in balanced mode, because
preview frames had grown to 8-11 s each.

## Acceptance checks
1. z10 forms: 0 floating bricks, aligned seam ratio <= 0.30 each, in zone, path clearance >= 3 m; earlier forms' brick counts unchanged (28598).
2. The separate Evaluator reads windmills with sails, a canal with a bridge and tulip rows in Cycles and in the viewer, no stilts.
3. No new artifacts in the fixed cameras or in the earlier detail cameras (merged render meshes look the same).
4. Gates G1-G4 green, build <= 75 s, initial load <= 5.5 MB, draw calls <= 115.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_33.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 31958, floating 0, glb 2.771 MB,
initial 4.678 MB, total 4.678 MB, 104 draw calls, 619692 tris, build 72.5 s.
Built: z10 in scripts/gen_set_pieces.py; build/render_mesh.py merges a zone's bricks into a few meshes for Cycles (render groups by graph colouring keep the bevel glint between flush bricks);
previews denoise in balanced mode. Pass 1 visual 22 (white legs under the sails, struts by the hub, a bridge post in the canal, bevel glints lost on merged meshes); all fixed, the planned wooden shoe dropped: pass 2 visual 24.
Acceptance: 1 TRUE (0 floating, worst seam 0.299, 31958 bricks), 2 TRUE, 3 TRUE, 4 TRUE (72.5 s, 4.68 MB, 104 calls).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
