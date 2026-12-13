# Loop 07 · P1 Site — site outline step and clean path network

## Objective (Teacher)
Close the cheapest site and visual penalties in one pass on the site edges and paths
(PENALTIES 1 and 3). Add a `site` build step that builds the resort footprint edge and the
theme-park boundary as their own objects (a low dark-grey brick wall along `park_boundary`, a
thin hedge line along `site_footprint`) and reports objects/count. Clean the path network:
give each path segment its own lift so the spoke/ring/promenade junction stops z-fighting into
a black blob, fillet the promenade's V-kinks round the tower (Chaikin), and narrow the sand
edge band to a thin kerb. Coasters stay for loop 8. Loop 3's tower look and scale stay
untouched (owner-approved baseline).

## Acceptance checks
1. Site step: steps.site.objects non-empty, steps.site.count == 2 (footprint edge + park wall),
   and eval expected_counts includes `site`; the park wall sits on the built ground (lift range
   0–0.6 m above grid_height at every sample).
2. Junction: path segments have distinct lifts (≥ 0.02 m apart); cam1 junction box
   x245-255 y207-216 has no pixel with all channels < 40.
3. Promenade: max turn angle between consecutive promenade segments ≤ 20° (was 34.7°), still
   clear of the tower footprint by ≥ 3 m; tour regenerated: 0 lagoon, 0 off-path samples.
4. Edge band: sand edge colour only within the outer 6 % of each path half-width.
5. Gates G1–G4 green, zero console errors, floating_bricks 0, bricks = 1014, initial load ≤ 10 MB,
   tower region diff vs best/cam2 ≤ 2/255.

## Student budget
≤ 25 min. Coasters, ride mode, viewer AA and hotspot UX stay for later loops.
