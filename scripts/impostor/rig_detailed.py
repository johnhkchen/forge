"""Gives a character's detailed mesh the skeleton of one of its rigged versions, so it can be baked as cards.

    Blender -b --factory-startup -P scripts/impostor/rig_detailed.py -- <run> [--from painted] [--mesh final.glb|dressed] [--name detailed]

A card costs the same to draw however fine the model it was pictured from, so the cards may as well be
pictured from the best model there is. That model (final.glb: the raw mesh, some 290,000 triangles, stood
up and sized, with its own texture) has no skeleton. This puts the skeleton of <from>-walk.glb on it:

  1. both are brought in as they rest (the rigged version's walk file, and the detailed mesh);
  2. how far apart the two surfaces are is measured, from every point of the detailed mesh to the nearest
     place on the rigged one (they are the same character built two ways, so centimetres are expected);
  3. every point of the detailed mesh takes the bone weights of that nearest place (the weights of the
     corners of the face it lies on, the nearer corners counting more);
  4. the detailed mesh, the skeleton and the walk are written as profiles/<name>-walk.glb.

A character of hard parts (a robot: its lowpoly_build.json says "rigid": true) takes only the one bone that
counts most there: its rigged version follows one bone a point, and a blend across the corners of a face that
straddles two parts would bend the part, and put scraps of the next part on its card. And what is painted on it is
kept whole: the scan is one skin, with a dial or a badge only painted there, a little bigger than the rigged
version's own piece for it and a little off. The rim of the dial then lay nearest the trunk under the piece, took
the spine's bone where the dial took the chest's, and came away from it when he leaned. So every point of the scan
within PIECE_REACH_M of a hard piece that follows one bone (hard_pieces) takes that piece's bone, when the bone it
would have had is of the same limb or the trunk too: a dial claims the skin round it, an arm does not claim the chest.

A body under the clothes (README: "A real body under the clothes"). A character whose clothes hide its body (a
long skirt) has a base body made for real (base/final.glb) and each hiding garment cut out of the clothed mesh
(garments/<gear>.glb). final.glb has the skirt and a guess under it; so when both are there the detailed model is
the two together, "dressed" (--mesh final.glb asks for the old one). The legs under a skirt are then legs, for
the cards to show when the skirt swings up, and the skirt is a mesh of its own, "gear: <its name>", for the cards
to treat as the dress it is (bake_impostor.py: chains_of). Weights go kind to kind: a garment's points take the
weights of the same garment in the rigged version (its swing chains among them), the body's take the body's,
the skin each garment hides included ("body under: ..."), never the garment's.

It is only ever pictured, never played: nothing else reads the file. Prints RIG lines and RESULT {json}.
Never touches an open Blender.
"""

import glob
import json
import os
import sys
import time

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def bring(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before]


def gear_of(obj):
    """The garment a rigged version's mesh is ("gear: ruffled skirt" is the ruffled skirt), or None for the body."""
    return obj.get("gear") or (obj.name[len("gear: "):] if obj.name.startswith("gear: ") else None)


PIECE_REACH_M = 0.03  # a hard piece on one bone claims the scan's points this near it


def chain_of(bone):
    """The limb a bone is of ("arm_l", "leg_r"), or "trunk" (rig.py has the same)."""
    for key, chain in (("arm", "arm"), ("hand", "arm"), ("shoulder", "arm"), ("thigh", "leg"), ("shin", "leg"), ("foot", "leg"), ("toe", "leg")):
        if key in bone:
            return chain + bone[-2:]
    return "trunk"


def hard_pieces(objects):
    """[(a tree of its faces, its bone)] for every piece of the rigged meshes (points joined by faces, points at one
    place counting as one) whose points all follow the same one bone: a dial, an eye, a pouch, a hat."""
    out = []
    for obj in objects:
        me = obj.data
        names = [g.name for g in obj.vertex_groups]
        world = [obj.matrix_world @ v.co for v in me.vertices]
        place = {}
        weld = [place.setdefault((round(p.x, 4), round(p.y, 4), round(p.z, 4)), i) for i, p in enumerate(world)]
        root = list(range(len(world)))

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i
        for poly in me.polygons:
            first = find(weld[poly.vertices[0]])
            for i in poly.vertices[1:]:
                root[find(weld[i])] = first
        bone_of = [max(((g.weight, names[g.group]) for g in v.groups), default=(0.0, None))[1] for v in me.vertices]
        pieces = {}
        for poly in me.polygons:
            pieces.setdefault(find(weld[poly.vertices[0]]), []).append(poly)
        for polys in pieces.values():
            bones = {bone_of[i] for poly in polys for i in poly.vertices}
            if len(bones) == 1 and None not in bones:
                out.append((BVHTree.FromPolygons(world, [tuple(poly.vertices) for poly in polys]), bones.pop()))
    return out


def surface(objects):
    """(a tree of the objects' faces, every corner's place, every face's corners, every corner's weights by bone)."""
    points, faces, weights = [], [], []
    for obj in objects:
        start = len(points)
        names = [g.name for g in obj.vertex_groups]
        for v in obj.data.vertices:
            points.append(obj.matrix_world @ v.co)
            weights.append({names[g.group]: g.weight for g in v.groups if g.weight > 0})
        faces += [tuple(start + i for i in p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(points, faces), points, faces, weights


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    flag = lambda name, default: args[args.index(name) + 1] if name in args else default
    run = os.path.abspath(args[0])
    rigged, name = flag("--from", "painted"), flag("--name", "detailed")
    worn = sorted(glob.glob(os.path.join(run, "garments", "*.glb")))
    mesh = flag("--mesh", "dressed" if worn and os.path.isfile(os.path.join(run, "base", "final.glb")) else "final.glb")
    began = time.time()
    recipe_path = os.path.join(run, "lowpoly_build.json")
    rigid = False
    if os.path.isfile(recipe_path):
        with open(recipe_path) as f:
            rigid = bool(json.load(f).get("rigid"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30
    old = bring(os.path.join(run, "profiles", rigged + "-walk.glb"))
    rig = next(o for o in old if o.type == "ARMATURE")
    rigged_meshes = [o for o in old if o.type == "MESH" and o.find_armature()]
    if mesh == "dressed":
        # the base body, and each garment put back on it as a mesh of its own (follow.py stood them where final.glb stands)
        fine = [o for o in bring(os.path.join(run, "base", "final.glb")) if o.type == "MESH"]
        for o in fine:
            o["kind"] = "body"
        for path in worn:
            for o in bring(path):
                if o.type == "MESH":
                    o["gear"] = o.get("gear") or os.path.splitext(os.path.basename(path))[0].replace("-", " ")
                    o["kind"] = "gear"
                    fine.append(o)
        put_back = {o["gear"] for o in fine if o["kind"] == "gear"}
        print("RIG dressed: the base body and %s" % ", ".join(sorted(put_back)), flush=True)
        # kind to kind: a garment from the same garment; the body from everything else, the skin it hides included
        donors_of = {gear: [o for o in rigged_meshes if gear_of(o) == gear] for gear in put_back}
        donors_of[None] = [o for o in rigged_meshes if gear_of(o) not in put_back]
    else:
        fine = [o for o in bring(os.path.join(run, mesh)) if o.type == "MESH"]
        donors_of = {None: [o for o in rigged_meshes if not o.get("under")]}
    trees = {k: surface(v) for k, v in donors_of.items() if v}
    pieces = hard_pieces([o for v in donors_of.values() for o in v]) if rigid else []
    claimed = 0

    bones = [b.name for b in rig.data.bones]
    apart = []
    for obj in fine:
        gear = obj.get("gear") if obj.get("kind") == "gear" else None
        tree, points, faces, weights = trees.get(gear) or trees[None]
        groups = {b: obj.vertex_groups.new(name=b) for b in bones}
        for v in obj.data.vertices:
            at = obj.matrix_world @ v.co
            spot, _, face, far = tree.find_nearest(at)
            apart.append(far)
            total = {}
            for corner in faces[face]:
                share = 1.0 / max((points[corner] - spot).length, 1e-5)
                for bone, w in weights[corner].items():
                    total[bone] = total.get(bone, 0.0) + w * share
            best = sorted(total.items(), key=lambda pair: -pair[1])[:1 if rigid else 4]
            if rigid and best:  # what is painted round a hard piece goes with the piece
                near, nearest = None, PIECE_REACH_M
                for piece, bone in pieces:
                    hit = piece.find_nearest(at, nearest)
                    if hit[0] is not None and hit[3] < nearest:
                        near, nearest = bone, hit[3]
                if near is not None and near != best[0][0] and chain_of(near) == chain_of(best[0][0]):
                    best, claimed = [(near, 1.0)], claimed + 1
            whole = sum(w for _, w in best) or 1.0
            for bone, w in best:
                groups[bone].add([v.index], w / whole, "REPLACE")
        world = obj.matrix_world.copy()
        obj.parent = rig
        obj.matrix_world = world
        obj.modifiers.new("Armature", "ARMATURE").object = rig
        obj["named"] = "gear: %s" % gear if gear else "body"
    apart = np.array(apart)
    if rigid:
        print("RIG a hard character: %d hard pieces on one bone claimed %d of the scan's points within %g cm of them" % (len(pieces), claimed, PIECE_REACH_M * 100), flush=True)
    said = {"points": int(len(apart)), **({"rigid": True, "claimed_by_pieces": claimed} if rigid else {}), "triangles": sum(len(p.vertices) - 2 for o in fine for p in o.data.polygons),
            "apart_cm": {"typical": round(float(np.median(apart)) * 100, 2), "mean": round(float(apart.mean()) * 100, 2),
                         "p95": round(float(np.percentile(apart, 95)) * 100, 2), "worst": round(float(apart.max()) * 100, 2)}}
    print("RIG the two surfaces are %(typical)s cm apart at a typical point, %(p95)s cm at the 95th in a hundred, %(worst)s cm at worst" % said["apart_cm"], flush=True)

    for obj in old:
        if obj.type != "ARMATURE":
            bpy.data.objects.remove(obj)
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj not in fine:
            bpy.data.objects.remove(obj)  # a bone's display shape
    for obj in fine:  # (named once the rigged version's own meshes are gone, so a name is not taken)
        obj.name = obj["named"]
        del obj["named"]
    out = os.path.join(run, "profiles", name + "-walk.glb")
    # (with what the skeleton says of itself: its description of what it wears loose, and which fabric step moved its
    # cloth, go with it, so the cards and scripts/fabric_survey.py read this file as they read the tidy one)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=True, export_yup=True, export_extras=True)
    said.update({"glb": out, "bytes": os.path.getsize(out), "seconds": round(time.time() - began, 1), "skeleton_from": rigged + "-walk.glb", "mesh": mesh,
                 **({"garments": sorted(o["gear"] for o in fine if o.get("kind") == "gear")} if mesh == "dressed" else {})})
    with open(os.path.join(run, "profiles", name + "-walk.json"), "w") as f:
        json.dump({"rig_detailed": said}, f, indent=1)
    print("RESULT " + json.dumps(said))


main()
