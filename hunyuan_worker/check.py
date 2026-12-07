"""Build-time check (no GPU): fail the image build, not a paid GPU job.

Imports everything the worker imports, builds P3-SAM on the CPU and loads its
weights (and Sonata's) to be sure every key matches, runs pymeshlab's filters
the way X-Part does, and runs our own mesh helpers on a small mesh.
"""

import ast
import contextlib
import io
import os
import sys

HY = os.environ["HY3DPART_DIR"]
WEIGHTS = os.environ["HY3DPART_WEIGHTS"]
sys.path[:0] = [f"{HY}/P3-SAM", f"{HY}/P3-SAM/demo", f"{HY}/XPart"]

for path in ("/app/handler.py", "/app/parts.py"):
    ast.parse(open(path).read(), path)

import numpy as np  # noqa: E402
import torch  # noqa: E402
import trimesh  # noqa: E402
import flash_attn, spconv.pytorch, torch_scatter, torch_cluster, pymeshlab, fpsample, numba, runpod  # noqa: E402,F401,E401

assert torch.version.cuda, "PyTorch has no CUDA"
print("torch", torch.__version__, "cuda", torch.version.cuda, "numpy", np.__version__, "trimesh", trimesh.__version__)

# P3-SAM: the demo module the worker uses, the model built, every weight matched.
from auto_mask import P3SAM, AutoMask, set_seed  # noqa: E402,F401

log = io.StringIO()
with contextlib.redirect_stdout(log):
    model = P3SAM()
    model.load_state_dict(ckpt_path=f"{WEIGHTS}/p3sam/p3sam.safetensors")
text = log.getvalue()
print(text[-2000:])
bad = [
    line
    for line in text.splitlines()
    if line.startswith(("missing key", "mismatching shape", "unexpected key")) and "num_batches_tracked" not in line
]
assert not bad, bad[:10]
print("P3-SAM params", sum(p.numel() for p in model.parameters()) / 1e6, "M")
del model

# X-Part: the pipeline and every class its configs name.
import json  # noqa: E402
from easydict import EasyDict  # noqa: E402
from partgen.partformer_pipeline import PartFormerPipeline  # noqa: E402,F401
from partgen.utils.misc import get_obj_from_str, instantiate_from_config  # noqa: E402
from partgen.utils.mesh_utils import fix_mesh  # noqa: E402


def targets(node):
    if isinstance(node, dict):
        if "target" in node:
            yield node["target"]
        for v in node.values():
            yield from targets(v)


for name in ("model", "conditioner", "shapevae", "scheduler"):
    with open(f"{WEIGHTS}/{name}/config.json") as f:
        config = json.load(f)
    for target in targets(config):
        get_obj_from_str(target)
    print("X-Part", name, "classes import")
instantiate_from_config(EasyDict(json.load(open(f"{WEIGHTS}/scheduler/config.json"))))

# pymeshlab as X-Part's fix_mesh uses it. It drops every edge longer than
# 8/512, so the sphere has to be as fine as a marching-cubes mesh.
fixed = fix_mesh(trimesh.creation.icosphere(subdivisions=6, radius=0.5))
assert len(fixed.faces) > 0
print("pymeshlab fix_mesh ok", len(fixed.faces))

# Our helpers, end to end on a small mesh.
import parts as P  # noqa: E402

mesh = trimesh.util.concatenate([trimesh.creation.box(), trimesh.creation.icosphere().apply_translation([2, 0, 0])])
glb = P.geometry_glb(mesh)
import zlib  # noqa: E402

loaded = P.load_mesh(P.decode_mesh_bytes(zlib.compress(glb)))
assert len(loaded.faces) == len(mesh.faces)
ids = np.where(loaded.triangles_center[:, 0] > 1, 7, 3)
ids[:2] = -1
labels = P.relabel(ids, loaded)
records = P.part_records(loaded, labels)
assert [r["id"] for r in records] == [0, 1], records
small = P.decimate(trimesh.creation.icosphere(subdivisions=5), 2000)
back = P.transfer_labels(small, np.zeros(len(small.faces), dtype=np.int64), trimesh.creation.icosphere(subdivisions=5))
assert (back == 0).all()
out = P.coloured_parts_glb(loaded, labels)
scene = trimesh.load(io.BytesIO(out), file_type="glb")
print("parts.glb nodes", sorted(scene.graph.nodes_geometry))
print("check ok")
