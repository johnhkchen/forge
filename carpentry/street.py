"""Round four: the boardwalk street and the troll's tea shop, as joinery recipes and painted pictures. Free.

    (imported by carpentry/joinery.py)
    python3 carpentry/street.py            # writes the paint sheets (cottage/paint/street.png, street-pieces.png) and
                                           # prints what each recipe costs

Everything here is a recipe (boards, turned parts, sweeps, lines) in the shared wood batch, or a picture on one quad
(carpentry/paint.py). No TRELLIS. The pieces:

  boardwalk     a raised walk: stumps every two metres, a bearer and a fascia along the street edge, the deck either
                one long board planked in paint (`seams`) or a board a plank (the way real decking is laid). Steps down
                at the crossings, and an unfinished stretch with its joists showing
  shop          a false-front shop: a closed body (side walls, back, a gable roof running back from the front), and its
                front built two ways for round four's question 3: of boards (weatherboards, trim, a cornice, a door
                and windows of boards) or as one painted card (`picture`)
  awning        posts at the street edge, a header, and a sloping roof of striped cloth boards
  tea shop      the troll's: a counter with the bread and a tray of cups, teapot shelves, a cup rack, the stove and the
                kettle, a troll-sized table and bench, small tables and stools for small guests, the lizardkin's window
                seat and his sunny bench on the porch, a menu board. Cups and pots are turned parts in the china glazes
  street        hitching rails, a water trough, a plank crossing over the mud, the pirate's framed shop front
  stand-ins     the troll and the lizardkin as block figures (each face the lightest block), until their sprites exist

Measures: metres, x across the piece, y up, z through it (front to the south at a turn of 0), its footprint's middle
on the floor at 0. A shop's front is at z = +d/2.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paint  # noqa: E402

DECK = 0.5          # the boardwalk's top above the street: the shop floors are level with it
PLANK = 0.15        # a deck plank's width, as laid


def r4(v):
    return round(v, 4)


def B(c, s, **kw):
    return {"part": "board", "c": [r4(v) for v in c], "s": [r4(v) for v in s], **kw}


def T(c, length, profile, **kw):
    return {"part": "turned", "c": [r4(v) for v in c], "length": r4(length), "profile": profile, **kw}


def S(path, s, side, **kw):
    return {"part": "sweep", "path": [[r4(v) for v in p] for p in path], "s": s, "side": side, **kw}


def PIC(c, s, picture, **kw):
    return {"part": "picture", "c": [r4(v) for v in c], "s": [r4(v) for v in s], "picture": picture, **kw}


def moved(parts, dx=0.0, dy=0.0, dz=0.0):
    """A recipe's parts shifted, to set one recipe inside another (a teapot on a shelf, cups on a tray)."""
    out = []
    for p in parts:
        q = dict(p)
        if "c" in q:
            q["c"] = [r4(q["c"][0] + dx), r4(q["c"][1] + dy), r4(q["c"][2] + dz)]
        if "path" in q:
            q["path"] = [[r4(a[0] + dx), r4(a[1] + dy), r4(a[2] + dz)] for a in q["path"]]
        if "rows" in q:
            q["rows"] = [[[r4(a[0] + dx), r4(a[1] + dy), r4(a[2] + dz)] for a in row] for row in q["rows"]]
        out.append(q)
    return out


# ---------- the boardwalk ----------
def boardwalk(length, depth=2.4, way="seams", plank=PLANK, steps=(), unfinished=None, name=None):
    """A raised walk along x, `length` long, its street edge at z = +depth/2. `way`: "seams" (one deck board planked
    in paint), "boards" (a board a plank, 12 mm gaps, as real decking is laid), "naive" (one board, every seam painted
    at its true 12 mm, the way gaps draw), "flat" (one plain board). `steps`: x of a flight down to the street.
    `unfinished`: (x0, x1), a stretch with joists and no deck."""
    L, d, parts = length, depth, []
    x0, x1 = -L / 2, L / 2
    # stumps every two metres, front and back, and a bearer along each edge
    n = max(1, round(L / 2.0))
    for k in range(n + 1):
        x = x0 + 0.08 + (L - 0.16) * k / n
        for z in (-d / 2 + 0.1, d / 2 - 0.1):
            parts.append(B([x, (DECK - 0.09) / 2, z], [0.12, DECK - 0.09, 0.12], grain="y", species="weathered"))
    for z in (-d / 2 + 0.1, d / 2 - 0.1):
        parts.append(B([0, DECK - 0.09, z], [L, 0.1, 0.1], grain="x", species="oak"))
    parts.append(B([0, DECK - 0.12, d / 2 - 0.01], [L, 0.2, 0.03], grain="x", species="pine"))   # the fascia on the street edge
    parts.append(B([0, 0.06, 0], [L, 0.02, d - 0.1], grain="x", species="toon", finish="dark"))   # the shade under the deck (what a gap shows)
    spans = [(x0, x1)]
    if unfinished:
        u0, u1 = unfinished
        spans = [(x0, u0), (u1, x1)]
        jx = u0 + 0.3
        while jx < u1:   # the open stretch: joists across, every 0.6 m
            parts.append(B([jx, DECK - 0.06, 0], [0.06, 0.1, d - 0.1], grain="z", species="pine"))
            jx += 0.6
        parts.append(B([(u0 + u1) / 2, DECK + 0.04, -d / 2 + 0.4], [1.6, 0.1, 0.5], grain="x", species="pine"))   # a stack of decking, waiting
    for a, b in spans:
        if b - a < 0.05:
            continue
        mid, w = (a + b) / 2, b - a
        if way == "boards":
            m = max(1, round(w / plank))
            for k in range(m):
                xa = a + w * k / m
                parts.append(B([xa + w / m / 2, DECK - 0.025, 0], [w / m - 0.012, 0.05, d], grain="z", species="pine"))
        elif way == "flat":
            parts.append(B([mid, DECK - 0.025, 0], [w, 0.05, d], grain="z", species="pine"))
        else:
            parts.append(B([mid, DECK - 0.025, 0], [w, 0.05, d], grain="z", species="pine", seams=plank, **({"seams_naive": True} if way == "naive" else {})))
    for sx in steps:   # a flight down to the street: three treads on two stringers
        for k in range(3):
            parts.append(B([sx, DECK - 0.165 * (k + 1) + 0.02, d / 2 + 0.15 + 0.28 * k], [1.4, 0.04, 0.28], grain="x", species="pine"))
        for side in (-1, 1):
            parts.append(S([[sx + side * 0.66, DECK - 0.04, d / 2], [sx + side * 0.66, 0.0, d / 2 + 0.9]], [0.05, 0.16], [1, 0, 0], species="oak"))
    title = name or "Boardwalk, %g m, %s" % (L, {"seams": "one deck board planked in paint", "boards": "a board a plank", "naive": "every seam painted true", "flat": "one plain board"}[way])
    return {"name": title, "species": "pine", "w": r4(L), "d": r4(d + (0.95 if steps else 0)), "h": DECK, "parts": parts}


# ---------- shops: a body, and a false front two ways ----------
def shop_body(w, d, eaves, rise, paint_="cream"):
    """The closed body behind a false front: two side walls, the back, a gable roof running back from the front."""
    parts = [B([sx * (w / 2 - 0.06), eaves / 2, 0], [0.12, eaves, d], grain="y", species="painted", finish=paint_) for sx in (-1, 1)]
    parts.append(B([0, eaves / 2, -d / 2 + 0.06], [w - 0.24, eaves, 0.12], grain="y", species="painted", finish=paint_))
    parts.append(B([0, eaves + rise / 2 - 0.3, -d / 2 + 0.06], [w * 0.98, rise, 0.1], grain="y", species="painted", finish=paint_))   # the back gable, squared
    slope = math.degrees(math.atan2(rise, w / 2))
    half = math.hypot(w / 2, rise) + 0.25
    for sx in (-1, 1):
        parts.append(B([sx * w / 4, eaves + rise / 2 + 0.05, -0.1], [half, 0.08, d - 0.1], grain="z", species="weathered", r=[0, 0, -sx * slope]))   # (stops behind the false front)
    return parts


def front_boards(w, h, paint_, sign, door=1.0, windows=((-1.75, 1.1), (1.75, 1.1))):
    """A false front of boards: weatherboards a course every 0.25 m, corner boards, a cornice, a door and windows of
    boards, the sign a painted board. z = 0 is the face of the wall."""
    parts = []
    courses = round(h / 0.25)
    for k in range(courses):   # weatherboards, each a little proud of the one above (a lap that the top light catches)
        y = h * k / courses
        parts.append(B([0, y + h / courses / 2, 0.03 + 0.012 * (k % 2)], [w - 0.24, h / courses, 0.03], grain="x", species="painted", finish=paint_))
    for sx in (-1, 1):   # corner boards
        parts.append(B([sx * (w / 2 - 0.08), h / 2, 0.06], [0.16, h, 0.05], grain="y", species="painted", finish="cream"))
    parts.append(B([0, h - 0.12, 0.12], [w + 0.2, 0.24, 0.2], grain="x", species="painted", finish="cream"))   # the cornice
    parts.append(B([0, h + 0.02, 0.1], [w + 0.3, 0.06, 0.3], grain="x", species="walnut"))                      # its cap
    parts.append(B([0, h - 0.34, 0.1], [w + 0.04, 0.06, 0.14], grain="x", species="walnut"))                    # a bed moulding
    # the door: a frame of three boards and a panelled leaf
    parts += [B([0, 1.1, 0.07], [door, 2.2, 0.04], grain="y", species="walnut"),
              B([0, 1.6, 0.095], [door - 0.3, 0.7, 0.02], grain="y", species="walnut"),
              B([0, 0.55, 0.095], [door - 0.3, 0.6, 0.02], grain="y", species="walnut"),
              B([-(door / 2 + 0.05), 1.15, 0.08], [0.1, 2.3, 0.06], grain="y", species="painted", finish="cream"),
              B([door / 2 + 0.05, 1.15, 0.08], [0.1, 2.3, 0.06], grain="y", species="painted", finish="cream"),
              B([0, 2.33, 0.08], [door + 0.2, 0.1, 0.06], grain="x", species="painted", finish="cream")]
    for wx, ww in windows:   # windows: dark glass, a frame, a cross bar, a sill
        parts += [B([wx, 1.65, 0.06], [ww, 1.5, 0.02], grain="y", species="iron"),
                  B([wx, 2.45, 0.08], [ww + 0.2, 0.1, 0.06], grain="x", species="painted", finish="cream"),
                  B([wx, 0.86, 0.1], [ww + 0.24, 0.08, 0.12], grain="x", species="painted", finish="cream"),
                  B([wx - ww / 2 - 0.05, 1.65, 0.08], [0.1, 1.6, 0.06], grain="y", species="painted", finish="cream"),
                  B([wx + ww / 2 + 0.05, 1.65, 0.08], [0.1, 1.6, 0.06], grain="y", species="painted", finish="cream"),
                  B([wx, 1.65, 0.075], [0.05, 1.5, 0.03], grain="y", species="painted", finish="cream"),
                  B([wx, 1.75, 0.075], [ww, 0.05, 0.03], grain="x", species="painted", finish="cream")]
    if sign:
        sw, sh = sign[1], sign[2]
        parts.append(B([0, h - 0.9, 0.06], [sw + 0.12, sh + 0.12, 0.05], grain="x", species="walnut"))
        parts.append(PIC([0, h - 0.9, 0.09], [sw, sh], sign[0], species="walnut"))
    return parts


def front_card(w, h, picture):
    """The same false front as one painted card (2 triangles): its back is plain boards. z = 0 is the wall's face."""
    return [PIC([0, h / 2, 0.06], [w, h], picture, species="weathered")]


def shop(w, d, eaves, rise, front_h, paint_, way, sign=None, picture=None, name="Shop"):
    """A whole false-front shop: the body, and its front of boards or as a card."""
    parts = shop_body(w, d, eaves, rise, paint_)
    front = front_boards(w, front_h, paint_, sign) if way == "boards" else front_card(w, front_h, picture)
    parts += moved(front, 0, 0, d / 2 - 0.06)
    # it stands level with the boardwalk, on a skirt of weathered boards
    parts = moved(parts, 0, DECK, 0) + [B([0, DECK / 2, sz * (d / 2 - 0.05)], [w, DECK, 0.06], grain="x", species="weathered") for sz in (-1, 1)] \
        + [B([sx * (w / 2 - 0.05), DECK / 2, 0], [0.06, DECK, d], grain="z", species="weathered") for sx in (-1, 1)]
    return {"name": "%s (%s)" % (name, "front of boards" if way == "boards" else "front as one painted card"), "species": "painted", "finish": paint_,
            "w": w, "d": r4(d + 0.35), "h": front_h + DECK + 0.1, "parts": parts}


def front_only(w, h, paint_, way, sign=None, picture=None, name="False front"):
    parts = front_boards(w, h, paint_, sign) if way == "boards" else front_card(w, h, picture)
    return {"name": "%s, %s" % (name, "of boards" if way == "boards" else "one painted card"), "species": "painted", "finish": paint_, "w": w, "d": 0.4, "h": h + 0.1,
            "parts": moved(parts, 0, 0, -0.15)}


def awning(w, depth=2.2, height=2.9, stripes=("cream", "oxblood"), posts=True):
    """A porch roof over the boardwalk: posts at the street edge (z = +depth), a header, a sloping roof of cloth
    stripes from the wall (z = 0) down to the header."""
    parts = []
    drop = 0.35
    if posts:
        n = max(2, round(w / 2.4) + 1)
        for k in range(n):
            x = -w / 2 + 0.1 + (w - 0.2) * k / (n - 1)
            parts.append(B([x, height / 2, depth - 0.08], [0.12, height, 0.12], grain="y", species="painted", finish="cream"))
        parts.append(B([0, height - 0.08, depth - 0.08], [w, 0.16, 0.12], grain="x", species="painted", finish="cream"))
    slope = math.degrees(math.atan2(drop, depth))
    run = math.hypot(depth, drop)
    m = max(2, round(w / 0.5))
    for k in range(m):   # the stripes: cloth boards down the slope, alternating
        x = -w / 2 + w * (k + 0.5) / m
        parts.append(B([x, height + drop / 2 + 0.02, depth / 2], [w / m, 0.03, run], grain="z", species="cloth", finish=stripes[k % 2], r=[slope, 0, 0]))
    return {"name": "Awning, %g m" % w, "species": "cloth", "w": w, "d": depth, "h": height + drop + 0.1, "parts": moved(parts, 0, 0, -depth / 2)}


# ---------- the tea shop's furniture ----------
def teacup(glaze="blue", sides=5, saucer=True):
    """A small teacup on its saucer, tea in it: china in one of four glazes, cream inside."""
    parts = [T([0, 0.042, 0], 0.06, [[0.026, 0], [0.036, 0.35], [0.04, 1]], sides=sides, species="china", finish=glaze, caps=False),
             T([0, 0.064, 0], 0.003, [[0.037, 0], [0.037, 1]], sides=sides, species="walnut"),   # the tea
             B([0.046, 0.045, 0], [0.014, 0.03, 0.008], grain="y", species="china", finish=glaze)]   # its handle
    if saucer:
        parts.append(T([0, 0.006, 0], 0.012, [[0.045, 0], [0.062, 1]], sides=sides, species="china", caps=False))
    return parts


def teapot(glaze="blue", sides=7):
    """A round teapot: a turned body, a lid and its knob, a spout and a handle swept."""
    return [T([0, 0.085, 0], 0.17, [[0.06, 0], [0.098, 0.3], [0.104, 0.55], [0.08, 0.85], [0.05, 1]], sides=sides, species="china", finish=glaze),
            T([0, 0.185, 0], 0.03, [[0.052, 0], [0.02, 0.6], [0.018, 1]], sides=sides, species="china"),
            S([[0.09, 0.07, 0], [0.15, 0.12, 0], [0.18, 0.17, 0]], [0.026, 0.03], [0, 0, 1], species="china", finish=glaze),
            S([[-0.09, 0.14, 0], [-0.15, 0.12, 0], [-0.13, 0.05, 0]], [0.018, 0.025], [0, 0, 1], species="china", finish=glaze)]


GLAZES = ("blue", "rose", "sage", "mustard")


def cups_tray(n_across=4, n_deep=3, sides=5, saucer=True, far=False):
    """A tray of teacups set out in rows (the troll keeps them in rows): the cluster for question 4."""
    w, d = n_across * 0.15 + 0.06, n_deep * 0.15 + 0.06
    parts = [B([0, 0.012, 0], [w, 0.024, d], grain="x", species="walnut")]
    for i in range(n_across):
        for j in range(n_deep):
            x, z = -w / 2 + 0.105 + 0.15 * i, -d / 2 + 0.105 + 0.15 * j
            glaze = GLAZES[(i + j) % 4]
            if far:   # far: each cup a block in its glaze (the outline at Board and Plan, where a cup is a pixel or two)
                parts.append(B([x, 0.058, z], [0.075, 0.065, 0.075], grain="y", species="china", finish=glaze))
            else:
                parts += moved(teacup(glaze, sides, saucer), x, 0.024, z)
    return {"name": "Tray of %d teacups%s" % (n_across * n_deep, " (far: a block a cup)" if far else ""), "species": "china", "w": r4(w), "d": r4(d), "h": 0.1, "parts": parts}


def counter(w=4.4, d=0.75, h=1.05):
    """The troll's counter, his height: a sage-painted front of upright boards, a walnut top, a shelf under it."""
    parts = [B([0, h - 0.03, 0], [w, 0.06, d], grain="x", species="walnut")]
    n = round(w / 0.22)
    for k in range(n):   # the front: upright boards, painted sage... the shop's cream with a sage band is the paint card's
        x = -w / 2 + w * (k + 0.5) / n
        parts.append(B([x, (h - 0.06) / 2, d / 2 - 0.03], [w / n - 0.01, h - 0.06, 0.04], grain="y", species="china", finish="sage"))
    parts += [B([0, h - 0.14, d / 2 - 0.0], [w, 0.08, 0.05], grain="x", species="painted", finish="cream"),
              B([0, 0.06, d / 2 - 0.0], [w, 0.12, 0.05], grain="x", species="walnut")]
    for sx in (-1, 1):
        parts.append(B([sx * (w / 2 - 0.03), (h - 0.06) / 2, 0], [0.05, h - 0.06, d - 0.04], grain="y", species="china", finish="sage"))
    parts.append(B([0, 0.4, -0.05], [w - 0.1, 0.04, d - 0.2], grain="x", species="pine"))   # the shelf under, his side
    return {"name": "The counter (troll height, 1.05 m)", "species": "walnut", "w": w, "d": d, "h": h, "parts": parts}


def bread_board():
    """The bread: a round loaf cut, three slices fanned, on a board, a knife. A wondrous artifact, kept neat."""
    parts = [B([0, 0.015, 0], [0.62, 0.03, 0.36], grain="x", species="oak"),
             T([-0.12, 0.11, 0], 0.16, [[0.12, 0], [0.135, 0.3], [0.12, 0.75], [0.06, 1]], sides=8, species="crust"),
             T([0.0, 0.11, 0], 0.15, [[0.105, 0], [0.105, 1]], sides=8, axis="x", species="crust", finish="crumb", caps=True, r=[0, 0, 0]),
             B([0.17, 0.034, -0.06], [0.14, 0.008, 0.16], grain="x", species="crust", finish="crumb"),
             B([0.2, 0.042, -0.02], [0.14, 0.008, 0.16], grain="x", species="crust", finish="crumb"),
             B([0.23, 0.05, 0.02], [0.14, 0.008, 0.16], grain="x", species="crust", finish="crumb"),
             B([0.05, 0.034, 0.14], [0.26, 0.008, 0.03], grain="x", species="iron"),
             B([-0.11, 0.036, 0.14], [0.1, 0.014, 0.025], grain="x", species="walnut")]
    # (the cut face is the turned crumb, set into the loaf's open end; the loaf is a half: its west end)
    return {"name": "The bread, on its board", "species": "crust", "w": 0.62, "d": 0.36, "h": 0.2, "parts": parts}


def loaf_basket():
    parts = [B([0, 0.06, 0], [0.5, 0.12, 0.32], grain="x", species="hemp")]
    for k, x in enumerate((-0.14, 0.0, 0.14)):
        parts.append(T([x, 0.15, 0], 0.26, [[0.05, 0], [0.07, 0.3], [0.07, 0.7], [0.05, 1]], sides=6, axis="z", species="crust"))
    return {"name": "Basket of loaves", "species": "crust", "w": 0.5, "d": 0.32, "h": 0.22, "parts": parts}


def tea_caddies():
    parts = []
    for k, glaze in enumerate(("blue", "rose", "sage", "mustard", "blue", "rose")):
        parts.append(B([-0.375 + 0.15 * k, 0.09, 0], [0.11, 0.18, 0.11], grain="y", species="china", finish=glaze))
        parts.append(B([-0.375 + 0.15 * k, 0.185, 0], [0.115, 0.02, 0.115], grain="x", species="copper"))
    return {"name": "Tea caddies, in a row", "species": "china", "w": 0.9, "d": 0.12, "h": 0.2, "parts": parts}


def wall_shelf(w=3.0, h=2.2, tiers=(0.95, 1.45, 1.95), d=0.32, species="walnut"):
    parts = [B([sx * (w / 2 - 0.03), h / 2, 0], [0.05, h, d], grain="y") for sx in (-1, 1)]
    parts += [B([0, y, 0], [w, 0.035, d], grain="x") for y in tiers]
    parts.append(B([0, h - 0.04, -d / 2 + 0.01], [w, 0.08, 0.02], grain="x"))
    return {"name": "Teapot shelves", "species": species, "w": w, "d": d, "h": h, "parts": parts}


def teapot_shelves():
    """The teapots, sorted by glaze, four a tier on three tiers: one recipe, a teapot's parts set twelve times."""
    base = wall_shelf()
    parts = list(base["parts"])
    for t, y in enumerate((0.95, 1.45, 1.95)):
        for k in range(4):
            parts += moved(teapot(GLAZES[(t + k) % 4] if t == 1 else GLAZES[t + (k // 2)], 7), -1.05 + 0.7 * k, y + 0.018, 0.0)
    return {**base, "name": "Teapot shelves, twelve pots by glaze", "parts": parts}


def cup_rack():
    """A rack of cups on hooks, two rows of eight, and a shelf of saucers."""
    w, h = 2.4, 1.6
    parts = [B([0, 1.0 + h / 2, -0.06], [w, h, 0.04], grain="y", species="painted", finish="cream")]
    for row, y in enumerate((2.15, 1.65)):
        parts.append(B([0, y + 0.05, 0.0], [w - 0.1, 0.04, 0.06], grain="x", species="walnut"))
        for k in range(8):
            x = -w / 2 + 0.2 + (w - 0.4) * k / 7
            parts += moved(teacup(GLAZES[(k + row) % 4], 5, saucer=False), x, y - 0.1, 0.03)
    parts.append(B([0, 1.15, 0.02], [w - 0.1, 0.035, 0.18], grain="x", species="walnut"))
    for k in range(6):   # saucers, stacked
        parts.append(T([-0.9 + 0.36 * k, 1.2, 0.03], 0.06, [[0.06, 0], [0.065, 1]], sides=6, species="china", finish=GLAZES[k % 4]))
    return {"name": "Cup rack, sixteen cups on hooks", "species": "walnut", "w": w, "d": 0.2, "h": 2.6, "parts": parts}


def stove():
    """An iron stove: a firebox on legs, a top, a door, the pipe up through the roof."""
    return {"name": "Iron stove", "species": "iron", "w": 0.8, "d": 0.7, "h": 3.4, "parts": [
        B([0, 0.55, 0], [0.7, 0.6, 0.6], grain="x"),
        B([0, 0.87, 0], [0.8, 0.04, 0.7], grain="x"),
        B([0, 0.52, 0.31], [0.32, 0.3, 0.02], grain="x", species="copper"),
        *[B([sx * 0.3, 0.12, sz * 0.25], [0.07, 0.24, 0.07], grain="y") for sx in (-1, 1) for sz in (-1, 1)],
        T([0.18, 2.15, -0.16], 2.5, [[0.07, 0], [0.07, 1]], sides=6, caps=False)]}


def kettle():
    """The kettle of tea: a copper kettle, its spout and its handle. (It always pours, and is never quite empty.)"""
    return {"name": "The kettle of tea", "species": "copper", "w": 0.4, "d": 0.3, "h": 0.36, "parts": [
        T([0, 0.1, 0], 0.2, [[0.11, 0], [0.135, 0.25], [0.125, 0.6], [0.07, 0.9], [0.03, 1]], sides=8),
        T([0, 0.215, 0], 0.03, [[0.03, 0], [0.018, 1]], sides=6, species="walnut"),
        S([[0.1, 0.06, 0], [0.17, 0.12, 0], [0.2, 0.2, 0]], [0.03, 0.035], [0, 0, 1]),
        {"part": "bent", "c": [0, 0.21, 0], "radius": 0.1, "from": 15, "to": 165, "s": [0.025, 0.03], "segments": 4, "species": "walnut"}]}


def big_table():
    """The troll's own table: 2.2 by 1.1, a metre high, oak on four posts as thick as a leg."""
    return {"name": "Troll-sized table (1 m high)", "species": "oak", "w": 2.2, "d": 1.1, "h": 1.0, "parts":
            [B([0, 0.96, (k - 1.5) * 0.275], [2.2, 0.08, 0.27], grain="x") for k in range(4)]
            + [B([sx * 0.95, 0.46, sz * 0.4], [0.16, 0.92, 0.16], grain="y") for sx in (-1, 1) for sz in (-1, 1)]
            + [B([0, 0.25, 0], [1.75, 0.1, 0.08], grain="x")]}


def big_bench():
    return {"name": "Troll-sized bench", "species": "oak", "w": 2.0, "d": 0.55, "h": 0.62, "parts":
            [B([0, 0.6, (k - 0.5) * 0.27], [2.0, 0.06, 0.26], grain="x") for k in range(2)]
            + [B([sx * 0.8, 0.29, 0], [0.12, 0.58, 0.45], grain="y") for sx in (-1, 1)] + [B([0, 0.2, 0], [1.5, 0.08, 0.06], grain="x")]}


def small_table():
    return {"name": "Small table (for small guests)", "species": "pine", "w": 0.8, "d": 0.8, "h": 0.72, "parts":
            [B([0, 0.7, (k - 1) * 0.265], [0.8, 0.04, 0.26], grain="x") for k in range(3)]
            + [B([sx * 0.33, 0.34, sz * 0.33], [0.06, 0.68, 0.06], grain="y") for sx in (-1, 1) for sz in (-1, 1)]}


def stool():
    return {"name": "Stool", "species": "pine", "w": 0.32, "d": 0.32, "h": 0.46, "parts":
            [T([0, 0.44, 0], 0.04, [[0.16, 0], [0.16, 1]], sides=8, species="oak")]
            + [B([sx * 0.1, 0.21, sz * 0.1], [0.04, 0.42, 0.04], grain="y", r=[sz * 6, 0, -sx * 6]) for sx in (-1, 1) for sz in (-1, 1)]}


def window_seat(w=3.0):
    """The lizardkin's window seat: a long box seat under the sunny window, a mustard cushion, two pillows."""
    return {"name": "Window seat (the lizardkin's, in the sun)", "species": "pine", "w": w, "d": 0.5, "h": 0.6, "parts": [
        B([0, 0.21, 0], [w, 0.42, 0.5], grain="x", species="painted", finish="cream"),
        B([0, 0.44, 0], [w, 0.04, 0.52], grain="x"),
        B([0, 0.5, 0.01], [w - 0.06, 0.08, 0.46], grain="x", species="cloth", finish="mustard"),
        B([-w / 2 + 0.3, 0.62, -0.12], [0.36, 0.2, 0.14], grain="x", species="cloth", finish="rose"),
        B([w / 2 - 0.3, 0.62, -0.12], [0.36, 0.2, 0.14], grain="x", species="cloth", finish="sage")]}


def sun_bench():
    """His bench on the sunny end of the porch: a slatted bench, a cushion, a flat warm stone to lie on."""
    return {"name": "Sun bench on the porch", "species": "oak", "w": 1.8, "d": 0.6, "h": 0.5, "parts":
            [B([0, 0.44, (k - 1) * 0.19], [1.8, 0.04, 0.17], grain="x") for k in range(3)]
            + [B([sx * 0.75, 0.21, 0], [0.08, 0.42, 0.5], grain="y") for sx in (-1, 1)]
            + [B([-0.3, 0.5, 0], [1.0, 0.07, 0.48], grain="x", species="cloth", finish="mustard")]}


def menu_board():
    """An easel on the boardwalk with the menu painted: TEA, BREAD."""
    return {"name": "Menu board (TEA, BREAD)", "species": "oak", "w": 0.8, "d": 0.5, "h": 1.2, "parts": [
        B([sx * 0.32, 0.58, 0.0], [0.05, 1.18, 0.04], grain="y", r=[-12, 0, 0]) for sx in (-1, 1)] + [
        B([0, 0.55, -0.22], [0.04, 1.1, 0.04], grain="y", r=[18, 0, 0]),
        B([0, 0.72, 0.03], [0.88, 1.08, 0.03], grain="y", species="walnut", r=[-12, 0, 0]),
        PIC([0, 0.72, 0.05], [0.8, 1.0], "menu", species="walnut", r=[-12, 0, 0])]}


# ---------- the street ----------
def hitching_rail(w=3.0):
    return {"name": "Hitching rail", "species": "weathered", "w": w, "d": 0.15, "h": 1.0, "parts": [
        B([sx * (w / 2 - 0.08), 0.5, 0], [0.12, 1.0, 0.12], grain="y") for sx in (-1, 1)] + [
        B([0, 0.92, 0], [w, 0.1, 0.1], grain="x", species="oak"),
        T([0.4, 0.84, 0.06], 0.02, [[0.04, 0], [0.04, 1]], sides=6, axis="z", species="iron", caps=False)]}


def lamp_post():
    """A street lamp: a post, an arm, a lantern with warm panes (cloth in mustard: a pane that reads lit), a cap."""
    return {"name": "Street lamp", "species": "walnut", "w": 0.6, "d": 0.3, "h": 2.9, "parts": [
        B([0, 1.3, 0], [0.12, 2.6, 0.12], grain="y"), B([0, 0.08, 0], [0.3, 0.16, 0.3], grain="x", species="weathered"),
        B([0.2, 2.55, 0], [0.42, 0.06, 0.06], grain="x", species="iron"),
        B([0.36, 2.3, 0], [0.2, 0.3, 0.2], grain="y", species="cloth", finish="mustard"),
        B([0.36, 2.47, 0], [0.26, 0.05, 0.26], grain="x", species="iron"), B([0.36, 2.14, 0], [0.24, 0.04, 0.24], grain="x", species="iron"),
        T([0.36, 2.53, 0], 0.08, [[0.1, 0], [0.02, 1]], sides=4, species="iron")]}


def water_trough():
    return {"name": "Water trough", "species": "weathered", "w": 1.6, "d": 0.55, "h": 0.6, "parts": [
        B([0, 0.29, sz * 0.25], [1.6, 0.46, 0.05], grain="x") for sz in (-1, 1)] + [
        B([sx * 0.78, 0.29, 0], [0.05, 0.46, 0.46], grain="z") for sx in (-1, 1)] + [
        B([0, 0.08, 0], [1.52, 0.04, 0.46], grain="x"),
        B([0, 0.44, 0], [1.5, 0.02, 0.44], grain="x", species="water"),
        *[B([sx * 0.6, 0.03, 0], [0.12, 0.06, 0.6], grain="z", species="oak") for sx in (-1, 1)]]}


def crossing(length=5.0):
    """Planks laid across the mud from one flight of steps to the other."""
    return {"name": "Plank crossing over the mud", "species": "weathered", "w": 1.3, "d": length, "h": 0.06, "parts":
            [B([x, 0.03, 0], [0.38, 0.05, length], grain="z") for x in (-0.42, 0.0, 0.42)]
            + [B([0, 0.012, z], [1.3, 0.024, 0.1], grain="x", species="oak") for z in (-length / 2 + 0.3, 0, length / 2 - 0.3)]}


def framed_front(w=6.0, h=4.2):
    """The pirate's work: the next shop front, framed and not yet boarded. See-through: studs, plates, a header, braces,
    a few weatherboards started at one corner, and its sign leaning against the sill."""
    parts = [B([0, 0.05, 0], [w, 0.1, 0.14], grain="x", species="oak"), B([0, h - 0.05, 0], [w, 0.1, 0.14], grain="x", species="oak")]
    n = round(w / 0.6)
    for k in range(n + 1):
        x = -w / 2 + 0.05 + (w - 0.1) * k / n
        parts.append(B([x, h / 2, 0], [0.05, h - 0.2, 0.12], grain="y", species="pine"))
    parts.append(B([0, 2.4, 0.0], [1.4, 0.2, 0.13], grain="x", species="oak"))   # the door's header
    for sx in (-1, 1):
        parts.append(S([[sx * (w / 2 - 0.1), 0.1, 0.0], [sx * (w / 2 - 1.8), h - 0.1, 0.0]], [0.03, 0.09], [0, 0, 1], species="pine"))
    for k in range(5):   # weatherboards begun at the west corner
        parts.append(B([-w / 2 + 0.75, 0.15 + 0.25 * k, 0.08], [1.5 - 0.15 * k, 0.24, 0.025], grain="x", species="painted", finish="cream"))
    parts.append(B([1.2, 0.36, 0.25], [2.7, 0.72, 0.04], grain="x", species="oak", r=[-14, 0, 0]))
    parts.append(PIC([1.2, 0.36, 0.28], [2.6, 0.6], "sign-square-deal", species="oak", r=[-14, 0, 0]))
    return {"name": "The next shop front, framed (the pirate's work)", "species": "pine", "w": w, "d": 0.7, "h": h, "parts": parts}


def tea_front(w=9.7, h=6.4):
    """The tea shop's false front, of boards: weatherboards in cream, a sage cornice, its sign, and the porch roof over
    the door. It hangs on the shop's south wall, so the cutaway takes it with the wall and the room shows."""
    parts = []
    eaves = 3.6
    courses = round((h - eaves) / 0.25)
    for k in range(courses):   # only the part above the porch roof is new: the wall below is the room's own
        y = eaves + (h - eaves) * k / courses
        parts.append(B([0, y + (h - eaves) / courses / 2, 0.03 + 0.012 * (k % 2)], [w - 0.24, (h - eaves) / courses, 0.03], grain="x", species="painted", finish="cream"))
    for sx in (-1, 1):
        parts.append(B([sx * (w / 2 - 0.08), (h + eaves) / 2, 0.06], [0.16, h - eaves, 0.05], grain="y", species="china", finish="sage"))
    parts += [B([0, h - 0.12, 0.12], [w + 0.2, 0.24, 0.2], grain="x", species="china", finish="sage"),
              B([0, h + 0.02, 0.1], [w + 0.3, 0.06, 0.3], grain="x", species="walnut"),
              B([0, eaves + 1.35, 0.08], [4.2, 0.95, 0.05], grain="x", species="walnut"),
              PIC([0, eaves + 1.35, 0.11], [4.0, 0.8], "sign-tea", species="walnut")]
    # a cut-out teapot over the sign, painted (a picture with its shape cut out)
    parts.append(PIC([0, h + 0.42, 0.1], [0.9, 0.7], "teapot-sign", species="walnut"))
    return {"name": "The tea shop's false front, of boards, and its sign", "species": "painted", "finish": "cream", "w": w + 0.3, "d": 0.3, "h": h + 0.8, "parts": parts}


# ---------- the stand-ins ----------
def troll_standin(cup=True):
    """The troll as a block figure, 2.5 m: thick legs, a huge body under massive shoulders, a small head sunk between
    them, a teal apron (he is fussy), and in one big hand a very small teacup. His face is the lightest block on him."""
    skin, face = dict(species="toon", finish="troll"), dict(species="toon", finish="troll-face")
    parts = [B([sx * 0.27, 0.42, 0], [0.38, 0.84, 0.42], grain="y", **skin) for sx in (-1, 1)]
    parts += [B([sx * 0.27, 0.06, 0.06], [0.42, 0.12, 0.56], grain="z", species="toon", finish="dark") for sx in (-1, 1)]
    parts += [B([0, 1.35, 0], [1.08, 1.05, 0.78], grain="y", **skin),                      # the body
              B([0, 2.0, -0.02], [1.42, 0.42, 0.82], grain="x", **skin),                     # massive shoulders
              B([0, 2.18, 0.08], [0.42, 0.3, 0.4], grain="y", **face),                       # a small head, sunk between them
              B([-0.09, 2.21, 0.285], [0.05, 0.05, 0.02], species="toon", finish="dark"), B([0.09, 2.21, 0.285], [0.05, 0.05, 0.02], species="toon", finish="dark"),
              B([0, 1.18, 0.4], [0.8, 0.92, 0.04], grain="y", species="toon", finish="teal"),  # the apron
              B([0, 1.66, 0.405], [0.86, 0.08, 0.03], grain="x", species="toon", finish="teal")]
    parts += [B([-0.78, 1.45, 0.02], [0.3, 0.95, 0.34], grain="y", **skin), B([-0.8, 0.9, 0.08], [0.3, 0.22, 0.3], **face)]   # his left arm, hanging
    parts += [S([[0.76, 1.85, 0.0], [0.82, 1.4, 0.18], [0.52, 1.28, 0.42]], [0.3, 0.32], [1, 0, 0], **skin), B([0.42, 1.28, 0.5], [0.24, 0.18, 0.2], **face)]   # his right, the cup held up
    if cup:
        parts += moved(teacup("rose", 5, saucer=False), 0.42, 1.37, 0.52)
    return {"name": "The troll (a block stand-in until his sprite is made)", "species": "toon", "finish": "troll", "w": 1.9, "d": 0.8, "h": 2.4, "parts": parts}


def lizardkin_standin():
    """The lizardkin sitting up on his bench in the sun, as a block figure: green, a pale belly and jaw (his lightest
    block, so his face reads), a long tail laid along the bench."""
    g, belly = dict(species="toon", finish="lizard"), dict(species="toon", finish="belly")
    parts = [B([0, 0.95, 0], [0.5, 0.7, 0.38], grain="y", **g), B([0, 0.95, 0.17], [0.34, 0.6, 0.06], grain="y", **belly),
             B([0, 1.44, 0.04], [0.32, 0.3, 0.34], grain="y", **g), B([0, 1.36, 0.24], [0.26, 0.14, 0.26], grain="z", **belly),
             B([-0.08, 1.52, 0.19], [0.04, 0.04, 0.02], species="toon", finish="dark"), B([0.08, 1.52, 0.19], [0.04, 0.04, 0.02], species="toon", finish="dark"),
             B([0, 0.62, 0.22], [0.48, 0.14, 0.5], grain="z", **g),                               # thighs, on the seat
             *[B([sx * 0.14, 0.31, 0.46], [0.14, 0.62, 0.14], grain="y", **g) for sx in (-1, 1)],
             *[B([sx * 0.32, 1.0, 0.08], [0.12, 0.5, 0.14], grain="y", **g) for sx in (-1, 1)],
             S([[0.2, 0.6, -0.15], [0.6, 0.56, -0.12], [1.0, 0.55, 0.0], [1.3, 0.55, 0.12]], [0.12, 0.16], [0, 1, 0], **g)]   # the tail, along the bench
    return {"name": "The lizardkin (a block stand-in until his sprite is made)", "species": "toon", "finish": "lizard", "w": 1.4, "d": 0.6, "h": 1.65, "parts": parts}


# ---------- the pictures (carpentry/paint.py) ----------
INK = "#2b2622"


def sign(words, ground, letters, border=None):
    def draw(c):
        c.fill(ground)
        c.frame(0, 0, c.w_m, c.h_m, border or INK)
        return c.text(words, 0.06, 0.06, c.w_m - 0.06, c.h_m - 0.06, letters)
    return draw


def menu(c):
    c.fill("#2f3a36")
    c.frame(0, 0, c.w_m, c.h_m, "#6b4f35")
    a = c.text("TEA", 0.05, c.h_m * 0.52, c.w_m - 0.05, c.h_m - 0.05, "#f6f0dc")
    c.text("BREAD", 0.05, 0.05, c.w_m - 0.05, c.h_m * 0.48, "#e9c48a")
    return a


def teapot_sign(c):
    """A teapot shape, cut out (the rest of the picture is clear), sage with a cream band."""
    w, h = c.w_m, c.h_m
    for j in range(c.H):
        for i in range(c.W):
            x, y = (i + 0.5) / c.du, (j + 0.5) / c.dv
            body = ((x - w * 0.47) / (w * 0.3)) ** 2 + ((y - h * 0.42) / (h * 0.38)) ** 2 <= 1
            lid = abs(x - w * 0.47) < w * 0.12 and h * 0.78 <= y < h * 0.86
            knob = abs(x - w * 0.47) < w * 0.05 and h * 0.86 <= y < h * 0.97
            spout = w * 0.72 <= x < w * 0.95 and abs(y - (h * 0.35 + (x - w * 0.72) * 0.9)) < h * 0.07
            handle = w * 0.06 <= x < w * 0.2 and h * 0.25 <= y < h * 0.62 and not (w * 0.1 <= x < w * 0.17 and h * 0.33 <= y < h * 0.54)
            if body or lid or knob or spout or handle:
                band = body and abs(y - h * 0.42) < h * 0.07
                c.put(i, j, paint.rgba("#f6f0dc" if band else "#6e865f"))
    # its outline: a dark ring round whatever is painted
    keep = [[c.im.get(i, c.H - 1 - j)[3] > 0 for i in range(c.W)] for j in range(c.H)]
    for j in range(c.H):
        for i in range(c.W):
            if keep[j][i] and any(not (0 <= i + a < c.W and 0 <= j + b < c.H) or not keep[j + b][i + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c.put(i, j, paint.rgba("#4f6343"))
    return "shape"


def facade(paint_hex, line_hex, trim_hex, words, sign_ground, sign_letters, door=1.0, windows=((-1.75, 1.1), (1.75, 1.1)), deck=0.0):
    """A false front painted: weatherboard and its lines, corner boards, a cornice, a door and windows, the sign."""
    def draw(c):
        w, h = c.w_m, c.h_m
        c.fill(paint_hex)
        c.lines(0, 0, w, h - 0.3, 0.25, line_hex)
        c.rect(0, 0, 0.16, h, trim_hex)
        c.rect(w - 0.16, 0, w, h, trim_hex)
        c.rect(0, h - 0.3, w, h, trim_hex)          # the cornice
        c.rect(0, h - 0.36, w, h - 0.3, INK)        # its shadow line
        mid = w / 2
        c.rect(mid - door / 2 - 0.1, 0, mid + door / 2 + 0.1, 2.4, trim_hex)
        c.rect(mid - door / 2, 0, mid + door / 2, 2.2, "#62402c")
        c.rect(mid - door / 2 + 0.12, 1.25, mid + door / 2 - 0.12, 1.95, "#46291b")
        c.rect(mid - door / 2 + 0.12, 0.25, mid + door / 2 - 0.12, 0.95, "#46291b")
        for wx, ww in windows:
            x0, x1 = mid + wx - ww / 2, mid + wx + ww / 2
            c.rect(x0 - 0.1, 0.82, x1 + 0.1, 2.5, trim_hex)
            c.rect(x0, 0.9, x1, 2.4, "#3a3c42")
            c.rect(x0 + 0.08, 1.95, x0 + 0.3, 2.3, "#73777e")     # a pane catching the sky
            c.rect((x0 + x1) / 2 - 0.025, 0.9, (x0 + x1) / 2 + 0.025, 2.4, trim_hex)
            c.rect(x0, 1.72, x1, 1.78, trim_hex)
        sw = min(w - 0.5, 0.34 * len(words) + 0.6)
        c.rect(mid - sw / 2 - 0.06, h - 1.4, mid + sw / 2 + 0.06, h - 0.5, INK)
        c.rect(mid - sw / 2, h - 1.34, mid + sw / 2, h - 0.56, sign_ground)
        return c.text(words, mid - sw / 2 + 0.04, h - 1.3, mid + sw / 2 - 0.04, h - 0.6, sign_letters)
    return draw


SIGNS = {   # id: (words, w, h, ground, letters)
    "sign-tea": ("TEA ROOM", 4.0, 0.8, "#6e865f", "#f6f0dc"),
    "sign-store": ("GENERAL STORE", 5.2, 0.8, "#7f2a21", "#f6f0dc"),
    "sign-hardware": ("HARDWARE", 3.4, 0.7, "#2e416b", "#f6f0dc"),
    "sign-boots": ("BOOTS", 2.4, 0.7, "#c99632", "#2b2622"),
    "sign-square-deal": ("SQUARE DEAL CO", 2.6, 0.6, "#e8dfc1", "#1f2c4d"),
}
SHOPS = {   # id: (front width, front height, body depth, eaves, paint finish, its paint as seen, line, sign)
    "store": (6.0, 6.2, 6.0, 3.4, "cream", "#e8dfc1", "#b3a684", "sign-store"),
    "hardware": (6.0, 5.8, 6.0, 3.4, "navy", "#40598c", "#2e416b", "sign-hardware"),
    "boots": (5.0, 5.6, 5.5, 3.3, "oxblood", "#a03b2f", "#7f2a21", "sign-boots"),
}


def pictures():
    P = {k: (w, h, sign(words, g, l)) for k, (words, w, h, g, l) in SIGNS.items()}
    P["menu"] = (0.8, 1.0, menu)
    P["teapot-sign"] = (0.9, 0.7, teapot_sign)
    for sid, (w, h, d, eaves, fin, col, line, sg) in SHOPS.items():
        words, _, _, g, l = SIGNS[sg]
        P["front-" + sid] = (w, h, facade(col, line, "#f6f0dc", words, g, l))
    return P


# ---------- the recipes ----------
def recipes():
    R = {}
    # the street's own boardwalk sections are made by carpentry/make_street.py (their lengths are the layout's); here,
    # the samples for question 1 (plank scaling) and 2 (moire): 5, 10, 20 and 40 m, four ways
    for L in (5, 10, 20, 40):
        for way in ("boards", "seams", "naive", "flat"):
            R["bw-%s-%d" % (way, L)] = boardwalk(L, way=way)
    R["bw-boards-wide-20"] = boardwalk(20, way="boards", plank=0.3, name="Boardwalk, 20 m, a board a plank, planks 0.3 m wide")
    for sid, (w, h, d, eaves, fin, col, line, sg) in SHOPS.items():
        words, sw, sh, g, l = SIGNS[sg]
        R["shop-%s-boards" % sid] = shop(w, d, eaves, 1.4, h, fin, "boards", sign=(sg, sw, sh), name="Shop: " + words.title())
        R["shop-%s-card" % sid] = shop(w, d, eaves, 1.4, h, fin, "card", picture="front-" + sid, name="Shop: " + words.title())
        R["front-%s-boards" % sid] = front_only(w, h, fin, "boards", sign=(sg, sw, sh), name="False front: " + words.title())
        R["front-%s-card" % sid] = front_only(w, h, fin, "card", picture="front-" + sid, name="False front: " + words.title())
    R["awning-store"] = awning(5.8, stripes=("cream", "oxblood"))
    R["awning-hardware"] = awning(5.8, stripes=("cream", "sage"))
    R["awning-boots"] = awning(4.8, stripes=("cream", "mustard"))
    R["tea-front"] = tea_front()
    R["tea-awning"] = awning(5.6, stripes=("cream", "sage"))
    R["counter"] = counter()
    R["bread-board"] = bread_board()
    R["loaf-basket"] = loaf_basket()
    R["tea-caddies"] = tea_caddies()
    R["teapot-shelves"] = teapot_shelves()
    R["cup-rack"] = cup_rack()
    R["stove"] = stove()
    R["kettle"] = kettle()
    R["big-table"] = big_table()
    R["big-bench"] = big_bench()
    R["small-table"] = small_table()
    R["stool"] = stool()
    R["window-seat"] = window_seat()
    R["sun-bench"] = sun_bench()
    R["menu-board"] = menu_board()
    R["hitching-rail"] = hitching_rail()
    R["water-trough"] = water_trough()
    R["lamp-post"] = lamp_post()
    R["crossing"] = crossing()
    R["framed-front"] = framed_front()
    R["troll-standin"] = troll_standin()
    R["lizardkin-standin"] = lizardkin_standin()
    # question 4: one cup, one teapot, and a tray of twelve, near and far
    R["teacup"] = {"name": "A teacup on its saucer", "species": "china", "w": 0.13, "d": 0.13, "h": 0.08, "parts": teacup("blue")}
    R["teapot"] = {"name": "A teapot", "species": "china", "w": 0.4, "d": 0.22, "h": 0.22, "parts": teapot("rose")}
    R["cups-tray"] = cups_tray()
    R["cups-tray-far"] = {**cups_tray(far=True), "far_of": "cups-tray"}
    R["cups-tray-plain"] = {**cups_tray(sides=4, saucer=False), "name": "Tray of 12 teacups (4 sides, no saucers)"}
    for k, (cups, tea) in enumerate(((2, True), (4, True), (3, False))):   # what stands on each small table: cups, a pot
        parts = [p for i in range(cups) for p in moved(teacup(GLAZES[(i + k) % 4]), -0.2 + 0.4 * (i % 2), 0, -0.18 + 0.36 * (i // 2))]
        if tea:
            parts += moved(teapot(GLAZES[k % 4]), 0, 0, 0)
        R["table-set-%d" % k] = {"name": "On a small table: %d cups%s" % (cups, " and a pot" if tea else ""), "species": "china", "w": 0.6, "d": 0.5, "h": 0.22, "parts": parts}
    R["troll-set"] = {"name": "On the troll's table: his cup and two guests'", "species": "china", "w": 1.4, "d": 0.6, "h": 0.22,
                      "parts": moved(teacup("rose"), -0.5, 0, 0) + moved(teacup("blue"), 0.2, 0, 0.12) + moved(teacup("sage"), 0.5, 0, 0.12) + moved(teapot("mustard"), -0.05, 0, -0.1)}
    return R


if __name__ == "__main__":
    from joinery import triangles  # noqa: E402
    for k, r in recipes().items():
        print("%-22s %6d triangles, %3d parts  %s" % (k, triangles(r), len(r["parts"]), r["name"]))
    P = pictures()
    meta = paint.build("street", P)
    paint.contact("street", P)
    print("PAINT street: %d pictures at %d sizes, a sheet of %d by %d, %.2f MB in memory, %.0f KB to fetch" % (len(P), len(meta["levels"]), meta["sheet"][0], meta["sheet"][1], meta["memory_mb"], meta["png_bytes"] / 1e3))
    for pid, m in meta["pictures"].items():
        print("  %-18s %s" % (pid, ", ".join("%s: %dx%d %s" % (L, s["texels"][0], s["texels"][1], s["lettering"] or "") for L, s in m["sizes"].items())))
