"""A cleaned T-pose figure in, the same figure with the pipeline's skeleton and a walk out. Background Blender, no model, free.

    blender -b --factory-startup -P scripts/cottage/rig_figure.py -- FIGURE.glb OUT-walk.glb

FIGURE.glb is scripts/cottage/clean.py's output for a T-pose character (one closed mesh, front to the south, feet on
the floor, sized in metres). The skeleton, the joint limits, the walk and the export are the tidy-mesh skill's own
scripts (rig.py, walk.py, animate.py, export.py), the ones `just make` uses, so the bones have the names every
motion in the library is written for.

What is different here: rig.py places joints by reading a block-out's separate pieces (an arm is its own piece, a leg
its own), and a TRELLIS mesh is one skin. So the figure is told apart into those pieces where a T-pose shows
them (arms at the armpit, legs at the crotch, head at the narrowest just above the shoulders),
each piece is measured into the rings a block-out recipe has, rig.py reads that recipe, and then the whole, uncut
figure is bound to the skeleton it made with Blender's automatic weights. No hand-built low-poly body is needed, and nothing touches an open Blender.
"""
import json
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
source, out = os.path.abspath(args[0]), os.path.abspath(args[1])
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(REPO, ".claude", "skills", "tidy-mesh", "scripts")


def run_script(name, params):
    """A skill script with its PARAMS updated, as scripts/tidy_profile.py runs them; returns the JSON it printed."""
    with open(os.path.join(SCRIPTS, name)) as f:
        text = f.read()
    head, _, tail = text.partition("\nimport ")
    namespace = {"__name__": "__main__"}
    exec(head, namespace)
    namespace["PARAMS"].update(params)
    captured = []
    real_print = print

    def capture(*a, **k):
        line = " ".join(str(x) for x in a)
        if line.startswith("RESULT "):
            captured.append(json.loads(line[len("RESULT "):]))
        real_print(*a, **k)

    namespace["print"] = capture
    exec("import " + tail, namespace)
    return captured[-1] if captured else None


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
body = max((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for other in [o for o in bpy.context.scene.objects if o is not body]:
    bpy.data.objects.remove(other, do_unlink=True)
body.name = "body"

# ---- where a T-pose shows the pieces ----
pts = [v.co.copy() for v in body.data.vertices]
tall = max(p.z for p in pts)
reach = max(p.x for p in pts)
tips = [p for p in pts if p.x > 0.75 * reach]
arm_z = sum(p.z for p in tips) / len(tips)
sleeve = [p.z for p in pts if 0.55 * reach < p.x < 0.8 * reach]
thick = max(sleeve) - min(sleeve)
bm = bmesh.new()
bm.from_mesh(body.data)
tree = BVHTree.FromBMesh(bm)
# the crotch: the lowest height where a ray from the front, up the middle, meets the body in front of the chest's
# middle. A tail hanging between the legs to the floor is met behind it, and is not a crotch (the lizardkin's tail
# put his at 9.5 cm and his walk at 0.05 m/s; the pirate, Santa and the troll come out the same either way)
chest = [p.y for p in pts if arm_z - 1.05 * thick < p.z < arm_z - 0.7 * thick and abs(p.x) < 0.25 * reach]
chest_mid = (min(chest) + max(chest)) / 2 if chest else 0.0


def meets_front(z):
    hit = tree.ray_cast(Vector((0, -5, z)), Vector((0, 1, 0)))[0]
    return hit is not None and hit.y < chest_mid


crotch = 0.05 * tall
while crotch < 0.6 * tall and not meets_front(crotch):
    crotch += 0.005 * tall
# how wide the trunk is just under the arms (the armpit), not at its widest: a round belly or a long cardigan is
# wider than the shoulders, and cutting there leaves the arms short
below = [abs(p.x) for p in pts if arm_z - 1.05 * thick < p.z < arm_z - 0.7 * thick]
trunk = max(below) if below else 0.3 * reach
if trunk > 0.6 * reach:
    trunk = 0.35 * reach
neck, narrowest = arm_z + 0.6 * thick, 1e9
z = arm_z + 0.55 * thick
while z < min(tall * 0.97, arm_z + 0.16 * tall):   # the neck is just above the shoulders, wherever the cap narrows later
    ring = [abs(p.x) for p in pts if abs(p.z - z) < 0.012 * tall]
    if ring and max(ring) < narrowest:
        narrowest, neck = max(ring), z
    z += 0.01 * tall
cuts = {"arm_height": round(arm_z, 3), "arm_thick": round(thick, 3), "crotch": round(crotch, 3), "trunk_half_width": round(trunk, 3), "neck": round(neck, 3), "height": round(tall, 3), "reach": round(reach, 3)}


def piece_of(c):
    if c.z < crotch:
        return "leg_l" if c.x > 0 else "leg_r"
    if abs(c.x) > trunk and c.z > arm_z - 0.9 * thick:
        return "arm_l" if c.x > 0 else "arm_r"
    if c.z > neck and abs(c.x) <= trunk:
        return "head"
    return "trunk"


# ---- the pieces as a block-out recipe, for rig.py to read: each limb a stack of rings measured off the mesh ----
bm.faces.ensure_lookup_table()
label = {f.index: piece_of(f.calc_center_median()) for f in bm.faces}
points = {}
for f in bm.faces:
    points.setdefault(label[f.index], []).extend(v.co.copy() for v in f.verts)
bm.free()


def rings(name, axis, lo, hi, count=9):
    """Rings along a piece: [where along it, the middle's other two coordinates, the half-sizes there]."""
    u, v = [(1, 2), (0, 2), (0, 1)][axis]
    out, step = [], (hi - lo) / (count - 1)
    for k in range(count):
        at = lo + step * k
        near = [q for q in points[name] if abs(q[axis] - at) <= step * 0.75] or points[name]
        lows, highs = [min(q[i] for q in near) for i in (u, v)], [max(q[i] for q in near) for i in (u, v)]
        out.append([round(at, 4), round((lows[0] + highs[0]) / 2, 4), round((lows[1] + highs[1]) / 2, 4), round(max(0.01, (highs[0] - lows[0]) / 2), 4), round(max(0.01, (highs[1] - lows[1]) / 2), 4)])
    return out


head_pts = points["head"]
recipe = [
    {"name": "torso", "loft": "z", "rings": rings("trunk", 2, crotch, neck)},
    {"name": "head", "head": True, "box": {"min": [min(q[i] for q in head_pts) for i in range(3)], "max": [max(q[i] for q in head_pts) for i in range(3)]}},
    {"name": "arm", "loft": "x", "mirror": True, "rings": rings("arm_l", 0, trunk, reach)},
    {"name": "leg", "loft": "z", "mirror": True, "rings": rings("leg_l", 2, 0.0, crotch)},
]
print("CUTS %s" % json.dumps(cuts))
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
rigged = run_script("rig.py", {"meshes": ["body"], "recipe": recipe, "weights": "pieces"})
rig = bpy.data.objects[rigged["rig"]]
# rig.py bound the figure piece by piece, which is right for a block-out; this is one skin, so bind it again below
world_was = body.matrix_world.copy()
body.parent = None
body.matrix_world = world_was
for mod in list(body.modifiers):
    body.modifiers.remove(mod)
body.vertex_groups.clear()

# ---- the whole figure onto that skeleton ----
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
loose = sum(1 for v in body.data.vertices if not v.groups)
if loose:  # automatic weights left points out: they take their nearest bone
    heads = [(b.name, rig.matrix_world @ ((b.head_local + b.tail_local) / 2)) for b in rig.data.bones if b.use_deform]
    for v in body.data.vertices:
        if v.groups:
            continue
        name = min(heads, key=lambda h: (h[1] - body.matrix_world @ v.co).length)[0]
        (body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).add([v.index], 1.0, "REPLACE")

walk = run_script("walk.py", {"fps": 30})
animation = run_script("animate.py", {"motion": "walk"})
exported = run_script("export.py", {"rig": True, "path": out, "image_format": "AUTO", "draco": False, "materials": True})
record = {"source": source, "cuts": cuts, "bones": rigged["bones"], "placed_from": rigged["placed_from"], "found_by": rigged.get("found_by"), "measure": rigged["measure"],
          "weights": "automatic" if not loose else "automatic, %d points by nearest bone" % loose, "gait": walk.get("gait"), "check": animation.get("check"), "frames": animation.get("frames"),
          "bytes": os.path.getsize(out)}
with open(os.path.splitext(out)[0] + ".json", "w") as f:
    json.dump(record, f, indent=1)
gait = walk.get("gait") or {}
print("RIGGED %s: %d bones, %s weights, cut at %s, %.2f m/s at %s steps a minute, %.2f MB" % (
    os.path.basename(out), len(rigged["bones"]), record["weights"], json.dumps(cuts), gait.get("speed_m_s", 0), gait.get("cadence_steps_per_min", "?"), record["bytes"] / 1e6))
