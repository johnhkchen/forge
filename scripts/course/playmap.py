"""Is a TRELLIS mesh of a hole a level, or only scenery? Read off its heightfield.

    uv run --with numpy --with pillow --with scipy python scripts/course/playmap.py <folder>

<folder> holds field.npz (scan.py: height and colour ray-cast straight down).
The mesh has no scale of its own, so the hole's longest side is called HOLE_M
metres and everything below is in those metres.

Writes:
    play.json   where the tee and cup are, how flat the green is, whether a ball
                and a small walking toon can get from the tee to the cup, where
                goals could sit
    putt.png    the ground by kind (green, fairway, water, mud, out of bounds),
                tee, cup, and putts rolled across the heightfield
    walk.png    where a small toon can walk from the tee, slopes, edges, dead
                spots, and 4-6 goals

Kinds of ground come from colour alone (the picture was drawn colour-coded so
this would work); slopes and drops come from height alone.
"""

from __future__ import annotations

import colorsys
import heapq
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HOLE_M = 8.0  # the hole's longest side, by decree
BALL_R = 0.0213
TOON_R = 0.10  # a small toon's footprint radius
TOON_SLOPE = 35.0  # degrees it can walk up
TOON_STEP = 0.07  # metres it can step up or down without a jump
ROLL_SLOPE = 30.0  # steeper than this is a wall to a ball
TOON_JUMP = 0.35  # metres up or down in one jump
JUMP_REACH = 0.3  # metres across in one jump
EDGE_DROP = 0.25  # a walkable cell this far above ground nearby is an edge
G = 9.81

VOID, WATER, FAIRWAY, GREEN, TEE, MUD, ROUGH, PROP, CUP = range(9)
NAMES = ["out of bounds", "water", "fairway", "green", "tee", "mud / sand", "other grass", "prop", "cup"]
COLOURS = {
    VOID: (236, 232, 224), WATER: (58, 132, 222), FAIRWAY: (120, 200, 90), GREEN: (40, 160, 70),
    TEE: (220, 50, 50), MUD: (176, 124, 84), ROUGH: (170, 190, 110), PROP: (150, 150, 150), CUP: (20, 20, 20),
}
TIERS = [(150, 215, 130), (120, 205, 190), (130, 180, 225), (160, 160, 230), (185, 150, 225)]  # walked, then 1, 2, 3, 4+ jumps


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def classify(rgb, hit):
    """Kind of ground by colour only. Returns the first pass: water, felt, red, earth, white, dark."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    v = mx
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    water = hit & (h > 0.5) & (h < 0.72) & (s > 0.4) & (v > 0.25)
    felt = hit & (h > 0.2) & (h < 0.45) & (s > 0.4) & (v > 0.25)
    red = hit & ((h < 0.035) | (h > 0.94)) & (s > 0.6) & (v > 0.4)
    white = hit & (s < 0.3) & (v > 0.5)
    dark = hit & (v < 0.22)
    earth = hit & (h >= 0.035) & (h <= 0.2) & (s > 0.25) & ~dark
    return water, felt, red, white, dark, earth


def biggest(mask):
    lab, n = ndi.label(mask)
    if n == 0:
        return np.zeros_like(mask), 0
    sizes = ndi.sum(mask, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    return lab == k, int(sizes[k - 1])


def dijkstra(passable, cost, start):
    """Shortest walk from start over passable cells (8 neighbours). Returns distance in cells and parents."""
    n = passable.shape[0]
    dist = np.full(passable.shape, np.inf)
    parent = np.full(passable.shape + (2,), -1, np.int32)
    dist[start] = 0
    heap = [(0.0, start)]
    steps = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
    while heap:
        d, (r, c) = heapq.heappop(heap)
        if d > dist[r, c]:
            continue
        for dr, dc, w in steps:
            rr, cc = r + dr, c + dc
            if 0 <= rr < n and 0 <= cc < n and passable[rr, cc] and abs(cost[rr, cc] - cost[r, c]) <= TOON_STEP * w:
                nd = d + w
                if nd < dist[rr, cc]:
                    dist[rr, cc] = nd
                    parent[rr, cc] = (r, c)
                    heapq.heappush(heap, (nd, (rr, cc)))
    return dist, parent


def path_to(parent, cell):
    out = [cell]
    while parent[out[-1]][0] >= 0:
        out.append(tuple(int(x) for x in parent[out[-1]]))
    return out[::-1]


def roll(height_m, kind, cell, tee, cup, cup_r, all_round=False):
    """Putts from the tee, a fan of directions and strengths, on the smoothed heightfield. Point ball, rolling
    friction, gravity along the slope; water and the edge stop it. Returns each putt's fate and track."""
    hs = ndi.gaussian_filter(np.where(np.isnan(height_m), np.nanmin(height_m), height_m), 1.0)
    gy, gx = np.gradient(hs, cell)  # per metre, along rows then columns
    limit = math.tan(math.radians(75))
    gx, gy = np.clip(gx, -limit, limit), np.clip(gy, -limit, limit)
    aim = math.atan2(cup[0] - tee[0], cup[1] - tee[1])  # in (row, col) space
    angles = aim + np.radians(np.arange(-180, 180, 4.0) if all_round else np.arange(-45, 46, 1.5))
    speeds = np.arange(1.0, 6.01, 0.2)
    A, S = np.meshgrid(angles, speeds)
    A, S = A.ravel(), S.ravel()
    pos = np.tile(np.array(tee, float), (len(A), 1))  # row, col in cells
    vel = np.stack([np.sin(A) * S, np.cos(A) * S], axis=1)  # m/s along rows, cols
    fate = np.zeros(len(A), int)  # 0 rolling, 1 holed, 2 water, 3 out, 4 at rest
    closest = np.full(len(A), np.inf)
    tracks = [pos.copy()]
    dt = 0.004
    n = hs.shape[0]
    for step in range(int(14 / dt)):
        live = fate == 0
        if not live.any():
            break
        rc = pos[live]
        ri = np.clip(np.round(rc[:, 0]).astype(int), 0, n - 1)
        ci = np.clip(np.round(rc[:, 1]).astype(int), 0, n - 1)
        k = kind[ri, ci]
        v = vel[live]
        speed = np.linalg.norm(v, axis=1)
        mu = np.where((k == FAIRWAY) | (k == GREEN) | (k == TEE) | (k == CUP), 0.07, 0.3)
        slope = np.stack([gy[ri, ci], gx[ri, ci]], axis=1)
        acc = -(5 / 7) * G * slope - (mu * G)[:, None] * v / np.maximum(speed, 1e-6)[:, None]
        v2 = v + acc * dt
        stopped = (speed < 0.05) & (np.linalg.norm(slope, axis=1) * 5 / 7 < mu)
        v2[stopped] = 0
        p2 = rc + v2 * dt / cell
        r2 = np.clip(np.round(p2[:, 0]).astype(int), 0, n - 1)
        c2 = np.clip(np.round(p2[:, 1]).astype(int), 0, n - 1)
        wall = (hs[r2, c2] - hs[ri, ci]) > BALL_R  # a step taller than half the ball in one cell: bounce off it
        if wall.any():
            up = np.stack([gy[r2, c2], gx[r2, c2]], axis=1)[wall]
            up = up / np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-6)
            vw = v2[wall]
            vw = (vw - 2 * (vw * up).sum(axis=1, keepdims=True) * up) * 0.5
            v2[wall] = vw
            p2[wall] = rc[wall]
        d_cup = np.hypot(p2[:, 0] - cup[0], p2[:, 1] - cup[1]) * cell
        idx = np.flatnonzero(live)
        closest[idx] = np.minimum(closest[idx], d_cup)
        new = np.zeros(len(idx), int)
        new[stopped] = 4
        new[(k == WATER)] = 2
        off = (k == VOID) | (p2[:, 0] < 0) | (p2[:, 0] > n - 1) | (p2[:, 1] < 0) | (p2[:, 1] > n - 1)
        new[off] = 3
        new[(d_cup < cup_r) & (speed < 1.6)] = 1
        pos[idx], vel[idx], fate[idx] = p2, v2, new
        if step % 12 == 0:
            tracks.append(pos.copy())
    fate[fate == 0] = 4
    return {"angle": np.degrees(A - aim), "speed": S, "fate": fate, "closest": closest, "tracks": np.stack(tracks), "pos": pos}


def main():
    folder = sys.argv[1]
    f = np.load(os.path.join(folder, "field.npz"))
    height, rgb, hit, span, centre = f["height"], f["rgb"], f["hit"], float(f["span"]), f["centre"]
    n = height.shape[0]
    rows, cols = np.nonzero(hit)
    extent = max(rows.max() - rows.min() + 1, cols.max() - cols.min() + 1) * span / n
    k = HOLE_M / extent  # metres per mesh unit
    cell = span * k / n
    hm = (height - np.nanmin(height)) * k
    water, felt, red, white, dark, earth = classify(rgb, hit)
    notes = []
    # The tee: the biggest red patch. The ball drawn on it is part of the mesh, a lump: it is levelled away here,
    # as a game would delete it and put its own ball down.
    tee_mask, tee_cells = biggest(ndi.binary_opening(red, iterations=1))
    if tee_cells:
        tee_mask = ndi.binary_fill_holes(tee_mask)
        tee_h = float(np.median(hm[tee_mask & red]))
        lump = ndi.binary_dilation(tee_mask, iterations=2) & (hm > tee_h + 0.015)
        lump = ndi.binary_dilation(lump, iterations=2) & tee_mask
        if lump.any():
            notes.append(f"the drawn ball is a lump {float(hm[lump].max() - tee_h) * 100:.0f} cm high on the tee: levelled before rolling and walking")
            hm = np.where(lump, tee_h, hm)
    filled = np.where(hit, hm, 0.0)
    smooth = ndi.gaussian_filter(filled, 1.2)
    gy, gx = np.gradient(smooth, cell)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    kind = np.full(hit.shape, PROP, np.uint8)
    kind[~hit] = VOID
    kind[earth] = MUD
    kind[water] = WATER
    kind[felt] = ROUGH

    felt_flat = felt & (slope < ROLL_SLOPE)
    cup, cup_r, cup_depth, cup_found = None, 0.054, 0.0, False
    # A cup is a pit (ground lower than a lid stretched over it) or, failing that, a dark patch.
    lid = ndi.grey_closing(np.where(hit, hm, 0.0), size=2 * int(0.3 / cell) + 1)
    pit = hit & ~water & ((lid - hm) > 0.04)
    cup_by = "nothing"
    best = 0.0
    for how, candidates in (("a pit in the mesh", pit), ("a dark patch", ndi.binary_fill_holes(ndi.binary_closing(dark, iterations=1)))):
      lab, count = ndi.label(candidates)
      for i, sl in enumerate(ndi.find_objects(lab), start=1):
        blob = lab[sl] == i
        area = blob.sum() * cell * cell
        if not (math.pi * 0.03 ** 2 < area < math.pi * 0.45 ** 2):
            continue
        hh, ww = blob.shape
        if max(hh, ww) / max(1, min(hh, ww)) > 2.2 or blob.sum() / (hh * ww) < 0.5:
            continue
        whole = lab == i
        ring = ndi.binary_dilation(whole, iterations=max(3, int(0.25 / cell))) & ~whole
        score = (felt[ring].mean() + white[ring].mean()) * math.sqrt(area)
        if felt[ring].mean() + white[ring].mean() > 0.5 and score > best:
            best = score
            cr, cc = ndi.center_of_mass(whole)
            cup, cup_r, cup_found, cup_by = (cr, cc), math.sqrt(area / math.pi), True, how
            cup_depth = float(np.median(hm[ring & hit]) - np.nanmin(np.where(whole, hm, np.nan)))
            cup_mask = whole
    if tee_cells == 0:
        notes.append("no red tee found: the lowest felt is used")
        low = felt_flat & (hm < np.nanpercentile(hm[felt_flat], 10))
        tee_mask, _ = biggest(low)
    tee = ndi.center_of_mass(tee_mask)
    if not cup_found:
        notes.append("no cup found: the highest flat felt is used")
        high = felt_flat & (hm > np.nanpercentile(hm[felt_flat], 92))
        cup_mask, _ = biggest(high)
        cup = ndi.center_of_mass(cup_mask)
        cup_mask = np.zeros_like(hit)

    # Fairway: felt joined to the tee without a wall. Green: the flat shelf round the cup.
    raw = np.where(hit, hm, -1.0)
    def relief(metres):
        size = 2 * max(1, int(round(metres / 2 / cell))) + 1
        return ndi.maximum_filter(raw, size=size) - ndi.minimum_filter(raw, size=size)
    rollable = hit & ~water & (relief(0.10) <= 0.085) | cup_mask  # about 40 degrees: a ramp, not a wall
    lab, _ = ndi.label(rollable)
    tee_lab = lab[int(round(tee[0])), int(round(tee[1]))]
    cup_ring = ndi.binary_dilation(cup_mask, iterations=4) if cup_found else np.zeros_like(hit)
    cup_ring[int(round(cup[0])), int(round(cup[1]))] = True
    cup_labs = set(np.unique(lab[cup_ring])) - {0}
    fairway = (lab == tee_lab) & (tee_lab > 0)
    putt_joined = bool(tee_lab > 0 and tee_lab in cup_labs)
    # The putting path is the felt of the tee's own shade; other felt is lawn.
    by_tee = ndi.binary_dilation(tee_mask, iterations=int(0.15 / cell)) & felt & ~tee_mask
    if by_tee.sum() > 20:
        shade_tee = np.median(rgb[by_tee], axis=0)
        same = felt & (np.linalg.norm(rgb - shade_tee, axis=2) < 0.13)
        lab_s, _ = ndi.label(ndi.binary_closing(same | tee_mask, iterations=2))
        ids = set(np.unique(lab_s[by_tee | tee_mask])) - {0}
        path = np.isin(lab_s, list(ids)) & felt
    else:
        path = fairway & felt
    kind[path] = FAIRWAY
    about = ndi.binary_dilation(cup_ring, iterations=int(0.25 / cell)) & felt
    rim_h = float(np.median(hm[about])) if about.any() else float(hm[int(cup[0]), int(cup[1])])
    shelf = felt & (np.abs(hm - rim_h) < 0.05) & (slope < 12)
    lab2, _ = ndi.label(shelf | ndi.binary_dilation(cup_ring, iterations=int(0.12 / cell)))
    green = (lab2 == lab2[int(round(cup[0])), int(round(cup[1]))]) & felt
    kind[green] = GREEN
    kind[tee_mask] = TEE
    if cup_found:
        kind[cup_mask] = CUP

    # How flat is the green: left over after the best plane, and how much of it a ball would hold on.
    gr, gc = np.nonzero(ndi.binary_erosion(green, iterations=2))
    flat = {}
    if len(gr) > 50:
        Amat = np.c_[gc * cell, gr * cell, np.ones(len(gr))]
        coef, *_ = np.linalg.lstsq(Amat, hm[gr, gc], rcond=None)
        resid = hm[gr, gc] - Amat @ coef
        flat = {
            "area_m2": round(float(green.sum() * cell * cell), 2),
            "tilt_degrees": round(math.degrees(math.atan(math.hypot(coef[0], coef[1]))), 2),
            "bumps_rms_mm": round(float(resid.std() * 1000), 1),
            "bumps_p95_mm": round(float(np.percentile(np.abs(resid), 95) * 1000), 1),
            "share_under_3_degrees": round(float((slope[gr, gc] < 3).mean()), 2),
            "share_under_8_degrees": round(float((slope[gr, gc] < 8).mean()), 2),
        }

    # Water: is it level and blue?
    lab_w, nw = ndi.label(ndi.binary_erosion(water, iterations=2))
    pools = []
    for i in range(1, nw + 1):
        m = lab_w == i
        if m.sum() * cell * cell < 0.05:
            continue
        pools.append({
            "area_m2": round(float(m.sum() * cell * cell), 2),
            "height_m": round(float(np.median(hm[m])), 3),
            "bumps_rms_mm": round(float(hm[m].std() * 1000), 1),
            "median_slope_degrees": round(float(np.median(slope[m])), 1),
        })

    # Terraces: the levels the flat ground sits on (peaks in the histogram of flat cells' heights).
    flat_cells = hit & (slope < 6) & (kind != PROP)
    hist, edges = np.histogram(hm[flat_cells], bins=np.arange(0, hm[hit].max() + 0.02, 0.02))
    sm = ndi.gaussian_filter1d(hist.astype(float), 2.0)
    levels = [
        round(float(edges[i] + 0.01), 2)
        for i in range(1, len(sm) - 1)
        if sm[i] > sm[i - 1] and sm[i] >= sm[i + 1] and sm[i] * cell * cell > 0.3
    ]

    # A small toon walking from the tee: no water, no slope over TOON_SLOPE, room for its feet.
    stand = hit & ~water & (relief(2 * 0.08) <= TOON_STEP + 0.16 * math.tan(math.radians(TOON_SLOPE)))
    room = stand & ~ndi.binary_dilation(water, iterations=max(1, int(round(0.05 / cell))))
    too_steep = hit & ~water & ~stand
    start = (int(round(tee[0])), int(round(tee[1])))
    if not room[start]:
        rr, cc = np.nonzero(room)
        j = np.argmin((rr - start[0]) ** 2 + (cc - start[1]) ** 2)
        start = (int(rr[j]), int(cc[j]))
    dist, parent = dijkstra(room, smooth, start)
    reach = np.isfinite(dist)
    # With a jump: ground within JUMP_REACH of ground already held and no more than TOON_JUMP above or below it.
    # tier[cell] is how many jumps it takes to get there (0: walked).
    lab_room, _ = ndi.label(room)
    sizes = np.bincount(lab_room.ravel())
    tier = np.where(reach, 0, -1)
    win = 2 * int(JUMP_REACH / cell) + 1
    for jumps in range(1, 12):
        held = tier >= 0
        lo = ndi.minimum_filter(np.where(held, smooth, 1e9), size=win)
        hi = ndi.maximum_filter(np.where(held, smooth, -1e9), size=win)
        cand = room & ~held & (lo <= smooth + TOON_JUMP) & (hi >= smooth - TOON_JUMP)
        ids = [i for i in np.unique(lab_room[cand]) if i and sizes[i] * cell * cell > 0.1]
        if not ids:
            break
        tier[np.isin(lab_room, ids) & ~held] = jumps
    got = tier >= 0
    dead = room & ~got
    local_low = ndi.minimum_filter(np.where(hit, smooth, -1.0), size=2 * int(0.25 / cell) + 1)
    edge = got & ((smooth - local_low) > EDGE_DROP)
    cup_cell = (int(round(cup[0])), int(round(cup[1])))
    cr, cc = np.nonzero(got)
    wr, wc = np.nonzero(reach)
    near = int(np.argmin(np.hypot(cr - cup_cell[0], cc - cup_cell[1])))
    area = lambda m: round(float(m.sum() * cell * cell), 2)
    walk = {
        "standable_m2": area(room),
        "walked_from_tee_m2": area(reach),
        "with_jumps_m2": area(got),
        "dead_spots_m2": area(dead),
        "share_of_top_walked": round(float(reach.sum() / max(1, hit.sum())), 2),
        "share_of_top_with_jumps": round(float(got.sum() / max(1, hit.sum())), 2),
        "edge_m2": area(edge),
        "walking_gets_within_m_of_cup": round(float(np.min(np.hypot(wr - cup_cell[0], wc - cup_cell[1])) * cell), 2),
        "jumps_to_the_green": int(tier[cr[near], cc[near]]) if np.hypot(cr[near] - cup_cell[0], cc[near] - cup_cell[1]) * cell < 0.8 else None,
        "jumping_gets_within_m_of_cup": round(float(np.hypot(cr[near] - cup_cell[0], cc[near] - cup_cell[1]) * cell), 2),
        "most_jumps_needed": int(tier.max()),
        "jump": {"up_or_down_m": TOON_JUMP, "across_m": JUMP_REACH},
    }

    # Goals: places read off the map, each on ground the toon gets to; `jumps` says how many jumps away it is.
    def nearest_got(target, at_least=0.0):
        d = np.hypot(cr - target[0], cc - target[1]) * cell
        d = np.where(d < at_least, np.inf, d)
        j = int(np.argmin(d))
        return (int(cr[j]), int(cc[j])), float(d[j])

    def goal(n, kind_, what, at, **more):
        at = (int(round(at[0])), int(round(at[1])))
        jumps = int(tier[at]) if tier[at] >= 0 else None
        goals.append({"n": n, "kind": kind_, "what": what, "cell": list(at), "jumps": jumps, "ok": jumps is not None, **more})

    goals = []
    spot, d = nearest_got(cup, at_least=cup_r + 0.1)
    goal(1, "the putt", f"tee to cup; a toon stands {d:.2f} m from the cup", spot, subject=[float(cup[0]), float(cup[1])])
    top = np.unravel_index(np.argmax(np.where(got, smooth, -1)), got.shape)
    goal(2, "high point", f"the highest ground a toon gets to, {smooth[top] - smooth[start]:.2f} m above the tee", top)
    away = np.hypot(*(np.indices(got.shape) - np.array(start)[:, None, None])) * (1 + tier.clip(0))
    far = np.unravel_index(np.argmax(np.where(got & ~edge, away, -1)), got.shape)
    goal(3, "hidden thing", f"the far corner, {np.hypot(far[0] - start[0], far[1] - start[1]) * cell:.1f} m from the tee", far)
    # Props by shape: whatever stands 0.3 m or more above the ground round it (a lid pressed down over 1 m).
    stands = filled - ndi.grey_opening(filled, size=2 * int(0.5 / cell) + 1)
    props = hit & (stands > 0.3) & ~ndi.binary_dilation(tee_mask | cup_mask, iterations=int(0.2 / cell))
    lab_p, n_p = ndi.label(ndi.binary_opening(props, iterations=2))
    blobs = []
    for i in range(1, n_p + 1):
        m = lab_p == i
        if 0.03 < m.sum() * cell * cell < 1.2:
            blobs.append((float(np.max(hm[m])), m.sum() * cell * cell, ndi.center_of_mass(m), float(white[m].mean())))
    whites = sorted([q for q in blobs if q[3] > 0.5], key=lambda q: -q[1])
    others = sorted([q for q in blobs if q[3] <= 0.5 and q[1] > 0.15], key=lambda q: -q[0])
    if whites:
        spot, d = nearest_got(whites[0][2], at_least=0.6)
        goal(4, "photograph", f"the biggest pale prop (an egret, a stone), from {d:.2f} m", spot, subject=[float(v) for v in whites[0][2]])
    if others:
        spot, d = nearest_got(others[0][2], at_least=math.sqrt(others[0][1] / math.pi) + 0.1)
        goal(5, "talk to a toon", f"beside the biggest prop (the hut, the stones, the canoe), {d:.2f} m from its middle", spot, subject=[float(v) for v in others[0][2]])
    carry = None
    lab_w2, nw2 = ndi.label(water)
    pool_list = []
    for i in range(1, nw2 + 1):
        m = lab_w2 == i
        if m.sum() * cell * cell > 0.1:
            pool_list.append((float(np.median(hm[m])), ndi.center_of_mass(m)))
    pool_list.sort()
    if len(pool_list) >= 2:
        a_, _ = nearest_got(pool_list[0][1])
        b_, _ = nearest_got(pool_list[-1][1])
        dist_a, parent_a = dijkstra(room, smooth, a_)
        if np.isfinite(dist_a[b_]):
            carry = path_to(parent_a, b_)
            how = f"a {dist_a[b_] * cell:.1f} m walk"
        else:
            carry = [a_, b_]
            how = f"{np.hypot(a_[0] - b_[0], a_[1] - b_[1]) * cell:.1f} m apart, jumps between"
        goal(6, "carry", f"from the lowest water to the highest, climbing {smooth[b_] - smooth[a_]:.2f} m, {how}", b_, **{"from": list(a_)})

    # Putts.
    shots = roll(np.where(hit, hm, np.nan), kind, cell, tee, cup, max(cup_r, 0.054))
    fates = {name: int((shots["fate"] == i).sum()) for i, name in [(1, "holed"), (2, "water"), (3, "out"), (4, "at rest")]}
    order = np.argsort(shots["closest"])

    # A round: stroke after stroke, each the putt that comes to rest nearest the cup by the walking route.
    ar, ac = np.nonzero(room)
    j = int(np.argmin(np.hypot(ar - cup[0], ac - cup[1])))
    cup_side = (int(ar[j]), int(ac[j]))
    to_cup, _ = dijkstra(room, smooth, cup_side)
    played, at, left, strokes = [], tee, np.inf, None
    for n_stroke in range(1, 7):
        sh = shots if n_stroke == 1 else roll(np.where(hit, hm, np.nan), kind, cell, at, cup, max(cup_r, 0.054), all_round=True)
        holed = np.flatnonzero(sh["fate"] == 1)
        if len(holed):
            j = holed[np.argmin(sh["speed"][holed])]
            played.append(sh["tracks"][:, j, :])
            strokes = n_stroke
            break
        rest = np.flatnonzero(sh["fate"] == 4)
        if not len(rest):
            break
        rr_ = np.clip(np.round(sh["pos"][rest, 0]).astype(int), 0, n - 1)
        cc_ = np.clip(np.round(sh["pos"][rest, 1]).astype(int), 0, n - 1)
        d = to_cup[rr_, cc_]
        j = int(np.argmin(d))
        if not np.isfinite(d[j]) or d[j] >= left - 2:
            break
        left, at = float(d[j]), tuple(sh["pos"][rest[j]])
        played.append(sh["tracks"][:, rest[j], :])
    putt_joined = bool(walk["walking_gets_within_m_of_cup"] <= cup_r + 0.2)

    def world(cell_rc):
        r, c = cell_rc
        x = centre[0] - span / 2 + (c + 0.5) * span / n
        y = centre[1] + span / 2 - (r + 0.5) * span / n
        z = float(height[int(round(r)), int(round(c))]) if hit[int(round(r)), int(round(c))] else float(np.nanmax(height))
        return [float(x), float(y), z]

    play = {
        "scale": {"hole_m": HOLE_M, "metres_per_mesh_unit": round(k, 3), "cell_cm": round(cell * 100, 2)},
        "tee_world": world(tee), "cup_world": world(cup), "tee_cell": [float(tee[0]), float(tee[1])], "cup_cell": [float(cup[0]), float(cup[1])],
        "tee_to_cup_m": round(float(np.hypot(tee[0] - cup[0], tee[1] - cup[1]) * cell), 2),
        "climb_m": round(float(smooth[cup_cell] - smooth[start]), 2) if not cup_found else round(float(rim_h - smooth[start]), 2),
        "cup": {"found": cup_found, "by": cup_by, "radius_m": round(cup_r, 3), "depth_in_mesh_m": round(cup_depth, 3)},
        "green": flat,
        "pools": pools,
        "levels_m": levels,
        "ground_m2": {NAMES[i]: round(float((kind == i).sum() * cell * cell), 2) for i in range(1, 9)},
        "putt": {
            "ground_joins_tee_to_cup": putt_joined, "strokes_to_hole_out": strokes,
            "strokes_played": len(played), "left_to_walk_m": None if strokes or not np.isfinite(left) else round(left * cell, 2),
            "putts_tried": int(len(shots["fate"])), **fates,
            "closest_m": round(float(shots["closest"][order[0]]), 3),
            "best": {"angle_degrees": float(shots["angle"][order[0]]), "speed_m_s": float(shots["speed"][order[0]])},
        },
        "walk": walk,
        "goals": goals,
        "notes": notes,
    }
    with open(os.path.join(folder, "play.json"), "w") as out:
        json.dump(play, out, indent=2)

    # Pictures. A hillshade under the colours so the steps show.
    shade = np.clip(0.78 + (gx - gy) * 0.35, 0.45, 1.1)[..., None]
    base = np.zeros(hit.shape + (3,), float)
    for code, colour in COLOURS.items():
        base[kind == code] = colour
    base = np.where(hit[..., None], base * shade, base)
    scale = 1100 // n + 1
    size = n * scale
    LEGEND = 400

    def canvas(img):
        page = Image.new("RGBA", (size, size + LEGEND), (250, 248, 243, 255))
        page.paste(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((size, size), Image.NEAREST), (0, 0))
        return page

    def xy(cell_rc):
        return (cell_rc[1] + 0.5) * scale, (cell_rc[0] + 0.5) * scale

    def marker(d, at, text, fill, r=17):
        x, y = xy(at)
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline="white", width=3)
        d.text((x, y), text, fill="white", anchor="mm", font=font(20))

    def legend(d, rows, title):
        d.text((20, size + 8), title, fill="black", font=font(23))
        for i, (colour, text) in enumerate(rows):
            y = size + 44 + 27 * i
            d.rectangle([20, y, 42, y + 19], fill=colour, outline=(60, 60, 60))
            d.text((52, y - 2), text, fill="black", font=font(19))
        d.line([size - 30 - 1 / cell * scale, size - 24, size - 30, size - 24], fill="black", width=5)
        d.text((size - 30 - 0.5 / cell * scale, size - 50), "1 m", fill="black", anchor="mm", font=font(19))

    # putt.png
    im = canvas(base)
    d = ImageDraw.Draw(im, "RGBA")
    fate_colour = {1: (255, 255, 255, 255), 2: (20, 60, 160, 150), 3: (120, 120, 120, 130), 4: (255, 200, 0, 150)}
    shown = list(order[: 3]) + list(np.flatnonzero(np.abs(shots["angle"]) < 0.1)[::6]) + list(order[40::170][:8])
    for j in shown[::-1]:
        tr = shots["tracks"][:, j, :]
        pts = [xy(p) for p in tr]
        d.line(pts, fill=fate_colour[int(shots["fate"][j])], width=5 if j in order[:1] else 3)
    for i, tr in enumerate(played):
        d.line([xy(q) for q in tr], fill=(255, 255, 255, 255), width=7)
        d.line([xy(q) for q in tr], fill=(20, 20, 20, 255), width=2)
        marker(d, tr[-1], str(i + 1), (90, 90, 90), r=12)
    marker(d, tee, "T", (200, 30, 30))
    marker(d, cup, "C", (0, 0, 0))
    legend(d, [(COLOURS[i], f"{NAMES[i]}  {play['ground_m2'][NAMES[i]]} m2") for i in (GREEN, FAIRWAY, TEE, WATER, MUD, ROUGH, PROP)] + [
        ((255, 255, 255), f"putt holed ({fates['holed']} of {len(shots['fate'])})"), ((20, 60, 160), f"putt in water ({fates['water']})"),
        ((255, 200, 0), f"putt at rest ({fates['at rest']})"), ((120, 120, 120), f"putt off the edge ({fates['out']})"),
    ], "PUTT: ground by colour; a fan of first putts; black-on-white = a round, stroke by stroke"
           + (f": holed in {strokes}" if strokes else f": NOT holed after {len(played)}"))
    im.convert("RGB").save(os.path.join(folder, "putt.png"))

    # walk.png: slope as the base, reach on top.
    grey = np.where(hit[..., None], np.full(hit.shape + (3,), 205.0) * shade, np.array(COLOURS[VOID], float))
    img = grey.copy()
    img[water] = np.array(COLOURS[WATER]) * 0.9
    img[too_steep] = (95, 80, 75)
    for t in range(int(tier.max()), -1, -1):
        m = tier == t
        img[m] = np.array(TIERS[min(t, len(TIERS) - 1)], float) * shade[m]
    img[got & (slope > 15)] = np.array((235, 200, 90.0))
    img[dead] = (200, 120, 200)
    img[edge] = (230, 70, 50)
    im = canvas(img)
    d = ImageDraw.Draw(im, "RGBA")
    if carry:
        d.line([xy(p) for p in (carry[::3] if len(carry) > 2 else carry)], fill=(30, 30, 30, 230), width=4)
    marker(d, tee, "T", (200, 30, 30))
    for goal in goals:
        if "subject" in goal:
            d.line([xy(goal["cell"]), xy(goal["subject"])], fill=(0, 0, 0, 200), width=2)
        if "from" in goal:
            marker(d, goal["from"], "6a", (30, 90, 200))
        marker(d, goal["cell"], str(goal["n"]) + ("b" if "from" in goal else ""), (30, 90, 200) if goal["ok"] else (150, 150, 150))
    legend(d, [
        (TIERS[0], f"a toon walks here from the tee  {walk['walked_from_tee_m2']} m2"),
        (TIERS[1], f"one jump away ({TOON_JUMP} m up or down); bluer = more jumps, up to {walk['most_jumps_needed']}  {round(walk['with_jumps_m2'] - walk['walked_from_tee_m2'], 2)} m2"),
        ((235, 200, 90), "... on a slope of 15 to 35 degrees"),
        ((230, 70, 50), f"edge: a drop of {EDGE_DROP} m or more beside it"),
        ((200, 120, 200), f"dead spot: standable, never reached  {walk['dead_spots_m2']} m2"),
        ((95, 80, 75), "too steep (walls, props)"), (COLOURS[WATER], "water"),
    ] + [((30, 90, 200) if g["ok"] else (150, 150, 150), f"{g['n']} {g['kind']}: {g['what']}" + (f" [{g['jumps']} jump(s)]" if g['jumps'] else "")) for g in goals], "WALK: a small toon from the tee, and goals")
    im.convert("RGB").save(os.path.join(folder, "walk.png"))
    print("PLAY", json.dumps({k: play[k] for k in ("tee_to_cup_m", "climb_m", "cup", "green", "levels_m", "putt", "walk", "notes")}))
    for g in goals:
        print("GOAL", g["n"], g["kind"], "|", g["what"], "| jumps:", g["jumps"])


if __name__ == "__main__":
    main()
