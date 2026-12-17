# Loop 25 · P3 (midpoint check-in) — ground reads as one landscape: no pie-chart seams, park feathers into the hillside

## Objective (Teacher)
Midpoint re-plan first (see "Re-plan" below). Score has been flat at 88-89 since loop 17: new set pieces earn no
credit, while two terrain deductions carried since loop 5-9 cost 5 points and are cheap to attack in data/terrain
colour: flat pie-chart terraces (-3, with ground mottle) and park as a plate on a flat field (-2). One objective:
the terrain colour stops drawing the zone wedges and the park rim. Lawn tone is weighted by distance to the park's
outer edge (one feather for the whole park, not per zone), so internal zone boundaries no longer turn back to the
darker hillside tone; the outer feather is wide (>= 40 m) and noise-jittered so there is no hard plate rim; a soft
mown-stripe / patch variation breaks up the flat wedges. Heights unchanged (terrace grading stays). Keep loop 3's
tower look and scale (owner-approved); every form's bricks unchanged.

## Acceptance checks
1. Terrain colour step across internal zone boundaries <= 3/255 mean on 20 sampled boundary crossings (was a
   darker seam; measured on the exported vertex colours).
2. Outer park edge: lawn weight goes 0 -> 1 over >= 40 m with jitter (no single-ring step); measured on samples.
3. The separate Evaluator no longer sees pie-chart wedges or a plate rim in cam1/cam3 (credits back at least one of
   the -3 terraces / -2 plate deductions), no new artifacts.
4. Gates G1-G4 green, 0 console errors; brick counts identical to loop 24 (9637 total); build <= 60 s.

## Student budget
<= 20 min (10 min of this loop went to the midpoint re-plan).

## Result (Evaluator + decide)
Score 90 (last_kept 89, new best): site 25, brick 15, visual 19, web 16, code 15. Visual by a separate Evaluator
agent (state/eval_visual_25.json). Gates G1-G4 pass, 0 console errors, ip_hits 0, bricks 9637 (unchanged), floating 0,
glb 1.69 MB, initial 3.53 MB, 71 draw calls, overview 281k tris, build 55.9 s.
Built: terrain.lawn_edges (exterior edges of the zone union, internal zone-zone edges dropped) + terrain.lawn_weight
(signed distance to that edge, +-12 m noise jitter, eased from -42 m outside to +18 m inside; a point on a shared
zone edge counts as inside) replace the per-zone terrace weight in the ground colour; +-35 % mown-patch noise on the
lawn mix (38 m). layout.terrain.lawn holds the numbers. Heights, kerbs, paths and every form unchanged.
Measured (exported colour function): darker seam at 136 internal boundary crossings mean 0.3/255, max 2.9/255
(loop 24 formula: a full drop to the hillside tone on every boundary); outer feather 1 %->99 % over 41-81 m
(min 41 m, mean 59 m) on 36 rays. First build had grid nodes exactly on shared zone edges falling out of every
polygon (dark radial streaks); fixed before the scored build.
Evaluator: terraces -3 -> -2 (boundary dips cam1 (420,200) 23 -> 13 luminance, lawn mottle std 9.9 -> 7.7, rim now a
soft ramp); plate on field stays -2 because that deduction is the loose blue/white box at cam1 x212-262 y232-258,
not the lawn rim; no new artifacts (all changed pixels lighter, Cycles and viewer changed the same region). Still
drawing the wedge web: radial spokes, hub ring and the dark-green zone kerbs (darker in the viewer).
Acceptance: 1 TRUE (0.3/255), 2 TRUE (min 41 m), 3 TRUE (Evaluator, +1), 4 TRUE (gates, 9637 bricks, 55.9 s).
Decision: KEEP (gates pass, score > last_kept).

## Midpoint re-plan (loop 25, Teacher <= 10 min; total stays 50)
Score curve: L1 25, L2 22, L3 46, L4 60, L5 64, L6 72, L7 75, L8 82, L9 83, L10-13 84, L14 85, L15 86, L16 87,
L17 88, L18 88 (revert), L19-20 88, L21-24 89, L25 90 (state/previews/score_curve.svg). Plateau since L17: set pieces
earn no credit until polished, while the large deductions are look-dev items (matte ABS -3, terraces/ground -2,
plate box -2) that the plan put in P4 (28-33). Re-plan pulls look-dev forward and fits the remaining content after it:
  26-29 P4 look-dev first: 26 ABS plastic material in Cycles + three.js (roughness ~0.25, clearcoat, bevel
        catch-light, seam AO; keep loop 3 tower colours and scale); 27 loose blue/white box on the field
        (sink/replace) + softer zone kerbs; 28 baseplate stud-grid grass close up + coast strip; 29 sky + coastal
        haze, morning + golden-hour presets, AgX match check.
  30-35 P3 content: z07-z11 one original set piece each (30-34), low-poly visitors + palms (35); polish
        items (cart framing, kite tail, fountain water) folded into the loop that touches the zone.
  36-40 P5 WebGL: zone lazy-load + loader, hotspot cards + time-of-day toggle, ride/tour polish, gltf budget pass
        (KTX2/WebP), OSM credit (+ WebXR stretch only if time).
  41-45 P6 photoreal: hotspot panos (web -4), ride-along + flythrough, 6 hero stills (CPU previews), render_l4.ipynb
        dry run; loop 45 NEEDS-YOU (run on L4).
  46-49 P7 penalty hill-climb; 50 P8 release.
Default if the owner gives no answer before loop 26: this plan.
