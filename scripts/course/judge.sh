#!/usr/bin/env bash
# Judge one or more meshed holes, start to finish: scan (Blender), maps (numpy), golf camera (Blender), contact sheet.
#   scripts/course/judge.sh rice-toy [more names]
# Each name is evidence/course-trellis/full/<name>/ with image.png and mesh.glb. One Blender at a time; free.
set -euo pipefail
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
for name in "$@"; do
    f="evidence/course-trellis/full/$name"
    [ -f "$f/field.npz" ] || "$BLENDER" -b --factory-startup -P scripts/course/scan.py -- "$f" scan 2>&1 | grep -E '^SCAN|Error|Traceback' || true
    uv run -q --with numpy --with pillow --with scipy python scripts/course/playmap.py "$f"
    "$BLENDER" -b --factory-startup -P scripts/course/scan.py -- "$f" golf 2>&1 | grep -E '^GOLF|Error|Traceback' || true
    uv run -q --with pillow python scripts/course/sheet.py "$name"
done
