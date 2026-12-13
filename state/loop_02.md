# Loop 02 · P0 Foundation

## Objective (Teacher)
Research the reference site and turn it into shared data: `ref/brief.md` (real names, never shipped),
a coarse site layout in `data/layout.json` (site footprint, park boundary, entrance, procedural terrain
parameters, water, building massing, backdrop flower bands, ocean), 11 zones with ORIGINAL names,
themes, boundaries and hotspots in `data/zones.json`, original coaster / tour / boat splines in
`data/splines.json`, and an extended `state/ip_denylist.txt`.
OSM and USGS were refused in loop 1; try one other source for each, then fall back to a hand-placed
schematic from public descriptions (no map or satellite tracing).

Guard against score inflation: data alone must not earn points that need built geometry or viewer
features. The eval gets layout sanity checks and only credits zones/water/coasters/massing when the
build reports them, and tour/ride/hotspots/panos when the viewer reports them.

## Acceptance checks
1. `ref/brief.md` lists the real lands, coasters, water rides, buildings and sub-brands with a
   real-land → original-zone mapping, and every original zone name/theme is unrelated to its real land.
2. `state/ip_denylist.txt` has ≥ 60 terms covering sub-brands, land names, ride names and licensed
   characters, and the IP scan reports 0 hits over shipped text, filenames and GLB names.
3. `data/zones.json` has 11 zones, each with a non-empty name, theme, closed boundary and hotspot;
   eval layout checks pass: boundaries valid and non-overlapping, inside the site footprint,
   hotspot inside its own zone, every coaster inside its zone, site footprint area 128 acres ± 15 %.
4. `data/splines.json` has 4 coaster loops, a closed tour through all 11 hotspots and ≥ 2 boat channels;
   `data/layout.json` has ≥ 8 water-ride footprints, water, massing (2 hotels, aquarium, water park).
5. Clean build + eval stay green (G1–G4), and the scorer no longer awards data-only points.

## Student budget
≤ 25 min. Cheap visual wins (PENALTIES ranks 2, 5, 6) are out of scope this loop.

## Evaluator (separate subagents, artifacts + rubric only)
- First pass: G4 FAIL on names. z11's first theme (rainforest gorge + canopy coaster) kept the real
  land's jungle/explorer setting; z04's boat-ride name echoed the real lake ride; denylist missed
  some characters; scorer still paid 3 site points for data alone. Acceptance 1 and 5 failed.
- Fix round (Student): z11 → Frost Hollow (winter village, Toboggan Run, Icefloe Drift); z04 → Mosaic
  Lagoon (Mosaic Rowboats, Fountain Paddle Pond); +11 denylist terms (86 total); site/web credits now
  need built geometry, passing layout checks and viewer-reported features; boat channels must stay in
  water, coasters may not run through water rides; boat channels follow their ride footprints;
  README documents gen_layout.py, plan.py and ref/.
- Re-check: G4 passes (names unrelated, 0 hits, images clean), acceptance 1–5 pass, visual 3/25.
  Score 22 (site 0, brick 0, visual 3, web 4, code 15). Loop 1's 25 included 3 data-only site points
  that the tightened scorer no longer awards; nothing built regressed.

## Decision
KEEP. Gates pass, 22 ≥ last_kept − 5 (20), acceptance passes. Best stays 25 (loop 01).
