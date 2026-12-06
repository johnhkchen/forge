"""Writes cottage/levels/carpentry.json: the pirate's carpentry studio as a level of the dollhouse game. Free.

    python3 carpentry/joinery.py && python3 carpentry/make_level.py

A boathouse workshop and its yard, and our lab for building wooden things cheaply and in one style. Inside, his
workshop: a workbench, sawhorses with a plank across, a lumber rack by species, a tool wall, a treadle lathe, a ship
model, barrels and rope, and a half-built boat on stocks (he wants a ship). Outside, the sample yard: the same pieces
built several ways side by side, each with a museum card, as the pottery has them.

Every wooden piece here is a joinery recipe (cottage/joinery.json, written by carpentry/joinery.py): boards, turned and
bent parts and lattices in one shared wood material (gallery/cottage-wood.js, cottage/wood.json). The TRELLIS pieces are
the catalogue's own meshes (the workbench, the rose arch, the log bench), once as TRELLIS made them and once re-mapped to
a species; the non-boxy pieces (carpentry/pieces.py) are TRELLIS meshes re-mapped to a species (greyboxes in their own profiles if a mesh is missing).

Measures: metres, x east, y south; a room's items from its own north-west inside corner.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "cottage", "levels", "carpentry.json")
RECIPES = json.load(open(os.path.join(REPO, "cottage", "joinery.json")))["recipes"]
RESULTS = json.load(open(os.path.join(HERE, "results.json"))) if os.path.exists(os.path.join(HERE, "results.json")) else {}
TRELLIS = json.load(open(os.path.join(HERE, "pieces.json")))["pieces"]   # the non-boxy pieces for TRELLIS (pictures drawn, jobs not run)

W, D = 22, 19
SHOP_AT, SHOP_W, SHOP_D = [2, 2], 11.5, 6.5
NOT_WOOD = {"rope-coil", "rope-coil-tall"}

KINDS, USED = {}, set()


def kit(kind, recipe, name=None, look=None, species=None, group="Carpentry", **extra):
    """A kind built from a joinery recipe (one batch, no TRELLIS)."""
    r = RECIPES[recipe]
    USED.add(recipe)
    k = {"name": name or r["name"], "group": group, "w": r["w"], "d": r["d"], "h": r["h"], "price": 20, "vis": 0.5, "joinery": recipe, "new": True,
         "triangles": r["triangles"]}
    if recipe not in NOT_WOOD:
        k["wood"] = True
    if look:
        k["look"] = look
    if species:
        k["pin_species"] = species
    k.update(extra)
    KINDS[kind] = k
    return kind


# the workshop's own pieces, in the page's look (the Look chips)
for kind, recipe in [("workbench", "workbench"), ("sawhorse", "sawhorse"), ("plank", "plank"), ("lumber-rack", "lumber-rack"), ("tool-wall", "tool-wall"),
                     ("lathe", "lathe"), ("boat-on-stocks", "boat-on-stocks"), ("ship-model", "ship-model"), ("barrel", "barrel"), ("shelf", "shelf"),
                     ("chair", "chair"), ("bench", "bench"), ("crate", "box"), ("rope-coil", "rope-coil"), ("rope-coil-tall", "rope-coil-tall"),
                     ("capstan", "capstan"), ("spindle", "spindle"), ("turned-table", "turned-table"), ("table-top", "table-top-only")]:
    kit("kit-" + kind, recipe)
KINDS["kit-tool-wall"]["mount"] = "wall"   # it hangs on the wall over the bench
# the sample yard's comparisons: one recipe, each look pinned, so the three stand side by side
for look in ("flat", "grain", "textured"):
    kit("kit-workbench-" + look, "workbench", name="Workbench, kit, %s" % look, look=look)
for way in ("boxes", "card", "decal"):
    kit("kit-arbor-" + way, "arbor-" + way)
    kit("kit-trellis-" + way, "trellis-" + way)
    kit("kit-net-" + way, "net-" + way)
for sp in ("pine", "oak", "walnut", "weathered", "painted"):
    kit("kit-plank-" + sp, "plank", name="A plank of %s" % sp, species=sp)

# TRELLIS as made, and the same mesh with its wood re-mapped to a species
KINDS["trellis-workbench-oak"] = {"name": "Workbench, TRELLIS, re-mapped to oak", "group": "Carpentry", "w": 1.75, "d": 0.625, "h": 1.05, "price": 20, "vis": 0.5,
                                  "mesh": "workbench", "species": "oak", "wood": True}
KINDS["trellis-log-bench-oak"] = {"name": "Log bench, TRELLIS, re-mapped to oak", "group": "Carpentry", "w": 1.5, "d": 0.6, "h": 0.5, "price": 20, "vis": 0.5,
                                  "mesh": "log-bench", "species": "oak", "wood": True}
KINDS["trellis-rose-arch-weathered"] = {"name": "Rose arch, TRELLIS, its wood re-mapped to weathered", "group": "Carpentry", "w": 1.75, "d": 0.6, "h": 2.3, "price": 20,
                                        "vis": 0.5, "mesh": "rose-arch", "species": "weathered", "wood": True}
# the non-boxy pieces for TRELLIS (made 2026-12-03); a greybox in its own profile if a mesh is missing
def drawn_size(name, w, d, h):
    """Once a piece has its mesh, it is drawn in the mesh's own proportions: as tall as planned, unless that would make
    its footprint wider than planned (cottage/meshes/<name>.json says its size). Until then the planned box."""
    record = os.path.join(REPO, "cottage", "meshes", name + ".json")
    if not os.path.exists(record):
        return w, d, h
    sx, sy, sz = json.load(open(record))["size"]   # (Blender's x across, y deep, z up)
    k = min(h / sz, max(w, d) / max(sx, sy))
    return round(sx * k, 3), round(sy * k, 3), round(sz * k, 3)


for name, p in TRELLIS.items():
    w, d, h = drawn_size(name, p["w"], p["d"], p["h"])
    KINDS[name] = {"name": p["title"], "group": "Carpentry", "w": w, "d": d, "h": h, "price": 30, "vis": 0.5, "mesh": name, "species": p["species"],
                   "vessel": p["shape"], "proxy": p["proxy"], "wood": True, "new": True}
TURN = {"carp-arbor-scroll": 90}   # its mesh came with the arch running front to back: turned to face the camera's side
KINDS["pirate-standing"] = {"name": "The pirate, standing", "group": "Figures", "w": 0.6, "d": 0.5, "h": 1.7, "figure": True, "proxy": "#1f2c4d"}

# ---------- the workshop: a red boathouse with wide doors to the yard ----------
SHOP = {"id": "workshop", "name": "The workshop", "kind": "workshop", "floor": 0, "at": SHOP_AT, "w": SHOP_W, "d": SHOP_D, "ceiling": 3.2,
        "finish": {"floor": "boards-camp", "wall": "plank-brown", "outside": "plank-red"},
        "door": {"wall": "S", "at": 4.4, "width": 2.4, "height": 2.4, "front": True},
        "windows": [{"wall": "S", "at": 0.7, "width": 1.6, "sill": 0.9, "head": 2.2, "looksAt": "the sample yard", "view": 0.9, "glow": 0.35},
                    {"wall": "S", "at": 8.6, "width": 1.6, "sill": 0.9, "head": 2.2, "looksAt": "the arbors", "view": 0.8, "glow": 0.35},
                    {"wall": "E", "at": 2.4, "width": 1.4, "sill": 1.0, "head": 2.2, "looksAt": "the nets", "view": 0.7, "glow": 0.3},
                    {"wall": "N", "at": 9.0, "width": 1.4, "sill": 1.8, "head": 2.5, "looksAt": "the north sky", "view": 0.5, "glow": 0.05}],
        "site": {"walk": 6, "links": [], "seclusion": 0.5, "about": "the bench, the rack, the lathe, and the boat in the middle of the floor"},
        "traits": ["Doors wide enough for a boat", "A lumber rack sorted by species", "A boat on stocks, half planked"]}
SHOP_LAYOUT = [
    {"kind": "kit-lumber-rack", "x": 1.6, "y": 0.3, "rot": 0},
    {"kind": "kit-tool-wall", "x": 5.0, "y": 0.07, "rot": 0},
    {"kind": "kit-workbench", "x": 5.0, "y": 0.45, "rot": 0},
    {"kind": "kit-chair", "x": 4.2, "y": 1.15, "rot": 180},
    {"kind": "kit-lathe", "x": 8.0, "y": 0.4, "rot": 0},
    {"kind": "kit-shelf", "x": 10.5, "y": 0.14, "rot": 0, "h": 1.3},
    {"kind": "kit-ship-model", "x": 10.5, "y": 0.16, "rot": 0, "on": "kit-shelf", "h": 1.6},
    {"kind": "kit-boat-on-stocks", "x": 5.4, "y": 3.5, "rot": 0},
    {"kind": "kit-sawhorse", "x": 1.4, "y": 4.4, "rot": 90}, {"kind": "kit-sawhorse", "x": 2.6, "y": 4.4, "rot": 90},
    {"kind": "kit-plank", "x": 2.0, "y": 4.4, "rot": 0, "on": "kit-sawhorse", "h": 0.62},
    {"kind": "kit-barrel", "x": 10.8, "y": 5.8, "rot": 0}, {"kind": "kit-barrel", "x": 10.1, "y": 5.95, "rot": 0},
    {"kind": "kit-rope-coil-tall", "x": 10.8, "y": 4.9, "rot": 0},
    {"kind": "kit-crate", "x": 0.45, "y": 6.0, "rot": 90}, {"kind": "kit-crate", "x": 0.45, "y": 6.0, "rot": 90, "on": "kit-crate", "h": 0.45},
    {"kind": "kit-spindle", "x": 9.2, "y": 0.95, "rot": 0},
    {"kind": "carp-ships-wheel", "x": 9.9, "y": 3.4, "rot": 270},          # waiting for the boat
    {"kind": "carp-figurehead", "x": 8.45, "y": 3.5, "rot": 90},           # and her figurehead, at the bow, to be fitted
]
for item in SHOP_LAYOUT:
    item.update({"room": "workshop", "floor": 0})

# ---------- the sample yard: rows from tall at the back to low at the front ----------
BACK, MID, FRONT, SAMPLES = 11.4, 13.7, 15.7, 17.5   # (the walk to the doors runs along y 9.7, in front of the arbors)
ROWS = [
    ("arbors", "Lattice three ways: arbors and a trellis panel", BACK, [
        ("rose-arch", "trellis-rose-arch-weathered", "TRELLIS's rose arch, its wood re-mapped to weathered (the catalogue mesh)", "the TRELLIS way: one mesh of about 1,100 triangles",
         "Reads as an arch with roses; its thin lattice is lumps, as the pottery's thin-parts rule says"),
        ("arbor-boxes", "kit-arbor-boxes", "Arbor, lattice of thin boxes", "lattice as merged thin boxes: 12 triangles a slat",
         "Crisp close up, but the most triangles for the fewest pixels: every slat is a box under a pixel thick at Plan"),
        ("arbor-card", "kit-arbor-card", "Arbor, lattice as a pixel card", "lattice as one alpha-cut card a side, drawn by the shader",
         "The same picture as the boxes for 2 triangles a panel; slats never thinner than a pixel, a dither where the gaps get small"),
        ("arbor-decal", "kit-arbor-decal", "Arbor, lattice as a decal", "lattice painted on a solid panel, a creeper behind",
         "Cheapest to read: no holes, so nothing behind shows through; right where a lattice stands against a wall or a hedge"),
        ("arbor-trellis", "carp-arbor-scroll", "Arbor with a scrolled top, TRELLIS", "TRELLIS for the curved, carved top; side panels solid",
         "The scrolls read at Room zoom; at Plan it is the kit arbor's outline for four times the triangles"),
        ("trellis-card", "kit-trellis-card", "Trellis panel, as a pixel card", "a square lattice, free-standing",
         "Never edge-on: the camera stands at a 45 degree corner, so a panel square to the site is always seen at 45 degrees"),
    ]),
    ("workbench", "One workbench, five ways", MID, [
        ("trellis", "workbench", "TRELLIS, as made (the catalogue's workbench)", "TRELLIS's form and TRELLIS's colours",
         "About 1,300 triangles and a 128-pixel picture; its brown is its own, not the yard's"),
        ("remapped", "trellis-workbench-oak", "TRELLIS, its wood re-mapped to oak", "the same mesh, its colours thrown away and re-mapped by brightness onto oak",
         "Keeps TRELLIS's light and dark, takes the shared oak's colours: coherent without a new job"),
        ("flat", "kit-workbench-flat", "Kit, flat colour blocks", "the joinery recipe: 16 boards, about 190 triangles, no picture",
         "At Plan it should earn as many pixels as the TRELLIS bench for a seventh of the triangles"),
        ("grain", "kit-workbench-grain", "Kit, pixel grain", "the same boards, grain drawn by the shader from Room zoom in",
         "Wood that reads as wood close up, flat blocks at Plan; no texture memory"),
        ("textured", "kit-workbench-textured", "Kit, textured", "the same boards, grain from a small picture per species",
         "Looks like the grain but swims at Plan (a texel per pixel or less), and costs texels"),
    ]),
    ("turned", "Turned, bent and carved", FRONT, [
        ("barrel", "kit-barrel", "Barrel, turned", "a lathe profile of 10 staves, four iron hoops", "Unmistakably a barrel at every zoom, for about 180 triangles"),
        ("barrel-trellis", "carp-barrel", "Barrel, TRELLIS", "the control: TRELLIS for what the lathe already does", "The same barrel for six times the triangles and a picture"),
        ("capstan", "kit-capstan", "Capstan, turned", "a lathe-turned drum and four bars", "Reads as a capstan from above (the bars make the star)"),
        ("capstan-trellis", "carp-capstan", "Capstan, TRELLIS", "TRELLIS for the same capstan", "Compared with the turned one: does TRELLIS add anything a lathe profile lacks?"),
        ("table-turned", "kit-turned-table", "Table on turned legs", "four lathe-turned legs, a board top", "The legs' beads show at Detail; at Plan, a dark top on four lines"),
        ("table-hybrid", "kit-table-top", "Table, kit top on TRELLIS cabriole legs", "a hybrid: kit boards, one TRELLIS leg used four times",
         "One small TRELLIS job buys a curved leg for every table in the world"),
        ("chair", "kit-chair", "Slat-back chair, kit", "boards only", "A chair at Room zoom and closer; a dark L at Plan"),
        ("chair-carved", "carp-chair-carved", "Chair with a carved back", "TRELLIS for the carved splat, re-mapped to walnut", "Carving smooths away in the clean-up (rule 1): expect the back to read as a solid panel"),
        ("figurehead", "carp-figurehead", "Figurehead", "TRELLIS for form only, re-mapped to the painted finish", "The face must be the lightest thing on it (rule 3)"),
    ]),
    ("species", "The species library: one plank of each", SAMPLES, [
        (sp, "kit-plank-" + sp, {"pine": "Pine", "oak": "Oak", "walnut": "Walnut", "weathered": "Ship-weathered", "painted": "Painted navy (his colours)"}[sp],
         "one ramp of five colours in cottage/wood.json", "Every plank of this species anywhere in the world is these colours, whatever made it")
        for sp in ("pine", "oak", "walnut", "weathered", "painted")
    ]),
]
LEG_TURN = {(1, 1): 0, (-1, 1): 0, (1, -1): 180, (-1, -1): 180}   # each leg's knee outward (set from the mesh)
SPACING = {"arbors": 2.35, "workbench": 2.4, "turned": 1.7, "species": 1.4}
ITEMS, LABEL_ROWS, n = [], [], 1
for key, title, y, cards in ROWS:
    x0 = 2.4
    row = []
    for k, (cid, kind, ctitle, variable, hypothesis) in enumerate(cards):
        x = x0 + k * SPACING[key]
        ITEMS.append({"kind": kind, "x": round(x, 3), "y": y, "rot": TURN.get(kind, 0)})
        if cid == "table-hybrid":   # the four TRELLIS legs under the kit top
            for sx in (-1, 1):
                for sz in (-1, 1):
                    ITEMS.append({"kind": "carp-cabriole-leg", "x": round(x + sx * 0.47, 3), "y": round(y + sz * 0.24, 3), "rot": LEG_TURN[(sx, sz)]})
        row.append({"n": n, "title": ctitle, "variable": variable, "hypothesis": hypothesis, "result": RESULTS.get(cid)})
        n += 1
    LABEL_ROWS.append({"title": title, "cards": row})
# the nets, along the east side of the yard, facing west
NETS_X = 19.6
for k, way in enumerate(("boxes", "card", "decal")):
    ITEMS.append({"kind": "kit-net-" + way, "x": NETS_X, "y": 10.8 + k * 2.6, "rot": 90})
LABEL_ROWS.insert(1, {"title": "Rope nets (along the east fence)", "cards": [
    {"n": n + k, "title": "Rope net as " + way, "variable": {"boxes": "every strand a thin box", "card": "one alpha-cut card in hemp", "decal": "painted on a solid panel"}[way],
     "hypothesis": {"boxes": "Strands under a pixel at Plan: shimmer and triangles", "card": "A net at every zoom for 2 triangles; dithers where the mesh is fine", "decal": "Reads as a net but blocks the view through it"}[way],
     "result": RESULTS.get("net-" + way)} for k, way in enumerate(("boxes", "card", "decal"))]})
n += 3
# the rest of the yard: salvage, rope, the pirate's bench, lamps
ITEMS += [
    {"kind": "kit-crate", "x": 17.0, "y": 3.0, "rot": 0}, {"kind": "kit-crate", "x": 17.7, "y": 3.2, "rot": 90}, {"kind": "kit-crate", "x": 17.3, "y": 3.1, "rot": 0, "on": "kit-crate", "h": 0.45},
    {"kind": "kit-barrel", "x": 16.0, "y": 3.4, "rot": 0},
    {"kind": "kit-plank-weathered", "x": 16.4, "y": 4.6, "rot": 0}, {"kind": "kit-plank-weathered", "x": 16.5, "y": 4.9, "rot": 0},
    {"kind": "kit-rope-coil", "x": 18.3, "y": 4.4, "rot": 0}, {"kind": "kit-rope-coil", "x": NETS_X - 0.9, "y": 16.0, "rot": 0},
    {"kind": "kit-capstan", "x": 16.0, "y": 6.6, "rot": 0},
    {"kind": "kit-bench", "x": 14.4, "y": 7.7, "rot": 0},
    {"kind": "woodpile-summer", "x": 14.9, "y": 2.4, "rot": 0},
    {"kind": "lantern-post", "x": 16.4, "y": 11.2, "rot": 0}, {"kind": "lantern-post", "x": 10.4, "y": 8.95, "rot": 0},
    {"kind": "tree-birch", "x": 20.6, "y": 2.0, "rot": 0}, {"kind": "tree-fir", "x": 0.9, "y": 1.2, "rot": 0},
    {"kind": "shrub-round", "x": 1.0, "y": 9.8, "rot": 0}, {"kind": "fern-clump", "x": 13.9, "y": 6.6, "rot": 0},
    {"kind": "log-bench", "x": 14.6, "y": 17.6, "rot": 0},
    {"kind": "trellis-log-bench-oak", "x": 10.6, "y": 17.6, "rot": 0},
    {"kind": "kit-bench", "x": 12.6, "y": 17.6, "rot": 0},
]
LABEL_ROWS.append({"title": "In the workshop", "cards": [
    {"n": n + 3, "title": "Ship's wheel on its stand, TRELLIS", "variable": "thin spokes, on purpose: the one thin piece of the set",
     "hypothesis": "TRELLIS keeps the spokes; the lumps clean-up keeps them as one-pixel lines at Room zoom (rule 4)", "result": RESULTS.get("ships-wheel")},
    {"n": n + 4, "title": "The boat on stocks, kit (round one: now the boat on the slipway)", "variable": "a keel, seven bent ribs, four strakes, the transom in his navy: about 500 triangles; in round three it gave way to the boat built in full outside",
     "hypothesis": "Reads as a hull being built from Plan in; the ribs are the picture", "result": RESULTS.get("boat")},
    {"n": n + 5, "title": "The lumber rack, by species", "variable": "pine, oak, walnut, ship-weathered, navy: the library on one rack",
     "hypothesis": "Five clear bands at Room zoom; at Plan the top (navy) wins, as the top colour always does", "result": RESULTS.get("rack")}]})
LABEL_ROWS.append({"title": "Benches by the gate", "cards": [
    {"n": n, "title": "Log bench, TRELLIS, re-mapped to oak", "variable": "TRELLIS's log bench, its wood moved onto oak", "hypothesis": "Joins the oak family without a new job", "result": RESULTS.get("bench-remapped")},
    {"n": n + 1, "title": "Bench, kit", "variable": "two boards, two ends, a stretcher: 60 triangles", "hypothesis": "The bench, for an eighth of the triangles", "result": RESULTS.get("bench-kit")},
    {"n": n + 2, "title": "Log bench, TRELLIS as made (the catalogue's)", "variable": "TRELLIS's own colours", "hypothesis": "Its own brown, beside the shared oak", "result": RESULTS.get("bench-trellis")}]})

GATE_X = 17.4   # the gate and the walk run east of the sample rows, then along the front of the workshop
DOOR_X = SHOP_AT[0] + 4.4 + 1.2
PATHS = [{"id": "to-the-doors", "surface": "gravel", "width": 1.6, "pts": [[GATE_X, 18.4], [GATE_X, 9.7], [DOOR_X, 9.7], [DOOR_X, SHOP_AT[1] + SHOP_D + 0.15]]}]
PATIOS = [{"id": "slipway", "surface": "flag", "up": 0.04, "x0": DOOR_X - 1.6, "y0": SHOP_AT[1] + SHOP_D + 0.2, "x1": DOOR_X + 1.6, "y1": 9.3},
          {"id": "salvage", "surface": "sand", "up": 0.03, "x0": 15.3, "y0": 2.0, "x1": 18.9, "y1": 7.6}]
FENCES = [{"id": "front-picket", "kind": "picket", "h": 0.9, "pts": [[0.5, 18.6], [21.5, 18.6]], "gates": [{"segment": 0, "at": GATE_X - 0.5 - 0.65, "width": 1.3}]},
          {"id": "west-hedge", "kind": "hedge", "h": 1.0, "thick": 0.7, "pts": [[0.4, 18.2], [0.4, 9.0]]}]
SPOTS = [
    {"id": "bench-and-rack", "name": "The bench and the rack", "box": [SHOP_AT[0], SHOP_AT[1], SHOP_AT[0] + 7, SHOP_AT[1] + 2.4], "top": 2.2},
    {"id": "workshop-floor", "name": "The workshop floor", "box": [SHOP_AT[0] + 2.4, SHOP_AT[1] + 2.0, SHOP_AT[0] + 8.4, SHOP_AT[1] + 5.2], "top": 1.6},
    {"id": "arbors", "name": "Lattice three ways", "box": [1.2, 10.3, 15.2, 12.5], "top": 3.1},
    {"id": "workbenches", "name": "One workbench, five ways", "box": [1.2, 12.8, 13.0, 14.6], "top": 1.1},
    {"id": "turned", "name": "Turned, bent and carved", "box": [1.2, 14.9, 16.4, 18.2], "top": 1.1},
    {"id": "nets", "name": "Rope nets", "box": [18.4, 9.4, 21.4, 16.4], "top": 2.3},
]

# ---------- the pirate ----------
PIRATE = {
    "id": "pirate", "name": "The pirate", "short": "The pirate", "colour": "#1f2c4d", "figure": "pirate-standing",
    "who": "A stocky deckhand who believes he is a captain. Practical, good with ropes and salvage, and he wants a ship. This is his workshop: the Square Deal Construction Company's, really, but the boat in the middle is his alone.",
    "brief": ["Pick a board from the rack, by species", "Plane it at the bench", "Turn a spindle on the lathe", "Fit a rib to the boat", "Walk the sample yard and choose the better bench",
              "Look over the arbors at dusk"],
    "like": "Talks to the boat. Calls the oak \"good honest stuff\" and the walnut \"for the captain's cabin\". Never throws away a board: everything salvaged goes on the stack.",
    "pace_m_s": 1.08,   # the deckhand sheet's own walk (cottage/sprites/pirate-deckhand.json), so his feet do not slide
    "budget": 0, "radius": 0.36, "height": 1.7, "party": {"adults": 1, "child": 0}, "sturdy": True, "luggage": [], "storage": {"hang": 0, "fold": 0, "what": "his own workshop"},
    "comfortTemp": [8, 26], "noise": 0.8, "sleepsLight": 0.4, "walk": {"enjoys": 0.6, "burden": 0.0, "stairs": 0.0}, "wantsSeclusion": 0.3,
    "weights": {"sleep": 0, "light": 1, "quiet": 0.3, "privacy": 0.5, "luggage": 0, "arrival": 1, "ease": 1, "calm": 1, "comfort": 1, "purpose": 3, "character": 2},
    "delights": [{"id": "the-boat", "say": "his boat, a little further on", "test": "kit-boat-on-stocks in the workshop"},
                 {"id": "by-species", "say": "every board where it belongs", "test": "kit-lumber-rack in the workshop"}],
    "schedule": [
        {"do": "arrive", "label": "Opens the boat doors", "t0": 15, "t1": 15.5},
        {"do": "rack", "label": "Picks a board by species", "t0": 15.5, "t1": 16.1},
        {"do": "bench", "label": "Planes it at the bench", "t0": 16.1, "t1": 16.9},
        {"do": "lathe", "label": "Turns a spindle", "t0": 16.9, "t1": 17.6},
        {"do": "boat", "label": "Fits a rib to the boat", "t0": 17.6, "t1": 18.6},
        {"do": "yard", "label": "Judges the benches in the yard", "t0": 18.6, "t1": 19.4},
        {"do": "arbor", "label": "Looks over the arbors at dusk", "t0": 19.4, "t1": 20.5},
    ],
    "sprite": "pirate-deckhand",   # HOOK: cottage/sprites/pirate-deckhand.{json,png} (just cottage-figure pirate-deckhand); until it exists the page falls back to the stand-in sheet
    "day": {
        "about": "His afternoon in the workshop and the yard. His sprite is the deckhand sheet (cottage/sprites/pirate-deckhand, baked by just cottage-figure pirate-deckhand); until it exists the page falls back to the stand-in sheet (Roosevelt's walk).",
        "from": 15, "to": 20.5,
        "stops": [
            {"do": "arrive", "label": "Opens the boat doors", "t0": 15, "t1": 15.5, "at": {"room": "workshop", "x": 5.6, "y": 5.9}, "face": "N", "pose": "idle",
             "moodlet": {"need": "character", "score": 0.9, "title": "Doors wide enough for a ship", "why": "a red boathouse, the doors thrown open, the boat inside"}},
            {"do": "rack", "label": "Picks a board by species", "t0": 15.5, "t1": 16.1, "at": {"room": "workshop", "x": 1.6, "y": 1.1}, "face": "N", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.85, "title": "Good honest oak", "why": "the rack sorted pine, oak, walnut, salvage, and his navy-painted boards on top"}},
            {"do": "bench", "label": "Planes it at the bench", "t0": 16.1, "t1": 16.9, "at": {"room": "workshop", "x": 5.6, "y": 1.3}, "face": "N", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.9, "title": "Shavings", "why": "the bench, the vise, the tools on the wall where he can reach them"}},
            {"do": "lathe", "label": "Turns a spindle", "t0": 16.9, "t1": 17.6, "at": {"room": "workshop", "x": 8.0, "y": 1.2}, "face": "N", "pose": "reach",
             "moodlet": {"need": "purpose", "score": 0.85, "title": "Round and round", "why": "a walnut spindle on the lathe, for the boat's rail"}},
            {"do": "boat", "label": "Fits a rib to the boat", "t0": 17.6, "t1": 18.6, "at": {"room": "workshop", "x": 5.4, "y": 5.0}, "face": "N", "pose": "reach",
             "moodlet": {"need": "character", "score": 1.0, "title": "She'll float", "why": "seven ribs up, two strakes on, the transom in his navy: a ship, someday"}},
            {"do": "yard", "label": "Judges the benches in the yard", "t0": 18.6, "t1": 19.4, "at": {"x": 9.0, "y": 14.4}, "face": "N", "pose": "idle",
             "moodlet": {"need": "purpose", "score": 0.8, "title": "The kit bench wins", "why": "five workbenches side by side: the one from boards is the one he would build"}},
            {"do": "arbor", "label": "Looks over the arbors at dusk", "t0": 19.4, "t1": 20.5, "at": {"x": 8.3, "y": 12.6}, "face": "N", "pose": "idle",
             "moodlet": {"need": "comfort", "score": 0.9, "title": "A lattice of his own", "why": "the arbor's slats against the sunset, the lamp coming on"}},
        ],
    },
    "now": {"do": "boat", "room": "workshop", "x": 5.4, "y": 5.0, "rot": 0, "pose": "standing"},
}

level = {
    "format": "forge-level/1", "id": "carpentry", "name": "The pirate's carpentry studio",
    "lede": "A red boathouse workshop and its yard, and our lab for building wooden things cheaply and in one style. Every board, post and lattice is drawn from one wood library; the yard shows the same pieces built several ways, with their cards. Try the Look chips.",
    "about": "Made by carpentry/make_level.py from cottage/joinery.json (carpentry/joinery.py); the wood is gallery/cottage-wood.js with cottage/wood.json. See carpentry/STUDIO.md. The seven non-boxy pieces are TRELLIS meshes, form only, re-mapped to a species; the pirate is the deckhand sprite.",
    "measures": "metres; x east, y south; a room's north-west inside corner is its own 0,0",
    "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": W, "d": D, "season": "summer", "fireflies": True, "top": 3.3},
    "time": {"hour": 16.5, "dusk": 0.3},
    "motif": {"name": "oak, navy and oxblood", "about": "honest oak and salvage grey, with the pirate's navy and oxblood paint"},
    "kinds": KINDS,
    "joinery": {k: RECIPES[k] for k in sorted(USED)},
    "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "buildings": [{"id": "workshop", "name": "The workshop", "rooms": ["workshop"], "focus": [SHOP_AT[0] + SHOP_W / 2, SHOP_AT[1] + SHOP_D / 2],
                   "roofs": [{"kind": "gable", "ridge": "EW", "over": [SHOP_AT[0], SHOP_AT[1], SHOP_AT[0] + SHOP_W, SHOP_AT[1] + SHOP_D], "eaves": 3.2, "rise": 1.7, "overhang": 0.35}],
                   "chimneys": [{"x": SHOP_AT[0] + 10.6, "y": SHOP_AT[1] + 0.4, "w": 0.35, "d": 0.35, "from": 3.2, "top": 5.2, "smoke": True}]}],
    "rooms": [SHOP],
    "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []},
    "layout": {"items": SHOP_LAYOUT},
    "landscape": {
        "about": "The sample yard south of the workshop (rows from tall at the back to low at the front), the nets along the east, the salvage stack to the north-east.",
        "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (W // 2) for _ in range(-(-D // 2))]},
        "paths": PATHS, "patios": PATIOS, "fences": FENCES,
        "zones": [{"id": "sample-yard", "kind": "outdoor-room", "x0": 1.2, "y0": 9.8, "x1": 17.0, "y1": 18.0, "about": "the same pieces built several ways, with their cards"},
                  {"id": "salvage", "kind": "outdoor-room", "x0": 15.3, "y0": 2.0, "x1": 18.9, "y1": 7.6, "about": "salvage: crates, weathered boards, a barrel and rope"}],
        "items": ITEMS,
        "backdrop": {"about": "None yet: where the studio stands is proposed canon (carpentry/STUDIO.md).", "resort": []},
    },
    "lights": {"about": "Two pendants over the bench and the boat; the yard's lamps come from the catalogue.",
               "fittings": [{"id": "shop-bench", "kind": "pendant", "floor": 0, "room": "workshop", "x": 5.0, "y": 1.6, "h": 2.8, "colour": "#ffd9a0", "range": 3.6, "on": "dusk"},
                            {"id": "shop-boat", "kind": "pendant", "floor": 0, "room": "workshop", "x": 5.4, "y": 4.2, "h": 2.8, "colour": "#ffd9a0", "range": 3.6, "on": "dusk"}]},
    "spots": SPOTS,
    "labels": {"title": "The cards", "about": "The yard shows the same pieces built several ways. A kit piece is a joinery recipe: boards, turned and bent parts in the shared wood. "
                                             "A TRELLIS piece is a mesh, once as TRELLIS made it and once with its wood re-mapped to a species. Results are measured by "
                                             "`just efficiency carpentry` (evidence/efficiency/carpentry/).", "rows": LABEL_ROWS},
    "occupants": [PIRATE],
}

# ---------- round two: the halls (carpentry/STUDIO.md, "Round two: the halls") ----------
# A north wing of four halls, built onto the boathouse's north wall as the pottery's second wing is: the yard and the
# boathouse move south to make room. Each hall is one experiment, its pieces built the competing ways side by side.
DY = 6.125            # the boathouse's inside now starts here: the halls' south wall is its north wall
HALL_Y, HALL_D = 1.5, 6.5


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
W = 24
D = int(D + DY + 1)
level["site"].update({"w": W, "d": D, "lod_from": 24})
level["landscape"]["terrain"]["heights"] = [[0] * (W // 2) for _ in range(-(-D // 2))]
SHOP["windows"] = [w for w in SHOP["windows"] if w["wall"] != "N"]
SHOP["shared"] = ["N"]   # its north wall is the halls' south wall, with their doorways in it
for f in level["landscape"]["fences"]:
    if f["id"] == "front-picket":
        f["pts"][-1][0] = W - 0.5
for it in level["landscape"]["items"]:
    if it["kind"] == "tree-birch" and it["x"] > 20:
        it.update({"x": 35.3, "y": 11.2})   # (it stood at the carving shed's door, then at the boat's stern)
    if it["kind"] == "tree-fir":
        it.update({"x": 23.2, "y": 22.8})   # (the south-east corner: by the halls it hid the carving shed)

# this round's own kinds: the near and far halves of each swapped piece, the cards, the lofted recipes, the ornaments
for kind, recipe in [("lod-turned-table", "turned-table"), ("lod-barrel", "barrel"), ("kit-arbor-posts", "arbor-posts"), ("kit-chair-seat", "chair-seat"),
                     ("kit-turned-leg", "turned-leg"), ("loft-barrel", "loft-barrel"), ("loft-capstan", "loft-capstan"), ("loft-cabriole-leg", "loft-cabriole-leg")]:
    kit(kind, recipe)
for kind, recipe in [("lod-turned-table-far", "turned-table-far"), ("lod-barrel-far", "barrel-far")]:
    kit(kind, recipe, name=RECIPES[recipe]["name"])
    near = KINDS[kind.replace("-far", "")]
    KINDS[kind].update({"w": near["w"], "d": near["d"], "h": near["h"]})
for name in ("figurehead", "ships-wheel"):
    base = KINDS["carp-" + name]
    KINDS["lod-" + name] = {**base, "name": base["name"] + " (full, from Room in)"}
    KINDS["lod-%s-far" % name] = {**base, "name": base["name"] + " (far: a lighter clean-up)", "mesh": "carp-%s-far" % name}
    KINDS["hall-" + name] = {**base, "name": base["name"] + " (the mesh, beside its card)"}
for card, of in (("card-ships-wheel", "ships-wheel"), ("card-ships-wheel-2", "ships-wheel"), ("card-figurehead", "figurehead")):
    base = KINDS["carp-" + of]
    KINDS[card] = {k: v for k, v in base.items() if k not in ("mesh", "vessel")} | {"name": base["name"] + (" as a card, two views" if card.endswith("-2") else " as a card, four views"), "card": card}
KINDS["carp-chair-back"] = {"name": "Carved chair back, cut from TRELLIS's chair", "group": "Carpentry", "price": 20, "vis": 0.5, "mesh": "carp-chair-back", "species": "walnut", "wood": True,
                            "vessel": [[1.0, 1.0]], "proxy": "#62402c"}
KINDS["carp-chair-back"].update(dict(zip(("w", "d", "h"), drawn_size("carp-chair-back", 0.45, 0.2, 0.5))))
KINDS["carp-arbor-top"] = {"name": "Scrolled arbor top, cut from TRELLIS's arbor", "group": "Carpentry", "price": 20, "vis": 0.5, "mesh": "carp-arbor-top", "species": "weathered", "wood": True,
                           "vessel": [[1.0, 1.0]], "proxy": "#87827a"}
KINDS["carp-arbor-top"].update(dict(zip(("w", "d", "h"), drawn_size("carp-arbor-top", 0.3, 1.8, 0.6))))


def hall(id_, name, x, w, finish, door_at, door_to, about, traits, east_door=None, ceiling=3.0):
    room = {"id": id_, "name": name, "kind": "workshop", "floor": 0, "at": [x, HALL_Y], "w": w, "d": HALL_D, "ceiling": ceiling, "finish": finish,
            "door": {"wall": "S", "at": door_at, "width": 1.1, "height": 2.2, **({"to": door_to} if door_to else {"front": True})},
            "windows": [{"wall": "N", "at": round(w / 2 - 0.8, 2), "width": 1.6, "sill": 1.8, "head": 2.6, "looksAt": "the north sky", "view": 0.5, "glow": 0.05}],
            "site": {"walk": 4, "links": [door_to] if door_to else [], "seclusion": 0.5, "about": about}, "traits": traits}
    if x > 1.5:
        room["shared"] = ["W"]   # its west wall is the hall before's east wall
    if east_door:
        room["doors"] = [{"wall": "E", "at": 2.6, "width": 1.0, "height": 2.1, "to": east_door}]
    return room


HALLS = [
    hall("joinery-hall", "The joinery hall", 1.0, 5.4, {"floor": "boards-camp", "wall": "plank-brown", "outside": "plank-red"}, 2.0, "workshop",
         "Swap by zoom: each piece two ways, the full one from Room in and a light one further out", ["The back row always full", "The front row swaps at Room zoom"], "paint-shop"),
    hall("paint-shop", "The paint shop", 6.525, 4.4, {"floor": "concrete", "wall": "limewash", "outside": "plank-red"}, 1.7, "workshop",
         "Flat cards from 3D pieces: each mesh beside its picture card", ["Pale walls for judging paint", "Two meshes and their cards"], "mould-loft"),
    hall("mould-loft", "The mould loft", 11.05, 5.4, {"floor": "boards-pale", "wall": "limewash", "outside": "plank-red"}, 3.8, None,
         "TRELLIS for the shape, a recipe for the build: each TRELLIS piece, the recipe lofted from it, and the hand-written one", ["A pale floor to draw the lines on", "Three pieces, three ways"], "carving-shed"),
    hall("carving-shed", "The carving shed", 16.575, 6.6, {"floor": "boards-camp", "wall": "plank-brown", "outside": "plank-red"}, 2.5, None,
         "Recipe furniture with a TRELLIS ornament: the carving only where it shows", ["Arbors and chairs, three ways each"], None, ceiling=3.3),
]
HALL_LAYOUT = {
    "joinery-hall": [   # the back row always full; the front row the same pieces, each a near and a far at one spot
        {"kind": "kit-turned-table", "x": 0.9, "y": 1.4}, {"kind": "kit-barrel", "x": 2.2, "y": 1.4}, {"kind": "carp-figurehead", "x": 3.4, "y": 1.4}, {"kind": "carp-ships-wheel", "x": 4.6, "y": 1.4},
    ] + [it for k, x in (("turned-table", 0.9), ("barrel", 2.2), ("figurehead", 3.4), ("ships-wheel", 4.6))
         for it in ({"kind": "lod-" + k, "x": x, "y": 4.4, "lod": "near"}, {"kind": "lod-%s-far" % k, "x": x, "y": 4.4, "lod": "far", "h": 0})],
    "paint-shop": [
        {"kind": "hall-ships-wheel", "x": 1.2, "y": 1.3}, {"kind": "card-ships-wheel", "x": 3.2, "y": 1.3},
        {"kind": "hall-figurehead", "x": 1.2, "y": 3.4}, {"kind": "card-figurehead", "x": 3.2, "y": 3.4},
        {"kind": "card-ships-wheel-2", "x": 2.2, "y": 5.4},
    ],
    "mould-loft": [it for row, (trellis, loft, hand) in enumerate((("carp-barrel", "loft-barrel", "kit-barrel"), ("carp-capstan", "loft-capstan", "kit-capstan"),
                                                                  ("carp-cabriole-leg", "loft-cabriole-leg", "kit-turned-leg")))
                   for it in ({"kind": trellis, "x": 0.95, "y": 1.3 + 2.0 * row}, {"kind": loft, "x": 2.7, "y": 1.3 + 2.0 * row}, {"kind": hand, "x": 4.45, "y": 1.3 + 2.0 * row})],
    "carving-shed": [
        {"kind": "kit-arbor-card", "x": 1.1, "y": 1.3}, {"kind": "carp-arbor-scroll", "x": 3.3, "y": 1.3, "rot": 90},
        {"kind": "kit-arbor-posts", "x": 5.5, "y": 1.3},
        {"kind": "carp-arbor-top", "x": 5.5, "y": 0.85, "rot": 90, "on": "kit-arbor-posts", "h": 2.3}, {"kind": "carp-arbor-top", "x": 5.5, "y": 1.75, "rot": 90, "on": "kit-arbor-posts", "h": 2.3},
        {"kind": "kit-chair", "x": 1.5, "y": 4.6}, {"kind": "carp-chair-carved", "x": 3.3, "y": 4.6},
        {"kind": "kit-chair-seat", "x": 5.1, "y": 4.6}, {"kind": "carp-chair-back", "x": 5.1, "y": 4.43, "on": "kit-chair-seat", "h": 0.46},
    ],
}
for room in HALLS:
    for it in HALL_LAYOUT[room["id"]]:
        it.setdefault("rot", 0)
        it.update({"room": room["id"], "floor": 0})
        level["layout"]["items"].append(it)
level["rooms"] = HALLS + level["rooms"]
level["buildings"].append({"id": "halls", "name": "The halls", "rooms": [h["id"] for h in HALLS], "focus": [12.1, HALL_Y + HALL_D / 2],
                           "roofs": [{"kind": "gable", "ridge": "EW", "over": [1.0, HALL_Y, 23.175, HALL_Y + HALL_D], "eaves": 3.3, "rise": 1.3, "overhang": 0.3}], "chimneys": []})
level["lights"]["fittings"] += [{"id": "hall-" + h["id"], "kind": "pendant", "floor": 0, "room": h["id"], "x": h["w"] / 2, "y": 3.2, "h": 2.7, "colour": "#ffd9a0", "range": 3.4, "on": "dusk"}
                                for h in HALLS]
level["spots"] = [{"id": h["id"], "name": h["name"].replace("The ", "").capitalize(), "box": [h["at"][0], h["at"][1], h["at"][0] + h["w"], h["at"][1] + h["d"]], "top": 3.0}
                  for h in HALLS] + level["spots"]
level["joinery"] = {k: RECIPES[k] for k in sorted(USED)}
# what scripts/cottage/efficiency.py sets side by side (two builds of one piece: a pixel-for-pixel difference at each zoom)
level["efficiency"] = {"pairs": [["lod-" + k, "lod-%s-far" % k] for k in ("turned-table", "barrel", "figurehead", "ships-wheel")]
                       + [["hall-ships-wheel", "card-ships-wheel"], ["hall-ships-wheel", "card-ships-wheel-2"], ["hall-figurehead", "card-figurehead"]]
                       + [["carp-barrel", "loft-barrel"], ["carp-barrel", "kit-barrel"], ["carp-capstan", "loft-capstan"], ["carp-capstan", "kit-capstan"],
                          ["carp-cabriole-leg", "loft-cabriole-leg"], ["carp-cabriole-leg", "kit-turned-leg"]]}


def card(n, title, variable, hypothesis, rid):
    return {"n": n, "title": title, "variable": variable, "hypothesis": hypothesis, "result": RESULTS.get(rid)}


n0 = max(c["n"] for row in LABEL_ROWS for c in row["cards"]) + 1
HALL_ROWS = [
    {"title": "The joinery hall: swap by zoom", "cards": [
        card(n0, "Turned table, swapped", "turned legs as posts at Board and Plan (108 triangles), lathe legs from Room in (252)", "Half the triangles at Plan, and the swap is hard to see", "lod-turned-table"),
        card(n0 + 1, "Barrel, swapped", "a post for the barrel at Board and Plan (60), the lathe barrel from Room in (180)", "A box barrel shows: a pop when zooming in", "lod-barrel"),
        card(n0 + 2, "Figurehead, swapped", "TRELLIS cleaned light (200 triangles) at Board and Plan, the full clean-up (806) from Room in", "Four times fewer triangles where she is 130 pixels", "lod-figurehead"),
        card(n0 + 3, "Ship's wheel, swapped", "lumps at 240 triangles further out, 898 from Room in", "The worst piece per pixel becomes ordinary", "lod-ships-wheel")]},
    {"title": "The paint shop: flat cards from 3D pieces", "cards": [
        card(n0 + 4, "Ship's wheel, as a card", "baked from the mesh, four corners, every size the toons use: 2 triangles", "Every pixel of the mesh for 2 triangles and a small picture", "card-ships-wheel"),
        card(n0 + 5, "Figurehead, as a card", "the same, four corners", "Her face reads as well as the mesh's", "card-figurehead"),
        card(n0 + 6, "Ship's wheel, two views", "front and back baked, the others drawn as mirrors: half the picture", "Right for a piece that is the same left and right", "card-ships-wheel-2")]},
    {"title": "The mould loft: TRELLIS for the shape, a recipe for the build", "cards": [
        card(n0 + 7, "Barrel, lofted", "a lathe recipe read off TRELLIS's barrel: rings, and its dark hoops as iron", "As close to TRELLIS as the hand recipe, for fewer triangles", "loft-barrel"),
        card(n0 + 8, "Capstan, lofted", "the same, with bars found where the shape stands out", "Gets the drum; the bars are the test", "loft-capstan"),
        card(n0 + 9, "Cabriole leg, lofted", "rings that follow the leg's bends: a lathe cannot, a loft can", "The S-curve as a recipe, for a third of TRELLIS's triangles", "loft-cabriole-leg")]},
    {"title": "The carving shed: recipe furniture, a TRELLIS ornament", "cards": [
        card(n0 + 10, "Chair, recipe seat and TRELLIS back", "the carved back cut off TRELLIS's chair and set on a recipe seat", "The carving where it shows, boards for the rest", "chair-hybrid"),
        card(n0 + 11, "Arbor, recipe posts and TRELLIS top", "the scrolled board cut off TRELLIS's arbor and set on recipe posts with pixel-card lattice", "The scrolls, with a lattice you can see through", "arbor-hybrid")]},
]
level["labels"]["rows"] = HALL_ROWS + level["labels"]["rows"]
level["labels"]["about"] += " The four halls north of the workshop are round two: each asks one question."
level["about"] += " Round two's four halls (north of the workshop): swap by zoom, flat cards, lofted recipes, carved ornaments."

# ---------- round three: the boat on the slipway (carpentry/STUDIO.md, "Round three: the boat") ----------
# The workshop's greybox boat-on-stocks is gone; the boat is built in full on a slipway east of the yard: hull, frames,
# deck, mast and rigging as recipes (carpentry/boat.py), its fittings swapped by zoom (meshes or lathes near, cards or
# outline-keeping lathes far), staging, a steam box and a lumber stack round it.
import boat as BOAT  # noqa: E402

W = 36
level["site"].update({"w": W, "top": 10.6})
level["landscape"]["terrain"]["heights"] = [[0] * (W // 2) for _ in range(-(-D // 2))]
for f in level["landscape"]["fences"]:
    if f["id"] == "front-picket":
        f["pts"][-1][0] = W - 0.5
level["layout"]["items"] = [it for it in level["layout"]["items"] if not (it.get("room") == "workshop" and it["kind"] in ("kit-boat-on-stocks", "carp-figurehead", "carp-ships-wheel"))]
level["layout"]["items"] += [   # the workshop's middle, with the boat outside: rib stock on two more sawhorses
    {"kind": "kit-sawhorse", "x": 4.6, "y": 3.6, "rot": 0, "room": "workshop", "floor": 0}, {"kind": "kit-sawhorse", "x": 6.6, "y": 3.6, "rot": 0, "room": "workshop", "floor": 0},
    {"kind": "kit-plank-oak", "x": 5.6, "y": 3.55, "rot": 0, "on": "kit-sawhorse", "h": 0.62, "room": "workshop", "floor": 0},
    {"kind": "kit-plank-oak", "x": 5.6, "y": 3.75, "rot": 0, "on": "kit-sawhorse", "h": 0.65, "room": "workshop", "floor": 0}]

for kind, recipe in [("boat-hull", "boat-hull"), ("boat-frames", "boat-frames"), ("boat-frames-far", "boat-frames-far"), ("boat-deck", "boat-deck"), ("boat-mast", "boat-mast"), ("boat-mast-far", "boat-mast-far"),
                     ("boat-shrouds", "boat-shrouds"), ("boat-stays", "boat-stays"), ("boat-cradle", "boat-cradle"), ("boat-staging", "boat-staging"),
                     ("steam-box", "steam-box"), ("lumber-stack", "lumber-stack"), ("rig-test-boxes", "rig-test-boxes"), ("rig-test-cards", "rig-test-cards"), ("rig-test-lines", "rig-test-lines"),
                     ("boat-barrel", "loft-barrel"), ("boat-barrel-far", "loft-barrel-far2"), ("boat-capstan", "loft-capstan"), ("boat-capstan-far", "loft-capstan-far2")]:
    kit(kind, recipe, name=RECIPES[recipe]["name"])
for far, near in (("boat-mast-far", "boat-mast"), ("boat-barrel-far", "boat-barrel"), ("boat-capstan-far", "boat-capstan"), ("boat-frames-far", "boat-frames")):
    KINDS[far].update({k: KINDS[near][k] for k in ("w", "d", "h")})
    KINDS[far]["seed_as"] = KINDS[near]["seed_as"] = near   # the two halves of a swap keep the same board tones
for name, mesh, card_ in (("figurehead", "carp-figurehead", "card-figurehead-far"), ("wheel", "carp-ships-wheel", "card-ships-wheel-far")):
    base = KINDS[mesh]
    KINDS["boat-" + name] = {**base, "name": base["name"] + " (on the boat: the mesh, from Room in)"}
    KINDS["boat-%s-far" % name] = {k: v for k, v in base.items() if k not in ("mesh", "vessel")} | {"name": base["name"] + " (on the boat: a card baked only at the far sizes)", "card": card_}

BX, BZ = 29.0, 17.0    # the boat's middle on the site (x east, y south); its bow to the east
deck_h = lambda x: round(BOAT.sheer_y(x) + 0.02, 3)
on_boat = lambda kind, x=0.0, z=0.0, h=0.0, rot=0, **kw: {"kind": kind, "x": round(BX + x, 3), "y": round(BZ + z, 3), "rot": rot, "on": "boat-hull", "h": h, **kw}
SLIPWAY = [
    {"kind": "boat-cradle", "x": BX, "y": BZ, "rot": 0},
    # (the frames are not swapped: a far version, every rib at three points a side, moved 37% of their see-through outline at
    # the swap, measured in evidence/efficiency/carpentry-frames-far/; they are drawn whole at every zoom)
    on_boat("boat-hull"), on_boat("boat-frames"), on_boat("boat-deck"),
    on_boat("boat-mast", lod="near"), on_boat("boat-mast-far", lod="far"),
    on_boat("boat-shrouds"), on_boat("boat-stays"),
    {"kind": "boat-staging", "x": BX + 0.45, "y": BZ, "rot": 0},
    # on deck: the lofted capstan forward, two barrels by the mast, a coil of rope (each swapped by zoom where it has a far version)
    on_boat("boat-capstan", 3.0, 0.0, deck_h(3.0), lod="near"), on_boat("boat-capstan-far", 3.0, 0.0, deck_h(3.0), lod="far"),
    on_boat("boat-barrel", 2.1, 0.55, deck_h(2.1), lod="near"), on_boat("boat-barrel-far", 2.1, 0.55, deck_h(2.1), lod="far"),
    on_boat("boat-barrel", 2.1, -0.55, deck_h(2.1), lod="near"), on_boat("boat-barrel-far", 2.1, -0.55, deck_h(2.1), lod="far"),
    on_boat("kit-rope-coil", 0.6, 0.6, deck_h(0.6)),
    # the figurehead under the bowsprit, facing forward (east: towards the camera's south-east corner)
    on_boat("boat-figurehead", 4.15, 0.0, 0.95, rot=270, lod="near"), on_boat("boat-figurehead-far", 4.15, 0.0, 0.95, rot=270, lod="far"),
    # the ship's wheel, waiting on the slipway by the open stern
    # (a quarter turn: a card has four corners baked, and at 300 degrees it stood 30 degrees off its nearest: its silhouette 37% off the mesh's)
    {"kind": "boat-wheel", "x": BX - 4.6, "y": BZ - 1.4, "rot": 270, "lod": "near"}, {"kind": "boat-wheel-far", "x": BX - 4.6, "y": BZ - 1.4, "rot": 270, "lod": "far", "h": 0},
    # round it: the steam box, the lumber stack, sawhorses with a plank, crates and rope, two lamps
    {"kind": "steam-box", "x": 26.4, "y": 21.6, "rot": 0}, {"kind": "lumber-stack", "x": 31.8, "y": 21.6, "rot": 0},
    {"kind": "kit-sawhorse", "x": 34.2, "y": 21.0, "rot": 90}, {"kind": "kit-sawhorse", "x": 34.2, "y": 22.4, "rot": 90},
    {"kind": "kit-plank-oak", "x": 34.2, "y": 21.7, "rot": 90, "on": "kit-sawhorse", "h": 0.62},
    {"kind": "kit-crate", "x": 24.9, "y": 19.6, "rot": 0}, {"kind": "kit-crate", "x": 24.9, "y": 20.3, "rot": 90}, {"kind": "kit-rope-coil-tall", "x": 25.6, "y": 14.2, "rot": 0},
    {"kind": "lantern-post", "x": 24.6, "y": 16.4, "rot": 0}, {"kind": "lantern-post", "x": 35.2, "y": 19.0, "rot": 0},
    # the rigging, three ways, on test stands along the slipway's north edge
    {"kind": "rig-test-boxes", "x": 27.0, "y": 11.8, "rot": 0}, {"kind": "rig-test-cards", "x": 29.4, "y": 11.8, "rot": 0}, {"kind": "rig-test-lines", "x": 31.8, "y": 11.8, "rot": 0},
]
level["landscape"]["items"] += SLIPWAY
level["landscape"]["patios"].append({"id": "slipway", "surface": "flag", "up": 0.03, "x0": 24.2, "y0": 10.8, "x1": 35.7, "y1": 23.4})
level["landscape"]["paths"].append({"id": "to-the-slipway", "surface": "gravel", "width": 1.2, "pts": [[GATE_X, 15.6], [24.2, 15.6]]})
level["landscape"]["zones"].append({"id": "slipway", "kind": "outdoor-room", "x0": 24.2, "y0": 10.8, "x1": 35.7, "y1": 23.4, "about": "the pirate's boat, built in full: one end finished, the other open framing"})
level["spots"].insert(0, {"id": "slipway", "name": "The boat", "box": [24.2, 13.4, 35.6, 20.6], "top": 10.4})
level["buildings"][0]["focus"] = level["buildings"][0]["focus"]   # (the boathouse as it was)
level["landscape"]["about"] += " The slipway east of the yard, with the boat."
level["lights"]["about"] += " The slipway's two lamps from the catalogue."

# the pirate's day at the boat: the steam box, then planking from beside the staging
p = level["occupants"][0]
p["schedule"] = [s for s in p["schedule"] if s["do"] != "boat"]
p["day"]["stops"] = [s for s in p["day"]["stops"] if s["do"] != "boat"]
# (the yard before the boat: from the lathe straight to the steam box was 36 m, longer than its stop; measured with the deckhand's 1.08 m/s)
# (and the day ends at the boat: from the slipway back to the arbors was 31 m round the nets)
times = {"arrive": (15.0, 15.3), "rack": (15.3, 15.9), "bench": (15.9, 16.4), "lathe": (16.4, 16.9), "yard": (16.9, 17.4), "steam": (17.4, 18.5), "boat": (18.5, 19.4), "dusk": (19.4, 20.5)}
new = [
    {"do": "steam", "label": "Steams a plank in the steam box", "at": {"x": 26.4, "y": 22.6}, "face": "N", "pose": "reach",
     "moodlet": {"need": "purpose", "score": 0.85, "title": "Twenty minutes an inch", "why": "the boiler ticking, a strake of oak in the box going soft enough to bend"}},
    {"do": "boat", "label": "Hangs a strake on the hull", "at": {"x": 30.2, "y": 19.6}, "face": "N", "pose": "reach",
     "moodlet": {"need": "character", "score": 1.0, "title": "She has a shape now", "why": "the bow planked and painted his navy, the stern still open ribs; one more strake, and the mast already stepped"}},
]
new.append({"do": "dusk", "label": "Sits by his boat at dusk", "at": {"x": 27.6, "y": 19.9}, "face": "N", "pose": "idle",
            "moodlet": {"need": "comfort", "score": 0.95, "title": "Her lines against the sky", "why": "the lamps on along the slipway, the shrouds and stays drawn against the dusk, the open ribs aft"}})
p["day"]["stops"] = [x for x in p["day"]["stops"] if x["do"] != "arbor"]
stops = {s["do"]: s for s in p["day"]["stops"] + new}
p["day"]["stops"] = [dict(stops[k], t0=t[0], t1=t[1]) for k, t in times.items()]
p["schedule"] = [{"do": k, "label": stops[k]["label"], "t0": t[0], "t1": t[1]} for k, t in times.items()]
p["now"] = {"do": "boat", "x": 30.2, "y": 19.6, "rot": 0, "pose": "standing"}
p["brief"] = [b for b in p["brief"] if "rib" not in b and "arbor" not in b] + ["Steam a plank and hang it on the hull", "Sit by the boat at dusk"]

level["efficiency"]["pairs"] += [["boat-mast", "boat-mast-far"], ["boat-figurehead", "boat-figurehead-far"], ["boat-wheel", "boat-wheel-far"],
                                 ["boat-capstan", "boat-capstan-far"], ["boat-barrel", "boat-barrel-far"]]
level["efficiency"]["crawl"] = ["boat-shrouds", "boat-stays", "rig-test-boxes", "rig-test-cards", "rig-test-cards:lines", "rig-test-lines", "kit-net-card", "kit-arbor-card"]

nb = max(c["n"] for row in level["labels"]["rows"] for c in row["cards"]) + 1
BOAT_ROW = {"title": "Round three: the boat on the slipway", "cards": [
    card(nb, "Hull", "strakes as strips through the lines plan, the keel and stem a sweep, the transom a strip: painted forward, raw aft", "A clear hull outline at Board and Plan for about 500 triangles", "boat-hull"),
    card(nb + 1, "Frames", "ribs swept along the sections, inwales, deck beams: the open half", "Ribs read from Room in; at Plan the open half is a lighter, ribbed shape", "boat-frames"),
    card(nb + 2, "Deck", "strip planks between the sheer lines, a hatch, a toerail", "Its planking shows from Room in", "boat-deck"),
    card(nb + 3, "Mast, boom and bowsprit", "turned; far: 5 sides and only the rings of its outline", "The same line at Plan for half the triangles; no pop", "boat-mast"),
    card(nb + 4, "Shrouds and ratlines", "one lattice card a side (2 triangles): ratlines never under a pixel, dithered where they would be, the dither held by the piece", "Present at Board and Plan, not shimmering when the camera pans", "boat-shrouds"),
    card(nb + 5, "Stays and halyards", "lines: one screen pixel at every zoom, no triangles", "Never lost, never thick, never crawling", "boat-stays"),
    card(nb + 6, "Figurehead", "the mesh from Room in, a card baked only at the far sizes further out", "Two triangles where she is a dozen pixels, a few kilobytes of picture", "boat-figurehead"),
    card(nb + 7, "Ship's wheel", "the same: mesh near, card far", "The worst piece per pixel, made cheap where it is small", "boat-wheel"),
    card(nb + 8, "Capstan and barrels", "the lofted capstan and the lathe barrel; far: fewer facets, the same outline (not posts)", "A far version that does not pop", "boat-capstan"),
    card(nb + 9, "Rigging test: thin boxes", "shrouds, ratlines and a stay as 12-triangle boxes", "Broken and flickering at Board and Plan", "rig-test-boxes"),
    card(nb + 10, "Rigging test: a card and a line", "the shroud web a card, the stay a line", "The boat's way: present, cheap, still", "rig-test-cards"),
    card(nb + 11, "Rigging test: lines", "everything a line", "Present at every zoom, but a line is a pixel even at Macro", "rig-test-lines")]}
level["labels"]["rows"] = [BOAT_ROW] + level["labels"]["rows"]
level["joinery"] = {k: RECIPES[k] for k in sorted(USED)}
level["about"] += " Round three: the boat on the slipway east of the yard."

with open(OUT, "w") as f:
    json.dump(level, f, indent=1)
    f.write("\n")
print("LEVEL written", os.path.relpath(OUT, REPO), len(SHOP_LAYOUT), "in the workshop,", len(ITEMS), "in the yard,", len(KINDS), "kinds,", len(USED), "recipes,", len(RESULTS), "results")
