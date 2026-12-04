"""Pixel-art pictures for flat faces: signboards and painted false fronts. Free: the standard library alone, no Codex, no TRELLIS.

    (imported by carpentry/street.py, which says what each picture is; `python3 carpentry/street.py` writes the sheet)

TRELLIS scrambles lettering (the what-translates rules), so a sign is never a mesh: it is a picture on one quad
(gallery/cottage-wood.js, the `picture` part). The picture is not one image scaled. It is drawn again at each size the
camera rests at (8, 12, 16, 24, 32 and 48 pixels a metre; 64 and 96 are 32 and 48 doubled), one texel a screen pixel.
A wall square to the site is seen from a 45 degree corner, 30 degrees up, so a metre of it is 0.707 of a metre across
the screen and 0.866 up. Drawn at those densities, the shader's nearest texel is one screen pixel, and the lettering
stays whole.

A picture is described in metres, from its bottom-left corner as seen from in front:

    fill(colour)                       the ground
    rect(x0, y0, x1, y1, colour)       a block, snapped to whole texels (never under one)
    frame(x0, y0, x1, y1, colour)      a one-texel outline
    lines(x0, y0, x1, y1, every, colour)
                                       weatherboard: a one-texel line every `every` metres up, but never closer than
                                       four texels; where they would be, only every second (or third) is drawn
    text(words, x0, y0, x1, y1, colour)
                                       lettering, centred in the box: a 5 by 7 font where the box is 9 texels tall,
                                       3 by 5 where it is 6, and where it is less, one block a word (a sign seen too
                                       far off to read is a band of marks, which is what a pixel artist draws)

Out: cottage/paint/<name>.png (the sheet) and <name>.json (the pictures, their sizes, where each starts). The first
rows of the sheet say where each picture at each size starts, two texels an entry, so the shader finds it.
"""
import json
import math
import os

import struct
import zlib


class Img:
    """An RGBA picture in memory, written as a PNG with the standard library alone (no Pillow)."""

    def __init__(self, w, h, colour=(0, 0, 0, 0)):
        self.width, self.height = w, h
        self.data = bytearray(bytes(colour) * (w * h))

    def set(self, x, y, c):
        o = (y * self.width + x) * 4
        self.data[o:o + 4] = bytes(c)

    def get(self, x, y):
        o = (y * self.width + x) * 4
        return tuple(self.data[o:o + 4])

    def paste(self, other, at, over=False):
        x0, y0 = at
        for y in range(other.height):
            for x in range(other.width):
                c = other.get(x, y)
                if over and c[3] == 0:
                    continue
                self.set(x0 + x, y0 + y, c)

    def scaled(self, k):
        out = Img(self.width * k, self.height * k)
        for y in range(self.height):
            row = b"".join(bytes(self.get(x, y)) * k for x in range(self.width))
            for j in range(k):
                o = ((y * k + j) * out.width) * 4
                out.data[o:o + len(row)] = row
        return out

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.data[y * self.width * 4:(y + 1) * self.width * 4]) for y in range(self.height))
        chunk = lambda tag, body: struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        open(path, "wb").write(png)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "cottage", "paint")
LEVELS = [8, 12, 16, 24, 32, 48]
SLOTS = 8                      # sizes a picture may have (gallery/cottage-wood.js PAINT_LEVELS)
ACROSS, UP = 0.70710678, 0.8660254

F3 = {k: v.replace(" ", "") for k, v in {  # 3 by 5, a row of three a space
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##", "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###",
    "F": "### #.. ##. #.. #..", "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "### .#. .#. .#. ###", "J": "..# ..# ..# #.# .#.",
    "K": "#.# #.# ##. #.# #.#", "L": "#.. #.. #.. #.. ###", "M": "#.# ### ### #.# #.#", "N": "##. #.# #.# #.# #.#", "O": ".#. #.# #.# #.# .#.",
    "P": "##. #.# ##. #.. #..", "Q": ".#. #.# #.# ### .##", "R": "##. #.# ##. #.# #.#", "S": ".## #.. .#. ..# ##.", "T": "### .#. .#. .#. .#.",
    "U": "#.# #.# #.# #.# ###", "V": "#.# #.# #.# .#. .#.", "W": "#.# #.# ### ### #.#", "X": "#.# #.# .#. #.# #.#", "Y": "#.# #.# .#. .#. .#.",
    "Z": "### ..# .#. #.. ###", "&": ".#. #.# .#. #.# .##", ".": "... ... ... ... .#.", "'": ".#. .#. ... ... ...", "-": "... ... ### ... ...",
    " ": "... ... ... ... ...",
}.items()}
F5 = {  # 5 by 7
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"], "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."], "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"], "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"], "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."], "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"], "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"], "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."], "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"], "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."], "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."], "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."], "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."], "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"], ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."], "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    " ": ["....."] * 7,
}


def rgba(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)


class Canvas:
    """One picture at one size: metres in, whole texels out."""

    def __init__(self, w_m, h_m, ppm):
        self.L, self.du, self.dv = ppm, ppm * ACROSS, ppm * UP
        self.w_m, self.h_m = w_m, h_m
        self.W, self.H = max(1, int(math.floor(w_m * self.du + 0.5))), max(1, int(math.floor(h_m * self.dv + 0.5)))
        self.im = Img(self.W, self.H)

    def cx(self, x):
        return max(0, min(self.W, int(round(x * self.du))))

    def cy(self, y):
        return max(0, min(self.H, int(round(y * self.dv))))

    def put(self, i, j, c):   # j counted up from the bottom
        if 0 <= i < self.W and 0 <= j < self.H:
            self.im.set(i, self.H - 1 - j, c)

    def fill(self, colour):
        self.rect(0, 0, self.w_m, self.h_m, colour)

    def rect(self, x0, y0, x1, y1, colour):
        c = rgba(colour) if colour else (0, 0, 0, 0)
        i0, i1, j0, j1 = self.cx(x0), self.cx(x1), self.cy(y0), self.cy(y1)
        i1, j1 = max(i1, i0 + 1), max(j1, j0 + 1)
        for i in range(i0, i1):
            for j in range(j0, j1):
                self.put(i, j, c)
        return i0, j0, i1, j1

    def frame(self, x0, y0, x1, y1, colour):
        c = rgba(colour)
        i0, i1, j0, j1 = self.cx(x0), max(self.cx(x1), self.cx(x0) + 1), self.cy(y0), max(self.cy(y1), self.cy(y0) + 1)
        for i in range(i0, i1):
            self.put(i, j0, c), self.put(i, j1 - 1, c)
        for j in range(j0, j1):
            self.put(i0, j, c), self.put(i1 - 1, j, c)

    def lines(self, x0, y0, x1, y1, every, colour):
        """Weatherboard: a line every `every` metres up, never under four texels apart."""
        k = max(1, math.ceil(4 / (every * self.dv)))
        c = rgba(colour)
        i0, i1 = self.cx(x0), self.cx(x1)
        y = y0 + every * k
        while y < y1 - 1e-6:
            j = self.cy(y)
            for i in range(i0, i1):
                self.put(i, j, c)
            y += every * k

    def text(self, words, x0, y0, x1, y1, colour, shadow=None):
        i0, i1, j0, j1 = self.cx(x0), self.cx(x1), self.cy(y0), self.cy(y1)
        bw, bh = i1 - i0, j1 - j0
        c = rgba(colour)
        for font, gw, gh in ((F5, 5, 7), (F3, 3, 5)):
            need = len(words) * (gw + 1) - 1
            if bh >= gh + 2 and need <= bw:
                ox, oy = i0 + (bw - need) // 2, j0 + (bh - gh) // 2
                for n, ch in enumerate(words.upper()):
                    rows = font.get(ch, font[" "])
                    if isinstance(rows, str):
                        rows = [rows[r * gw:(r + 1) * gw] for r in range(gh)]
                    for r in range(gh):
                        for q in range(gw):
                            if rows[r][q] == "#":
                                if shadow:
                                    self.put(ox + n * (gw + 1) + q + 1, oy + gh - 1 - r - 1, rgba(shadow))
                                self.put(ox + n * (gw + 1) + q, oy + gh - 1 - r, c)
                return "%dx%d" % (gw, gh)
        # too small to read: one mark a word, as a pixel artist draws a far sign
        if bh >= 1 and bw >= 3:
            ws = words.split()
            total = sum(len(w) for w in ws) + len(ws) - 1
            k = bw / max(1, total + 2)
            jm = j0 + bh // 2
            at = k
            for w in ws:
                a, b = int(round(i0 + at)), int(round(i0 + at + len(w) * k)) - 1
                for i in range(a, max(a + 1, b)):
                    self.put(i, jm, c)
                at += (len(w) + 1) * k
            return "marks"
        return "none"


def build(name, pictures, levels=LEVELS, width=1024):
    """Draw every picture at every size, pack them on one sheet, and write it. `pictures`: {id: (w_m, h_m, draw)}."""
    os.makedirs(OUT, exist_ok=True)
    cells, meta = [], {"about": __doc__.split("\n\n")[1].strip(), "levels": levels, "across": ACROSS, "up": UP, "pictures": {}}
    for index, (pid, (w_m, h_m, draw)) in enumerate(pictures.items()):
        meta["pictures"][pid] = {"index": index, "w": w_m, "h": h_m, "sizes": {}}
        for li, L in enumerate(levels):
            cv = Canvas(w_m, h_m, L)
            said = draw(cv)
            cells.append((index, li, L, cv))
            meta["pictures"][pid]["sizes"][str(L)] = {"texels": [cv.W, cv.H], "lettering": said or None}
    header_rows = math.ceil(len(pictures) * SLOTS * 2 / width)
    # shelves, tallest first
    order = sorted(cells, key=lambda c: -c[3].H)
    x, y, row, at = 0, header_rows + 1, 0, {}
    for index, li, L, cv in order:
        if x + cv.W + 1 > width:
            x, y, row = 0, y + row + 1, 0
        at[(index, li)] = (x, y)
        x += cv.W + 1
        row = max(row, cv.H)
    height = y + row + 1
    sheet = Img(width, height)
    for (index, li), (x0, y0) in at.items():
        k = (index * SLOTS + li) * 2
        sheet.set(k % width, k // width, (x0 & 255, x0 >> 8, 0, 255))
        sheet.set((k + 1) % width, (k + 1) // width, (y0 & 255, y0 >> 8, 0, 255))
    for index, li, L, cv in cells:
        sheet.paste(cv.im, at[(index, li)])
    path = os.path.join(OUT, name + ".png")
    sheet.save(path)
    meta["sheet"] = [width, height]
    meta["memory_mb"] = round(width * height * 4 / 1e6, 3)
    meta["png_bytes"] = os.path.getsize(path)
    json.dump(meta, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    return meta


def contact(name, pictures, levels=LEVELS, scale=4):
    """Every picture at every size, side by side and blown up, to look at (cottage/paint/<name>-sheet.png)."""
    cols = []
    for pid, (w_m, h_m, draw) in pictures.items():
        row = []
        for L in levels:
            cv = Canvas(w_m, h_m, L)
            draw(cv)
            row.append(cv.im.scaled(scale))
        cols.append(row)
    W = max(sum(im.width + 8 for im in row) for row in cols) + 8
    H = sum(max(im.height for im in row) + 8 for row in cols) + 8
    out = Img(W, H, (120, 120, 120, 255))
    y = 8
    for row in cols:
        x = 8
        for im in row:
            out.paste(im, (x, y), over=True)
            x += im.width + 8
        y += max(im.height for im in row) + 8
    out.save(os.path.join(OUT, name + "-sheet.png"))
