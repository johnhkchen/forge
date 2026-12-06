"""Shared helpers for the Blender side of the simplifier comparison (runs inside Blender's Python).

mbin: the little mesh file the Blender and Node sides hand each other. Polygons are kept as they are (so
QuadriFlow's quads survive), unlike a GLB, which is always triangles.

    b"MBIN" | uint32 header length | JSON header {nv, nf, nl} padded to 4 bytes
    | float32 positions [nv*3] | uint32 face sizes [nf] | uint32 loop vertex indices [nl]
"""
import json
import struct

import bpy
import numpy as np


def read_mbin(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"MBIN", path
    hlen = struct.unpack("<I", data[4:8])[0]
    head = json.loads(data[8:8 + hlen].decode())
    off = 8 + hlen
    off += (-off) % 4
    nv, nf, nl = head["nv"], head["nf"], head["nl"]
    pos = np.frombuffer(data, np.float32, nv * 3, off).reshape(nv, 3)
    off += nv * 12
    sizes = np.frombuffer(data, np.uint32, nf, off)
    off += nf * 4
    loops = np.frombuffer(data, np.uint32, nl, off)
    return pos.copy(), sizes.copy(), loops.copy()


def write_mbin(path, pos, sizes, loops):
    head = json.dumps({"nv": int(len(pos)), "nf": int(len(sizes)), "nl": int(len(loops))}).encode()
    pad = (-(8 + len(head))) % 4
    with open(path, "wb") as f:
        f.write(b"MBIN" + struct.pack("<I", len(head) + pad) + head + b" " * pad)
        f.write(np.ascontiguousarray(pos, np.float32).tobytes())
        f.write(np.ascontiguousarray(sizes, np.uint32).tobytes())
        f.write(np.ascontiguousarray(loops, np.uint32).tobytes())


def mesh_arrays(obj):
    """Positions (world = local here: transforms are always applied), face sizes, loop vertex indices."""
    me = obj.data
    pos = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", pos)
    sizes = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", sizes)
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    return pos.reshape(-1, 3), sizes.astype(np.uint32), loops.astype(np.uint32)


def object_from_arrays(name, pos, sizes, loops):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(pos))
    me.vertices.foreach_set("co", np.ascontiguousarray(pos, np.float32).reshape(-1))
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(loops, np.int32))
    me.polygons.add(len(sizes))
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    me.polygons.foreach_set("loop_start", starts)
    me.update(calc_edges=True)
    me.validate(verbose=False)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def import_glb_joined(path, name):
    """Import a GLB the way clean.py does: every mesh joined into one object, transforms applied."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in new:
        if o is not obj and o.name in bpy.data.objects and o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    obj.name = name
    return obj


def tri_count(obj):
    return int(sum(len(p.vertices) - 2 for p in obj.data.polygons))


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
