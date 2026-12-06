"""Draws a comparison sheet: one Workbench render of a grid of meshes, every one seen from the same camera.

    blender -b --factory-startup -P scripts/simplify_compare/sheet.py -- SPEC.json OUT.png

SPEC: {"title": str, "mode": "material" | "texture", "tile": px, "view": [az, el], "columns": [label, ...],
       "rows": [{"label": str, "raw": RAW.glb, "cells": [{"path": .mbin|.glb|null, "wire": bool,
                 "shift_from": .mbin|null, "note": str}, ...]}, ...]}
Each row is scaled to its raw mesh (its bounding-box diagonal = 1, its middle on the cell's middle), so every cell
of a row is the same size and place. "wire": the mesh's edges drawn dark over it (polygons as they are: an mbin
keeps QuadriFlow's quads, a GLB is triangles). mode "texture" shows each mesh's own picture.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl_common import import_glb_joined, object_from_arrays, read_mbin  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
spec = json.load(open(args[0]))
out = os.path.abspath(args[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
TEXTURE = spec.get("mode") == "texture"
az, el = spec.get("view", [-30, 18])
a, e = math.radians(az), math.radians(el)
towards = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
rot = (-towards).to_track_quat("-Z", "Y")
R = rot @ Vector((1, 0, 0))
U = rot @ Vector((0, 1, 0))
S = 1.08          # cell pitch, in raw diagonals
LABEL_W = 0.55    # the row labels' column
HEAD = 0.30       # the column labels' band (and the title's)


def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


clay, ink, wire_base = mat("clay", (0.78, 0.74, 0.68)), mat("ink", (0.08, 0.08, 0.1)), mat("wirebase", (0.9, 0.88, 0.84))


def load(path):
    if path.endswith(".mbin"):
        return object_from_arrays("m", *read_mbin(path))
    return import_glb_joined(path, "m")


def text(body, at, size, colour=ink):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    ob = bpy.data.objects.new("t", cu)
    scene.collection.objects.link(ob)
    ob.matrix_world = Matrix.Translation(at) @ rot.to_matrix().to_4x4()
    ob.data.materials.append(colour)
    return ob


cols = spec["columns"]
rows = spec["rows"]
origin = Vector((0, 0, 0))
for c, label in enumerate(cols):
    text(label, origin + R * (LABEL_W + S * c + S / 2) - U * (HEAD * 0.78), 0.065)
text(spec.get("title", ""), origin + R * (LABEL_W + S * len(cols) / 2) - U * (HEAD * 0.32), 0.075)
for r, row in enumerate(rows):
    raw = import_glb_joined(row["raw"], "rawref")
    co = np.array([v.co[:] for v in raw.data.vertices])
    lo, hi = co.min(0), co.max(0)
    centre, diag = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    raw_used = False
    cell_mid_y = -(HEAD + S * r + S / 2)
    lines = row["label"].split("\n")
    for i, line in enumerate(lines):
        text(line, origin + R * (LABEL_W / 2) + U * (cell_mid_y + (len(lines) / 2 - i - 0.5) * 0.09), 0.065 if i == 0 else 0.05)
    for c, cell in enumerate(row["cells"]):
        if not cell.get("path"):
            continue
        if cell["path"] == row["raw"] and not raw_used:
            obj, raw_used = raw, True
        else:
            obj = load(cell["path"])
        shift = np.zeros(3)
        if cell.get("shift_from"):
            if cell["shift_from"].endswith(".glb"):
                ref = import_glb_joined(cell["shift_from"], "ref")
                sp = np.array([v.co[:] for v in ref.data.vertices])
                bpy.data.objects.remove(ref, do_unlink=True)
            else:
                sp = read_mbin(cell["shift_from"])[0]
            cp = np.array([v.co[:] for v in obj.data.vertices])
            slo, shi, clo, chi = sp.min(0), sp.max(0), cp.min(0), cp.max(0)
            shift = np.array([(slo[0] + shi[0] - clo[0] - chi[0]) / 2, (slo[1] + shi[1] - clo[1] - chi[1]) / 2, slo[2] - clo[2]])
        place = origin + R * (LABEL_W + S * c + S / 2) + U * cell_mid_y
        # world = place + (p + shift - centre) / diag ; the camera direction does not matter for an ortho view
        m = Matrix.Translation(place) @ Matrix.Scale(1 / diag, 4) @ Matrix.Translation(Vector((shift - centre).tolist()))
        obj.matrix_world = m
        if not TEXTURE:
            obj.data.materials.clear()
            obj.data.materials.append(wire_base if cell.get("wire") else clay)
        for p in obj.data.polygons:
            p.use_smooth = True
        if cell.get("wire"):
            w = obj.copy()
            w.data = obj.data.copy()
            scene.collection.objects.link(w)
            w.data.materials.clear()
            w.data.materials.append(ink)
            mod = w.modifiers.new("wire", "WIREFRAME")
            mod.thickness = 0.0022 * diag
            mod.use_replace, mod.use_even_offset, mod.offset = True, False, 0.0
            mod.use_boundary = True
        if cell.get("note"):
            text(cell["note"], place - U * (S * 0.44), 0.042)
    if not raw_used:
        bpy.data.objects.remove(raw, do_unlink=True)

width = LABEL_W + S * len(cols)
height = HEAD + S * len(rows)
tile = spec.get("tile", 360)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(width, height)
cam.data.clip_start, cam.data.clip_end = 0.01, 100
cam.location = origin + R * (width / 2) - U * (height / 2) + towards * 20
cam.rotation_euler = rot.to_euler()
scene.camera = cam
scene.render.resolution_x = int(round(width / S * tile))
scene.render.resolution_y = int(round(height / S * tile))
scene.render.resolution_percentage = 100
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "TEXTURE" if TEXTURE else "MATERIAL"
scene.display.shading.show_cavity = False
scene.display.shading.show_specular_highlight = not TEXTURE
scene.display.render_aa = "8"
scene.world = bpy.data.worlds.new("w")
scene.world.color = (0.97, 0.965, 0.955)
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("SHEET %s %dx%d" % (out, scene.render.resolution_x, scene.render.resolution_y))
