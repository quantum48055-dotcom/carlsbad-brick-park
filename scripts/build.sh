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
web_pipeline() {
  echo "== brick instancing (EXT_mesh_gpu_instancing + per-instance _COLOR_0)"
  node scripts/instance_bricks.mjs out/park_raw.glb out/park_inst.glb out/instancing.json || return 12
  echo "== gltf-transform"
  npx --no-install gltf-transform dedup out/park_inst.glb out/park_dedup.glb || return 12
  npx --no-install gltf-transform prune out/park_dedup.glb out/park_prune.glb || return 12
  # meshopt (EXT_meshopt_compression, level medium = no lossy filters) on top of KHR_mesh_quantization:
  # positions 16-bit (per-mesh grid, <= 3 cm on the 2 km terrain), normals 8-bit, vertex colours 16-bit
  # unorm (keeps the approved tower colours). The viewer decodes with three's MeshoptDecoder.
  npx --no-install gltf-transform meshopt out/park_prune.glb web/assets/park.glb --level medium \
    --quantize-position 16 --quantize-normal 8 --quantize-color 16 --quantize-texcoord 12 || return 12
}
{
  echo "== build_scene"; run_bpy build/build_scene.py --out out/park_raw.glb || exit 11
  echo "== viewer display LUT (Blender view transform → web/assets/view_lut.bin)"; run_bpy scripts/gen_view_lut.py --check || exit 12
  echo "== shared data → web/data"; mkdir -p web/data && cp data/*.json web/data/ && cp out/ride_rails.json web/data/ || exit 12
  # the web pipeline and the preview shards only read the build's outputs, so they run side by side
  pids=()
  web_pipeline & pids+=($!)
  if [ "${1:-}" != "--no-previews" ]; then
    while IFS='|' read -r preset prefix cams; do
      run_bpy render/preview.py --blend out/park.blend --outdir state/previews/latest ${preset:+--preset "$preset"} --prefix "$prefix" --cams "$cams" & pids+=($!)
    done < <(python3 scripts/preview_shards.py 2)
  fi
  rc=0; for p in "${pids[@]}"; do wait "$p" || rc=13; done
  [ $rc = 0 ] || exit $rc
  echo "== build.sh ok"
} 2>&1 | tee -a out/build.log
exit ${PIPESTATUS[0]}
