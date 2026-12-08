"""TRELLIS.2 through ggk on RunPod Serverless: 1 to 8 pictures of one object in,
one GLB with colour per vertex out. A test beside the official worker (worker/).

Input (job["input"]):
    images         [base64 PNG/JPEG, ...]  1 to 8 pictures of one subject; the first is the front
    mesh_pipeline  "512" | "1024" | "1024_cascade" | "1536_cascade", default "1024_cascade"
    seed           int, default 42
    multi_mode     "stochastic" (default: each sampling step looks at one picture, in turn; no
                   extra time) | "multidiffusion" (every step looks at all of them and averages;
                   one pass per picture per step)
    background     "auto" (default: an alpha channel if the picture has one, else BiRefNet,
                   baked in) | "plain" (ggk removes a plain backdrop itself) | "keep"
    steps          int, optional (the model's own: 12 a stage)
    mesh_grid      int, optional: GGK_TRELLIS2_MESH_GRID (the 1024 pipelines weld onto 512^3;
                   0 keeps every vertex)
    dec_slabs      int 1-64, optional: GGK_TRELLIS2_DEC_SLABS, the slabs every decoder level starts
                   from (ggk adds more when a level doesn't fit). ggk 1.2.9's last decoder level
                   fails with "invalid configuration argument" (a CUDA launch too big) once a
                   slab holds more than somewhere between 2.1M and 4.9M voxels: the cascade on a
                   big object (a hut, the tram) needs 8-16 here
    timeout_s      int, default 1500: the engine is stopped after this

Output: a generator, as worker/handler.py. Poll /stream/{job_id}:
    {"kind": "info", "stage": "...", ...}            progress, about every 20 s
    {"kind": "chunk", "index": i, "total": n, "data": "<base64>"}
    {"kind": "done", "bytes": N, "sha256": "...", "seconds": {...}, "gpu": {...}, "log_tail": [...], ...}
A job the engine fails (out of memory, a crash, the timeout) yields
    {"kind": "failed", "exit_code": c, "out_of_memory": bool, "gpu": {...}, "log_tail": [...]}
and then raises, so RunPod marks it FAILED too.

Peak GPU memory is the whole device's memory in use, sampled with NVML every
0.2 s while the engine runs, less what was in use before it started. The
engine runs as a child process, so a failed job gives every byte back.
"""

import base64
import hashlib
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from collections import deque

import runpod

GGK_BIN = os.environ.get("GGK_BIN", "/opt/ggk/bin/diffusion")
GGK_MODEL = os.environ.get("GGK_MODEL", "/models/trellis2-4b-nvfp4.gguf")
GGK_VERSION = os.environ.get("GGK_VERSION", "?")
CHUNK_BYTES = 512 * 1024  # base64 grows it to ~700 KB, under /stream's 1 MB per item
PIPELINES = {"512", "1024", "1024_cascade", "1536_cascade"}
MULTI_MODES = {"stochastic", "multidiffusion"}
BACKGROUNDS = {"auto", "plain", "keep"}
LOG_TAIL = 80
OOM = re.compile(r"out of memory|cudaErrorMemoryAllocation|failed to allocate|alloc.*fail|CUDA error", re.I)

try:
    import pynvml

    pynvml.nvmlInit()
    HANDLE = pynvml.nvmlDeviceGetHandleByIndex(0)
except Exception as error:  # noqa: BLE001 - no GPU means no numbers, not no job
    print(f"[ggk] NVML unavailable: {error}", flush=True)
    HANDLE = None


def gpu_about() -> dict:
    if HANDLE is None:
        return {}
    name = pynvml.nvmlDeviceGetName(HANDLE)
    memory = pynvml.nvmlDeviceGetMemoryInfo(HANDLE)
    return {
        "name": name.decode() if isinstance(name, bytes) else name,
        "total_mb": round(memory.total / 2**20),
        "driver": pynvml.nvmlSystemGetDriverVersion(),
    }


def gpu_used_mb() -> float:
    if HANDLE is None:
        return 0.0
    return pynvml.nvmlDeviceGetMemoryInfo(HANDLE).used / 2**20


class PeakSampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.base = gpu_used_mb()
        self.peak = self.base
        self.stop = threading.Event()

    def run(self):
        while not self.stop.is_set():
            self.peak = max(self.peak, gpu_used_mb())
            self.stop.wait(0.2)

    def result(self) -> dict:
        return {"baseline_mb": round(self.base), "peak_used_mb": round(self.peak),
                "peak_job_mb": round(self.peak - self.base)}


# Stage timings from the engine's own log lines (trellis2.cpp / trellis2.hpp).
STAGE_PATTERNS = [
    (re.compile(r"image conditioning: .*\(([\d.]+)s\)"), "image_conditioning"),
    (re.compile(r"sampling sparse structure completed, taking ([\d.]+)s"), "sparse_structure"),
    (re.compile(r"sampling shape latents completed, taking ([\d.]+)s"), "shape_latents"),
    (re.compile(r"sampling texture latents completed, taking ([\d.]+)s"), "texture_latents"),
    (re.compile(r"shape decoded: .*\(([\d.]+)s\)"), "shape_decode"),
    (re.compile(r"mesh: .*\(([\d.]+)s\)"), "mesh"),
    (re.compile(r"materials decoded: .*\(([\d.]+)s\)"), "materials_decode"),
    (re.compile(r"TRELLIS\.2 done: .*?([\d.]+)s in total"), "engine_total"),
]


def stage_seconds(lines: list[str]) -> dict:
    """Each stage's seconds; a stage that runs twice (the cascade's two shape
    passes) is listed as name, name_2, ..."""
    found: dict = {}
    for line in lines:
        for pattern, name in STAGE_PATTERNS:
            m = pattern.search(line)
            if m:
                key, n = name, 2
                while key in found:
                    key, n = f"{name}_{n}", n + 1
                found[key] = float(m.group(1))
    return found


def notes(lines: list[str]) -> dict:
    out: dict = {"subject_masks": [], "cpu_fallbacks": [], "slabs": []}
    for line in lines:
        if "subject mask" in line:
            out["subject_masks"].append(line.split("subject mask:", 1)[-1].strip())
        if " on CPU" in line or "moves to the CPU" in line or "to the CPU" in line:
            out["cpu_fallbacks"].append(line.strip()[-200:])
        if "slab" in line:
            out["slabs"].append(line.strip()[-200:])
        m = re.search(r"TRELLIS\.2 done: (\d+) vertices, (\d+) triangles", line)
        if m:
            out["vertices"], out["triangles"] = int(m.group(1)), int(m.group(2))
        if "TRELLIS.2 on " in line:
            out["device"] = line.split("TRELLIS.2 on ", 1)[-1].strip()
    out["cpu_fallbacks"] = out["cpu_fallbacks"][:20]
    out["slabs"] = out["slabs"][:20]
    return out


def picture_suffix(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    raise ValueError("each picture must be a PNG or a JPEG")


def handler(job):
    params = job["input"]
    images = params.get("images") or ([params["image"]] if params.get("image") else [])
    if not 1 <= len(images) <= 8:
        raise ValueError("input.images: 1 to 8 base64 pictures (the first is the front)")
    pipeline = str(params.get("mesh_pipeline", "1024_cascade"))
    if pipeline not in PIPELINES:
        raise ValueError(f"mesh_pipeline must be one of {sorted(PIPELINES)}")
    multi_mode = params.get("multi_mode", "stochastic")
    if multi_mode not in MULTI_MODES:
        raise ValueError(f"multi_mode must be one of {sorted(MULTI_MODES)}")
    background = params.get("background", "auto")
    if background not in BACKGROUNDS:
        raise ValueError(f"background must be one of {sorted(BACKGROUNDS)}")
    seed = int(params.get("seed", 42))
    timeout_s = int(params.get("timeout_s", 1500))

    work = tempfile.mkdtemp(prefix="ggk-")
    try:
        command = [GGK_BIN, "-m", GGK_MODEL]
        for i, b64 in enumerate(images):
            data = base64.b64decode(b64)
            path = os.path.join(work, f"view{i}{picture_suffix(data)}")
            with open(path, "wb") as f:
                f.write(data)
            command += ["--ref-image", path]
        out_path = os.path.join(work, "mesh.glb")
        threads = max(1, min(len(os.sched_getaffinity(0)), 16))
        command += ["--mesh-pipeline", pipeline, "--mesh-background", background, "-s", str(seed),
                    "--threads", str(threads), "-v", "-o", out_path]
        if params.get("steps"):
            command += ["--steps", str(int(params["steps"]))]
        env = dict(os.environ)
        env.pop("GGK_TRELLIS2_MULTI_IMAGE", None)
        if multi_mode == "multidiffusion":
            env["GGK_TRELLIS2_MULTI_IMAGE"] = "multidiffusion"
        env.pop("GGK_TRELLIS2_DEC_SLABS", None)
        if params.get("dec_slabs"):
            env["GGK_TRELLIS2_DEC_SLABS"] = str(max(1, min(64, int(params["dec_slabs"]))))
        if params.get("mesh_grid") is not None:
            env["GGK_TRELLIS2_MESH_GRID"] = str(int(params["mesh_grid"]))

        gpu = gpu_about()
        yield {"kind": "info", "stage": "starting", "gpu": gpu, "pictures": len(images),
               "mesh_pipeline": pipeline, "multi_mode": multi_mode, "threads": threads,
               "dec_slabs": env.get("GGK_TRELLIS2_DEC_SLABS")}

        sampler = PeakSampler()
        sampler.start()
        started = time.time()
        log_path = os.path.join(work, "ggk.log")
        tail: deque = deque(maxlen=4000)
        with open(log_path, "w") as log:
            proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    errors="replace", bufsize=1, env=env, cwd=work, start_new_session=True)

            def pump():
                for line in proc.stdout:
                    log.write(line)
                    tail.append(line.rstrip("\n"))

            reader = threading.Thread(target=pump, daemon=True)
            reader.start()
            timed_out = False
            last_note = time.time()
            while proc.poll() is None:
                time.sleep(1)
                if time.time() - started > timeout_s:
                    timed_out = True
                    os.killpg(proc.pid, signal.SIGKILL)
                    break
                if time.time() - last_note > 20:
                    last_note = time.time()
                    info = [l for l in list(tail)[-40:] if l.startswith("[i]")]
                    yield {"kind": "info", "stage": "running", "elapsed": round(time.time() - started),
                           "peak_job_mb": round(sampler.peak - sampler.base),
                           "last": (info or list(tail)[-1:] or [""])[-1][-200:]}
            proc.wait()
            reader.join(timeout=10)
        run_seconds = round(time.time() - started, 1)
        sampler.stop.set()
        sampler.join(timeout=2)

        lines = list(tail)
        memory = sampler.result()
        meta = {
            "ggk_version": GGK_VERSION,
            "model": os.path.basename(GGK_MODEL),
            "command": [os.path.basename(c) if c.startswith(work) else c for c in command],
            "dec_slabs": env.get("GGK_TRELLIS2_DEC_SLABS"),
            "gpu": {**gpu, **memory},
            "seconds": {"run": run_seconds, **stage_seconds(lines)},
            "engine": notes(lines),
            "log_tail": [l[-300:] for l in lines[-LOG_TAIL:]],
        }
        ok = proc.returncode == 0 and not timed_out and os.path.exists(out_path)
        if not ok:
            oom = any(OOM.search(l) for l in lines)
            yield {"kind": "failed", "exit_code": proc.returncode, "timed_out": timed_out, "out_of_memory": oom, **meta}
            why = "timed out" if timed_out else f"exit {proc.returncode}"
            raise RuntimeError(f"ggk {why}{' (out of memory)' if oom else ''}: " + " | ".join(lines[-12:])[-2500:])

        with open(out_path, "rb") as f:
            data = f.read()
        total = (len(data) + CHUNK_BYTES - 1) // CHUNK_BYTES
        for index in range(total):
            chunk = data[index * CHUNK_BYTES : (index + 1) * CHUNK_BYTES]
            yield {"kind": "chunk", "index": index, "total": total, "data": base64.b64encode(chunk).decode()}
        yield {"kind": "done", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), **meta}
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    print(f"[ggk] ready: ggk {GGK_VERSION}, {GGK_MODEL}, GPU {gpu_about()}", flush=True)
    runpod.serverless.start({"handler": handler})
