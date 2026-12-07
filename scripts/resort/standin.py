"""Light stand-ins of raw TRELLIS meshes, for the sculptor's room in the resort. Free; needs Blender.

    python3 scripts/resort/standin.py [name ...] [--tris 1200]

A raw TRELLIS mesh is about ten megabytes: far too heavy for a phone. The sculptor's lumpy form in the resort is the
same shape cut down hard: the real raw mesh, reduced to about 1,200 triangles, with no picture on it (it is shown as
bare clay). Reads the raw mesh where it is (this checkout's cottage/raw/, else the main checkout's, never copied) and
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


def inside_blender(raw, out, tris):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=raw)
    parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in bpy.context.scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    piece = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    piece.data.materials.clear()
    before = sum(len(p.vertices) - 2 for p in piece.data.polygons)
    reduce = piece.modifiers.new("reduce", "DECIMATE")
    reduce.ratio = min(1.0, tris / max(1, before))
    bpy.ops.object.modifier_apply(modifier=reduce.name)
    for p in piece.data.polygons:
        p.use_smooth = False   # lumps, with their facets showing
    for o in list(bpy.context.scene.objects):
        if o is not piece:
            bpy.data.objects.remove(o)
    piece.select_set(True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_materials="NONE", export_texcoords=False, export_yup=True, export_apply=True)
    after = sum(len(p.vertices) - 2 for p in piece.data.polygons)
    print("ROUGH %s: %d triangles down to %d, %d KB" % (os.path.basename(out), before, after, os.path.getsize(out) // 1024))


def main_checkout():
    listing = subprocess.run(["git", "-C", REPO, "worktree", "list", "--porcelain"], capture_output=True, text=True).stdout
    return listing.split("\n", 1)[0].replace("worktree ", "").strip() or REPO


def one(name, tris, main):
    raw = next((p for p in (os.path.join(root, "cottage", "raw", name, "mesh.glb") for root in (REPO, main)) if os.path.exists(p)), None)
    out = os.path.join(REPO, "resort", "rough", name.removesuffix("-sheet").removeprefix("res-") + ".glb" if name.endswith("-sheet") else name + ".glb")
    if not raw:
        print("ROUGH %s: no raw mesh here or in the main checkout" % name, flush=True)
        return
    done = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", raw, out, str(tris)], capture_output=True, text=True)
    line = next((l for l in done.stdout.splitlines() if l.startswith("ROUGH ")), None)
    print(line or "ROUGH %s FAILED %s" % (name, (done.stdout[-300:] + done.stderr[-300:])), flush=True)


def main():
    args = sys.argv[1:]
    tris = int(args[args.index("--tris") + 1]) if "--tris" in args else 1200
    names = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--tris")] or ITEMS
    os.makedirs(os.path.join(REPO, "resort", "rough"), exist_ok=True)
    main_root = main_checkout()
    with ThreadPoolExecutor(2) as pool:   # at most two Blenders at once
        list(pool.map(lambda n: one(n, tris, main_root), names))


if __name__ == "__main__":
    if "--" in sys.argv and os.path.basename(sys.argv[0]).lower().startswith("blender") or "bpy" in sys.modules:
        raw_path, out_path, count = sys.argv[sys.argv.index("--") + 1:][:3]
        inside_blender(raw_path, out_path, int(count))
    else:
        main()
