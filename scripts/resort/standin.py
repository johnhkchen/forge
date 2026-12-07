"""Light stand-ins of raw TRELLIS meshes, for the sculptor's room in the resort. Free; needs Blender.

    python3 scripts/resort/standin.py [name ...] [--tris 2400] [--out DIR]

A raw TRELLIS mesh is about ten megabytes: far too heavy for a phone. The sculptor's lumpy form in the resort is the
same shape cut down hard: the real raw mesh, skinned as one closed surface and reduced to about 2,400 triangles, with
no picture on it (it is shown as bare clay): whole, lumpy, and recognisably the thing. Reads the raw mesh where it is (this checkout's cottage/raw/, else the main checkout's, never copied) and
writes resort/rough/<name>.glb, a few tens of kilobytes. At most two Blenders run at once.

With no names it makes the ones the Forge building cycles (ITEMS below).
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
# What the Forge building's two lines cycle through (gallery/resort-forge.js PROPS and CAST): the raw mesh's name.
ITEMS = ["pot-vase-painted", "carp-figurehead", "snowman", "sleigh", "studio-kiln", "pot-teapot", "reindeer-standing", "res-postbox",
         "res-conductor-sheet", "res-postie-sheet", "res-lineworker-sheet", "santa-sheet", "troll-sheet", "lizardkin-sheet"]


def inside_blender(raw, out, tris, voxels=140):
    """The raw mesh, whole, in few triangles: skinned as one closed surface, then reduced. No smoothing: it stays lumpy.

    A raw TRELLIS mesh is not one surface. Read from a .glb it is a thousand loose pieces (glTF splits it along every
    seam of its picture), and even welded it is a handful of shells that cross and lie inside one another. Reduced as
    it comes, each piece shrinks on its own and the form falls to shards with holes between them; welded, it will not
    reduce at all. So the shape is skinned first, exactly as the clean-up does it (scripts/cottage/clean.py, "lumps"):
    Blender's voxel skin when that comes out sound, else the flood-filled solid skin. The skin is closed, so reducing
    it cannot open a hole. Then it is checked: open edge, and how far the raw surface stands from it.
    """
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0, os.path.join(REPO, "scripts", "cottage"))
    from solid_skin import measure, solid_skin, sound, tidy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw)
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    high = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    high.data.materials.clear()
    before = sum(len(p.vertices) - 2 for p in high.data.polygons)
    size, cube = max(high.dimensions), max(high.dimensions) / voxels
    bpy.ops.object.duplicate()
    piece = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-5)
    bpy.ops.object.mode_set(mode="OBJECT")
    skin = piece.modifiers.new("skin", "REMESH")
    skin.mode = "VOXEL"
    skin.voxel_size = cube
    bpy.ops.object.modifier_apply(modifier=skin.name)
    used = "voxel"
    if sound(measure(piece, high, cube, float(Vector(high.dimensions).length))):
        tidy(piece, cube)
    else:   # a leaky raw file: the voxel skin wraps every sheet in a hollow sleeve, so the flood-filled skin instead
        bpy.data.objects.remove(piece, do_unlink=True)
        piece, _ = solid_skin(high, voxels=voxels, smooth=0, name="piece")
        used = "solid"
    for o in bpy.context.scene.objects:
        o.select_set(o is piece)
    bpy.context.view_layer.objects.active = piece
    skinned = sum(len(p.vertices) - 2 for p in piece.data.polygons)
    reduce = piece.modifiers.new("reduce", "DECIMATE")
    reduce.ratio = min(1.0, tris / max(1, skinned))
    bpy.ops.object.modifier_apply(modifier=reduce.name)
    # is it whole, and is it the same thing? open edge against all its edges; how far the raw surface stands from it
    bm = bmesh.new()
    bm.from_mesh(piece.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    open_share = sum(e.calc_length() for e in bm.edges if len(e.link_faces) < 2) / (sum(e.calc_length() for e in bm.edges) or 1)
    now = BVHTree.FromBMesh(bm)
    bm.to_mesh(piece.data)
    bm.free()
    step = max(1, len(high.data.vertices) // 20000)
    off = sorted((now.find_nearest(high.data.vertices[i].co)[3] or 0) / size for i in range(0, len(high.data.vertices), step))
    for p in piece.data.polygons:
        p.use_smooth = False   # lumps, with their facets showing
    for o in list(bpy.context.scene.objects):
        if o is not piece:
            bpy.data.objects.remove(o)
    piece.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_materials="NONE", export_texcoords=False, export_yup=True, export_apply=True)
    after = sum(len(p.vertices) - 2 for p in piece.data.polygons)
    print("ROUGH %s: %d triangles down to %d (%s skin), open edge %.1f%%, the raw surface off it by %.1f%% of its size typically and %.1f%% at worst, %d KB" % (
        os.path.basename(out), before, after, used, open_share * 100, off[len(off) // 2] * 100, off[-1] * 100, os.path.getsize(out) // 1024))


def main_checkout():
    listing = subprocess.run(["git", "-C", REPO, "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    return listing.split("\n", 1)[0].replace("worktree ", "").strip() or REPO


def one(name, tris, main, folder=None):
    raw = next((p for p in (os.path.join(root, "cottage", "raw", name, "mesh.glb") for root in (REPO, main)) if os.path.exists(p)), None)
    out = os.path.join(folder or os.path.join(REPO, "resort", "rough"), name.removesuffix("-sheet").removeprefix("res-") + ".glb" if name.endswith("-sheet") else name + ".glb")
    if not raw:
        print("ROUGH %s: no raw mesh here or in the main checkout" % name, flush=True)
        return
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", raw, out, str(tris)], capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("ROUGH ")), None)
    print(line or "ROUGH %s FAILED %s" % (name, (done.stdout[-300:] + done.stderr[-300:])), flush=True)


def main():
    args = sys.argv[1:]
    tris = int(args[args.index("--tris") + 1]) if "--tris" in args else 2400
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--tris", "--out"))] or ITEMS
    folder = os.path.abspath(args[args.index("--out") + 1]) if "--out" in args else None   # --out DIR: somewhere else, to try a change
    if folder:
        os.makedirs(folder, exist_ok=True)
    os.makedirs(os.path.join(REPO, "resort", "rough"), exist_ok=True)
    main_root = main_checkout()
    with ThreadPoolExecutor(1) as pool:   # one Blender at a time (others are working on this machine too)
        list(pool.map(lambda n: one(n, tris, main_root, folder), names))


if __name__ == "__main__":
    if "--" in sys.argv and os.path.basename(sys.argv[0]).lower().startswith("blender") or "bpy" in sys.modules:
        raw_path, out_path, count = sys.argv[sys.argv.index("--") + 1:][:3]
        inside_blender(raw_path, out_path, int(count))
    else:
        main()
