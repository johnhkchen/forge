# syntax=docker/dockerfile:1.7
#
# TRELLIS.2 through ggk (a friend's GGUF engine, PyPI `ggk`, github.com/gguf-io/gk)
# as a RunPod Serverless worker: a test beside the official TRELLIS worker
# (worker/), not a replacement. See handler.py for the job format.
#
# Weights, baked in, public, no token (checked 2026-12-07):
#   gguf-org/trellis2-4b-gguf  trellis2-4b-nvfp4.gguf  5.77 GB  MIT
#     the whole TRELLIS.2-4B pipeline in one file: DINOv3 image encoder, the
#     three flow transformers and the three decoders
#   gguf-org/idol-gguf         birefnet-f16.gguf       0.44 GB  Apache-2.0 repo, BiRefNet is MIT
#     the background remover the TRELLIS GGUF's card points to; the official
#     worker also cuts pictures out with BiRefNet. ggk finds a birefnet* file
#     next to the model on its own.
# No network volume: the endpoint can run in any datacentre.
#
# ggk 1.2.9 is only an sdist on PyPI for Linux, so it is compiled here with
# its CUDA backend (GGK_CUDA=1), for the two cards the endpoint may get:
# sm_89 (RTX 4090, ADA_24) and sm_80 (A100, AMPERE_80). The engine embeds PTX
# for the newest of them. CMAKE_CUDA_ARCHITECTURES is set too, because the
# quantizer library otherwise asks for sm_100/sm_120, which CUDA 12.4's nvcc
# can't build. gk builds for the building CPU by default (-march=native); the
# GitHub runner's CPU has instructions RunPod's hosts lack (the first image
# died with SIGILL before printing a line), so GK_NATIVE is off and the C/C++
# code targets x86-64-v3 (AVX2, FMA, F16C: any server CPU since about 2015).
# Only C and C++ get the flag: nvcc doesn't take -march. Apple's build needed -Dvtbl2q_u8=vqtbl2_u8; that code is
# arm64-only, so x86-64 Linux doesn't.
#
# Stages: `build` (CUDA devel image, compiles the engine), `weights` (the two
# files, sha256-checked), and the final runtime image: CUDA runtime + Python +
# runpod + the engine binary + the weights + handler.py last, so a change to
# the handler reuses every other layer.

ARG CUDA_VERSION=12.4.1

FROM nvidia/cuda:${CUDA_VERSION}-devel-ubuntu22.04 AS build

ARG GGK_VERSION=1.2.9
ARG GGK_SDIST_SHA256=f616f6f0b507686077f20d4af6fbedf911d080d311576fc08f404ec02d3a8be2
ARG CUDA_ARCHS="80;89"

ENV DEBIAN_FRONTEND=noninteractive PIP_NO_CACHE_DIR=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pip python3-venv git curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/build && /opt/build/bin/pip install --upgrade pip \
 && /opt/build/bin/pip install "scikit-build-core[pyproject]>=0.9.2" "cmake>=3.28" ninja build

# The sdist, pinned by hash, then a wheel with the CUDA backend. No build
# isolation: the tools above are the ones used.
RUN mkdir -p /src && cd /src \
 && curl -fsSL -o ggk-${GGK_VERSION}.tar.gz \
      https://files.pythonhosted.org/packages/source/g/ggk/ggk-${GGK_VERSION}.tar.gz \
 && echo "${GGK_SDIST_SHA256}  ggk-${GGK_VERSION}.tar.gz" | sha256sum -c - \
 && tar xzf ggk-${GGK_VERSION}.tar.gz

ENV GGK_CUDA=1 CMAKE_BUILD_PARALLEL_LEVEL=4 PATH=/opt/build/bin:$PATH
RUN cd /src/ggk-${GGK_VERSION} \
 && CMAKE_ARGS="-DGK_CUDA_ARCHITECTURES=${CUDA_ARCHS} -DCMAKE_CUDA_ARCHITECTURES=${CUDA_ARCHS} -DGK_NATIVE=OFF -DCMAKE_C_FLAGS=-march=x86-64-v3 -DCMAKE_CXX_FLAGS=-march=x86-64-v3" \
    /opt/build/bin/python -m build --wheel --no-isolation --outdir /wheels . \
 && ls -la /wheels

# Only the diffusion engine is used. Unpack it and show what it links to.
# (--help can't reach a GPU here; it only shows the binary starts.)
RUN mkdir -p /opt/ggk && cd /opt/ggk \
 && python3 -m zipfile -e /wheels/*.whl . \
 && chmod +x ggk/diffuser/bin/diffusion \
 && ldd ggk/diffuser/bin/diffusion \
 && (./ggk/diffuser/bin/diffusion --help 2>&1 | head -n 20; true)


FROM alpine:3.20 AS weights
ARG TRELLIS_REVISION=2ff43e3daa248cedc31dd42fc282c267bb5cba1d
ARG BIREFNET_REVISION=b2eb59b417949a6ff49ea0f8655cd056c30d6bc9
RUN apk add --no-cache curl coreutils
RUN mkdir -p /models \
 && curl -fsSL --retry 5 -o /models/trellis2-4b-nvfp4.gguf \
      https://huggingface.co/gguf-org/trellis2-4b-gguf/resolve/${TRELLIS_REVISION}/trellis2-4b-nvfp4.gguf \
 && echo "a0820cca818d3f6ea691f0a19f499e16541b7724e7174d337409a72c2aeb6f61  /models/trellis2-4b-nvfp4.gguf" | sha256sum -c -
RUN curl -fsSL --retry 5 -o /models/birefnet-f16.gguf \
      https://huggingface.co/gguf-org/idol-gguf/resolve/${BIREFNET_REVISION}/birefnet-f16.gguf \
 && echo "21030fdc413a5fdb80b0ebc781d84e40f4e3daa8866da4df79e440be1c2141db  /models/birefnet-f16.gguf" | sha256sum -c -


FROM nvidia/cuda:${CUDA_VERSION}-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pip ca-certificates libgomp1 \
 && rm -rf /var/lib/apt/lists/* \
 && pip3 install "runpod>=1.7" "nvidia-ml-py>=12.535"

# Each weight file is its own layer (the 5.8 GB one first, it never changes).
COPY --from=weights /models/trellis2-4b-nvfp4.gguf /models/trellis2-4b-nvfp4.gguf
COPY --from=weights /models/birefnet-f16.gguf /models/birefnet-f16.gguf
COPY --from=build /opt/ggk/ggk/diffuser/bin/diffusion /opt/ggk/bin/diffusion

ENV GGK_BIN=/opt/ggk/bin/diffusion \
    GGK_MODEL=/models/trellis2-4b-nvfp4.gguf \
    GGK_VERSION=1.2.9

COPY handler.py /app/handler.py
WORKDIR /app
CMD ["python3", "-u", "/app/handler.py"]
