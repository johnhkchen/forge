"""Writes cottage/levels/landscape-kit.json: the Landscape kit laid out as one small garden. Free.

    python3 landscape/make_level.py

Open it at #/cottage/landscape-kit, and in another season at #/cottage/landscape-kit@spring (autumn, winter): the page
offers the four as a switch. Every piece is a kind of catalogue/resort.json; the trees and shrubs still waiting for their
TRELLIS meshes (`pending` there) are drawn as greyboxes in their crown's shape and the season's leaf. The hedges, walls,
fences, paths, beds and the pond are the Landscape tool's own runs and tiles, drawn from simple shapes.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "cottage", "levels", "landscape-kit.json")
W, D = 20, 16

SHED = {"id": "shed", "name": "The potting shed", "kind": "garden", "floor": 0, "at": [3, 2], "w": 3.5, "d": 2.5, "ceiling": 2.3,
        "finish": {"floor": "boards-pale", "wall": "plaster-sage", "outside": "clapboard-sage"},
        "door": {"wall": "S", "at": 1.25, "width": 0.9, "height": 2.0, "front": True},
        "windows": [{"wall": "E", "at": 0.8, "width": 0.9, "sill": 0.9, "head": 1.8, "looksAt": "the birches", "view": 0.8, "glow": 0.3}],
        "site": {"walk": 8, "links": [], "seclusion": 0.6, "about": "pots, seed trays and the garden's tools"},
        "traits": ["A bench under the east window", "Pots on the floor by the door"]}
LAYOUT = [
    {"kind": "workbench", "room": "shed", "floor": 0, "x": 1.9, "y": 0.35, "rot": 0},
    {"kind": "plant", "room": "shed", "floor": 0, "x": 0.4, "y": 2.0, "rot": 0},
    {"kind": "plant", "room": "shed", "floor": 0, "x": 0.4, "y": 1.45, "rot": 0},
    {"kind": "flowers", "room": "shed", "floor": 0, "x": 2.4, "y": 0.3, "rot": 0, "on": "workbench", "h": 0.9},
]

RUNS = [   # the edges: a hedge round the back with a corner, a stone wall on the east with a gate, a picket fence along the front with a gate, rails on the west
    {"id": "back-hedge", "kind": "hedge", "h": 1.0, "thick": 0.7, "pts": [[0.5, 9.0], [0.5, 0.5], [19.5, 0.5]]},
    {"id": "east-wall", "kind": "stone-wall", "h": 0.7, "pts": [[19.5, 1.2], [19.5, 15.5]], "gates": [{"segment": 0, "at": 6.4, "width": 1.2}]},
    {"id": "front-picket", "kind": "picket", "h": 0.9, "pts": [[0.5, 15.5], [19.5, 15.5]], "gates": [{"segment": 0, "at": 7.6, "width": 1.3}]},
    {"id": "west-rails", "kind": "rail-fence", "h": 1.0, "pts": [[0.5, 9.6], [0.5, 15.5]]},
]
PATHS = [
    {"id": "brick-walk", "surface": "brick", "width": 1.25, "pts": [[8.25, 15.4], [8.25, 8.0], [4.7, 8.0], [4.7, 4.6]]},
    {"id": "to-the-pond", "surface": "stepping", "width": 0.75, "pts": [[8.9, 11.0], [11.6, 12.2]]},
    {"id": "side-gate", "surface": "gravel", "width": 1.0, "pts": [[19.4, 7.0], [18.1, 7.0]]},
    {"id": "orchard-walk", "surface": "flag", "width": 1.0, "pts": [[1.4, 13.4], [7.5, 13.4]]},
]
PATIOS = [
    {"id": "lawn", "surface": "mown", "up": 0.03, "x0": 11, "y0": 4.5, "x1": 18, "y1": 10.5},
    {"id": "pond", "surface": "pond", "x0": 12, "y0": 11.5, "x1": 15.5, "y1": 14.5},
    {"id": "west-border", "surface": "bed", "x0": 1.2, "y0": 5.0, "x1": 3.0, "y1": 7.0},
    {"id": "beach-corner", "surface": "sand", "up": 0.03, "x0": 16.75, "y0": 12.25, "x1": 19.0, "y1": 15.0},
]
ITEMS = [
    # the north strip: one of each big tree
    {"kind": "tree-fir", "x": 1.9, "y": 8.6, "rot": 0}, {"kind": "tree-fir", "x": 7.6, "y": 1.9, "rot": 90},
    {"kind": "tree-broadleaf", "x": 10.2, "y": 2.4, "rot": 0},
    {"kind": "oak", "x": 13.3, "y": 2.6, "rot": 0, "scale": 0.9},
    {"kind": "tree-birch", "x": 15.8, "y": 2.2, "rot": 0}, {"kind": "tree-birch", "x": 17.2, "y": 3.3, "rot": 90}, {"kind": "tree-birch", "x": 18.5, "y": 1.8, "rot": 180},
    # by the shed: its woodpile, flowering shrubs, two stump seats
    {"kind": "woodpile-summer", "x": 7.2, "y": 4.2, "rot": 90},
    {"kind": "shrub-flowering", "x": 4.4, "y": 6.0, "rot": 0}, {"kind": "shrub-flowering", "x": 6.2, "y": 6.6, "rot": 90},
    {"kind": "tree-stump", "x": 4.2, "y": 9.4, "rot": 0}, {"kind": "tree-stump", "x": 5.4, "y": 9.9, "rot": 0},
    # the brick walk: round shrubs either side, the rose arch at the gate, two lantern posts
    {"kind": "shrub-round", "x": 7.2, "y": 10.2, "rot": 0}, {"kind": "shrub-round", "x": 9.3, "y": 9.4, "rot": 0},
    {"kind": "shrub-round", "x": 7.2, "y": 12.0, "rot": 0},
    {"kind": "rose-arch", "x": 8.25, "y": 14.4, "rot": 0},
    {"kind": "lantern-post", "x": 9.6, "y": 13.9, "rot": 0}, {"kind": "lantern-post", "x": 3.6, "y": 7.6, "rot": 0},
    # the orchard and the front beds
    {"kind": "tree-apple", "x": 2.6, "y": 11.6, "rot": 0}, {"kind": "tree-apple", "x": 5.0, "y": 11.9, "rot": 90},
    {"kind": "flower-bed", "x": 2.2, "y": 14.8, "rot": 0}, {"kind": "flower-bed", "x": 4.2, "y": 14.8, "rot": 0}, {"kind": "flower-bed", "x": 6.2, "y": 14.8, "rot": 0},
    # the pond: a bird bath, ferns and tall grass round it, rocks
    {"kind": "bird-bath", "x": 16.2, "y": 11.4, "rot": 0},
    {"kind": "fern-clump", "x": 11.5, "y": 14.6, "rot": 0}, {"kind": "fern-clump", "x": 15.9, "y": 14.0, "rot": 90},
    {"kind": "grass-tuft", "x": 11.4, "y": 11.4, "rot": 0}, {"kind": "grass-tuft", "x": 15.9, "y": 12.6, "rot": 0}, {"kind": "grass-tuft", "x": 10.6, "y": 13.6, "rot": 0},
    {"kind": "rock-cluster", "x": 13.0, "y": 15.0, "rot": 0},
    {"kind": "boulder", "x": 14.9, "y": 15.0, "rot": 90, "scale": 0.6}, {"kind": "boulder", "x": 10.9, "y": 10.9, "rot": 0, "scale": 0.5},
    # the beach corner: a palm and a lounger on the sand (the resort's)
    {"kind": "tree-palm", "x": 18.3, "y": 13.2, "rot": 0},
    {"kind": "patio-lounger", "x": 17.6, "y": 14.4, "rot": 90},
    # on the lawn: a single big boulder to sit on, and nothing else (a lawn is for room)
    {"kind": "boulder", "x": 16.8, "y": 5.6, "rot": 0, "scale": 1.6},
]

level = {
    "format": "forge-level/1", "id": "landscape-kit", "name": "The Landscape kit: one small garden",
    "lede": "Every piece of the Landscape kit in one garden: trees, shrubs, beds, a pond, hedges, walls, fences and paths. Switch the season: one mesh serves all four, its leaves recoloured.",
    "about": "Made by landscape/make_level.py; see landscape/KIT.md. The trees and shrubs waiting for their TRELLIS meshes are greyboxes until then.",
    "measures": "metres; x east, y south", "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": W, "d": D, "season": "summer", "fireflies": True, "top": 4.5},
    "seasons": ["spring", "summer", "autumn", "winter"],
    "time": {"hour": 16.5, "dusk": 0.3},
    "floors": [{"index": 0, "z": 0, "name": "Ground"}],
    "buildings": [{"id": "shed", "name": "The potting shed", "rooms": ["shed"], "focus": [4.75, 3.25],
                   "roofs": [{"kind": "gable", "ridge": "EW", "over": [3, 2, 6.5, 4.5], "eaves": 2.3, "rise": 1.0, "overhang": 0.3}], "chimneys": []}],
    "rooms": [SHED],
    "build": {"wall": {"thick": 0.1, "cut": 0.3}, "stairs": []},
    "layout": {"items": LAYOUT},
    "landscape": {
        "about": "The Landscape kit (catalogue/resort.json `landscape` and the kinds marked `seasons`), laid out as a garden.",
        "terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (W // 2) for _ in range(D // 2)]},
        "paths": PATHS, "patios": PATIOS, "fences": RUNS,
        "zones": [{"id": "lawn", "kind": "lawn", "x0": 11, "y0": 4.5, "x1": 18, "y1": 10.5, "about": "kept open"}],
        "items": ITEMS, "backdrop": {"resort": []},
    },
    "lights": {"fittings": [{"id": "shed", "kind": "pendant", "floor": 0, "room": "shed", "x": 1.75, "y": 1.25, "h": 2.0, "colour": "#ffd08a", "range": 2.6, "on": "dusk"}]},
    "occupants": [],
}
with open(OUT, "w") as f:
    json.dump(level, f, indent=1)
    f.write("\n")
print("LEVEL written cottage/levels/landscape-kit.json", f"{len(ITEMS)} pieces, {len(RUNS)} runs, {len(PATHS)} paths, {len(PATIOS)} tiles")

# ---------- the kit's meshes set out to be judged: #/cottage/landscape-pieces (and @autumn, @winter...) ----------
# Each once, front to the south, blown up to about two metres, on pale boards; landscape/shots.py --pieces pictures it in every season.
KINDS = json.load(open(os.path.join(os.path.dirname(HERE), "catalogue", "resort.json")))["kinds"]
PIECES = ["tree-broadleaf", "tree-fir", "tree-apple", "tree-birch", "tree-palm", "shrub-round", "shrub-flowering", "flower-bed", "grass-tuft", "fern-clump",
          "rock-cluster", "bird-bath", "rose-arch", "tree-stump", "oak"]
COLS, GAP = 5, 3.4
rows = -(-len(PIECES) // COLS)
pw, pd = 2 + COLS * GAP, 2 + rows * GAP
pieces = {
    "format": "forge-level/1", "id": "landscape-pieces", "name": "The Landscape kit's meshes, front to the south", "grid": 0.125, "catalogue": "../catalogue.json",
    "site": {"w": pw, "d": pd, "season": "summer", "top": 2.4}, "seasons": ["spring", "summer", "autumn", "winter"], "time": {"hour": 15, "dusk": 0.1},
    "floors": [{"index": 0, "z": 0, "name": "Ground"}], "buildings": [], "rooms": [], "build": {"wall": {"thick": 0.125, "cut": 0.3}, "stairs": []}, "layout": {"items": []},
    "landscape": {"terrain": {"cell": 2, "step": 0.25, "heights": [[0] * (int(pw // 2) + 1) for _ in range(int(pd // 2) + 1)]},
                  "paths": [], "patios": [{"id": "floor", "surface": "pale", "x0": 0.1, "y0": 0.1, "x1": pw - 0.1, "y1": pd - 0.1}], "fences": [],
                  "items": [{"kind": k, "x": 2.7 + (n % COLS) * GAP, "y": 2.7 + (n // COLS) * GAP, "rot": 0, "scale": round(2.4 / max(KINDS[k]["w"], KINDS[k]["d"], KINDS[k]["h"]), 2)}
                            for n, k in enumerate(PIECES)], "backdrop": {"resort": []}},
    "lights": {"fittings": []}, "occupants": [],
}
with open(os.path.join(os.path.dirname(OUT), "landscape-pieces.json"), "w") as f:
    json.dump(pieces, f, indent=1)
    f.write("\n")
print("LEVEL written cottage/levels/landscape-pieces.json", len(PIECES), "pieces")
