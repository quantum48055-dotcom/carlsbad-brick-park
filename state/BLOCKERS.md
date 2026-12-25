# Blockers

Logged once; never spend two loops on the same failure. Fallback in brackets.

| Loop | Blocker | Alternative tried | Result / fallback |
|---|---|---|---|
| 01 | download.blender.org refused by this environment's network | pip `bpy` 5.3.1 | works; build runs as `python3 build/build_scene.py` |
| 01 | Playwright browser CDN refused | npm `@sparticuz/chromium` (Chromium in the npm tarball) | works; SwiftShader WebGL2 OK, G2 is a real headless check |
| 01 | cdn.jsdelivr.net refused (three.js CDN) | three from npm, vendored in `web/vendor` | works; import map points to local files |
| 01 | overpass-api.de and epqs.nationalmap.gov (USGS point elevation) refused | not tried further (loop 2's job) | loop 2: try one other OSM/elevation source, else procedural hillside + hand-entered coarse footprint from public facts |
| 01 | git tag push refused by the git proxy (tried once here) | branch `loop-01` pushes fine | record kept loops as commit SHAs in STATE.json `kept_commits` |
| 02 | api.openstreetmap.org (OSM) and api.opentopodata.org (elevation) refused, one try each | none further (rule: never two loops on one failure) | hand-placed schematic_v1 from public descriptions (scripts/gen_layout.py) + procedural hillside params in layout.json; refine only if an OSM source becomes reachable |
| 30 | first loop 30 run stopped by the owner's pause (lock 2026-12-19T04:19:37Z, nothing but the lock was pushed) | - | stale lock cleared 2026-12-25, loop 30 restarted from loop 29's main; owner asked for the remaining loops back to back |
