#!/usr/bin/env bash
# Creates the ggk TRELLIS.2 serverless endpoint on RunPod (REST API v2): the
# test worker in ggk_worker/ (scripts/ggk_client.py talks to it).
#
# RTX 4090 first (ADA_24), A100 80 GB (AMPERE_80) as a fallback, as the
# official TRELLIS endpoint. Any datacentre: the TRELLIS.2 weights are MIT and
# BiRefNet is MIT, and there's no network volume (the image carries its
# ~6.2 GB of weights), so nothing ties it to EU-RO-1.
#
# Scales to zero: no workers run, and nothing is billed, until a job arrives;
# a worker stays 60 s after its last job. One worker at most: the account's
# cap is 5 workers over every endpoint, and this is a test.
#
# FlashBoot off (the plan allows it on 3 endpoints, and the others have it).
# Nothing it needs is gated, so no HF token and no RunPod secret.
# initTimeout is 30 minutes for the first pull of the image; jobs time out
# after 30 minutes (the worker itself stops the engine after 25).
#
# When the test is over, set max workers to 0:
#   curl -sS -X PATCH https://api.runpod.io/v2/serverless/$GGK_ENDPOINT_ID \
#     -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
#     -d '{"workers": {"min": 0, "max": 0, "idleTimeout": 60, "initTimeout": 1800}}'
set -euo pipefail
: "${RUNPOD_API_KEY:?set RUNPOD_API_KEY in .env}"
: "${GGK_IMAGE:?set GGK_IMAGE, e.g. ghcr.io/johnhkchen/ggk-worker:<commit>}"

body=$(cat <<JSON
{
  "name": "ggk-trellis",
  "type": "QUEUE",
  "image": "${GGK_IMAGE}",
  "gpu": { "pools": ["ADA_24", "AMPERE_80"], "count": 1, "minCudaVersion": "12.4" },
  "workers": { "min": 0, "max": ${GGK_MAX_WORKERS:-1}, "idleTimeout": 60, "initTimeout": 1800 },
  "scaling": { "type": "QUEUE_DELAY", "queueDelay": 4 },
  "flashboot": "${GGK_FLASHBOOT:-OFF}",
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
echo "Put the endpoint's id in .env as GGK_ENDPOINT_ID."
