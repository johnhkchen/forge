"""Does a character drawn as cards hold together while it moves? The whole figure, through a clip, against the
real model those cards were pictured from.

    Blender -b --factory-startup -P scripts/impostor/judge_motion.py -- <run> --out <folder> [--tag before]
        [--clips rom,screen-reach-up] [--sheets comic-layered-necked] [--model detailed] [--eyes front,quarter]
        [--every 0.5] [--stills worst|2.0,3.0] [--only chest,upper_arm_r] [--views 62] [--no-depth] [--around 2]

judge_joints.py and judge_seams.py look closely at the joints, in the crew's dance. Neither says what a part's
card does a long way from where it was cut: an arm raised across the face, a bow, a kick. A card is a picture of
one part as it stood when it was cut, and whatever else was in that picture (a strip of the chest next to the
shoulder) goes wherever the arm goes. This judge plays one of the character's own clips (<run>/profiles/
<plays>-<clip>.glb: the warm-up, a screen test), and every --every seconds draws the figure twice from the same
eye, in the comic look: the cards, by impostor.py (the page's own arithmetic), pieces of the model in the joints
and all; and the model the cards were pictured from, posed by the same bones. Then, as shares of the real model's
body in the picture:

    bare    body the cards leave uncovered
    over    what the cards draw outside the body (a scrap carried off by a limb, a ragged edge)
    wrong   body both cover, where the cards' colour is far from the model's (60 of 255, both blurred a little so
            a line a pixel off is not counted): one part's scrap lying on another, a smear
    torn    the three together: how much of the figure is not right

and `outline` (how much of the two outlines is shared: 1 is the same shape). Each is given as the middle frame's,
the mean and the worst frame's, with the moment of the worst. --stills worst writes the worst frame of every clip
and eye as cards, model, and where they differ (bare red, over blue, wrong grey); --stills 2.0,3.0 those moments.
--only draws just those parts' cards (and the model whole): what one card holds. To tell causes apart: --views
reads another of the sheet's view sets, --no-depth lays every picture flat on its card, and --around draws that
many of the next directions round behind the nearest (impostor.py: AROUND).

Writes <out>/motion[-tag].json. Never touches an open Blender.
"""

import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import impostor  # noqa: E402

SIZE = (480, 540)
FOV = 30.0
AWAY = 4.4      # how far the eye stands from the character (m), as judge_impostor.py has it
AIM_UP = 0.95
EYES = {"front": (0.0, 5.0), "quarter": (35.0, 12.0), "other": (-35.0, 12.0), "side": (90.0, 5.0), "back": (160.0, 10.0), "high": (35.0, 45.0)}
FAR = 60        # colours this far apart (of 255, the channel that differs most) are not the same thing
PAPER = (250, 248, 245)


def eye_for(name, hips):
    around, above = EYES[name]
    a, e = math.radians(around), math.radians(above)
    aim = np.array([hips[0], AIM_UP, hips[2]])
    return impostor.Eye(aim + AWAY * np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]), aim, FOV, SIZE)


def soft(picture):
    """A picture's colours, each pixel the mean of the three by three round it."""
    p = picture.astype(np.float32)
    out = np.zeros_like(p)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out += np.roll(np.roll(p, dy, axis=0), dx, axis=1)
    return out / 9.0


def compare(real, cards):
    """(the numbers for one frame, the picture of where the two differ)."""
    a, b = real[..., 3] > 127, cards[..., 3] > 127
    both = a & b
    apart = np.abs(soft(real[..., :3]) - soft(cards[..., :3])).max(axis=-1)
    wrong = both & (apart > FAR)
    body = max(1, int(a.sum()))
    row = {"bare": 100.0 * (a & ~b).sum() / body, "over": 100.0 * (b & ~a).sum() / body, "wrong": 100.0 * wrong.sum() / body,
           "outline": float(both.sum()) / max(1, int((a | b).sum()))}
    row["torn"] = row["bare"] + row["over"] + row["wrong"]
    differ = np.empty(a.shape + (3,), dtype=np.uint8)
    differ[:] = PAPER
    differ[both] = (232, 228, 222)
    differ[wrong] = (120, 116, 110)
    differ[a & ~b] = (200, 60, 50)
    differ[b & ~a] = (68, 103, 155)
    return row, differ


def over_paper(picture):
    cover = picture[..., 3:4].astype(np.float32) / 255.0
    return np.round(picture[..., :3] * cover + np.array(PAPER, dtype=np.float32) * (1.0 - cover)).astype(np.uint8)


def main():
    import judge_seams  # the real model in a background Blender (needs bpy)
    args = sys.argv[sys.argv.index("--") + 1:]
    flag = lambda name, default: args[args.index(name) + 1] if name in args else default
    run = os.path.abspath(args[0])
    out = os.path.abspath(flag("--out", "evidence/motion"))
    os.makedirs(out, exist_ok=True)
    tag, model = flag("--tag", ""), flag("--model", "detailed")
    profiles = os.path.join(run, "profiles")
    # the cards the pages read (gallery/looks.js: bakedFor), unless told: layered with a neck, a neck, or as they were cut
    sheets = flag("--sheets", next((n for n in ("comic-layered-necked", "comic-necked") if os.path.isfile(os.path.join(profiles, "%s-impostor-%s" % (model, n), "impostor.json"))), "comic-joined"))
    folder = os.path.join(profiles, "%s-impostor-%s" % (model, sheets))
    clips, eyes = flag("--clips", "rom").split(","), flag("--eyes", "front,quarter").split(",")
    every = float(flag("--every", "0.5"))
    stills = flag("--stills", "")
    only = flag("--only", "").split(",") if flag("--only", "") else None
    relief = "--no-depth" not in args                             # to try: every picture laid flat on its card
    impostor.AROUND = int(flag("--around", str(impostor.AROUND)))  # to try: the next directions round drawn behind the nearest
    character = impostor.Character(folder, flag("--views", None))  # to try: another of the sheet's view sets
    card = character.card
    real = judge_seams.Real(os.path.join(profiles, card["source"]), card, pieces=False)
    report = {"run": os.path.basename(run), "folder": os.path.basename(folder), "size": list(SIZE), "every_s": every, "clips": {}}
    began = time.time()
    everything = []
    for clip in clips:
        if not os.path.isfile(os.path.join(profiles, "%s-%s.glb" % (card.get("plays") or model, clip))):
            print("MOTION %s|not one of this character's clips: left out" % clip, flush=True)
            continue
        motion = impostor.Glb(os.path.join(profiles, "%s-%s.glb" % (card.get("plays") or model, clip)))
        moments = [float(t) for t in np.arange(0.0, motion.seconds, every)]
        entry = report["clips"][clip] = {"seconds": round(motion.seconds, 2), "eyes": {}}
        for eye_name in eyes:
            rows, kept = [], {}
            for t in moments:
                pose = motion.pose(t)
                eye = eye_for(eye_name, pose["hips"][:3, 3])
                real.pose(pose)
                truth = real.draw(eye, card.get("ink_m", 0.014))
                cards = impostor.draw(character, pose, eye, relief=relief, only=only)[0]
                row, differ = compare(truth, cards)
                row["t"] = round(t, 2)
                rows.append(row)
                kept[row["t"]] = np.concatenate([over_paper(cards), over_paper(truth), differ], axis=1)
            said = {"frames": len(rows)}
            for key in ("torn", "bare", "over", "wrong"):
                col = np.array([r[key] for r in rows])
                said[key] = {"middle": round(float(np.median(col)), 2), "mean": round(float(col.mean()), 2), "worst": round(float(col.max()), 2), "worst_at_s": rows[int(col.argmax())]["t"]}
            col = np.array([r["outline"] for r in rows])
            said["outline"] = {"mean": round(float(col.mean()), 4), "worst": round(float(col.min()), 4), "worst_at_s": rows[int(col.argmin())]["t"]}
            entry["eyes"][eye_name] = said
            everything += rows
            print("MOTION %s|%s|torn %.1f%% of the body at a middle frame, %.1f%% at worst (%.2f s): bare %.1f, over %.1f, wrong %.1f at a mean frame; outline %.3f, worst %.3f" % (
                clip, eye_name, said["torn"]["middle"], said["torn"]["worst"], said["torn"]["worst_at_s"], said["bare"]["mean"], said["over"]["mean"], said["wrong"]["mean"], said["outline"]["mean"], said["outline"]["worst"]), flush=True)
            wanted = [said["torn"]["worst_at_s"]] if stills == "worst" else [min(kept, key=lambda k: abs(k - float(s))) for s in stills.split(",") if s]
            for t in wanted:
                path = os.path.join(out, "%s%s-%s-%s-%.2f.png" % (tag and tag + "-", os.path.basename(run)[20:28].strip("-"), clip, eye_name, t))
                impostor.write_png(path, kept[t])
                print("MOTION still", path, flush=True)
    for key in ("torn", "bare", "over", "wrong"):
        col = np.array([r[key] for r in everything])
        report[key] = {"middle": round(float(np.median(col)), 2), "mean": round(float(col.mean()), 2), "p90": round(float(np.percentile(col, 90)), 2), "worst": round(float(col.max()), 2)}
    report["outline"] = {"mean": round(float(np.mean([r["outline"] for r in everything])), 4), "worst": round(float(np.min([r["outline"] for r in everything])), 4)}
    report["seconds"] = round(time.time() - began, 1)
    print("MOTION all|torn %(middle).1f%% middle, %(mean).1f%% mean, %(p90).1f%% nine frames in ten are under, %(worst).1f%% worst" % report["torn"], flush=True)
    with open(os.path.join(out, "motion%s.json" % (tag and "-" + tag)), "w") as f:
        json.dump(report, f, indent=1)
    print("RESULT " + json.dumps({"out": out, "seconds": report["seconds"], "torn": report["torn"], "outline": report["outline"]}))


if __name__ == "__main__":
    main()
