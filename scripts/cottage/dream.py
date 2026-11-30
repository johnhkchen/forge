"""A "Remember" picture: Codex paints a storybook dream from a picture taken on the cottage page. Free.

    python3 scripts/cottage/dream.py evidence/cottage/hero.png [evidence/cottage/dream.png]

The page's picture is shown to Codex (-i) as the thing to paint from: the same place, the same moment, the same
people and furniture, in the third register of the game's look (a thin line, a real sky, warm light).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw  # noqa: E402

PROMPT = (
    "Use your built-in image_gen tool to generate exactly one image, in portrait, then reply with the single word: done. "
    "Do not run shell commands and do not edit files.\n\n"
    "The attached picture is a screenshot from a cozy dollhouse game, drawn in chunky pixels: a cutaway of a small winter "
    "cottage at dusk, seen from above at an angle. Paint the memory of this exact moment as a page from a gentle "
    "storybook: the same cottage and the same layout, seen from the same side, but stepped down closer to eye level as if "
    "remembered, with the near walls open like a dollhouse.\n\n"
    "What is in it: a living room with honey-coloured floorboards and a grey river-stone fireplace with a real fire "
    "burning. Beside the fire a plump, kindly old man with a big white beard is fast asleep in a big wingback armchair "
    "upholstered in pale sage-green and cream stripes, his feet up on a matching striped footstool, mittened hands folded "
    "on his belly. He is off duty: a soft deep-red cardigan over a navy and cream striped shirt, warm-grey trousers, dark "
    "house slippers, a red bobble cap with a cream band. A small paper lantern shaped like a little red-coated figure "
    "glows on the windowsill; a wooden nesting doll stands on the mantel; a shelf of small red-coated figurines hangs on "
    "the wall. A round breakfast table with a plate of gingerbread biscuits; a wooden stair climbing the wall to a loft. "
    "Through the doorway, a mudroom where a red winter coat with cream trim hangs on a peg above a pair of black boots and "
    "an empty red sack. Outside: deep snow, a path with squat green lanterns just coming on, snow-laden pines, a paddock "
    "fence with two plain brown reindeer (ordinary dark noses), a red barn, and far off the lit windows of an inn.\n\n"
    "How it is painted: a thin, slightly wobbly ink line with soft gouache and watercolour washes; a real dusk sky, deep "
    "blue going to a band of rose and gold at the horizon, with the first stars; warm lamplight and firelight spilling "
    "from the room onto blue snow; lit windows as the brightest things in the picture. Matte, simple shapes, simple kind "
    "faces, a limited palette of deep red, sage green, cream, copper brown, teal and dusk blue. Cozy, quiet and sincere. "
    "An original illustration: not in the style of any advertisement, film or famous painting; no red-nosed reindeer; no "
    "text, letters or logos; no presents piled up; nobody else in the room."
)


def main() -> None:
    hero = os.path.abspath(sys.argv[1])
    target = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(os.path.dirname(hero), "dream.png")
    print("DREAM %s" % draw.draw("dream", attach=[hero], prompt=PROMPT, target=target))


if __name__ == "__main__":
    main()
