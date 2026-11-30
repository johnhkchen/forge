"""Write round 3's prompts (looks/round-3/img/<name>.prompt) and its job list (looks/round-3/jobs.json).

    python3 scripts/looks/round3_prompts.py

Round 3 is one idea: golf through moments of history. Each hole has a postcard (the dream of the hole) and a
gameplay view (the toy: the camera behind the ball), drawn in the manner the director kept in round 1 (the
ninja on the roof, the pirate in the beer garden): storybook, a thinner line, a real sky, warm light. Codex is
shown the toons' renders so they stay on model, and round 1's pirate picture for its manner only. A hole's
gameplay view is drawn from its postcard, so the two are the same place. No words are asked for in any picture.
"""
import json
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "looks", "round-3")

VILLAGER = "$RUNS/2026-11-20T22-46-17-plain-young-villager/render.png"
TROLL = "$RUNS/2026-11-20T06-16-35-cave-troll/render.png"
PIRATE = "$RUNS/2026-11-20T13-52-46-stocky-pirate-deckhand/render.png"
MANNER = "looks/round-1/full/p-pirate-dream.png"  # the picture the director asked for more of (kept out of git, full size)

LOOK = ("THE LOOK: a storybook illustration. A thin, even, dark-brown ink line; soft flat colour with gentle shading; a real sky with "
        "weather and depth; warm atmospheric light with long soft shadows; distance fading into haze. Characters are sturdy, friendly toy-like "
        "figures about 4 to 5 heads tall. Calm, kind and unhurried. An original look, not any existing game or film.")
RESPECT = ("Treat the place and its period with care and accuracy as far as is known: nothing mocking, nothing cartoonish about the "
           "people or their work. Any people of the period are small, in the distance, dignified and busy with ordinary work. The only "
           "comedy is in the two visitors.")
NO_WORDS = ("No readable words, letters or numbers anywhere: every plaque, sign, flag and page is blank or carries only a simple picture. "
            "No logos, no watermark, no border.")
SHOWN = ("The attached pictures: picture 1 is a plain render of the young villager and picture 2 a plain render of the gentle cave troll, "
         "two characters of our game (the toys). Draw them plainly the same: the same build, colours, clothes and features, with nothing "
         "added to their costumes. Picture 3 is an earlier illustration of ours: use it ONLY for its manner of drawing (line, colour, "
         "light); take nothing of its place or its people.")
POSTCARD = ("Draw a picture postcard, landscape 16:9, filling the whole image: the dream view of one hole of a golf course that is laid out "
            "through a moment in history. The villager is the golfer, with a simple wooden golf club; the troll is the caddie, carrying a "
            "canvas golf bag with great care. They are visitors here, small beside the place, and delighted by it.")
PLAY = ("Draw one in-game screenshot of a golf game on a phone held sideways, landscape 16:9, filling the whole image. The attached "
        "pictures: picture 1 is a plain render of the young villager, a character of our game; picture 2 is the postcard of this hole. "
        "Draw the same hole, the same place in the same light and the same manner of drawing as picture 2, as it is played: the classic "
        "golf camera, a little above and behind the golfer, looking down the whole length of the hole to a small flag in the distance. "
        "The villager stands small at the bottom centre, seen from behind, mid-backswing with a wooden club, a white ball on a tee at "
        "their feet. A faint dotted arc in the air shows where the shot will go. Beside the tee is a small blank brass plaque on a short "
        "post. The only control is one round wooden button in the bottom right corner showing a small picture of a golf club.")

# name: (the place and moment, the hole as a postcard, the hole as played)
HOLES = {
    "rice": (
        "the lower Yangtze river country in China, about nine thousand years ago, in the early days of growing rice: low wetlands, reeds, still water, wooded hills in morning mist",
        "The hole is a chain of small flooded rice paddies, each a shallow pool with young green shoots in rows, divided by narrow earth banks; the greens are low grassy banks between the pools. White egrets stand in the water. A few simple thatched houses on wooden posts stand at the far edge among trees. It is planting time: everything is wet, green and silver under a soft morning sky.",
        "The fairway is the narrow earth banks zig-zagging between flooded paddies; the water of the paddies is the hazard; egrets stand in it; the flag is on a grassy bank at the far end by the houses on posts.",
    ),
    "stonehenge": (
        "Stonehenge on Salisbury Plain in England, about four and a half thousand years ago, at sunrise on midsummer morning, when the circle of great grey standing stones with their lintels was newly whole, on open chalk grassland with low mist",
        "The hole runs straight through the stone circle: the tee is on the grass outside it, and the green with its flag lies beyond the far side. The rising sun sits exactly in the gap between two upright stones, throwing one long golden path of light across the grass from the stones to the tee, with the stones' long shadows either side.",
        "We look from the tee straight through a gap between the great stones; the low sun sits exactly in that gap; a long golden path of light on the grass is the line to play along, with dark stone shadows either side; the flag is beyond the circle, in the light.",
    ),
    "nile": (
        "the bank of the river Nile in Egypt about four and a half thousand years ago, at the time of the yearly flood, with a great pyramid being built in the far distance",
        "The river has spread wide over the land: the hole is a string of grassy islands and causeways standing in calm brown-gold floodwater, with date palms rising out of the water and papyrus at the edges. Far off, a half-built pale stone pyramid with a long straight earthen ramp up one side, and tiny distant figures of workers hauling a block on a sledge. A reed boat with a small sail passes. Warm late-afternoon light.",
        "The fairway is a string of green islands and narrow causeways across wide calm floodwater, which is the hazard; palms stand in the water; the flag is on the last island, and far beyond it is the half-built pyramid with its ramp.",
    ),
    "wayfinding": (
        "a lagoon among small islands in the Pacific Ocean about a thousand years ago, at dusk, in the age of the great Polynesian ocean voyages",
        "The hole hops between three small low islands of sand and palms across a calm lagoon: a tee on the nearest, a green with a flag on the farthest. The sky is deep blue going to orange at the horizon, and the first bright stars are out, one very bright star low over the far island. A double-hulled voyaging canoe with a tall crab-claw sail is drawn up on the beach, and a second one sails in the distance. Seabirds fly home.",
        "We look from a sandy tee across open lagoon water to a small island green; one bright star hangs low in the dusk sky exactly above the distant flag, as the mark to aim at; a second small island lies halfway as a landing place; a voyaging canoe rests on the beach beside the tee.",
    ),
    "caravanserai": (
        "a caravanserai, a walled roadside inn for travelling merchants, on a desert trade route of Central Asia about a thousand years ago, at golden evening",
        "The hole is very long, rolling away over great smooth sand dunes toward the caravanserai far off: a square building of sun-baked brick with a tall arched gateway and a courtyard, lamps just being lit. A caravan of two-humped camels with packed loads rests beside its wall, and tiny distant figures unload and water them. A narrow ribbon of firm pale ground winds between the dunes as the fairway. Long blue shadows, a huge warm sky.",
        "A long, long hole: a narrow ribbon of firm pale ground winds away between great soft dunes, which are the hazard; the flag is tiny in the far distance beside the arched gateway of the caravanserai, where camels rest.",
    ),
    "inca": (
        "the high Andes mountains of Peru about five hundred and fifty years ago, in the time of the Inca, on a steep mountainside of farming terraces",
        "The hole climbs the mountain: a great staircase of curved green terraces, each held by a neat wall of fitted grey stone, rising from the tee at the bottom to a green with a flag on the highest step. Stone stairways link the terraces. Clouds drift below the peaks; a few llamas graze on one terrace; small stone houses with thatched roofs stand at the top. Clear thin morning light.",
        "We look steeply up a staircase of curved green terraces with fitted stone walls; each terrace is a landing place and each wall a step to clear; the flag is on the highest terrace against the sky and the peaks; two llamas graze on a terrace to one side.",
    ),
    "press": (
        "a printing workshop in a German town around the year 1450, in the first years of printing with movable metal type: a timbered room with tall windows and warm daylight",
        "This hole is indoors, a crazy-golf hole built through the workshop: a strip of green felt runs along the floorboards, up a little wooden ramp, straight through the open frame of a big wooden screw printing press, and down the other side to a cup with a small flag. Around it: sloping cases of tiny metal type, round leather inking balls, and freshly printed sheets hanging to dry on lines overhead, the sheets showing only rows of grey marks. Sunbeams with dust in them.",
        "Indoors: a strip of green felt runs along the floorboards from the tee, up a small wooden ramp and through the open frame of a big wooden screw printing press, to a cup with a small flag beyond it; printed sheets hang on lines overhead; cases of type stand either side as the walls of the hole.",
    ),
    "flight": (
        "windy sand dunes on the Atlantic coast of North Carolina on a cold bright December morning in 1903, the day of the first powered aeroplane flight",
        "The hole lies over pale rolling dunes with tufts of beach grass bent hard over by the wind; sand streams off the dune tops. In the middle distance a frail biplane of wood, wire and white cloth, with two propellers at the back and no wheels, is just lifting a little way off a long wooden rail laid on the sand; no people are near it. The flag on the far green stands straight out sideways in the wind. The villager holds their hair down; the troll leans into the wind with the bag. Big cold blue sky with fast clouds.",
        "Pale windswept dunes; beach grass bent hard to the right and streamers of sand blowing the same way show the wind, which is the hazard; the dotted arc of the shot bends with the wind; the distant flag stands straight out sideways; a long wooden rail lies on the sand to one side with the frail white biplane resting on it.",
    ),
}

EXTRA = {
    "g-rice-harvest": (
        [VILLAGER, TROLL, "looks/round-3/full/g-rice-postcard.png"],
        "The attached pictures: picture 1 is a plain render of the young villager and picture 2 of the gentle cave troll, two characters of our game; keep them plainly the same. Picture 3 is a postcard of one hole of a golf course, at planting time. Draw this exact same postcard again, the same place from the same spot with the same two visitors in the same manner of drawing, but at harvest time: the paddies have been drained and stand full of tall ripe golden rice, heavy heads bending; the banks are dry; the light is the low gold of an autumn afternoon; the egrets have gone and a few small birds fly over the grain. There are no people in the fields at all in this picture, and no hats, tools or sheaves: only the two visitors, the ripe grain and the houses. Only the season has changed.\n" + RESPECT,
    ),
    "g-course": (
        [PIRATE, TROLL, MANNER],
        "Draw one wide picture, landscape 16:9, filling the whole image. The attached pictures: picture 1 is a plain render of the stocky pirate deckhand and picture 2 of the gentle cave troll, two characters of our game (the toys); draw them plainly the same, with nothing added to their costumes. Picture 3 is an earlier illustration of ours: use it ONLY for its manner of drawing; take nothing of its place.\n"
        "SCENE: a little crazy-golf course laid out on the lawn of a cosy toy town, late afternoon. Each hole is a museum diorama on its own low wooden plinth with a blank brass plaque on the front: a tabletop model landscape with a strip of green and a tiny flag. We can make out a model of flooded rice paddies, a model ring of grey standing stones, a model of sand dunes with a tiny walled inn, and a model mountainside of green terraces. Between the plinths are gravel paths, a bench and a lamp post. Two plinths at the end still hold only plain grey blocks with blank paper tags on strings. At a small wooden ticket hut by the gate the pirate holds out a blank paper ticket, and the troll waits beside him as the caddie with a canvas golf bag on his shoulder.",
    ),
}


def build():
    prompts, jobs = {}, {}
    for name, (moment, postcard, played) in HOLES.items():
        prompts["g-%s-postcard" % name] = "\n".join([POSTCARD, SHOWN, "THE MOMENT: %s." % moment, "THE HOLE: " + postcard, RESPECT, LOOK, NO_WORDS])
        jobs["g-%s-postcard" % name] = {"attach": [VILLAGER, TROLL, MANNER]}
        prompts["g-%s-play" % name] = "\n".join([PLAY, "THE MOMENT: %s." % moment, "THE HOLE AS PLAYED: " + played, RESPECT, LOOK, NO_WORDS])
        jobs["g-%s-play" % name] = {"attach": [VILLAGER, "looks/round-3/full/g-%s-postcard.png" % name]}
    for name, (attach, words) in EXTRA.items():
        prompts[name] = "\n".join([words, LOOK, NO_WORDS])
        jobs[name] = {"attach": attach}
    return prompts, jobs


if __name__ == "__main__":
    prompts, jobs = build()
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    for name, words in prompts.items():
        with open(os.path.join(OUT, "img", name + ".prompt"), "w") as f:
            f.write(words + "\n")
    with open(os.path.join(OUT, "jobs.json"), "w") as f:
        json.dump(jobs, f, indent=1)
        f.write("\n")
    print(len(prompts), "prompts")
