"""Forge's content store client: the S3 store on the NUC (Garage), from plain Python (no boto3, no aws cli).

    python3 scripts/store/forge_store.py check                       # the three checks the NUC asked for
    python3 scripts/store/forge_store.py put FILE [--bucket forge-sources]   # stored under its content hash; never overwrites
    python3 scripts/store/forge_store.py get BUCKET KEY OUT
    python3 scripts/store/forge_store.py ls BUCKET [PREFIX]
    python3 scripts/store/forge_store.py selftest                    # the signing, against AWS's published example

Settings come from the environment, or from this checkout's .env (gitignored), read into this process only:
    FORGE_S3_ENDPOINT   http://nuc:3900          FORGE_S3_REGION   garage
    FORGE_S3_ACCESS_KEY_ID / FORGE_S3_SECRET_ACCESS_KEY            the forge-laptop key (read and write)
    FORGE_S3_RO_ACCESS_KEY_ID / FORGE_S3_RO_SECRET_ACCESS_KEY      the forge-readonly key (optional)
Secrets are never printed. Requests are signed with AWS Signature Version 4, path-style (http://nuc:3900/bucket/key).

The buckets (the NUC's REPORT.md): forge-sources (write-once sources, mirrored nightly add-only to B2), forge-derived
(a cache that can be remade), forge-scratch (temporary, expires after 30 days), health (the NUC's status.json).
"""
import datetime
import hashlib
import hmac
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


MAIN = os.environ.get("FORGE_MAIN", "/Users/johnchen/swe/ai/experiments/3d/runpod_trellis2_blender_claude")


def settings():
    """This checkout's .env, else the main checkout's (a worktree has no .env of its own), then the environment."""
    env = {}
    path = os.path.join(REPO, ".env")
    if not os.path.exists(path) or "FORGE_S3_ACCESS_KEY_ID" not in open(path, encoding="utf-8").read():
        path = os.path.join(MAIN, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip().replace("\r", "")
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip().removeprefix("export ").strip()] = v.strip().strip("'\"")
    env.update({k: v for k, v in os.environ.items() if k.startswith("FORGE_S3_")})
    return {
        "endpoint": env.get("FORGE_S3_ENDPOINT", "http://nuc:3900").rstrip("/"),
        "region": env.get("FORGE_S3_REGION", "garage"),
        "rw": (env.get("FORGE_S3_ACCESS_KEY_ID"), env.get("FORGE_S3_SECRET_ACCESS_KEY")),
        "ro": (env.get("FORGE_S3_RO_ACCESS_KEY_ID"), env.get("FORGE_S3_RO_SECRET_ACCESS_KEY")),
    }


# ---- AWS Signature Version 4 ----
def _hmac(key, text):
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def sign(method, host, path, query, headers, payload_hash, key_id, secret, region, when):
    """The Authorization header for a request (headers: lower-case names, including host, x-amz-date and
    x-amz-content-sha256)."""
    day = when.strftime("%Y%m%d")
    canonical_query = "&".join(f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(v, safe='-_.~')}" for k, v in sorted(query.items()))
    names = sorted(headers)
    canonical = "\n".join([method, urllib.parse.quote(path, safe="/-_.~"), canonical_query,
                           "".join(f"{n}:{' '.join(str(headers[n]).split())}\n" for n in names), ";".join(names), payload_hash])
    scope = f"{day}/{region}/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", headers["x-amz-date"], scope, hashlib.sha256(canonical.encode()).hexdigest()])
    k = _hmac(_hmac(_hmac(_hmac(("AWS4" + secret).encode(), day), region), "s3"), "aws4_request")
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    return f"AWS4-HMAC-SHA256 Credential={key_id}/{scope}, SignedHeaders={';'.join(names)}, Signature={signature}"


def request(cfg, method, bucket, key="", body=b"", query=None, which="rw", extra=None):
    key_id, secret = cfg[which]
    if not key_id or not secret:
        raise SystemExit(f"no {'forge-laptop' if which == 'rw' else 'forge-readonly'} key in .env (FORGE_S3_{'' if which == 'rw' else 'RO_'}ACCESS_KEY_ID / ..._SECRET_ACCESS_KEY)")
    url = urllib.parse.urlsplit(cfg["endpoint"])
    path = "/" + bucket + ("/" + key if key else "")
    query = query or {}
    when = datetime.datetime.now(datetime.timezone.utc)
    payload_hash = hashlib.sha256(body).hexdigest()
    headers = {"host": url.netloc, "x-amz-date": when.strftime("%Y%m%dT%H%M%SZ"), "x-amz-content-sha256": payload_hash, **(extra or {})}
    headers["authorization"] = sign(method, url.netloc, path, query, {k: v for k, v in headers.items()}, payload_hash, key_id, secret, cfg["region"], when)
    full = f"{cfg['endpoint']}{urllib.parse.quote(path, safe='/-_.~')}" + ("?" + urllib.parse.urlencode(sorted(query.items()), quote_via=urllib.parse.quote) if query else "")
    req = urllib.request.Request(full, data=body if method in ("PUT", "POST") else None, method=method,
                                 headers={k: v for k, v in headers.items() if k != "host"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def code_of(body):
    try:
        return ET.fromstring(body).findtext("Code") or ""
    except ET.ParseError:
        return ""


# ---- commands ----
def content_key(data, name):
    digest = hashlib.sha256(data).hexdigest()
    ext = os.path.splitext(name)[1].lower()
    return f"sha256/{digest[:2]}/{digest}{ext}", digest


def put(cfg, file, bucket="forge-sources"):
    data = open(file, "rb").read()
    key, digest = content_key(data, file)
    status, _, _ = request(cfg, "HEAD", bucket, key)
    if status == 200:
        print(f"HAVE {bucket}/{key} (already stored; sources are never overwritten)")
        return key
    status, _, body = request(cfg, "PUT", bucket, key, data, extra={"x-amz-meta-sha256": digest, "x-amz-meta-name": os.path.basename(file)})
    if status != 200:
        raise SystemExit(f"put refused: HTTP {status} {code_of(body)}")
    print(f"PUT {bucket}/{key} ({len(data):,} bytes)")
    return key


def get(cfg, bucket, key, out):
    status, _, body = request(cfg, "GET", bucket, key)
    if status != 200:
        raise SystemExit(f"get failed: HTTP {status} {code_of(body)}")
    open(out, "wb").write(body)
    print(f"GET {bucket}/{key} -> {out} ({len(body):,} bytes)")


def ls(cfg, bucket, prefix=""):
    status, _, body = request(cfg, "GET", bucket, query={"list-type": "2", "prefix": prefix}, which="rw" if cfg["rw"][0] else "ro")
    if status != 200:
        raise SystemExit(f"list failed: HTTP {status} {code_of(body)}")
    ns = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
    for c in ET.fromstring(body).findall("s:Contents", ns):
        print(f"{int(c.findtext('s:Size', namespaces=ns)):>12,}  {c.findtext('s:LastModified', namespaces=ns)}  {c.findtext('s:Key', namespaces=ns)}")


def check(cfg):
    """1. read health/status.json; 2. a put and a get with forge-laptop (in forge-scratch, so no test object is ever
    mirrored to B2), then delete it; 3. a refused put with forge-readonly, if that key is here."""
    results = []
    which = "ro" if cfg["ro"][0] else "rw"
    status, _, body = request(cfg, "GET", "health", "status.json", which=which)
    if status == 200:
        st = json.loads(body)
        brief = {k: st.get(k) for k in ("time", "generated_at", "store_version", "version", "container_up", "disk", "expiry_test") if k in st}
        results.append(("health/status.json readable with " + ("forge-readonly" if which == "ro" else "forge-laptop"), True, json.dumps(brief)[:300]))
    else:
        results.append(("health/status.json readable", False, f"HTTP {status} {code_of(body)}"))
    data = os.urandom(1 << 20)
    key = f"forge-check/{hashlib.sha256(data).hexdigest()}.bin"
    s1, _, b1 = request(cfg, "PUT", "forge-scratch", key, data)
    s2, _, b2 = request(cfg, "GET", "forge-scratch", key)
    same = s2 == 200 and hashlib.sha256(b2).digest() == hashlib.sha256(data).digest()
    s3, _, _ = request(cfg, "DELETE", "forge-scratch", key)
    results.append(("put and get 1 MB with forge-laptop (forge-scratch), sha256 matches, then deleted", s1 == 200 and same and s3 in (200, 204),
                    f"put {s1} {code_of(b1)}, get {s2}, match {same}, delete {s3}"))
    if cfg["ro"][0]:
        s4, _, b4 = request(cfg, "PUT", "forge-scratch", "forge-check/should-not-exist.txt", b"no", which="ro")
        results.append(("put refused with forge-readonly", s4 == 403, f"HTTP {s4} {code_of(b4)}"))
    else:
        results.append(("put refused with forge-readonly", None, "skipped: no forge-readonly key in .env"))
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'SKIP' if ok is None else 'FAIL'}  {name}: {detail}")
    return all(ok is not False for _, ok, _ in results)


def selftest():
    """AWS's published Signature Version 4 example (S3 docs, 'GET Object'): the signature must match theirs exactly."""
    when = datetime.datetime(2013, 5, 24, tzinfo=datetime.timezone.utc)
    empty = hashlib.sha256(b"").hexdigest()
    headers = {"host": "examplebucket.s3.amazonaws.com", "range": "bytes=0-9", "x-amz-content-sha256": empty, "x-amz-date": "20130524T000000Z"}
    got = sign("GET", headers["host"], "/test.txt", {}, headers, empty, "AKIAIOSFODNN7EXAMPLE", "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "us-east-1", when)
    want = "f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"
    ok = got.endswith("Signature=" + want)
    print(("PASS" if ok else "FAIL") + "  signing matches AWS's published example")
    return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
    elif a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    elif a[0] == "check":
        sys.exit(0 if check(settings()) else 1)
    elif a[0] == "put":
        put(settings(), a[1], a[a.index("--bucket") + 1] if "--bucket" in a else "forge-sources")
    elif a[0] == "get":
        get(settings(), a[1], a[2], a[3])
    elif a[0] == "ls":
        ls(settings(), a[1], a[2] if len(a) > 2 else "")
    else:
        raise SystemExit(__doc__)
