"""The cottage viewer's handheld and its camera controls, in a headless Chrome with real touches and a real mouse. Free.

    python3 scripts/cottage/test_viewer.py [--port 8073] [--level campground] [--shots evidence/viewer] [--gpu]

Uses the gallery on --port. What it shows, at 390x844 (DPR 3), 360x800 (DPR 3), 412x915 (DPR 2.6), a phone on its side
(844x390, DPR 3) and a desktop (1280x800):

  layout    upright, the screen across the top and the controls below fill the phone exactly; on its side the screen
            is in the middle; nothing scrolls either way; every button is 44 px or more; the variants' tab covers nothing
  crisp     each picture pixel is a whole number of device pixels, and the picture starts on a device pixel
  presets   the level opens following the toon at Close; the zoom presets (Board, Plan, Room, Close, Detail, Macro) are whole
            numbers of picture pixels to the metre, sizes the toon's sprite sheet was pictured at
  touch     pinch in and out (gliding, then resting on a preset), a two-finger twist and a two-finger swipe turn a
            quarter (resting on a corner), one finger drags it about (and stops following), a tap on the toon follows
            them again, a double tap zooms in on the spot; no page scroll and no browser zoom while gesturing
  buttons   the pad turns and moves, B and A zoom a preset at a time, the compass puts the view back
  mouse     the wheel zooms, a drag moves it, Q and E turn, + and - zoom, F follows
  remember  the view is kept per level: opened again, it comes back as it was left
"""
import base64
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page, check  # noqa: E402

PHONES = [("390x844", (390, 844, 3, True)), ("360x800", (360, 800, 3, True)), ("412x915", (412, 915, 2.625, True))]
LANDSCAPE = ("844x390", (844, 390, 3, True))
DESKTOP = ("1280x800", (1280, 800, 1, False))
READY = "window.forgeCottage && window.forgeCottage.ready && window.forgeCottage.measured && !!document.querySelector('.cottage-page').rig"
C = "document.querySelector('.cottage-page')"


def js(page, body):
    """Run a body with c (the cottage) and rig in scope; what it returns comes back as JSON."""
    return json.loads(page.value("(() => { const c = %s.cottage, rig = %s.rig; return JSON.stringify((() => { %s })()); })()" % (C, C, body)))


def camera(page):
    return js(page, "return { view: c.state.view, zoom: c.state.zoom, ppm: c.ppm, angle: c.cam.angle ?? null, pan: c.state.pan, focus: c.state.focus, moving: !!rig.anim, presets: rig.presets(), scrollY: window.scrollY, scale: window.visualViewport ? window.visualViewport.scale : 1 };")


def settle(page, seconds=0.7):
    time.sleep(seconds)
    page.until("!%s.rig.anim" % C, 5)


def touches(page, kind, points):
    page.tab.ask("Input.dispatchTouchEvent", type=kind, touchPoints=[{"x": x, "y": y, "id": i, "radiusX": 4, "radiusY": 4} for i, (x, y) in enumerate(points)])


def gesture(page, start, end, steps=12, hold=0.016, mid=None):
    """Fingers from `start` to `end` (lists of points), in steps; `mid(page)` is called half way, fingers still down."""
    touches(page, "touchStart", start)
    for k in range(1, steps + 1):
        f = k / steps
        touches(page, "touchMove", [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for a, b in zip(start, end)])
        time.sleep(hold)
        if mid and k == steps // 2:
            mid(page)
    touches(page, "touchEnd", [])


def tap(page, x, y):
    touches(page, "touchStart", [(x, y)])
    touches(page, "touchEnd", [])


def click(page, x, y):
    for kind in ("mousePressed", "mouseReleased"):
        page.tab.ask("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)


def press_button(page, selector):
    """A real finger or click on the middle of a button."""
    x, y, w, h = page.box(selector)
    (tap if page.phone else click)(page, x + w / 2, y + h / 2)


def key(page, k, code, number):
    page.tab.ask("Input.dispatchKeyEvent", type="keyDown", key=k, code=code, text=k if len(k) == 1 else "", windowsVirtualKeyCode=number, nativeVirtualKeyCode=number)
    page.tab.ask("Input.dispatchKeyEvent", type="keyUp", key=k, code=code, windowsVirtualKeyCode=number, nativeVirtualKeyCode=number)


def screen_box(page):
    return page.box(".cottage-pane")


def toon_point(page):
    """Where the toon is on the screen (CSS px): half way up their sprite."""
    return js(page, """const box = c.canvas.getBoundingClientRect(), w = c.walkers[0], st = w.sim.state();
      const p = new rig.c.camera.position.constructor(st.pos[0], st.pos[1] + w.walker.meta.height_m * 0.5, st.pos[2]).project(c.camera);
      return [box.left + (p.x * 0.5 + 0.5) * box.width, box.top + (0.5 - p.y * 0.5) * box.height];""")


def save_canvas(page, path, data=None):
    data = data or js(page, "c.draw(); return c.canvas.toDataURL('image/png');")
    with open(path, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))


def shot(page, shots, name):
    if shots:
        page.picture(os.path.join(shots, name + ".png"))
        print("    shot  %s" % os.path.join(shots, name + ".png"))


def open_level(page, level, size, phone):
    page.phone = phone
    page.size(*size)
    page.open("#/cottage/%s" % level)
    page.until(READY, 90)
    js(page, "c.set({ sim: false, keepClock: true }); return 1;")   # the day paused: the toon stands still to be tapped
    time.sleep(0.4)


def layout_checks(page, name, size):
    wide, tall, ratio, _ = size
    got = js(page, """const r = c.reading(), box = c.canvas.getBoundingClientRect(), dpr = window.devicePixelRatio, con = document.querySelector('.cottage-console').getBoundingClientRect();
      const buttons = [...document.querySelectorAll('.cottage-btn, .cottage-select-chip, .cottage-back')].filter((b) => b.offsetParent && !b.closest('[hidden]')).map((b) => { const q = b.getBoundingClientRect(); return [b.getAttribute('aria-label') || b.textContent.trim(), Math.round(q.width), Math.round(q.height), q.right, q.bottom, q.left, q.top]; });
      const tab = document.querySelector('.variants-tab'), t = tab && !tab.hidden && !tab.classList.contains('is-hidden') ? tab.getBoundingClientRect() : null;
      return { layout: document.querySelector('.cottage-console').dataset.layout, zoom: r.zoom, pixels: r.pixels, css: [box.left, box.top, box.width, box.height], dpr,
        console: [con.top, con.height], inner: [innerWidth, innerHeight], scrollW: document.documentElement.scrollWidth, scrollY: scrollY, buttons, tab: t && [t.left, t.top, t.right, t.bottom],
        pane: (() => { const p = document.querySelector('.cottage-pane').getBoundingClientRect(); return [p.left, p.top, p.width, p.height]; })() };""")
    dpr = got["dpr"]
    check("%s: the layout is %s" % (name, got["layout"]), got["layout"] == ("landscape" if wide > tall and tall <= 500 else "portrait" if wide < 700 else "wide"), got["layout"])
    check("%s: a whole number of device pixels to each picture pixel (%s)" % (name, got["zoom"]), got["zoom"] == int(got["zoom"]) and got["zoom"] >= 2, got["zoom"])
    x, y, w, h = got["css"]
    check("%s: the picture is exactly %dx%d picture pixels of %d device pixels, nothing scaled by a fraction" % (name, got["pixels"][0], got["pixels"][1], got["zoom"]),
          abs(w * dpr - got["pixels"][0] * got["zoom"]) < 0.05 and abs(h * dpr - got["pixels"][1] * got["zoom"]) < 0.05, (w * dpr, h * dpr, got["pixels"], got["zoom"]))
    check("%s: the picture starts on a device pixel" % name, abs(x * dpr - round(x * dpr)) < 0.05 and abs(y * dpr - round(y * dpr)) < 0.05, (x * dpr, y * dpr))
    check("%s: nothing scrolls sideways" % name, got["scrollW"] <= wide + 1, got["scrollW"])
    if got["layout"] != "wide":
        px, py, pw, ph = got["pane"]
        check("%s: no letterbox: the picture fills its screen to within a picture pixel" % name, pw - w < got["zoom"] / dpr + 0.01 and ph - h < got["zoom"] / dpr + 0.01, (got["pane"], got["css"]))
        check("%s: the handheld fills the phone exactly (%.0f of %d px), from the top" % (name, got["console"][1], tall), abs(got["console"][1] - tall) < 1 and abs(got["console"][0]) < 1, got["console"])
        small = [b for b in got["buttons"] if b[1] < 44 or b[2] < 44]
        check("%s: every button is 44 px or more each way (%d of them)" % (name, len(got["buttons"])), not small and len(got["buttons"]) >= 12, small)
        off = [b for b in got["buttons"] if b[3] > wide + 0.5 or b[4] > tall + 0.5 or b[5] < -0.5 or b[6] < -0.5]
        check("%s: every button is on the screen" % name, not off, off)
        if got["layout"] == "portrait":
            check("%s: upright, the screen goes across the phone and takes the top half or so (%.0f px)" % (name, h), w >= wide - 1 and 0.4 * tall <= h <= 0.62 * tall, (w, h))
        else:
            check("%s: on its side, the screen is in the middle, the whole height" % name, x > 100 and x + w < wide - 100 and h >= tall - 1, got["css"])
        if got["tab"]:
            t = got["tab"]
            over = [b for b in got["buttons"] + [["the picture", 0, 0, x + w, y + h, x, y]] if not (b[3] <= t[0] or b[5] >= t[2] or b[4] <= t[1] or b[6] >= t[3])]
            check("%s: the variants' tab covers no button and none of the picture" % name, not over, over)
    return got


def close_ppm(presets):
    return next(p["ppm"] for p in presets if p["id"] == "close")


def presets_checks(page, name):
    cam = camera(page)
    ids = [p["id"] for p in cam["presets"]]
    check("%s: the presets are Board, Plan, Room, Close, Detail and Macro, closer each time" % name, ids == ["board", "plan", "room", "close", "detail", "macro"] and all(a["ppm"] < b["ppm"] for a, b in zip(cam["presets"], cam["presets"][1:])), cam["presets"])
    sizes = js(page, "return c.walkers[0].walker.sizes;")
    check("%s: each preset is a whole number of pixels to the metre the toon's sheet was pictured at, or past the largest a whole multiple of one (each sprite pixel a block)" % name, all(p["ppm"] == int(p["ppm"]) and (p["ppm"] in sizes or (p["ppm"] > max(sizes) and any(p["ppm"] % z == 0 and p["ppm"] // z <= 4 for z in sizes))) for p in cam["presets"]), (cam["presets"], sizes))
    check("%s: it opens following the toon, at Close" % name, cam["focus"] == "roosevelt" and cam["zoom"] == close_ppm(cam["presets"]) and cam["ppm"] == cam["zoom"], cam)
    dpr = page.value("window.devicePixelRatio")
    zoom = js(page, "return c.zoom;")
    print("    %s: presets %s picture px a metre; on this screen %s device px a metre" % (name, ", ".join("%s %d" % (p["label"], p["ppm"]) for p in cam["presets"]), ", ".join("%s %d" % (p["label"], p["ppm"] * zoom) for p in cam["presets"])))
    return cam["presets"]


def at_rest(cam, presets):
    return cam["angle"] is None and not cam["moving"] and cam["ppm"] in [p["ppm"] for p in presets]


def touch_checks(page, name, shots, presets):
    x, y, w, h = screen_box(page)
    cx, cy = x + w / 2, y + h / 2
    ppms = [p["ppm"] for p in presets]
    before = camera(page)
    # pinch in: two fingers together, half way the zoom is between presets; let go, it rests on one further out
    seen = {}
    def mid_pinch(pg):
        seen["mid"] = camera(pg)
        if shots and name == "390x844":
            save_canvas(pg, os.path.join(shots, "gesture-pinch-mid-1x.png"))
    gesture(page, [(cx - 120, cy), (cx + 120, cy)], [(cx - 45, cy), (cx + 45, cy)], mid=mid_pinch)
    settle(page)
    after = camera(page)
    check("%s: half way through a pinch the zoom follows the fingers, between presets (%.1f)" % (name, seen["mid"]["ppm"]), seen["mid"]["ppm"] not in ppms and seen["mid"]["ppm"] < before["ppm"], seen["mid"]["ppm"])
    check("%s: pinching in, it comes to rest on a preset further out (%d to %d)" % (name, before["ppm"], after["ppm"]), at_rest(after, presets) and after["ppm"] < before["ppm"] and after["zoom"] == after["ppm"], after)
    # pinch out: back closer
    gesture(page, [(cx - 40, cy + 10), (cx + 40, cy - 10)], [(cx - 120, cy + 30), (cx + 120, cy - 30)])
    settle(page)
    again = camera(page)
    check("%s: pinching out, it comes to rest on a preset closer in (%d to %d)" % (name, after["ppm"], again["ppm"]), at_rest(again, presets) and again["ppm"] > after["ppm"], again)
    check("%s: no page scroll and no browser zoom while pinching" % name, again["scrollY"] == 0 and abs(again["scale"] - 1) < 1e-6, (again["scrollY"], again["scale"]))
    # a two-finger twist, clockwise: the place turns clockwise with the fingers, a quarter, and rests on a corner
    v0 = camera(page)["view"]
    r = min(w, h) * 0.22
    def ring(deg):
        a = math.radians(deg)
        return [(cx + r * math.cos(a), cy + r * math.sin(a)), (cx - r * math.cos(a), cy - r * math.sin(a))]
    def mid_twist(pg):
        seen["twist"] = camera(pg)
        if shots and name == "390x844":
            save_canvas(pg, os.path.join(shots, "gesture-twist-mid-1x.png"))
    gesture(page, ring(0), ring(70), steps=14, mid=mid_twist)
    settle(page)
    t = camera(page)
    check("%s: half way through a twist the place turns freely with the fingers (%.2f quarters)" % (name, seen["twist"]["angle"] or 0), seen["twist"]["angle"] is not None and abs(seen["twist"]["angle"] - round(seen["twist"]["angle"])) > 0.02, seen["twist"])
    check("%s: a clockwise twist turns it a quarter (view %d to %d) and it rests on that corner" % (name, v0, t["view"]), t["view"] == (v0 - 1) % 4 and at_rest(t, presets), t)
    # a two-finger swipe to the right: the near side goes right, a quarter the other way
    gesture(page, [(cx - 100, cy - 40), (cx - 100, cy + 40)], [(cx + 60, cy - 40), (cx + 60, cy + 40)], steps=10)
    settle(page)
    s = camera(page)
    check("%s: a two-finger swipe to the right turns it back a quarter (view %d)" % (name, s["view"]), s["view"] == v0 and at_rest(s, presets), s)
    # one finger drags it about, and stops following
    gesture(page, [(cx, cy + 40)], [(cx - 90, cy - 50)], steps=10)
    time.sleep(0.3)
    p = camera(page)
    check("%s: a one-finger drag moves the place and stops following" % name, p["focus"] == "free" and p["scrollY"] == 0, p)
    shot(page, shots, "%s-dragged" % name)
    # a tap on the toon follows them again
    tx, ty = toon_point(page)
    if y < ty < y + h and x < tx < x + w:
        tap(page, tx, ty)
        settle(page)
        f = camera(page)
        check("%s: a tap on the toon follows them again (and glides there)" % name, f["focus"] == "roosevelt" and at_rest(f, presets), f)
    else:
        check("%s: the toon is still on the screen after the drag, to be tapped" % name, False, (tx, ty, x, y, w, h))
    # a double tap zooms in a step on the spot (from Room, to Close)
    js(page, "rig.moveTo({ zoom: rig.presets()[2].ppm }); return 1;")
    settle(page)
    tap(page, cx + 50, cy + 60)
    time.sleep(0.08)
    tap(page, cx + 50, cy + 60)
    settle(page)
    d = camera(page)
    check("%s: a double tap zooms in a step (Room to Close)" % name, d["ppm"] == close_ppm(presets) and at_rest(d, presets), d)
    check("%s: still no page scroll, no browser zoom" % name, d["scrollY"] == 0 and abs(d["scale"] - 1) < 1e-6, (d["scrollY"], d["scale"]))


def button_checks(page, name, presets):
    ppms = [p["ppm"] for p in presets]
    c0 = camera(page)
    press_button(page, '[aria-label="Turn right"]')
    settle(page)
    c1 = camera(page)
    check("%s: Turn right turns a quarter and rests" % name, c1["view"] == (c0["view"] + 1) % 4 and at_rest(c1, presets), c1)
    press_button(page, '[aria-label="Zoom out"]')
    settle(page)
    c2 = camera(page)
    check("%s: B (zoom out) goes one preset further out" % name, ppms.index(c2["ppm"]) == ppms.index(c1["ppm"]) - 1 if c1["ppm"] in ppms and ppms.index(c1["ppm"]) > 0 else True, (c1["ppm"], c2["ppm"]))
    press_button(page, '[aria-label="Zoom in"]')
    settle(page)
    check("%s: A (zoom in) comes back" % name, camera(page)["ppm"] == c1["ppm"], camera(page))
    press_button(page, '[aria-label="Move up"]')
    settle(page)
    m = camera(page)
    check("%s: the pad's arrow moves it (and stops following)" % name, m["focus"] == "free", m)
    press_button(page, '[aria-label="Put the view back"]')
    settle(page, 0.9)
    r = camera(page)
    check("%s: the compass puts the view back: from the south-east, on the toon, at Close" % name, r["view"] == 0 and r["focus"] == "roosevelt" and r["ppm"] == close_ppm(presets) and r["pan"] == [0, 0], r)
    press_button(page, ".cottage-cut")
    time.sleep(0.2)
    check("%s: the cutaway button lifts the next layer (to roofs on)" % name, js(page, "return c.state.peel;") == "roof")
    press_button(page, ".cottage-cut")
    press_button(page, ".cottage-cut")
    press_button(page, ".cottage-menu-chip")
    time.sleep(0.2)
    check("%s: More opens the sheet, inside the phone" % name, not page.value("document.querySelector('.cottage-sheet').hidden"))


def mouse_checks(page, presets, shots):
    ppms = [p["ppm"] for p in presets]
    x, y, w, h = screen_box(page)
    cx, cy = x + w / 2, y + h / 2
    js(page, "rig.moveTo({ zoom: rig.presets()[1].ppm }); return 1;")
    settle(page)
    c0 = camera(page)
    page.tab.ask("Input.dispatchMouseEvent", type="mouseWheel", x=cx, y=cy, deltaX=0, deltaY=-100)
    settle(page)
    c1 = camera(page)
    check("desktop: a wheel notch zooms in one preset", ppms.index(c1["ppm"]) == ppms.index(c0["ppm"]) + 1 and at_rest(c1, presets), (c0["ppm"], c1["ppm"]))
    # a trackpad pinch (the wheel with ctrl held, small steps): follows, then settles on a preset
    for _ in range(8):
        page.tab.ask("Input.dispatchMouseEvent", type="mouseWheel", x=cx, y=cy, deltaX=0, deltaY=6, modifiers=2)
        time.sleep(0.016)
    mid = camera(page)
    settle(page, 0.6)
    c2 = camera(page)
    check("desktop: a trackpad pinch glides (%.1f), then rests on a preset (%d)" % (mid["ppm"], c2["ppm"]), mid["ppm"] not in ppms and at_rest(c2, presets) and c2["ppm"] < c1["ppm"], (mid, c2))
    for kind, at in (("mousePressed", (cx, cy)), ("mouseMoved", (cx + 60, cy + 20)), ("mouseMoved", (cx + 140, cy + 50)), ("mouseReleased", (cx + 140, cy + 50))):
        page.tab.ask("Input.dispatchMouseEvent", type=kind, x=at[0], y=at[1], button="left", buttons=1 if kind != "mouseReleased" else 0, clickCount=1)
        time.sleep(0.03)
    d = camera(page)
    check("desktop: a mouse drag moves it", d["focus"] == "free" and d["pan"] != [0, 0], d)
    v = d["view"]
    page.value("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
    key(page, "e", "KeyE", 69)
    settle(page)
    check("desktop: E turns right", camera(page)["view"] == (v + 1) % 4)
    key(page, "ArrowLeft", "ArrowLeft", 37)
    settle(page)
    check("desktop: the left arrow turns left", camera(page)["view"] == v)
    z = camera(page)["ppm"]
    key(page, "-", "Minus", 189)
    settle(page)
    check("desktop: - zooms out a preset", camera(page)["ppm"] < z)
    key(page, "f", "KeyF", 70)
    settle(page)
    check("desktop: F follows the toon", camera(page)["focus"] == "roosevelt")
    key(page, "q", "KeyQ", 81)
    if shots:
        time.sleep(0.12)
        save_canvas(page, os.path.join(shots, "desktop-turn-mid-1x.png"))
    settle(page)


def remember_checks(page, level, size, phone):
    js(page, "rig.moveTo({ angle: 2, zoom: rig.presets()[1].ppm }); return 1;")
    settle(page)
    left = camera(page)
    open_level(page, level, size, phone)
    back = camera(page)
    check("the view is remembered per level: opened again, it is as it was left (view %d, %d px a metre)" % (left["view"], left["ppm"]), back["view"] == left["view"] == 2 and back["ppm"] == left["ppm"] and back["focus"] == left["focus"], (left, back))
    page.value("try { localStorage.removeItem('forge.cottage.camera.%s') } catch (e) {}" % level)


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port, level, shots = opt("--port", "8073"), opt("--level", "campground"), opt("--shots", None)
    if shots:
        os.makedirs(shots, exist_ok=True)
    failed = False
    runs = [(n, s, "phone") for n, s in PHONES] + [(LANDSCAPE[0], LANDSCAPE[1], "landscape"), (DESKTOP[0], DESKTOP[1], "desktop")]
    for name, size, kind in runs:
        page = Page("http://localhost:%s/" % port, gpu="--gpu" in args)
        print("%s (%s)" % (name, kind))
        try:
            open_level(page, level, size, size[3])
            layout_checks(page, name, size)
            presets = presets_checks(page, name)
            shot(page, shots, "%s-%s-open" % (level, name))
            if kind == "phone":
                touch_checks(page, name, shots if name == "390x844" else None, presets)
                button_checks(page, name, presets)
                shot(page, shots, "%s-%s-sheet" % (level, name))
                if name == "390x844":
                    remember_checks(page, level, size, size[3])
            elif kind == "landscape":
                touch_checks(page, name, None, presets)
                js(page, "rig.reset(); return 1;")
                settle(page, 0.9)
                shot(page, shots, "%s-%s-reset" % (level, name))
            else:
                mouse_checks(page, presets, shots)
                js(page, "rig.reset(); return 1;")
                settle(page, 0.9)
                shot(page, shots, "%s-%s-reset" % (level, name))
        except AssertionError as error:
            print("    FAIL  %s" % error)
            failed = True
        finally:
            page.close()
    print("VIEWER %s" % ("FAILED" if failed else "all passed"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
