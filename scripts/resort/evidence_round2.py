"""Round two's before-and-after pictures of the resort's people, from their card sheets. Free.

    python3 scripts/resort/evidence_round2.py [--before 14464ae] [--out evidence/resort/round2]

The sheets as they were (resort/cards/ at the commit before round two) are read out of git into a temporary
folder; the sheets as they are now are read where they lie. Writes:

    faces.png, faces/<who>.png    each head close up: as it was | at rest | at work | pleased
    poses/<pose>.png              each craft pose, every frame: as it was above, as it is below
    animations/<name>.png         the wave, the run and the hand-off frame by frame, front and back, before above after
    animations/<name>-before.gif, -after.gif   the same as short loops at the pace the resort plays them

The pictures taken inside the resort itself (rooms/, wave-at-the-pavilion.png and so on) were taken with
scripts/resort/look.py before and after the change, and are not remade here.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import preview_cards as pc  # noqa: E402

# who: the frames that show each expression now, as (pose, frame): at rest, at work, pleased
FACES = {
    "producer": [("idle", 0), ("point", 1), ("hand", 2)],
    "illustrator": [("idle", 0), ("paint", 4), ("hand", 2)],
    "sculptor": [("idle", 0), ("sculpt", 4), ("hand", 2)],
    "finisher": [("idle", 0), ("finish", 0), ("hand", 2)],
    "puppeteer": [("idle", 0), ("fit", 4), ("hand", 2)],
    "performer": [("idle", 0), ("walk", 0)],
    "inbetweener": [("idle", 0), ("draw", 0), ("hand", 2)],
    "pixelartist": [("idle", 0), ("draw", 0), ("hand", 2)],
    "archivist": [("idle", 0), ("file", 0), ("carry", 0)],
    "conductor": [("idle", 0), ("walk", 0), ("wave", 0)],
    "postie": [("idle", 0), ("carry", 0), ("hand", 2)],
    "lineworker": [("idle", 0), ("fit", 4), ("wave", 0)],
    "visitor": [("idle", 0), ("run", 0), ("jump", 0)],
}
# pose: (who shows it, which side: 0 front, 1 back)
POSES = {"paint": ("illustrator", 0), "sculpt": ("sculptor", 0), "finish": ("finisher", 0), "fit": ("puppeteer", 0), "draw": ("inbetweener", 0),
         "file": ("archivist", 1), "carry": ("postie", 0), "hand": ("postie", 0), "point": ("producer", 0)}
MOVES = {"wave-conductor": ("conductor", "wave"), "wave-line-worker": ("lineworker", "wave"), "run-visitor": ("visitor", "run"), "walk-visitor": ("visitor", "walk"),
         "hand-off-sculptor": ("sculptor", "hand"), "carry-producer": ("producer", "carry")}


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    commit, out = opt("--before", "14464ae"), os.path.join(REPO, opt("--out", "evidence/resort/round2"))
    with tempfile.TemporaryDirectory() as old:
        for who in FACES:
            for ext in (".png", ".json"):
                data = subprocess.run(["git", "-C", REPO, "show", "%s:resort/cards/%s%s" % (commit, who, ext)], capture_output=True, check=True).stdout
                with open(os.path.join(old, who + ext), "wb") as f:
                    f.write(data)
        rows = []
        for who, shown in FACES.items():
            heads = [pc.strip(old, who, "idle", 0, head=True, only=[0])] + [pc.strip(pc.CARDS, who, anim, 0, head=True, only=[k]) for anim, k in shown]
            row = pc.beside(heads, gap=14)
            pc.save(row, os.path.join(out, "faces", who + ".png"), 5)
            rows.append(row)
        pc.save(pc.stack(rows, gap=10), os.path.join(out, "faces.png"), 3)
        for pose, (who, view) in POSES.items():
            pc.save(pc.stack([pc.strip(old, who, pose, view), pc.strip(pc.CARDS, who, pose, view)], gap=12), os.path.join(out, "poses", pose + ".png"), 2)
        for name, (who, anim) in MOVES.items():
            both = lambda cards: pc.beside([pc.strip(cards, who, anim, 0), pc.strip(cards, who, anim, 1)], gap=24)
            pc.save(pc.stack([both(old), both(pc.CARDS)], gap=12), os.path.join(out, "animations", name + ".png"), 2)
            pc.clip(old, who, anim, os.path.join(out, "animations", name + "-before.gif"))
            pc.clip(pc.CARDS, who, anim, os.path.join(out, "animations", name + "-after.gif"))
    print("EVIDENCE", out)


if __name__ == "__main__":
    main()
