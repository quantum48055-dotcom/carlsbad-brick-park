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
  echo "== shared data → web/data"; mkdir -p web/data && cp data/*.json web/data/ && cp out/ride_rails.json web/data/ || exit 12
  echo "== gltf-transform"
  npx --no-install gltf-transform dedup out/park_raw.glb out/park_dedup.glb || exit 12
  npx --no-install gltf-transform prune out/park_dedup.glb out/park_prune.glb || exit 12
  # vertex colours float32 → 16-bit unorm (KHR_mesh_quantization); positions and normals stay float
  npx --no-install gltf-transform quantize out/park_prune.glb web/assets/park.glb --pattern "COLOR_*" --quantize-color 16 || exit 12
  if [ "${1:-}" != "--no-previews" ]; then
    echo "== previews"; run_bpy render/preview.py --blend out/park.blend --outdir state/previews/latest || exit 13
  fi
  echo "== build.sh ok"
} 2>&1 | tee -a out/build.log
exit ${PIPESTATUS[0]}
