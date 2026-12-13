#!/usr/bin/env bash
# Bootstrap a fresh machine for one loop. Target: < 5 min. Writes state/versions.json.
# Order per spec: Blender (official Linux build, fallback pip bpy) · Node + @gltf-transform/cli ·
# Playwright Chromium with software WebGL (fallback: npm @sparticuz/chromium, else static viewer check).
set -u
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
TOOLS="$ROOT/.tools"
mkdir -p "$TOOLS" out
log() { echo "[bootstrap] $*"; }

BLENDER_VERSION_WANT="${BLENDER_VERSION_WANT:-5.3}"
BLENDER_MODE="none"
BLENDER_BIN=""

# 1 Blender: official build first
if command -v blender >/dev/null 2>&1; then
  BLENDER_MODE="system"; BLENDER_BIN="$(command -v blender)"
else
  URL="https://download.blender.org/release/Blender${BLENDER_VERSION_WANT}/"
  if curl -sf --max-time 15 -o /dev/null "$URL"; then
    TARBALL=$(curl -sf --max-time 15 "$URL" | grep -oE 'blender-[0-9.]+-linux-x64\.tar\.xz' | sort -V | tail -1)
    if [ -n "$TARBALL" ] && curl -sf --max-time 240 -o "$TOOLS/blender.tar.xz" "$URL$TARBALL"; then
      tar -xf "$TOOLS/blender.tar.xz" -C "$TOOLS" && rm -f "$TOOLS/blender.tar.xz"
      BLENDER_BIN="$(ls -d "$TOOLS"/blender-*-linux-x64 | tail -1)/blender"; BLENDER_MODE="official"
    fi
  fi
fi
# fallback: pip bpy (module mode; build scripts run via `python3 build/build_scene.py`)
if [ "$BLENDER_MODE" = "none" ]; then
  log "official Blender build unreachable, falling back to pip bpy"
  if python3 -c "import bpy" 2>/dev/null || python3 -m pip install -q --break-system-packages "bpy>=5.0,<6" 2>&1 | tail -2; then
    python3 -c "import bpy" 2>/dev/null && BLENDER_MODE="pip-bpy"
  fi
fi
BPY_VER=$(python3 -c "import bpy; print(bpy.app.version_string)" 2>/dev/null || true)
[ -n "$BLENDER_BIN" ] && BPY_VER=$("$BLENDER_BIN" --version 2>/dev/null | head -1 | awk '{print $2}')
log "blender: mode=$BLENDER_MODE version=${BPY_VER:-none}"

# 2 Node tools (pinned in package.json): @gltf-transform/cli, three (vendored into web/vendor)
if command -v npm >/dev/null 2>&1; then
  npm ci --silent --no-audit --no-fund >/dev/null 2>&1 || npm install --silent --no-audit --no-fund >/dev/null 2>&1
  mkdir -p web/vendor
  cp node_modules/three/build/three.module.js web/vendor/three.module.js 2>/dev/null
  cp node_modules/three/build/three.core.js web/vendor/three.core.js 2>/dev/null || true
  mkdir -p web/vendor/addons/controls web/vendor/addons/loaders web/vendor/addons/utils web/vendor/addons/libs
  cp node_modules/three/examples/jsm/libs/meshopt_decoder.module.js web/vendor/addons/libs/ 2>/dev/null
  cp node_modules/three/examples/jsm/controls/OrbitControls.js web/vendor/addons/controls/ 2>/dev/null
  cp node_modules/three/examples/jsm/loaders/GLTFLoader.js web/vendor/addons/loaders/ 2>/dev/null
  cp node_modules/three/examples/jsm/utils/BufferGeometryUtils.js web/vendor/addons/utils/ 2>/dev/null
fi
NODE_VER=$(node -v 2>/dev/null || echo none)
GLTFT_VER=$(npx --no-install gltf-transform --version 2>/dev/null | tail -1 || echo none)
THREE_VER=$(node -p "require('./node_modules/three/package.json').version" 2>/dev/null || echo none)
log "node=$NODE_VER gltf-transform=$GLTFT_VER three=$THREE_VER"

# 3 Headless Chromium for G2 (software WebGL via SwiftShader)
CHROMIUM_MODE="none"; CHROMIUM_PATH=""
if npx --no-install playwright-core install chromium >/dev/null 2>&1; then
  CHROMIUM_MODE="playwright"
else
  log "playwright browser download unreachable, trying npm @sparticuz/chromium"
  CHROMIUM_PATH=$(node -e "import('@sparticuz/chromium').then(async m=>{const p=await m.default.executablePath();console.log(p)}).catch(()=>{})" 2>/dev/null | tail -1)
  if [ -n "$CHROMIUM_PATH" ] && [ -x "$CHROMIUM_PATH" ]; then CHROMIUM_MODE="sparticuz"; else CHROMIUM_PATH=""; fi
fi
[ "$CHROMIUM_MODE" = "none" ] && log "no headless Chromium: G2 falls back to static viewer checks"
log "chromium: mode=$CHROMIUM_MODE ${CHROMIUM_PATH}"

cat > state/versions.json <<JSON
{
  "date_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "python": "$(python3 --version 2>&1 | awk '{print $2}')",
  "blender_mode": "$BLENDER_MODE",
  "blender": "${BPY_VER:-none}",
  "blender_bin": "$BLENDER_BIN",
  "node": "$NODE_VER",
  "gltf_transform": "$GLTFT_VER",
  "three": "$THREE_VER",
  "chromium_mode": "$CHROMIUM_MODE",
  "chromium_path": "$CHROMIUM_PATH"
}
JSON
log "done → state/versions.json"
