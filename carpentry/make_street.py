"""Writes cottage/levels/street.json (the boardwalk street and the troll's tea shop) and the two labs beside it,
street-walks-pieces.json and street-pieces.json. Free.

    python3 carpentry/joinery.py && python3 carpentry/street.py && python3 carpentry/make_street.py

Round four of the carpentry studio (carpentry/STUDIO.md, "Round four: the street"). A street 40 m long running east to
west, boardwalks raised half a metre on both sides, a muddy street between with a plank crossing at the tea shop's door.
North side, facing the camera's south corners: the general store, the troll's tea shop (a room, its inside shown when
the front wall is cut away), the hardware store and the boot shop, each a false front with an awning over the walk.
South side: the walk laid most of the way, its last ten metres only joists, and the next shop front framed: the
pirate's work. Hitching rails and a trough at the street's edge, lamps along the walks.

Every piece is a joinery recipe (carpentry/street.py) in the one wood batch, or a catalogue mesh where one fits (the
lamps, a tree or two). Signs and painted fronts are pictures on one quad (carpentry/paint.py, cottage/paint/street.png).

The labs set the pieces side by side for round four's questions: street-walks-pieces holds the boardwalk at 5, 10, 20
and 40 m, four ways (planks of boards, one deck board planked in paint, the paint every seam true, one plain board);
street-pieces holds the false fronts two ways, a cup, a pot, and the tray of twelve cups near, far and as a card.

Measures: metres, x east, y south; a room's items from its own north-west inside corner.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.dirname(HERE)
LEVELS = os.path.join(REPO, "cottage", "levels")
RECIPES = json.load(open(os.path.join(REPO, "cottage", "joinery.json")))["recipes"]
import street as ST  # noqa: E402

W, D = 40, 27
FLOOR_Z = 0.45            # the ground floor: its boards' top (0.5 with the boards) level with the boardwalks
N_WALK = (10.0, 12.4)     # the north walk, y from the shop fronts to the street edge
S_WALK = (19.2, 21.6)
TEA_AT, TEA_W, TEA_D = [8.5, 3.0], 9.5, 7.0
DOOR_X = TEA_AT[0] + 2.6 + 0.8    # the tea shop's door, and the crossing in front of it
UNFINISHED = (29.0, 38.6)         # the south walk's last stretch: joists only


# the clusters swapped for a card far off, and how far nearer the camera each card is drawn (half its depth, for the low ones)
CARDED = {"teapot-shelves": 0.0, "cup-rack": 0.0, "cups-tray": 0.45, "table-set-0": 0.4, "table-set-1": 0.4, "table-set-2": 0.4, "troll-set": 0.7}


def kit(kinds, used, kind, recipe, name=None, group="The street", **extra):
    r = RECIPES[recipe]
    used.add(recipe)
    k = {"name": name or r["name"], "group": group, "w": r["w"], "d": r["d"], "h": r["h"], "price": 20, "vis": 0.5, "joinery": recipe, "new": True,
         "triangles": r["triangles"], "wood": True}
    k.update(extra)
    kinds[kind] = k
    return kind


def walk_recipe(name, length, way, steps, unfinished=None):
    """A boardwalk section of the street's own length (its recipe written here, into the level)."""
    return ST.boardwalk(length, way=way, steps=steps, unfinished=unfinished, name=name)


def street():
    kinds, used, own = {}, set(), {}
    # the street's two walks: one long board each, planked in paint (question 1 and 2 chose this; see STUDIO.md)
    n_len, s_len = 39.0, 39.0
    own["walk-north"] = walk_recipe("The north boardwalk, 39 m (one deck board planked in paint)", n_len, "seams", steps=[DOOR_X - 20.0, 36.8 - 20.0])
    # the south walk stands turned (its street edge north): its own x runs west, so the places are mirrored
    own["walk-south"] = walk_recipe("The south boardwalk, 39 m, its east end still joists", s_len, "seams", steps=[-(DOOR_X - 20.0)],
                                    unfinished=(-(UNFINISHED[1] - 20.0), -(UNFINISHED[0] - 20.0)))
    for k, r in own.items():
        from joinery import triangles  # noqa: E402
        r["triangles"] = triangles(r)
        RECIPES[k] = r
        kit(kinds, used, k, k, flat=True)
    for k in ("shop-store-card", "shop-hardware-card", "shop-boots-card", "awning-store", "awning-hardware", "awning-boots", "crossing",
              "hitching-rail", "water-trough", "framed-front", "sun-bench", "menu-board", "lizardkin-standin", "troll-standin",
              "counter", "bread-board", "loaf-basket", "tea-caddies", "cups-tray", "stove", "kettle", "big-table", "big-bench", "small-table", "stool",
              "window-seat", "table-set-0", "table-set-1", "table-set-2", "troll-set", "barrel", "box", "bench", "sawhorse", "plank", "lumber-stack"):
        kit(kinds, used, k, k)
    kinds["crossing"]["flat"] = True
    for k in ("teapot-shelves", "cup-rack"):
        kit(kinds, used, k, k, mount="wall")   # hung on a wall: they go with it when the cutaway takes it
    for k in ("tea-front", "tea-awning"):
        kit(kinds, used, k, k)                  # outside the south wall, hung on it (`hangsOn`): the cutaway takes them with it
    kinds["pirate-standing"] = {"name": "The pirate, standing", "group": "Figures", "w": 0.6, "d": 0.5, "h": 1.7, "figure": True, "proxy": "#1f2c4d"}
    kit(kinds, used, "lamp-post", "lamp-post")
    kinds["lamp-post"]["lamp"] = {"colour": "#ffd08a", "range": 4.5, "at": [0.8, 0.5, 0.79]}
    kinds["stove"]["fire"] = {"warmth": 4, "range": 3.2, "colour": "#ff9a3c", "at": [0.5, 0.5, 0.25]}
    kinds["kettle"]["about"] = "The kettle of tea: always pours, and is never quite empty (a wondrous artifact; canon)"
    kinds["bread-board"]["about"] = "The bread: a slice meets a toon's need for a good meal (a wondrous artifact; canon)"

    # ---------- the tea shop: a room, its false front and porch roof hung on its south wall ----------
    tea = {"id": "tea-shop", "name": "The troll's tea shop", "kind": "shop", "floor": 0, "at": TEA_AT, "w": TEA_W, "d": TEA_D, "ceiling": 3.6,
           "finish": {"floor": "boards-pale", "wall": "plaster-cream", "outside": "clapboard-cream"},
           "door": {"wall": "S", "at": 2.6, "width": 1.6, "height": 2.8, "front": True},
           "windows": [{"wall": "S", "at": 5.4, "width": 3.0, "sill": 0.7, "head": 2.5, "looksAt": "the street, and the sun on the porch", "view": 0.9, "glow": 0.4},
                       {"wall": "E", "at": 1.6, "width": 1.6, "sill": 0.9, "head": 2.4, "looksAt": "the hardware store", "view": 0.5, "glow": 0.35},
                       {"wall": "W", "at": 3.0, "width": 1.2, "sill": 0.9, "head": 2.4, "looksAt": "the general store", "view": 0.5, "glow": 0.35}],
           "site": {"walk": 4, "links": [], "seclusion": 0.3, "about": "the counter with the bread and the kettle, teapots by glaze, tables for a troll and for small guests"},
           "traits": ["Everything in rows", "A counter at a troll's height", "A sunny window seat"]}
    inside = [
        {"kind": "teapot-shelves", "x": 1.8, "y": 0.18, "rot": 0},
        {"kind": "cup-rack", "x": 4.5, "y": 0.12, "rot": 0},
        {"kind": "stove", "x": 6.9, "y": 0.6, "rot": 0},
        {"kind": "kettle", "x": 6.85, "y": 0.62, "rot": 0, "on": "stove", "h": 0.89},
        {"kind": "counter", "x": 3.2, "y": 2.2, "rot": 0},
        {"kind": "bread-board", "x": 1.7, "y": 2.22, "rot": 0, "on": "counter", "h": 1.05},
        {"kind": "loaf-basket", "x": 2.55, "y": 2.2, "rot": 0, "on": "counter", "h": 1.05},
        {"kind": "tea-caddies", "x": 3.6, "y": 1.95, "rot": 0, "on": "counter", "h": 1.05},
        {"kind": "cups-tray", "x": 4.75, "y": 2.25, "rot": 0, "on": "counter", "h": 1.05},
        {"kind": "troll-standin", "x": 3.0, "y": 1.12, "rot": 0},
        {"kind": "big-table", "x": 7.6, "y": 3.95, "rot": 0},
        {"kind": "big-bench", "x": 7.6, "y": 2.9, "rot": 0},
        {"kind": "troll-set", "x": 7.6, "y": 3.95, "rot": 0, "on": "big-table", "h": 1.0},
        {"kind": "window-seat", "x": 6.9, "y": 6.68, "rot": 180},
        # (on the wall, not in the room: `on` keeps them where they are put, `hangsOn` gives them the wall's cutaway)
        {"kind": "tea-front", "x": 4.75, "y": TEA_D + 0.3, "rot": 0, "hangsOn": "S", "on": "the south wall"},
        {"kind": "tea-awning", "x": 3.4, "y": TEA_D + 0.13 + 1.15, "rot": 0, "hangsOn": "S", "on": "the south wall"},
    ]
    for k, (tx, ty) in enumerate(((1.1, 3.9), (1.1, 5.75), (5.0, 5.35))):   # small tables for small guests, a stool each side
        inside += [{"kind": "small-table", "x": tx, "y": ty, "rot": 0}, {"kind": "table-set-%d" % k, "x": tx, "y": ty, "rot": 0, "on": "small-table", "h": 0.72},
                   {"kind": "stool", "x": round(tx - 0.62, 3), "y": ty, "rot": 0}, {"kind": "stool", "x": round(tx + 0.62, 3), "y": ty, "rot": 0}]
    for it in inside:
        it.update({"room": "tea-shop", "floor": 0})
    # question 4: the clusters of small things (cups, pots) are the recipe from Close in, and a card baked from that recipe
    # further out (scripts/cottage/bake_card.py card-<name> <name> --recipe --sizes 24,16,12,8): two triangles where a cup is a
    # pixel or two. The level swaps at 32 px a metre (site.lod_from), not Room's 24: at Room a cup is still three pixels
    for it in [x for x in inside if x["kind"] in CARDED]:
        it["lod"] = "near"
        inside.append({**it, "kind": it["kind"] + "-card", "lod": "far"})
    for k, ahead in CARDED.items():
        r = RECIPES[k]
        kinds[k + "-card"] = {"name": r["name"] + " (far: a card baked from the recipe)", "group": "The street", "w": r["w"], "d": r["d"], "h": r["h"], "price": 20, "vis": 0.5,
                              "card": "card-" + k, "card_ahead": ahead, "new": True, **({"mount": "wall"} if kinds[k].get("mount") else {})}

    # ---------- the street ----------
    nmid, smid = sum(N_WALK) / 2, sum(S_WALK) / 2
    land = [
        {"kind": "walk-north", "x": 20.0, "y": nmid, "rot": 0, "h": -0.5},
        {"kind": "walk-south", "x": 20.0, "y": smid, "rot": 180, "h": -0.5},
        {"kind": "crossing", "x": DOOR_X, "y": 15.8, "rot": 0},
        {"kind": "shop-store-card", "x": 4.0, "y": 7.0, "rot": 0}, {"kind": "awning-store", "x": 4.0, "y": 11.15, "rot": 0},
        {"kind": "shop-hardware-card", "x": 25.5, "y": 7.0, "rot": 0}, {"kind": "awning-hardware", "x": 25.5, "y": 11.15, "rot": 0},
        {"kind": "shop-boots-card", "x": 32.6, "y": 7.25, "rot": 0}, {"kind": "awning-boots", "x": 32.6, "y": 11.15, "rot": 0},
        {"kind": "hitching-rail", "x": 4.0, "y": 12.8, "rot": 0}, {"kind": "hitching-rail", "x": 24.5, "y": 12.8, "rot": 0},
        {"kind": "water-trough", "x": 27.6, "y": 13.0, "rot": 0},
        {"kind": "hitching-rail", "x": 6.0, "y": 18.8, "rot": 0},
        {"kind": "sun-bench", "x": 16.6, "y": 10.75, "rot": 0},
        {"kind": "lizardkin-standin", "x": 16.75, "y": 10.85, "rot": 0, "on": "sun-bench"},
        {"kind": "menu-board", "x": 15.1, "y": 11.85, "rot": 0},
        {"kind": "barrel", "x": 22.95, "y": 10.5, "rot": 0}, {"kind": "barrel", "x": 23.6, "y": 10.45, "rot": 0},
        {"kind": "box", "x": 1.6, "y": 10.45, "rot": 0}, {"kind": "box", "x": 1.6, "y": 10.45, "rot": 0, "on": "box", "h": 0.95},
        {"kind": "bench", "x": 32.6, "y": 10.4, "rot": 0},
        {"kind": "bench", "x": 22.0, "y": 20.6, "rot": 180},
        # the south lot: the pirate's work
        {"kind": "woodpile-summer", "x": 20.6, "y": 5.2, "rot": 0},
        {"kind": "framed-front", "x": 8.0, "y": 23.2, "rot": 180},
        {"kind": "sawhorse", "x": 12.6, "y": 23.6, "rot": 90}, {"kind": "sawhorse", "x": 14.0, "y": 23.6, "rot": 90},
        {"kind": "plank", "x": 13.3, "y": 23.6, "rot": 0, "on": "sawhorse", "h": 0.62},
        {"kind": "lumber-stack", "x": 33.6, "y": 23.6, "rot": 0},
        {"kind": "box", "x": 30.8, "y": 23.4, "rot": 90},
        # lamps (the catalogue's) and green
        {"kind": "lamp-post", "x": 7.75, "y": 11.9, "rot": 0}, {"kind": "lamp-post", "x": 19.5, "y": 11.9, "rot": 0},
        {"kind": "lamp-post", "x": 36.0, "y": 11.9, "rot": 0}, {"kind": "lamp-post", "x": 16.2, "y": 19.7, "rot": 0},
        {"kind": "tree-birch", "x": 37.5, "y": 4.0, "rot": 0}, {"kind": "tree-fir", "x": 1.2, "y": 1.5, "rot": 0},
        {"kind": "shrub-round", "x": 37.0, "y": 8.6, "rot": 0}, {"kind": "fern-clump", "x": 29.4, "y": 9.2, "rot": 0},
        {"kind": "tree-broadleaf", "x": 20.0, "y": 25.4, "rot": 0},
    ]
    paths = [{"id": "to-the-yard", "surface": "gravel", "width": 1.2, "pts": [[16.0, 21.7], [16.0, 24.6], [30.0, 24.6]]}]
    patios = [{"id": "north-walk", "surface": "none", "up": 0.5, "x0": 0.5, "y0": N_WALK[0], "x1": 39.5, "y1": N_WALK[1]},
              {"id": "south-walk", "surface": "none", "up": 0.5, "x0": 0.5, "y0": S_WALK[0], "x1": UNFINISHED[0], "y1": S_WALK[1]},
              {"id": "ruts-n", "surface": "ruts", "up": 0.035, "x0": 0.0, "y0": 14.3, "x1": 40.0, "y1": 14.75},
              {"id": "ruts-s", "surface": "ruts", "up": 0.035, "x0": 0.0, "y0": 16.85, "x1": 40.0, "y1": 17.3},
              {"id": "street", "surface": "mud", "up": 0.02, "x0": 0.0, "y0": N_WALK[1], "x1": 40.0, "y1": S_WALK[0]}]

    pirate = copy.deepcopy(json.load(open(os.path.join(LEVELS, "carpentry.json")))["occupants"][0])
    stops = [
        ("planks", "Carries planks from the stack", 15.0, 15.4, {"x": 33.6, "y": 22.6}, "S", "reach", ("purpose", 0.85, "Good pine, and plenty", "the lumber stack at the end of the south lot, decking for the last ten metres")),
        ("deck", "Lays decking on the south walk", 15.4, 16.4, {"x": 28.4, "y": 20.4}, "E", "reach", ("purpose", 0.9, "Ten metres to go", "the joists laid to the end, the deck stacked beside them, a plank at a time")),
        ("frame", "Frames the next shop front", 16.4, 17.3, {"x": 8.0, "y": 22.3}, "S", "reach", ("character", 0.9, "Square and true", "studs every sixty, the header in, the weatherboards begun at one corner")),
        ("rail", "Mends a hitching rail", 17.3, 17.9, {"x": 4.0, "y": 13.4}, "N", "reach", ("purpose", 0.8, "A good post", "the store's rail set straight again")),
        ("tea", "Tea at the troll's counter", 17.9, 19.2, {"room": "tea-shop", "x": 4.6, "y": 3.0}, "N", "idle", ("comfort", 1.0, "Never quite empty", "the kettle on the stove, the cups in rows, a slice of the bread")),
        ("dusk", "Sits out on the boardwalk at dusk", 19.2, 20.5, {"x": 27.4, "y": 11.6}, "S", "idle", ("comfort", 0.95, "The lamps come on", "the street in lamplight, the tea shop's windows warm, his boardwalk under his boots")),
    ]
    pirate["schedule"] = [{"do": d, "label": l, "t0": a, "t1": b} for d, l, a, b, *_ in stops]
    pirate["day"] = {"about": "His afternoon on the street: the south walk's last stretch, the next shop front, a rail, tea at the troll's, the boardwalk at dusk. His sprite is the deckhand sheet.",
                     "from": 15, "to": 20.5,
                     "stops": [{"do": d, "label": l, "t0": a, "t1": b, "at": at, "face": f, "pose": p, "moodlet": {"need": m[0], "score": m[1], "title": m[2], "why": m[3]}}
                               for d, l, a, b, at, f, p, m in stops]}
    pirate["brief"] = ["Lay the last ten metres of the south boardwalk", "Frame the next shop front", "Set a hitching rail straight", "Take tea at the troll's", "Sit out on the boardwalk at dusk"]
    pirate["delights"] = [{"id": "the-walk", "say": "his boardwalk, true end to end", "test": "walk-south on the street"},
                          {"id": "the-tea", "say": "a cup that is never quite empty", "test": "kettle in the tea shop"}]
    pirate["who"] = "A stocky deckhand who believes he is a captain. On the new street he is the carpenter: he laid the boardwalks and is framing the next shop front, and he takes his tea at the troll's."
    pirate["now"] = {"do": "deck", "x": 28.4, "y": 20.4, "rot": 0, "pose": "standing"}

    occupants = [pirate]
    # HOOK: the troll and the lizardkin walk their own days once their sprites are baked (the paid step in STUDIO.md, round
    # four: just cottage-figure troll / lizardkin); until then their block stand-ins stand in the shop and on the porch
    for who, height, pace, stand_in, days, about in (
        ("troll", 2.5, 0.8, "troll-standin", [
            ("pour", "Pours tea at the counter", 15.0, 17.0, {"room": "tea-shop", "x": 3.0, "y": 1.2}, "S", "reach", ("purpose", 1.0, "Never quite empty", "the kettle of tea, a cup for whoever comes in, the cups set back in their rows")),
            ("tidy", "Wipes the tables, in order", 17.0, 17.6, {"room": "tea-shop", "x": 1.9, "y": 4.6}, "W", "reach", ("purpose", 0.9, "Everything in its row", "three small tables, a stool each side, each cup on its saucer")),
            ("kettle", "Minds the kettle", 17.6, 19.4, {"room": "tea-shop", "x": 6.9, "y": 1.4}, "N", "reach", ("comfort", 0.95, "The stove ticking", "the copper kettle on the iron stove, the teapots by glaze behind")),
            ("sit", "Sits at his own table", 19.4, 20.5, {"room": "tea-shop", "x": 6.3, "y": 3.0}, "E", "idle", ("comfort", 1.0, "A very small teacup", "his own table, his own bench, the street's lamps coming on"))],
         "A huge, heavy cave troll, slow and gentle, his small head sunk between massive shoulders. Fussy: the cups in rows, the pots by glaze. He keeps the tea shop, the kettle and the bread."),
        ("lizardkin", 1.9, 1.0, "lizardkin-standin", [
            ("sun", "Suns on the porch bench", 15.0, 18.0, {"x": 16.6, "y": 11.3}, "S", "idle", ("comfort", 1.0, "Warm boards", "the sunny end of the porch, his bench, the street going by")),
            ("bread", "Carries the bread to the tables", 18.0, 19.0, {"room": "tea-shop", "x": 2.0, "y": 4.8}, "W", "reach", ("purpose", 0.9, "A slice each", "the bread, cut neat, a slice meets a toon's need for a good meal")),
            ("window", "The window seat, the last of the sun", 19.0, 20.5, {"room": "tea-shop", "x": 6.9, "y": 6.1}, "S", "idle", ("comfort", 1.0, "The last of the sun", "the long window seat under the south window"))],
         "An upright lizard-folk, proud and literal-minded, who likes the sun. He shares the stall, now the shop, with the troll: the porch's sunny end and the window seat are his.")):
        if not os.path.exists(os.path.join(REPO, "cottage", "sprites", who + ".json")):
            continue
        o = copy.deepcopy(pirate)
        o.update({"id": who, "name": "The " + who, "short": "The " + who, "sprite": who, "pace_m_s": pace, "height": height, "who": about, "figure": stand_in,
                  "brief": [d[1] for d in days], "delights": [], "like": ""})
        o["schedule"] = [{"do": d, "label": l, "t0": a_, "t1": b_} for d, l, a_, b_, *_ in days]
        o["day"] = {"about": "His afternoon at the tea shop.", "from": 15, "to": 20.5,
                    "stops": [{"do": d, "label": l, "t0": a_, "t1": b_, "at": at, "face": f, "pose": po, "moodlet": {"need": m[0], "score": m[1], "title": m[2], "why": m[3]}} for d, l, a_, b_, at, f, po, m in days]}
        o["now"] = {"do": days[0][0], **{k: v for k, v in days[0][4].items()}, "rot": 0, "pose": "standing"}
        occupants.append(o)
        inside[:] = [it for it in inside if it["kind"] != stand_in]
        land[:] = [it for it in land if it["kind"] != stand_in]

    lights = {"about": "Two pendants in the tea shop and the stove's fire; the street's lamps are recipe lamp posts.",
              "fittings": [{"id": "tea-counter", "kind": "pendant", "floor": 0, "room": "tea-shop", "x": 3.2, "y": 2.6, "h": 3.0, "colour": "#ffd9a0", "range": 3.6, "on": "dusk"},
                           {"id": "tea-tables", "kind": "pendant", "floor": 0, "room": "tea-shop", "x": 6.4, "y": 4.6, "h": 3.0, "colour": "#ffd9a0", "range": 3.8, "on": "dusk"}]}
    spots = [
        {"id": "tea-inside", "name": "The tea shop, inside", "box": [TEA_AT[0], TEA_AT[1], TEA_AT[0] + TEA_W, TEA_AT[1] + TEA_D], "top": 2.4},
        {"id": "counter", "name": "The counter and the stove", "box": [TEA_AT[0] + 0.5, TEA_AT[1], TEA_AT[0] + 9.3, TEA_AT[1] + 3.0], "top": 2.4},
        {"id": "porch", "name": "The tea shop's porch", "box": [8.5, 9.4, 18.5, 12.6], "top": 2.6},
        {"id": "street", "name": "The street", "box": [0.0, 9.0, 40.0, 22.0], "top": 3.5},
        {"id": "south-lot", "name": "The pirate's work", "box": [4.0, 19.0, 39.0, 25.5], "top": 4.3},
    ]
    level = {
        "format": "forge-level/1", "id": "street", "name": "The boardwalk street: the troll's tea shop",
        "lede": "A new street of false-front shops on raised boardwalks, and the troll's tea shop in the middle, its kettle on. Everything is built from the shared wood; the signs are painted pixel by pixel.",
        "about": "Made by carpentry/make_street.py from cottage/joinery.json (carpentry/joinery.py, carpentry/street.py); signs and painted fronts from cottage/paint/street.png (carpentry/paint.py). See carpentry/STUDIO.md, round four. The tea shop is proposed canon: the troll and the lizardkin's stall grown into a shop.",
        "measures": "metres; x east, y south; a room's north-west inside corner is its own 0,0",
        "grid": 0.125, "catalogue": "../catalogue.json", "paint": "street", "impostors": "street",
        "site": {"w": W, "d": D, "season": "summer", "fireflies": True, "top": 6.9, "lod_from": 32},
        "time": {"hour": 16.5, "dusk": 0.3},
        "motif": {"name": "sage, cream and copper", "about": "the tea shop's sage and cream, copper for the kettle, the china in four glazes; the street's fronts in cream, navy and oxblood"},
        "kinds": kinds,
        "joinery": {k: RECIPES[k] for k in sorted(used)},
        "floors": [{"index": 0, "z": FLOOR_Z, "name": "Ground (level with the boardwalks)"}],
        "buildings": [{"id": "tea-shop", "name": "The tea shop", "rooms": ["tea-shop"], "focus": [TEA_AT[0] + TEA_W / 2, TEA_AT[1] + TEA_D / 2],
                       "roofs": [{"kind": "gable", "ridge": "NS", "over": [TEA_AT[0], TEA_AT[1], TEA_AT[0] + TEA_W, TEA_AT[1] + TEA_D], "eaves": FLOOR_Z + 3.6, "rise": 1.6, "overhang": 0.15}],
                       "chimneys": []}],
        "rooms": [tea],
        "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []},
        "layout": {"items": inside},
        "landscape": {
            "about": "The street east to west: the north walk and its shops, the mud and its ruts, the south walk (its east end only joists) and the pirate's lot behind.",
            "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (W // 2) for _ in range(-(-D // 2))]},
            "paths": paths, "patios": patios, "fences": [],
            "zones": [{"id": "street", "kind": "outdoor-room", "x0": 0, "y0": N_WALK[0], "x1": W, "y1": S_WALK[1], "about": "the boardwalks and the street between"},
                      {"id": "south-lot", "kind": "outdoor-room", "x0": 4, "y0": S_WALK[1], "x1": 39, "y1": 26, "about": "the pirate's work: a framed front, sawhorses, the lumber"}],
            "items": land,
            "backdrop": {"about": "None: where the street stands is proposed canon (carpentry/STUDIO.md, round four).", "resort": []},
        },
        "lights": lights,
        "spots": spots,
        "occupants": occupants,
        "efficiency": {"pairs": [[k, k + "-card"] for k in CARDED], "crawl": ["walk-north", "walk-south", "shop-store-card", "awning-store"]},
    }
    with open(os.path.join(LEVELS, "street.json"), "w") as f:
        json.dump(level, f, indent=1)
        f.write("\n")
    print("LEVEL written cottage/levels/street.json:", len(inside), "in the tea shop,", len(land), "on the street,", len(kinds), "kinds,", len(used), "recipes")


def lab(id_, name, lede, rows, w, d, pairs=(), crawl=(), paint_=None, extra_kinds=None, extra_items=()):
    """A line-up: each row a list of (kind, recipe) set out west to east with a gap, rows north to south."""
    kinds, used, items, labels = {}, set(), [], []
    y = 1.5
    for title, row, gap, depth in rows:
        x = 1.0
        cards = []
        for kind, recipe in row:
            kit(kinds, used, kind, recipe, group="Round four")
            r = RECIPES[recipe]
            items.append({"kind": kind, "x": round(x + r["w"] / 2, 3), "y": round(y + depth / 2, 3), "rot": 0})
            x += r["w"] + gap
            cards.append({"n": len(items), "title": r["name"], "variable": "%d triangles" % r["triangles"], "hypothesis": "", "result": None})
        labels.append({"title": title, "cards": cards})
        y += depth
    kinds.update(extra_kinds or {})
    items += list(extra_items)
    for k in kinds.values():
        k["flat"] = True
    level = {"format": "forge-level/1", "id": id_, "name": name, "lede": lede,
             "about": "Made by carpentry/make_street.py. Measured by scripts/cottage/efficiency.py and carpentry/street_measure.py (carpentry/STUDIO.md, round four).",
             "measures": "metres; x east, y south", "grid": 0.125, "catalogue": "../catalogue.json",
             "site": {"w": w, "d": d, "season": "summer", "top": 3.0, "lod_from": 24},
             "time": {"hour": 16.5, "dusk": 0.3}, "kinds": kinds, "joinery": {k: RECIPES[k] for k in sorted(used)},
             "floors": [{"index": 0, "z": 0, "name": "Ground"}], "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []},
             "layout": {"items": []},
             "landscape": {"about": "The line-up.", "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (w // 2) for _ in range(-(-d // 2))]}, "paths": [], "patios": [], "fences": [], "zones": [], "items": items,
                           "backdrop": {"about": "", "resort": []}},
             "lights": {"about": "", "fittings": []}, "spots": [], "labels": {"title": "The pieces", "about": "", "rows": labels}, "occupants": [],
             "efficiency": {"pairs": [list(p) for p in pairs], "crawl": list(crawl)}}
    if paint_:
        level["paint"] = paint_
    with open(os.path.join(LEVELS, id_ + ".json"), "w") as f:
        json.dump(level, f, indent=1)
        f.write("\n")
    print("LEVEL written cottage/levels/%s.json: %d pieces" % (id_, len(items)))


def labs():
    rows = []
    for way in ("boards", "seams", "naive", "flat"):
        rows.append(("Boardwalks: " + way, [("bw-%s-%d" % (way, L), "bw-%s-%d" % (way, L)) for L in (5, 10, 20)], 1.5, 3.4))
    for way in ("boards", "seams", "naive", "flat"):
        rows.append(("Boardwalks, 40 m: " + way, [("bw-%s-40" % way, "bw-%s-40" % way)], 1.0, 3.4))
    rows.append(("Planks 0.3 m wide", [("bw-boards-wide-20", "bw-boards-wide-20")], 1.0, 3.4))
    lab("street-walks-pieces", "The street's boardwalks, four ways, front to the south",
        "Round four's questions 1 and 2: a boardwalk at 5, 10, 20 and 40 m, its deck a board a plank, one board planked in paint, one board with every seam painted true, and one plain board.",
        rows, 44, 34, crawl=["bw-boards-20", "bw-seams-20", "bw-naive-20", "bw-flat-20"])
    rows = [("False fronts, two ways", [("front-%s-%s" % (s, way), "front-%s-%s" % (s, way)) for s in ("store", "hardware") for way in ("boards", "card")], 1.2, 2.0),
            ("Shops, two ways", [("shop-store-boards", "shop-store-boards"), ("shop-store-card", "shop-store-card")], 1.5, 7.5),
            ("A cup, a pot, twelve cups", [("teacup", "teacup"), ("teapot", "teapot"), ("cups-tray", "cups-tray"), ("cups-tray-plain", "cups-tray-plain"),
                                           ("cups-tray-far", "cups-tray-far"), ("cup-rack", "cup-rack"), ("teapot-shelves", "teapot-shelves")], 0.8, 1.5)]
    lab("street-pieces", "The street's pieces, two ways, front to the south",
        "Round four's questions 3 and 4: false fronts of boards and as one painted card; a teacup, a teapot, and a tray of twelve cups near, far and as a card.",
        rows, 32, 14, pairs=[["front-store-boards", "front-store-card"], ["front-hardware-boards", "front-hardware-card"], ["shop-store-boards", "shop-store-card"],
                             ["cups-tray", "cups-tray-far"], ["cups-tray", "cups-tray-plain"], ["cups-tray", "cups-tray-card"]], crawl=["front-store-card", "front-store-boards"], paint_="street",
        # the tray of cups as a card baked from its recipe (scripts/cottage/bake_card.py card-cups-tray cups-tray --recipe), set beside the rest
        extra_kinds={"cups-tray-card": {"name": "Tray of 12 teacups, a card baked from the recipe", "group": "Round four", "w": RECIPES["cups-tray"]["w"], "d": RECIPES["cups-tray"]["d"],
                                        "h": RECIPES["cups-tray"]["h"], "price": 20, "vis": 0.5, "card": "card-cups-tray", "card_ahead": 0.45, "new": True}},
        extra_items=[{"kind": "cups-tray-card", "x": 15.5, "y": 11.75, "rot": 0}])


if __name__ == "__main__":
    street()
    labs()
