"""Writes cottage/joinery.json: the shared joinery recipes, furniture as data. Free.

    python3 carpentry/joinery.py

A recipe is a list of parts in the piece's own space: metres, x across its width, y up, z through its depth, with the
middle of its footprint on the floor at 0. Each part is one of:

  board    {"part": "board", "c": [x, y, z], "s": [w, h, d]}: a box (12 triangles) round its centre; its grain runs along
           its longest side, or "grain": "x" | "y" | "z"; "r": [rx, ry, rz] degrees turns it round its centre
  turned   {"part": "turned", "c": [...], "length": L, "axis": "y", "profile": [[radius, share of length], ...], "sides": 8}:
           a lathe-turned part (spindles, legs, barrels, a capstan's drum); "caps": false leaves its ends open
  bent     {"part": "bent", "c": [...], "radius": R, "from": 0, "to": 180, "s": [thickness, width], "segments": 6,
           "plane": "x" | "z"}: a board bent along an arc (an arbor's arch, a boat's rib)
  lattice  {"part": "lattice", "c": [...], "s": [w, h], "facing": "z" | "x" | "y", "spacing": 0.2, "slat": 0.03,
           "diamond": false, "way": "boxes" | "card" | "decal", "backing": "#hex"}: a trellis panel or a net

and may name its own "species" (cottage/wood.json: pine, oak, walnut, weathered, painted; or iron, hemp, canvas, which
are not wood) and "finish" (raw, or a paint of the species: navy, oxblood, cream). The recipe's own species is the
default. The page builds all of it into one batch (gallery/cottage-wood.js); a level copies the recipes it uses.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "cottage", "joinery.json")


def B(c, s, **kw):
    return {"part": "board", "c": [round(v, 4) for v in c], "s": [round(v, 4) for v in s], **kw}


def T(c, length, profile, **kw):
    return {"part": "turned", "c": [round(v, 4) for v in c], "length": length, "profile": profile, **kw}


def legs(w, d, h, t, inset=0.0, **kw):
    """Four square legs under a top of w x d, h tall, t thick."""
    return [B([sx * (w / 2 - inset - t / 2), h / 2, sz * (d / 2 - inset - t / 2)], [t, h, t], grain="y", **kw) for sx in (-1, 1) for sz in (-1, 1)]


def planks(x0, x1, y, z0, z1, n, thick, along="x", **kw):
    """A top or a floor of n boards side by side, running along x (or z)."""
    out = []
    for k in range(n):
        if along == "x":
            a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            out.append(B([(x0 + x1) / 2, y, (a + b) / 2], [x1 - x0, thick, (b - a) - 0.004], grain="x", **kw))
        else:
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            out.append(B([(a + b) / 2, y, (z0 + z1) / 2], [(b - a) - 0.004, thick, z1 - z0], grain="z", **kw))
    return out


# Small turned parts are faceted lightly (6 sides, 5 or 6 rings): the efficiency run showed 8 sides and 9 rings cost 10 triangles a pixel at Plan
SPINDLE = [[0.035, 0], [0.045, 0.3], [0.028, 0.5], [0.042, 0.72], [0.03, 0.9], [0.035, 1]]
TURNED_LEG = [[0.03, 0], [0.045, 0.25], [0.03, 0.5], [0.05, 0.78], [0.05, 1]]
BARREL = [[0.24, 0], [0.275, 0.18], [0.295, 0.5], [0.275, 0.82], [0.24, 1]]

R = {}

# ---------- simple builds: never TRELLIS ----------
R["plank"] = {"name": "A plank", "species": "pine", "w": 2.4, "d": 0.2, "h": 0.03, "parts": [B([0, 0.015, 0], [2.4, 0.03, 0.2])]}
R["post"] = {"name": "A post", "species": "oak", "w": 0.1, "d": 0.1, "h": 1.8, "parts": [B([0, 0.9, 0], [0.1, 1.8, 0.1])]}

R["workbench"] = {"name": "Workbench", "species": "oak", "w": 1.8, "d": 0.7, "h": 0.9, "parts":
    planks(-0.9, 0.9, 0.86, -0.35, 0.35, 3, 0.08)
    + legs(1.7, 0.6, 0.82, 0.09)
    + [B([0, 0.18, sz * 0.255], [1.52, 0.08, 0.05]) for sz in (-1, 1)]
    + [B([sx * 0.765, 0.18, 0], [0.05, 0.08, 0.42], grain="z") for sx in (-1, 1)]
    + planks(-0.76, 0.76, 0.24, -0.23, 0.23, 2, 0.03, species="pine")
    + [B([-0.62, 0.84, 0.39], [0.26, 0.12, 0.06], species="walnut"), B([-0.62, 0.84, 0.44], [0.1, 0.05, 0.08], species="iron"),
       B([0.55, 0.92, -0.2], [0.12, 0.04, 0.06], species="iron")]}   # the vise's jaw and screw, a bench dog

R["sawhorse"] = {"name": "Sawhorse", "species": "pine", "w": 0.9, "d": 0.5, "h": 0.62, "parts":
    [B([0, 0.57, 0], [0.9, 0.1, 0.1])]
    + [B([sx * 0.36, 0.28, sz * 0.12], [0.06, 0.6, 0.045], r=[sz * -14, 0, 0], grain="y") for sx in (-1, 1) for sz in (-1, 1)]
    + [B([sx * 0.36, 0.3, 0], [0.04, 0.06, 0.3], grain="z") for sx in (-1, 1)]}

R["bench"] = {"name": "Bench", "species": "oak", "w": 1.4, "d": 0.35, "h": 0.45, "parts":
    planks(-0.7, 0.7, 0.43, -0.175, 0.175, 2, 0.04) + [B([sx * 0.55, 0.205, 0], [0.05, 0.41, 0.3]) for sx in (-1, 1)] + [B([0, 0.16, 0], [1.05, 0.06, 0.03])]}

R["shelf"] = {"name": "Wall shelf", "species": "pine", "w": 1.2, "d": 0.25, "h": 0.3, "parts":
    [B([0, 0.28, 0], [1.2, 0.03, 0.25])] + [B([sx * 0.5, 0.14, -0.08], [0.03, 0.26, 0.09], r=[0, 0, 0]) for sx in (-1, 1)]}

R["box"] = {"name": "Salvage crate", "species": "weathered", "w": 0.6, "d": 0.45, "h": 0.45, "parts":
    [B([0, 0.045 + 0.1 * k, sz * 0.21], [0.6, 0.08, 0.025]) for k in range(4) for sz in (-1, 1)]
    + [B([sx * 0.288, 0.225, 0], [0.025, 0.45, 0.395], grain="y") for sx in (-1, 1)]
    + [B([0, 0.012, 0], [0.55, 0.024, 0.4], grain="x")]}

R["chair"] = {"name": "Slat-back chair", "species": "oak", "w": 0.45, "d": 0.45, "h": 0.95, "parts":
    planks(-0.225, 0.225, 0.44, -0.225, 0.225, 3, 0.03, along="z")
    + [B([sx * 0.19, 0.215, 0.19], [0.04, 0.43, 0.04], grain="y") for sx in (-1, 1)]
    + [B([sx * 0.19, 0.47, -0.19], [0.045, 0.94, 0.045], grain="y") for sx in (-1, 1)]
    + [B([0, 0.62 + 0.11 * k, -0.19], [0.34, 0.06, 0.02]) for k in range(3)]}

R["lumber-rack"] = {"name": "Lumber rack, by species", "species": "oak", "w": 2.6, "d": 0.5, "h": 2.0, "parts":
    [B([x, 1.0, -0.2], [0.08, 2.0, 0.08], grain="y") for x in (-1.2, 0, 1.2)]
    + [B([x, y, 0.0], [0.06, 0.05, 0.42], grain="z") for x in (-1.2, 0, 1.2) for y in (0.35, 0.75, 1.15, 1.55, 1.92)]
    + [B([0, y + 0.04 + 0.032 * j, -0.12 + 0.14 * k], [2.5, 0.03, 0.12 - 0.01 * k], species=sp, **({"finish": f} if f else {}))
       for (y, sp, f) in [(0.35, "pine", None), (0.75, "oak", None), (1.15, "walnut", None), (1.55, "weathered", None), (1.92, "painted", "navy")]
       for k in range(2) for j in range(2 if sp != "walnut" else 1)]}

R["tool-wall"] = {"name": "Tool wall", "species": "pine", "w": 1.6, "d": 0.12, "h": 2.05, "parts":
    [B([0, 1.05 + 0.2 * k + 0.1, -0.045], [1.6, 0.19, 0.03], grain="x") for k in range(5)]
    + [B([-0.55, 1.6, -0.02], [0.45, 0.14, 0.01], species="iron"), B([-0.3, 1.6, -0.015], [0.11, 0.1, 0.03], species="walnut")]   # a saw
    + [B([-0.05, 1.45, -0.02], [0.03, 0.32, 0.03], species="walnut", grain="y"), B([-0.05, 1.6, -0.02], [0.1, 0.045, 0.045], species="iron")]   # a hammer
    + [B([0.2, 1.62, -0.02], [0.03, 0.3, 0.01], species="iron", grain="y"), B([0.27, 1.48, -0.02], [0.17, 0.03, 0.01], species="iron")]   # a square
    + [B([0.45 + 0.08 * k, 1.38, -0.02], [0.025, 0.22 - 0.03 * k, 0.025], species="walnut" if k % 2 else "oak", grain="y") for k in range(4)]   # chisels
    + [B([0.0, 1.85, -0.015], [1.3, 0.02, 0.04], species="oak")]
    + [T([-0.55, 1.88, 0.02], 0.18, [[0.05, 0], [0.05, 1]], axis="x", species="hemp", sides=6)]}   # a hank of line on a peg

R["lathe"] = {"name": "Treadle lathe", "species": "oak", "w": 1.7, "d": 0.5, "h": 1.15, "parts":
    legs(1.5, 0.4, 0.82, 0.08)
    + [B([0, 0.86, sz * 0.07], [1.6, 0.1, 0.07]) for sz in (-1, 1)]
    + [B([-0.6, 1.0, 0], [0.22, 0.24, 0.24], species="iron"), B([0.55, 0.97, 0], [0.14, 0.18, 0.18], species="iron"), B([0.05, 0.95, 0.12], [0.06, 0.16, 0.06], species="iron")]
    + [T([-0.03, 1.02, 0], 0.98, SPINDLE, axis="x", species="walnut", sides=6, caps=False)]
    + [B([0, 0.08, 0.1], [0.9, 0.04, 0.22], species="pine")]}   # the treadle

R["boat-on-stocks"] = {"name": "Half-built boat on stocks", "species": "oak", "w": 4.6, "d": 1.8, "h": 1.5, "parts":
    [B([0, 0.5, 0], [4.2, 0.14, 0.12], species="walnut")]                                   # the keel
    + [{"part": "bent", "c": [2.0, 1.3, 0], "radius": 0.8, "from": 270, "to": 360, "s": [0.12, 0.12], "segments": 4, "species": "walnut"},   # the stem, curving up at the bow
       B([-2.08, 0.95, 0], [0.12, 0.9, 0.12], species="walnut", grain="y"),                   # the sternpost
       B([-2.12, 1.05, 0], [0.04, 0.55, 0.9], species="painted", finish="navy", grain="z")]   # the transom, in his navy
    + [{"part": "bent", "c": [x, 0.57 + r, 0], "radius": r, "from": 200, "to": 340, "s": [0.07, 0.06], "segments": 5, "plane": "z"}
       for x, r in [(-1.6, 0.6), (-1.05, 0.78), (-0.5, 0.86), (0.05, 0.88), (0.6, 0.84), (1.15, 0.72), (1.6, 0.5)]]   # the ribs
    + [B([-0.25, 0.62 + 0.11 * k, sz * (0.25 + 0.22 * k)], [3.0 - 0.5 * k, 0.03, 0.16], r=[sz * (12 + 18 * k), 0, 0], species="pine")
       for k in range(2) for sz in (-1, 1)]                                                       # the first strakes, planked up from the keel
    + [B([x, 0.22, 0], [0.18, 0.44, 0.9], species="weathered", grain="z") for x in (-1.2, 1.1)]   # the stocks
    + [B([x, 0.22, sz * 0.6], [0.06, 0.5, 0.06], species="weathered", r=[sz * 25, 0, 0], grain="y") for x in (-1.2, 1.1) for sz in (-1, 1)]}   # shores

R["ship-model"] = {"name": "Ship model on a stand", "species": "walnut", "w": 0.7, "d": 0.2, "h": 0.7, "parts":
    [B([0, 0.02, 0], [0.4, 0.04, 0.14], species="oak")]
    + [B([sx * 0.12, 0.08, 0], [0.03, 0.08, 0.03], grain="y", species="oak") for sx in (-1, 1)]
    + [T([0, 0.17, 0], 0.62, [[0.0, 0], [0.05, 0.12], [0.075, 0.4], [0.075, 0.7], [0.06, 0.92], [0.04, 1]], axis="x", sides=6, finish="navy", species="painted")]
    + [B([x, 0.42, 0], [0.012, 0.42, 0.012], grain="y") for x in (-0.12, 0.08)]
    + [B([x, 0.45, 0], [0.16, 0.18, 0.006], species="canvas") for x in (-0.12, 0.08)]}

R["barrel"] = {"name": "Barrel", "species": "oak", "w": 0.6, "d": 0.6, "h": 0.9, "parts":
    [T([0, 0.45, 0], 0.9, BARREL, sides=10)]
    + [T([0, y, 0], 0.05, [[r, 0], [r, 1]], sides=10, caps=False, species="iron") for y, r in [(0.12, 0.27), (0.32, 0.297), (0.58, 0.297), (0.78, 0.27)]]}

R["capstan"] = {"name": "Capstan (turned)", "species": "oak", "w": 1.6, "d": 1.6, "h": 1.05, "parts":
    [T([0, 0.5, 0], 1.0, [[0.24, 0], [0.2, 0.25], [0.18, 0.6], [0.22, 0.74], [0.3, 0.8], [0.3, 1.0]], sides=10)]
    + [B([0, 0.92, 0], [1.5, 0.05, 0.05], r=[0, a, 0], species="walnut") for a in (0, 45, 90, 135)]
    + [T([0, 0.03, 0], 0.06, [[0.36, 0], [0.36, 1]], sides=10, species="iron")]}

R["spindle"] = {"name": "Turned spindle", "species": "walnut", "w": 0.12, "d": 0.12, "h": 0.9, "parts": [T([0, 0.45, 0], 0.9, SPINDLE, sides=6)]}

R["turned-table"] = {"name": "Table on turned legs", "species": "walnut", "w": 1.2, "d": 0.7, "h": 0.75, "parts":
    planks(-0.6, 0.6, 0.73, -0.35, 0.35, 3, 0.04)
    + [T([sx * 0.5, 0.355, sz * 0.27], 0.71, TURNED_LEG, sides=6, caps=False) for sx in (-1, 1) for sz in (-1, 1)]
    + [B([0, 0.66, sz * 0.27], [0.94, 0.08, 0.025]) for sz in (-1, 1)]}

R["table-top-only"] = {"name": "Table top and aprons (for TRELLIS legs)", "species": "walnut", "w": 1.2, "d": 0.7, "h": 0.75, "parts":
    planks(-0.6, 0.6, 0.73, -0.35, 0.35, 3, 0.04) + [B([0, 0.66, sz * 0.27], [0.94, 0.08, 0.025]) for sz in (-1, 1)] + [B([sx * 0.5, 0.66, 0], [0.025, 0.08, 0.5], grain="z") for sx in (-1, 1)]}

R["rope-coil"] = {"name": "Coil of rope", "species": "hemp", "w": 0.6, "d": 0.6, "h": 0.16, "parts":
    [T([0, 0.08, 0], 0.16, [[0.12, 0], [0.28, 0.0], [0.3, 0.5], [0.28, 1.0], [0.12, 1.0], [0.1, 0.5], [0.12, 0]], sides=10, caps=False)]}

R["rope-coil-tall"] = {"name": "Coil of rope (flaked high)", "species": "hemp", "w": 0.5, "d": 0.5, "h": 0.34, "parts":
    [T([0, 0.08, 0], 0.16, [[0.1, 0], [0.24, 0.0], [0.25, 0.5], [0.24, 1.0], [0.1, 1.0], [0.08, 0.5], [0.1, 0]], sides=10, caps=False),
     T([0, 0.25, 0], 0.16, [[0.08, 0], [0.21, 0.0], [0.22, 0.5], [0.21, 1.0], [0.08, 1.0], [0.06, 0.5], [0.08, 0]], sides=10, caps=False)]}


# ---------- lattices: three ways ----------
def arbor(way):
    """An arbor: four posts, an arch of bent boards each side, slats across the top, lattice down the two sides."""
    parts = [B([sx * 0.75, 1.15, sz * 0.45], [0.1, 2.3, 0.1], grain="y") for sx in (-1, 1) for sz in (-1, 1)]
    parts += [{"part": "bent", "c": [0, 2.2, sz * 0.45], "radius": 0.8, "from": 0, "to": 180, "s": [0.08, 0.08], "segments": 8} for sz in (-1, 1)]
    for k in range(7):   # slats across the top, following the arch
        a = math.radians(15 + 150 * k / 6)
        parts.append(B([math.cos(a) * 0.84, 2.2 + math.sin(a) * 0.84, 0], [0.05, 0.04, 1.1], grain="z"))
    for sx in (-1, 1):   # the sides
        parts.append({"part": "lattice", "c": [sx * 0.75, 1.1, 0], "s": [0.8, 1.6], "facing": "x", "spacing": 0.2, "slat": 0.03, "diamond": True, "way": way,
                      "backing": "#4c7238"})
    return {"name": "Arbor, lattice as " + way, "species": "weathered", "w": 1.75, "d": 1.15, "h": 3.05, "parts": parts}


def trellis(way):
    return {"name": "Trellis panel, as " + way, "species": "pine", "w": 1.3, "d": 0.1, "h": 2.0, "parts":
            [B([sx * 0.62, 1.0, 0], [0.06, 2.0, 0.06], grain="y") for sx in (-1, 1)] + [B([0, y, 0], [1.3, 0.06, 0.06]) for y in (0.25, 1.95)]
            + [{"part": "lattice", "c": [0, 1.1, 0], "s": [1.18, 1.64], "spacing": 0.16, "slat": 0.025, "way": way, "backing": "#4c7238"}]}


def net(way):
    return {"name": "Rope net, as " + way, "species": "weathered", "w": 2.2, "d": 0.12, "h": 2.2, "parts":
            [B([sx * 1.05, 1.1, 0], [0.1, 2.2, 0.1], grain="y") for sx in (-1, 1)]
            + [{"part": "lattice", "c": [0, 1.15, 0], "s": [2.0, 1.6], "spacing": 0.22, "slat": 0.02, "diamond": True, "way": way, "species": "hemp"}]}


for way in ("boxes", "card", "decal"):
    R["arbor-" + way] = arbor(way)
    R["trellis-" + way] = trellis(way)
    R["net-" + way] = net(way)


# ---------- round two: the halls (carpentry/STUDIO.md) ----------
# The carving shed: recipe furniture that takes a TRELLIS ornament (cut from the carved chair and the scrolled arbor)
R["chair-seat"] = {"name": "Chair, seat and legs (for a carved back)", "species": "walnut", "w": 0.45, "d": 0.45, "h": 0.46, "parts":
    planks(-0.225, 0.225, 0.44, -0.225, 0.225, 3, 0.03, along="z") + [B([sx * 0.19, 0.215, sz * 0.19], [0.04, 0.43, 0.04], grain="y") for sx in (-1, 1) for sz in (-1, 1)]}
R["arbor-posts"] = {"name": "Arbor posts and lattice (for a carved top)", "species": "weathered", "w": 1.75, "d": 1.15, "h": 2.3, "parts":
    [B([sx * 0.75, 1.15, sz * 0.45], [0.1, 2.3, 0.1], grain="y") for sx in (-1, 1) for sz in (-1, 1)]
    + [B([0, 2.25, sz * 0.45], [1.6, 0.1, 0.1], grain="x") for sz in (-1, 1)]
    + [{"part": "lattice", "c": [sx * 0.75, 1.1, 0], "s": [0.8, 1.6], "facing": "x", "spacing": 0.2, "slat": 0.03, "diamond": True, "way": "card"} for sx in (-1, 1)]}
# The mould loft: a hand-written turned leg, against TRELLIS's cabriole and the one lofted from it
R["turned-leg"] = {"name": "Turned leg (hand recipe)", "species": "walnut", "w": 0.1, "d": 0.1, "h": 0.71, "parts": [T([0, 0.355, 0], 0.71, TURNED_LEG, sides=6)]}
# The mould loft: recipes lofted from TRELLIS's shapes (carpentry/loft.py writes carpentry/lofted.json)
LOFTED = os.path.join(HERE, "lofted.json")
if os.path.exists(LOFTED):
    for name, got in json.load(open(LOFTED))["pieces"].items():
        R[name] = got["recipe"]


def far(recipe, name):
    """A piece's far version, for Board and Plan (the joinery hall): every turned part a plain post as wide as its widest
    ring, every bent board in two straight pieces, every lattice of boxes a card. Boards stay boards."""
    parts = []
    for p in recipe["parts"]:
        kind = p["part"]
        if kind == "turned":
            r = max(ring[0] for ring in p["profile"])
            size = {"y": [2 * r, p["length"], 2 * r], "x": [p["length"], 2 * r, 2 * r], "z": [2 * r, 2 * r, p["length"]]}[p.get("axis", "y")]
            parts.append({**{k: v for k, v in p.items() if k not in ("profile", "length", "sides", "caps", "axis")}, "part": "board", "s": [round(v, 4) for v in size], "grain": p.get("axis", "y")})
        elif kind == "bent":
            parts.append({**p, "segments": 2})
        elif kind == "lattice" and p.get("way") == "boxes":
            parts.append({**p, "way": "card"})
        else:
            parts.append(p)
    return {**recipe, "name": recipe["name"] + " (far: posts for turnings, cards for lattices)", "parts": parts, "far_of": name}


for name in ("turned-table", "barrel", "spindle", "trellis-boxes"):
    R[name + "-far"] = far(R[name], name)

# ---------- round three: the boat (carpentry/boat.py), and far versions that keep their outline ----------
import boat  # noqa: E402
R.update(boat.recipes())
for name in ("barrel", "turned-table", "loft-capstan", "loft-barrel"):
    if name in R:
        R[name + "-far2"] = boat.keep_outline(R[name], name)

# ---------- round four: the boardwalk street and the troll's tea shop (carpentry/street.py) ----------
import street  # noqa: E402
R.update(street.recipes())


def triangles(recipe):
    """What a recipe costs: 12 a board, the turned and bent parts by their facets, 2 a card."""
    n = 0
    for p in recipe["parts"]:
        kind = p["part"]
        if kind == "board":
            n += 12
        elif kind == "turned":
            sides, rings = p.get("sides", 8), len(p["profile"])
            n += sides * (rings - 1) * 2 + (0 if p.get("caps") is False else 2 * sides)
        elif kind == "bent":
            n += p.get("segments", 6) * 8 + 4
        elif kind == "strip":
            n += (len(p["rows"]) - 1) * (len(p["rows"][0]) - 1) * 2
        elif kind == "sweep":
            n += (len(p["path"]) - 1) * 8 + 4
        elif kind == "picture":
            n += 2   # (one quad: a painted card, carpentry/paint.py)
        elif kind == "line":
            n += 0   # (a line has no triangles: it is drawn as line segments)
        elif kind == "lattice" and p.get("corners"):
            n += 2
        elif kind == "lattice":
            w, h = p["s"]
            sp = p.get("spacing", 0.2)
            way = p.get("way", "card")
            if way == "card":
                n += 2
            elif way == "decal":
                n += 4
            else:
                n += 12 * (int(w / sp) + int(h / sp)) * (2 if p.get("diamond") else 1)
    return n


if __name__ == "__main__":
    for k, r in R.items():
        r["triangles"] = triangles(r)
    doc = {"about": __doc__.split("\n\n", 1)[1].strip(), "recipes": R}
    with open(OUT, "w") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("JOINERY written", os.path.relpath(OUT, REPO), len(R), "recipes:", ", ".join("%s %d" % (k, r["triangles"]) for k, r in R.items()))
