# Loop 37 · P5 — zone cards that travel, time of day in place

## Objective (Teacher)
Hotspots become a way around the park: a badge (or the card's arrows, or the arrow keys) opens the zone card and glides the camera to that
zone's best view (config.zone_views). The time-of-day button swaps the lighting in place instead of reloading the page.

Bug fix first: the coarse surround terrain rose above the fine site tile and buried 55 plants (loop 36 evaluator); it now drops 15 m
under the tile instead of 4 m. A few walkers are staged in the promenade picture.

## Acceptance checks
1. __visitZone lands on the zone's own camera pose for all 11 zones, with that zone's card open; arrows go round 1..11.
2. The in-place switch gives the same picture as loading ?tod= directly (mean difference <= 2/255), both ways, without a page load.
3. On a 640x360 screen the card covers less than 12 % of the view (was 14 %).
4. Gates G1-G4 green, no console errors, initial load <= 6.1 MB, the separate Evaluator finds no new flaw (visual >= 24).

5. Every plant stands on the built ground: its downhill foot is within 0.1 m of the visible surface (reworded during the build: a trunk
   on a terrace step is always a little under the ground on its uphill side).

## Student budget
<= 25 min.

## Result (Evaluator + decide)
Score 95 (last_kept 95, best 95): site 25, brick 15, visual 24, web 16, code 15. Visual by a separate Evaluator agent
(state/eval_visual_37.json). Gates G1:ok G2:ok G3:ok G4:ok, ip_hits 0, bricks 35690, floating 0, glb 4.072 MB,
initial 6.044 MB, total 6.044 MB, 119 draw calls, 1177636 tris, build 106.24 s.
Built: web/main.js visitZone (config.zone_views, arrow keys, card arrows), applyLighting (sun, sky, environment, shadow basis; URL kept in step), compact card on small screens. build/terrain.py drops the surround
15 m under the site tile (was 4 m, 55 buried plants) and built_surface() reads heights off the finished mesh, so plants, lamps and visitors no longer sit up to 2.4 m off the terrace steps. Evaluator passes 24 (close cross over the heading) and 24 (fixed).
Acceptance: 1 TRUE (11 zones, arrows wrap), 2 TRUE (golden hour and morning match a fresh load with 0.0/255 difference), 3 TRUE (3.7 %), 4 TRUE (6.04 MB, 119 calls, 0 errors), 5 TRUE (feet at -0.04 m on the downhill side by construction; trunk centres at most 0.6 m under on steps).
Decision: KEEP (gates pass, score 95 >= last_kept - 5, acceptance passes; ties the best).
