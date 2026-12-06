"""Comparison B: shrinks each raw base-colour picture to 512 px PNG for the meshoptimizer route (Node has no image
library here, and Blender reads TRELLIS's WebP). One Blender for all of them.

    blender -b --factory-startup -P scripts/simplify_compare/shrink_tex.py -- SIZE IN OUT [IN OUT ...]
"""
import json
import sys
import time

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
size = int(args[0])
pairs = list(zip(args[1::2], args[2::2]))
bpy.ops.wm.read_factory_settings(use_empty=True)
for src, dst in pairs:
    t0 = time.perf_counter()
    im = bpy.data.images.load(src)
    w, h = im.size
    im.scale(size, size)
    im.filepath_raw = dst
    im.file_format = "PNG"
    im.save()
    print("SHRINK " + json.dumps({"src": src, "from": [w, h], "to": size, "seconds": round(time.perf_counter() - t0, 3)}))
    bpy.data.images.remove(im)
