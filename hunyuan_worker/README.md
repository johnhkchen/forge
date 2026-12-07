# Hunyuan3D-Part worker

Tencent's [Hunyuan3D-Part](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part) on
RunPod Serverless, for the parts research line:

- **P3-SAM** (`task: "segment"`): native 3D part segmentation. A mesh goes in;
  every face comes back with a part id, and every part with its boxes and a
  coloured node in a GLB.
- **X-Part** (`task: "parts"`): from the mesh and one box per part, generates
  each part whole (including what was hidden inside the object). Without
  boxes, P3-SAM runs first and its boxes are used.

Hunyuan3D 2.1 / 2mv (image to model) are not in this image.

## Licence: US only

Tencent's Hunyuan licence excludes the **EU, the UK and South Korea**. So this
endpoint is pinned to US datacentres and has **no network volume** (ours is in
EU-RO-1). Every weight is baked into the image at a pinned revision:

| what | from | size |
|---|---|---|
| P3-SAM | `tencent/Hunyuan3D-Part` `p3sam/` | 0.45 GB |
| Sonata (P3-SAM's backbone) | `facebook/sonata` `sonata.pth` | 0.43 GB |
| X-Part DiT | `model/` | 6.6 GB |
| X-Part conditioner | `conditioner/` | 1.8 GB |
| X-Part shape VAE | `shapevae/` | 0.66 GB |

Nothing is gated, so the endpoint has no HF token. Keep it out of EU
datacentres, and don't point EU endpoints at this image.

## Pieces

- `Dockerfile`: PyTorch 2.6 / CUDA 12.4 / Python 3.11, prebuilt wheels only
  (flash-attn, spconv, torch-scatter, torch-cluster). A `check` stage imports
  everything and loads P3-SAM on the CPU, so a broken build fails on GitHub
  and not on a paid GPU.
- `handler.py`: the RunPod handler. P3-SAM is on the GPU from boot; X-Part
  loads on the first `parts` job.
- `parts.py`: mesh helpers with no model (loading, decimation, label
  transfer, boxes, GLB writing). Runs on a laptop.
- `../.github/workflows/hunyuan-worker.yml`: builds
  `ghcr.io/johnhkchen/hunyuan-worker:<commit>` on pushes to the
  `hunyuan-worker` branch.
- `../scripts/create-hunyuan-endpoint.sh`: creates the endpoint.
- `../scripts/hunyuan_client.py`: the client (below).

## The endpoint

- id `fx0knhs5z5y3wr` (`HUNYUAN_ENDPOINT_ID` in the main checkout's `.env`)
- image `ghcr.io/johnhkchen/hunyuan-worker:<commit>`, built from this branch;
  the endpoint runs the tag it was last PATCHed to (`"image"` in the
  endpoint's JSON). Public, 11.9 GB compressed in 17 layers; the largest,
  X-Part's DiT, 5.2 GB.
- RTX 4090 pool (`ADA_24`) in US-IL-1, US-CA-2, US-NC-1, US-TX-3; no volume,
  no secrets; FlashBoot off (the plan allows it on 3 endpoints, all taken)
- max 1 worker, min 0. RunPod caps the sum of all endpoints' max workers at
  5 on this account; it was created at 0 and opened to 1 when TRELLIS went
  from 3 to 2. To change it:

  ```sh
  curl -sS -X PATCH https://api.runpod.io/v2/serverless/fx0knhs5z5y3wr \
    -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
    -d '{"workers": {"max": 1}}'
  ```

## What it costs and how long it takes (2026-12-07, RTX 4090)

| | time | billed |
|---|---|---|
| cold start (image pull + boot) | 98–186 s in queue | not per job, but the worker is up |
| P3-SAM on a full TRELLIS mesh (280–296k faces) | 17–24 s model, 25–28 s job | about $0.01 |
| X-Part, first job on a worker (loads 32 s) | tram, 28 boxes: 209 s sampling | 256 s, about $0.10 |

No decimation is needed: P3-SAM labels every face of a ~300k-face mesh.
Peak memory is about 22 GB for both (P3-SAM halves its prompt batch to 8 on
its own; X-Part's DiT is held in bf16, as shipped, because float32 does not
fit beside the rest). Results and renders: `evidence/hunyuan/index.html`.

## Using it

```sh
export RUNPOD_API_KEY=... HUNYUAN_ENDPOINT_ID=...   # or --env path/to/.env
uv run --with trimesh --with numpy scripts/hunyuan_client.py segment mesh.glb --out out/seg
uv run --with trimesh --with numpy scripts/hunyuan_client.py parts mesh.glb --out out/parts --boxes out/seg/boxes.json
```

`segment` writes `face_parts.npy` (part id per face of *your* file, -1 = none),
`parts.glb` (one coloured node per part, `part_00` largest), `boxes.json` and
`segment.json` (per part: faces, share of area, colour, `aabb`, `obb`).
`parts` writes `xpart.glb` (one node per generated part, `part_NN` for box NN),
`parts/part_NN.glb`, and `xpart.json`.

Face order is the contract: the client and worker both read the GLB with
trimesh (`force="mesh", process=False`) and only merge vertices, which never
reorders faces. Coordinates are the GLB's own (Y up); Blender's importer
shows (x, y, z) as (x, -z, y).

The client uploads geometry only, zlib-compressed: a raw TRELLIS mesh
(~285k faces) is about 3.4 MB of job, under RunPod's 10 MB.

## Job format

See the docstring at the top of `handler.py`. Output is streamed like the
TRELLIS worker's: `info` items, then each file as base64 `chunk`s and a `file`
item with its sha256, then one `done` item with the summary.
