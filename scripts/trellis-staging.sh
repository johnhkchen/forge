#!/usr/bin/env bash
# A second TRELLIS.2 endpoint to try a worker image on before the live one gets it.
#
#   scripts/trellis-staging.sh create TAG    # make it, running ghcr.io/<owner>/trellis2-worker:TAG; prints its id
#   scripts/trellis-staging.sh image ID TAG  # point it at another tag
#   scripts/trellis-staging.sh show ID       # its settings and whether a worker is up
#   scripts/trellis-staging.sh delete ID     # remove it when the trial is over
#
# The same cards, the same datacentre and the same network volume as the live endpoint (so the weights are
# already there), one worker at most, scaling to zero, FlashBoot off (the account's FlashBoot places are taken).
# It also sets TRELLIS_DEV=1: on this endpoint, and only this one, a job may carry new source for the worker's
# own modules (worker/handler.py), to try a change without waiting for an image.
#
# The account has a cap on workers across all endpoints. If it is full, lower another endpoint's max first and
# put it back after `delete`.
set -euo pipefail
: "${RUNPOD_API_KEY:?set RUNPOD_API_KEY in .env}"
api="https://api.runpod.io/v2/serverless"
show='
import json, sys
d = json.load(sys.stdin)
if not d.get("id"):
    sys.exit("RunPod said: " + json.dumps(d)[:600])
print("id      ", d.get("id"))
print("name    ", d.get("name"))
print("image   ", d.get("image"))
print("workers ", d.get("workers"))
print("cards   ", (d.get("gpu") or {}).get("pools"), "in", d.get("dataCenterIds"))
print("env     ", sorted((d.get("env") or {}).keys()))'

case "${1:-}" in
  create)
    tag="${2:?which tag?}"
    : "${RUNPOD_VOLUME_ID:?set RUNPOD_VOLUME_ID in .env}"
    : "${TRELLIS_IMAGE:?set TRELLIS_IMAGE in .env}"
    body=$(cat <<JSON
{
  "name": "trellis2-staging",
  "type": "QUEUE",
  "image": "${TRELLIS_IMAGE%:*}:${tag}",
  "gpu": { "pools": ["ADA_24", "AMPERE_80"], "count": 1, "minCudaVersion": "12.4" },
  "workers": { "min": 0, "max": 1, "idleTimeout": 120, "initTimeout": 1800 },
  "scaling": { "type": "QUEUE_DELAY", "queueDelay": 4 },
  "dataCenterIds": ["EU-RO-1"],
  "mounts": { "network": [{ "volumeId": "${RUNPOD_VOLUME_ID}" }] },
  "flashboot": "OFF",
  "timeout": 1800000,
  "disk": 30,
  "env": { "HF_HOME": "/runpod-volume/hf_cache", "HF_TOKEN": "{{ RUNPOD_SECRET_hf_token }}", "TRELLIS_DEV": "1" }
}
JSON
)
    curl -sS -X POST "$api" -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" -d "$body" | python3 -c "$show"
    ;;
  image)
    id="${2:?which endpoint id?}"; tag="${3:?which tag?}"
    : "${TRELLIS_IMAGE:?set TRELLIS_IMAGE in .env}"
    curl -sS -X PATCH "$api/$id" -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
      -d "{\"image\": \"${TRELLIS_IMAGE%:*}:${tag}\"}" | python3 -c "$show"
    ;;
  show)
    id="${2:?which endpoint id?}"
    curl -sS "$api/$id" -H "Authorization: Bearer $RUNPOD_API_KEY" | python3 -c "$show"
    curl -sS "https://api.runpod.ai/v2/$id/health" -H "Authorization: Bearer $RUNPOD_API_KEY"; echo
    ;;
  delete)
    id="${2:?which endpoint id?}"
    [ "$id" != "${TRELLIS_ENDPOINT_ID:-}" ] || { echo "that is the live endpoint; not deleting it" >&2; exit 1; }
    curl -sS -X DELETE "$api/$id" -H "Authorization: Bearer $RUNPOD_API_KEY" -w "\nHTTP %{http_code}\n"
    ;;
  *)
    sed -n 2,16p "$0"; exit 2
    ;;
esac
