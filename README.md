# Brick Park 3D

An original brick-built theme park on real coastal terrain in Carlsbad, California. One procedural,
data-driven Blender generator is the single source of truth for a three.js WebGL park, Cycles 360°
panoramas and a Cycles cinematic.

> Site note: this project uses the terrain and footprint of the LEGOLAND California Resort site as a geographic reference only. It is not affiliated with, endorsed by or connected to that resort or its owners, and contains none of their names, characters, models, sculptures or artwork.

Site layout: a coarse hand-placed schematic (`schematic_v1`); no OpenStreetMap data ships yet. When it does, credit: © OpenStreetMap contributors (ODbL).

## Layout
- `data/` shared JSON (layout, zones, splines, lighting, palette) read by Blender and the viewer
- `build/` headless Blender generator (`build_scene.py` + one module per layer), functions only.
  `terrain.py`: procedural hillside from `layout.terrain` (ramp, hills, seeded noise, graded pads,
  lagoon basin) + coarse surround falling to the Pacific plane over a beach (`layout.water.ocean.beach`: wobbling
  waterline, low dune, wet and dry sand; loop 28). `flora.py`: flower-field beds as raised rows with soil strips. `brickify.py`: voxel form → 2-cell
  hollow shell → greedy pack (2×4 … 1×1, running bond chosen per layer) → seeded colour jitter →
  stud-overlap structure check; reports bricks, floating_bricks and the aligned-seam ratio. Support
  repacks reuse each unchanged layer's packing (memo), so the support pass only redoes the layers it touched
  Forms are data (`layout.brick_forms`): cylinder/frustum (optional `centre_m` offset), ellipsoid (optional `z_min_m` clip), box, gable and diamond parts (upright rhombus slab, optional `roll_deg` tilt about `pivot_m`).
  `lean_support: true` (lemon trees) prefers layer packings that ground every brick and caps exterior corbel
  columns at 2 cells, then steps the support inward, so overhanging canopies get no stilts (`corbel_max_run`).
- `render/` CPU previews, panoramas, cinematic. `preview.py --preset golden_hour --cams cam1 --prefix gh_` renders one
  lighting preset (sky colours and sun disc size per preset in `lighting.presets`); `scripts/build.sh` renders the
  `lighting.preview_presets` stills after the default ones
- `web/` three.js viewer (three r170 vendored, pinned via import map); sky gradient, ambient light
  and exposure come from `data/lighting.json`, same as the Cycles previews. `?tod=golden_hour` (or the Golden hour
  button) switches the lighting preset. The ambient is image-based
  (`viewer_ambient: environment`): the Cycles sky gradient above the horizon and the lawn bounce below,
  prefiltered, so bricks get the sky's diffuse light and its glossy reflection. The display transform is
  Blender's own: `scripts/gen_view_lut.py` samples Blender's view transform into a 33³ LUT
  (`web/assets/view_lut.bin`, `lighting.viewer_lut`) that `web/tonemap.js` applies as three's custom tone
  mapper (falls back to three's AgX without it). `web/studlod.js` is the stud LOD:
  per zone by camera distance (`layout.stud_lod`), stud geometry near, shader stud relief mid, flat far.
  `massing.py` styles from `palette.massing`: a block can take a paved apron (`layout.massing[].apron_m`, graded flat by a
  `terrain.pads` entry), a set-back upper tier and a glazed entrance canopy facing its `access` footpath (aquarium, loop 27).
  Zone kerbs follow the lawn under them, darkened by `palette.ground.kerb_shade`
  `web/shadow.js` casts one sun shadow map scoped to the view focus (`lighting.viewer_shadow`)
  Bricks are ABS plastic from `palette.material` in both renderers: `build/materials.py` `abs_plastic` (Cycles clear
  coat, Bevel-node edge catch-light, AO seam shadow) and `web/abs.js` (MeshPhysicalMaterial clearcoat, edge normal
  bend faded below a pixel, seam darkening), loop 26
- `eval/` `run_eval.py` (gates G1–G4, IP scan, layout sanity checks, brick metrics, score), `probe.js` (headless viewer probe, LOD state per camera; run_eval copies every probe screenshot, tour and ride stops included, to `state/previews/latest`), `colour_match.py` (viewer vs Cycles region colours), `plan.py` (top-down SVG of the layout data)
- `scripts/gen_layout.py` authors the site schematic into `data/layout.json`, `zones.json`, `splines.json` (seeded; edit and re-run, then the JSON is the source of truth)
- `scripts/gen_coasters.py` rewrites only `splines.coasters`: four original coaster layouts fitted to their zone wedges (in-zone margin, path and water-ride clearance). The `rides` build step builds them; the viewer's Ride mode (`web/ride.js`) rides any of them with energy-based speed
- `ref/` research notes; never shipped, excluded from the IP scan
- `colab/` L4 notebook for final Cycles renders to Google Drive
- `state/` loop state, logs, penalties, blockers, previews; `state/SPEC.md` is the run spec

## Run
```
scripts/bootstrap.sh          # Blender (official build or pip bpy), Node tools, headless Chromium
scripts/build.sh              # build → out/park_raw.glb → instance_bricks.mjs → web/assets/park.glb → previews
python3 eval/run_eval.py      # → out/eval/metrics.json
python3 eval/plan.py          # → out/eval/plan.svg
npx http-server web           # or any static server, then open http://localhost:8080
```
Blender binary (Windows 5.2 / Colab 5.3): `blender -b --python build/build_scene.py -- --out out/park_raw.glb`.
Bricks are linked duplicates (one mesh per brick shape, colour per object); `scripts/instance_bricks.mjs`
folds them into one EXT_mesh_gpu_instancing node per shape per zone with a per-instance `_COLOR_0`.
