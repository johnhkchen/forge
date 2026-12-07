# syntax=docker/dockerfile:1.7
#
# Tencent Hunyuan3D-Part (P3-SAM part segmentation + X-Part part generation)
# as a RunPod Serverless worker. See handler.py for the job format.
#
# Licence: Tencent's Hunyuan licence excludes the EU, the UK and South Korea.
# This image is meant for an endpoint pinned to US datacentres, with no
# network volume (ours is in the EU). Every weight is baked in here, so the
# worker never reaches for one at run time.
#
# Weights, pinned (about 10 GB in all):
#   tencent/Hunyuan3D-Part  p3sam 0.45 GB; X-Part model 6.6 GB,
#                           conditioner 1.8 GB, shapevae 0.66 GB
#   facebook/sonata         sonata.pth 0.43 GB (P3-SAM's backbone)
# Each big file is its own layer, so no layer passes 7 GB.
#
# Stages: `deps` (Python packages and the model code), `p3sam` (+ P3-SAM's
# weights), `check` (+ our code; imports everything and loads P3-SAM on the
# CPU, so a broken build fails here and not on a paid GPU), and the final
# image (+ X-Part's weights + our code from `check`). Our code comes last, so
# changing it reuses the weight layers.
#
# Stack: PyTorch 2.6 + CUDA 12.4 + Python 3.11, as the TRELLIS worker, with
# prebuilt wheels for flash-attn, spconv, torch-scatter and torch-cluster:
# nothing compiles. Upstream tests on PyTorch 2.4 + CUDA 12.1.

FROM pytorch/pytorch:2.6.0-cuda12.4-cudnn9-runtime AS deps

ARG HY3DPART_COMMIT=e96be065375438962375b55326416291342958a7

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

# libgl1 and libglib2.0 are what pymeshlab's bundled Qt asks of the system.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates libgl1 libglib2.0-0 libgomp1 \
 && rm -rf /var/lib/apt/lists/*

# Keep the image's own PyTorch: no package below may swap it.
RUN python -c "import torch; print('torch==' + torch.__version__.split('+')[0])" > /constraints.txt \
 && cat /constraints.txt

# flash-attn from its official release, matching torch's C++ ABI (Sonata, the
# point backbone in both models, runs its attention through it).
RUN ABI=$(python -c "import torch; print('TRUE' if torch._C._GLIBCXX_USE_CXX11_ABI else 'FALSE')") \
 && pip install -c /constraints.txt \
      "https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.3/flash_attn-2.7.3+cu12torch2.6cxx11abi${ABI}-cp311-cp311-linux_x86_64.whl"

RUN pip install -c /constraints.txt --only-binary=torch-scatter,torch-cluster \
      -f https://data.pyg.org/whl/torch-2.6.0+cu124.html \
      "torch-scatter==2.1.2" "torch-cluster==1.6.3"

# What P3-SAM and X-Part import (their requirements.txt and the official
# Space's pins where they give one), plus the RunPod SDK and our decimator.
RUN pip install --prefer-binary -c /constraints.txt \
      "numpy==2.1.2" "scipy==1.15.3" "trimesh==4.4.7" "pymeshlab==2023.12.post3" \
      "spconv-cu124==2.3.8" "diffusers==0.30.0" "safetensors>=0.4.4" \
      "einops==0.8.0" "omegaconf==2.3.0" "pyyaml" "tqdm" "timm" "addict" "easydict" \
      "numba>=0.61" "fpsample==0.3.3" "scikit-learn" "scikit-image" \
      "fast-simplification>=0.1.9" "huggingface_hub>=0.34" "hf_xet" "runpod>=1.7"

# The model code, pinned, without its sample meshes and pictures.
RUN mkdir -p /tmp/hy && cd /tmp/hy \
 && git init -q && git remote add origin https://github.com/Tencent-Hunyuan/Hunyuan3D-Part.git \
 && git fetch -q --depth 1 origin ${HY3DPART_COMMIT} && git checkout -q FETCH_HEAD \
 && mkdir -p /app/hy3dpart && cp -r P3-SAM XPart LICENSE NOTICE /app/hy3dpart/ \
 && rm -rf /tmp/hy /app/hy3dpart/P3-SAM/images /app/hy3dpart/P3-SAM/demo/assets \
           /app/hy3dpart/XPart/data /app/hy3dpart/XPart/assets

ENV HY3DPART_DIR=/app/hy3dpart \
    HY3DPART_WEIGHTS=/models/Hunyuan3D-Part \
    HY3DPART_REVISION=677174466c53571e8bacd5050dff5948734a1a4d \
    SONATA_REVISION=df99897472c09f91ba9288da0a034aacffc0b010


FROM deps AS p3sam
# Sonata goes where P3-SAM's code looks for it (/root/sonata); with
# HF_HUB_OFFLINE=1 at run time, huggingface_hub hands back this copy.
RUN python - <<'EOF'
import os
from huggingface_hub import hf_hub_download
hf_hub_download("facebook/sonata", "sonata.pth", revision=os.environ["SONATA_REVISION"], local_dir="/root/sonata")
for name in ["p3sam/p3sam.safetensors", "p3sam/config.json", "config.json", "LICENSE.txt", "NOTICE.txt",
             "model/config.json", "conditioner/config.json", "shapevae/config.json", "scheduler/config.json"]:
    hf_hub_download("tencent/Hunyuan3D-Part", name, revision=os.environ["HY3DPART_REVISION"],
                    local_dir=os.environ["HY3DPART_WEIGHTS"])
EOF


FROM p3sam AS check
COPY handler.py parts.py check.py /app/
WORKDIR /app
RUN HF_HUB_OFFLINE=1 python check.py


FROM p3sam
# X-Part, one file per layer. Build with --build-arg BAKE_XPART=0 for an
# image without it; the worker then fetches these three on its first "parts"
# job, onto the container disk.
ARG BAKE_XPART=1
RUN if [ "$BAKE_XPART" = 1 ]; then python -c "import os; from huggingface_hub import hf_hub_download as d; d('tencent/Hunyuan3D-Part', 'model/model.safetensors', revision=os.environ['HY3DPART_REVISION'], local_dir=os.environ['HY3DPART_WEIGHTS'])"; fi
RUN if [ "$BAKE_XPART" = 1 ]; then python -c "import os; from huggingface_hub import hf_hub_download as d; d('tencent/Hunyuan3D-Part', 'conditioner/conditioner.safetensors', revision=os.environ['HY3DPART_REVISION'], local_dir=os.environ['HY3DPART_WEIGHTS'])"; fi
RUN if [ "$BAKE_XPART" = 1 ]; then python -c "import os; from huggingface_hub import hf_hub_download as d; d('tencent/Hunyuan3D-Part', 'shapevae/shapevae.safetensors', revision=os.environ['HY3DPART_REVISION'], local_dir=os.environ['HY3DPART_WEIGHTS'])"; fi

COPY --from=check /app/handler.py /app/parts.py /app/
ENV HF_HUB_OFFLINE=1
WORKDIR /app
CMD ["python", "-u", "handler.py"]
