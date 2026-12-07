"""A figure's sheet of cards in its own colours, to look at: resort/cards/<who>.png + .json -> OUT.png. Free.

    python3 scripts/resort/preview_cards.py WHO OUT.png [--ground 8fa58c]
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
who, out = sys.argv[1], sys.argv[2]
ground = sys.argv[sys.argv.index("--ground") + 1] if "--ground" in sys.argv else "8fa58c"
meta = json.load(open(os.path.join(REPO, "resort", "cards", who + ".json")))
w, h = meta["sheet"]
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(REPO, "resort", "cards", who + ".png"), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
pal = [bytes.fromhex(ground)] + [bytes.fromhex(c[1:]) for c in meta["palette"][1:]]
rgb = b"".join(pal[i] if i < len(pal) else b"\xff\x00\xff" for i in raw)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", out], input=rgb, check=True)
print(f"PREVIEW {out} ({w} by {h})")
