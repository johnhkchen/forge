"""A point cloud in, a coloured surface out, for the trim page. Background Blender.

    blender -b --factory-startup -P scripts/trim/points.py -- POINTS.glb SURFACE.glb

Some "anything to 3D" tools export their model as coloured points (glTF mode 0: dots, no faces). clean.py rebuilds a
surface, so it needs one to start from. This makes it: every point becomes a small ball of fog (Points to Volume,
a radius about two and a half times the gap between neighbouring points, so neighbours overlap and the shell is
closed), the fog's skin is made a mesh (Volume to Mesh), and each of the skin's corners takes the colour of the
nearest point. The surface is written with that colour feeding its base colour, which is what clean.py bakes.
"""
import json
import random
import sys

import bpy
from mathutils.kdtree import KDTree

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
clouds = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.vertices) and not len(o.data.polygons)]
if not clouds:
    raise SystemExit("no point cloud in this file")
bpy.ops.object.select_all(action="DESELECT")
for o in clouds:
    o.select_set(True)
bpy.context.view_layer.objects.active = clouds[0]
if len(clouds) > 1:
    bpy.ops.object.join()
cloud = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for other in [o for o in bpy.context.scene.objects if o is not cloud]:
    bpy.data.objects.remove(other, do_unlink=True)
colour = next((a.name for a in cloud.data.color_attributes), None)

# the gap between neighbouring points, from a sample
verts = cloud.data.vertices
tree = KDTree(len(verts))
for i, v in enumerate(verts):
    tree.insert(v.co, i)
tree.balance()
random.seed(1)
points = len(verts)
gaps = sorted(tree.find_n(verts[random.randrange(len(verts))].co, 2)[1][2] for _ in range(min(3000, len(verts))))
gap = gaps[len(gaps) // 2] or 1e-3
size = max(cloud.dimensions)
voxel = max(1.5 * gap, size / 450)          # no finer than the trim will use (it rebuilds at a few hundred across)
radius = max(2.5 * gaps[int(len(gaps) * 0.9)], 1.5 * voxel)

group = bpy.data.node_groups.new("surface", "GeometryNodeTree")
group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
nodes, links = group.nodes, group.links
inp, outp = nodes.new("NodeGroupInput"), nodes.new("NodeGroupOutput")
to_points = nodes.new("GeometryNodeMeshToPoints")
to_points.inputs["Radius"].default_value = radius
fog = nodes.new("GeometryNodePointsToVolume")
fog.inputs["Resolution Mode"].default_value = "Size"   # a menu socket since Blender 5
fog.inputs["Voxel Size"].default_value = voxel
fog.inputs["Radius"].default_value = radius
skin = nodes.new("GeometryNodeVolumeToMesh")
skin.inputs["Resolution Mode"].default_value = "Grid"
links.new(inp.outputs[0], to_points.inputs["Mesh"])
links.new(to_points.outputs["Points"], fog.inputs["Points"])
links.new(fog.outputs["Volume"], skin.inputs["Volume"])
last = skin.outputs["Mesh"]
if colour:
    where = nodes.new("GeometryNodeInputPosition")
    nearest = nodes.new("GeometryNodeSampleNearest")
    nearest.domain = "POINT"
    links.new(inp.outputs[0], nearest.inputs["Geometry"])
    links.new(where.outputs["Position"], nearest.inputs["Sample Position"])
    read = nodes.new("GeometryNodeInputNamedAttribute")
    read.data_type = "FLOAT_COLOR"
    read.inputs["Name"].default_value = colour
    pick = nodes.new("GeometryNodeSampleIndex")
    pick.data_type, pick.domain = "FLOAT_COLOR", "POINT"
    links.new(inp.outputs[0], pick.inputs["Geometry"])
    links.new(read.outputs["Attribute"], pick.inputs["Value"])
    links.new(nearest.outputs["Index"], pick.inputs["Index"])
    store = nodes.new("GeometryNodeStoreNamedAttribute")
    store.data_type, store.domain = "FLOAT_COLOR", "POINT"
    store.inputs["Name"].default_value = "Color"
    links.new(skin.outputs["Mesh"], store.inputs["Geometry"])
    links.new(pick.outputs["Value"], store.inputs["Value"])
    last = store.outputs["Geometry"]
links.new(last, outp.inputs[0])
mod = cloud.modifiers.new("surface", "NODES")
mod.node_group = group
bpy.ops.object.modifier_apply(modifier=mod.name)
if not len(cloud.data.polygons):
    raise SystemExit("the points did not close into a surface")

material = bpy.data.materials.new("surface")
material.use_nodes = True
shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Metallic"].default_value = 0.0
shader.inputs["Roughness"].default_value = 1.0
if "Color" in cloud.data.color_attributes:
    cloud.data.color_attributes.active_color = cloud.data.color_attributes["Color"]
    node = material.node_tree.nodes.new("ShaderNodeVertexColor")
    node.layer_name = "Color"
    material.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
cloud.data.materials.clear()
cloud.data.materials.append(material)
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=False, export_apply=True, export_vertex_color="ACTIVE",
                          export_animations=False, export_cameras=False, export_lights=False)
print("SURFACE " + json.dumps({"points": points, "gap": round(gap, 6), "voxel": round(voxel, 6), "radius": round(radius, 6),
                               "triangles": sum(len(p.vertices) - 2 for p in cloud.data.polygons), "colour": colour}))
