"""Concept art for a crazy-golf hole, drawn as TRELLIS.2 input (not as a poster).

One hole (a moment of history), several ways of asking for it: a diorama on a
round plinth, a square game-board tile, a chunky toy, a colour-coded terrain
maquette. Codex draws each with its image tool, the way
baml_src/2_picture/picture.baml does: `codex exec --json`, the thread id from
the first event, the PNG from ~/.codex/generated_images/<thread id>/.

    python3 scripts/course/draw.py rice-plinth rice-tile      # draw these
    python3 scripts/course/draw.py --list

Writes evidence/course-trellis/prompts/<name>.txt (kept in git) and
evidence/course-trellis/full/<name>/image.png (not kept: full size).
Drawing is free (the ChatGPT login); nothing here calls TRELLIS.
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "evidence", "course-trellis")
TIMEOUT_S = 420

HEAD = (
    "Use your built-in image_gen tool to generate exactly one square image, then reply with the "
    "single word: done. Do not run shell commands and do not edit files.\n\nImage: "
)

# What TRELLIS.2 needs, whatever the hole: one solid matte object on white, nothing thin, opaque water.
COMMON = (
    "Rules for the whole picture: ONE solid object, alone, whole and centred, with an empty margin on "
    "every side, filling about 75% of the square image. Plain, pure white background. Soft, even, "
    "shadowless studio light: no cast shadows, no dark side, no glow, no mist, no reflections. Every "
    "surface matte, like painted wood or felt. Water is OPAQUE flat painted blue, perfectly level, "
    "with no transparency, no reflections and no ripples. Nothing thin anywhere: no reeds, no grass "
    "blades, no poles, no flagstick, no fences, no strings; anything that stands up is short, fat and "
    "rounded. No people. No text, letters, numbers or plaques. Sharp focus, clean readable shapes, "
    "flat saturated colours with clear edges between them.\n\n"
    "The golf parts must read at a glance: a putting surface of smooth bright felt green; a flat "
    "square red tee mat at the near, low end with a white golf ball on it; at the far end a round "
    "flat green with ONE cup, a clean black round hole with a white rim, a little wider than the ball."
)

HOLES = {
    "rice": (
        'The hole is "the first rice paddies of the Lower Yangtze, 9,000 years ago". The putting path '
        "climbs three broad stepped terraces, each a flat level shelf held by a low rounded earth bank, "
        "joined by short felt ramps. Beside the path on each terrace lie flooded paddies: shallow flat "
        "blue pools edged with rounded mud banks, dotted with a few fat rounded green rice-shoot clumps "
        "like gumdrops. Two chunky white egrets, rounded like bath toys with short thick legs, stand on "
        "the banks. One small round thatched hut, a fat dome, sits at a back corner."
    ),
    "stonehenge": (
        'The hole is "Stonehenge at midsummer sunrise, 4,500 years ago". The putting path runs straight '
        "up a gentle chalk avenue, passes between two fat upright grey stones, and ends on a round flat "
        "green in the middle of the stone circle, where the cup is. The circle is about ten chunky grey "
        "standing stones, short and thick like loaves, a few capped with fat lintels, set well apart "
        "round the green. A shallow round ditch of bare white chalk rings the circle, a sand-trap "
        "hazard. One fat rounded heel stone sits beside the avenue. A low orange half-disc sun, a thick "
        "painted wooden slab, stands at the far edge behind the circle."
    ),
    "lagoon": (
        'The hole is "the first voyagers island-hopping across a Pacific lagoon, 3,000 years ago". '
        "Three low round islands sit in a flat blue lagoon that fills the base to its rim: the near "
        "island has the tee mat, the middle island is a stepping stone, the far island has the round "
        "green and the cup. Each island is a flat-topped felt-green disc with a rim of pale sand, and "
        "the islands are joined by two short, wide, flat sand causeways. Two or three fat rounded palm "
        "trees like mushrooms, with thick trunks, stand at the island edges. One chunky double-hulled "
        "canoe, carved like a bath toy with no mast and no sail, is beached on the sand of the middle "
        "island."
    ),
}

VIEW_HIGH = "photographed like a scale model from high up at a three-quarter angle (about 50 degrees above the horizon)"

STRATEGIES = {
    "plinth": (
        "A photo of a museum diorama of one crazy-golf hole, built on a thick round wooden plinth with "
        f"a plain turned edge, {VIEW_HIGH}, so the whole top surface and the near side of the plinth "
        "are seen."
    ),
    "tile": (
        "A photo of one square crazy-golf course module, a game-board tile: a thick square slab with "
        "straight vertical sides and a low rounded kerb all round its edge, everything on it built up "
        f"from the slab, {VIEW_HIGH} looking at one corner, so the top and two sides are seen."
    ),
    "toy": (
        "A photo of a chunky hand-painted wooden toy of one crazy-golf hole, like a toddler's play set "
        "carved from a single block: every edge fat and rounded, the height exaggerated so each level "
        "is a tall, bold step like a staircase of thick slabs, on a thick rounded base. Photographed "
        "from high up at a three-quarter angle (about 45 degrees above the horizon)."
    ),
    "relief": (
        "A photo of a colour-coded terrain maquette of one crazy-golf hole, like an architect's contour "
        "model cut from thick stacked foam-board layers and painted: a thick rectangular slab, longer "
        "than wide, seen from very high up (about 65 degrees above the horizon) looking along its "
        "length from the tee end, so almost the whole top is seen plainly and just a little of the "
        "near side. Only terrain and a few low rounded lumps for the props, nothing tall. Each kind of "
        "ground is ONE flat colour with a hard edge: putting path and green in bright felt green, "
        "water in flat blue, banks and rough in warm mud brown, sand or chalk in pale cream."
    ),
}


def prompt(name: str) -> str:
    hole, strategy = name.split("-", 1)
    return f"{HEAD}{STRATEGIES[strategy]}\n\n{HOLES[hole]}\n\n{COMMON}\n"


def draw(name: str) -> str:
    text = prompt(name)
    os.makedirs(os.path.join(OUT, "prompts"), exist_ok=True)
    with open(os.path.join(OUT, "prompts", f"{name}.txt"), "w") as f:
        f.write(text)
    folder = os.path.join(OUT, "full", name)
    os.makedirs(folder, exist_ok=True)
    out = subprocess.run(
        ["codex", "exec", "--json", "--skip-git-repo-check", "--sandbox", "read-only", "-C", folder, "-"],
        input=text.encode(), capture_output=True, timeout=TIMEOUT_S,
    )
    if out.returncode != 0:
        raise SystemExit(f"{name}: codex exited {out.returncode}: {out.stderr.decode()[-400:]}")
    thread = json.loads(out.stdout.decode().splitlines()[0])["thread_id"]
    drawn = sorted(glob.glob(os.path.expanduser(f"~/.codex/generated_images/{thread}/*.png")))
    if not drawn:
        raise SystemExit(f"{name}: no picture in codex thread {thread}")
    target = os.path.join(folder, "image.png")
    shutil.copyfile(drawn[0], target)
    print(f"DRAWN {name} {target}")
    return target


if __name__ == "__main__":
    names = sys.argv[1:]
    if names == ["--list"] or not names:
        for hole in HOLES:
            for strategy in STRATEGIES:
                print(f"{hole}-{strategy}")
        sys.exit(0)
    for name in names:
        draw(name)
