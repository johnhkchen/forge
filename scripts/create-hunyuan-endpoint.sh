#!/usr/bin/env bash
# Creates the Hunyuan3D-Part serverless endpoint on RunPod (REST API v2):
# P3-SAM part segmentation and X-Part part generation, for the parts research
# line (scripts/hunyuan_client.py talks to it).
#
# US only, on purpose. Tencent's Hunyuan licence excludes the EU, the UK and
# South Korea, so this endpoint must not run in EU-RO-1 or touch the network
# volume there. It has no volume at all: the image carries its weights
# (about 10 GB), so the first worker on a machine waits for the image pull.
#
# The datacentres are the US ones that offered the 24 GB Ada pool (RTX 4090)
# to serverless when this was written (RunPod's catalog, 2026-12-07):
# US-IL-1 (medium stock), US-CA-2, US-NC-1, US-TX-3 (low). Check again with
#   curl -sS "https://api.runpod.io/v2/catalog/gpus/NVIDIA%20GeForce%20RTX%204090?include=AVAILABILITY&product=SERVERLESS" \
#     -H "Authorization: Bearer $RUNPOD_API_KEY"
#
# Scales to zero: no workers run, and nothing is billed, until a job arrives;
# a worker stays 60 s after its last job. Two at most (HUNYUAN_MAX_WORKERS).
#
# RunPod caps the sum of every endpoint's max workers (5 on this account,
# Dec 2026: TRELLIS 3, MotionBricks 1, GEM-X 1). If the create is refused for
# that, create it with HUNYUAN_MAX_WORKERS=0 and raise it later:
#   curl -sS -X PATCH https://api.runpod.io/v2/serverless/$HUNYUAN_ENDPOINT_ID \
#     -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
#     -d '{"workers": {"max": 2}}'
#
# FlashBoot is off: the plan allows it on 3 endpoints and the other three
# have it. Without it a worker that has the image cached still loads P3-SAM
# afresh on each start (about half a minute).
#
# Nothing it needs is gated, so no HF token and no RunPod secret.
# initTimeout is 30 minutes for the first pull of a ~15 GB image; jobs time
# out after 30 minutes (X-Part on many parts is the slow case).
set -euo pipefail
: "${RUNPOD_API_KEY:?set RUNPOD_API_KEY in .env}"
: "${HUNYUAN_IMAGE:?set HUNYUAN_IMAGE, e.g. ghcr.io/johnhkchen/hunyuan-worker:<commit>}"

body=$(cat <<JSON
{
  "name": "hunyuan3d-part",
  "type": "QUEUE",
  "image": "${HUNYUAN_IMAGE}",
  "gpu": { "pools": ["ADA_24"], "count": 1, "minCudaVersion": "12.4" },
  "workers": { "min": 0, "max": ${HUNYUAN_MAX_WORKERS:-2}, "idleTimeout": 60, "initTimeout": 1800 },
  "scaling": { "type": "QUEUE_DELAY", "queueDelay": 4 },
  "dataCenterIds": ["US-IL-1", "US-CA-2", "US-NC-1", "US-TX-3"],
  "flashboot": "${HUNYUAN_FLASHBOOT:-OFF}",
  "timeout": 1800000,
  "disk": 20
}
JSON
)

curl -sS -X POST https://api.runpod.io/v2/serverless \
  -H "Authorization: Bearer ${RUNPOD_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "${body}"
echo
echo "Put the endpoint's id in .env as HUNYUAN_ENDPOINT_ID."
