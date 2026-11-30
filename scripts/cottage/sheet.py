"""Keeps the cottage's pictures for git: a 512-pixel JPEG of each, and one contact sheet. Free.

    python3 scripts/cottage/sheet.py

cottage/pictures/<name>.png (full size, from draw.py, not kept in git) -> cottage/pictures/small/<name>.jpg and
evidence/cottage/pictures.jpg. Uses macOS's sips and ffmpeg.
"""
import math
import os
import subprocess

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PICTURES = os.path.join(REPO, "cottage", "pictures")
SMALL = os.path.join(PICTURES, "small")


def main() -> None:
    os.makedirs(SMALL, exist_ok=True)
    names = sorted(f[:-4] for f in os.listdir(PICTURES) if f.endswith(".png"))
    for name in names:
        source, target = os.path.join(PICTURES, name + ".png"), os.path.join(SMALL, name + ".jpg")
        if not os.path.exists(target) or os.path.getmtime(target) < os.path.getmtime(source):
            subprocess.run(["sips", "-Z", "512", "-s", "format", "jpeg", "-s", "formatOptions", "80", source, "--out", target], capture_output=True, check=True)
    kept = sorted(f for f in os.listdir(SMALL) if f.endswith(".jpg"))
    cols = 9
    sheet = os.path.join(REPO, "evidence", "cottage", "pictures.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-pattern_type", "glob", "-i", os.path.join(SMALL, "*.jpg"),
                    "-vf", "scale=256:256,tile=%dx%d" % (cols, math.ceil(len(kept) / cols)), "-frames:v", "1", "-q:v", "4", sheet], check=True)
    print("SHEET %d pictures, %s" % (len(kept), os.path.relpath(sheet, REPO)))


if __name__ == "__main__":
    main()
