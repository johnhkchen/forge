"""A figure's sheet of cards in its own colours, to look at. Free.

    python3 scripts/resort/preview_cards.py WHO OUT.png [--ground 8fa58c] [--cards DIR]
        the whole sheet
    python3 scripts/resort/preview_cards.py WHO OUT.png --anim paint,hand [--view 0] [--head] [--scale 3] [--before DIR]
        the frames of those poses in a row each (--head: only the head, close up); with --before, the same poses
        from an older set of sheets are put above each row, so a change can be seen side by side

Also a module: `strip(cards, who, anim, view, head)` gives one row of frames as (width, height, rgb bytes), and
`stack`, `beside` and `save` put rows together and write them (through ffmpeg; this Mac has no Pillow).
"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARDS = os.path.join(REPO, "resort", "cards")
GROUND = "8fa58c"


def load(cards, who):
    meta = json.load(open(os.path.join(cards, who + ".json")))
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(cards, who + ".png"), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return meta, raw


def colours(meta, ground=GROUND):
    pal = [bytes.fromhex(ground)] + [bytes.fromhex(c[1:]) for c in meta["palette"][1:]]
    return pal + [b"\xff\x00\xff"] * (256 - len(pal))


def cells(meta, raw, anim, view):
    """The frames of one pose from one side: a list of lists of rows (bytes, one a pixel)."""
    (cw, ch), (w, _), cols, a = meta["cell"], meta["sheet"], meta["cols"], meta["anims"][anim]
    out = []
    for k in range(a["frames"]):
        fi = view * meta["frames"] + a["col"] + k
        x, y = (fi % cols) * cw, (fi // cols) * ch
        out.append([raw[(y + j) * w + x:(y + j) * w + x + cw] for j in range(ch)])
    return out


def strip(cards, who, anim, view=0, head=False, ground=GROUND, gap=4, only=None):
    """One pose's frames in a row (or just the frames numbered in `only`): (width, height, rgb)."""
    meta, raw = load(cards, who)
    if anim not in meta["anims"]:
        return None
    frames, pal = cells(meta, raw, anim, view), colours(meta, ground)
    if only is not None:
        frames = [frames[k % len(frames)] for k in only]
    cw, ch = meta["cell"]
    x0, x1, y0, y1 = 0, cw, 0, ch
    if head:   # from the top of the figure down a third of it, and as wide as the figure is there
        tops = [next((j for j, row in enumerate(f) if any(row)), ch) for f in frames]
        y0 = max(0, min(tops) - 3)
        y1 = min(ch, y0 + int(meta["height_m"] * meta["ppm"] * 0.4))
        xs = [i for f in frames for row in f[y0:y1] for i, v in enumerate(row) if v]
        x0, x1 = max(0, min(xs) - 3), min(cw, max(xs) + 4)
    back = bytes.fromhex(ground)
    rows = []
    for j in range(y0, y1):
        line = bytearray()
        for n, f in enumerate(frames):
            if n:
                line += back * gap
            line += b"".join(pal[v] for v in f[j][x0:x1])
        rows.append(bytes(line))
    return len(rows[0]) // 3, len(rows), b"".join(rows)


def pad(img, w, h, ground=GROUND):
    iw, ih, rgb = img
    back = bytes.fromhex(ground)
    rows = [rgb[j * iw * 3:(j + 1) * iw * 3] + back * (w - iw) for j in range(ih)] + [back * w] * (h - ih)
    return w, h, b"".join(rows)


def stack(imgs, ground=GROUND, gap=6):
    """One above the other."""
    imgs = [i for i in imgs if i]
    w = max(i[0] for i in imgs)
    back = bytes.fromhex(ground)
    out, h = [], 0
    for n, img in enumerate(imgs):
        if n:
            out.append(back * w * gap); h += gap
        out.append(pad(img, w, img[1], ground)[2]); h += img[1]
    return w, h, b"".join(out)


def beside(imgs, ground=GROUND, gap=10):
    """Side by side."""
    imgs = [i for i in imgs if i]
    h = max(i[1] for i in imgs)
    imgs = [pad(i, i[0], h, ground) for i in imgs]
    back = bytes.fromhex(ground)
    rows = []
    for j in range(h):
        rows.append((back * gap).join(i[2][j * i[0] * 3:(j + 1) * i[0] * 3] for i in imgs))
    return len(rows[0]) // 3, h, b"".join(rows)


def clip(cards, who, anim, out, view=0, scale=3, ground=GROUND):
    """One pose as a short looping picture (a .gif), at the pace the resort plays it."""
    meta, raw = load(cards, who)
    a = meta["anims"][anim]
    frames, pal = cells(meta, raw, anim, view), colours(meta, ground)
    cw, ch = meta["cell"]
    rgb = b"".join(b"".join(pal[v] for v in row) for f in frames for row in f)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (cw, ch), "-r", "%.3f" % (a["frames"] / (a["seconds"] or 1)), "-i", "-",
                    "-vf", "scale=iw*%d:ih*%d:flags=neighbor,split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none" % (scale, scale), "-loop", "0", out], input=rgb, check=True)
    return out


def save(img, out, scale=1):
    w, h, rgb = img
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    grow = ["-vf", "scale=iw*%d:ih*%d:flags=neighbor" % (scale, scale)] if scale != 1 else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-"] + grow + ["-frames:v", "1", "-update", "1", out], input=rgb, check=True)
    return out


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    who, out = args[0], args[1]
    ground, cards = opt("--ground", GROUND), opt("--cards", CARDS)
    if "--anim" not in args:
        meta, raw = load(cards, who)
        pal = colours(meta, ground)
        w, h = meta["sheet"]
        save((w, h, b"".join(pal[i] for i in raw)), out)
        print(f"PREVIEW {out} ({w} by {h})")
        return
    rows = []
    for anim in opt("--anim", "").split(","):
        for folder in ([opt("--before", "")] if "--before" in args else []) + [cards]:
            rows.append(strip(folder, who, anim, int(opt("--view", "0")), "--head" in args, ground))
    img = stack(rows, ground)
    save(img, out, int(opt("--scale", "2")))
    print(f"PREVIEW {out} ({img[0]} by {img[1]})")


if __name__ == "__main__":
    main()
