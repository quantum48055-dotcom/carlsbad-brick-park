# Loop 47 · P7 — livelier bricks, a little more light

## Objective (Teacher)
Largest open item: big brick faces are one even colour and whites stop well short of white. Give single bricks a wider spread of tone
(palette.jitter.value 0.04 -> 0.09, hue 0.01 -> 0.012), as in a real build from mixed batches, and raise the exposure 0.4 -> 0.6.
Same P7 rule as loop 46: measured and logged; at 100 it cannot be kept, a better look goes into loop 50.

## Acceptance checks
1. Single bricks can be told apart on big faces in cam2, detail_orange and detail_windmill without looking dirty or patchy.
2. Whites are closer to white (99.9th percentile up), nothing important blown, colours not paler than loop 45; tower colours still as approved in loop 3.
3. Viewer matches Cycles as well as before; gates green.

## Result (Evaluator + decide)
Score 99 (last_kept 100, best 100): site 25, brick 15, visual 24, web 20, code 15. Visual by a separate Evaluator agent
(state/eval_visual_47.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35642, floating 0, glb 2.005 MB,
initial 4.105 MB, total 12.247 MB, 126 draw calls, 1274792 tris, build 68.71 s.
palette.jitter.value 0.09 and hue 0.012, lighting exposure 0.6. The wider tone spread is a small gain on big walls; the extra light makes every picture paler (saturation down 2 to 8 percent) and lifts whites by only about 5 levels.
Acceptance: 1 TRUE, 2 FALSE (colours paler), 3 TRUE.
Decision: REVERT (score 99 is below last_kept 100).
