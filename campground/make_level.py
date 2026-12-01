"""Writes cottage/levels/campground.json: Theodore's grass as a level of the dollhouse game. Free; no Blender, no TRELLIS.

    python3 campground/make_level.py

The grass at true scale (44 by 26 metres, the size of sets/grass), x east and y south from its north-west corner, so a
point in sets/grass/set.json (x, z) is (x + 22, z + 13) here. Its neighbours stand round the edge as the far, hazed
blocks with lit windows that the cottage level uses for the resort. Every piece is a kind from catalogue/resort.json or
cottage/catalogue.json, or one of this level's own stand-ins (`kinds`, below): a greybox of the right size until its
TRELLIS mesh is made (campground/DESIGN.md, "The shopping list").
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "cottage", "levels", "campground.json")

W, D = 44, 26
CANVAS = ["#eadfc2", "#cdbf9c"]   # a tent's roof: canvas on top, its shaded edge

# ---------- the greybox stand-ins the level began with ----------
# Since the paid step these kinds live in catalogue/resort.json (the general ones) and cottage/catalogue.json (the story ones), each with
# its mesh. The level keeps its own copy (a greybox, no mesh) only of the figure, and of any kind whose mesh is not good enough yet (GREYBOX).
GREYBOX = set()   # kinds whose TRELLIS mesh was judged not good enough: drawn as greyboxes until a retry (campground/DESIGN.md)
KINDS = {
    "campfire": {"name": "Campfire in a ring of stones", "group": "Campground", "w": 1.0, "d": 1.0, "h": 0.55, "price": 40, "vis": 0.8, "outdoor": "only",
                 "fire": {"warmth": 6, "range": 5.5, "colour": "#ff9a3c", "at": [0.5, 0.5, 0.6]}, "glow": {"kind": "fire", "box": [0.2, 0.2, 0.25, 0.8, 0.8, 1.0]},
                 "smoke": True, "proxy": "#8f8a84", "new": True},
    "log-bench": {"name": "Log bench", "group": "Campground", "w": 1.75, "d": 0.5, "h": 0.45, "price": 35, "vis": 0.6, "outdoor": "only",
                  "seat": {"comfort": 0.5}, "proxy": "#8a5a36", "new": True},
    "field-desk": {"name": "Folding field desk", "group": "Campground", "w": 1.0, "d": 0.5, "h": 0.75, "price": 70, "vis": 0.7,
                   "surface": {"h": 0.72, "work": True}, "proxy": "#b5683a", "new": True},
    "camp-lantern": {"name": "Camp lantern", "group": "Campground", "w": 0.25, "d": 0.25, "h": 0.35, "price": 18, "vis": 0.2, "mount": "top", "outdoor": "both",
                     "lamp": {"lux": 140, "range": 2.6, "colour": "#ffc76a", "small": True, "at": [0.5, 0.5, 0.6]}, "glow": {"kind": "lamp", "box": [0.1, 0.1, 0.2, 0.9, 0.9, 0.8]},
                     "proxy": "#e8c36a", "new": True},
    "camp-trunk": {"name": "Explorer's trunk", "group": "Campground", "w": 0.875, "d": 0.5, "h": 0.5, "price": 60, "vis": 0.5, "luggage": {"cases": 1, "trunk": True},
                   "storage": {"fold": 4}, "proxy": "#7c4a30", "new": True},
    "specimen-shelf": {"name": "Naturalist's shelf (bird book, field glasses, a nest)", "group": "Campground", "w": 1.0, "d": 0.25, "h": 0.45, "price": 30, "vis": 0.5,
                       "mount": "wall", "hang": 1.05, "touch": "nature", "proxy": "#b5683a", "new": True},
    "glove-peg": {"name": "Peg with boxing gloves", "group": "Campground", "w": 0.5, "d": 0.15, "h": 0.5, "price": 12, "vis": 0.3, "mount": "wall", "hang": 0.95,
                  "touch": "gloves", "proxy": "#b5483f", "new": True},
    "bunk-bed": {"name": "Bunk bed", "group": "Campground", "w": 1.0, "d": 2.0, "h": 1.6, "price": 160, "vis": 1.3, "tall": True,
                 "bed": {"sleeps": 2, "len": 1.95, "comfort": 0.6}, "proxy": "#9a6b47", "new": True},
    "chuck-box": {"name": "Camp kitchen box", "group": "Campground", "w": 1.25, "d": 0.5, "h": 1.0, "price": 90, "vis": 0.9, "outdoor": "only",
                  "surface": {"h": 0.85, "work": True}, "kettle": True, "storage": {"fold": 3}, "proxy": "#c98a4a", "new": True},
    "lantern-post": {"name": "Lantern on a post", "group": "Campground", "w": 0.5, "d": 0.5, "h": 1.9, "price": 45, "vis": 0.6, "outdoor": "only",
                     "lamp": {"lux": 120, "range": 3.4, "colour": "#ffc45e", "at": [0.5, 0.5, 0.85]}, "glow": {"kind": "lamp", "box": [0.15, 0.15, 0.72, 0.85, 0.85, 0.95]},
                     "proxy": "#5a4a3a", "new": True},
    "string-post": {"name": "Post with a string of bulbs", "group": "Campground", "w": 0.3, "d": 0.3, "h": 2.4, "price": 30, "vis": 0.5, "outdoor": "only",
                    "lamp": {"lux": 60, "range": 2.8, "colour": "#ffd08a", "at": [0.5, 0.5, 0.95]}, "glow": {"kind": "lamp", "box": [0, 0, 0.88, 1, 1, 1]},
                    "proxy": "#8f6240", "new": True},
    "nest-box-post": {"name": "Nest box on a post", "group": "Campground", "w": 0.6, "d": 0.6, "h": 1.7, "price": 25, "vis": 0.5, "outdoor": "only", "touch": "birds",
                      "proxy": "#b07a4a", "new": True},
    "ring-stake": {"name": "Corner stake for the boxing circle", "group": "Campground", "w": 0.3, "d": 0.3, "h": 1.0, "price": 8, "vis": 0.3, "outdoor": "only",
                   "proxy": "#c98a4a", "new": True},
    "washstand": {"name": "Washstand with a basin and jug", "group": "Campground", "w": 0.75, "d": 0.5, "h": 0.95, "price": 40, "vis": 0.6, "outdoor": "both",
                  "surface": {"h": 0.8}, "proxy": "#d2a56e", "new": True},
    "oak": {"name": "Round oak", "group": "Landscape", "w": 2.4, "d": 2.4, "h": 3.6, "price": 40, "vis": 1.0, "outdoor": "only", "planting": True,
            "proxy": "#4f7a3e", "new": True},
    "boulder": {"name": "Grey boulder", "group": "Landscape", "w": 0.9, "d": 0.7, "h": 0.45, "price": 5, "vis": 0.3, "outdoor": "only", "proxy": "#a9a296", "new": True},
    "way-post": {"name": "Wooden way-post (arrows, no words)", "group": "Landscape", "w": 0.8, "d": 0.3, "h": 1.6, "price": 20, "vis": 0.4, "outdoor": "only",
                 "proxy": "#b07a4a", "new": True},
    "roosevelt-standing": {"name": "Roosevelt, standing", "group": "Figures", "w": 0.6, "d": 0.5, "h": 1.78, "figure": True, "proxy": "#2f3a6b"},
}

# ---------- the Build pieces: a canvas wall tent and a log bunkhouse ----------
TENT = {"id": "tent", "name": "Roosevelt's wall tent", "kind": "tent", "floor": 0, "at": [3, 9], "w": 4, "d": 3.5, "ceiling": 1.9,
        "finish": {"floor": "groundsheet", "wall": "canvas-cream", "outside": "canvas-cream"},
        "door": {"wall": "S", "at": 1.5, "width": 1.0, "height": 1.85, "open": True},
        "windows": [{"wall": "E", "at": 1.2, "width": 0.9, "sill": 0.8, "head": 1.5, "looksAt": "the fire", "view": 0.9, "glow": 0.3, "glowFrom": "the campfire"}],
        "site": {"walk": 6, "links": [], "seclusion": 0.6, "about": "his own canvas room, the flap open to the fire"},
        "traits": ["The flap is tied open, facing the fire", "A cot along the west wall, the field desk at the north", "Canvas walls: warm by day, cool at night"]}
BUNK = {"id": "bunkhouse", "name": "The bunkhouse", "kind": "cabin", "floor": 0, "at": [11, 4], "w": 5, "d": 4, "ceiling": 2.4,
        "finish": {"floor": "boards-camp", "wall": "log-honey", "outside": "log-brown"},
        "door": {"wall": "S", "at": 2.0, "width": 0.9, "height": 2.0, "front": True},
        "windows": [{"wall": "W", "at": 1.6, "width": 0.9, "sill": 0.9, "head": 1.7, "looksAt": "the tent", "view": 0.6, "glow": 0.3},
                    {"wall": "E", "at": 1.6, "width": 0.9, "sill": 0.9, "head": 1.7, "looksAt": "the open grass", "view": 0.9, "glow": 0.2}],
        "site": {"walk": 12, "links": [], "seclusion": 0.5, "about": "four bunks for whoever the gachapon brings next"},
        "traits": ["Four bunks, waiting", "A wood stove", "The door looks at the fire"]}

LAYOUT = [
    {"kind": "bed-single", "room": "tent", "floor": 0, "x": 0.6, "y": 1.15, "rot": 0, "way": "harbour"},
    {"kind": "camp-trunk", "room": "tent", "floor": 0, "x": 0.55, "y": 2.65, "rot": 0},
    {"kind": "field-desk", "room": "tent", "floor": 0, "x": 3.3, "y": 0.3, "rot": 0},
    {"kind": "chair-desk", "room": "tent", "floor": 0, "x": 3.3, "y": 0.85, "rot": 180},
    {"kind": "camp-lantern", "room": "tent", "floor": 0, "x": 3.65, "y": 0.25, "rot": 0, "on": "field-desk", "h": 0.75},
    {"kind": "specimen-shelf", "room": "tent", "floor": 0, "x": 2.0, "y": 0.12, "rot": 0},
    {"kind": "glove-peg", "room": "tent", "floor": 0, "x": 3.92, "y": 2.3, "rot": 270},
    {"kind": "rug", "room": "tent", "floor": 0, "x": 2.2, "y": 2.0, "rot": 0, "way": "harbour"},

    {"kind": "bunk-bed", "room": "bunkhouse", "floor": 0, "x": 0.6, "y": 1.1, "rot": 0},
    {"kind": "bunk-bed", "room": "bunkhouse", "floor": 0, "x": 4.4, "y": 1.1, "rot": 0},
    {"kind": "woodstove", "room": "bunkhouse", "floor": 0, "x": 2.5, "y": 0.45, "rot": 0},
    {"kind": "table-round", "room": "bunkhouse", "floor": 0, "x": 2.5, "y": 2.05, "rot": 0},
    {"kind": "rug", "room": "bunkhouse", "floor": 0, "x": 2.5, "y": 2.6, "rot": 0, "way": "berry"},
    {"kind": "hooks", "room": "bunkhouse", "floor": 0, "x": 0.07, "y": 3.2, "rot": 90, "h": 1.2},
    {"kind": "rack", "room": "bunkhouse", "floor": 0, "x": 4.5, "y": 3.5, "rot": 0},
]

# ---------- the Landscape layer ----------
LOOP = [[19, 6], [35, 6], [35, 21], [19, 21], [19, 6]]   # the stride loop, round the open middle
PATHS = [
    {"id": "stride-loop", "surface": "cleared-stone", "width": 1.0, "pts": LOOP},
    {"id": "welcome", "surface": "cleared-stone", "width": 1.25, "pts": [[44, 17], [35, 17]]},   # from the spawn spot, in at the east edge
    {"id": "to-camp", "surface": "cleared-stone", "width": 1.0, "pts": [[19, 17], [12, 17]]},
    {"id": "to-bunkhouse", "surface": "cleared-stone", "width": 1.0, "pts": [[13.45, 8.6], [13.45, 13.5], [19, 13.5]]},
    {"id": "to-tent", "surface": "cleared-stone", "width": 1.0, "pts": [[5, 12.9], [5, 14.6], [7.6, 14.6]]},
]
PATIOS = [
    {"id": "fire-ring", "surface": "flag", "up": 0.04, "x0": 7.5, "y0": 14, "x1": 11.5, "y1": 18},
    {"id": "boxing-circle", "surface": "mown", "up": 0.03, "x0": 24, "y0": 10.5, "x1": 30, "y1": 16.5},
    {"id": "wash-up", "surface": "deck", "x0": 1.5, "y0": 15.5, "x1": 3.75, "y1": 17.5},
    {"id": "beer-garden-edge", "surface": "sand", "up": 0.03, "x0": 20, "y0": 0.25, "x1": 30, "y1": 3.0},
]
FENCES = [{"id": "west-rail", "kind": "rail-fence", "h": 1.0, "pts": [[0.5, 2.0], [0.5, 24.0]]}]
ZONES = [
    {"id": "open-ground", "kind": "lawn", "x0": 19.5, "y0": 6.5, "x1": 34.5, "y1": 20.5, "about": "the open middle: room to stride, to box, to breathe. Roosevelt scores it by how much is NOT on it"},
    {"id": "fire-ring", "kind": "outdoor-room", "x0": 7.5, "y0": 14, "x1": 11.5, "y1": 18, "about": "seats on three sides, the south left open to the camera and the dark grass"},
    {"id": "camp-kitchen", "kind": "outdoor-room", "x0": 12.5, "y0": 11, "x1": 16, "y1": 13, "about": "the chuck box and a table, between the tent and the bunkhouse"},
    {"id": "wash-up", "kind": "outdoor-room", "x0": 1.5, "y0": 15.5, "x1": 3.75, "y1": 17.5, "about": "duckboards, two folding screens for walls, a washstand"},
    {"id": "boxing-circle", "kind": "outdoor-room", "x0": 24, "y0": 10.5, "x1": 30, "y1": 16.5, "about": "the mown square with a stake at each corner"},
    {"id": "beer-garden-edge", "kind": "neighbour", "x0": 20, "y0": 0.25, "x1": 30, "y1": 3.0, "about": "the south edge of the boxing house's beer garden, where the grass begins"},
]
ITEMS = [
    # the fire ring: the south side left open, towards the camera
    {"kind": "campfire", "x": 9.5, "y": 16.1, "rot": 0},
    {"kind": "log-bench", "x": 9.5, "y": 14.55, "rot": 0},
    {"kind": "hay-bales", "x": 8.0, "y": 16.2, "rot": 90},
    {"kind": "hay-bales", "x": 11.0, "y": 16.2, "rot": 90},
    # the camp kitchen
    {"kind": "chuck-box", "x": 13.0, "y": 11.4, "rot": 0},
    {"kind": "table-round", "x": 15.1, "y": 11.9, "rot": 0},
    {"kind": "kettle", "x": 15.1, "y": 11.9, "rot": 0, "on": "table-round", "h": 0.62},
    {"kind": "lantern-post", "x": 12.0, "y": 12.6, "rot": 0},
    # the wash-up: two screens for walls
    {"kind": "screen", "x": 2.6, "y": 15.3, "rot": 0, "way": "kettle-sprig"},
    {"kind": "screen", "x": 1.35, "y": 16.5, "rot": 90, "way": "kettle-sprig"},
    {"kind": "washstand", "x": 2.4, "y": 16.0, "rot": 0},
    {"kind": "towel-rack", "x": 3.35, "y": 16.4, "rot": 90},
    # the boxing circle: a stake at each corner and a lantern by two
    {"kind": "ring-stake", "x": 24.3, "y": 10.8, "rot": 0}, {"kind": "ring-stake", "x": 29.7, "y": 10.8, "rot": 0},
    {"kind": "ring-stake", "x": 24.3, "y": 16.2, "rot": 0}, {"kind": "ring-stake", "x": 29.7, "y": 16.2, "rot": 0},
    {"kind": "lantern", "x": 23.5, "y": 10.0, "rot": 0}, {"kind": "lantern", "x": 30.5, "y": 17.0, "rot": 0},
    # the stride loop's lanterns, and the welcome path's
    {"kind": "lantern-post", "x": 18.2, "y": 6.0, "rot": 0}, {"kind": "lantern-post", "x": 35.8, "y": 6.0, "rot": 0},
    {"kind": "lantern-post", "x": 18.2, "y": 21.0, "rot": 0}, {"kind": "lantern-post", "x": 35.8, "y": 21.0, "rot": 0},
    {"kind": "lantern-post", "x": 40.0, "y": 16.1, "rot": 0},
    {"kind": "way-post", "x": 42.5, "y": 18.2, "rot": 0},
    # the naturalist's corner, under the north oak
    {"kind": "nest-box-post", "x": 29.5, "y": 4.4, "rot": 0},
    # the grass's own: the five trees, the bench under the big one, a few rocks (from sets/grass)
    {"kind": "oak", "x": 5.0, "y": 5.0, "rot": 0, "scale": 1.15},
    {"kind": "oak", "x": 37.0, "y": 4.0, "rot": 90, "scale": 1.0},
    {"kind": "oak", "x": 40.0, "y": 21.5, "rot": 0, "scale": 0.95},
    {"kind": "oak", "x": 8.0, "y": 22.5, "rot": 180, "scale": 0.9},
    {"kind": "oak", "x": 28.0, "y": 2.2, "rot": 270, "scale": 0.85},
    {"kind": "patio-lounger", "x": 7.6, "y": 7.6, "rot": 270, "way": "harbour"},
    {"kind": "boulder", "x": 16.5, "y": 22.0, "rot": 0}, {"kind": "boulder", "x": 41.0, "y": 9.0, "rot": 90}, {"kind": "boulder", "x": 2.5, "y": 21.0, "rot": 0},
    {"kind": "plant", "x": 6.6, "y": 13.0, "rot": 0},
    # by the bunkhouse: its woodpile, and a pup tent for the night the gachapon brings two at once
    {"kind": "woodpile-summer", "x": 16.9, "y": 6.0, "rot": 90},
    {"kind": "pup-tent", "x": 16.8, "y": 10.0, "rot": 270},
    # the edge of the beer garden, just over the north line: the pirate's favourite place
    {"kind": "bistro-set", "x": 22.5, "y": 1.4, "rot": 0, "way": "berry"},
    {"kind": "bistro-set", "x": 27.0, "y": 1.6, "rot": 0, "way": "berry"},
    {"kind": "string-post", "x": 20.4, "y": 0.6, "rot": 0}, {"kind": "string-post", "x": 25.0, "y": 0.6, "rot": 0}, {"kind": "string-post", "x": 29.6, "y": 0.6, "rot": 0},
]
BACKDROP = [   # the neighbours, where world.json has them, as far blocks with lit windows
    {"kind": "inn", "about": "the boxing house", "x": 6, "y": -17, "w": 13, "d": 9, "h": 6, "z": 0},
    {"kind": "bungalow", "about": "the brew house", "x": 21, "y": -7, "w": 4, "d": 3, "h": 3, "z": 0},
    {"kind": "bungalow", "about": "the troll's den", "x": 38, "y": -13, "w": 4.5, "d": 4.5, "h": 4.5, "z": 0},
    {"kind": "bungalow", "about": "the lizardkin's sun house", "x": 45, "y": -9, "w": 3.5, "d": 3, "h": 2.6, "z": 0},
    {"kind": "bungalow", "about": "the gachapon", "x": 48, "y": 3.5, "w": 1.5, "d": 1.5, "h": 2.2, "z": 0},
    {"kind": "inn", "about": "Casa de la Rosa", "x": 46, "y": 13, "w": 9, "d": 7, "h": 3.4, "z": 0},
    {"kind": "inn", "about": "the ninja's stage", "x": 58, "y": -2, "w": 6, "d": 9, "h": 4.2, "z": 0},
]

# ---------- Roosevelt, the first guest ----------
ROOSEVELT = {
    "id": "roosevelt", "name": "Roosevelt", "short": "Roosevelt", "colour": "#2f3a6b", "figure": "roosevelt-standing",
    "who": "He asked for this grass: room to stride, to box, to breathe. The first client, and the easiest to please, if you leave the middle empty.",
    "brief": ["Open ground: the middle of the grass left empty", "Somewhere to box outdoors", "A canvas tent of his own, the flap facing the fire",
              "A desk for letters and his bird book", "A campfire with seats for friends, and a story to tell at it"],
    "like": "Everything is \"bully!\". Up at dawn, strides the loop twice, writes long letters, knows every bird on the grass by its song.",
    "budget": 900, "radius": 0.36, "height": 1.78, "party": {"adults": 1, "child": 0}, "sturdy": True,
    "luggage": [{"name": "his boxing gloves", "kind": "kit"}, {"name": "a trunk of books", "kind": "case", "w": 0.875, "d": 0.5}, {"name": "field glasses", "kind": "kit"}],
    "storage": {"hang": 1, "fold": 3, "what": "two camp shirts and a sweater"},
    "comfortTemp": [12, 24], "noise": 0.6, "sleepsLight": 0.3, "walk": {"enjoys": 1.0, "burden": 0.0, "stairs": 0.0}, "wantsSeclusion": 0.2,
    "weights": {"sleep": 1, "light": 1, "quiet": 0.5, "privacy": 0.5, "luggage": 1, "arrival": 1, "ease": 1, "calm": 1, "comfort": 1, "purpose": 3, "character": 3, "room": 3},
    "delights": [
        {"id": "open-ground", "say": "the whole middle of the grass left open", "test": "no item in zone open-ground except on a path or the boxing circle"},
        {"id": "flap-to-fire", "say": "the tent flap facing the fire", "test": "the tent's door looks at a campfire within 6 m"},
        {"id": "nest-box", "say": "a wren in the nest box", "test": "a nest-box-post within sight of the desk window or the loop"},
        {"id": "seats-for-friends", "say": "seats round the fire for three", "test": "three seats within 2.5 m of the campfire"},
    ],
    "schedule": [
        {"do": "walk", "label": "Strides the loop", "t0": 15, "t1": 15.5},
        {"do": "box", "label": "Shadow-boxes in the mown circle", "t0": 15.5, "t1": 16.2},
        {"do": "desk", "label": "Writes letters at the field desk", "t0": 16.2, "t1": 17.2},
        {"do": "wash", "label": "Washes up", "t0": 17.2, "t1": 17.6},
        {"do": "tea", "label": "Puts the kettle on", "t0": 17.6, "t1": 18.1},
        {"do": "watch", "label": "Watches the birds come in to roost", "t0": 18.1, "t1": 18.9},
        {"do": "fire", "label": "Lights the fire, and tells a story", "t0": 18.9, "t1": 20.5},
    ],
    "sprite": "roosevelt",
    "day": {
        "about": "His afternoon into the night, as for Santa: each stop is where he stands (site metres, or from a room's corner), which way he faces, how he is drawn, and what he makes of it. The sprite is the stand-in sheet, which is Roosevelt's own walk (cottage/sprites/stand-in.json).",
        "from": 15, "to": 20.5,
        "stops": [
            {"do": "walk", "label": "Strides the loop", "t0": 15, "t1": 15.5, "at": {"x": 35.0, "y": 13.0}, "face": "W", "pose": "idle",
             "moodlet": {"need": "room", "score": 1.0, "title": "Room to stride!", "why": "a loop all the way round, and nothing standing in the middle of the grass"}},
            {"do": "box", "label": "Shadow-boxes in the mown circle", "t0": 15.5, "t1": 16.2, "at": {"x": 27.0, "y": 13.5}, "face": "S", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.95, "title": "Bully! A ring with room round it", "why": "the mown square is six metres a side, with a stake at each corner and clear grass beyond"}},
            {"do": "desk", "label": "Writes letters at the field desk", "t0": 16.2, "t1": 17.2, "at": {"room": "tent", "x": 3.3, "y": 1.35}, "face": "N", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.85, "title": "Letters by lantern light", "why": "the field desk against the north wall, the lantern on it, the bird book on the shelf above"}},
            {"do": "wash", "label": "Washes up", "t0": 17.2, "t1": 17.6, "at": {"x": 2.4, "y": 16.75}, "face": "N", "pose": "reach",
             "moodlet": {"need": "comfort", "score": 0.7, "title": "A cold splash", "why": "a basin on the washstand, behind two screens; no towel within reach would make it a 0.5"}},
            {"do": "tea", "label": "Puts the kettle on", "t0": 17.6, "t1": 18.1, "at": {"x": 13.0, "y": 12.05}, "face": "N", "pose": "reach",
             "moodlet": {"need": "comfort", "score": 0.85, "title": "Tea, camp style", "why": "the chuck box opens into a worktop; the kettle is on the table beside it"}},
            {"do": "watch", "label": "Watches the birds come in to roost", "t0": 18.1, "t1": 18.9, "at": {"x": 29.5, "y": 5.3}, "face": "N", "pose": "idle",
             "moodlet": {"need": "character", "score": 0.9, "title": "A wren in the nest box", "why": "the nest box on its post, under the oak, a step off the loop"}},
            {"do": "fire", "label": "Lights the fire, and tells a story", "t0": 18.9, "t1": 20.5, "at": {"x": 9.5, "y": 15.15}, "face": "S", "pose": "reach",
             "moodlet": {"need": "character", "score": 1.0, "title": "Bully!", "why": "a ring of stones, seats on three sides and the south left open to the dark grass"}},
        ],
    },
    "now": {"do": "fire", "x": 9.5, "y": 15.15, "rot": 0, "pose": "standing"},
}

level = {
    "format": "forge-level/1",
    "id": "campground",
    "name": "The campground: Theodore's grass",
    "lede": "The starting zone as a level of the dollhouse game: Roosevelt's grass, his tent and the fire, the neighbours round the edge. Turn it, lift the roofs, and let the evening come.",
    "about": "Theodore's grass at true scale (sets/grass: 44 by 26 metres), furnished as Roosevelt's camp: the first client in the first minutes. Made by campground/make_level.py; see campground/DESIGN.md.",
    "measures": "metres; x east, y south; a room's north-west inside corner is its own 0,0 (as gallery/rooms-engine.js); a point (x, z) of sets/grass/set.json is (x + 22, z + 13) here",
    "grid": 0.125,
    "catalogue": "../catalogue.json",
    "site": {"w": W, "d": D, "season": "summer", "fireflies": True, "top": 4},
    "time": {"hour": 18.9, "dusk": 0.7},
    "motif": {"name": "camp stripe", "about": "harbour blue and cream, the blanket on his cot"},
    "kinds": {k: v for k, v in KINDS.items() if k == "roosevelt-standing" or k in GREYBOX},
    "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "buildings": [
        {"id": "camp", "name": "Roosevelt's tent", "rooms": ["tent"], "focus": [5, 10.75],
         "roofs": [{"kind": "gable", "ridge": "NS", "over": [3, 9, 7, 12.5], "eaves": 1.9, "rise": 1.0, "overhang": 0.3, "thick": 0.06, "paint": CANVAS}], "chimneys": []},
        {"id": "bunkhouse", "name": "The bunkhouse", "rooms": ["bunkhouse"], "focus": [13.5, 6],
         "roofs": [{"kind": "gable", "ridge": "EW", "over": [11, 4, 16, 8], "eaves": 2.4, "rise": 1.3, "overhang": 0.35}],
         "chimneys": [{"x": 13.5, "y": 4.4, "w": 0.4, "d": 0.4, "from": 2.4, "top": 4.3, "smoke": True}]},
    ],
    "rooms": [TENT, BUNK],
    "build": {"wall": {"thick": 0.1, "cut": 0.3}, "stairs": []},
    "layout": {"items": LAYOUT},
    "landscape": {
        "about": "The Landscape layer: one flat ground (no steps: the grass is flat, as the director's layout rule asks), felt tiles laid on it as patios, paths, a fence, and the planting.",
        "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (W // 2) for _ in range(D // 2)]},
        "paths": PATHS, "patios": PATIOS, "fences": FENCES, "zones": ZONES, "items": ITEMS,
        "backdrop": {"about": "The neighbours, where world.json puts them, drawn as hazed blocks with lit windows: the boxing house to the north, the settlement to the north-east, the gachapon, Casa de la Rosa and the ninja's stage to the east.", "resort": BACKDROP},
    },
    "lights": {"about": "Lamps and fires come from the catalogue. These are the fittings that are part of a building.",
               "fittings": [{"id": "bunkhouse", "kind": "pendant", "floor": 0, "room": "bunkhouse", "x": 2.5, "y": 2.0, "h": 2.1, "colour": "#ffd08a", "range": 3.0, "on": "dusk"}]},
    "occupants": [ROOSEVELT],
}

with open(OUT, "w") as f:
    json.dump(level, f, indent=1)
    f.write("\n")
print("LEVEL written", os.path.relpath(OUT, os.path.dirname(HERE)), f"{len(LAYOUT)} furnishings, {len(ITEMS)} in the landscape, {len(level['kinds'])} stand-in kinds")

# ---------- the pieces, set out to be judged: #/cottage/campground-pieces ----------
# Each new piece once, front to the south, blown up to about two metres so a lantern reads as well as a bunk bed;
# afternoon light. campground/shots.py --pieces pictures it beside its Codex picture.
PIECES = ["campfire", "log-bench", "field-desk", "camp-lantern", "camp-trunk", "specimen-shelf", "glove-peg", "bunk-bed", "chuck-box", "lantern-post",
          "string-post", "nest-box-post", "ring-stake", "washstand", "oak", "boulder", "way-post", "woodpile-summer", "pup-tent"]
COLS, GAP = 5, 3.2
rows = -(-len(PIECES) // COLS)
pw, pd = 2 + COLS * GAP, 2 + rows * GAP
KINDS.setdefault("woodpile-summer", {"w": 1.625, "d": 0.625, "h": 0.95}); KINDS.setdefault("pup-tent", {"w": 1.5, "d": 2.0, "h": 1.0})
size = {k: max(KINDS[k]["w"], KINDS[k]["d"], KINDS[k]["h"]) for k in PIECES}
pieces = {
    "format": "forge-level/1", "id": "campground-pieces", "name": "The campground's new pieces, front to the south", "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": pw, "d": pd, "season": "summer", "top": 2.4}, "time": {"hour": 15, "dusk": 0.1}, "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "kinds": {k: v for k, v in KINDS.items() if k in GREYBOX},
    "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []}, "layout": {"items": []},
    "landscape": {"terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (int(pw // 2) + 1) for _ in range(int(pd // 2) + 1)]},
                  "paths": [], "patios": [{"id": "floor", "surface": "pale", "x0": 0.1, "y0": 0.1, "x1": pw - 0.1, "y1": pd - 0.1}], "fences": [],
                  "items": [{"kind": k, "x": 2.6 + (n % COLS) * GAP, "y": 2.6 + (n // COLS) * GAP, "rot": 0, "scale": round(2.0 / size[k], 2), **({"h": 0} if KINDS[k].get("mount") else {})}
                            for n, k in enumerate(PIECES)], "backdrop": {"resort": []}},
    "lights": {"fittings": []}, "occupants": [],
}
with open(os.path.join(os.path.dirname(OUT), "campground-pieces.json"), "w") as f:
    json.dump(pieces, f, indent=1)
    f.write("\n")
print("LEVEL written cottage/levels/campground-pieces.json", len(PIECES), "pieces")
