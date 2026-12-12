# Brick Park 3D

An original brick-built theme park on real coastal terrain in Carlsbad, California. One procedural,
data-driven Blender generator is the single source of truth for a three.js WebGL park, Cycles 360°
panoramas and a Cycles cinematic.

> Site note: this project uses the terrain and footprint of the LEGOLAND California Resort site as a geographic reference only. It is not affiliated with, endorsed by or connected to that resort or its owners, and contains none of their names, characters, models, sculptures or artwork.

Map data © OpenStreetMap contributors (ODbL).

## Layout
- `data/` shared JSON (layout, zones, splines, lighting, palette) read by Blender and the viewer
- `build/` headless Blender generator (`build_scene.py` + one module per layer), functions only
- `render/` CPU previews, panoramas, cinematic
- `web/` three.js viewer (three r170 vendored, pinned via import map)
- `eval/` `run_eval.py` (gates G1–G4, IP scan, brick metrics, score) and `probe.js` (headless viewer probe)
- `colab/` L4 notebook for final Cycles renders to Google Drive
- `state/` loop state, logs, penalties, blockers, previews; `state/SPEC.md` is the run spec

## Run
```
scripts/bootstrap.sh          # Blender (official build or pip bpy), Node tools, headless Chromium
scripts/build.sh              # build → out/park_raw.glb → web/assets/park.glb → previews
python3 eval/run_eval.py      # → out/eval/metrics.json
npx http-server web           # or any static server, then open http://localhost:8080
```
Blender binary (Windows 5.2 / Colab 5.3): `blender -b --python build/build_scene.py -- --out out/park_raw.glb`.
