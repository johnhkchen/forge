"""Does a character drawn as cards hold together while it moves? The whole figure, through a clip, against the
real model those cards were pictured from.

    Blender -b --factory-startup -P scripts/impostor/judge_motion.py -- <run> --out <folder> [--tag before]
        [--clips rom,screen-reach-up] [--sheets comic-layered-necked] [--model detailed] [--eyes front,quarter,above,high,side,rear,rear_other,behind]
        [--every 0.5] [--stills worst|2.0,3.0] [--only chest,upper_arm_r] [--views 62] [--no-depth] [--around 0] [--around-heads] [--own-first off]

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
    holes   the part of `bare` that is inside the figure, three pixels in from its outline or more: where the floor
            shows through the body. "body_holes" are those outside a disc about the head: a head's card is not
            filled from the pictures next round unless the page is told so (impostor.py: AROUND_SKIP)
    doubled borrowed skin (what a part's pictures hold of the part next door) that shows with a part's own skin
            right behind it and of another colour: a dial, a buckle or a stripe drawn twice. Drawn own skin first
            (impostor.OWN_FIRST, as the pages draw) there is none by construction; "wrong" is the outside check.
            Yellow in the stills; --stills doubled writes the frame with most of it
    thin    the body the cards show from a picture that saw the surface there nearly edge on (its facing along the
            picture's own eye under 0.35: 70 degrees off face on); "thin_wrong" is how much of that is the wrong
            colour, and "square_wrong" how much of the rest is: whether faces seen from the side are what is wrong

and `outline` (how much of the two outlines is shared: 1 is the same shape). Each is given as the middle frame's,
the mean and the worst frame's, with the moment of the worst. --stills worst writes the worst frame of every clip
and eye as cards, model, and where they differ (bare red, a hole purple, over blue, wrong grey); --stills holes the frame with most holes; --stills 2.0,3.0 those moments.
--only draws just those parts' cards (and the model whole): what one card holds. To tell causes apart: --views
reads another of the sheet's view sets, --no-depth lays every picture flat on its card, --around draws that many of
the next directions round behind the nearest (impostor.py: AROUND; 0 is the nearest alone, as the pages drew before
"No floor through the body"), and --around-heads fills a head from them too, which the pages do not.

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
EYES = {"front": (0.0, 5.0), "quarter": (35.0, 12.0), "other": (-35.0, 12.0), "side": (90.0, 5.0), "back": (160.0, 10.0), "high": (35.0, 45.0), "above": (-35.0, 30.0), "rear": (105.0, 8.0), "rear_other": (-105.0, 8.0), "behind": (150.0, 10.0)}
FAR = 60        # colours this far apart (of 255, the channel that differs most) are not the same thing
RIM = 3         # pixels in from the model's outline before uncovered body counts as a hole (its ink line is two wide here)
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


THIN = 0.35     # a picture that saw a surface less squarely than this (the cosine: 70 degrees off face on) saw it nearly edge on


def compare(real, cards, head=None, square=None, doubled=None):
    """(the numbers for one frame, the picture of where the two differ). head: where the head is in the picture
    (True inside a disc about it), for the holes that are not the head's."""
    a, b = real[..., 3] > 127, cards[..., 3] > 127
    both = a & b
    apart = np.abs(soft(real[..., :3]) - soft(cards[..., :3])).max(axis=-1)
    wrong = both & (apart > FAR)
    body = max(1, int(a.sum()))
    inside = a.copy()  # the body less its rim (the model's ink line, and a pixel of give): bare in there is a hole in the figure
    for _ in range(RIM):
        inside[1:] &= inside[:-1].copy()
        inside[:-1] &= inside[1:].copy()
        inside[:, 1:] &= inside[:, :-1].copy()
        inside[:, :-1] &= inside[:, 1:].copy()
    row = {"bare": 100.0 * (a & ~b).sum() / body, "over": 100.0 * (b & ~a).sum() / body, "wrong": 100.0 * wrong.sum() / body,
           "holes": 100.0 * (inside & ~b).sum() / body, "outline": float(both.sum()) / max(1, int((a | b).sum()))}
    row["body_holes"] = row["holes"] if head is None else 100.0 * (inside & ~b & ~head).sum() / body
    if doubled is not None:  # borrowed skin showing where a card's own skin is too: a feature drawn twice
        row["doubled"] = 100.0 * (doubled & b).sum() / body
    if square is not None:  # where the picture shown saw the surface nearly edge on: how much of the body, and how much of it is wrong
        thin = both & (square < THIN)
        row["thin"] = 100.0 * thin.sum() / body
        row["thin_wrong"] = 100.0 * (thin & wrong).sum() / max(1, int(thin.sum()))
        row["square_wrong"] = 100.0 * (both & ~thin & wrong).sum() / max(1, int((both & ~thin).sum()))
    row["torn"] = row["bare"] + row["over"] + row["wrong"]
    differ = np.empty(a.shape + (3,), dtype=np.uint8)
    differ[:] = PAPER
    differ[both] = (232, 228, 222)
    differ[wrong] = (120, 116, 110)
    differ[a & ~b] = (200, 60, 50)
    differ[inside & ~b] = (150, 0, 160)
    if doubled is not None:
        differ[doubled & b] = (240, 190, 0)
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
    impostor.OWN_FIRST = flag("--own-first", "on") != "off"       # off: borrowed skin drawn by depth alone, as before "Nothing drawn twice"
    impostor.AROUND = int(flag("--around", str(impostor.AROUND)))  # to try: the next directions round drawn behind the nearest
    if "--around-heads" in args:
        impostor.AROUND_SKIP = ()
    character = impostor.Character(folder, flag("--views", None))  # to try: another of the sheet's view sets
    card = character.card
    real = judge_seams.Real(os.path.join(profiles, card["source"]), card, pieces=False)
    head_part = next((p for p in card["parts"] if p["name"] == "head"), None)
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
                square = np.ones((SIZE[1], SIZE[0]), dtype=np.float32)
                doubled = np.zeros((SIZE[1], SIZE[0]), dtype=bool)
                cards = impostor.draw(character, pose, eye, relief=relief, only=only, square=square, doubled=doubled)[0]
                where = None
                if head_part is not None and head_part["bone"] in pose:  # a disc about the head, as big as its card reaches
                    bone = np.asarray(pose[head_part["bone"]], dtype=np.float64)
                    middle = bone[:3, 3] + bone[:3, :3] @ np.asarray(head_part["center"], dtype=np.float64)
                    at, _ = eye.to_pixels(middle[None])
                    ys, xs = np.mgrid[0:SIZE[1], 0:SIZE[0]]
                    where = (xs + 0.5 - at[0][0]) ** 2 + (ys + 0.5 - at[0][1]) ** 2 < (head_part.get("reach_m", 0.3) / eye.m_per_px(middle)) ** 2
                row, differ = compare(truth, cards, where, square, doubled)
                row["t"] = round(t, 2)
                rows.append(row)
                kept[row["t"]] = np.concatenate([over_paper(cards), over_paper(truth), differ], axis=1)
            said = {"frames": len(rows)}
            for key in ("torn", "bare", "over", "wrong", "holes", "body_holes", "doubled", "thin", "thin_wrong", "square_wrong"):
                col = np.array([r[key] for r in rows])
                said[key] = {"middle": round(float(np.median(col)), 2), "mean": round(float(col.mean()), 2), "worst": round(float(col.max()), 2), "worst_at_s": rows[int(col.argmax())]["t"]}
            col = np.array([r["outline"] for r in rows])
            said["outline"] = {"mean": round(float(col.mean()), 4), "worst": round(float(col.min()), 4), "worst_at_s": rows[int(col.argmin())]["t"]}
            entry["eyes"][eye_name] = said
            everything += rows
            print("MOTION %s|%s|torn %.1f%% of the body at a middle frame, %.1f%% at worst (%.2f s): bare %.1f, over %.1f, wrong %.1f at a mean frame; holes %.2f, worst %.2f (%.2f s); outline %.3f, worst %.3f" % (
                clip, eye_name, said["torn"]["middle"], said["torn"]["worst"], said["torn"]["worst_at_s"], said["bare"]["mean"], said["over"]["mean"], said["wrong"]["mean"], said["holes"]["mean"], said["holes"]["worst"], said["holes"]["worst_at_s"], said["outline"]["mean"], said["outline"]["worst"]), flush=True)
            wanted = [said["torn"]["worst_at_s"]] if stills == "worst" else [said["doubled"]["worst_at_s"]] if stills == "doubled" else [said["holes"]["worst_at_s"]] if stills == "holes" else [min(kept, key=lambda k: abs(k - float(s))) for s in stills.split(",") if s]
            for t in wanted:
                path = os.path.join(out, "%s%s-%s-%s-%.2f.png" % (tag and tag + "-", os.path.basename(run)[20:28].strip("-"), clip, eye_name, t))
                impostor.write_png(path, kept[t])
                print("MOTION still", path, flush=True)
    for key in ("torn", "bare", "over", "wrong", "holes", "body_holes", "doubled", "thin", "thin_wrong", "square_wrong"):
        col = np.array([r[key] for r in everything])
        report[key] = {"middle": round(float(np.median(col)), 2), "mean": round(float(col.mean()), 2), "p90": round(float(np.percentile(col, 90)), 2), "worst": round(float(col.max()), 2)}
    report["outline"] = {"mean": round(float(np.mean([r["outline"] for r in everything])), 4), "worst": round(float(np.min([r["outline"] for r in everything])), 4)}
    report["seconds"] = round(time.time() - began, 1)
    print("MOTION all|torn %(middle).1f%% middle, %(mean).1f%% mean, %(p90).1f%% nine frames in ten are under, %(worst).1f%% worst" % report["torn"], flush=True)
    print("MOTION all|holes %(middle).2f%% middle, %(mean).2f%% mean, %(p90).2f%% nine frames in ten are under, %(worst).2f%% worst" % report["holes"], flush=True)
    print("MOTION all|seen nearly edge on by the picture shown: %.1f%% of the body at a mean frame; wrong colour there %.0f%%, elsewhere %.0f%%" % (report["thin"]["mean"], report["thin_wrong"]["mean"], report["square_wrong"]["mean"]), flush=True)
    print("MOTION all|drawn twice (borrowed skin over a card's own) %(middle).2f%% middle, %(mean).2f%% mean, %(worst).2f%% worst" % report["doubled"], flush=True)
    print("MOTION all|holes below the head %(middle).2f%% middle, %(mean).2f%% mean, %(p90).2f%% nine frames in ten are under, %(worst).2f%% worst" % report["body_holes"], flush=True)
    with open(os.path.join(out, "motion%s.json" % (tag and "-" + tag)), "w") as f:
        json.dump(report, f, indent=1)
    print("RESULT " + json.dumps({"out": out, "seconds": report["seconds"], "torn": report["torn"], "outline": report["outline"]}))


if __name__ == "__main__":
    main()
