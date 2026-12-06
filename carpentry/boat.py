"""The pirate's boat: a small gaff-less sloop, 8 m on deck, half-built on the slipway, as joinery recipes. Free.

    (imported by carpentry/joinery.py; `python3 carpentry/boat.py` prints what each part costs)

Round three of the carpentry studio (carpentry/STUDIO.md). One end finished and painted (his navy topsides, an oxblood
bottom, a cream sheer strake, a deck, the mast stepped), the other open framing (ribs, the keel, the garboards, the
transom), so every technique shows on one object. The hull is a lines plan in code: a half-breadth and a depth at each
station, and a section shape between keel and sheer. From it:

  strakes   the planking: each strake a `strip` through its two edges at every station (bent planks, no bending
            needed: the strip follows the lines), painted forward of the half-way station, raw aft of it
  frames    the ribs aft, each a `sweep` (a board following the section from sheer to keel to sheer); the inwales; the
            deck beams across the open half
  keel      a `sweep` along the keel's rocker and up the stem
  deck      `strip` planks between the sheer lines forward, a hatch, a toerail
  mast      the mast, the boom and the bowsprit, `turned`
  shrouds   each side's shroud web (two shrouds and their ratlines) one lattice card: 2 triangles, the ratlines never
            under a pixel, dithered (held by the piece) where they would be
  stays     the forestay, the backstay, the halyards and the topping lift, as lines (one screen pixel at every zoom)

`--from-mesh NAME` (carpentry/loft.py's section reader, gallery/cottage-loft.js `sectionsOf`) takes the stations'
half-breadths from a TRELLIS hull instead of the code (the optional paid job; see STUDIO.md).
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LINES_FROM_MESH = os.path.join(HERE, "boat-lines.json")   # written by loft.py --hull, when a TRELLIS hull exists

_mesh_lines = json.load(open(LINES_FROM_MESH)) if os.path.exists(LINES_FROM_MESH) else None
L_STERN, L_BOW = -3.6, 4.0      # the transom and the stem head, along x (the boat's own metres; bow to the east)
KEEL_Y = 0.55                   # the keel's foot above the slipway, on its cradle
BEAM = 2.6
HALF_BUILT_AT = 0.2             # forward of this the hull is planked, painted and decked; aft of it, open framing
STATIONS = [L_STERN + k * 0.475 for k in range(17)]   # every 0.475 m, -3.6 to 4.0 (one at 0.2: the half-built line)
GIRTH = [0, 0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.88, 1.0]   # strake edges, keel (0) to sheer (1)


def r4(v):
    return round(v, 4)


def keel_y(x):
    """The keel's rocker: flat amidships, sweeping up to the stem's foot forward."""
    return KEEL_Y + max(0.0, x - 2.0) ** 2 * 0.3


def sheer_y(x):
    """The sheer: low amidships, higher at the bow, a little at the stern."""
    return KEEL_Y + 1.35 + 0.28 * (max(0.0, x) / L_BOW) ** 2 + 0.1 * (max(0.0, -x) / -L_STERN) ** 2


def half_breadth(x):
    """The hull's half-breadth at the sheer: fine at the bow, a broad transom aft (or a TRELLIS hull's, measured)."""
    if _mesh_lines:   # stations measured off a TRELLIS hull (loft.py --hull): interpolated
        st = _mesh_lines["stations"]
        for (x0, b0), (x1, b1) in zip(st, st[1:]):
            if x0 <= x <= x1:
                return b0 + (b1 - b0) * (x - x0) / max(1e-6, x1 - x0)
        return st[0][1] if x < st[0][0] else st[-1][1]
    if x >= -0.4:
        return BEAM / 2 * max(0.0, 1 - ((x + 0.4) / (L_BOW + 0.4)) ** 2) ** 0.75
    return BEAM / 2 * (1 - 0.25 * ((x + 0.4) / (L_STERN + 0.4)) ** 2)


def section(x, s, side=1, inset=0.0):
    """A point of the section at station x, girth s (0 at the keel, 1 at the sheer), on one side; `inset` moves it in."""
    k, d, hb = keel_y(x), sheer_y(x) - keel_y(x), half_breadth(x)
    t = s * math.pi / 2
    z = hb * math.sin(t) ** 0.9 - inset * math.sin(t)
    y = k + d * (1 - math.cos(t)) ** 0.85 + inset * math.cos(t)
    return [r4(x), r4(y), r4(side * z)]


def strake_rows(s0, s1, xs, side):
    return [[section(x, s0, side) for x in xs], [section(x, s1, side) for x in xs]]


def hull():
    parts = []
    fore = [x for x in STATIONS if x >= HALF_BUILT_AT - 1e-6]
    aft = [x for x in STATIONS if x <= HALF_BUILT_AT + 1e-6]
    for side in (1, -1):
        for k in range(len(GIRTH) - 1):
            s0, s1 = GIRTH[k], GIRTH[k + 1]
            paint = "oxblood" if s1 <= 0.38 else ("cream" if s0 >= 0.88 else "navy")
            parts.append({"part": "strip", "rows": strake_rows(s0, s1, fore, side), "species": "painted", "finish": paint, "inside": [1.0, KEEL_Y + 1.0, 0]})
            if s1 <= 0.38:   # aft: only the garboards and the next strake are on, raw oak
                parts.append({"part": "strip", "rows": strake_rows(s0, s1, aft, side), "species": "oak", "inside": [-1.5, KEEL_Y + 1.0, 0]})
    # the keel and stem: one board along the rocker and up the stem to the stem head
    path = [[r4(x), r4(keel_y(x) - 0.06), 0] for x in STATIONS[:-1]] + [[r4(L_BOW - 0.05), r4((keel_y(L_BOW) + sheer_y(L_BOW)) / 2), 0], [r4(L_BOW + 0.05), r4(sheer_y(L_BOW) + 0.1), 0]]
    parts.append({"part": "sweep", "path": path, "s": [0.14, 0.12], "side": [0, 0, 1], "species": "walnut"})
    # the transom: a strip across the stern from one side's section to the other's
    sx = L_STERN
    parts.append({"part": "strip", "rows": [[section(sx, s, 1) for s in GIRTH], [section(sx, s, -1) for s in GIRTH]], "species": "oak", "inside": [0, KEEL_Y + 1, 0]})
    return {"name": "The boat: hull (strakes, keel and stem, transom)", "species": "oak", "w": 8.2, "d": BEAM, "h": 2.3, "parts": parts}


def frames(far=False):
    """The open half's framing. Far (Board and Plan): every rib, but three points a side: the same ribbed outline."""
    parts = []
    ribs = [x for x in STATIONS if L_STERN + 0.3 < x <= HALF_BUILT_AT + 1e-6]
    girth = [1.0, 0.75, 0.5, 0.25, 0.0]
    if far:
        girth = [1.0, 0.5, 0.0]   # every rib (halving them changed the see-through outline by 67%: a pop), three points a side
    for x in ribs:   # each rib from sheer to keel to sheer, a little inside the planking
        path = [section(x, s, 1, 0.04) for s in girth] + [section(x, s, -1, 0.04) for s in reversed(girth[:-1])]
        parts.append({"part": "sweep", "path": path, "s": [0.06, 0.05], "side": [1, 0, 0]})
    for side in (1, -1):   # the inwales: along the sheer of the open half, holding the ribs' heads
        parts.append({"part": "sweep", "path": [section(x, 1.0, side, 0.05) for x in STATIONS if x <= HALF_BUILT_AT + 0.5], "s": [0.06, 0.05], "side": [0, 1, 0]})
    for x in ribs[1::2]:   # deck beams across the open half
        a, b = section(x, 1.0, 1, 0.08), section(x, 1.0, -1, 0.08)
        parts.append({"part": "board", "c": [x, r4(a[1] - 0.03), 0], "s": [0.07, 0.06, r4(abs(a[2] - b[2]))], "grain": "z"})
    return {"name": "The boat: frames (ribs, inwales, deck beams)" + (" (far: three points a side)" if far else ""), "species": "oak", "w": 8.2, "d": BEAM, "h": 2.3, "parts": parts}


def deck():
    xs = [x for x in STATIONS if x >= HALF_BUILT_AT - 1e-6]
    parts = []
    lanes = [-1, -0.6, -0.2, 0.2, 0.6, 1]
    for k in range(len(lanes) - 1):   # deck planks: lanes between the sheer lines, a little camber
        row = lambda f: [[r4(x), r4(sheer_y(x) + 0.05 * (1 - f * f) - 0.02), r4(f * (half_breadth(x) - 0.03))] for x in xs]
        parts.append({"part": "strip", "rows": [row(lanes[k]), row(lanes[k + 1])], "species": "pine", "inside": [1.0, 0.0, 0]})
    hx = 0.75   # the hatch and its cream lid
    parts.append({"part": "board", "c": [hx, r4(sheer_y(hx) + 0.12), 0], "s": [0.8, 0.22, 0.7], "grain": "x"})
    parts.append({"part": "board", "c": [hx, r4(sheer_y(hx) + 0.25), 0], "s": [0.84, 0.05, 0.74], "species": "painted", "finish": "cream", "grain": "x"})
    for side in (1, -1):   # the toerail
        parts.append({"part": "sweep", "path": [[r4(p[0]), r4(p[1] + 0.03), r4(p[2])] for p in (section(x, 1.0, side, 0.02) for x in xs)], "s": [0.05, 0.06], "side": [0, 1, 0], "species": "walnut"})
    return {"name": "The boat: deck (planks, hatch, toerail)", "species": "pine", "w": 8.2, "d": BEAM, "h": 2.3, "parts": parts}


MAST_X = 1.4
DECK_AT_MAST = None


def mast_geometry():
    deck_y = sheer_y(MAST_X) + 0.04
    top = deck_y + 8.0
    return deck_y, top


def mast(sides=8):
    deck_y, top = mast_geometry()
    boom_y = deck_y + 1.0
    return {"name": "The boat: mast, boom and bowsprit", "species": "pine", "w": 10.0, "d": 0.3, "h": top, "parts": [
        {"part": "turned", "c": [MAST_X, r4((deck_y + top) / 2), 0], "length": r4(top - deck_y), "profile": [[0.09, 0], [0.085, 0.5], [0.06, 1]], "sides": sides},
        {"part": "turned", "c": [r4(MAST_X - 1.8), r4(boom_y), 0], "length": 3.6, "axis": "x", "profile": [[0.05, 0], [0.065, 0.6], [0.06, 1]], "sides": sides},
        {"part": "turned", "c": [r4(L_BOW + 0.75), r4(sheer_y(L_BOW) + 0.12), 0], "length": 1.6, "axis": "x", "profile": [[0.075, 0], [0.05, 1]], "sides": sides, "r": [0, 0, 8]},
        {"part": "turned", "c": [MAST_X, r4(top + 0.05), 0], "length": 0.1, "profile": [[0.09, 0], [0.09, 1]], "sides": sides, "species": "painted", "finish": "oxblood"}]}   # the masthead cap


def rig_points():
    deck_y, top = mast_geometry()
    mh = top - 0.4   # where the shrouds and stays meet the mast
    chains = [(MAST_X - 0.55, 1.0), (MAST_X + 0.25, 1.0)]   # the two chainplates each side, at the sheer
    return deck_y, top, mh, chains


def shrouds():
    deck_y, top, mh, chains = rig_points()
    parts = []
    for side in (1, -1):
        a, b = section(chains[0][0], 1.0, side), section(chains[1][0], 1.0, side)
        w = r4(math.dist(a, b))
        apex = [[r4(MAST_X - 0.06), r4(mh), r4(side * 0.08)], [r4(MAST_X + 0.06), r4(mh), r4(side * 0.08)]]
        parts.append({"part": "lattice", "c": [MAST_X, r4((a[1] + mh) / 2), 0], "s": [w, r4(mh - a[1])], "spacing": w, "spacing2": 0.38, "slat": 0.025, "way": "card",
                      "corners": [a, b, apex[1], apex[0]], "species": "hemp"})
    return {"name": "The boat: shrouds and ratlines (a card a side)", "species": "hemp", "w": 3.0, "d": BEAM, "h": mh, "parts": parts}


def stays():
    deck_y, top, mh, chains = rig_points()
    bowsprit_end = [r4(L_BOW + 1.5), r4(sheer_y(L_BOW) + 0.23), 0]
    stern_top = section(L_STERN, 1.0, 1)
    boom_end = [r4(MAST_X - 3.6), r4(deck_y + 1.0), 0]
    lines = [
        [[MAST_X, r4(mh), 0], bowsprit_end],                                   # forestay
        [[MAST_X, r4(mh + 0.2), 0], [r4(L_STERN + 0.05), r4(stern_top[1]), 0]],   # backstay
        [[MAST_X, r4(top - 0.1), 0], boom_end],                                # topping lift
        [[r4(MAST_X + 0.11), r4(top - 0.1), 0], [r4(MAST_X + 0.11), r4(deck_y + 0.6), 0]],   # the halyards, down the mast
        [[r4(MAST_X - 0.11), r4(top - 0.1), 0], [r4(MAST_X - 0.11), r4(deck_y + 0.6), 0]],
        [[r4(L_BOW + 0.2), r4(sheer_y(L_BOW)), 0], [r4(L_BOW + 1.45), r4(sheer_y(L_BOW) + 0.2), 0]],   # the bobstay's foot to the bowsprit (a line under it)
    ]
    return {"name": "The boat: stays and halyards (lines)", "species": "hemp", "w": 10.0, "d": 0.3, "h": top, "parts": [{"part": "line", "path": p} for p in lines]}


def cradle():
    parts = []
    for x in (-2.6, 0.0, 2.2):
        k = keel_y(x)
        parts.append({"part": "board", "c": [x, r4((k - 0.08) / 2), 0], "s": [0.3, r4(k - 0.08), 0.9], "grain": "y", "species": "weathered"})
        for side in (1, -1):   # a shore each side, from the ground to the bilge
            p = section(x, 0.45, side, -0.02)
            parts.append({"part": "sweep", "path": [[x, 0.0, r4(side * (abs(p[2]) + 0.7))], [x, r4(p[1]), r4(p[2])]], "s": [0.08, 0.08], "side": [1, 0, 0], "species": "weathered"})
    return {"name": "The boat: cradle and shores", "species": "weathered", "w": 6.0, "d": 4.0, "h": 1.2, "parts": parts}


def staging():
    parts = []
    for side in (1, -1):
        z = side * (BEAM / 2 + 0.65)
        for x in (-3.0, -0.6, 1.8, 3.9):
            parts.append({"part": "board", "c": [x, 0.75, z], "s": [0.08, 1.5, 0.08], "grain": "y"})
        for zz in (z - 0.15 * side, z + 0.15 * side):
            parts.append({"part": "board", "c": [0.45, 1.13, r4(zz)], "s": [7.2, 0.04, 0.24], "grain": "x"})
        parts.append({"part": "board", "c": [0.45, 0.6, z], "s": [7.0, 0.08, 0.05], "grain": "x", "r": [side * 12, 0, 0]})   # a brace
    return {"name": "The staging along the hull", "species": "pine", "w": 8.0, "d": BEAM + 1.8, "h": 1.5, "parts": parts}


def steam_box():
    return {"name": "Steam box (for bending planks)", "species": "weathered", "w": 3.2, "d": 0.8, "h": 1.3, "parts": [
        {"part": "board", "c": [0, 0.95, 0], "s": [2.6, 0.45, 0.45], "grain": "x"},
        {"part": "board", "c": [1.33, 0.95, 0], "s": [0.06, 0.5, 0.5], "species": "oak", "grain": "y"},
        {"part": "board", "c": [0.4, 1.0, 0], "s": [3.2, 0.03, 0.18], "species": "oak", "grain": "x"},   # a plank in it, sticking out
        {"part": "board", "c": [-0.9, 0.36, 0], "s": [0.08, 0.72, 0.5], "grain": "y"}, {"part": "board", "c": [0.9, 0.36, 0], "s": [0.08, 0.72, 0.5], "grain": "y"},
        {"part": "turned", "c": [-1.6, 0.35, 0.0], "length": 0.7, "profile": [[0.22, 0], [0.24, 0.5], [0.2, 1]], "sides": 8, "species": "iron"},   # the boiler
        {"part": "turned", "c": [-1.5, 0.85, 0], "length": 0.5, "profile": [[0.03, 0], [0.03, 1]], "sides": 6, "species": "iron", "r": [0, 0, -40]},   # its pipe
        {"part": "board", "c": [-1.6, 0.05, 0], "s": [0.6, 0.1, 0.6], "species": "weathered", "grain": "x"}]}


def lumber_stack():
    parts = [{"part": "board", "c": [x, 0.06, 0], "s": [0.1, 0.12, 0.9], "grain": "z", "species": "weathered"} for x in (-1.3, 0, 1.3)]
    for layer, sp in enumerate(("oak", "oak", "pine", "pine", "oak")):
        for k in range(3):
            parts.append({"part": "board", "c": [0, r4(0.14 + layer * 0.05), r4(-0.3 + k * 0.3)], "s": [3.0, 0.04, 0.26], "grain": "x", "species": sp})
    return {"name": "Lumber stack (planking stock)", "species": "oak", "w": 3.0, "d": 0.9, "h": 0.45, "parts": parts}


def rig_test(way):
    """A short mast with one side's shrouds and ratlines and a stay: the rigging built three ways, side by side."""
    h, w = 3.0, 0.9
    parts = [{"part": "board", "c": [0, 0.1, 0], "s": [1.2, 0.2, 0.6], "grain": "x", "species": "weathered"},
             {"part": "turned", "c": [0, 1.7, 0], "length": 3.0, "profile": [[0.06, 0], [0.04, 1]], "sides": 6, "species": "pine"}]
    a, b, top = [-w / 2, 0.2, 0.25], [w / 2, 0.2, 0.25], [0, h, 0.02]
    stay = [[0, h, 0], [1.1, 0.2, -0.2]]
    rungs = [0.6 + 0.38 * k for k in range(6)]
    def at(p, q, t):
        return [r4(p[i] + (q[i] - p[i]) * t) for i in range(3)]
    if way == "boxes":
        for p in (a, b):
            mid, length = [(p[i] + top[i]) / 2 for i in range(3)], math.dist(p, top)
            ang = math.degrees(math.atan2(top[0] - p[0], top[1] - p[1]))
            parts.append({"part": "board", "c": [r4(v) for v in mid], "s": [0.025, r4(length), 0.025], "grain": "y", "r": [0, 0, r4(-ang)], "species": "hemp"})
        for y in rungs:
            t = (y - 0.2) / (h - 0.2)
            l, r = at(a, top, t), at(b, top, t)
            parts.append({"part": "board", "c": [0, r4(y), r4(l[2])], "s": [r4(abs(r[0] - l[0])), 0.02, 0.02], "grain": "x", "species": "hemp"})
        mid, length = [(stay[0][i] + stay[1][i]) / 2 for i in range(3)], math.dist(*stay)
        parts.append({"part": "sweep", "path": stay, "s": [0.02, 0.02], "side": [0, 0, 1], "species": "hemp"})
    elif way == "cards":
        parts.append({"part": "lattice", "c": [0, 1.6, 0.13], "s": [w, h - 0.2], "spacing": w, "spacing2": 0.38, "slat": 0.025, "way": "card",
                      "corners": [a, b, [0.05, h, 0.02], [-0.05, h, 0.02]], "species": "hemp"})
        parts.append({"part": "line", "path": stay, "species": "hemp"})
    else:
        for p in (a, b):
            parts.append({"part": "line", "path": [p, top], "species": "hemp"})
        for y in rungs:
            t = (y - 0.2) / (h - 0.2)
            parts.append({"part": "line", "path": [at(a, top, t), at(b, top, t)], "species": "hemp"})
        parts.append({"part": "line", "path": stay, "species": "hemp"})
    return {"name": "Rigging test: " + {"boxes": "thin boxes", "cards": "a card and a line", "lines": "lines"}[way], "species": "hemp", "w": 1.4, "d": 0.7, "h": 3.1, "parts": parts}


def keep_outline(recipe, name):
    """A far version that keeps the silhouette (round two found posts pop): each turned part at 5 sides and only the
    rings that make its outline (its ends and its widest and narrowest), each lattice of boxes a card."""
    parts = []
    for p in recipe["parts"]:
        if p["part"] == "turned":
            prof = p["profile"]
            keep = [0, len(prof) - 1] + [i for i in range(1, len(prof) - 1) if (prof[i][0] - prof[i - 1][0]) * (prof[i + 1][0] - prof[i][0]) < 0]
            parts.append({**p, "profile": [prof[i] for i in sorted(set(keep))], "sides": min(p.get("sides", 8), 5)})
        elif p["part"] == "lattice" and p.get("way") == "boxes":
            parts.append({**p, "way": "card"})
        elif p["part"] == "bent":
            parts.append({**p, "segments": max(2, p.get("segments", 6) // 2)})
        else:
            parts.append(p)
    return {**recipe, "name": recipe["name"] + " (far: fewer facets, the same outline)", "parts": parts, "far_of": name}


def recipes():
    R = {"boat-hull": hull(), "boat-frames": frames(), "boat-deck": deck(), "boat-mast": mast(8), "boat-shrouds": shrouds(), "boat-stays": stays(),
         "boat-cradle": cradle(), "boat-staging": staging(), "steam-box": steam_box(), "lumber-stack": lumber_stack()}
    R["boat-mast-far"] = keep_outline(R["boat-mast"], "boat-mast")
    R["boat-frames-far"] = frames(far=True)
    for way in ("boxes", "cards", "lines"):
        R["rig-test-" + way] = rig_test(way)
    return R


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    from joinery import triangles  # noqa: E402
    for k, r in recipes().items():
        print("%-16s %5d triangles, %d parts" % (k, triangles(r), len(r["parts"])))
