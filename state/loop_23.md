# Loop 23 · P3 Content — z04 Mosaic Lagoon set piece: an original tiered mosaic fountain

## Objective (Teacher)
Next zone per STATE.next_hint. Give z04 Mosaic Lagoon its first set piece: an original three-tier fountain standing
in the middle of the lagoon (inside the rowboat loop). A wide white basin rising out of the water with a band of
alternating coral / yellow / azure / lime mosaic tiles under a sand rim and a blue water top; a white pedestal with
coloured rings; an azure first bowl and a yellow second bowl, each widening at most one stud per layer and carrying
a blue water disc; a yellow ball finial. Data only (existing cylinder / box / ellipsoid parts, lean_support). Add a
detail_fountain camera from the south shore side. Keep loop 3's tower look and scale (owner-approved); all existing
forms must not change. Kite tail polish deferred (one objective per loop).

## Acceptance checks
1. z04_lagoon_fountain: floating_bricks 0, staggered, colour_leak_cells 0, placement ok (in zone, path edge >= 3 m,
   tour >= 6 m), corbel_max_run <= 2.
2. Earlier forms' brick counts identical to loop 22 (tower 1014, orange 774, house 920, lemons 162/168/213/177,
   butte 2849, kite 570).
3. The separate Evaluator sees a tiered fountain with a mosaic tile band in detail_fountain (reads as a fountain,
   not a cake stand or a tower), no floaters/stilts, and no look-alike of the reference park.
4. Gates G1-G4 green, 0 console errors; draw calls <= 70; full build <= 60 s.

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 89 (= last_kept, best stays 89 at loop 21): site 25, brick 15, visual 18, web 16, code 15. Visual by a separate
Evaluator agent (state/eval_visual_23.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 8699, floating 0,
glb 1.63 MB, 66 draw calls, overview 270k tris, build 46 s.
Built: z04_lagoon_fountain in the middle of the lagoon, base at the water line (embed_m -0.85, so no hidden underwater
bricks): low white basin with a band of 32 small orange / yellow / azure / lime tiles, a raised sand rim (ring of box
segments) round a sunk blue water top, short white pedestal with an azure ring, azure first bowl (0.85 -> 1.7 m over
6 layers) and yellow second bowl, each with a raised white rim round sunk blue water, yellow ellipsoid finial.
1852 bricks, floating 0, corbel_max_run 2, staggered 0.258, leaks 0, path edge 43.4 m, tour 46.4 m, 6.24 m tall.
detail_fountain camera (south side, looking slightly down). Earlier forms unchanged (1014, 774, 920, 162/168/213/177,
2849, 570). Data only, no engine change.
Pass 1 (9.4 m tall, long pedestal, deep funnel bowls, flat water tops) was reviewed by the separate Evaluator first:
it read as a tower / lighthouse (visual 17, acceptance 3 false). Pass 2 halved the height, shortened the pedestal,
sank the water below raised rims and used small tiles. Hollow shells (thickness 2-3) left ungrounded bowl ceilings or
>0.3 aligned seams, so the fountain is packed solid (shell_thickness 99); the bowl edge must sit inside the column
below it (column radius > bowl start radius), else single edge cells float.
Remaining fountain notes (not deducted, block +1): azure bowl still funnel-like, water in the upper bowls hard to see,
no falling water, finial reads as a drum, hotspot 4 pole crosses the fountain in tour_97.
Acceptance: 1 TRUE, 2 TRUE, 3 TRUE (Evaluator), 4 TRUE. Decision: KEEP (gates pass, score >= last_kept - 5, acceptance passes).
