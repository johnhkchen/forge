"""The TRELLIS worker's own code, tried without a GPU, a model or the network.

    python3 scripts/worker/test_worker.py            # what plain Python can try: the job's rules and its failures
    PYTHON_WITH_TORCH scripts/worker/test_worker.py  # also the several-pictures arithmetic (needs torch, CPU is fine)

worker/job.py is tried with stand-ins for the pipeline, the mesh end and the card: what a job may ask for, what a
failure says, and what the job does when a step runs out of memory (the half-grid remesh, the smaller setting, the
plain "needs a person" line). worker/multiview.py is tried on small tensors: which picture each step looks at, how
the answers are mixed, and that two copies of one picture give exactly what one picture gives.

What this cannot try is the real thing on a card: scripts/worker/try_endpoint.py does that, for money.
"""
import base64
import contextlib
import hashlib
import importlib
import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(os.path.dirname(os.path.dirname(HERE)), "worker")
sys.path.insert(0, WORKER)

try:
    import torch as real_torch
except ImportError:
    real_torch = None

FAILED = []
PASSED = [0]


def check(name, condition, detail=""):
    if condition:
        PASSED[0] += 1
    else:
        FAILED.append(name)
        print(f"FAIL {name} {detail}")


def raises(function, *args):
    try:
        function(*args)
    except Exception as error:
        return error
    return None


# ---------------------------------------------------------------- job.py, with stand-ins for everything heavy

class FakeOutOfMemory(RuntimeError):
    pass


def out_of_memory_like(where):
    return {
        "torch": type("OutOfMemoryError", (RuntimeError,), {})("CUDA out of memory. Tried to allocate 642.00 MiB. GPU 0 has a total capacity of 23.53 GiB"),
        "cumesh": RuntimeError("[CuMesh] CUDA error:\n    File:       src/utils.h\n    Line:       44\n    Error code: 2\n    Error text: out of memory\n"),
        "nvdiffrast": RuntimeError("Cuda error: 2[cudaMalloc(&m_gpuPtr, bytes);]"),
    }[where]


class FakeFaces:
    def __init__(self, count):
        self.shape = (count, 3)


class FakeMesh:
    def __init__(self, faces, plan):
        self.faces, self.plan, self.simplified = FakeFaces(faces), plan, 0

    def simplify(self, target):
        if self.plan.pop("first_thinning", None):
            raise out_of_memory_like("cumesh")
        self.simplified += 1
        self.faces = FakeFaces(target)


class FakeGlb:
    written_to = []
    dies_writing = False

    def __init__(self, payload):
        self.payload = payload

    def export(self, path, extension_webp=False):
        FakeGlb.written_to.append(path)
        if FakeGlb.dies_writing:
            with open(path, "wb") as f:
                f.write(self.payload[:3])
            raise OSError("the worker was stopped while writing")
        with open(path, "wb") as f:
            f.write(self.payload)


class FakePipe:
    """Fails where `plan` says, once each: {"sample": "torch"} runs out of memory in sampling the first time."""

    def __init__(self, plan, faces=1000):
        self.plan, self.faces, self.calls = plan, faces, []

    def preprocess_image(self, picture):
        if self.plan.get("no_object"):
            raise ValueError("zero-size array to reduction operation minimum which has no identity")
        return picture

    def run(self, image, seed, pipeline_type, preprocess_image):
        self.calls.append(("run", pipeline_type, seed, preprocess_image))
        kind = self.plan.get("sample")
        if kind and (kind != "big only" or pipeline_type != "512"):
            if kind != "big only":
                self.plan.pop("sample")
                raise out_of_memory_like(kind) if kind != "bug" else KeyError("shape_slat_flow_model_512")
            raise out_of_memory_like("cumesh")
        return [FakeMesh(self.faces, self.plan)]

    def decode_latent(self, shape_slat, tex_slat, resolution):
        self.calls.append(("decode", resolution))
        return [FakeMesh(self.faces, self.plan)]

    # the pipeline's stage methods, which job.watch_stages names as they start
    def sample_sparse_structure(self, *args):
        return "structure"

    def sample_shape_slat(self, *args):
        return "shape"

    def sample_shape_slat_cascade(self, *args):
        return "shape", 1024

    def sample_tex_slat(self, *args):
        return "paint"


def fake_modules(plan):
    """torch (the few card calls job.py makes), lean and multiview, as job.py imports them."""
    torch = types.ModuleType("torch")
    torch.cuda = types.SimpleNamespace(
        get_device_name=lambda index: "a pretend card",
        mem_get_info=lambda: (4 * 2**30, 24 * 2**30),
        empty_cache=lambda: None,
    )
    lean = types.ModuleType("lean")
    lean.freed = [0]
    lean.exports = []

    def free():
        lean.freed[0] += 1

    @contextlib.contextmanager
    def careful(state, coarser=1, lean_remesh=True):
        state.stage = "simplify"
        yield

    def to_glb(mesh, decimation_target, texture_size, state, coarser=1, lean_remesh=True):
        lean.exports.append(coarser)
        state.stage = "remesh"
        if plan.pop("remesh", None):
            # the real careful() answers this itself with the half grid and a note
            state.notes.append("The remesh did not fit in the card's memory on the full grid (1024), so it was done on a grid half as fine (512).")
        state.stage = "simplify"
        if coarser == 1 and plan.pop("last_thinning", None):
            raise out_of_memory_like("cumesh")
        state.stage = "bake"
        if plan.pop("bake", None):
            raise out_of_memory_like("nvdiffrast")
        state.sizes["faces"] = decimation_target
        return FakeGlb(b"glTF" + bytes(range(256)) * 9000)   # 2.3 MB: five chunks

    lean.put_away_calls = [0]

    def put_away(pipe):
        lean.put_away_calls[0] += 1

    lean.free, lean.careful, lean.to_glb, lean.put_away = free, careful, to_glb, put_away
    lean.decode_latent = lambda pipe, shape_slat, tex_slat, resolution, state: [FakeMesh(1000, plan)]
    multiview = types.ModuleType("multiview")
    multiview.calls = []

    def sample(pipe, images, views, seed, pipeline_type, mode, front_first=0, front_weight=None, shape_from="all", record=None):
        multiview.calls.append({"pictures": len(images), "views": views, "mode": mode, "front_first": front_first, "pipeline_type": pipeline_type, "shape_from": shape_from})
        if record is not None:
            record["looked_at"] = [[[0], [0, 1]]]
        return "shape", "paint", 1024

    multiview.sample = sample
    return {"torch": torch, "lean": lean, "multiview": multiview}


@contextlib.contextmanager
def pretend(plan):
    fakes = fake_modules(plan)
    kept = {name: sys.modules.get(name) for name in fakes}
    sys.modules.update(fakes)
    try:
        yield fakes
    finally:
        for name, module in kept.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


PNG = base64.b64encode(bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082"
)).decode()


def run_job(job, params, plan=None, faces=1000):
    """Every item the job would stream, and the error it ended with if it failed."""
    plan = dict(plan or {})
    pipe = FakePipe(plan, faces)
    items, error = [], None
    with pretend(plan) as fakes, tempfile.TemporaryDirectory() as folder:
        original = job.read_pictures
        job.read_pictures = lambda encoded, state: list(encoded)   # no PIL needed: the pictures are only passed along
        try:
            for item in job.run(pipe, "job-1", params, 12.5, folder):
                items.append(item)
        except Exception as caught:
            error = caught
        finally:
            job.read_pictures = original
    return items, error, pipe, fakes


def test_send_again():
    """A kept file sent again: the same bytes, no model, and plain words for a file that cannot be sent."""
    import job

    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as elsewhere:
        data = bytes(range(256)) * 5000                     # 1.28 MB: three chunks
        kept = os.path.join(folder, "job-0.glb")
        open(kept, "wb").write(data)
        open(os.path.join(elsewhere, "other.glb"), "wb").write(b"not ours")
        open(os.path.join(folder, "notes.txt"), "w").write("not a mesh")

        def send(path):
            items, error = [], None
            try:
                for item in job.run(None, "job-2", {"resend": path}, 3.0, folder):   # no pipeline is needed
                    items.append(item)
            except Exception as caught:
                error = caught
            return items, error

        items, error = send(kept)
        got = b"".join(base64.b64decode(i["data"]) for i in items if i["kind"] == "chunk")
        done = items[-1] if items else {}
        check("a kept file is sent again whole", error is None and got == data and done.get("kind") == "done" and done["sha256"] == hashlib.sha256(data).hexdigest() and done["bytes"] == len(data), repr(error))
        check("it says it is a file sent again, and from where", done.get("resent") is True and done.get("volume_path") == kept and "Nothing was made" in done["notes"][0])
        check("the chunks are numbered as a new file's are", [(i["index"], i["total"]) for i in items if i["kind"] == "chunk"] == [(0, 3), (1, 3), (2, 3)])
        items, error = send(os.path.join(folder, "job-9.glb"))
        check("a file that is not there says so, and to make the piece again", isinstance(error, job.Failure) and (error.stage, error.kind) == ("resend", "not_kept") and "Make the piece again" in str(error) and not items, repr(error))
        for name, path in {
            "a file outside the worker's folder": os.path.join(elsewhere, "other.glb"),
            "a path that climbs out of the folder": os.path.join(folder, "..", os.path.basename(elsewhere), "other.glb"),
            "a file that is not a GLB": os.path.join(folder, "notes.txt"),
            "something that is not a path": 7,
            "a folder under the worker's folder": folder + "/sub/x.glb",
        }.items():
            items, error = send(path)
            check(f"resend refuses {name}", isinstance(error, job.Failure) and error.kind == "bad_input" and error.stage == "resend" and not items, repr(error))


def test_kept_whole():
    """The kept file appears whole or not at all, so a later resend never finds half a mesh."""
    import job

    with tempfile.TemporaryDirectory() as folder:
        out = os.path.join(folder, "job-1.glb")
        with pretend({}):
            FakeGlb.written_to.clear()
            for _ in job.make(FakePipe({}, 1000), [PNG], job.settings({"image": PNG}), "512", out, job.State(), {}):
                pass
            check("a finished mesh is written beside its place and then moved in", os.path.isfile(out) and FakeGlb.written_to == [os.path.join(folder, ".writing", "job-1.glb")] and os.listdir(os.path.join(folder, ".writing")) == [], repr(FakeGlb.written_to))
            os.remove(out)
            FakeGlb.dies_writing = True
            try:
                died = raises(lambda: [None for _ in job.make(FakePipe({}, 1000), [PNG], job.settings({"image": PNG}), "512", out, job.State(), {})])
            finally:
                FakeGlb.dies_writing = False
            check("a job that dies while writing leaves no kept file", died is not None and not os.path.exists(out), repr(died))
            items, error = [], None
            try:
                items = list(job.run(None, "job-2", {"resend": out}, 1.0, folder))
            except Exception as caught:
                error = caught
            check("so asking for it again says it is not there, and never sends half a mesh", isinstance(error, job.Failure) and error.kind == "not_kept" and not items, repr(error))


def test_job():
    import job

    # what a job may ask for
    wanted = job.settings({"image": PNG})
    check("one picture: the defaults", (wanted["pipeline_type"], wanted["seed"], wanted["decimation_target"], wanted["texture_size"], wanted["on_out_of_memory"], wanted["views"]) == ("1024_cascade", 42, 300000, 2048, "fail", ["front"]))
    wanted = job.settings({"image": PNG, "images": [PNG, PNG]})
    check("two pictures: front and back, each voxel listening to the picture that can see it", (wanted["views"], wanted["multi_mode"], len(wanted["pictures"])) == (["front", "back"], "sided", 2))
    check("images alone is enough", len(job.settings({"images": [PNG, PNG, PNG]})["pictures"]) == 3)
    check("any other set of sides is weighed", [job.settings({"images": [PNG] * len(names), "view_names": names})["multi_mode"] for names in (["front", "left"], ["front", "back", "left"], ["front", "left", "right", "back"])] == ["weighed"] * 3)
    check("a job that names its own way keeps it", job.settings({"images": [PNG, PNG], "multi_mode": "multidiffusion"})["multi_mode"] == "multidiffusion")
    check("the shape listens to every picture unless the job says the front alone", (job.settings({"images": [PNG, PNG]})["shape_from"], job.settings({"images": [PNG, PNG], "shape_from": "front"})["shape_from"]) == (job.SHAPE_FROM, "front"))
    for name, params in {
        "no picture": {},
        "five pictures": {"images": [PNG] * 5},
        "names do not match the pictures": {"images": [PNG, PNG], "view_names": ["front"]},
        "an unknown side": {"images": [PNG, PNG], "view_names": ["front", "top"]},
        "the same side twice": {"images": [PNG, PNG, PNG], "view_names": ["front", "back", "back"]},
        "the front is not first": {"images": [PNG, PNG], "view_names": ["back", "front"]},
        "an unknown mode": {"images": [PNG, PNG], "multi_mode": "average"},
        "sided with three pictures": {"images": [PNG, PNG, PNG], "multi_mode": "sided"},
        "an unknown setting": {"image": PNG, "pipeline_type": "2048"},
        "an unknown memory answer": {"image": PNG, "on_out_of_memory": "retry"},
        "a seed that is not a number": {"image": PNG, "seed": "lucky"},
        "a front weight out of range": {"images": [PNG, PNG], "front_weight": 1.5},
        "an unknown source for the shape": {"images": [PNG, PNG], "shape_from": "back"},
    }.items():
        error = raises(job.settings, params)
        check(f"refused: {name}", isinstance(error, job.Failure) and error.kind == "bad_input" and str(error).startswith("TRELLIS worker: ") and str(error).endswith("[stage=read_pictures kind=bad_input]"), repr(error))

    # what a failure says
    state = job.State()
    state.stage = "fill_holes"
    state.peaks["fill_holes"] = 23.4
    check("a step's start is written down once, when the step changes", [name for _, name in state.changes] == ["read_pictures", "fill_holes"] and not setattr(state, "stage", "fill_holes") and len(state.changes) == 2)
    readings = [(10.0, 3.0), (11.0, 9.5), (12.0, 22.9), (12.5, 8.0), (13.0, 14.0), (9.0, 1.0)]
    steps = [(0.0, "read_pictures"), (10.5, "decode"), (11.5, "fill_holes"), (12.75, "remesh")]
    check("each reading counts for the step that was running when it was taken", job.peaks_by_stage(readings, steps) == {"read_pictures": 3.0, "decode": 9.5, "fill_holes": 22.9, "remesh": 14.0}, repr(job.peaks_by_stage(readings, steps)))
    check("no readings, no peaks", job.peaks_by_stage([], steps) == {})
    check("each step's time, a step done twice added up", job.seconds_by_stage(steps + [(13.0, "decode")], 15.0) == {"read_pictures": 10.5, "decode": 3.0, "fill_holes": 1.2, "remesh": 0.2}, repr(job.seconds_by_stage(steps + [(13.0, "decode")], 15.0)))
    for where in ("torch", "cumesh", "nvdiffrast"):
        problem = job.failure(out_of_memory_like(where), state, 24.0)
        check(f"out of memory from {where} is named", problem.kind == "out_of_memory" and problem.stage == "fill_holes" and "[stage=fill_holes kind=out_of_memory]" in str(problem) and "24 GB" in str(problem) and "23.4 GB" in str(problem) and "on_out_of_memory" in str(problem), str(problem))
    state.stage = "bake"
    problem = job.failure(KeyError("attr_layout"), state)
    check("anything else is internal, with the step and the error's own words", problem.kind == "internal" and "baking the paint" in str(problem) and "KeyError" in str(problem) and str(problem).endswith("[stage=bake kind=internal]"), str(problem))
    check("an error with no message still says something", "no message" in str(job.failure(RuntimeError(""), state)))
    check("a failure is passed on as it is", job.failure(problem, state) is problem)
    check("every step has its words", all(stage in job.DOING for stage in ("read_pictures", "remove_background", "sample_structure", "sample_shape", "sample_texture", "decode", "fill_holes", "simplify", "remesh", "unwrap", "bake", "write")))

    # the pipeline's stages say which step they are as they start, and setting that up twice does not stack
    with pretend({}):
        pipe, state = FakePipe({}), job.State()
        job.watch_stages(pipe, state)
        job.watch_stages(pipe, state)
        seen = []
        for method, stage in (("sample_sparse_structure", "sample_structure"), ("sample_shape_slat", "sample_shape"), ("sample_shape_slat_cascade", "sample_shape"), ("sample_tex_slat", "sample_texture")):
            state.stage = "elsewhere"
            out = getattr(pipe, method)()
            seen.append((state.stage == stage, out == getattr(FakePipe, method)(pipe)))
        check("each sampling stage names itself and still does its work", all(a and b for a, b in seen), repr(seen))
        check("the decode is the one that clears the card first", len(pipe.decode_latent("shape", "paint", 1024)) == 1 and pipe.calls == [])

    # a job that goes well
    items, error, pipe, fakes = run_job(job, {"image": PNG, "seed": 7})
    done = items[-1] if items else {}
    chunks = [i for i in items if i["kind"] == "chunk"]
    data = b"".join(base64.b64decode(c["data"]) for c in sorted(chunks, key=lambda c: c["index"]))
    check("a good job ends with done", error is None and done.get("kind") == "done", repr(error))
    check("only info, chunk and done are ever sent", {i["kind"] for i in items} == {"info", "chunk", "done"})
    check("the first item is info with the card's name", items[0]["kind"] == "info" and items[0]["gpu"] == "a pretend card" and items[0]["stage"] == "generating")
    check("the chunks are the file", len(chunks) == chunks[0]["total"] == 5 and hashlib.sha256(data).hexdigest() == done["sha256"] and len(data) == done["bytes"])
    check("seconds are all floats", set(done["seconds"]) == {"generate", "export", "load_at_boot"} and all(type(v) is float for v in done["seconds"].values()), repr(done.get("seconds")))
    check("one picture goes through the pipeline's own run, already prepared", pipe.calls == [("run", "1024_cascade", 7, False)], repr(pipe.calls))
    check("done says what was done", (done["pictures"], done["multi_mode"], done["pipeline_type"], done["asked_pipeline_type"], done["notes"]) == (1, None, "1024_cascade", "1024_cascade", []), repr(done))
    check("done carries the memory and the mesh", done["memory"]["card_gb"] in (0.0, 24.0) and "faces" in done["mesh"])
    check("a small mesh skips the first thinning", done["mesh"]["faces_before_remesh"] == 1000)

    # several pictures
    items, error, pipe, fakes = run_job(job, {"image": PNG, "images": [PNG, PNG], "multi_mode": "stochastic", "front_first_steps": 3, "shape_from": "front"})
    done = items[-1]
    check("two pictures go through multiview.sample", error is None and fakes["multiview"].calls == [{"pictures": 2, "views": ["front", "back"], "mode": "stochastic", "front_first": 3, "pipeline_type": "1024_cascade", "shape_from": "front"}], repr(fakes["multiview"].calls))
    check("done says where the shape came from", done["shape_from"] == "front")
    check("done says how many pictures were used, and how", (done["pictures"], done["multi_mode"], done["views"], done["front_first_steps"]) == (2, "stochastic", ["front", "back"], 3))

    # the first thinning does not fit: skipped, said
    items, error, pipe, fakes = run_job(job, {"image": PNG}, {"first_thinning": True}, faces=30_000_000)
    check("the first thinning is skipped when it does not fit, and the job says so", error is None and len(items[-1]["notes"]) == 1 and "skipped" in items[-1]["notes"][0], repr(error))

    # the remesh does not fit on the full grid: the half grid, said
    items, error, pipe, fakes = run_job(job, {"image": PNG}, {"remesh": True})
    check("a remesh that does not fit is done on the half grid, and the job says so", error is None and "half as fine" in items[-1]["notes"][0])

    # the last thinning does not fit after a full-grid remesh: the export is done again on the half grid
    items, error, pipe, fakes = run_job(job, {"image": PNG}, {"last_thinning": True})
    check("a last thinning that does not fit sends the remesh to the half grid", error is None and fakes["lean"].exports == [1, 2] and "half as fine" in items[-1]["notes"][0], repr((error, fakes["lean"].exports)))

    # out of memory where nothing smaller can be tried in place: fail in plain words, or the smaller setting if asked
    items, error, pipe, fakes = run_job(job, {"image": PNG}, {"bake": True})
    check("out of memory with nothing to fall back to fails in plain words", isinstance(error, job.Failure) and error.kind == "out_of_memory" and error.stage == "bake" and not any(i["kind"] == "done" for i in items), repr(error))
    check("a failed job puts the models away, so the next job starts with a clear card", fakes["lean"].put_away_calls[0] == 1, repr(fakes["lean"].put_away_calls))
    items, error, pipe, fakes = run_job(job, {"image": PNG, "on_out_of_memory": "smaller"}, {"sample": "big only"})
    done = items[-1]
    check("asked for smaller: made again at 512 in the same job", error is None and [c[1] for c in pipe.calls] == ["1024_cascade", "512"] and done["pipeline_type"] == "512" and done["asked_pipeline_type"] == "1024_cascade", repr((error, pipe.calls)))
    check("the models are put away before the smaller try", fakes["lean"].put_away_calls[0] == 1, repr(fakes["lean"].put_away_calls))
    check("and the job says it is the smaller setting, and why", len(done["notes"]) == 1 and "512" in done["notes"][0] and "ran out of GPU memory" in done["notes"][0] and any(i["kind"] == "info" and i["stage"] == "smaller" for i in items), repr(done["notes"]))
    items, error, pipe, fakes = run_job(job, {"image": PNG, "pipeline_type": "512", "on_out_of_memory": "smaller"}, {"sample": "cumesh"})
    check("already at 512: nothing smaller to try, so it fails", isinstance(error, job.Failure) and error.kind == "out_of_memory" and len(pipe.calls) == 1)
    items, error, pipe, fakes = run_job(job, {"image": PNG, "on_out_of_memory": "smaller"}, {"sample": "bug"})
    check("an error that is not memory is never answered with the smaller setting", isinstance(error, job.Failure) and error.kind == "internal" and len(pipe.calls) == 1, repr(error))

    # the pictures
    items, error, pipe, fakes = run_job(job, {"image": PNG}, {"no_object": True})
    check("a picture with no object says which picture", isinstance(error, job.Failure) and error.kind == "no_object" and "picture 1 of 1" in str(error) and error.stage == "remove_background", repr(error))
    with pretend({}):
        try:
            import PIL  # noqa: F401
            error = raises(job.read_pictures, [PNG, "not a picture"], job.State())
            check("a picture that cannot be read says which", isinstance(error, job.Failure) and error.kind == "bad_input" and "picture 2 of 2" in str(error), repr(error))
            check("a real picture is read", len(job.read_pictures([PNG], job.State())) == 1)
        except ImportError:
            print("NOTE no PIL in this Python: reading real pictures was not tried")
    items, error, pipe, fakes = run_job(job, {})
    check("a job with no picture fails before anything else", isinstance(error, job.Failure) and error.kind == "bad_input" and items == [], repr(error))


# ---------------------------------------------------------------- multiview.py, on small tensors

def test_multiview():
    torch = real_torch
    import multiview

    class Flow(torch.nn.Module):
        """Answers with the mean of the picture features it was shown, so an answer says which pictures it saw."""

        def __init__(self):
            super().__init__()
            self.in_channels, self.resolution, self.asked = 8, 16, []
            self.weight = torch.nn.Parameter(torch.zeros(1))

        def forward(self, x_t, t, cond, concat_cond=None):
            self.asked.append(cond.shape[0])
            value = cond.mean()
            if hasattr(x_t, "feats"):
                return x_t.replace(torch.full_like(x_t.feats, float(value)))
            return torch.full_like(x_t, float(value))

    class Sparse:
        def __init__(self, coords, feats):
            self.coords, self.feats = coords, feats

        def replace(self, feats):
            return Sparse(self.coords, feats)

    pictures = torch.tensor([1.0, 3.0]).reshape(2, 1, 1).expand(2, 4, 5).contiguous()   # the front is all 1s, the back all 3s
    empty = torch.zeros(1, 4, 5)
    dense = torch.zeros(1, 8, 4, 8, 4)

    def answers(mode, steps=6, **more):
        many = multiview.ManyPictures(Flow(), mode, ["front", "back"], **more)
        return [float(many(dense, None, pictures).mean()) for _ in range(steps)], many

    values, many = answers("multidiffusion")
    check("multidiffusion: every step is the mean of the pictures", values == [2.0] * 6 and many.used == [[0, 1]] * 6, repr(values))
    values, many = answers("stochastic")
    check("stochastic: front, back, front, back", values == [1.0, 3.0, 1.0, 3.0, 1.0, 3.0], repr(values))
    values, many = answers("stochastic", front_first=2)
    check("front first: the opening steps see the front alone", values == [1.0, 1.0, 1.0, 3.0, 1.0, 3.0], repr(values))
    values, many = answers("multidiffusion", front_first=3)
    check("front first, then every picture", values == [1.0, 1.0, 1.0, 2.0, 2.0, 2.0] and many.model.asked == [1, 1, 1, 1, 1, 1, 1, 1, 1], repr((values, many.model.asked)))
    values, many = answers("multidiffusion", front_weight=0.75)
    check("a front weight", all(abs(v - 1.5) < 1e-6 for v in values), repr(values))
    many = multiview.ManyPictures(Flow(), "multidiffusion", ["front", "back"])
    check("the empty picture goes straight through and is not a step", float(many(dense, None, empty).mean()) == 0.0 and many.step == 0)
    check("the stand-in has the model's own facts and is a module", many.in_channels == 8 and many.resolution == 16 and isinstance(many, torch.nn.Module) and many.to("cpu") is many)
    check("an unknown mode is refused", isinstance(raises(multiview.ManyPictures, Flow(), "average", ["front", "back"]), ValueError))

    # sided: each voxel listens to the picture that can see it
    # a hollow box, 6 across (x), 8 deep (y), 4 high (z): the front wall is y=0, the back wall y=7
    cells = [(0, x, y, z) for x in range(6) for y in range(8) for z in range(4) if x in (0, 5) or y in (0, 7) or z in (0, 3)]
    cells.append((0, 20, 3, 20))                       # one voxel alone in its column
    coords = torch.tensor(cells, dtype=torch.int32)
    depth = multiview.column_depth(coords)
    y = coords[:, 2]
    alone = coords[:, 1] == 20
    check("column depth: 0 at the front of a column, 1 at the back", bool((depth[(y == 0) & ~alone] == 0).all()) and bool((depth[(y == 7) & ~alone] == 1).all()))
    check("column depth: a voxel alone in its column is seen by both", float(depth[alone]) == 0.5)
    side = (coords[:, 1] == 0) & (coords[:, 3] == 1) & ~alone
    check("column depth: along a side wall it runs from 0 to 1", torch.allclose(depth[side], torch.arange(8.0) / 7))
    sparse = Sparse(coords, torch.zeros(len(cells), 8))
    many = multiview.ManyPictures(Flow(), "sided", ["front", "back"])
    out = many(sparse, None, pictures).feats[:, 0]
    check("sided: the front wall is the front picture's, the back wall the back's", bool((out[(y == 0) & ~alone] == 1.0).all()) and bool((out[(y == 7) & ~alone] == 3.0).all()), repr(out[:8]))
    check("sided: a lone voxel is shared", abs(float(out[alone]) - 2.0) < 1e-6)
    check("sided: the shares are worked out once a stage", many._sided is not None and many(sparse, None, pictures) is not None and many.step == 2)
    out = multiview.ManyPictures(Flow(), "sided", ["front", "back"])(dense, None, pictures)
    check("sided, before the shape is known: the grid's front half is the front's, its back half the back's", bool((out[:, :, :, :2] == 1.0).all()) and bool((out[:, :, :, -2:] == 3.0).all()) and out.shape == dense.shape)

    # weighed: each voxel listens most to the picture that has the most to say about it
    class Sees(torch.nn.Module):
        """The front picture (all 1s) has an answer for the front half only, the back picture (all 3s) for the back
        half only; where a picture sees nothing it answers as the empty picture does (0)."""

        def __init__(self):
            super().__init__()
            self.calls = []

        def forward(self, x_t, t, cond):
            which = float(cond.mean())
            self.calls.append(which)
            out = torch.zeros_like(x_t)
            if which == 1.0:
                out[:, :, :, :4] = 1.0
            elif which == 3.0:
                out[:, :, :, 4:] = 3.0
            return out

    sees = Sees()
    many = multiview.ManyPictures(sees, "weighed", ["front", "back"], weigh_steps=2)
    out = many(dense, torch.tensor([900.0]), pictures)
    check("weighed: each half takes the answer of the picture that sees it", bool((out[:, :, :, :4] == 1.0).all()) and bool((out[:, :, :, 4:] == 3.0).all()), repr(out[0, 0, 0, :, 0]))
    check("weighed: the no-picture answer is worked out once and handed to the guidance when it asks", sees.calls == [1.0, 3.0, 0.0] and bool((many(dense, torch.tensor([900.0]), empty) == 0).all()) and sees.calls == [1.0, 3.0, 0.0], repr(sees.calls))
    many(dense, torch.tensor([800.0]), pictures)
    many(dense.clone(), torch.tensor([800.0]), empty)      # another sample: not the kept answer, so the model is asked
    check("weighed: a different sample is not given a kept answer", sees.calls == [1.0, 3.0, 0.0, 1.0, 3.0, 0.0, 0.0], repr(sees.calls))
    many(dense, torch.tensor([700.0]), pictures)
    check("weighed: after the weighing steps the shares are settled and nothing more is asked", sees.calls[-2:] == [1.0, 3.0] and len(sees.calls) == 9, repr(sees.calls))
    probed = multiview.ManyPictures(Sees(), "multidiffusion", ["front", "back"], probe=True)
    probed(dense, torch.tensor([900.0]), pictures)
    check("the probe says where the back picture's say lies", probed.probe == [{"t": 900.0, "back_say": {"front": 0.0, "middle": 0.5, "back": 1.0}}], repr(probed.probe))
    # a picture that is loud everywhere must not win everywhere: each picture's say is set against its own average
    loud = multiview.ManyPictures(Flow(), "weighed", ["front", "left", "right"], sharpness=3.0, even=True)
    row = lambda *numbers: torch.tensor(numbers).reshape(1, 1, 1, 4, 1)   # noqa: E731
    loud._said = [row(10.0, 10.0, 10.0, 10.0), row(4.0, 1.0, 1.0, 1.0), row(1.0, 1.0, 1.0, 1.0)]
    shares = [share.flatten() for share in loud.shares(torch.zeros(1, 1, 1, 4, 1), 3)]
    check("weighed, evened: the picture that says more than its own usual wins that voxel, however loud another is everywhere",
          float(shares[1][0]) > 0.8 and float(shares[0][0]) < 0.1 and abs(float(shares[0][1]) - float(shares[2][1])) < 1e-6, repr([s.tolist() for s in shares]))
    check("weighed, evened: the shares of a voxel add up to one", bool(torch.allclose(sum(shares), torch.ones(4))))
    loud.even = False
    check("weighed, not evened: the loud picture wins every voxel", float(loud.shares(torch.zeros(1, 1, 1, 4, 1), 3)[0].min()) > 0.9)
    sparse_sees = multiview.ManyPictures(Flow(), "weighed", ["front", "back"])
    check("weighed works on a sparse sample", sparse_sees(sparse, None, pictures).feats.shape == sparse.feats.shape)

    # the samplers' own guidance, in miniature: the interval, the classifier-free guidance and its rescale, as
    # TRELLIS.2's FlowEulerGuidanceIntervalSampler does them (pipelines/samplers). The stand-in must leave all
    # of it alone: two copies of one picture have to give exactly what the one picture gives.
    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            torch.manual_seed(0)
            self.mix = torch.nn.Linear(5, 8)
            self.calls = 0

        def forward(self, x_t, t, cond):
            self.calls += 1
            push = self.mix(cond.mean(dim=1)).reshape(cond.shape[0], 8, 1, 1, 1)
            return torch.tanh(x_t * 0.7 + push) * (1.0 + t.reshape(-1, 1, 1, 1, 1) / 1000)

    def sampled(model, cond, neg_cond, steps=12, rescale_t=3.0, strength=7.5, interval=(0.6, 1.0), rescale=0.5, sigma_min=1e-5):
        def base(x_t, t, c):
            return model(x_t, torch.tensor([1000 * t] * x_t.shape[0], dtype=torch.float32), c)

        def to_x0(x_t, t, pred):
            return (1 - sigma_min) * x_t - (sigma_min + (1 - sigma_min) * t) * pred

        torch.manual_seed(42)
        sample = torch.randn(1, 8, 4, 4, 4)
        times = [rescale_t * (1 - i / steps) / (1 + (rescale_t - 1) * (1 - i / steps)) for i in range(steps + 1)]
        for t, t_prev in zip(times, times[1:]):
            if interval[0] <= t <= interval[1]:
                pos, neg = base(sample, t, cond), base(sample, t, neg_cond)
                pred = strength * pos + (1 - strength) * neg
                x0_pos, x0_cfg = to_x0(sample, t, pos), to_x0(sample, t, pred)
                scaled = x0_cfg * (x0_pos.std(dim=[1, 2, 3, 4], keepdim=True) / x0_cfg.std(dim=[1, 2, 3, 4], keepdim=True))
                x0 = rescale * scaled + (1 - rescale) * x0_cfg
                pred = ((1 - sigma_min) * sample - x0) / (sigma_min + (1 - sigma_min) * t)
            else:
                pred = base(sample, t, cond)
            sample = sample - (t - t_prev) * pred
        return sample

    with torch.no_grad():
        torch.manual_seed(1)
        front, back = torch.randn(1, 4, 5), torch.randn(1, 4, 5)
        none = torch.zeros(1, 4, 5)
        net = Net()
        alone = sampled(net, front, none)
        calls_alone = net.calls
        twice = torch.cat([front, front])
        for mode in multiview.MODES:
            same = sampled(multiview.ManyPictures(net, mode, ["front", "back"]), twice, none)
            # sided mixes with a share for each voxel (w * a + (1 - w) * a), which rounding keeps from being exact
            close = torch.allclose(same, alone, atol=1e-5) if mode == "sided" else torch.equal(same, alone)
            check(f"{mode}: two copies of one picture give {'what' if mode == 'sided' else 'exactly what'} one gives", close, f"most apart {float((same - alone).abs().max())}")
        both = torch.cat([front, back])
        net.calls = 0
        mixed = sampled(multiview.ManyPictures(net, "multidiffusion", ["front", "back"]), both, none)
        check("multidiffusion: one more model call a step for the second picture", net.calls == calls_alone + 12, f"{net.calls} against {calls_alone}")
        net.calls = 0
        sampled(multiview.ManyPictures(net, "weighed", ["front", "back"]), both, none)
        check("weighed costs no more model calls than multidiffusion while the guidance is on", net.calls == calls_alone + 12, f"{net.calls} against {calls_alone + 12}")
        check("two different pictures give something else", not torch.equal(mixed, alone))
        led = sampled(multiview.ManyPictures(net, "multidiffusion", ["front", "back"], front_first=12), both, none)
        check("front first for every step is the front picture alone", torch.equal(led, alone))

    # sample(): TRELLIS.2's run() for several pictures. A pretend pipeline records what each stage was given.
    class Pipe:
        def __init__(self):
            self.models = {name: Flow() for name in ("sparse_structure_flow_model", "shape_slat_flow_model_512", "shape_slat_flow_model_1024", "tex_slat_flow_model_512", "tex_slat_flow_model_1024")}
            self.seen = []
            self.read = []

        def get_cond(self, images, resolution):
            self.read.append(list(images))
            cond = torch.ones(len(images), 4, 5) * resolution
            return {"cond": cond, "neg_cond": torch.zeros_like(cond)}

        def stage(self, name, cond, *models):
            self.seen.append((name, tuple(cond["cond"].shape), tuple(cond["neg_cond"].shape), [type(m).__name__ for m in models], float(torch.rand(1))))
            for model in models:
                for _ in range(3):
                    model(dense, None, cond["cond"])
                    model(dense, None, cond["neg_cond"])

        def sample_sparse_structure(self, cond, resolution, num_samples, params):
            self.stage("structure", cond, self.models["sparse_structure_flow_model"])
            return "coords"

        def sample_shape_slat(self, cond, model, coords, params):
            self.stage("shape", cond, model)
            return "shape"

        def sample_shape_slat_cascade(self, lr_cond, cond, model_lr, model, lr_resolution, resolution, coords, params, max_num_tokens):
            self.stage("shape low", lr_cond, model_lr)
            self.stage("shape high", cond, model)
            return "shape", resolution

        def sample_tex_slat(self, cond, model, shape_slat, params):
            self.stage("paint", cond, model)
            return "paint"

    pipe, record = Pipe(), {}
    real = dict(pipe.models)
    out = multiview.sample(pipe, ["front", "back"], ["front", "back"], 42, "1024_cascade", "stochastic", front_first=1, record=record)
    check("cascade: structure, the low and high shape steps, then the paint, and the grid it ended on", [s[0] for s in pipe.seen] == ["structure", "shape low", "shape high", "paint"] and out == ("shape", "paint", 1024), repr(out))
    check("every stage sees every picture and ONE empty picture", all(s[1][0] == 2 and s[2][0] == 1 for s in pipe.seen))
    check("every stage's flow model is the stand-in", all(s[3] == ["ManyPictures"] for s in pipe.seen))
    check("the pipeline's own models are back in place afterwards", pipe.models == real)
    check("each stage counts its own steps from the start", record["steps"] == [3, 3, 3, 3] and record["looked_at"][1] == [[0], [0], [1]], repr(record))
    first_noise = pipe.seen[0][4]
    pipe2 = Pipe()
    multiview.sample(pipe2, ["front", "back"], ["front", "back"], 42, "512", "multidiffusion")
    check("the same seed starts from the same noise", pipe2.seen[0][4] == first_noise and [s[0] for s in pipe2.seen] == ["structure", "shape", "paint"])
    pipe4 = Pipe()
    multiview.sample(pipe4, ["front", "back"], ["front", "back"], 42, "1024_cascade", "weighed", shape_from="front")
    check("shape from the front: the shape stages get the pipeline's own models and the front picture alone, as a one-picture job does",
          [(s[0], s[1][0], s[3]) for s in pipe4.seen] == [("structure", 1, ["Flow"]), ("shape low", 1, ["Flow"]), ("shape high", 1, ["Flow"]), ("paint", 2, ["ManyPictures"])], repr([(s[0], s[1][0], s[3]) for s in pipe4.seen]))
    check("shape from the front starts from the same noise as every picture does", pipe4.seen[0][4] == first_noise)
    check("each picture is read on its own, as a one-picture job reads its picture", pipe4.read == [["front"], ["back"], ["front"], ["back"]], repr(pipe4.read))
    pipe5 = Pipe()
    multiview.sample(pipe5, ["front", "back"], ["front", "back"], 42, "1024_cascade", "weighed", shape_from="front_rough")
    check("rough shape from the front: only the first stage is a one-picture job's, the fine shape and the colours get every picture",
          [(s[0], s[1][0], s[3]) for s in pipe5.seen] == [("structure", 1, ["Flow"]), ("shape low", 2, ["ManyPictures"]), ("shape high", 2, ["ManyPictures"]), ("paint", 2, ["ManyPictures"])], repr([(s[0], s[1][0], s[3]) for s in pipe5.seen]))
    settled = multiview.ManyPictures.__init__
    seen_settings = []

    def spy(self, model, mode, views, front_first=0, front_weight=None, sharpness=1.0, weigh_steps=6, probe=False, even=False):
        seen_settings.append((sharpness, even))
        settled(self, model, mode, views, front_first, front_weight, sharpness, weigh_steps, probe, even)

    multiview.ManyPictures.__init__ = spy
    try:
        multiview.sample(Pipe(), ["front", "left", "right"], ["front", "left", "right"], 42, "1024_cascade", "weighed")
    finally:
        multiview.ManyPictures.__init__ = settled
    check("a job's weighing uses the settled sharpness, evened, for the shape and for the paint",
          seen_settings == [(multiview.SHAPE_SHARPNESS, True)] * 3 + [(multiview.PAINT_SHARPNESS, True)] and multiview.SHAPE_SHARPNESS == 3.0, repr(seen_settings))
    check("an unknown share for the front is refused", raises(lambda: multiview.sample(Pipe(), ["front", "back"], ["front", "back"], 42, "512", "weighed", shape_from="back")) is not None)
    pipe3 = Pipe()
    broken = raises(multiview.sample, pipe3, ["front", "back"], ["front", "back"], 42, "2048", "multidiffusion")
    check("an unknown setting is refused and leaves the pipeline as it was", broken is not None and pipe3.models["sparse_structure_flow_model"].__class__.__name__ == "Flow")


if __name__ == "__main__":
    test_send_again()
    test_kept_whole()
    test_job()
    if real_torch is None:
        print("NOTE no torch in this Python: the several-pictures arithmetic (worker/multiview.py) was not tried")
    else:
        test_multiview()
    total = PASSED[0] + len(FAILED)
    print(f"worker: {PASSED[0]} of {total} checks passed" + ("" if real_torch else " (job only: no torch here)") + (f"; FAILED: {', '.join(FAILED)}" if FAILED else ""))
    sys.exit(1 if FAILED else 0)
