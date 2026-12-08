#!/usr/bin/env bash
# Which worker image the live TRELLIS.2 endpoint runs, and how to change it or put it back.
#
#   scripts/trellis-endpoint-image.sh show            # the image, its version number and the worker settings
#   scripts/trellis-endpoint-image.sh set TAG         # run ghcr.io/<owner>/trellis2-worker:TAG from now on
#   scripts/trellis-endpoint-image.sh rollback        # go back to the image it ran before the last `set`
#
# The endpoint is pinned to a commit tag, never to :latest, so a build cannot change it: only this does. `set`
# writes the tag it left in scripts/trellis-endpoint-images.json (kept with the code), and `rollback` reads it
# from there, so going back is one call that needs nothing remembered. A worker that is already up keeps its
# old image until it goes idle; new workers start on the new one.
#
# Try a new image on the test endpoint first (scripts/trellis-staging.sh), then `set` it here.
set -euo pipefail
: "${RUNPOD_API_KEY:?set RUNPOD_API_KEY in .env}"
: "${TRELLIS_ENDPOINT_ID:?set TRELLIS_ENDPOINT_ID in .env}"
here="$(cd "$(dirname "$0")" && pwd)"
record="$here/trellis-endpoint-images.json"
api="https://api.runpod.io/v2/serverless/$TRELLIS_ENDPOINT_ID"

current() {
  curl -sS "$api" -H "Authorization: Bearer $RUNPOD_API_KEY" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(d.get('image', ''))"
}

point_at() {
  curl -sS -X PATCH "$api" -H "Authorization: Bearer $RUNPOD_API_KEY" -H "Content-Type: application/json" \
    -d "{\"image\": \"$1\"}" | python3 -c "
import json, sys
d = json.load(sys.stdin)
if not d.get('image'):
    sys.exit('the endpoint did not take the change: ' + json.dumps(d)[:400])
print('now', d['image'], '(version', str(d.get('version')) + ')')"
}

case "${1:-show}" in
  show)
    curl -sS "$api" -H "Authorization: Bearer $RUNPOD_API_KEY" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('image   ', d.get('image'))
print('version ', d.get('version'))
print('workers ', d.get('workers'))
print('cards   ', (d.get('gpu') or {}).get('pools'), 'in', d.get('dataCenterIds'))"
    [ -f "$record" ] && python3 -c "
import json, sys
r = json.load(open(sys.argv[1]))
print('before  ', r.get('before'), '(what rollback goes back to)')" "$record"
    ;;
  set)
    tag="${2:?which tag? the commit the worker image was built from}"
    before="$(current)"
    [ -n "$before" ] || { echo "could not read the endpoint's present image; nothing changed" >&2; exit 1; }
    image="${before%:*}:$tag"
    [ "$image" != "$before" ] || { echo "already on $image"; exit 0; }
    point_at "$image"
    python3 - "$record" "$image" "$before" <<'PY'
import json, sys, time
path, live, before = sys.argv[1:]
json.dump({"live": live, "before": before, "changed": time.strftime("%Y-%m-%dT%H:%M:%S")}, open(path, "w"), indent=2)
open(path, "a").write("\n")
PY
    echo "to go back: scripts/trellis-endpoint-image.sh rollback   (to $before)"
    ;;
  rollback)
    [ -f "$record" ] || { echo "no record of an earlier image ($record); nothing changed" >&2; exit 1; }
    before="$(python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['before'])" "$record")"
    live="$(current)"
    [ "$before" != "$live" ] || { echo "already on $before"; exit 0; }
    point_at "$before"
    python3 - "$record" "$before" "$live" <<'PY'
import json, sys, time
path, live, before = sys.argv[1:]
json.dump({"live": live, "before": before, "changed": time.strftime("%Y-%m-%dT%H:%M:%S"), "rolled_back": True}, open(path, "w"), indent=2)
open(path, "a").write("\n")
PY
    ;;
  *)
    sed -n 2,12p "$0"; exit 2
    ;;
esac
