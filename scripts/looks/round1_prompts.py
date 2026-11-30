"""Write round 1's prompts (looks/round-1/img/<name>.prompt) and its job list (looks/round-1/jobs.json).

    python3 scripts/looks/round1_prompts.py

The prompts are built from a few shared blocks, so one subject, one layout and one wording of each look run through
the whole round. Kept as the record of how round 1 was asked for; a later round writes its own.
"""
import json
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "looks", "round-1")

SUBJECT = ("SUBJECT: a young villager from a cosy unfinished video-game town: short hair, a simple tunic with a belt, trousers, boots, "
           "a small leaf emblem on the chest. Friendly. About 4 to 5 heads tall with roughly human limb proportions (not a big-headed "
           "chibi), sturdy and simple, mitten hands, chunky boots.")
LAYOUT = ("LAYOUT: one wide landscape image: a character turnaround sheet of one real physical toy, photographed in a soft evenly lit "
          "studio on a plain light warm-grey background: front, side, back and three-quarter views, the same relaxed A-pose, arms "
          "slightly away from the body, full body, feet on one baseline. No text, no labels, no logos.")
MATERIALS = {
    "m-cloisonne-painted": "MATERIAL: a toy figure of opaque matte enamel in the cloisonne manner, but with no metal wire at all: every area of colour is one flat solid matte fill, and a dark bronze-black line of even width is painted flush onto the smooth surface along every boundary between two colours and around the eyes, emblem and other features. The lines are flat paint that belongs to the object: not raised, not engraved, no metal. No gloss, no highlights, no surface texture. The body is built of rigid pieces that meet at painted lines: collar, belt, cuffs and boot tops.",
    "m-cloisonne-shade": "MATERIAL: a toy figure of opaque matte enamel in the cloisonne manner, with no metal wire: every area of colour is a flat solid matte fill bounded by a dark bronze-black line painted flush onto the smooth surface. In addition each fill carries exactly one darker shade of its own colour, painted on as a single hard-edged shadow shape on the side away from the light, the way a painted animation cel has one shadow tone. The shadow shapes are paint on the toy, the same from every view. No gloss, no highlights, no gradients, no surface texture.",
    "m-cloisonne-colourline": "MATERIAL: a toy figure of opaque matte enamel in the cloisonne manner, with no metal wire and no black anywhere: every area of colour is a flat solid matte fill, and the line painted flush along every boundary is a much darker shade of the fill it encloses (dark green lines round green, dark brown round brown, deep russet round skin), the way classic ink-and-paint animation cels used self-coloured lines. Lines of even width, flat paint, not raised. No gloss, no highlights, no surface texture.",
    "m-cloisonne-bold": "MATERIAL: a toy figure of opaque matte enamel in the cloisonne manner, with no metal wire, designed to be read when it is only 40 pixels tall: at most six flat solid matte colours on the whole figure, very large simple colour areas, and a very thick dark bronze-black line painted flush along every boundary between colours. The face is two dot eyes and a small smile. No small details at all, no gloss, no highlights, no surface texture.",
    "m-cloisonne-floating": "MATERIAL: a toy figure whose pieces are not attached at all: head, chest, hips, upper arms, forearms, hands, thighs, shins and boots are separate solid pieces that float in place with a small clear gap of air between each, held by an invisible magnetic force. Every piece is opaque matte enamel in the cloisonne manner with no metal wire: flat solid matte colour fills, with a dark bronze-black line painted flush along every boundary between colours and all the way round the rim of each piece where it faces the gap. No gloss, no highlights, no surface texture.",
    "m-wood-outlined": "MATERIAL: a wooden action figure, sanded perfectly smooth with no carving marks and no visible grain, painted in flat matte colours, jointed with plain wooden pegs and dowels at the neck, shoulders, elbows, hips and knees, with simple mitten hands. On top of the flat paint, a dark brown-black line of even width is painted along every boundary between two colours and around the eyes and emblem, like a painted folk toy with ink outlines. No gloss, no highlights.",
    "m-turned-wood": "MATERIAL: a toy figure assembled from lathe-turned wooden pieces: every piece is a simple solid of revolution (a ball, a cylinder, a cone, an egg, a bead, a dome), so each piece shows the same outline from every side. The hair is one smooth domed cap. Pieces are joined by small bead joints. Painted in flat matte enamel colours with a dark line painted flush where two colours meet; the emblem and face are painted on. No gloss, no highlights, no grain.",
    "m-woodblock": "MATERIAL: a solid toy figure painted the way a hand-pulled woodblock print is coloured: flat matte fills of water-based colour, a dark indigo-black key line painted flush along every boundary between colours, and on each piece exactly one soft gradation that fades from the full colour at the top to a paler tint at the bottom. Smooth hard pieces that meet at painted lines: collar, belt, cuffs and boot tops. No gloss, no highlights, no texture besides the gradations.",
}

RECAST = ("The attached picture is a plain render of one character from our small game. Redraw this same character as a physical toy in "
          "the material below. Keep who it is: the same body shape and build, the same colours, the same clothes and features. Simplify "
          "rather than add: nothing new on the costume.")
RECAST_MATERIAL = ("MATERIAL: opaque matte enamel in the cloisonne manner with no metal wire: every area of colour is one flat solid matte "
                   "fill, and a dark bronze-black line of even width is painted flush onto the smooth surface along every boundary between "
                   "colours and around the features. Rigid pieces that meet at painted lines (collar, belt, cuffs, boot tops), solid "
                   "sculpted shells for hair and cloth, nothing thin or dangling. No gloss, no highlights, no texture.")

LOOKS = {
    "cloisonne": "THE LOOK: every character and object is a toy-like figure of opaque matte enamel in the cloisonne manner, with no metal wire: each area of colour is a flat solid fill with at most one hard-edged darker shade, bounded by a dark bronze-black line of even width that is painted on the object itself and stays put as it turns. Figures are built of rigid pieces meeting at painted lines (collar, belt, cuffs, boot tops). About 4 to 5 heads tall, simple shapes, big colour areas, no fine texture, no shiny highlights. Warm, cosy, handmade. An original look, not any existing game.",
    "floating": "THE LOOK: every character is a toy-like figure whose pieces float: head, chest, hips, upper arms, forearms, hands, thighs, shins and feet are separate solid pieces with a small clear gap of air between each, never touching. Each piece is opaque matte enamel in the cloisonne manner: flat solid colour fills bounded by a dark bronze-black painted line, including all round its rim. The gaps stay open when a figure runs or bends. Buildings and objects are in the same flat enamel with painted lines. About 4 to 5 heads tall, simple shapes, big colour areas, no fine texture, no shiny highlights. Warm, cosy, handmade. An original look, not any existing game.",
    "wood": "THE LOOK: every character and object is a smooth painted wooden toy: sanded smooth with no grain, flat matte paint, a dark brown-black line painted along every boundary between colours, and plain wooden peg and dowel joints showing at the neck, shoulders, elbows, hips and knees. Buildings are painted wooden blocks. About 4 to 5 heads tall, simple shapes, big colour areas, no fine texture, no shiny highlights. Warm, cosy, handmade. An original look, not any existing game.",
}
CAST = ("CAST (all friendly, all simplified into the look): a young villager with tousled brown hair, a cream tunic, a brown apron and "
        "olive trousers; a big gentle moss-green cave troll with small tusks and a rope belt; a quiet ninja in a charcoal-indigo hooded "
        "suit with a grey forehead plate; a stocky bearded deckhand in a navy coat, a red bandana and a black tricorn hat; a green "
        "lizardkin with a cream belly, a brown laced vest and bronze shoulder guards; a flamenco dancer with black hair in a bun, a red "
        "rose in it and a black-and-red dress sculpted as one solid shell.")
END = "No UI, no text, no logos."

DREAM = ("The attached picture is a plain render of a small game character: the toy. Draw the dream: the same character as the game's "
         "world imagines them, in the scene and the look below. Keep the toy recognisable in the dream: the same body shape and build, "
         "the same colours, the same clothes and features, nothing added to the costume except what the scene says they hold. The scene, "
         "the light and the feeling are where the dream goes further than the toy.")
DREAMS = {
    "p-troll": ("2026-11-20T06-16-35-cave-troll", "cloisonne", "SCENE: a square portrait, chest-up. The gentle cave troll at his tea stall in the settlement, a black iron kettle steaming beside him, holding a small teacup carefully in his big hand, a shy proud smile. Late afternoon light."),
    "p-ninja": ("2026-11-20T13-52-48-shadow-ninja", "cloisonne", "SCENE: one wide comic panel with a dark panel border and no words. Before dawn on the flat roof of the timber boxing hall, the quiet ninja crouches, seen from a low angle like a film shot, holding a small grey handmade box camera with a brass spout for a lens, looking out over the sleeping town as the sky turns pink."),
    "p-villager": ("2026-11-20T22-46-17-plain-young-villager", "wood", "SCENE: a tall box-art illustration, as on the lid of a toy's box, with no words. The young villager has just arrived and stands looking up, a little bewildered and delighted, beside a big round capsule-toy machine on a patch of lawn, with unfinished grey blocks and a half-built town behind under a big sky."),
    "p-lizardkin": ("2026-11-20T13-52-54-lizardkin-warrior", "floating", "SCENE: a square portrait, waist-up. The earnest lizardkin on the doorstep of his small round-doored stone house, morning light, flowers by the step, standing straight and proud like the last warrior of his people, kindly."),
    "p-pirate": ("2026-11-20T13-52-46-stocky-pirate-deckhand", "cloisonne", "SCENE: a wide establishing shot. Dusk in a beer garden beside a timber hall, strings of warm lights overhead, long tables. The stocky deckhand stands with one boot on a bench, pointing at the horizon like a captain on a deck, pleased with himself."),
    "p-dancer": ("2026-11-20T18-10-09-flamenco-dancer", "wood", "SCENE: a tall poster-like picture with no words. The flamenco dancer on the small wooden stage of her whitewashed house with a terracotta roof and rose-red trim, one arm raised mid-dance, a vintage stage microphone beside her, a few empty chairs waiting in the little plaza in front."),
}


def build():
    prompts, jobs = {}, {}
    for name, material in MATERIALS.items():
        prompts[name], jobs[name] = "\n".join([material, SUBJECT, LAYOUT]), {}
    for name, run, who in (("c-troll-cloisonne", "2026-11-20T06-16-35-cave-troll", "He is a gentle, slightly shy cave troll who runs a tea stall; keep him kind."),
                           ("c-ninja-cloisonne", "2026-11-20T13-52-48-shadow-ninja", "He is a quiet shadow ninja who loves films; hood and mask stay one solid shell.")):
        prompts[name], jobs[name] = "\n".join([RECAST, RECAST_MATERIAL, who, LAYOUT]), {"attach": ["$RUNS/%s/render.png" % run]}
    for key, look in LOOKS.items():
        # The first try at the gameplay camera. Codex drew the toons about a quarter of the screen tall, not an
        # eighth, so it is kept as the "mid shot" and the gameplay camera was asked for again, more firmly.
        prompts["d-%s-mid" % key] = "\n".join(["Draw an in-game screenshot of a small video game, landscape phone-screen shape (16:9), seen from a high three-quarter camera looking down at about 45 degrees: a game of tag on a wide open lawn. At one edge stands a timber hall with arched windows and a string of bunting; scattered on the lawn are a few plain grey placeholder blocks where the world is not built yet. Six small characters mid-run across the field, well spread out, each about one eighth of the screen height, one reaching to tag another.", look, CAST, END])
        jobs["d-%s-mid" % key] = {}
        prompts["d-%s-mid-pixel" % key] = "\n".join(["The attached picture is a frame of our game. Redraw this exact frame, same camera, same characters in the same places, as crisp low-resolution pixel art: as if rendered at 480 by 270 pixels and scaled up with hard square pixels, no anti-aliasing, no blur, no dithering, a limited palette of about 24 colours. Each character is about 34 pixels tall. The dark lines become one-pixel lines that still belong to the figures, the fills stay flat, and every character must still be recognisable at that size.", look, END])
        jobs["d-%s-mid-pixel" % key] = {"attach": ["looks/round-1/full/d-%s-mid.png" % key]}
        prompts["d-%s-gameplay" % key] = "\n".join(["Draw an in-game screenshot of a small video game, landscape phone-screen shape (16:9). The camera is high up and far back, looking down at about 45 degrees, so the lawn fills the whole picture and no sky shows: a game of tag on a wide open lawn, with a few plain grey placeholder blocks where the world is not built yet, and only the front corner of one timber hall with bunting at the top edge. Six characters mid-run, spread far apart across the whole field, one reaching to tag another. IMPORTANT: the characters are small on screen. Each one is only about one eighth of the picture's height, so eight of them stacked would fill it top to bottom, and there is a lot of open grass between them.", look, CAST, END])
        jobs["d-%s-gameplay" % key] = {}
        prompts["d-%s-closeup" % key] = "\n".join(["Draw an in-game screenshot of a quiet moment in a small video game, landscape (16:9), camera close: the cave troll, seen waist-up behind a small wooden tea stall with a steaming black iron kettle, hands a cup of tea to the young villager, seen waist-up in three-quarter view. The look has to hold up this close.", look, CAST, END])
        jobs["d-%s-closeup" % key] = {}
        prompts["d-%s-pixel" % key] = "\n".join(["The attached picture is a frame of our game. Redraw this exact frame, same camera, same characters at the same small size in the same places, as crisp low-resolution pixel art: as if rendered at 480 by 270 pixels and scaled up with hard square pixels, no anti-aliasing, no blur, no dithering, a limited palette of about 24 colours. Each character is about 34 pixels tall. The dark lines become one-pixel lines that still belong to the figures, the fills stay flat, and every character must still be recognisable at that size.", look, END])
        jobs["d-%s-pixel" % key] = {"attach": ["looks/round-1/full/d-%s-gameplay.png" % key]}
    for name, (run, look, scene) in DREAMS.items():
        prompts[name + "-dream"] = "\n".join([DREAM, scene, LOOKS[look], END])
        jobs[name + "-dream"] = {"attach": ["$RUNS/%s/render.png" % run]}
    prompts["p-stall-dream"] = "\n".join([
        "The two attached pictures are plain renders of two small game characters: the toys, a cave troll and a lizardkin, who are roommates. Draw the dream: the same two characters as the game's world imagines them, in the scene and the look below. Keep both toys recognisable: the same body shapes, colours, clothes and features, nothing added to the costumes. The scene, the light and the feeling are where the dream goes further than the toys.",
        "SCENE: a comic strip of three panels side by side with dark panel borders and no words. Panel 1: the troll and the lizardkin carry a plank and a black iron kettle across a lawn. Panel 2: they stand back to look at a small finished stall with the kettle and a long loaf of bread on it. Panel 3: the troll pours tea for the lizardkin; both content.",
        LOOKS["cloisonne"], END])
    jobs["p-stall-dream"] = {"attach": ["$RUNS/2026-11-20T06-16-35-cave-troll/render.png", "$RUNS/2026-11-20T13-52-54-lizardkin-warrior/render.png"]}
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
