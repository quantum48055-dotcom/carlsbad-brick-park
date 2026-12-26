# Brick Park 3D

An original brick-built theme park on a coastal site in Carlsbad, California. One procedural, data-driven Blender
generator is the single source of truth for a web park (three.js), 360° panoramas, a ride film, a flythrough and stills.

> Site note: this project uses the terrain and footprint of the LEGOLAND California Resort site as a geographic reference only. It is not affiliated with, endorsed by or connected to that resort or its owners, and contains none of their names, characters, models, sculptures or artwork.

Site layout: a coarse hand-placed schematic (`schematic_v1`); no OpenStreetMap data ships. If it ever does, credit
© OpenStreetMap contributors (ODbL).

## See it
- **Web park:** serve the `web/` folder with any static server and open it: `npx http-server web`, then http://localhost:8080.
  Orbit, guided tour, coaster ride, eleven zone cards, a 360° picture in each zone, morning and golden hour. Add
  `?tod=golden_hour` for evening light, `?quality=low` for the phone version on any device.
- **Panoramas:** `web/assets/panos/z01.webp` to `z11.webp`.
- **Films and stills:** `media/` (ride along the Garden Loop coaster, flythrough, six stills).
- **Score of every loop:** `state/loops.csv`, drawn in `state/score_curve.svg`. What changed when: `CHANGELOG.md`.

## Build it on Windows (Blender 5.2)
1. Install Blender 5.2, Node 22, Git and Python 3.
2. In PowerShell, in the cloned folder:
```
npm ci
$b = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $b -b --factory-startup --python build/build_scene.py -- --out out/park_raw.glb
python scripts/copy_data.py data/layout.json data/zones.json data/splines.json data/lighting.json data/palette.json out/ride_rails.json
node scripts/instance_bricks.mjs out/park_raw.glb out/park_inst.glb out/instancing.json
npx gltf-transform dedup out/park_inst.glb out/park_dedup.glb
npx gltf-transform prune out/park_dedup.glb out/park_prune.glb
node scripts/split_zones.mjs out/park_prune.glb web/assets
```
3. Pictures, with an NVIDIA RTX card (leave out `--device OPTIX` to use the processor):
```
& $b -b --factory-startup --python render/panos.py -- --width 8192 --samples 256 --device OPTIX --outdir out/panos
& $b -b --factory-startup --python render/cinematic.py -- --what stills --size 3840x2160 --samples 384 --device OPTIX
& $b -b --factory-startup --python render/cinematic.py -- --what ride --size 1920x1080 --samples 96 --device OPTIX
& $b -b --factory-startup --python render/cinematic.py -- --encode ride
```
Every picture and film frame is its own file and finished files are skipped, so a stopped render goes on where it was.
`--encode` needs ffmpeg on the path. `out/park.blend` opens in Blender like any other file.

## Final renders on Colab (L4)
Open `colab/render_l4.ipynb` in Colab, choose an L4 GPU and run the cells from top to bottom. It clones this repo, installs
Blender, builds the park and renders panoramas (8192 px), stills (4K), ride and flythrough (1080p) into
`MyDrive/blender/brick_park`. `DRY_RUN = True` checks every step with tiny pictures first. The last cell makes 4096 px copies of
the panoramas: drop them over `web/assets/panos/`, or change the addresses under `panos` in `web/config.json`.

## Build it on Linux
```
scripts/bootstrap.sh          # Blender (official build or pip bpy), Node tools, headless Chromium
scripts/build.sh              # build, web files, preview pictures (add --no-previews to skip those)
python3 eval/run_eval.py      # gates, layout checks, IP scan, viewer probe, score: out/eval/metrics.json
```

## How it fits together
- `data/` JSON read by Blender and the viewer alike: `layout.json` (site, paths, buildings, brick set pieces, props, cameras),
  `zones.json`, `splines.json` (tour, coasters), `lighting.json` (sky, clouds, sun, presets), `palette.json` (colours, brick
  plastic, lawn studs), `scatter.json` (plants, visitors, lamps), `panos.json`, `cinematic.json`.
- `build/` the generator, functions only, one module per layer. `brickify.py` turns shapes into real brick layouts: voxels,
  hollow shell, greedy packing in running bond, then a check that every brick is held by a stud. `terrain.py`, `paths.py`,
  `zones.py`, `massing.py` (hotels, aquarium, water area), `rides.py` (coasters), `flora.py` (flower field), `sculptures.py`
  (cable cars, bunting, ice, snow), `scatter.py` (brick plants), `people.py`, `farlod.py` (light versions for phones),
  `materials.py`, `render_mesh.py`, `export.py`.
- `scripts/` `gen_*.py` write the data files (edit and run again, or edit the JSON); `instance_bricks.mjs` folds equal bricks into
  GPU instances; `split_zones.mjs` cuts the park into a first file, planting and one file per zone; `gen_clouds.py` draws
  the clouds; `gen_view_lut.py` samples Blender's own display transform so the web park shows the same colours.
- `render/` `preview.py` (fixed cameras), `panos.py`, `cinematic.py`, `lawnstuds.py` (raised studs on the grass near a camera).
- `web/` the viewer: `main.js`, `abs.js` (brick plastic), `lawn.js` and `lawnstuds.js` (studded grass), `studlod.js`,
  `scatterlod.js`, `shadow.js`, `still.js` (sharpens the picture while the view rests), `pano.js`, `tour.js`, `ride.js`,
  `cells.js`. three r170 ships in `web/vendor`; nothing is fetched from elsewhere.
- `eval/` `run_eval.py` (four gates and the score), `probe.js` (opens the viewer in a headless browser), `colour_match.py`, `plan.py`.
- `state/` the record of the 50 loops: plan and result of each, scores, penalties, evaluator notes, previews.
- `ref/` research notes, never shipped. Licences of everything used: `ASSETS.md`.

## Budgets the build is checked against
First download under 10 MB, everything under 25 MB, at most 150 draw calls and 1.5 million triangles (400 000 on phones),
no floating bricks, no console errors, no hits on the list of protected names.
