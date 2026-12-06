"""Does a painted feature hold together, and is the ink where the model's is? A character's cards against the model
they were pictured from, over a sweep of its clips from all round, feature by feature.

    Blender -b --factory-startup -P scripts/impostor/judge_features.py -- <run> --out <folder> [--tag before]
        [--clips rom:0.5,screen-all:1.5] [--around 6] [--heights 5,25,45] [--part 0/3] [--model detailed]
        [--own-first off] [--fill 0] [--views 26] [--size 480x540] [--yardstick bold|comic]
        [--frames <worst.json> --sheet <out.png>]

judge_motion.py adds up a whole figure, and a figure can add up well with its one dial drawn twice. Seven times a
still looked mended and the next moment was not. So this one looks at single features over a sweep: every
--clips moment (clip:seconds between), from --around eyes round the figure at each of --heights degrees above
level, the first of them straight in front. For each it draws the model (judge_seams.Real, the comic way, with its
ink line) and the cards twice, in the comic look and in bold ink (the page's own arithmetic, impostor.py), and counts
in pixels of a 480 by 540 picture:

    yellow_extra    yellow the cards draw below the head more than two pixels from any yellow of the model's: a dial
                    drawn twice, or beside itself (a character with no yellow feature below its head scores nothing)
    yellow_missing  yellow of the model's there with none of the cards' within two pixels
    ink_trunk, ink_head, ink_belt, ink_limbs
                    bold ink's dark pixels, on the spine's and chest's cards, the head's, the hips' and the rest,
                    more than three pixels from any dark pixel of the model's: line where the model has none. The
                    model's dark pixels are its own dark places and bold ink's lines drawn on the model's own depth
                    by the rule the cards' are (Depth; --yardstick comic: the comic model's thin line only, as the
                    first sweep had it, when every thick line of bold ink counted as stray)
    ink_missing     the other way: pixels of the model's bold-ink lines with no dark pixel of the cards' within three

--part k/n does every n-th eye starting at the k-th, for running n of these side by side. Each writes
<out>/features[-tag][-k].json: every frame's row. merge() (below; `python3 judge_features.py merge <out> <tag>`,
no Blender) puts the parts together, prints the sums and writes worst[-tag].json: the ten worst frames by the dial
and the ten worst by the ink. --frames draws those frames again (cards in the comic look, cards in bold ink, the
model with bold ink's lines on it, and "Pixels, both" beside the comic cards, each cut close to the figure's trunk) into one --sheet to look at. Never touches an open Blender.
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import impostor  # noqa: E402

FOV, AWAY, AIM_UP = 30.0, 4.4, 0.95
INK_PARTS = {"head": "ink_head", "hips": "ink_belt", "spine": "ink_trunk", "chest": "ink_trunk", "neck": "ink_trunk"}
KEYS = ("yellow_extra", "yellow_missing", "ink_trunk", "ink_head", "ink_belt", "ink_limbs", "ink_missing")


def grow(mask, rounds):
    out = mask.copy()
    for _ in range(rounds):
        more = out.copy()
        more[1:] |= out[:-1]
        more[:-1] |= out[1:]
        more[:, 1:] |= out[:, :-1]
        more[:, :-1] |= out[:, 1:]
        out = more
    return out


def yellow(picture):
    r, g, b = (picture[..., k].astype(np.float32) for k in range(3))
    return (picture[..., 3] > 127) & (r > 100) & (g > 0.68 * r) & (g < 1.05 * r) & (b < 0.45 * r)


def dark(picture):
    return (picture[..., 3] > 127) & (picture[..., :3].max(axis=-1) < 80)


def bold(character, pose, eye):
    """The cards in bold ink, as the page draws them (judge_joints.draw_look, kept with which card each pixel is)."""
    who = np.zeros((eye.size[1], eye.size[0]), dtype=np.int32)
    picture, depth, _ = impostor.draw(character, pose, eye, line="off", who=who, paint=impostor.PAINTS["joe"])
    lines = impostor.bold_lines(depth, who, eye) & (who > 0)
    picture, depth, who, filled = impostor.crack_fill(picture, depth, who, impostor.bold_offsets())
    return impostor.with_lines(picture, lines & ~filled), who


class Depth:
    """How far off the real model is, pixel by pixel, so that bold ink's lines can be drawn on the model by the
    same rule as on the cards (impostor.bold_lines). The model is rendered once more with every material swapped
    for one that glows by its distance along the eye's line, one sample a pixel so no edge mixes two distances."""

    SPAN_M = 3.0  # distances from this much nearer than the hips to this much further are told apart

    def __init__(self, real):
        import bpy
        self.bpy, self.real = bpy, real
        mat = bpy.data.materials.new("how far")
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        cam, scale, glow, out = (tree.nodes.new(n) for n in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
        scale.clamp = True
        tree.links.new(cam.outputs["View Z Depth"], scale.inputs["Value"])
        tree.links.new(scale.outputs["Result"], glow.inputs["Color"])
        tree.links.new(glow.outputs[0], out.inputs["Surface"])
        self.mat, self.scale = mat, scale

    def draw(self, eye):
        """HxW metres in front of the eye (inf where the model is not), rows as Real.draw has them."""
        bpy, real = self.bpy, self.real
        scene, layer = real.scene, bpy.context.view_layer
        middle = float(np.linalg.norm(eye.at - real.frames["hips"][:3, 3]))
        lo, hi = middle - self.SPAN_M, middle + self.SPAN_M
        self.scale.inputs["From Min"].default_value, self.scale.inputs["From Max"].default_value = lo, hi
        kept = (scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.image_settings.color_depth)
        scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.image_settings.color_depth = 1, 0.01, "16"
        layer.material_override = self.mat
        try:
            got = real.draw(eye, 0.0, raw=True)
        finally:
            layer.material_override = None
            scene.eevee.taa_render_samples, scene.render.filter_size, scene.render.image_settings.color_depth = kept
        return np.where(got[..., 3] > 0.5, lo + got[..., 0] * (hi - lo), np.inf)


def eye_at(hips, around_deg, above_deg, size):
    a, e = math.radians(around_deg), math.radians(above_deg)
    aim = np.array([hips[0], AIM_UP, hips[2]])
    return impostor.Eye(aim + AWAY * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]), aim, FOV, size)


def measure(truth, comic, joe, who, names, head, model_ink=None, neck=None):
    row = dict.fromkeys(KEYS, 0)
    model, cards = yellow(truth) & ~head, yellow(comic) & ~head
    row["yellow_extra"] = int((cards & ~grow(model, 2)).sum())
    row["yellow_missing"] = int((model & ~grow(cards, 2)).sum())
    row["yellow_model"] = int(model.sum())
    # the yardstick is the model in bold ink too (its own dark places, and bold ink's lines drawn on its depth by
    # the rule the cards' are): against the comic model's thin line every thick line of bold ink counted as stray
    there = dark(truth) if model_ink is None else dark(truth) | model_ink
    stray = dark(joe) & ~grow(there, 3) & (truth[..., 3] > 127)
    if model_ink is not None:  # and the other way: the model's lines the cards leave out (a crease lost is a loss too)
        row["ink_missing"] = int((model_ink & ~grow(dark(joe), 3) & (joe[..., 3] > 127)).sum())
    part = np.where(who > 0, (who - 1) % impostor.PARTS_A_FIGURE, -1)
    for index, name in enumerate(names):
        mine = part == index % impostor.PARTS_A_FIGURE
        if neck is not None and index % impostor.PARTS_A_FIGURE == names.index("neck") % impostor.PARTS_A_FIGURE:
            # a hard neck's card is the seventeenth and its pixels carry the first card's number, the hips' (the
            # numbers go round at sixteen): the two are told apart by which of them the pixel is nearer
            mine = mine & (neck if name == "neck" else ~neck)
        row[INK_PARTS.get(name, "ink_limbs")] += int((stray & mine).sum())
    row["body"] = int((truth[..., 3] > 127).sum())
    return row, stray


def over_paper(picture):
    cover = picture[..., 3:4].astype(np.float32) / 255.0
    return np.round(picture[..., :3] * cover + np.array((250, 248, 245), dtype=np.float32) * (1.0 - cover)).astype(np.uint8)


def merge(out, tag):
    rows = []
    for name in sorted(os.listdir(out)):
        if name.startswith("features%s" % (tag and "-" + tag)) and name.endswith(".json") and name[len("features%s" % (tag and "-" + tag)):-5].lstrip("-").isdigit():
            with open(os.path.join(out, name)) as f:
                rows += json.load(f)["rows"]
    if not rows:
        raise SystemExit("no features%s-<k>.json in %s" % (tag and "-" + tag, out))
    ink = lambda r: r["ink_trunk"] + r["ink_head"] + r["ink_belt"]
    said = {"frames": len(rows), **{k: {"mean": round(float(np.mean([r[k] for r in rows])), 2), "worst": int(max(r[k] for r in rows)), "frames_over_20": int(sum(r[k] > 20 for r in rows))} for k in KEYS}}
    said["dial_seen_in"] = int(sum(r["yellow_model"] > 40 for r in rows))
    worst = {"dial": sorted(rows, key=lambda r: -(r["yellow_extra"] + r["yellow_missing"]))[:10], "ink": sorted(rows, key=ink, reverse=True)[:10]}
    with open(os.path.join(out, "features%s.json" % (tag and "-" + tag)), "w") as f:
        json.dump({"sums": said, "rows": rows}, f)
    with open(os.path.join(out, "worst%s.json" % (tag and "-" + tag)), "w") as f:
        json.dump(worst, f, indent=1)
    print("FEATURES %s|%d frames, the dial in %d: yellow beside the dial %.1f px a frame (worst %d, over 20 px in %d frames); dial missing %.1f (worst %d); bold ink where the model has none: trunk %.1f (worst %d), head %.1f (%d), belt %.1f (%d), limbs %.1f (%d); the model's lines left out %.1f (%d)" % (
        tag or "-", len(rows), said["dial_seen_in"], said["yellow_extra"]["mean"], said["yellow_extra"]["worst"], said["yellow_extra"]["frames_over_20"], said["yellow_missing"]["mean"], said["yellow_missing"]["worst"],
        said["ink_trunk"]["mean"], said["ink_trunk"]["worst"], said["ink_head"]["mean"], said["ink_head"]["worst"], said["ink_belt"]["mean"], said["ink_belt"]["worst"], said["ink_limbs"]["mean"], said["ink_limbs"]["worst"], said["ink_missing"]["mean"], said["ink_missing"]["worst"]))
    for kind in ("dial", "ink"):
        for r in worst[kind]:
            print("FEATURES %s|worst %s: %s at %.2f s from %d round, %d up: yellow beside %d, missing %d; ink trunk %d, head %d, belt %d" % (tag or "-", kind, r["clip"], r["t"], r["around"], r["above"], r["yellow_extra"], r["yellow_missing"], r["ink_trunk"], r["ink_head"], r["ink_belt"]))
    return said


def main():
    import judge_seams  # the real model in a background Blender (needs bpy)
    args = sys.argv[sys.argv.index("--") + 1:]
    flag = lambda name, default: args[args.index(name) + 1] if name in args else default
    run = os.path.abspath(args[0])
    out = os.path.abspath(flag("--out", "evidence/features"))
    os.makedirs(out, exist_ok=True)
    tag, model = flag("--tag", ""), flag("--model", "detailed")
    size = tuple(int(v) for v in flag("--size", "480x540").split("x"))
    profiles = os.path.join(run, "profiles")
    impostor.OWN_FIRST = flag("--own-first", "on") != "off"
    impostor.AROUND = int(flag("--fill", str(impostor.AROUND)))
    folder = lambda look: next(os.path.join(profiles, "%s-impostor-%s" % (model, n)) for n in ("%s-layered-necked" % look, "%s-necked" % look, "%s-joined" % look) if os.path.isfile(os.path.join(profiles, "%s-impostor-%s" % (model, n), "impostor.json")))
    comic, joe = impostor.Character(folder("comic"), flag("--views", None)), impostor.Character(folder("joe"), flag("--views", None))
    card = comic.card
    names = [p["name"] for p in card["parts"]]
    head_part = next((p for p in card["parts"] if p["name"] == "head"), None)
    real = judge_seams.Real(os.path.join(profiles, card["source"]), card, pieces=False)
    far = Depth(real) if flag("--yardstick", "bold") == "bold" else None
    small = None  # the cards "Pixels, both" reads, for the sheet of worst frames only
    ys, xs = np.mgrid[0:size[1], 0:size[0]]

    def frame(clip_pose, around, above):
        eye = eye_at(clip_pose["hips"][:3, 3], around, above, size)
        real.pose(clip_pose)
        truth = real.draw(eye, card.get("ink_m", 0.014))
        cards = impostor.draw(comic, clip_pose, eye)[0]
        inked, who = bold(joe, clip_pose, eye)
        head = np.zeros((size[1], size[0]), dtype=bool)
        if head_part is not None and head_part["bone"] in clip_pose:
            bone = np.asarray(clip_pose[head_part["bone"]], dtype=np.float64)
            middle = bone[:3, 3] + bone[:3, :3] @ np.asarray(head_part["center"], dtype=np.float64)
            at, _ = eye.to_pixels(middle[None])
            head = (xs + 0.5 - at[0][0]) ** 2 + (ys + 0.5 - at[0][1]) ** 2 < (head_part.get("reach_m", 0.3) / eye.m_per_px(middle)) ** 2
        model_ink = None
        if far is not None:
            off = far.draw(eye)
            model_ink = impostor.bold_lines(off, None, eye) & np.isfinite(off)
            truth = impostor.with_lines(truth, model_ink)
            if "--show-ink" in args:  # (for looking at the yardstick itself: the model's lines alone, black on white)
                truth = np.where(model_ink[..., None], np.array((0, 0, 0, 255), dtype=np.uint8), np.where(np.isfinite(off)[..., None], np.array((255, 255, 255, 255), dtype=np.uint8), np.array((200, 220, 255, 255), dtype=np.uint8))).astype(np.uint8)
        neck = None
        if "neck" in names and "neck" in clip_pose:
            at, _ = eye.to_pixels(np.array([clip_pose["neck"][:3, 3], clip_pose["hips"][:3, 3]]))
            neck = (xs + 0.5 - at[0][0]) ** 2 + (ys + 0.5 - at[0][1]) ** 2 < (xs + 0.5 - at[1][0]) ** 2 + (ys + 0.5 - at[1][1]) ** 2
        row, stray = measure(truth, cards, inked, who, names, head, model_ink, neck)
        return row, truth, cards, inked, stray, eye

    clips = {}
    glb = lambda clip: impostor.Glb(os.path.join(profiles, "%s-%s.glb" % (card.get("plays") or model, clip)))
    if "--frames" in args:  # the worst frames again, as one sheet to look at
        with open(flag("--frames", "")) as f:
            wanted = json.load(f)
        wanted = wanted["dial"] + wanted["ink"] if isinstance(wanted, dict) else wanted
        tiles = []
        import judge_joints
        pixel_folder = next((os.path.join(profiles, "%s-impostor-%s" % (model, n)) for n in ("pixel-clear-layered-necked", "pixel-clear-necked", "pixel-clear") if os.path.isfile(os.path.join(profiles, "%s-impostor-%s" % (model, n), "impostor.json"))), None)
        small = impostor.Character(pixel_folder, flag("--views", None)) if pixel_folder else None
        for r in wanted:
            clips.setdefault(r["clip"], glb(r["clip"]))
            pose = clips[r["clip"]].pose(r["t"])
            row, truth, cards, inked, stray, eye = frame(pose, r["around"], r["above"])
            # cut to the trunk: from the hips to the top of the head
            at, _ = eye.to_pixels(np.array([pose["hips"][:3, 3], pose[head_part["bone"]][:3, 3] + np.array([0.0, 0.35, 0.0])]))
            cx, y0, y1 = int(at[0][0]), max(0, int(at[0][1]) - 40), min(size[1], int(at[1][1]))
            x0, x1 = max(0, cx - 110), min(size[0], cx + 110)
            marked = over_paper(inked)
            marked[stray] = (230, 0, 160)
            cut = lambda picture: picture[y0:y1, x0:x1]
            both = []
            if small is not None:  # "Pixels, both", as the page draws it, brought to this picture's size
                got = judge_joints.draw_look(small, pose, eye, "pixel-both")
                ys_, xs_ = (np.arange(size[1]) * got.shape[0]) // size[1], (np.arange(size[0]) * got.shape[1]) // size[0]
                both = [cut(over_paper(got[ys_][:, xs_]))]
            tile = np.concatenate([cut(over_paper(cards))] + both + [cut(over_paper(inked)), cut(marked), cut(over_paper(truth))], axis=1)
            tiles.append(tile)
            print("FEATURES tile %s %.2f s %d round %d up: yellow beside %d, missing %d; ink trunk %d head %d belt %d lost %d" % (r["clip"], r["t"], r["around"], r["above"], row["yellow_extra"], row["yellow_missing"], row["ink_trunk"], row["ink_head"], row["ink_belt"], row["ink_missing"]), flush=True)
        tall, wide = max(t.shape[0] for t in tiles), max(t.shape[1] for t in tiles)
        cols = 2
        sheet = np.full((tall * ((len(tiles) + cols - 1) // cols), wide * cols + 8 * (cols - 1), 3), 255, dtype=np.uint8)
        for i, t in enumerate(tiles):
            y, x = (len(tiles) - 1 - i) // cols if False else i // cols, i % cols
            sheet[y * tall:y * tall + t.shape[0], x * (wide + 8):x * (wide + 8) + t.shape[1]] = t[::-1]
        impostor.write_png(flag("--sheet", os.path.join(out, "worst%s.png" % (tag and "-" + tag))), sheet[::-1])
        return

    part, parts = (int(v) for v in flag("--part", "0/1").split("/"))
    eyes = [(360.0 * k / int(flag("--around", "6")), float(h)) for h in flag("--heights", "5,25,45").split(",") for k in range(int(flag("--around", "6")))][part::parts]
    rows = []
    for item in flag("--clips", "rom:0.5,screen-all:1.5").split(","):
        clip, every = item.split(":")
        path = os.path.join(profiles, "%s-%s.glb" % (card.get("plays") or model, clip))
        if not os.path.isfile(path):
            continue
        motion = impostor.Glb(path)
        for t in np.arange(0.0, motion.seconds, float(every)):
            pose = motion.pose(float(t))
            for around, above in eyes:
                row = frame(pose, around, above)[0]
                rows.append(dict(row, clip=clip, t=round(float(t), 2), around=int(around), above=int(above)))
        print("FEATURES %s: %d frames so far" % (clip, len(rows)), flush=True)
    with open(os.path.join(out, "features%s-%d.json" % (tag and "-" + tag, part)), "w") as f:
        json.dump({"run": os.path.basename(run), "rows": rows}, f)
    print("RESULT " + json.dumps({"frames": len(rows)}))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "merge":
        merge(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        main()
