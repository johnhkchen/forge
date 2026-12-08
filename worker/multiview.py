"""Several pictures of one object into TRELLIS.2: the front, and the sides the front picture cannot show.

TRELLIS.2 takes one picture and invents every side that picture hides. TRELLIS v1 had run_multi_image for this
(trellis/pipelines/trellis_image_to_3d.py: inject_sampler_multi_image); TRELLIS.2 dropped it. This is that method
brought over to TRELLIS.2's three sampling stages (the sparse structure, the shape latent with its low and high
steps in a cascade, and the texture latent), with some things v1 did not have.

How the pictures are combined at each sampling step (`mode`):

    multidiffusion   every step asks the flow model once per picture and takes the mean of the answers, then
                     applies the guidance as usual against the one empty picture. v1's "multidiffusion".
    stochastic       every step looks at one picture, in turn: front, back, front, back ... v1's "stochastic".
    sided            for a front and a back picture taken straight on: each voxel listens to the picture that
                     can see it. A voxel at the front of its column (a line through the object from front to
                     back) takes the front picture's answer, one at the back takes the back picture's, and the
                     ones between are blended. New here.
    weighed          each voxel listens most to the picture that has the most to say about it. A picture that
                     shows a part of the object gives a definite answer there; a picture that cannot see it
                     gives a vaguer guess, nearer to what the model says with no picture at all. So the distance
                     between a picture's answer and the no-picture answer, voxel by voxel, measures how much
                     that picture says about that voxel. Each picture's say is set against its own average (a
                     picture that is loud everywhere must not win everywhere, only where it says more than it
                     usually does), and the voxel then goes mostly to the picture that says most. It needs no
                     idea of where each camera stood, so it works for pictures from any side. New here.

`front_first` (new here): the first so-many steps of every stage look at the front picture alone. At the start
a sample is all noise, each picture's answer is a guess with its own idea of which way the object faces, and
mixing two such guesses waters both down. A few steps with the front alone settle the pose and the main
features; from then on the other pictures find their own place against what is already there.

`shape_from` (new here): how much of the shape the front picture decides alone (see sample()). TRELLIS.2 has no
camera input: it works out for itself which way an object faces from what a picture shows. A figure's back
view shows a back, and is read as one. A hut's blank walls could be any of its walls, and two pictures read as
facing different ways each cut their own openings into the rough shape: the trials of 2026-12-08 got a second
window on the far gable of a kiosk every time more than one picture shaped it. With the rough shape taken from
the front alone that cannot happen, and the other pictures still decide the fine surface and the colours of
the sides they show.

It works by standing a wrapper where the flow model stands. The samplers' own guidance code (the interval, the
classifier-free guidance, its rescale) is left exactly as it is: it asks "the model" for the pictures' answer
and for the empty picture's answer, and the wrapper answers the first from several pictures.

What a second picture cannot do: say where its camera stood. Every picture comes with the model's own guesses
about the sides it does not show, and no way of combining answers can tell a guess from a sighting for
certain. Pictures that each show something the front also shows (a quarter turn, so one wall is shared) are
read the right way round far more often than a picture of the far side alone.
"""
from __future__ import annotations

import contextlib

import torch
import torch.nn as nn

MODES = ("multidiffusion", "stochastic", "sided", "weighed")
SHAPE_FROM = ("all", "front_rough", "front")
WEIGH_STEPS = 6   # weighed: how many opening steps of a stage the weighing goes on for; after that it is settled
# weighed: how strongly the picture with the most to say wins. 1 mixes the answers in proportion to their say;
# higher gives more of each voxel to the one picture that says most. And whether each picture's say is first set
# against that picture's own average. Settled on the framed kiosk from three pictures, 2026-12-08
# (evidence/overnight-2026-12-07): at 1 it came back with a second window on its far gable; at 3 with one
# window but the real door washed pale, the say taken as it comes; at 3 with the say evened it came back right,
# one window, one door in its own orange, two blank walls.
SHAPE_SHARPNESS = 3.0
PAINT_SHARPNESS = 3.0
EVEN = True
VIEWS = ("front", "back", "left", "right")


def smoothstep(x: torch.Tensor, low: float, high: float) -> torch.Tensor:
    t = ((x - low) / (high - low)).clamp(0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def column_depth(coords: torch.Tensor) -> torch.Tensor:
    """For each voxel (rows of batch, x, y, z), how far back it sits in its own column: 0 for the voxel nearest
    the front (-y, where TRELLIS.2 puts an object's front), 1 for the one nearest the back, 0.5 for a voxel
    alone in its column (both pictures can see it). A column is every voxel with the same x and z."""
    x, y, z = coords[:, 1].long(), coords[:, 2].float(), coords[:, 3].long()
    _, column = torch.unique(x * 65536 + z, return_inverse=True)
    count = int(column.max().item()) + 1 if column.numel() else 0
    low = torch.full((count,), float("inf"), device=y.device).scatter_reduce(0, column, y, "amin")
    high = torch.full((count,), float("-inf"), device=y.device).scatter_reduce(0, column, y, "amax")
    span = (high - low)[column]
    depth = (y - low[column]) / span.clamp(min=1.0)
    return torch.where(span > 0, depth, torch.full_like(depth, 0.5))


class ManyPictures(nn.Module):
    """Stands where a flow model stands in a sampler and answers for several pictures.

    The sampler calls it as model(x_t, t, cond, **kwargs). `cond` is either the pictures' features, one row a
    picture (asked for exactly once a step), or the empty picture's single row (the other side of the
    guidance), which goes straight through."""

    def __init__(self, model: nn.Module, mode: str, views: list[str], front_first: int = 0, front_weight: float | None = None,
                 sharpness: float = 1.0, weigh_steps: int = WEIGH_STEPS, probe: bool = False, even: bool = False):
        super().__init__()
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.model = model
        self.mode = mode
        self.views = list(views)
        self.front_first = int(front_first)
        self.front_weight = front_weight
        self.sharpness = float(sharpness)
        self.even = bool(even)
        self.weigh_steps = int(weigh_steps)
        self.step = 0
        self.used = []          # which pictures each step looked at, for the record
        self._sided = None      # the back picture's share for each voxel, worked out once a stage
        self._said = None       # weighed: how much each picture has said about each voxel so far
        self._empty = None      # weighed: the no-picture answer already worked out for this step
        self.probe = [] if probe else None

    def __getattr__(self, name):
        # in_channels, resolution and the like are the wrapped model's
        try:
            return super().__getattr__(name)
        except AttributeError:
            return getattr(super().__getattr__("model"), name)

    def forward(self, x_t, t, cond, **kwargs):
        count = cond.shape[0]
        if count == 1:
            kept, self._empty = self._empty, None
            if kept is not None and kept[0] is x_t:
                return kept[1]   # the guidance asks for the no-picture answer right after: it is already worked out
            return self.model(x_t, t, cond, **kwargs)
        step, self.step = self.step, self.step + 1
        if step < self.front_first:
            self.used.append([0])
            return self.model(x_t, t, cond[:1], **kwargs)
        if self.mode == "stochastic":
            turn = (step - self.front_first) % count
            self.used.append([turn])
            return self.model(x_t, t, cond[turn:turn + 1], **kwargs)
        self.used.append(list(range(count)))
        answers = [self.model(x_t, t, cond[i:i + 1], **kwargs) for i in range(count)]
        if self.mode == "weighed" or self.probe is not None:
            self.weigh(x_t, t, cond, answers, kwargs, step)
        return blend(answers, self.shares(x_t, count))

    def weigh(self, x_t, t, cond, answers: list, kwargs: dict, step: int) -> None:
        """Adds this step to what each picture has said about each voxel: the squared distance between its
        answer and the no-picture answer. Done for the opening steps of a stage, where the sample is still
        mostly noise and a picture that cannot see a voxel has nothing definite to say about it."""
        if step - self.front_first >= self.weigh_steps and self.probe is None:
            return
        empty = self.model(x_t, t, torch.zeros_like(cond[:1]), **kwargs)
        self._empty = (x_t, empty)
        nothing = values(empty)
        said = [(values(answer) - nothing).float().pow(2).sum(dim=1, keepdim=True) for answer in answers]
        if step - self.front_first < self.weigh_steps:
            self._said = said if self._said is None else [a + b for a, b in zip(self._said, said)]
        if self.probe is not None:
            self.probe.append(probe_step(x_t, float(t.flatten()[0]), said, self.views))

    def shares(self, x_t, count: int) -> list:
        """Each picture's share of the answer: a number each, or a number for every voxel."""
        if self.mode == "sided":
            if self._sided is None:
                self._sided = back_share(x_t)
            back = self.views.index("back")
            return [self._sided if i == back else 1.0 - self._sided for i in range(count)]
        if self.mode == "weighed":
            # each picture's say is set against its own average first: a picture that is loud everywhere (a
            # confident guess is as loud as a sighting) must not win everywhere, only where it says more than usual
            even = [said / said.mean().clamp(min=1e-20) for said in self._said] if self.even else self._said
            loud = [said.clamp(min=1e-20).pow(self.sharpness) for said in even]
            total = sum(loud)
            return [(one / total).to(values(x_t).dtype) for one in loud]
        if self.front_weight is not None and count > 1:
            rest = (1.0 - self.front_weight) / (count - 1)
            return [self.front_weight] + [rest] * (count - 1)
        return [1.0 / count] * count


def values(sample):
    """A sample's numbers: a SparseTensor's rows, or a plain tensor as it is."""
    return sample.feats if hasattr(sample, "feats") else sample


def probe_step(x_t, t: float, said: list, views: list) -> dict:
    """For the record of a trial: how the pictures' say is spread from the front of the object to the back at
    one step. `back_say` is the last picture's part of everything said, averaged over the voxels at the front
    of their columns, in the middle, and at the back. If a picture knows most about the side it shows, the
    back picture's part is small at the front and large at the back."""
    last = said[-1] / sum(said).clamp(min=1e-20)
    if hasattr(x_t, "coords"):
        depth = column_depth(x_t.coords)
        last = last.flatten()
    else:
        size = x_t.shape[3]
        depth = ((torch.arange(size, device=x_t.device, dtype=torch.float32) + 0.5) / size).reshape(1, 1, 1, size, 1).expand_as(last).flatten()
        last = last.flatten()

    def mean(mask):
        return round(float(last[mask].mean()), 3) if bool(mask.any()) else None

    return {"t": round(t, 1), "back_say": {"front": mean(depth < 0.25), "middle": mean((depth >= 0.25) & (depth <= 0.75)), "back": mean(depth > 0.75)}}


def back_share(x_t) -> torch.Tensor:
    """The back picture's share for each voxel of a sample, shaped to multiply the model's answer.

    A sparse sample (the shape and texture latents) knows where the object is, so each voxel is placed in its
    own front-to-back column. The dense sample of the sparse-structure stage does not know yet; the object will
    be centred in the grid, so the front half of the grid is the front picture's and the back half the back's,
    blended across the middle."""
    if hasattr(x_t, "coords"):
        return smoothstep(column_depth(x_t.coords), 0.25, 0.75).unsqueeze(1).to(x_t.feats.dtype)
    size = x_t.shape[3]
    y = (torch.arange(size, device=x_t.device, dtype=torch.float32) + 0.5) / size
    return smoothstep(y, 0.35, 0.65).reshape(1, 1, 1, size, 1).to(x_t.dtype)


def blend(answers: list, shares: list):
    """The pictures' answers mixed by their shares. Works on a plain tensor and on TRELLIS.2's SparseTensor
    (whose rows are the same voxels in the same order in every answer)."""
    if hasattr(answers[0], "feats"):
        feats = sum(share * answer.feats for share, answer in zip(shares, answers))
        return answers[0].replace(feats)
    return sum(share * answer for share, answer in zip(shares, answers))


@contextlib.contextmanager
def standing_in(models: dict, name: str, stand_in):
    """Puts a stand-in under a model's name in the pipeline's table for one stage (the sparse-structure stage
    looks its flow model up by name), and puts the model back whatever happens."""
    real = models[name]
    models[name] = stand_in
    try:
        yield stand_in
    finally:
        models[name] = real


def features(pipe, images: list, resolution: int) -> dict:
    """The pictures' features, one row a picture, and ONE empty picture for the guidance to push away from.

    Each picture is read on its own, the way a one-picture job reads its picture, so the front's row is exactly
    what a one-picture job would work from. Read together in one batch the rows come out a hair different, and
    a hair is enough to change which voxels end up filled, and with them the noise every later stage starts
    from: a trial that read them together gave a conductor 2% wider than the one-picture one for the same seed."""
    rows = [pipe.get_cond([image], resolution)["cond"] for image in images]
    cond = torch.cat(rows, dim=0)
    return {"cond": cond, "neg_cond": torch.zeros_like(cond[:1])}


def front_alone(cond: dict) -> dict:
    """The same features with only the front picture's row: what a one-picture job gives the samplers."""
    return {"cond": cond["cond"][:1], "neg_cond": cond["neg_cond"][:1]}


@torch.no_grad()
def sample(pipe, images: list, views: list[str], seed: int, pipeline_type: str, mode: str, front_first: int = 0,
           front_weight: float | None = None, max_num_tokens: int = 49152, record: dict | None = None,
           shape_from: str = "all", sharpness: float | None = None, paint_sharpness: float | None = None,
           weigh_steps: int = WEIGH_STEPS, probe: bool = False, even: bool = EVEN):
    """Trellis2ImageTo3DPipeline.run for several pictures, up to the latents: the same stages in the same order
    with the same noise for a seed, each flow model answering through ManyPictures. `images` are already
    prepared (background gone, cropped), the front first. Returns (shape_slat, tex_slat, resolution), ready
    for decode_latent.

    shape_from says how much of the shape the front picture decides alone:
      "all"          nothing: every stage listens to every picture.
      "front_rough"  the rough shape (which parts of space are filled: the outline, the limbs, an opening as
                     big as a window) is worked out from the front alone, exactly as a one-picture job works
                     it out, so another picture cannot add a part. The fine surface and the colours listen to
                     every picture.
      "front"        the whole shape, rough and fine: the same shape as a one-picture job for the seed. Only the
                     colours listen to every picture."""
    def many(model, sharp=None):
        sharp = (SHAPE_SHARPNESS if sharpness is None else sharpness) if sharp is None else sharp
        stand_in = ManyPictures(model, mode, views, front_first, front_weight, sharp, weigh_steps, probe, even)
        stand_ins.append(stand_in)
        return stand_in

    def painter(model):
        return many(model, PAINT_SHARPNESS if paint_sharpness is None else paint_sharpness)

    if shape_from not in SHAPE_FROM:
        raise ValueError(f"shape_from must be one of {SHAPE_FROM}; got {shape_from!r}")
    stand_ins = []
    models = pipe.models
    torch.manual_seed(seed)
    cond_512 = features(pipe, images, 512)
    cond_1024 = features(pipe, images, 1024) if pipeline_type != "512" else None
    def plain(model):
        return model

    # where the front decides alone, the sampler gets the front's features and the pipeline's own flow model: a one-picture job
    rough_512, rougher = (cond_512, many) if shape_from == "all" else (front_alone(cond_512), plain)
    if shape_from == "front":
        shape_512, shape_1024 = front_alone(cond_512), front_alone(cond_1024) if cond_1024 is not None else None
        shaper = plain
    else:
        shape_512, shape_1024, shaper = cond_512, cond_1024, many
    ss_res = {"512": 32, "1024": 64, "1024_cascade": 32, "1536_cascade": 32}[pipeline_type]
    with standing_in(models, "sparse_structure_flow_model", rougher(models["sparse_structure_flow_model"])):
        coords = pipe.sample_sparse_structure(rough_512, ss_res, 1, {})
    if pipeline_type == "512":
        shape_slat = pipe.sample_shape_slat(shape_512, shaper(models["shape_slat_flow_model_512"]), coords, {})
        tex_slat = pipe.sample_tex_slat(cond_512, painter(models["tex_slat_flow_model_512"]), shape_slat, {})
        res = 512
    elif pipeline_type == "1024":
        shape_slat = pipe.sample_shape_slat(shape_1024, shaper(models["shape_slat_flow_model_1024"]), coords, {})
        tex_slat = pipe.sample_tex_slat(cond_1024, painter(models["tex_slat_flow_model_1024"]), shape_slat, {})
        res = 1024
    elif pipeline_type in ("1024_cascade", "1536_cascade"):
        shape_slat, res = pipe.sample_shape_slat_cascade(
            shape_512, shape_1024,
            shaper(models["shape_slat_flow_model_512"]), shaper(models["shape_slat_flow_model_1024"]),
            512, 1024 if pipeline_type == "1024_cascade" else 1536,
            coords, {}, max_num_tokens,
        )
        tex_slat = pipe.sample_tex_slat(cond_1024, painter(models["tex_slat_flow_model_1024"]), shape_slat, {})
    else:
        raise ValueError(f"Invalid pipeline type: {pipeline_type}")
    if record is not None:
        record["steps"] = [len(s.used) for s in stand_ins]
        record["looked_at"] = [s.used for s in stand_ins]
        if probe:
            record["probe"] = [s.probe for s in stand_ins]
    return shape_slat, tex_slat, res
