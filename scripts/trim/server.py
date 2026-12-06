"""The trim page: someone uploads a GLB, it is cleaned the way the dollhouse pieces are (scripts/cottage/clean.py, a
background Blender, free), and they get back the light GLB, a before-and-after picture and the numbers.

    python3 scripts/trim/server.py [--port 8090] [--key KEY] [--max-mb 200]
    just trim-page            # the same, plus a Cloudflare quick tunnel so someone elsewhere can reach it

It listens on this Mac only (127.0.0.1); the tunnel is what reaches it from outside. Every address is under
/k/<key>/, a long random key made at start (or --key), so the tunnel's address alone gets nothing but 404s.
One Blender runs at a time; jobs wait their turn. Nothing a visitor sends reaches a command line except numbers
checked against fixed ranges. Uploads and results are kept in trim-jobs/ (gitignored).
"""
import argparse
import json
import os
import re
import secrets
import shutil
import struct
import subprocess
import threading
import time
import queue
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CLEAN = os.path.join(REPO, "scripts", "cottage", "clean.py")
RENDER = os.path.join(HERE, "render.py")
POINTS = os.path.join(HERE, "points.py")
BLENDER = os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender")

# what a visitor may set, and the ranges each is held to
LIMITS = {"tris": (200, 40000), "tex": (32, 1024), "colours": (2, 64), "voxels": (40, 400)}
SHAPES = ("smooth", "quad", "lumps")
LOOKS = ("painted", "flat")
TEXES = (32, 64, 128, 256, 512, 1024)
MAX_RUNS_PER_JOB = 12
MAX_DISK = 4e9            # all jobs together
RUN_TIMEOUT = 20 * 60     # seconds, one clean plus its pictures

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8090)
ap.add_argument("--key", default="")
ap.add_argument("--max-mb", type=float, default=200)
ap.add_argument("--jobs", default=os.path.join(REPO, "trim-jobs"))
opts = ap.parse_args()
KEY = opts.key or secrets.token_urlsafe(18)
JOBS = os.path.abspath(opts.jobs)
os.makedirs(JOBS, exist_ok=True)
PAGE = open(os.path.join(HERE, "page.html"), encoding="utf-8").read()

work = queue.Queue()
lock = threading.Lock()
state = {}   # job id -> {"name", "original": stats, "runs": {run id: {...}}}


def glb_stats(path):
    """Triangles, vertices, pictures and bytes, read straight from the file (no Blender)."""
    with open(path, "rb") as f:
        head = f.read(20)
        magic, version, total, n, kind = struct.unpack("<4sIII4s", head)
        doc = json.loads(f.read(n))
    tris = verts = points = 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) == 0:
                points += doc["accessors"][prim["attributes"]["POSITION"]]["count"]
            if prim.get("mode", 4) != 4:
                continue
            pos = doc["accessors"][prim["attributes"]["POSITION"]]["count"]
            verts += pos
            tris += (doc["accessors"][prim["indices"]]["count"] if "indices" in prim else pos) // 3
    images = [doc["bufferViews"][im["bufferView"]]["byteLength"] for im in doc.get("images", []) if "bufferView" in im]
    return {"bytes": os.path.getsize(path), "triangles": tris, "vertices": verts, "meshes": len(doc.get("meshes", [])),
            "materials": len(doc.get("materials", [])), "images": len(images), "image_bytes": sum(images),
            "draco": "KHR_draco_mesh_compression" in doc.get("extensionsUsed", []), "points": points}


def why(done):
    """The line that says what went wrong in a Blender run (its last error, not 'script failed')."""
    lines = (done.stdout + "\n" + done.stderr).splitlines()
    picked = [l.strip() for l in lines if re.match(r"\s*\w*(Error|Exception)\b", l) or l.startswith("Error:")]
    picked = [l for l in picked if "script failed" not in l]
    return (picked or [l for l in lines if l.strip()] or ["no message"])[-1][:300]


def disk_used():
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(JOBS) for f in fs)


def run_id(s):
    return "t%d-x%d-c%d-v%d-%s-%s" % (s["tris"], s["tex"], s["colours"], s["voxels"], s["shape"], s["look"])


def worker():
    while True:
        job, rid = work.get()
        with lock:
            run = state[job]["runs"][rid]
            run["state"], run["started"] = "running", time.time()
        folder = os.path.join(JOBS, job)
        out_dir = os.path.join(folder, rid)
        os.makedirs(out_dir, exist_ok=True)
        s = run["settings"]
        log = []
        try:
            source = os.path.join(folder, "original.glb")
            if state[job]["original"].get("points", 0) > 10 * state[job]["original"]["triangles"]:
                # mostly points (a few triangles may ride along: some tools add little camera markers)
                # a point cloud: a surface is made from it first, once per upload, and trimmed from there
                source = os.path.join(folder, "surface.glb")
                if not os.path.exists(source):
                    with lock:
                        run["step"] = "making a surface from the points"
                    made = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", POINTS, "--",
                                           os.path.join(folder, "original.glb"), source], capture_output=True, text=True, timeout=RUN_TIMEOUT)
                    if made.returncode != 0 or not os.path.exists(source):
                        raise RuntimeError("couldn't make a surface from the points: " + why(made))
                    line = next((l for l in made.stdout.splitlines() if l.startswith("SURFACE ")), None)
                    with lock:
                        state[job]["surface"] = json.loads(line[8:]) if line else {}
                with lock:
                    run["step"] = ""
            cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", CLEAN, "--",
                   source, os.path.join(out_dir, "trimmed.glb"),
                   "--tris", str(s["tris"]), "--tex", str(s["tex"]), "--look", s.get("look", "flat"),
                   "--bake", str(min(2048, max(1024, s["tex"] * (2 if s.get("look") == "painted" else 1)))),
                   "--colours", str(s["colours"]), "--voxels", str(s["voxels"]), "--shape", s["shape"]]
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=RUN_TIMEOUT)
            log += [l for l in done.stdout.splitlines() if l.startswith(("CLEAN", "Error", "Traceback")) or "Error" in l][-20:]
            if done.returncode != 0 or not os.path.exists(os.path.join(out_dir, "trimmed.glb")):
                raise RuntimeError("the clean-up stopped: " + why(done))
            with lock:
                run["step"] = "drawing the before-and-after"
            pics = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", RENDER, "--",
                    source, os.path.join(out_dir, "trimmed.glb"), folder, out_dir]
            drawn = subprocess.run(pics, capture_output=True, text=True, timeout=RUN_TIMEOUT)
            if drawn.returncode != 0:
                log.append("the pictures failed: " + why(drawn))
            record = json.load(open(os.path.join(out_dir, "trimmed.json")))
            record["stats"] = glb_stats(os.path.join(out_dir, "trimmed.glb"))
            with lock:
                run.update(state="done", result=record, seconds=round(time.time() - run["started"]), log=log)
        except Exception as e:  # noqa: BLE001 (any failure is shown on the page)
            with lock:
                run.update(state="failed", error=str(e)[:400], log=log, seconds=round(time.time() - run["started"]))
        with open(os.path.join(folder, "state.json"), "w") as f:
            with lock:
                json.dump(state[job], f, indent=1)
        work.task_done()


def load_existing():
    for job in os.listdir(JOBS):
        path = os.path.join(JOBS, job, "state.json")
        if os.path.exists(path):
            st = json.load(open(path))
            st["original"] = glb_stats(os.path.join(JOBS, job, "original.glb"))   # read again: what is counted can grow
            for run in st["runs"].values():
                if run["state"] in ("queued", "running"):
                    run.update(state="failed", error="the page was restarted while this ran")
            state[job] = st


class Handler(BaseHTTPRequestHandler):
    server_version = "trim"

    def log_message(self, fmt, *args):
        print("%s %s" % (time.strftime("%H:%M:%S"), fmt % args), flush=True)

    def send(self, code, body, kind="application/json", extra=None):
        data = body if isinstance(body, bytes) else (json.dumps(body) if kind == "application/json" else body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def route(self):
        prefix = "/k/%s/" % KEY
        path = self.path.split("?")[0]
        if not path.startswith(prefix):
            if path == "/k/%s" % KEY:
                return "redirect"
            return None
        return path[len(prefix):]

    def do_GET(self):
        r = self.route()
        if r is None:
            return self.send(404, b"not found", "text/plain")
        if r == "redirect":
            self.send_response(301)
            self.send_header("Location", "/k/%s/" % KEY)
            self.end_headers()
            return
        if r == "":
            return self.send(200, PAGE, "text/html; charset=utf-8")
        m = re.fullmatch(r"job/([0-9a-f]{12})", r)
        if m:
            with lock:
                st = state.get(m.group(1))
                body = json.loads(json.dumps(st)) if st else None
            return self.send(200, body) if body else self.send(404, {"error": "no such upload"})
        if r == "jobs":
            with lock:
                body = [{"id": j, "name": s["name"], "when": s["when"]} for j, s in sorted(state.items(), key=lambda kv: -kv[1]["when"])]
            return self.send(200, body)
        m = re.fullmatch(r"file/([0-9a-f]{12})/(?:(t\d+-x\d+-c\d+-v\d+-[a-z]+(?:-[a-z]+)?)/)?(original\.glb|trimmed\.glb|trimmed\.png|original-shaded\.png|original-wire\.png|trimmed-shaded\.png|trimmed-wire\.png)", r)
        if m:
            job, rid, name = m.groups()
            path = os.path.join(JOBS, job, *( [rid] if rid else []), name)
            if not os.path.isfile(path):
                return self.send(404, b"not found", "text/plain")
            kind = "model/gltf-binary" if name.endswith(".glb") else "image/png"
            extra = {}
            if "download" in self.path.split("?", 1)[-1] and name.endswith(".glb"):
                with lock:
                    base = re.sub(r"[^A-Za-z0-9_.-]+", "-", state.get(job, {}).get("name", "model"))[:60].rsplit(".", 1)[0] or "model"
                extra["Content-Disposition"] = 'attachment; filename="%s-%s.glb"' % (base, "original" if name == "original.glb" else rid)
            with open(path, "rb") as f:
                return self.send(200, f.read(), kind, extra)
        return self.send(404, b"not found", "text/plain")

    def do_POST(self):
        r = self.route()
        if r is None or r == "redirect":
            return self.send(404, b"not found", "text/plain")
        length = int(self.headers.get("Content-Length") or 0)
        if r == "upload":
            if length <= 20 or length > opts.max_mb * 1e6:
                return self.send(413, {"error": "a GLB up to %d MB, please" % opts.max_mb})
            if disk_used() + length > MAX_DISK:
                return self.send(507, {"error": "the page's disk allowance is used up; ask whoever runs it to clear trim-jobs/"})
            job = secrets.token_hex(6)
            folder = os.path.join(JOBS, job)
            os.makedirs(folder)
            path = os.path.join(folder, "original.glb")
            left = length
            with open(path, "wb") as f:
                while left:
                    chunk = self.rfile.read(min(left, 1 << 20))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            try:
                with open(path, "rb") as f:
                    magic, version = struct.unpack("<4sI", f.read(8))
                if left or magic != b"glTF" or version != 2:
                    raise ValueError("that is not a GLB (binary glTF 2.0) file")
                stats = glb_stats(path)
            except Exception as e:  # noqa: BLE001
                # kept for a look: the reason, and the file's first 64 KB (a GLB's header and its JSON chunk start there)
                kept = os.path.join(JOBS, "rejected")
                os.makedirs(kept, exist_ok=True)
                with open(path, "rb") as f, open(os.path.join(kept, job + ".head"), "wb") as g:
                    g.write(f.read(65536))
                reason = "%s (%s; %d of %d bytes arrived)" % (e, type(e).__name__, length - left, length)
                with open(os.path.join(kept, job + ".txt"), "w") as g:
                    g.write("%s\n%s\n" % (self.headers.get("X-File-Name"), reason))
                print("%s REJECTED upload %s: %s" % (time.strftime("%H:%M:%S"), self.headers.get("X-File-Name"), reason), flush=True)
                shutil.rmtree(folder, ignore_errors=True)
                return self.send(400, {"error": str(e)[:200]})
            name = re.sub(r"[^\w .()-]+", "", (self.headers.get("X-File-Name") or "model.glb"))[:80] or "model.glb"
            with lock:
                state[job] = {"name": name, "when": time.time(), "original": stats, "runs": {}}
                json.dump(state[job], open(os.path.join(folder, "state.json"), "w"), indent=1)
            return self.send(200, {"id": job, "original": stats})
        m = re.fullmatch(r"trim/([0-9a-f]{12})", r)
        if m:
            job = m.group(1)
            try:
                asked = json.loads(self.rfile.read(min(length, 4096)) or b"{}")
                s = {k: int(round(float(asked.get(k, d)))) for k, d in (("tris", 5000), ("tex", 512), ("colours", 16), ("voxels", 200))}
                s["shape"], s["look"] = asked.get("shape", "smooth"), asked.get("look", "painted")
            except (ValueError, TypeError):
                return self.send(400, {"error": "settings must be numbers"})
            for k, (lo, hi) in LIMITS.items():
                s[k] = max(lo, min(hi, s[k]))
            s["tex"] = min(TEXES, key=lambda t: abs(t - s["tex"]))
            if s["look"] not in LOOKS:
                return self.send(400, {"error": "look is one of %s" % ", ".join(LOOKS)})
            if s["look"] == "painted":
                s["colours"] = 0
            if s["shape"] not in SHAPES:
                return self.send(400, {"error": "shape is one of %s" % ", ".join(SHAPES)})
            rid = run_id(s)
            with lock:
                if job not in state:
                    return self.send(404, {"error": "no such upload"})
                runs = state[job]["runs"]
                if rid in runs and runs[rid]["state"] != "failed":
                    return self.send(200, {"run": rid, "again": True})
                if len(runs) >= MAX_RUNS_PER_JOB:
                    return self.send(429, {"error": "%d tries per upload; upload it again for more" % MAX_RUNS_PER_JOB})
                runs[rid] = {"settings": s, "state": "queued", "queued": time.time(), "ahead": work.qsize()}
            work.put((job, rid))
            return self.send(200, {"run": rid})
        return self.send(404, b"not found", "text/plain")


load_existing()
threading.Thread(target=worker, daemon=True).start()
server = ThreadingHTTPServer(("127.0.0.1", opts.port), Handler)
print("TRIM page on http://127.0.0.1:%d/k/%s/" % (opts.port, KEY), flush=True)
server.serve_forever()
