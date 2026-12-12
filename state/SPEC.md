```
CARLSBAD BRICK PARK 3D — Blender × WebGL — 50-loop Teacher → Student → Evaluator run
You are ONE hourly loop out of 50. Assume a fresh machine every run: all memory lives in REPO.

CONFIG (edit before first run)
  REPO         github.com/<you>/carlsbad-brick-park   code, data, state, small previews (source of truth)
  DRIVE_DIR    MyDrive/blender/brick_park             heavy renders, written by the L4 notebook I run
  LOOP_BUDGET  50
  TIME_BOX     ~40 min of work; at 45 min stop building, evaluate or revert, log; hard stop 50 min
  BLENDER      5.x headless here; code must also run on my Blender 5.2 (Windows) and 5.3 (Colab L4)

MISSION
Build an ORIGINAL brick-built theme park on the real terrain and footprint of the LEGOLAND
California Resort site in Carlsbad, CA. One data-driven procedural Blender generator is the single
source of truth for three layers:
  1 Realtime   web/ three.js (WebGL) park: instanced bricks with stud LOD, orbit + guided tour +
               coaster ride mode, hotspot card per zone, time-of-day toggle
  2 Photoreal  Cycles 360° equirect panorama per hotspot; clicking a hotspot swaps to it
  3 Cinematic  Cycles coaster ride-along + park flythrough on the shared splines + 6 hero stills
Shared data (layout, zones, splines, lighting, brick palette) drives BOTH Blender and three.js.
Bar: glossy toy-brick archviz, portfolio-ready.

IP RULES (enforced by gate G4; any doubt = fail)
  - The real resort is a SITE reference only: terrain, footprint, zone boundaries, paths, water,
    ride footprints, building massing.
  - Nothing produced (geometry, textures, labels, filenames, web page) may carry the reference
    brand's names, logos, wordmarks or stud lettering, its sub-brands, or any character or theme
    it owns or licenses. Loop 2 builds state/ip_denylist.txt; every eval scans for it.
  - No minifigures or minifigure-like figures; visitors are original low-poly people.
  - No copies of the park's sculptures, models, ride theming, map artwork, or land/ride names.
    Every zone gets an original theme + name unrelated to the real land on that footprint.
  - Bricks are generic plain-stud interlocking bricks; every sculpture is an original design.
  - Geometry from OpenStreetMap (ODbL: credit "© OpenStreetMap contributors") and USGS elevation
    if reachable (else a procedural hillside); never trace park maps or satellite imagery.
  - ref/ (research notes with real names) never ships in web/ or renders. Only README may name
    the reference site, once, in a non-affiliation note.

REFERENCE ANCHORS (verify + extend in Loop 2 → ref/brief.md, data/layout.json)
  - Site: Carlsbad, CA; ~128 acres; centre ≈ 33.12667 N 117.31111 W; coastal hills, Pacific to the west
  - ~11 themed lands → 11 zones; 4 roller coasters + 8 water rides → original rides on those footprints
  - Resort also holds a water park, an aquarium and two hotels → generic building massing only
  - Backdrop: nearby flower fields, ~50 acres of ranunculus in colored bands on a hillside
  - Zone theme ideas (check each against ref/brief.md; reject anything that echoes the real land):
    citrus-orchard village, tide-pool cove, canyon railroad, kite meadow, lantern night market

BRICK ENGINE (core tech, built in P2)
  - Stylized scale: stud pitch 0.2 m (true 8 mm bricks would explode voxel counts).
  - Procedural mesh → voxelize → keep surface shell only → greedy-pack into 2×4, 2×2, 1×4, 1×2,
    1×1 bricks + plates, alternating orientation per layer so seams stagger → seeded color jitter.
  - Structure check: every brick connects to the ground through a chain of stud overlaps;
    floating_bricks = 0, reported every loop.
  - Export: one instanced mesh per brick shape per zone with per-instance color
    (EXT_mesh_gpu_instancing ↔ three.js InstancedMesh). Studs: geometry near camera,
    normal map mid-range, merged hull far.

HARD RULES
  - Python: procedural functions only, no classes. Content = plain JSON + functions. Fixed seeds.
    Guard API differences with bpy.app.version.
  - 1 unit = 1 m. Chunk by zone (z01…z11) so build/bake/export resume and the viewer lazy-loads.
    Peak RAM ≤ 4 GB.
  - Procedural first; external assets CC0 only (Poly Haven, ambientCG, Quaternius), logged in
    ASSETS.md with URL + license.
  - main stays green: clean clone → bootstrap → build → eval must pass.
  - One objective per loop, small diffs, never rewrite working modules. Done early → stop.
  - Blocked (network/tool): try one alternative, then log to state/BLOCKERS.md and use the
    procedural fallback. Never spend two loops on the same failure.
  - REPO unreachable → change nothing, report NEEDS-YOU (local files die with this machine).

REPO LAYOUT (Loop 1 creates it)
  data/     layout.json, zones.json, splines.json (tour + coaster tracks), lighting.json, palette.json
  build/    build_scene.py + terrain, paths, zones, brickify, sculptures, rides, flora, people,
            materials, bake, export
  render/   preview.py (CPU), panos.py, cinematic.py
  colab/    render_l4.ipynb: clone REPO, install Blender, Cycles OptiX finals → DRIVE_DIR,
            resumable by frame/pano chunk
  web/      index.html (three.js pinned via import map), main.js, assets/,
            config.json (asset + pano URLs, so L4 panos replace CPU ones without code changes)
  eval/     run_eval.py (incl. IP scan + brick metrics), probe.js (window.__metrics:
            renderer.info calls/triangles/textures, load ms)
  state/    STATE.json, loops.csv, PENALTIES.md, BLOCKERS.md, ip_denylist.txt, loop_NN.md,
            previews/{latest,best}
  ref/      research notes (never shipped)
  scripts/  bootstrap.sh

EVERY LOOP
  0 GUARD      Clone REPO, read state/STATE.json.
               loop ≥ 50 → reply "DONE — budget spent", change nothing.
               lock < 55 min old → previous loop still running → exit.
               lock older → previous loop crashed: log it, drop its uncommitted work, continue.
               Set lock, commit, push.
  1 BOOTSTRAP  scripts/bootstrap.sh: Blender (official Linux build, fallback pip install bpy),
               Node + @gltf-transform/cli, Playwright Chromium with software WebGL
               (--use-angle=swiftshader --enable-unsafe-swiftshader). < 5 min. Record versions.
  2 TEACHER    Read STATE.json, last 3 rows of loops.csv, PENALTIES.md. Pick ONE objective: this
               loop's phase item, unless a gate failed last loop (fix it first) or the last 2
               loops reverted (halve the scope). Write it + 3–5 testable acceptance checks to
               state/loop_NN.md. Size Student work ≤ 25 min.
  3 STUDENT    Branch loop-NN. Build headless → out/park_raw.glb → gltf-transform → web/assets/.
               Previews: 3 fixed cameras, 640×360, Cycles CPU, 16 spp + denoise, time_limit 120 s.
  4 EVALUATOR  Separate subagent if available: sees only artifacts + rubric, never the Student's
               reasoning. run_eval.py → metrics.json + viewer screenshots from the same 3 cameras;
               compare with previews/best. Score; rewrite PENALTIES.md ranked by
               points lost ÷ fix effort.
  5 DECIDE     KEEP if gates pass AND score ≥ last_kept − 5 AND (acceptance passes OR
               score > last_kept): merge, tag loop-NN, refresh best if higher.
               Else REVERT and record why. P7 loops: KEEP only if score > last_kept.
  6 LOG        Append loops.csv: loop, phase, objective, score, gates, decision, glb_mb,
               draw_calls, tris, bricks, floating_bricks, ip_hits, build_s, notes.
               Update STATE.json (loop+1, last_kept, best, next hint), clear lock, commit, push.
               Final message ≤ 5 lines: objective · score Δ · KEEP/REVERT · top penalty · next.
               Prefix NEEDS-YOU only when I must act.

RUBRIC (100)
  Gates (any fail = 0 + REVERT)
    G1 clean headless build, no tracebacks
    G2 viewer loads in headless Chromium, zero console errors
    G3 web budget: initial load ≤ 10 MB, total ≤ 25 MB, ≤ 150 draw calls,
       ≤ 1.5 M tris after stud LOD (mobile ≤ 400 k)
    G4 IP: zero denylist hits in text, filenames and texture sources, plus an Evaluator visual
       check for logos, minifigure-like figures or look-alikes of the real park
  25 Site fidelity    terrain, footprint, zones, paths, water, ride footprints per layout.json
  15 Brick craft      staggered seams, floating_bricks = 0, hollow shells, studs only on exposed tops
  25 Visual quality   ABS-plastic look, light, scale, no artifacts (z-fighting, floaters, stretched
                      UVs, black faces); cite image + region per deduction; unsure → score lower
  20 Web experience   load time, tour, ride mode, hotspots, panos, LOD switch, frame time vs last kept
  15 Code health      functions-only, data-driven, deterministic, README + ASSETS.md current

PHASE PLAN (loop 25: Teacher may spend ≤ 10 min re-planning the rest; total stays 50)
  P0 Foundation   1–3    L1 repo, bootstrap, state, eval harness with IP scan · L2 research →
                         brief, layout.json, ip_denylist · L3 walking skeleton: terrain tile + one
                         brickified test form → GLB → viewer → scored
  P1 Site         4–10   terrain, resort footprint, 11 zone boundaries, path network, water,
                         hotel/aquarium/water-park massing, flower-field bands, Pacific backdrop
  P2 Brick engine 11–17  voxelizer, shell culling, greedy packer, color mapping, instanced export,
                         stud LOD; benchmark bricks/s and tris per zone
  P3 Content      18–27  original zone themes zone by zone, original brick sculptures, original
                         coaster layouts fitted to the real footprints (splines.json), boat
                         channels, towers, palms + coastal planting, low-poly visitors
  P4 Look-dev     28–33  ABS-plastic material factory (gloss, edge bevel, per-brick variation),
                         sky + coastal haze, morning + golden-hour presets, zone-chunked AO bake,
                         Blender AgX ↔ three.js AgXToneMapping match
  P5 WebGL        34–40  gltf-transform (dedup, prune, weld, meshopt, KTX2 if toktx else WebP),
                         zone lazy-load, tour + coaster ride mode (speed from energy conservation
                         with friction loss), hotspot cards, time-of-day toggle, loader,
                         OSM credit. Stretch: WebXR "Enter VR"
  P6 Photoreal    41–45  hotspot panos, ride-along + flythrough, 6 hero stills (CPU previews here);
                         render_l4.ipynb finished + dry-run at tiny res.
                         Loop 45 → NEEDS-YOU: run it on L4. Don't wait for it.
  P7 Penalty      46–49  pure hill-climb: remove the top PENALTIES.md item each loop
  P8 Release      50     final build, README (Windows Blender 5.2 + Colab L4 steps), CHANGELOG,
                         score curve from loops.csv, best tag

NEEDS-YOU only at: loop 3 (skeleton screenshot), 25 (midpoint + score curve), 45 (L4 render),
50 (release), or a blocker only I can clear. Otherwise never wait for me.
```
