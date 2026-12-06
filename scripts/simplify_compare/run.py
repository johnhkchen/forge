"""meshoptimizer vs QuadriFlow vs Blender's collapse Decimate on raw TRELLIS.2 meshes. Plain python3, no packages.

    python3 scripts/simplify_compare/run.py [stage ...] [only=NAME ...]   stages: skin a b clean measure sheets (default: all)

Work files go to evidence/simplify/work/<input>/ (not kept in git); metrics to evidence/simplify/metrics/,
sheets to evidence/simplify/. Every step is skipped when its output is already there (delete it to redo).
Only one headless Blender at a time, and none started while two others (other agents' or the trim page's) run.

A. same prepared skin (clean.py steps 1-3, --voxels 200 as on the trim page), reduced by:
   qf (QuadriFlow, target/2 quads), dec (collapse Decimate), mo (meshopt simplify), moreg (simplify + Regularize),
   sloppy (simplifySloppy)
B. end to end from the raw GLB:
   clean-quad / clean-smooth (clean.py --look painted --tex 512 --bake 1024 --voxels 200, as the trim page runs it)
   clean-meshopt / clean-meshopt-reg (the same, with clean.py --reducer meshopt / meshopt-regularize)
   mo / moperm / sloppy (mo_raw.mjs: weld, simplify, base colour shrunk to 512 px PNG)
C. cpaint-perm / cpaint-sloppy: B's moperm / sloppy mesh given clean.py's painted rebake (clean.py --low)
"""
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
WT = os.path.join(REPO, ".claude", "worktrees")
INPUTS = {
    "mrs-claus-standing": (os.path.join(WT, "agent-a838c30d35447f008/cottage/raw/mrs-claus-standing/mesh.glb"), "figure"),
    "bunk-bed": (os.path.join(WT, "agent-ac986a73c2a1722c1/cottage/raw/bunk-bed/mesh.glb"), "furniture: thin posts, ladder rungs, slats"),
    "washstand": (os.path.join(WT, "agent-ac986a73c2a1722c1/cottage/raw/washstand/mesh.glb"), "deep cavities: basin, jug, open shelf"),
    "boulder": (os.path.join(WT, "agent-ac986a73c2a1722c1/cottage/raw/boulder/mesh.glb"), "blobby organic"),
    "troll-sheet": (os.path.join(REPO, "cottage/raw/troll-sheet/mesh.glb"), "organic creature figure"),
    # a colleague's upload (approved for this by the user): a point cloud; points.py's surface of it is its "raw mesh".
    # Read only from trim-jobs/; everything made from it stays in evidence/simplify/models/ship/ (git-ignored).
    "ship": (os.path.join(REPO, "trim-jobs/4be92a5b1485/surface.glb"), "uploaded point cloud, surfaced (vertex colours, no picture)"),
}
SHIP_POINTS = os.path.join(REPO, "trim-jobs/4be92a5b1485/original.glb")
PRIVATE = {"ship"}   # kept out of the shared sheets; its own sheet goes beside its files
TARGETS = [1500, 5000, 15000]
VOXELS = 200
EVID = os.path.join(REPO, "evidence", "simplify")
WORK = os.path.join(EVID, "work")
METRICS = os.path.join(EVID, "metrics")


def work_dir(name):
    return os.path.join(EVID, "models", name, "work") if name in PRIVATE else os.path.join(WORK, name)
A_METHODS = ["qf", "dec", "mo", "moreg", "sloppy", "qfpre", "qf120"]
B_METHODS = ["clean-quad", "clean-smooth", "clean-meshopt", "clean-meshopt-reg", "mo", "moperm", "sloppy", "cpaint-perm", "cpaint-sloppy"]


def others_running():
    out = subprocess.run(["ps", "-eo", "pid,command"], capture_output=True, text=True).stdout
    return sum(1 for line in out.splitlines() if "Blender.app/Contents/MacOS/Blender" in line and " -b " in line)


def blender(script, *args, timeout=900, log=None):
    waited = 0
    while others_running() >= 2 and waited < 300:
        time.sleep(5)
        waited += 5
    cmd = [BLENDER, "-b", "--factory-startup", "-P", script, "--", *map(str, args)]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        ok, out = p.returncode == 0, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        ok, out = False, "TIMEOUT after %ds\n%s" % (timeout, (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
    wall = time.perf_counter() - t0
    if log:
        with open(log, "w") as f:
            f.write(out)
    if not ok or "Traceback" in out:
        print("  ! %s failed (%.0fs): %s" % (os.path.basename(script), wall, out.strip().splitlines()[-1] if out.strip() else ""))
    return ok and "Traceback" not in out, wall, out


def node(script, *args):
    p = subprocess.run(["node", os.path.join(HERE, script), *map(str, args)], capture_output=True, text=True, cwd=HERE)
    if p.returncode:
        print(p.stdout, p.stderr)
        raise SystemExit("node %s failed" % script)
    return p.stdout


def stage_skin(name, raw, w):
    if not os.path.exists(os.path.join(w, "skin.mbin")):
        ok, wall, out = blender(os.path.join(HERE, "skin.py"), raw, os.path.join(w, "skin.mbin"), "--voxels", VOXELS, log=os.path.join(w, "skin.log"))
        print("  skin %s %.1fs" % ("ok" if ok else "FAILED", wall))


def stage_a(name, raw, w):
    a = os.path.join(w, "A")
    os.makedirs(a, exist_ok=True)
    skin = os.path.join(w, "skin.mbin")
    if not os.path.exists(os.path.join(a, "sloppy-%d.json" % TARGETS[-1])):
        node("mo_skin.mjs", skin, a, *TARGETS)
    if not os.path.exists(os.path.join(a, "dec-%d.json" % TARGETS[-1])):
        blender(os.path.join(HERE, "reduce.py"), skin, a, "decimate", *TARGETS, log=os.path.join(a, "dec.log"))
    skin120 = os.path.join(w, "skin120.mbin")
    if not os.path.exists(skin120):
        blender(os.path.join(HERE, "skin.py"), raw, skin120, "--voxels", 120, log=os.path.join(w, "skin120.log"))
    for t in TARGETS:
        rec = os.path.join(a, "qf120-%d.json" % t)
        if os.path.exists(rec):
            continue
        ok, wall, out = blender(os.path.join(HERE, "reduce.py"), skin120, a, "quadriflow120", t, timeout=300, log=os.path.join(a, "qf120-%d.log" % t))
        if not os.path.exists(rec):
            with open(rec, "w") as f:
                json.dump({"method": "qf120", "target": t, "ok": False, "note": "QuadriFlow did not finish (%s, %.0fs)" % ("timeout" if "TIMEOUT" in out else "crash", wall),
                           "seconds": round(wall, 1), "triangles": 0}, f, indent=2)
        print("  qf120 %d %s %.1fs" % (t, "ok" if ok else "FAILED", wall))
    voxel = os.path.join(w, "voxel.mbin")
    if not os.path.exists(voxel):
        blender(os.path.join(HERE, "skin.py"), raw, voxel, "--voxels", VOXELS, "--voxel-only", log=os.path.join(w, "voxel.log"))
    for t in TARGETS:
        rec = os.path.join(a, "qfpre-%d.json" % t)
        if os.path.exists(rec):
            continue
        ok, wall, out = blender(os.path.join(HERE, "reduce.py"), voxel, a, "qfpre", raw, t, timeout=300, log=os.path.join(a, "qfpre-%d.log" % t))
        if not os.path.exists(rec):
            with open(rec, "w") as f:
                json.dump({"method": "qfpre", "target": t, "ok": False, "note": "QuadriFlow did not finish (%s, %.0fs)" % ("timeout" if "TIMEOUT" in out else "crash", wall),
                           "seconds": round(wall, 1), "triangles": 0}, f, indent=2)
        print("  qfpre %d %s %.1fs" % (t, "ok" if ok else "FAILED", wall))
    for t in TARGETS:
        rec = os.path.join(a, "qf-%d.json" % t)
        if os.path.exists(rec):
            continue
        ok, wall, out = blender(os.path.join(HERE, "reduce.py"), skin, a, "quadriflow", t, timeout=300, log=os.path.join(a, "qf-%d.log" % t))
        if not os.path.exists(rec):   # hung or crashed: say so
            with open(rec, "w") as f:
                json.dump({"method": "qf", "target": t, "ok": False, "note": "QuadriFlow did not finish (%s, %.0fs)" % ("timeout" if "TIMEOUT" in out else "crash", wall),
                           "seconds": round(wall, 1), "triangles": 0}, f, indent=2)
        print("  qf %d %s %.1fs" % (t, "ok" if ok else "FAILED", wall))


def stage_b(name, raw, w):
    b = os.path.join(w, "B")
    os.makedirs(b, exist_ok=True)
    tex, tex512 = os.path.join(w, "basecolor.img"), os.path.join(w, "basecolor512.png")
    if not os.path.exists(tex512):
        if "none" in node("mo_raw.mjs", "extract", raw, tex):   # vertex colours, no picture
            tex512 = "-"
            if os.path.exists(os.path.join(b, "sloppy-%d.json" % TARGETS[-1])):
                return
            node("mo_raw.mjs", "build", raw, tex512, b, *TARGETS)
            return
        ok, wall, out = blender(os.path.join(HERE, "shrink_tex.py"), 512, tex, tex512, log=os.path.join(w, "shrink.log"))
        with open(os.path.join(w, "shrink.json"), "w") as f:
            f.write(next((l[7:] for l in out.splitlines() if l.startswith("SHRINK ")), "{}"))
    if not os.path.exists(os.path.join(b, "sloppy-%d.json" % TARGETS[-1])):
        node("mo_raw.mjs", "build", raw, tex512, b, *TARGETS)


CLEAN_ROUTES = {"clean-quad": ["--shape", "quad"], "clean-smooth": ["--shape", "smooth"],
                "clean-meshopt": ["--shape", "smooth", "--reducer", "meshopt"], "clean-meshopt-reg": ["--shape", "smooth", "--reducer", "meshopt-regularize"]}


def stage_clean(name, raw, w, targets=TARGETS):
    """clean.py end to end, every route. Re-run when the record has no per-stage times (made before clean.py had them).
    (The ship's 5,000 smooth result from the trim page could be copied, but it has no stage times, so it is re-run.)"""
    b = os.path.join(w, "B")
    os.makedirs(b, exist_ok=True)
    for route, flags in CLEAN_ROUTES.items():
        for t in targets:
            out_glb = os.path.join(b, "%s-%d.glb" % (route, t))
            wall_rec = os.path.join(b, "%s-%d.wall.json" % (route, t))
            rec = os.path.join(b, "%s-%d.json" % (route, t))
            try:
                if os.path.exists(wall_rec) and "stages" in json.load(open(rec)):
                    continue
            except (OSError, ValueError):
                pass
            ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "clean.py"), raw, out_glb, "--tris", t, "--tex", 512, "--look", "painted",
                                    "--bake", 1024, "--voxels", VOXELS, *flags, timeout=900, log=os.path.join(b, "%s-%d.log" % (route, t)))
            with open(wall_rec, "w") as f:
                json.dump({"ok": ok and os.path.exists(out_glb), "wall_seconds": round(wall, 1)}, f)
            print("  %s %d %s %.1fs" % (route, t, "ok" if ok else "FAILED", wall), flush=True)


C_ROUTES = {"cpaint-perm": "moperm", "cpaint-sloppy": "sloppy"}   # route -> the B result whose mesh is the light copy


def stage_cpaint(name, raw, w, targets=TARGETS):
    """C: clean.py --low B/<moperm|sloppy>-T.glb: the raw-file meshopt shapes, unwrapped afresh and given clean.py's painted bake."""
    b = os.path.join(w, "B")
    for route, src in C_ROUTES.items():
        for t in targets:
            low = os.path.join(b, "%s-%d.glb" % (src, t))
            out_glb = os.path.join(b, "%s-%d.glb" % (route, t))
            wall_rec = os.path.join(b, "%s-%d.wall.json" % (route, t))
            if os.path.exists(wall_rec) or not os.path.exists(low):
                continue
            ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "clean.py"), raw, out_glb, "--tris", t, "--tex", 512, "--look", "painted",
                                    "--bake", 1024, "--voxels", VOXELS, "--low", low, timeout=900, log=os.path.join(b, "%s-%d.log" % (route, t)))
            with open(wall_rec, "w") as f:
                json.dump({"ok": ok and os.path.exists(out_glb), "wall_seconds": round(wall, 1)}, f)
            print("  %s %d %s %.1fs" % (route, t, "ok" if ok else "FAILED", wall), flush=True)


SOLID_ORDER = ["bunk-bed", "washstand", "boulder", "troll-sheet", "mrs-claus-standing", "ship"]
S_METHODS = ["qf", "dec", "mo", "moreg", "sloppy"]
# painted: clean.py end to end on its own solid skin (its default since 2026-12-05) with the matching reducer; sloppy,
# which clean.py has no reducer for, is given to it as the light copy (--low)
S_PAINT = {"qf": ["--shape", "quad"], "dec": ["--shape", "smooth"], "mo": ["--shape", "smooth", "--reducer", "meshopt"],
           "moreg": ["--shape", "smooth", "--reducer", "meshopt-regularize"], "sloppy": None}


def models_dir(name):
    return os.path.join(EVID, "models", name)


def stage_solid(name, raw, w, targets=TARGETS):
    """The solid skin (scripts/cottage/solid_skin.py, no shrinkwrap) through every reducer (S/<m>-T.mbin), and each of
    those through clean.py's painted bake (clean.py --low; S/<m>-painted-T.glb)."""
    s = os.path.join(w, "S")
    os.makedirs(s, exist_ok=True)
    skin_glb = os.path.join(models_dir(name), "skin_solid.glb")
    skin = os.path.join(s, "skin.mbin")
    if not os.path.exists(skin_glb):
        os.makedirs(models_dir(name), exist_ok=True)
        ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "solid_skin.py"), raw, skin_glb, "--voxels", VOXELS, timeout=900, log=os.path.join(s, "solid.log"))
        with open(os.path.join(s, "solid.wall.json"), "w") as f:
            json.dump({"ok": ok, "wall_seconds": round(wall, 1)}, f)
        print("  solid skin %s %.1fs" % ("ok" if ok else "FAILED", wall), flush=True)
        if not ok:
            return
    if not os.path.exists(skin):
        node("models.mjs", "glb2mbin", skin_glb, skin)
    for t in targets:
        if not os.path.exists(os.path.join(s, "sloppy-%d.json" % t)):
            node("mo_skin.mjs", skin, s, t)
        if not os.path.exists(os.path.join(s, "dec-%d.json" % t)):
            blender(os.path.join(HERE, "reduce.py"), skin, s, "decimate", t, log=os.path.join(s, "dec-%d.log" % t))
        if not os.path.exists(os.path.join(s, "qf-%d.json" % t)):
            ok, wall, out = blender(os.path.join(HERE, "reduce.py"), skin, s, "quadriflow", t, timeout=300, log=os.path.join(s, "qf-%d.log" % t))
            if not os.path.exists(os.path.join(s, "qf-%d.json" % t)):
                with open(os.path.join(s, "qf-%d.json" % t), "w") as f:
                    json.dump({"method": "qf", "target": t, "ok": False, "note": "QuadriFlow did not finish (%s, %.0fs)" % ("timeout" if "TIMEOUT" in out else "crash", wall),
                               "seconds": round(wall, 1), "triangles": 0}, f, indent=2)
        for m in S_METHODS:
            mb = os.path.join(s, "%s-%d.mbin" % (m, t))
            low = os.path.join(s, "%s-%d.glb" % (m, t))
            out_glb = os.path.join(s, "%s-painted-%d.glb" % (m, t))
            wall_rec = os.path.join(s, "%s-painted-%d.wall.json" % (m, t))
            if os.path.exists(wall_rec) or (S_PAINT[m] is None and not os.path.exists(mb)):
                continue
            if S_PAINT[m] is None:
                if not os.path.exists(low):
                    node("models.mjs", "mbin2glb", mb, low)
                flags = ["--low", low]
            else:
                flags = ["--skin", "solid", *S_PAINT[m]]
            ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "clean.py"), raw, out_glb, "--tris", t, "--tex", 512, "--look", "painted",
                                    "--bake", 1024, "--voxels", VOXELS, *flags, timeout=900, log=os.path.join(s, "%s-painted-%d.log" % (m, t)))
            with open(wall_rec, "w") as f:
                json.dump({"ok": ok and os.path.exists(out_glb), "wall_seconds": round(wall, 1)}, f)
            print("  solid %s %d painted %s %.1fs" % (m, t, "ok" if ok else "FAILED", wall), flush=True)


def stage_smeasure(name, raw, w):
    s = os.path.join(w, "S")
    out = os.path.join(METRICS, name + "-solid.json")
    if not os.path.exists(os.path.join(s, "skin.mbin")):
        return
    c = [{"id": "S/skin", "path": os.path.join(s, "skin.mbin")}]
    for m in S_METHODS:
        for t in TARGETS:
            mb = os.path.join(s, "%s-%d.mbin" % (m, t))
            if os.path.exists(mb):
                c.append({"id": "S/%s-%d" % (m, t), "path": mb})
            pg = os.path.join(s, "%s-painted-%d.glb" % (m, t))
            if os.path.exists(pg):
                ref = mb if os.path.exists(mb) else os.path.join(s, "dec-%d.mbin" % t)
                c.append({"id": "S/%s-painted-%d" % (m, t), "path": pg, "shift_from": ref})
    try:
        if len(json.load(open(out))) - 1 >= len(c):
            return
    except (OSError, ValueError):
        pass
    cj = os.path.join(s, "cands.json")
    with open(cj, "w") as f:
        json.dump(c, f, indent=1)
    ok, wall, _ = blender(os.path.join(HERE, "measure.py"), raw, cj, out, timeout=3600, log=os.path.join(s, "measure.log"))
    print("  solid measure %s %.0fs" % ("ok" if ok else "FAILED", wall), flush=True)


HQ = ["--look", "painted", "--tex", 1024, "--bake", 2048, "--unwrap", 89, "--margin", 1.5, "--ao-samples", 64]
LITE = ["--look", "painted", "--tex", 512, "--bake", 1024, "--unwrap", 89, "--margin", 1.5]
HQ_ORDER = ["ship", "mrs-claus-standing", "troll-sheet", "bunk-bed", "washstand", "boulder"]


def stage_hq(name, raw, w, targets=(5000,)):
    """painted-hq (1024 px picture, 2048 bake, unwrap 89, margin 1.5, 64 AO samples) for every stage 1, all through
    clean.py --low with the stage-1 mesh (so the mesh is the same one measured for that stage 1); and painted-lite
    (the free part: 512 px, unwrap 89, margin 1.5) for solid-collapse and raw-meshopt-permissive."""
    s, b = os.path.join(w, "S"), os.path.join(w, "B")
    jobs = []
    for t in targets:
        for m in S_METHODS:
            jobs.append((os.path.join(s, "%s-%d.mbin" % (m, t)), os.path.join(s, "%s-%d.glb" % (m, t)), os.path.join(s, "%s-hq-%d.glb" % (m, t)), HQ, t))
        jobs.append((None, os.path.join(b, "moperm-%d.glb" % t), os.path.join(b, "cpaint-perm-hq-%d.glb" % t), HQ, t))
        jobs.append((None, os.path.join(b, "sloppy-%d.glb" % t), os.path.join(b, "cpaint-sloppy-hq-%d.glb" % t), HQ, t))
        for m in S_METHODS:
            jobs.append((os.path.join(s, "%s-%d.mbin" % (m, t)), os.path.join(s, "%s-%d.glb" % (m, t)), os.path.join(s, "%s-lite-%d.glb" % (m, t)), LITE, t))
        jobs.append((None, os.path.join(b, "sloppy-%d.glb" % t), os.path.join(b, "cpaint-sloppy-lite-%d.glb" % t), LITE, t))
        jobs.append((None, os.path.join(b, "moperm-%d.glb" % t), os.path.join(b, "cpaint-perm-lite-%d.glb" % t), LITE, t))
    for mb, low, out_glb, look, t in jobs:
        wall_rec = out_glb[:-4] + ".wall.json"
        if os.path.exists(wall_rec):
            continue
        if mb and not os.path.exists(low):
            if not os.path.exists(mb):
                continue
            node("models.mjs", "mbin2glb", mb, low)
        if not os.path.exists(low):
            continue
        ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "clean.py"), raw, out_glb, "--tris", t, *look, "--voxels", VOXELS, "--low", low,
                                timeout=1200, log=out_glb[:-4] + ".log")
        with open(wall_rec, "w") as f:
            json.dump({"ok": ok and os.path.exists(out_glb), "wall_seconds": round(wall, 1)}, f)
        print("  %s %s %.1fs" % (os.path.basename(out_glb), "ok" if ok else "FAILED", wall), flush=True)


U_ROUTES = {"qf": ["--skin", "auto", "--shape", "quad"], "dec": ["--skin", "auto", "--shape", "smooth"]}
PAINTED = ["--look", "painted", "--tex", 512, "--bake", 1024]


def stage_skins(name, raw, w):
    """Both skins as clean.py builds them (voxel + tidy, as --skin auto keeps it; and the snapped solid one), timed,
    then measured both ways (metrics/<name>-skins.json)."""
    k = os.path.join(w, "K")
    if not os.path.exists(os.path.join(k, "skins.json")):
        ok, wall, out = blender(os.path.join(HERE, "skins.py"), raw, k, "--voxels", VOXELS, timeout=900, log=os.path.join(w, "skins.log"))
        print("  skins %s %.1fs" % ("ok" if ok else "FAILED", wall), flush=True)
    out = os.path.join(METRICS, name + "-skins.json")
    if os.path.exists(out) or not os.path.exists(os.path.join(k, "solid.mbin")):
        return
    cj = os.path.join(k, "cands.json")
    with open(cj, "w") as f:
        json.dump([{"id": "K/voxel", "path": os.path.join(k, "voxel.mbin")}, {"id": "K/solid", "path": os.path.join(k, "solid.mbin")}], f)
    ok, wall, _ = blender(os.path.join(HERE, "measure.py"), raw, cj, out, timeout=1800, log=os.path.join(k, "measure.log"))
    print("  skins measure %s %.0fs" % ("ok" if ok else "FAILED", wall), flush=True)


def stage_auto(name, raw, w, targets=(5000,), looks=None):
    """clean.py --skin auto, QuadriFlow and collapse, painted and painted-hq (U/<qf|dec>-<painted|hq>-T.glb)."""
    u = os.path.join(w, "U")
    os.makedirs(u, exist_ok=True)
    for t in targets:
        for look_name, look in (looks or (("painted", PAINTED), ("hq", HQ))):
            for m, flags in U_ROUTES.items():
                out_glb = os.path.join(u, "%s-%s-%d.glb" % (m, look_name, t))
                wall_rec = out_glb[:-4] + ".wall.json"
                if os.path.exists(wall_rec):
                    continue
                ok, wall, out = blender(os.path.join(REPO, "scripts", "cottage", "clean.py"), raw, out_glb, "--tris", t, *look, "--voxels", VOXELS, *flags,
                                        timeout=1200, log=out_glb[:-4] + ".log")
                with open(wall_rec, "w") as f:
                    json.dump({"ok": ok and os.path.exists(out_glb), "wall_seconds": round(wall, 1)}, f)
                print("  auto %s %s %d %s %.1fs" % (m, look_name, t, "ok" if ok else "FAILED", wall), flush=True)


def stage_umeasure(name, raw, w):
    u = os.path.join(w, "U")
    out = os.path.join(METRICS, name + "-auto.json")
    c = []
    for f in sorted(os.listdir(u)) if os.path.isdir(u) else []:
        if f.endswith(".glb"):
            t = int(f[:-4].rsplit("-", 1)[1])
            c.append({"id": "U/" + f[:-4], "path": os.path.join(u, f), "shift_from": os.path.join(w, "S", "dec-%d.mbin" % t)})
    if not c:
        return
    try:
        if len(json.load(open(out))) - 1 >= len(c):
            return
    except (OSError, ValueError):
        pass
    cj = os.path.join(u, "cands.json")
    with open(cj, "w") as f:
        json.dump(c, f, indent=1)
    ok, wall, _ = blender(os.path.join(HERE, "measure.py"), raw, cj, out, timeout=1800, log=os.path.join(u, "measure.log"))
    print("  auto measure %s %.0fs" % ("ok" if ok else "FAILED", wall), flush=True)


def clean_shape(w, m, t):
    """The shape clean.py actually made: "quad" only when QuadriFlow ran (it falls back to collapse silently)."""
    try:
        return json.load(open(os.path.join(w, "B", "%s-%d.json" % (m, t))))["shape"]
    except (OSError, KeyError, ValueError):
        return None


def clean_ref(w, m, t):
    """The comparison-A mesh clean.py's result was made like (to put it back where the raw mesh is)."""
    if m in C_ROUTES:
        return os.path.join(w, "B", "%s-%d.glb" % (C_ROUTES[m], t))
    if m in ("clean-meshopt", "clean-meshopt-reg"):
        return os.path.join(w, "A", "%s-%d.mbin" % ("mo" if m == "clean-meshopt" else "moreg", t))
    qf = os.path.join(w, "A", "qf-%d.mbin" % t)
    if m == "clean-quad" and clean_shape(w, m, t) == "quad" and os.path.exists(qf):
        return qf
    return os.path.join(w, "A", "dec-%d.mbin" % t)


def candidates(w):
    c = [{"id": "A/skin", "path": os.path.join(w, "skin.mbin")}]
    if os.path.exists(os.path.join(w, "skin120.mbin")):
        c.append({"id": "A/skin120", "path": os.path.join(w, "skin120.mbin")})
    for m in A_METHODS:
        for t in TARGETS:
            p = os.path.join(w, "A", "%s-%d.mbin" % (m, t))
            if os.path.exists(p):
                c.append({"id": "A/%s-%d" % (m, t), "path": p})
    for m in B_METHODS:
        for t in TARGETS:
            p = os.path.join(w, "B", "%s-%d.glb" % (m, t))
            if not os.path.exists(p):
                continue
            d = {"id": "B/%s-%d" % (m, t), "path": p}
            if m.startswith("clean") or m in C_ROUTES:
                d["shift_from"] = clean_ref(w, m, t)
            c.append(d)
    return c


def stage_measure(name, raw, w):
    os.makedirs(METRICS, exist_ok=True)
    out = os.path.join(METRICS, name + ".json")
    if os.path.exists(out):
        return
    cj = os.path.join(w, "cands.json")
    with open(cj, "w") as f:
        json.dump(candidates(w), f, indent=1)
    ok, wall, _ = blender(os.path.join(HERE, "measure.py"), raw, cj, out, timeout=3600, log=os.path.join(w, "measure.log"))
    print("  measure %s %.0fs" % ("ok" if ok else "FAILED", wall))


def cell(w, kind, m, t, wire=False, note=""):
    if kind == "A":
        p = os.path.join(w, "A", "%s-%d.mbin" % (m, t)) if m != "skin" else os.path.join(w, "skin.mbin")
        return {"path": p if os.path.exists(p) else None, "wire": wire, "note": note}
    p = os.path.join(w, "B", "%s-%d.glb" % (m, t))
    d = {"path": p if os.path.exists(p) else None, "wire": wire, "note": note}
    if m.startswith("clean") or m in C_ROUTES:
        d["shift_from"] = clean_ref(w, m, t)
    return d


A_LABEL = {"qf120": "QuadriFlow, voxels 120 skin", "qfpre": "QuadriFlow first (supp.)", "qf": "QuadriFlow", "dec": "Decimate (collapse)", "mo": "meshopt simplify", "moreg": "simplify +Regularize", "sloppy": "simplifySloppy"}
B_LABEL = {"clean-quad": "clean.py quad", "clean-smooth": "clean.py smooth", "clean-meshopt": "clean.py + meshopt", "clean-meshopt-reg": "clean.py + meshopt Reg.", "mo": "simplify on raw", "moperm": "+Permissive on raw", "sloppy": "sloppy on raw",
           "cpaint-perm": "+Permissive on raw, painted", "cpaint-sloppy": "sloppy on raw, painted"}


def tri_note(w, kind, m, t):
    try:
        r = json.load(open(os.path.join(w, kind, "%s-%d.json" % (m, t))))
    except (OSError, ValueError):
        return ""
    if kind == "A" and not r.get("ok", True):
        return "QuadriFlow refused this skin" if "CANCELLED" in r.get("note", "") else "failed"
    note = "{:,} tris".format(r["triangles"]) if r.get("triangles") else "failed"
    if kind == "B" and m == "clean-quad" and r.get("shape") != "quad":
        note += " (fell back to collapse)"
    return note


SHEET_A = ["qf", "qf120", "dec", "mo", "moreg", "sloppy", None]
SHEET_B = ["clean-quad", "mo", "clean-smooth", "clean-meshopt", "clean-meshopt-reg", "sloppy", "moperm"]
SHEET_COLS = ["raw / skin", "QuadriFlow / clean.py quad", "QuadriFlow vox120 / simplify on raw", "Decimate / clean.py smooth",
              "simplify / clean.py + meshopt", "+Regularize / clean.py + meshopt Reg", "sloppy / sloppy on raw", "– / +Permissive on raw"]


def solid_specs():
    """The solid skin's reducers (wireframe over shaded), and the strongest painted combinations side by side, textured."""
    specs = []
    t = 5000
    names = [n for n in SOLID_ORDER if n not in PRIVATE]
    rows = []
    for name in names:
        raw, w = INPUTS[name][0], work_dir(name)
        s = os.path.join(w, "S")
        if not os.path.exists(os.path.join(s, "skin.mbin")):
            continue
        cells = [{"path": os.path.join(s, "skin.mbin"), "wire": False, "note": "solid skin"}]
        for m in S_METHODS:
            p = os.path.join(s, "%s-%d.mbin" % (m, t))
            rec = {}
            try:
                rec = json.load(open(os.path.join(s, "%s-%d.json" % (m, t))))
            except (OSError, ValueError):
                pass
            note = ("{:,} tris".format(rec["triangles"]) if rec.get("ok") else "QuadriFlow refused") if rec else ""
            cells.append({"path": p if os.path.exists(p) else None, "wire": True, "note": note})
        rows.append({"label": name, "raw": raw, "cells": cells})
    if rows:
        specs.append(({"title": "Stage 1 on the solid skin (solid_skin.py: flood-filled, no shrinkwrap), 5,000-triangle target, wireframe over shaded",
                       "mode": "material", "tile": 400, "view": [-30, 18],
                       "columns": ["solid skin", "QuadriFlow", "Decimate (collapse)", "meshopt simplify", "+Regularize", "sloppy"],
                       "rows": rows}, os.path.join(EVID, "sheet-solid-5000.png")))
    for t in (1500, 5000):
        rows = []
        for name in names:
            raw, w = INPUTS[name][0], work_dir(name)
            s = os.path.join(w, "S")
            def sp(m):
                p = os.path.join(s, "%s-painted-%d.glb" % (m, t))
                return {"path": p if os.path.exists(p) else None, "shift_from": os.path.join(s, "%s-%d.mbin" % (m, t)), "note": tri_note(w, "S", m + "-painted", t)}
            def up(m, look):
                p = os.path.join(w, "U", "%s-%s-%d.glb" % (m, look, t))
                note = ""
                try:
                    r = json.load(open(p[:-4] + ".json"))
                    note = "{:,} tris, {} skin".format(r["triangles"], r.get("skin"))
                except (OSError, ValueError, KeyError):
                    pass
                return {"path": p if os.path.exists(p) else None, "shift_from": os.path.join(s, "dec-%d.mbin" % t), "note": note}
            rows.append({"label": name, "raw": raw, "cells": [{"path": raw, "note": "raw, 2048 px picture"}, cell(w, "B", "clean-smooth", t, note="old: " + tri_note(w, "B", "clean-smooth", t)),
                                                              up("dec", "painted"), up("dec", "hq"), sp("dec"), sp("qf"), sp("mo"),
                                                              cell(w, "B", "cpaint-perm", t, note=tri_note(w, "B", "cpaint-perm", t)),
                                                              cell(w, "B", "moperm", t, note=tri_note(w, "B", "moperm", t))]})
        specs.append(({"title": "Stage 1 x stage 2 at a %s-triangle target, 512 px pictures: today's clean.py against the strongest combinations" % "{:,}".format(t),
                       "mode": "texture", "tile": 380, "view": [-30, 18],
                       "columns": ["raw TRELLIS.2", "old clean.py (voxel skin, collapse)", "auto skin + collapse, painted", "auto skin + collapse, painted HQ",
                                   "solid + collapse, painted", "solid + QuadriFlow, painted", "solid + meshopt, painted", "raw + meshopt Permissive, painted",
                                   "raw + meshopt Permissive, own picture"],
                       "rows": rows}, os.path.join(EVID, "sheet-combos-textured-%d.png" % t)))
    return specs


def stage_sheets():
    specs = []
    for name, (raw, kind) in INPUTS.items():
        w = work_dir(name)
        t = 5000
        none = {"path": None}
        rows = [
            {"label": "A: same skin\nshaded", "raw": raw, "cells": [{"path": raw}] + [cell(w, "A", m, t, note=tri_note(w, "A", m, t)) if m else {"path": None} for m in SHEET_A]},
            {"label": "A: same skin\nwireframe", "raw": raw, "cells": [cell(w, "A", "skin", t, note="skin (A's input)")] + [cell(w, "A", m, t, wire=True) if m else {"path": None} for m in SHEET_A]},
            {"label": "B: from raw\nshaded", "raw": raw, "cells": [{"path": raw}] + [cell(w, "B", m, t, note=(B_LABEL[m] + ", " + tri_note(w, "B", m, t))) if m else none for m in SHEET_B]},
            {"label": "B: from raw\nwireframe", "raw": raw, "cells": [{"path": raw, "note": "raw TRELLIS.2" if name not in PRIVATE else "raw surface"}] + [cell(w, "B", m, t, wire=True) if m else none for m in SHEET_B]},
        ]
        specs.append(({"title": "%s (%s): 5,000-triangle target, every mesh from the same camera. Top: A, reducers on clean.py's skin. Bottom: B, end to end from the raw mesh" % (name, kind),
                       "mode": "material", "tile": 400, "view": [-30, 18], "columns": SHEET_COLS, "rows": rows},
                      os.path.join(os.path.dirname(w) if name in PRIVATE else EVID, "sheet-%s-5000.png" % name)))
    for t in (1500, 5000):
        rows = []
        for name, (raw, kind) in INPUTS.items():
            if name in PRIVATE:
                continue
            w = work_dir(name)
            rows.append({"label": name, "raw": raw, "cells": [{"path": raw, "note": "raw, 2048 px"}] + [cell(w, "B", m, t, note=tri_note(w, "B", m, t)) for m in B_METHODS]})
        specs.append(({"title": "B, end results at a %s-triangle target, 512 px picture (what a user gets)" % "{:,}".format(t), "mode": "texture", "tile": 380,
                       "view": [-30, 18], "columns": ["raw TRELLIS.2"] + [B_LABEL[m] for m in B_METHODS], "rows": rows},
                      os.path.join(EVID, "sheet-B-textured-%d.png" % t)))
        rows = []
        for name, (raw, kind) in INPUTS.items():
            if name in PRIVATE:
                continue
            w = work_dir(name)
            rows.append({"label": name, "raw": raw, "cells": [{"path": raw}] + [cell(w, "B", m, t, wire=True, note=tri_note(w, "B", m, t)) for m in B_METHODS]})
        specs.append(({"title": "B, end results at a %s-triangle target: wireframe as shipped (a GLB is triangles)" % "{:,}".format(t), "mode": "material", "tile": 380,
                       "view": [-30, 18], "columns": ["raw TRELLIS.2"] + [B_LABEL[m] for m in B_METHODS], "rows": rows},
                      os.path.join(EVID, "sheet-B-wire-%d.png" % t)))
    specs += solid_specs()
    for spec, png in specs:
        if os.path.exists(png.replace(".png", ".jpg")):
            continue
        sj = os.path.join(WORK, os.path.basename(png).replace(".png", ".json"))
        with open(sj, "w") as f:
            json.dump(spec, f, indent=1)
        ok, wall, _ = blender(os.path.join(HERE, "sheet.py"), sj, png, timeout=900, log=sj.replace(".json", ".log"))
        if ok:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", png.replace(".png", ".jpg")], check=True)
            os.remove(png)
        print("  sheet %s %s %.0fs" % (os.path.basename(png), "ok" if ok else "FAILED", wall))


ONLY = []


def main():
    global ONLY
    ONLY = [a[5:] for a in sys.argv[1:] if a.startswith("only=")]
    stages = [a for a in sys.argv[1:] if not a.startswith("only=")] or ["skin", "a", "b", "clean", "cpaint", "measure", "sheets"]
    fns = {"skin": stage_skin, "a": stage_a, "b": stage_b, "clean": stage_clean, "measure": stage_measure}
    for st in stages:
        if st == "clean":   # every input at 5,000 first (the page shows those first), then the other budgets
            for t in [5000] + [x for x in TARGETS if x != 5000]:
                for name, (raw, _) in INPUTS.items():
                    if ONLY and name not in ONLY:
                        continue
                    print("clean %d: %s" % (t, name), flush=True)
                    stage_clean(name, raw, work_dir(name), [t])
                    subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st == "cpaint":   # 5,000 for every input first
            for t in [5000] + [x for x in TARGETS if x != 5000]:
                for name, (raw, _) in INPUTS.items():
                    if ONLY and name not in ONLY:
                        continue
                    print("cpaint %d: %s" % (t, name), flush=True)
                    stage_cpaint(name, raw, work_dir(name), [t])
                    subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st in ("solid", "smeasure"):   # all six, 5,000 first; measured after the 5,000 pass and again at the end
            names = [n for n in SOLID_ORDER if not ONLY or n in ONLY]
            if st == "solid":
                for t in [5000] + [x for x in TARGETS if x != 5000]:
                    for name in names:
                        print("solid %d: %s" % (t, name), flush=True)
                        stage_solid(name, INPUTS[name][0], work_dir(name), [t])
                        subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
                    if t == 5000:
                        for name in names:
                            stage_smeasure(name, INPUTS[name][0], work_dir(name))
                            subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            for name in names:
                stage_smeasure(name, INPUTS[name][0], work_dir(name))
                subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st == "auto-more":   # the other budgets, painted only
            for name in HQ_ORDER:
                if not ONLY or name in ONLY:
                    print("auto-more: %s" % name, flush=True)
                    stage_auto(name, INPUTS[name][0], work_dir(name), (1500, 15000), (("painted", PAINTED),))
                    subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            for name in HQ_ORDER:
                if not ONLY or name in ONLY:
                    stage_umeasure(name, INPUTS[name][0], work_dir(name))
                    subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st in ("skins", "auto"):
            for name in HQ_ORDER:
                if ONLY and name not in ONLY:
                    continue
                print("%s: %s" % (st, name), flush=True)
                if st == "skins":
                    stage_skins(name, INPUTS[name][0], work_dir(name))
                else:
                    stage_auto(name, INPUTS[name][0], work_dir(name))
                subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            if st == "auto":
                for name in HQ_ORDER:
                    if not ONLY or name in ONLY:
                        stage_umeasure(name, INPUTS[name][0], work_dir(name))
                        subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st == "hq":
            for name in HQ_ORDER:
                if ONLY and name not in ONLY:
                    continue
                print("hq 5000: %s" % name, flush=True)
                stage_hq(name, INPUTS[name][0], work_dir(name))
                subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)
            continue
        if st == "sheets":
            stage_sheets()
            continue
        for name, (raw, _) in INPUTS.items():
            if ONLY and name not in ONLY:
                continue
            w = work_dir(name)
            os.makedirs(w, exist_ok=True)
            print("%s: %s" % (st, name), flush=True)
            fns[st](name, raw, w)
            subprocess.run([sys.executable, os.path.join(HERE, "manifest.py")], check=False)


if __name__ == "__main__":
    main()
