"""Writes cottage/levels/pottery.json: the pottery gallery and studio as a level of the dollhouse game. Free; no Blender, no TRELLIS.

    python3 pottery/make_level.py

The exhibits come from pottery/exhibits.json (python3 pottery/exhibits.py writes it). Each is a kind of this level's own,
named for the mesh it will have (cottage/meshes/<name>.glb): until the mesh exists the page draws a greybox in the
piece's own profile (`vessel`), so a vase reads as a vase. Plinths are drawn by the page (`authored: "plinth"`). The
rest is the shared catalogue: shelves, the window seat, a workbench, the woodpile, trees, lanterns.

Measures: metres, x east, y south from the site's north-west corner; a room's items from the room's own north-west
inside corner. The camera's side is the south, so the low pieces stand in front and the tall ones behind.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "cottage", "levels", "pottery.json")
EX = json.load(open(os.path.join(HERE, "exhibits.json")))
EXHIBITS, ROWS, STUDIO_PIECES = EX["exhibits"], EX["rows"], EX["studio"]
RETRIES, ROUND2 = EX["retries"], EX["round2_rows"]   # round one's two that did not come back stand in the second wing

W, D = 24, 26          # (19 deep before the second wing, which adds 7.125 along the north)
DY = 7.125             # the gallery, the studio and the grounds as they were, moved south to make room for the wing
GALLERY_AT, STUDIO_AT = [2, 2.5], [14.125, 2.5]   # the studio shares the gallery's east wall (0.125 thick)
PLINTH_H, LOW_H, GARDEN_H = 0.45, 0.3, 0.25
UP = 0.01   # a piece stands this far above its plinth's top, so the two never fight for the same depth

# ---------- this level's own kinds ----------
KINDS = {
    "plinth": {"name": "Gallery plinth", "group": "Pottery", "w": 0.625, "d": 0.625, "h": PLINTH_H, "price": 20, "vis": 0.4, "authored": "plinth", "proxy": "#efe9dd"},
    "plinth-low": {"name": "Low plinth, for looking down into", "group": "Pottery", "w": 1.125, "d": 1.125, "h": LOW_H, "price": 25, "vis": 0.4, "authored": "plinth", "proxy": "#efe9dd"},
    "plinth-wide": {"name": "Long plinth, for a still life", "group": "Pottery", "w": 1.75, "d": 1.0, "h": LOW_H, "price": 30, "vis": 0.4, "authored": "plinth", "proxy": "#efe9dd"},
    "lizardkin-standing": {"name": "The lizardkin (a stand-in until his figure is made)", "group": "Figures", "w": 0.6, "d": 0.5, "h": 1.7, "vessel": [[0.6, 0.45], [0.75, 0.7], [0.5, 0.78], [0.62, 1.0]], "proxy": "#5f8f4a"},
    "plinth-garden": {"name": "Garden plinth", "group": "Pottery", "w": 1.0, "d": 1.0, "h": GARDEN_H, "price": 25, "vis": 0.4, "outdoor": "both", "authored": "plinth", "proxy": "#d6cebf"},
    "potters-wheel": {"name": STUDIO_PIECES["studio-wheel"]["title"], "group": "Pottery", "w": 1.0, "d": 0.75, "h": 0.75, "price": 120, "vis": 0.7,
                      "touch": "craft", "mesh": "studio-wheel", "vessel": [[1.0, 0.45], [0.55, 0.62], [0.5, 0.75]], "proxy": STUDIO_PIECES["studio-wheel"]["proxy"], "new": True},
    "bottle-kiln": {"name": STUDIO_PIECES["studio-kiln"]["title"], "group": "Pottery", "w": 1.75, "d": 1.75, "h": 2.5, "price": 400, "vis": 1.2, "outdoor": "only",
                    "fire": {"warmth": 5, "range": 4.0, "colour": "#ff8a3c", "at": [0.5, 0.95, 0.25]}, "glow": {"kind": "fire", "box": [0.3, 0.75, 0.0, 0.7, 1.0, 0.4]},
                    "smoke": True, "mesh": "studio-kiln", "vessel": [[1.0, 0.45], [0.7, 0.75], [0.32, 0.88], [0.32, 1.0]], "proxy": STUDIO_PIECES["studio-kiln"]["proxy"], "new": True},
    "roosevelt-standing": {"name": "Roosevelt, standing", "group": "Figures", "w": 0.6, "d": 0.5, "h": 1.78, "figure": True, "proxy": "#2f3a6b"},
}
# Once a piece has its mesh, it is drawn in the mesh's own proportions: as tall as planned, unless that would make it wider
# than its plinth (cottage/meshes/<name>.json says its size). Until then the planned box, for the greybox.
ROOM_ON = {"ladder": 0.6, "jar": 0.6, "form": 0.6, "still": 1.1, "figures": 0.95, "fixes": 0.95, "blocks": 0.6, "thin": 0.6, "still2": 1.0, "inside": 1.0}
WIDE = {"pot-bowl-open": 1.1, "pot-still-six": 1.6}


def drawn_size(name, e, room):
    record = os.path.join(REPO, "cottage", "meshes", name + ".json")
    if not os.path.exists(record):
        return e["w"], e["d"], e["h"]
    sx, sy, sz = json.load(open(record))["size"]   # (Blender's x across, y deep, z up)
    k = min(e["h"] / sz, room / sx, room / sy)
    return round(sx * k, 3), round(sy * k, 3), round(sz * k, 3)


for name, e in EXHIBITS.items():
    w, d, h = drawn_size(name, e, WIDE.get(name, ROOM_ON[e["row"]]))
    KINDS[name] = {"name": f"{e['n']}. {e['title']}", "group": "Pottery", "w": w, "d": d, "h": h, "price": 30, "vis": 0.5, "outdoor": "both",
                   "mesh": name, "vessel": e["shape"], "proxy": e["proxy"], "exhibit": e["n"], "new": True}
for kind, name, room in (("potters-wheel", "studio-wheel", 1.0), ("bottle-kiln", "studio-kiln", 1.75)):
    k = KINDS[kind]
    k["w"], k["d"], k["h"] = drawn_size(name, k, room)


def on(plinth, piece, x, y, rot=0):
    """A piece on a plinth: the plinth on the floor, the piece on top of it."""
    h = KINDS[plinth]["h"]
    return [{"kind": plinth, "x": x, "y": y, "rot": 0}, {"kind": piece, "x": x, "y": y, "rot": rot, "on": plinth, "h": round(h + UP, 3)}]


def row(names):
    return [n for n in EXHIBITS if EXHIBITS[n]["row"] in names and n not in RETRIES]


# ---------- the Build pieces: one brick building, the gallery and the studio side by side ----------
GALLERY = {"id": "gallery", "name": "The gallery", "kind": "gallery", "floor": 0, "at": GALLERY_AT, "w": 12, "d": 7.5, "ceiling": 3.0,
           "finish": {"floor": "boards-pale", "wall": "limewash", "outside": "brick-clay"},
           "door": {"wall": "S", "at": 9.6, "width": 1.2, "height": 2.1, "front": True},
           "doors": [{"wall": "E", "at": 3.0, "width": 1.0, "height": 2.05, "to": "studio"}],
           "windows": [{"wall": "S", "at": 0.9, "width": 2.25, "sill": 0.55, "head": 2.2, "looksAt": "the figure garden", "view": 0.9, "glow": 0.35},
                       {"wall": "S", "at": 6.25, "width": 1.5, "sill": 0.9, "head": 2.2, "looksAt": "the figure walk", "view": 0.8, "glow": 0.3},
                       {"wall": "W", "at": 2.75, "width": 1.5, "sill": 0.9, "head": 2.2, "looksAt": "the hedge", "view": 0.5, "glow": 0.2}],
           "shared": ["N"],   # (its north wall is the second wing's, with the two doorways in it)
           "site": {"walk": 6, "links": [], "seclusion": 0.4, "about": "three rows of plinths, a shelf of small copies, a window seat"},
           "traits": ["Two doorways north into the second wing", "A window seat in the south-west window", "The back row is tall, the front row low, for the camera"]}
STUDIO = {"id": "studio", "name": "The studio", "kind": "gallery", "floor": 0, "at": STUDIO_AT, "w": 6, "d": 7.5, "ceiling": 3.0, "shared": ["W"],
          "finish": {"floor": "concrete", "wall": "limewash", "outside": "brick-clay"},
          "door": {"wall": "S", "at": 1.0, "width": 1.1, "height": 2.1},
          "windows": [{"wall": "E", "at": 2.0, "width": 1.5, "sill": 0.9, "head": 2.2, "looksAt": "the kiln", "view": 0.8, "glow": 0.3, "glowFrom": "the kiln"},
                      {"wall": "N", "at": 2.5, "width": 1.5, "sill": 1.0, "head": 2.2, "looksAt": "the north sky", "view": 0.6, "glow": 0.05}],
          "site": {"walk": 4, "links": [], "seclusion": 0.6, "about": "the wheel, the wedging bench, the drying shelf, the sink"},
          "traits": ["The wheel in the middle of the floor", "A kettle always on the bench", "The kiln through the east window"]}

LAYOUT = []
# the back row (north): the relief ladder, five tall vases
for k, name in enumerate(row(["ladder"])):
    LAYOUT += on("plinth", name, 2.4 + 1.8 * k, 1.45)
# the middle row: one jar, eight ways
for k, name in enumerate(row(["jar"])):
    LAYOUT += on("plinth", name, (12 - 1.35 * (len(row(["jar"])) - 1)) / 2 + 1.35 * k, 3.45)
# the front row (south): thin, hollow, clear and written; the bowl and the tea set low, to be looked down into
front = row(["form"])
for name, x in zip([n for n in front if n != "pot-bowl-open"], [1.0, 2.3, 3.6, 4.9]):
    LAYOUT += on("plinth", name, x, 5.3)
LAYOUT += on("plinth-low", "pot-bowl-open", 6.5, 5.3)
LAYOUT += on("plinth-low", "pot-tea-tray", 8.3, 5.3)
# the scale shelf: two shelves high on the west wall (the north wall is the wing's now), with small copies at a real pot's size.
# The pots on a shelf go with its wall when the wall is cut away (`hangsOn`).
SHELF_H = 1.75
LAYOUT += [{"kind": "shelf-board", "x": 0.12, "y": 1.4, "rot": 90, "h": SHELF_H}, {"kind": "shelf-board", "x": 0.12, "y": 5.7, "rot": 90, "h": SHELF_H}]
SMALL = [("pot-vase-deep", 1.1, 0.3), ("pot-vase-painted", 1.7, 0.3), ("pot-jar-blocks", 5.35, 0.22), ("pot-jar-drips", 5.7, 0.22), ("pot-jug-thick", 6.05, 0.2)]
for name, y, tall in SMALL:
    LAYOUT.append({"kind": name, "x": 0.14, "y": y, "rot": 90, "on": "shelf-board", "hangsOn": "W", "h": SHELF_H + 0.12 + UP, "scale": round(tall / KINDS[name]["h"], 2)})
# the window seat in the south-west window, a lamp beside it, a fern by the door
LAYOUT += [{"kind": "daybed", "x": 2.0, "y": 7.0, "rot": 0, "way": "harbour"},
           {"kind": "lamp-floor", "x": 3.45, "y": 7.2, "rot": 0},
           {"kind": "plant", "x": 11.55, "y": 7.1, "rot": 0}]
for item in LAYOUT:
    item.update({"room": "gallery", "floor": 0})

STUDIO_LAYOUT = [
    {"kind": "potters-wheel", "x": 2.6, "y": 3.6, "rot": 0},
    {"kind": "workbench", "x": 3.2, "y": 0.35, "rot": 0},                                        # the wedging bench
    {"kind": "kettle", "x": 3.9, "y": 0.3, "rot": 0, "on": "workbench", "h": 1.05},              # the lizardkin's tea, always on
    {"kind": "washstand", "x": 5.74, "y": 6.2, "rot": 270},                                      # the sink
    {"kind": "camp-trunk", "x": 0.3, "y": 6.6, "rot": 90},                                       # the clay bin
    {"kind": "shelf-board", "x": 5.87, "y": 4.4, "rot": 270, "h": 1.3},                           # the drying shelf
    {"kind": "pot-jar-plain", "x": 5.87, "y": 4.1, "rot": 270, "on": "shelf-board", "hangsOn": "E", "h": 1.42 + UP, "scale": 0.4},
    {"kind": "pot-jug-thin", "x": 5.87, "y": 4.65, "rot": 270, "on": "shelf-board", "hangsOn": "E", "h": 1.42 + UP, "scale": 0.4},
    {"kind": "chair-desk", "x": 1.4, "y": 3.6, "rot": 90},
]
for item in STUDIO_LAYOUT:
    item.update({"room": "studio", "floor": 0})

# ---------- outside: the figure walk, the kiln yard, the front garden ----------
GATE_X = 12.2
DOOR_X = GALLERY_AT[0] + 9.6 + 0.6          # the gallery's front door, in site metres
STUDIO_DOOR_X = STUDIO_AT[0] + 1.0 + 0.55
BACK = GALLERY_AT[1] + 7.5 + 0.125           # the outside face of the south wall
WALK_Y = 12.4
PATHS = [
    {"id": "front-walk", "surface": "brick", "width": 1.25, "pts": [[GATE_X, 18.6], [DOOR_X, BACK + 0.05]]},
    {"id": "figure-walk", "surface": "gravel", "width": 1.0, "pts": [[3.0, WALK_Y], [GATE_X - 0.7, WALK_Y]]},
    {"id": "figure-walk-east", "surface": "gravel", "width": 1.0, "pts": [[GATE_X + 0.7, WALK_Y], [19.5, WALK_Y]]},
    {"id": "to-the-kiln", "surface": "gravel", "width": 1.0, "pts": [[STUDIO_DOOR_X, BACK + 0.05], [STUDIO_DOOR_X, 11.2], [22.2, 11.2], [22.2, 10.0]]},
]
PATIOS = [
    {"id": "kiln-yard", "surface": "flag", "up": 0.04, "x0": 20.5, "y0": 3.5, "x1": 23.75, "y1": 10.0},
    {"id": "figure-lawn-west", "surface": "mown", "up": 0.03, "x0": 2.5, "y0": 13.0, "x1": GATE_X - 0.75, "y1": 15.75},
    {"id": "figure-lawn-east", "surface": "mown", "up": 0.03, "x0": GATE_X + 0.75, "y0": 13.0, "x1": 20.0, "y1": 15.75},
]
FENCES = [
    {"id": "front-picket", "kind": "picket", "h": 0.9, "pts": [[0.5, 18.6], [23.5, 18.6]], "gates": [{"segment": 0, "at": GATE_X - 0.5 - 0.65, "width": 1.3}]},
    {"id": "west-hedge", "kind": "hedge", "h": 1.0, "thick": 0.7, "pts": [[0.5, 18.2], [0.5, 1.0]]},
]
FIG_X = {"fig-roosevelt-camp": 4.0, "fig-roosevelt-singlet": 6.25, "fig-santa": 9.0, "fig-toby-pirate": 15.75, "fig-haniwa-ninja": 18.5}
ITEMS = []
for name, x in FIG_X.items():
    ITEMS += on("plinth-garden", name, x, 14.3)
ITEMS += [
    # the kiln yard: the kiln, its fuel, a stump to sit on while it fires, a lantern
    {"kind": "bottle-kiln", "x": 22.2, "y": 6.4, "rot": 0},
    {"kind": "woodpile-summer", "x": 23.45, "y": 6.4, "rot": 90},
    {"kind": "tree-stump", "x": 20.95, "y": 8.3, "rot": 0},
    {"kind": "lantern-post", "x": 23.4, "y": 9.3, "rot": 0},
    # the figure walk: lanterns either side of the brick walk, a bench to sit and look, flowers under the windows
    {"kind": "lantern-post", "x": GATE_X - 1.1, "y": 13.4, "rot": 0}, {"kind": "lantern-post", "x": GATE_X + 1.1, "y": 13.4, "rot": 0},
    {"kind": "log-bench", "x": 7.6, "y": 16.4, "rot": 180},
    {"kind": "flower-bed", "x": 3.6, "y": 11.2, "rot": 0}, {"kind": "flower-bed", "x": 8.4, "y": 11.2, "rot": 0},
    {"kind": "shrub-flowering", "x": 13.9, "y": 11.0, "rot": 0},
    {"kind": "shrub-round", "x": 10.4, "y": 11.0, "rot": 0},
    # the garden round it
    {"kind": "tree-apple", "x": 2.2, "y": 16.8, "rot": 0},
    {"kind": "tree-birch", "x": 22.6, "y": 12.6, "rot": 0}, {"kind": "tree-birch", "x": 23.0, "y": 15.4, "rot": 90},
    {"kind": "tree-fir", "x": 22.9, "y": 1.4, "rot": 0},
    {"kind": "boulder", "x": 18.6, "y": 16.9, "rot": 0, "scale": 0.8},
    {"kind": "way-post", "x": GATE_X + 1.3, "y": 17.8, "rot": 0},
]
# No hazed neighbours yet: where the pottery stands in the one world is proposed canon (pottery/GALLERY.md), not settled.
# Once the director places it, its neighbours go here as far blocks, as the campground has them.
BACKDROP = []

# ---------- Roosevelt, the first visitor ----------
ROOSEVELT = {
    "id": "roosevelt", "name": "Roosevelt", "short": "Roosevelt", "colour": "#2f3a6b", "figure": "roosevelt-standing",
    "who": "A visitor, not a client: he walked over from his grass to see the two figurines of himself. Everything here is a try, and he likes a try.",
    "brief": ["See the two figurines of himself, and say which he likes", "Look at every row, the odd ones longest", "A cup of tea from the tray",
              "A sit in the window seat", "Have a go at the wheel", "Watch the kiln fire at dusk"],
    "like": "Calls every lopsided pot \"bully!\". Asks the lizardkin how each one was made, and listens to the whole answer.",
    "budget": 0, "radius": 0.36, "height": 1.78, "party": {"adults": 1, "child": 0}, "sturdy": True, "luggage": [], "storage": {"hang": 0, "fold": 0, "what": "nothing: a visit"},
    "comfortTemp": [12, 24], "noise": 0.6, "sleepsLight": 0.3, "walk": {"enjoys": 1.0, "burden": 0.0, "stairs": 0.0}, "wantsSeclusion": 0.2,
    "weights": {"sleep": 0, "light": 1, "quiet": 0.5, "privacy": 0.5, "luggage": 0, "arrival": 1, "ease": 1, "calm": 1, "comfort": 1, "purpose": 2, "character": 3},
    "delights": [
        {"id": "himself-twice", "say": "two figurines of himself, side by side", "test": "fig-roosevelt-camp and fig-roosevelt-singlet within 3 m of each other"},
        {"id": "wonky", "say": "a pot that is wonky on purpose", "test": "pot-jar-wonky in the gallery"},
        {"id": "kiln-at-dusk", "say": "the kiln's door glowing at dusk", "test": "a bottle-kiln within sight of the studio window"},
    ],
    "schedule": [
        {"do": "arrive", "label": "Comes in at the gate", "t0": 15, "t1": 15.5},
        {"do": "figures", "label": "Finds himself in the figure garden, twice", "t0": 15.5, "t1": 16.3},
        {"do": "ladder", "label": "Walks the back rows", "t0": 16.3, "t1": 16.8},
        {"do": "wing", "label": "Meets the lizardkin in the second wing", "t0": 16.8, "t1": 17.3},
        {"do": "tea", "label": "Tea from the tray", "t0": 17.3, "t1": 17.8},
        {"do": "seat", "label": "Sits a while in the window", "t0": 17.8, "t1": 18.4},
        {"do": "wheel", "label": "Has a go at the wheel", "t0": 18.4, "t1": 19.2},
        {"do": "kiln", "label": "Watches the kiln fire", "t0": 19.2, "t1": 20.5},
    ],
    "sprite": "roosevelt",
    "day": {
        "about": "His visit, afternoon into night, as for Santa: each stop is where he stands (site metres, or from a room's corner), which way he faces, how he is drawn, and what he makes of it. The sprite is the stand-in sheet, Roosevelt's own walk.",
        "from": 15, "to": 20.5,
        "stops": [
            {"do": "arrive", "label": "Comes in at the gate", "t0": 15, "t1": 15.5, "at": {"x": GATE_X, "y": 16.8}, "face": "N", "pose": "idle",
             "moodlet": {"need": "character", "score": 0.9, "title": "A pottery!", "why": "a brick walk to a door, figures along the way, smoke from a kiln"}},
            {"do": "figures", "label": "Finds himself in the figure garden, twice", "t0": 15.5, "t1": 16.3, "at": {"x": 5.1, "y": WALK_Y}, "face": "S", "pose": "idle",
             "moodlet": {"need": "character", "score": 1.0, "title": "Bully! That's me, twice", "why": "one in his camp shirt, one in his singlet; he likes the singlet better, and says so"}},
            {"do": "ladder", "label": "Walks the back rows", "t0": 16.3, "t1": 16.8, "at": {"room": "gallery", "x": 6.9, "y": 2.45}, "face": "N", "pose": "idle",
             "moodlet": {"need": "purpose", "score": 0.85, "title": "Deep cuts, bold leaves", "why": "the deep-carved vase reads from across the room; the scratched one he has to lean in for"}},
            {"do": "wing", "label": "Meets the lizardkin in the second wing", "t0": 16.8, "t1": 17.3, "at": {"room": "wing", "x": 10.6, "y": 6.4}, "face": "N", "pose": "idle",
             "moodlet": {"need": "character", "score": 0.95, "title": "Every card written by hand", "why": "the lizardkin at his desk, writing what he meant to make and what the kiln made instead; the new camp-clothes figure in the corner"}},
            {"do": "tea", "label": "Tea from the tray", "t0": 17.3, "t1": 17.8, "at": {"room": "gallery", "x": 8.3, "y": 6.35}, "face": "N", "pose": "reach",
             "moodlet": {"need": "comfort", "score": 0.85, "title": "Tea for two", "why": "a whole tea set on one tray, and the kettle always on in the studio"}},
            {"do": "seat", "label": "Sits a while in the window", "t0": 17.8, "t1": 18.4, "at": {"room": "gallery", "x": 2.0, "y": 6.1}, "face": "S", "pose": "idle",
             "moodlet": {"need": "comfort", "score": 0.9, "title": "A seat in the window", "why": "a deep window seat on a low sill, the figure garden outside"}},
            {"do": "wheel", "label": "Has a go at the wheel", "t0": 18.4, "t1": 19.2, "at": {"room": "studio", "x": 2.6, "y": 4.6}, "face": "N", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.8, "title": "The clay wins", "why": "the wheel in the middle of the floor; his pot is wonky, and goes on the shelf anyway"}},
            {"do": "kiln", "label": "Watches the kiln fire", "t0": 19.2, "t1": 20.5, "at": {"x": 22.2, "y": 9.3}, "face": "N", "pose": "idle",
             "moodlet": {"need": "character", "score": 1.0, "title": "Bully! A firing", "why": "the kiln's door glows at dusk; tomorrow's exhibits are inside"}},
        ],
    },
    "now": {"do": "kiln", "x": 22.2, "y": 9.3, "rot": 0, "pose": "standing"},
}

# ---------- the labels, for the page (pottery/GALLERY.md has the same, and the results as they come in) ----------
RESULTS = os.path.join(HERE, "results.json")   # filled in after the paid step: name -> what happened
results = json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
LABELS = {
    "title": "The labels",
    "about": "Every piece tests one thing about the pipeline (a Codex picture, TRELLIS, the clean-up to some 600 to 1,200 triangles, this renderer). "
             "The label says what, and what we expect; the result comes once the piece is made. The shelves on the west wall hold small copies of five of them, "
             "at the size a real pot would be. The second wing is round two: each piece there tests a rule the first round found.",
    "rows": [{"title": title, "cards": [{"n": e["n"], "title": e["title"], "variable": e["variable"], "hypothesis": e["hypothesis"], "result": results.get(name)}
                                         for name, e in EXHIBITS.items() if e["row"] == key]} for key, title in ROWS.items()],
}
SPOTS = [
    {"id": "back-rows", "name": "Vases and jars", "box": [GALLERY_AT[0], GALLERY_AT[1], GALLERY_AT[0] + 12, GALLERY_AT[1] + 4.3], "top": 2.2},
    {"id": "front-row", "name": "The front row", "box": [GALLERY_AT[0], GALLERY_AT[1] + 4.2, GALLERY_AT[0] + 12, GALLERY_AT[1] + 7.5], "top": 1.2},
    {"id": "figure-garden", "name": "The figure garden", "box": [2.5, 12.5, 20, 15.5], "top": 1.9},
    {"id": "kiln-yard", "name": "The kiln yard", "box": [19.75, 4.5, 24, 10.5], "top": 2.6},
]

level = {
    "format": "forge-level/1", "id": "pottery", "name": "The pottery: a gallery of tries",
    "lede": "A potter's gallery and studio, and our lab for what comes through the pipeline. Every piece tests one thing; every failure is an exhibit. Turn it, look along the rows, read the labels, and let the kiln fire at dusk.",
    "about": "Made by pottery/make_level.py from pottery/exhibits.json; see pottery/GALLERY.md. The 24 exhibits and the wheel and kiln are greyboxes in their own shapes until their TRELLIS meshes are made.",
    "measures": "metres; x east, y south; a room's north-west inside corner is its own 0,0",
    "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": W, "d": D, "season": "summer", "fireflies": True, "top": 3.2},
    "time": {"hour": 16.5, "dusk": 0.3},
    "motif": {"name": "celadon and clay", "about": "pale celadon, sage and brick: the potter's own colours"},
    "kinds": KINDS,
    "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "buildings": [{"id": "pottery", "name": "The pottery", "rooms": ["gallery", "studio"], "focus": [11, 6.25],
                   "roofs": [{"kind": "gable", "ridge": "EW", "over": [GALLERY_AT[0], GALLERY_AT[1], STUDIO_AT[0] + 6, GALLERY_AT[1] + 7.5], "eaves": 3.0, "rise": 1.6, "overhang": 0.35}],
                   "chimneys": [{"x": STUDIO_AT[0] + 4.6, "y": GALLERY_AT[1] + 0.3, "w": 0.4, "d": 0.4, "from": 3.0, "top": 5.0, "smoke": False}]}],
    "rooms": [GALLERY, STUDIO],
    "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []},
    "layout": {"items": LAYOUT + STUDIO_LAYOUT},
    "landscape": {
        "about": "The figure walk along the front, the kiln yard to the east, a picket fence and a hedge; the Landscape kit's trees and shrubs.",
        "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (W // 2) for _ in range(-(-D // 2))]},
        "paths": PATHS, "patios": PATIOS, "fences": FENCES,
        "zones": [{"id": "figure-garden", "kind": "outdoor-room", "x0": 2.5, "y0": 13.0, "x1": 20.0, "y1": 15.75, "about": "five figurines at toon size, on low plinths: the toon rules tested in clay"},
                  {"id": "kiln-yard", "kind": "outdoor-room", "x0": 20.5, "y0": 3.5, "x1": 23.75, "y1": 10.0, "about": "the kiln, its woodpile and a stump to sit on while it fires"}],
        "items": ITEMS,
        "backdrop": {"about": "None yet: where the pottery stands is proposed canon (pottery/GALLERY.md).", "resort": BACKDROP},
    },
    "lights": {"about": "Lamps and the kiln's fire come from the catalogue. These are the fittings that are part of the building.",
               "fittings": [{"id": f"gallery-{k}", "kind": "pendant", "floor": 0, "room": "gallery", "x": x, "y": 3.4, "h": 2.6, "colour": "#ffe2b0", "range": 3.4, "on": "dusk"}
                            for k, x in enumerate([2.5, 6.0, 9.5])] +
                           [{"id": "studio", "kind": "pendant", "floor": 0, "room": "studio", "x": 2.8, "y": 3.0, "h": 2.6, "colour": "#ffd08a", "range": 3.4, "on": "dusk"}]},
    "spots": SPOTS,
    "labels": LABELS,
    "occupants": [ROOSEVELT],
}

# ---------- the second wing (round two), north of the gallery ----------
def shift(level, dy):
    """Everything on the site moved south by dy (room-relative things stay as they are)."""
    for r in level["rooms"]:
        r["at"] = [r["at"][0], r["at"][1] + dy]
    for b in level["buildings"]:
        b["focus"] = [b["focus"][0], b["focus"][1] + dy]
        for rf in b["roofs"]:
            rf["over"] = [rf["over"][0], rf["over"][1] + dy, rf["over"][2], rf["over"][3] + dy]
        for c in b["chimneys"]:
            c["y"] += dy
    ls = level["landscape"]
    for path in ls["paths"] + ls["fences"]:
        path["pts"] = [[x, y + dy] for x, y in path["pts"]]
    for t in ls["patios"] + ls["zones"]:
        t["y0"] += dy
        t["y1"] += dy
    for it in ls["items"]:
        it["y"] += dy
    for spot in level["spots"]:
        spot["box"] = [spot["box"][0], spot["box"][1] + dy, spot["box"][2], spot["box"][3] + dy]
    for f in level["lights"]["fittings"]:
        if not f.get("room"):
            f["y"] += dy
    for who in level["occupants"]:
        for stop in who["day"]["stops"]:
            if not stop["at"].get("room"):
                stop["at"]["y"] += dy
        if not who["now"].get("room"):
            who["now"]["y"] += dy


shift(level, DY)
WING_AT = [GALLERY_AT[0], 2.5]   # its south wall is the gallery's north wall: gallery y = 2.5 + 7 + 0.125
WING = {"id": "wing", "name": "The second wing", "kind": "gallery", "floor": 0, "at": WING_AT, "w": 12, "d": 7, "ceiling": 2.8,
        "finish": {"floor": "tile-terracotta", "wall": "limewash", "outside": "brick-clay"},
        "door": {"wall": "S", "at": 4.6, "width": 1.1, "height": 2.2, "to": "gallery"},
        "doors": [{"wall": "S", "at": 6.4, "width": 1.0, "height": 2.2, "to": "gallery"}],
        "windows": [{"wall": "N", "at": 0.5, "width": 1.6, "sill": 1.9, "head": 2.5, "looksAt": "the north sky", "view": 0.6, "glow": 0.05},
                    {"wall": "N", "at": 5.3, "width": 1.4, "sill": 1.9, "head": 2.5, "looksAt": "the north sky", "view": 0.6, "glow": 0.05},
                    {"wall": "N", "at": 10.0, "width": 1.4, "sill": 1.9, "head": 2.5, "looksAt": "the north sky", "view": 0.6, "glow": 0.05},
                    {"wall": "W", "at": 2.5, "width": 1.5, "sill": 0.9, "head": 2.2, "looksAt": "the hedge", "view": 0.5, "glow": 0.2},
                    {"wall": "E", "at": 4.6, "width": 1.4, "sill": 0.9, "head": 2.2, "looksAt": "the lizardkin's sunning rock", "view": 0.8, "glow": 0.2}],
        "site": {"walk": 8, "links": ["gallery"], "seclusion": 0.6, "about": "round two of the lab: the rules from round one, tested; the lizardkin's desk"},
        "traits": ["Two doorways from the gallery", "Terracotta tiles and a lower roof: an addition, not the old hall", "The lizardkin's desk, where he writes the cards"]}
WING_LAYOUT = []
# the back row (north): colour blocks at the whole-place size, the scales, the painted gourd; the two new figures in the corners
for name, x in zip(["pot-urn-two", "pot-urn-three", "pot-urn-low", "pot-jar-scales", "pot-gourd-painted"], [2.5, 4.0, 5.5, 7.0, 8.5]):
    WING_LAYOUT += on("plinth", name, x, 1.4)
WING_LAYOUT += on("plinth-garden", "fig-roosevelt-camp-v2", 0.85, 1.0) + on("plinth-garden", "fig-toby-pirate-v2", 11.15, 1.0)
# the middle row: lumps against quads, the teapot, then the open jar and the plate low, to be looked into
for name, x in zip(["pot-mug-thin", "pot-mug-thin-quads", "pot-teapot"], [1.4, 2.6, 3.8]):
    WING_LAYOUT += on("plinth", name, x, 3.6)
WING_LAYOUT += on("plinth-low", "pot-jar-open", 7.4, 3.6) + on("plinth-low", "pot-plate-painted", 9.0, 3.6)
# the front row (south, by the doorways): the two retries, the still lifes
WING_LAYOUT += on("plinth", "pot-jar-sgraffito", 1.0, 5.6) + on("plinth", "pot-bottle-glass", 2.2, 5.6)
WING_LAYOUT += on("plinth-low", "pot-still-three", 3.4, 5.6) + on("plinth-wide", "pot-still-six", 9.0, 5.6)
# the lizardkin's desk against the east wall, and the lizardkin at it
WING_LAYOUT += [{"kind": "desk", "x": 11.69, "y": 3.6, "rot": 270}, {"kind": "chair-desk", "x": 10.95, "y": 2.55, "rot": 90},
                {"kind": "lizardkin-standing", "x": 10.8, "y": 3.9, "rot": 90}]
# the scale shelf, round two: small copies on the north wall, under the high windows
WING_LAYOUT += [{"kind": "shelf-board", "x": 3.25, "y": 0.12, "rot": 0, "h": 1.35}, {"kind": "shelf-board", "x": 8.75, "y": 0.12, "rot": 0, "h": 1.35}]
for name, x, tall in [("pot-urn-two", 2.95, 0.24), ("pot-urn-three", 3.55, 0.24), ("pot-jar-scales", 8.4, 0.26), ("pot-teapot", 8.8, 0.16), ("pot-mug-thin", 9.15, 0.12)]:
    WING_LAYOUT.append({"kind": name, "x": x, "y": 0.14, "rot": 0, "on": "shelf-board", "hangsOn": "N", "h": 1.35 + 0.12 + UP, "scale": round(tall / KINDS[name]["h"], 2)})
for item in WING_LAYOUT:
    item.update({"room": "wing", "floor": 0})
level["rooms"].insert(0, WING)
level["layout"]["items"] += WING_LAYOUT
level["buildings"].append({"id": "wing", "name": "The second wing", "rooms": ["wing"], "focus": [8, 6],
                           "roofs": [{"kind": "gable", "ridge": "EW", "over": [WING_AT[0], WING_AT[1], WING_AT[0] + 12, WING_AT[1] + 7], "eaves": 2.8, "rise": 1.4, "overhang": 0.3}], "chimneys": []})
level["lights"]["fittings"] += [{"id": f"wing-{k}", "kind": "pendant", "floor": 0, "room": "wing", "x": x, "y": 3.0, "h": 2.45, "colour": "#ffe2b0", "range": 3.4, "on": "dusk"}
                                for k, x in enumerate([2.5, 6.0, 9.5])]
level["spots"].insert(0, {"id": "wing-rows", "name": "The second wing", "box": [WING_AT[0], WING_AT[1], WING_AT[0] + 12, WING_AT[1] + 7], "top": 2.0})
# outside the wing: the hedge runs on north, and the lizardkin's sunning rock on the grass to the east (he likes the heat)
ls = level["landscape"]
next(f for f in ls["fences"] if f["id"] == "west-hedge")["pts"][-1] = [0.5, 1.0]
ls["items"] += [{"kind": "boulder", "x": 17.5, "y": 5.0, "rot": 0, "scale": 1.5}, {"kind": "tree-birch", "x": 21.6, "y": 2.4, "rot": 0},
                {"kind": "shrub-round", "x": 15.2, "y": 2.0, "rot": 0}, {"kind": "fern-clump", "x": 19.0, "y": 6.6, "rot": 0}]
ls["zones"].append({"id": "sunning-rock", "kind": "outdoor-room", "x0": 16, "y0": 3.75, "x1": 19, "y1": 6.25, "about": "the lizardkin's sunning rock: the warm grass east of the wing"})
level["site"]["d"] = D
ls["terrain"]["heights"] = [[0] * (W // 2) for _ in range(-(-D // 2))]
level["about"] = ("Made by pottery/make_level.py from pottery/exhibits.json; see pottery/GALLERY.md. Round one's 24 exhibits in the gallery and the figure garden; "
                  "round two's 14 in the second wing, greyboxes in their own shapes until their TRELLIS meshes are made.")
level["name"] = "Seconds: the lizardkin's pottery"

with open(OUT, "w") as f:
    json.dump(level, f, indent=1)
    f.write("\n")
print("LEVEL written", os.path.relpath(OUT, REPO), f"{len(level["layout"]["items"])} furnishings, {len(level["landscape"]["items"])} in the landscape, {len(EXHIBITS)} exhibits, {len(results)} results")

# ---------- every piece once, front to the south, at its own size, on pale boards: #/cottage/pottery-pieces ----------
# For judging the meshes when they come (and the comparison sheets' "in the renderer" column). In label order, the studio's two last.
PIECES = list(EXHIBITS) + ["potters-wheel", "bottle-kiln"]
COLS, GAP = 6, 2.0
rows = -(-len(PIECES) // COLS)
pw, pd = 2 + COLS * GAP, 2 + rows * GAP + 1
pieces = {
    "format": "forge-level/1", "id": "pottery-pieces", "name": "The pottery's pieces, front to the south", "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": pw, "d": pd, "season": "summer", "top": 2.6}, "time": {"hour": 15, "dusk": 0.1}, "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "kinds": KINDS, "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []}, "layout": {"items": []},
    "landscape": {"terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (int(pw // 2) + 1) for _ in range(int(pd // 2) + 1)]},
                  "paths": [], "patios": [{"id": "floor", "surface": "pale", "x0": 0.1, "y0": 0.1, "x1": pw - 0.1, "y1": pd - 0.1}], "fences": [],
                  "items": [{"kind": k, "x": 2.0 + (n % COLS) * GAP + (0.6 if k == "bottle-kiln" else 0), "y": 2.0 + (n // COLS) * GAP + (0.6 if k == "bottle-kiln" else 0), "rot": 0}
                            for n, k in enumerate(PIECES)], "backdrop": {"resort": []}},
    "lights": {"fittings": []}, "occupants": [],
}
with open(os.path.join(os.path.dirname(OUT), "pottery-pieces.json"), "w") as f:
    json.dump(pieces, f, indent=1)
    f.write("\n")
print("LEVEL written cottage/levels/pottery-pieces.json", len(PIECES), "pieces")

# ---------- the results into GALLERY.md's tables too (the last cell of each exhibit's row) ----------
import re  # noqa: E402

doc_path = os.path.join(HERE, "GALLERY.md")
doc = open(doc_path).read()
for name, e in EXHIBITS.items():
    if results.get(name):
        doc = re.sub(r"^(\| %d \| [^\n]*\| )[^|\n]*( \|)$" % e["n"], lambda m: m.group(1) + results[name].replace("|", "/") + m.group(2), doc, count=1, flags=re.M)
open(doc_path, "w").write(doc)
print("GALLERY.md tables:", sum(1 for n in EXHIBITS if results.get(n)), "results")
