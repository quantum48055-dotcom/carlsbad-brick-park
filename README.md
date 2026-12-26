# Brick Park 3D

An original brick-built theme park on a coastal site in Carlsbad, California. One procedural, data-driven Blender
generator is the single source of truth for a web park drawn through WebGPU (three.js), 360° panoramas, films and stills.
Eighteen rides run in the web park and in the Blender films alike, and you can sit on every one of them.

> Site note: this project uses the terrain and footprint of the LEGOLAND California Resort site as a geographic reference only. It is not affiliated with, endorsed by or connected to that resort or its owners, and contains none of their names, characters, models, sculptures or artwork.

Site layout: a coarse hand-placed schematic (`schematic_v1`); no OpenStreetMap data ships. If it ever does, credit
© OpenStreetMap contributors (ODbL).

## Start it on Windows
1. Get the files: `git clone https://github.com/quantum48055-dotcom/carlsbad-brick-park`, or **Code → Download ZIP** on GitHub and
   unpack the ZIP (right click → Extract all).
2. Double-click **`start-windows.bat`**. A small window opens and the park appears in your browser at http://localhost:8080.
   If Windows warns about a file from the internet, choose **More info → Run anyway**.
3. Close that small window to stop.

Nothing is installed: the file only starts a tiny server for the `web` folder that this PC alone can reach. WebGPU works on
`localhost`, not on a page opened straight from a folder.

**Browser:** Chrome or Edge 113 or newer, or Firefox 141 or newer, on Windows 10 or 11 with a graphics card that supports
Direct3D 12. The badge at the top right shows what draws the park:
- **green "WebGPU"**: your graphics card draws through WebGPU. Press it for the card's name and the speed.
- **amber "WebGPU"**: WebGPU runs, but on the processor. In Chrome or Edge turn on *Use graphics acceleration when available* in
  the browser's System settings, update the graphics driver and look at `chrome://gpu`.
- **amber "WebGL 2"**: this browser has no WebGPU (Chrome on an ARM laptop still needs `chrome://flags/#enable-unsafe-webgpu`). The
  park still runs, through the older interface.

**Laptop with two graphics chips:** Chrome uses the built-in one for WebGPU. For the fast one, switch on
`chrome://flags/#force-high-performance-gpu` and restart the browser, then press the badge to check.

## See it
- **Web park:** orbit, guided tour, eleven zone cards, a 360° picture in each zone, morning and golden hour. **Ride** puts you on any of
  the eighteen rides (drag to look around); **Watch from outside** shows it from the lawn. **Pause rides** lets the picture settle
  into its sharpest and the graphics card rest. Add `?tod=golden_hour` for evening light, `?quality=low` for the phone version,
  `?backend=webgl` to compare with WebGL. On other systems: `npx http-server web`, then http://localhost:8080.
- **Panoramas:** `web/assets/panos/z01.webp` to `z11.webp`.
- **Films and stills:** `media/` (on board the Balloon Chaser, flythrough, the new rides from outside, ten stills).
- **Rides:** Horizon Wheel, Orchard Carousel, Ribbon Swings, Cowbell Drop, Lantern Whirl, Tulip Hopper, Longsled Swing, the looping
  Balloon Chaser, Canyon Flume, Skyline Monorail, Lantern Canal Glide, Icefloe Drift, Lily Pad Rafts and Mosaic Rowboats, beside the
  four older coasters. All are original designs made for this park.
- **Score of every loop:** `state/loops.csv`, drawn in `state/score_curve.svg`. What changed when: `CHANGELOG.md`.

## Build it on Windows (Blender 5.2)
1. Install Blender 5.2, Node 22, Git and Python 3.
2. In PowerShell, in the cloned folder:
```
npm ci
$b = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $b -b --factory-startup --python build/build_scene.py -- --out out/park_raw.glb
python scripts/copy_data.py data/layout.json data/zones.json data/splines.json data/lighting.json data/palette.json data/scatter.json data/rides.json data/cinematic.json data/panos.json out/ride_tracks.json
node scripts/instance_bricks.mjs out/park_raw.glb out/park_inst.glb out/instancing.json
npx gltf-transform dedup out/park_inst.glb out/park_dedup.glb
npx gltf-transform prune out/park_dedup.glb out/park_prune.glb
node scripts/split_zones.mjs out/park_prune.glb web/assets
```
3. Pictures, with an NVIDIA RTX card (leave out `--device OPTIX` to use the processor):
```
& $b -b --factory-startup --python render/panos.py -- --width 8192 --samples 256 --device OPTIX --outdir out/panos
& $b -b --factory-startup --python render/cinematic.py -- --what stills --size 3840x2160 --samples 384 --device OPTIX
& $b -b --factory-startup --python render/cinematic.py -- --what rides --size 1920x1080 --samples 96 --device OPTIX
& $b -b --factory-startup --python render/cinematic.py -- --encode rides
```
`--what ride` (on board the Balloon Chaser) and `--what flythrough` are the other two films. Every picture and film frame is its own file and finished files are skipped, so a stopped render goes on where it was.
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
  plastic, lawn studs), `scatter.json` (plants, visitors, lamps), `rides.json` (the fourteen newer rides: brick forms, how each part moves, tracks),
  `panos.json`, `cinematic.json`.
- `build/` the generator, functions only, one module per layer. `brickify.py` turns shapes into real brick layouts: voxels,
  hollow shell, greedy packing in running bond, then a check that every brick is held by a stud. `terrain.py`, `paths.py`,
  `zones.py`, `massing.py` (hotels, aquarium, water area), `rides.py` (older coasters), `fair.py` and
  `tracks.py` (moving rides, their tracks and water), `ridemotion.py` (where every part is at any second), `flora.py` (flower field), `sculptures.py`
  (cable cars, bunting, ice, snow), `scatter.py` (brick plants), `people.py`, `farlod.py` (light versions for phones),
  `materials.py`, `render_mesh.py`, `export.py`.
- `scripts/` `gen_*.py` write the data files (edit and run again, or edit the JSON); `instance_bricks.mjs` folds equal bricks into
  GPU instances; `split_zones.mjs` cuts the park into a first file, planting and one file per zone; `gen_clouds.py` draws
  the clouds; `gen_view_lut.py` samples Blender's own display transform so the web park shows the same colours.
- `render/` `preview.py` (fixed cameras), `moving.py` (sets the rides to a second), `panos.py`, `cinematic.py`, `lawnstuds.py` (raised studs on the grass near a camera).
- `web/` the viewer: `main.js`, `gpu.js` (starts WebGPU, falls back to WebGL 2, says which), `display.js` (Blender's colours), `frame.js`
  (draws the picture and sharpens it while the view rests), `sky.js`, `abs.js` (brick plastic), `lawn.js` and `lawnstuds.js` (studded
  grass), `studlod.js`, `scatterlod.js`, `shadow.js`, `fair.js` and `ridemotion.js` (rides; the same maths as `build/ridemotion.py`),
  `pano.js`, `tour.js`, `cells.js`. Materials are written in TSL, three.js's shading language, which becomes WGSL for WebGPU.
  three r188 ships in `web/vendor`; nothing is fetched from elsewhere.
- `eval/` `run_eval.py` (five gates and the score), `probe.js` (opens the viewer in a headless browser through WebGPU, drawn in software),
  `ride_sync.py` (viewer and films agree where every ride is), `colour_match.py`, `plan.py`.
- `state/` the record of the 50 loops: plan and result of each, scores, penalties, evaluator notes, previews.
- `ref/` research notes, never shipped. Licences of everything used: `ASSETS.md`.

## Budgets the build is checked against
First download under 10 MB, everything under 25 MB, at most 180 draw calls and 1.65 million triangles (480 000 on phones),
no floating bricks, no console errors, no hits on the list of protected names.
