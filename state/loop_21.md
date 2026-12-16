# Loop 21 · P3 Content — make the z06 Canyon Railroad butte read as rock

## Objective (Teacher)
PENALTIES rank 0 (-1, effort S, data only). Reshape z06_red_butte so it reads as eroded red rock, not a two-tier
cake with a smokestack: 3-4 overlapping rock stacks of different heights and offsets (uneven outline and skyline),
continuous strata of uneven thickness across all stacks (reddish-brown, orange, a dark brown seam), a warmer sand cap
instead of grey-rendering tan, a tapered stepped spire, and a mine portal whose timber frame stands proud of the rock
so the black opening reads recessed. Keep loop 3's tower look and scale (owner-approved); tower, orange, house and
lemon trees must not change. Keep the butte at or under ~3.7k bricks so build time does not grow.

## Acceptance checks
1. z06_red_butte: floating_bricks 0, staggered, colour_leak_cells 0, placement ok (path edge >= 3 m, tour >= 6 m),
   corbel_max_run 0, bricks <= 3800.
2. Tower, orange, house brick counts identical to loop 20 (1014, 774, 920); lemon trees unchanged.
3. The separate Evaluator sees an irregular rock mass with uneven strata, a tapered spire and a recessed portal in
   detail_canyon (no cake/drum read), and no look-alike of the reference park.
4. Gates G1-G4 green, 0 console errors; draw calls <= 60; full build <= 70 s.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 89 (last_kept 88, new best): site 25, brick 15, visual 18, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_21.json): the butte's -1 (cake/drum read) is removed; no regressions elsewhere. Gates G1-G4 pass,
0 console errors, ip_hits 0, bricks 6277, floating 0, glb 1.50 MB, 56 draw calls, overview 241k tris, build 39.3 s
(was 65.6 s; butte engine 22 s, was 40 s).
Built (data only, plus one palette colour `pitch_black` for the mine opening): z06_red_butte rebuilt as four overlapping
faceted stacks (5-8 segments) of different heights; each upper tier drifts toward one side by most of its step-in, so
that side stays a near-vertical cliff with no overhang; tier steps sit off the strata rows, so the reddish-brown /
dark-brown seam / orange bands run at fixed heights across all cliffs; a small notched sand cap on the tallest stack;
a four-step off-centre spire; rubble piles at the foot instead of a scree ring; a near-black portal set back between
two rock cheeks under the timber lintel. 2849 bricks, floating 0, corbel_max_run 0, staggered (0.225), leaks 0,
path edge 7.19 m, tour 10.69 m. Tower, orange, house unchanged (1014, 774, 920); lemon trees unchanged.
Tried inside the loop and dropped after a separate Evaluator pass each: (1) stacks stepping in on every stratum with a
sand cap on each (still a tiered cake with icing bands and frosting lumps), (2) uneven step-ins + dipping, partial
orange bands (still a cake: bands sat on each tier rim). A protruding timber frame over air needed corbels, so the
recess comes from rock cheeks instead.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (Evaluator), 4 TRUE (build 39 s <= 70). Decision: KEEP (gates pass, score > last_kept).
