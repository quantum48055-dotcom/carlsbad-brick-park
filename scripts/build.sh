#!/usr/bin/env bash
# Student build: headless Blender → out/park_raw.glb → gltf-transform → web/assets/park.glb → CPU previews.
# Logs to out/build.log (G1 reads it). Usage: scripts/build.sh [--no-previews]
set -o pipefail
cd "$(dirname "$0")/.."
mkdir -p out web/assets state/previews/latest
: > out/build.log
BIN=$(python3 -c "import json;print(json.load(open('state/versions.json')).get('blender_bin',''))" 2>/dev/null)
run_bpy() {  # run a bpy script with either a Blender binary or the pip module
  local script="$1"; shift
  if [ -n "$BIN" ]; then "$BIN" -b --factory-startup --python "$script" -- "$@"; else python3 "$script" "$@"; fi
}
{
  echo "== build_scene"; run_bpy build/build_scene.py --out out/park_raw.glb || exit 11
  echo "== viewer display LUT (Blender view transform → web/assets/view_lut.bin)"; run_bpy scripts/gen_view_lut.py --check || exit 12
  echo "== shared data → web/data"; mkdir -p web/data && cp data/*.json web/data/ && cp out/ride_rails.json web/data/ || exit 12
  echo "== brick instancing (EXT_mesh_gpu_instancing + per-instance _COLOR_0)"
  node scripts/instance_bricks.mjs out/park_raw.glb out/park_inst.glb out/instancing.json || exit 12
  echo "== gltf-transform"
  npx --no-install gltf-transform dedup out/park_inst.glb out/park_dedup.glb || exit 12
  npx --no-install gltf-transform prune out/park_dedup.glb out/park_prune.glb || exit 12
  # meshopt (EXT_meshopt_compression, level medium = no lossy filters) on top of KHR_mesh_quantization:
  # positions 16-bit (per-mesh grid, <= 3 cm on the 2 km terrain), normals 8-bit, vertex colours 16-bit
  # unorm (keeps the approved tower colours). The viewer decodes with three's MeshoptDecoder.
  npx --no-install gltf-transform meshopt out/park_prune.glb web/assets/park.glb --level medium \
    --quantize-position 16 --quantize-normal 8 --quantize-color 16 --quantize-texcoord 12 || exit 12
  if [ "${1:-}" != "--no-previews" ]; then
    echo "== previews"; run_bpy render/preview.py --blend out/park.blend --outdir state/previews/latest || exit 13
    # extra lighting presets (lighting.preview_presets): a few cameras each, file names prefixed (loop 29)
    python3 -c "import json;[print(n, p['prefix'], ','.join(p['cams'])) for n, p in json.load(open('data/lighting.json')).get('preview_presets', {}).items() if isinstance(p, dict)]" |
    while read -r name prefix cams; do
      echo "== previews ($name)"
      run_bpy render/preview.py --blend out/park.blend --outdir state/previews/latest --preset "$name" --prefix "$prefix" --cams "$cams" || exit 13
    done || exit 13
  fi
  echo "== build.sh ok"
} 2>&1 | tee -a out/build.log
exit ${PIPESTATUS[0]}
