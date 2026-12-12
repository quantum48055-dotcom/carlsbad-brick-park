# Loop 01 · P0 Foundation

## Objective (Teacher)
Create the repo layout, `scripts/bootstrap.sh`, the state files and the eval harness with IP scan,
so that `clean clone → bootstrap → build → eval` runs end to end on a fresh machine.
The build is a placeholder (flat site tile + north marker) only so every stage has an artifact;
terrain and bricks are loop 3+.

## Acceptance checks
1. `scripts/bootstrap.sh` finishes in < 5 min on a fresh clone and writes `state/versions.json`.
2. `scripts/build.sh` runs headless with no traceback and writes `out/park_raw.glb`,
   `web/assets/park.glb`, `out/build_metrics.json` and 3 preview PNGs (640×360) in `state/previews/latest/`.
3. `python3 eval/run_eval.py` writes `out/eval/metrics.json` with all four gates evaluated
   (G2 through real headless Chromium if available, else static fallback) and a 0–100 score.
4. The IP scan runs over shipped text, filenames and GLB names against `state/ip_denylist.txt`
   and reports 0 hits on the repo (README allowed one line, non-affiliation note).
5. All Python under `build/`, `render/`, `eval/` is functions only (no `class`), checked by the eval.

## Student budget
≤ 25 min.
