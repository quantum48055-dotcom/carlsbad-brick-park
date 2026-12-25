"""Finished films and stills → media/ (JPEG copies of the PNG stills, needs ffmpeg).

  python3 scripts/collect_media.py [folder with the renders, default out/cinematic]
"""
import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def collect(src, dst):
    os.makedirs(dst, exist_ok=True)
    made = []
    for path in sorted(glob.glob(os.path.join(src, "*.mp4")) + glob.glob(os.path.join(src, "hero_*.png"))):
        name = os.path.splitext(os.path.basename(path))
        if name[0].endswith(".part") or ".part" in path:
            continue
        out = os.path.join(dst, name[0] + (".mp4" if name[1] == ".mp4" else ".jpg"))
        if name[1] == ".mp4":
            shutil.copyfile(path, out)
        else:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-q:v", "2", out], check=True)
        made.append((os.path.basename(out), os.path.getsize(out)))
    return made


if __name__ == "__main__":
    for item in collect(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "out", "cinematic"), os.path.join(ROOT, "media")):
        print("[media] %s %d bytes" % item)
