"""Tries the variants sidebar (gallery/variants.js) in a headless Chrome, at desktop and at phone width. Nothing paid.

    python3 scripts/variants/test_variants.py [--port 8072] [--shots evidence/variants] [--gpu]

Uses the gallery on --port. What it shows:

  desktop   the cottage lists its levels from cottage/levels/ (the level, its seasons, the A/B compares, the line-ups
            of pieces), the current one marked; the bar sits beside the page and never over the picture or its
            controls; picking a season or a level goes there; ] and [ step through the main group, keeping the
            season; up and down step while the bar has the focus; the bar folds to a tab, the picture grows into
            the room, and it stays folded on the next visit (\\ opens it again)
  families  a run, a set, the world, the look lab, the rooms, the catalogue, casting and tag each list their entries
            with the current one marked; the front page has no bar
  phone     at 390 px the bar is a drawer, shut to begin with (its tab over none of the cottage's picture or buttons);
            the tab opens it over the page, a pick goes there and
            shuts it, and nothing scrolls sideways at any point
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page, check  # noqa: E402

DESKTOP, PHONE = (1280, 860, 1, False), (390, 844, 3, True)
KEYS = {"]": ("BracketRight", 221), "[": ("BracketLeft", 219), "\\": ("Backslash", 220), "ArrowDown": ("ArrowDown", 40), "ArrowUp": ("ArrowUp", 38)}


def press(page, key):
    code, number = KEYS[key]
    text = key if len(key) == 1 else ""
    page.tab.ask("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, text=text, windowsVirtualKeyCode=number, nativeVirtualKeyCode=number)
    page.tab.ask("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=number, nativeVirtualKeyCode=number)


def tap(page, selector):
    """A real finger (or mouse) on the middle of what the selector finds."""
    x, y, w, h = page.box(selector)
    cx, cy = x + w / 2, y + h / 2
    if page.phone:
        page.touch("touchStart", cx, cy)
        page.touch("touchEnd")
    else:
        for kind in ("mousePressed", "mouseReleased"):
            page.tab.ask("Input.dispatchMouseEvent", type=kind, x=cx, y=cy, button="left", clickCount=1)


def bar(page):
    """What the bar shows: its groups, their entries and which is current, and whether it is open."""
    return json.loads(page.value("""JSON.stringify((() => {
      const b = document.querySelector('.variants');
      if (!b || b.hidden || !document.body.classList.contains('has-variants')) return null;
      return { open: b.classList.contains('is-open'), title: b.querySelector('.variants-title').textContent,
        groups: [...b.querySelectorAll('.variants-group')].map((g) => ({ label: g.querySelector('.variants-label').textContent,
          entries: [...g.querySelectorAll('.variants-entry')].map((a) => ({ label: a.querySelector('.variants-name').textContent, hash: a.getAttribute('href'), current: a.getAttribute('aria-current') === 'page' })) })) };
    })())"""))


def group(said, label):
    return next((g for g in said["groups"] if g["label"] == label), None)


def current(said, label):
    g = group(said, label)
    return next((e["hash"] for e in g["entries"] if e["current"]), None) if g else None


def wait_bar(page, hash_=None, seconds=30):
    """Until the bar shows (for this address, when given), and the page has settled."""
    page.until("document.body.classList.contains('has-variants') && !!document.querySelector('.variants-entry[aria-current=\"page\"]')%s" % (
        " && location.hash === %s" % json.dumps(hash_) if hash_ else ""), seconds)
    time.sleep(0.3)
    return bar(page)


def cottage_ready(page, seconds=90):
    page.until("window.forgeCottage && window.forgeCottage.ready", seconds)


def no_sideways(page, width):
    wide = page.value("document.documentElement.scrollWidth")
    check("nothing scrolls sideways at %d px" % width, wide <= width + 1, wide)


def shot(page, shots, name):
    if shots:
        page.picture(os.path.join(shots, name + ".png"))
        print("    shot  %s" % os.path.join(shots, name + ".png"))


def desktop(page, shots, levels):
    page.phone = False
    page.size(*DESKTOP)
    page.open("#/cottage/landscape-kit")
    cottage_ready(page)
    said = wait_bar(page, "#/cottage/landscape-kit")
    check("on a wide screen the bar is open to begin with", said["open"], said)
    names = [g["label"] for g in said["groups"]]
    check("the cottage's groups: its level's family first, then the seasons", names[:2] == ["Level", "Season"] and "Compare" in names and "Pieces" in names, names)
    listed = {e["hash"].split("@")[0] for g in said["groups"] for e in g["entries"]}
    files = {"#/cottage/" + level["id"] for level in levels}
    check("every level file in cottage/levels/ is listed, and nothing else", listed == files, sorted(listed ^ files))
    check("the current level is marked", current(said, "Level") == "#/cottage/landscape-kit", current(said, "Level"))
    check("its season is marked (summer, its home)", current(said, "Season") == "#/cottage/landscape-kit", current(said, "Season"))
    side = page.box(".variants")
    for what in (".cottage-canvas", ".cottage-controls", ".cottage-stage"):
        box = page.box(what)
        check("the bar is beside %s, not over it" % what, box[0] + box[2] <= side[0] + 0.5, (box, side))
    no_sideways(page, DESKTOP[0])
    shot(page, shots, "desktop-cottage-open")

    # pick a season in the bar
    tap(page, '.variants-entry[href="#/cottage/landscape-kit@winter"]')
    said = wait_bar(page, "#/cottage/landscape-kit@winter")
    cottage_ready(page)
    check("picking Winter goes to #/cottage/landscape-kit@winter, marked", current(said, "Season") == "#/cottage/landscape-kit@winter", current(said, "Season"))
    check("the page drew it in winter", page.value("document.querySelector('.cottage-page').cottage.level.site.season") == "winter")
    shot(page, shots, "desktop-cottage-winter")

    # ] steps through the main group (the levels), and the season goes along where the next level has it
    lv = [e["hash"] for e in group(said, "Level")["entries"]]
    press(page, "]")
    after = lv[(lv.index("#/cottage/landscape-kit@winter") + 1) % len(lv)]
    said = wait_bar(page, after)
    check("] goes to the next level (%s)" % after, current(said, "Level") == after, current(said, "Level"))
    press(page, "[")
    # back to the landscape kit; in winter still only if the level between kept the season (the pottery, next in
    # the list since it came, has no seasons, so the address it gives has none to carry back)
    back = "#/cottage/landscape-kit@winter" if after.endswith("@winter") else "#/cottage/landscape-kit"
    said = wait_bar(page, back)
    check("[ comes back (%s)" % back, current(said, "Level") == back, current(said, "Level"))
    cottage_ready(page)

    # an A/B compare: ] steps through the compares, in the same season
    page.open("#/cottage/detail-ab-oak@winter")
    said = wait_bar(page, "#/cottage/detail-ab-oak@winter")
    check("on an A/B page its compares are the main group, and come first", said["groups"][0]["label"] == "Compare", [g["label"] for g in said["groups"]])
    ab = [e["hash"] for e in said["groups"][0]["entries"]]
    press(page, "]")
    want = ab[(ab.index("#/cottage/detail-ab-oak@winter") + 1) % len(ab)]
    said = wait_bar(page, want)
    check("] steps to the next compare in winter (%s)" % want, want.endswith("@winter") and current(said, "Compare") == want, current(said, "Compare"))
    cottage_ready(page)
    shot(page, shots, "desktop-cottage-compare")

    # up and down, with the focus in the bar
    page.value("document.querySelector('.variants-entry[aria-current=\"page\"]').focus()")
    press(page, "ArrowDown")
    nxt = ab[(ab.index(want) + 1) % len(ab)]
    said = wait_bar(page, nxt)
    check("down, with the focus in the bar, steps on (%s)" % nxt, current(said, "Compare") == nxt, current(said, "Compare"))
    check("the focus stays in the bar", page.value("document.querySelector('.variants').contains(document.activeElement)"))
    press(page, "ArrowUp")
    said = wait_bar(page, want)
    check("up steps back", current(said, "Compare") == want)
    cottage_ready(page)

    # fold it away: the picture takes the room, and it stays folded on the next visit
    before = page.box(".cottage-stage")[2]
    tap(page, ".variants-close")
    time.sleep(0.6)
    said = bar(page)
    after_w = page.box(".cottage-stage")[2]
    check("the close button folds the bar to a tab", not said["open"] and page.value("!document.querySelector('.variants-tab').classList.contains('is-hidden')"))
    check("the picture grows into the room (%d px to %d px)" % (before, after_w), after_w > before + 100, (before, after_w))
    tab = page.box(".variants-tab")
    for what in (".cottage-canvas", ".cottage-controls"):
        box = page.box(what)
        check("the tab is beside %s, not over it" % what, box[0] + box[2] <= tab[0] + 0.5, (box, tab))
    no_sideways(page, DESKTOP[0])
    shot(page, shots, "desktop-cottage-collapsed")
    page.open("#/cottage/santa")
    said = wait_bar(page, "#/cottage/santa")
    check("folded stays folded on the next visit (kept per viewer)", not said["open"])
    cottage_ready(page)
    press(page, "\\")
    time.sleep(0.4)
    check("\\ opens it again", bar(page)["open"])
    page.value("try { localStorage.removeItem('forge.variants.open') } catch (e) {}")

    # the other families
    runs = json.loads(page.value("fetch('api/runs').then((r) => r.text())", wait=True))
    named = [r for r in runs if r.get("name")]
    run = named[1]
    families = [
        ("run", "#/run/%s" % run["id"], "Object", "#/run/%s" % run["id"]),
        ("set", "#/set/boxing-house", "Place", "#/set/boxing-house"),
        ("world", "#/world", "Place", None),
        ("looks", "#/looks/2", "Round", "#/looks/2"),
        ("rooms", "#/rooms", "Guest", None),
        ("catalogue", "#/catalogue/beds", "Pieces", "#/catalogue/beds"),
        ("casting", "#/casting/robot/villager", "Candidate", "#/casting/robot/villager"),
        ("tag", "#/tag/mixed", "Field", "#/tag/mixed"),
    ]
    for name, hash_, label, marked in families:
        page.open(hash_)
        said = wait_bar(page)
        g = group(said, label)
        check("%s (%s): the bar lists %s, %d of them, one marked" % (name, hash_, label, len(g["entries"]) if g else 0),
              g and len(g["entries"]) > 1 and sum(e["current"] for e in g["entries"]) == 1, said)
        if marked:
            check("%s: the marked one is this page" % name, current(said, label) == marked, current(said, label))
        no_sideways(page, DESKTOP[0])
        time.sleep(1.0)
        shot(page, shots, "desktop-%s" % name)
    # a run: ] to the next object; picking a version in the page moves the mark with it
    page.open("#/run/%s" % run["id"])
    said = wait_bar(page, "#/run/%s" % run["id"])
    objects = [e["hash"] for e in group(said, "Object")["entries"]]
    press(page, "]")
    nxt = objects[(objects.index("#/run/%s" % run["id"]) + 1) % len(objects)]
    said = wait_bar(page, nxt)
    check("run: ] goes to the next object", current(said, "Object") == nxt, current(said, "Object"))
    versions = group(said, "Version")
    if versions:
        other = next(e for e in versions["entries"] if not e["current"])
        label = other["label"]
        page.value("[...document.querySelectorAll('.versions .chip')].find((c) => c.textContent === %s).click()" % json.dumps(label))
        said = wait_bar(page, other["hash"])
        check("run: a version picked in the page moves the bar's mark (%s)" % label, current(said, "Version") == other["hash"], current(said, "Version"))

    page.open("#/")
    page.until("document.querySelector('#app').children.length > 0")
    time.sleep(1.5)
    check("the front page has no bar", bar(page) is None and not page.value("document.body.classList.contains('has-variants')"))


def phone(page, shots):
    page.phone = True
    page.size(*PHONE)
    page.open("#/cottage/landscape-kit")
    cottage_ready(page)
    said = wait_bar(page, "#/cottage/landscape-kit")
    check("on a phone the drawer is shut to begin with", not said["open"], said)
    no_sideways(page, PHONE[0])
    tab = page.box(".variants-tab")
    # the cottage is a handheld on a phone: its screen goes edge to edge, and the tab sits in the strip under it as a
    # chip. So the tab must overlap none of the picture and none of the controls' buttons (it may share their strip)
    overlaps = lambda a, b: not (a[0] + a[2] <= b[0] + 0.5 or b[0] + b[2] <= a[0] + 0.5 or a[1] + a[3] <= b[1] + 0.5 or b[1] + b[3] <= a[1] + 0.5)
    box = page.box(".cottage-canvas")
    check("phone: the tab is not over the picture", not overlaps(box, tab), (box, tab))
    buttons = json.loads(page.value("JSON.stringify([...document.querySelectorAll('.cottage-controls button, .cottage-controls a')].filter((b) => b.offsetParent).map((b) => { const q = b.getBoundingClientRect(); return [q.left, q.top, q.width, q.height]; }))"))
    over = [b for b in buttons if overlaps(b, tab)]
    check("phone: the tab is over none of the cottage's %d buttons" % len(buttons), buttons and not over, over)
    shot(page, shots, "phone-cottage-shut")
    tap(page, ".variants-tab")
    time.sleep(0.5)
    said = bar(page)
    check("phone: the tab opens the drawer over the page", said["open"] and page.value("document.body.classList.contains('variants-drawer')"))
    no_sideways(page, PHONE[0])
    side = page.box(".variants")
    check("phone: the drawer fits the screen", side[0] >= 0 and side[0] + side[2] <= PHONE[0] + 0.5, side)
    shot(page, shots, "phone-cottage-drawer")
    tap(page, '.variants-entry[href="#/cottage/campground"]')
    said = wait_bar(page, "#/cottage/campground")
    check("phone: a pick goes there and shuts the drawer", current(said, "Level") == "#/cottage/campground" and not said["open"], said)
    cottage_ready(page)
    no_sideways(page, PHONE[0])
    shot(page, shots, "phone-cottage-picked")
    press(page, "]")
    said = wait_bar(page)
    check("phone: ] steps on too", current(said, "Level") != "#/cottage/campground", current(said, "Level"))
    cottage_ready(page)
    for name, hash_ in (("looks", "#/looks"), ("rooms", "#/rooms"), ("run", None)):
        if hash_ is None:
            runs = json.loads(page.value("fetch('api/runs').then((r) => r.text())", wait=True))
            hash_ = "#/run/%s" % next(r for r in runs if r.get("name"))["id"]
        page.open(hash_)
        wait_bar(page)
        tap(page, ".variants-tab")
        time.sleep(0.6)
        check("phone: %s opens its drawer" % name, bar(page)["open"])
        no_sideways(page, PHONE[0])
        shot(page, shots, "phone-%s-drawer" % name)


def main():
    args = sys.argv[1:]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    port, shots = opt("--port", "8072"), opt("--shots", None)
    base = "http://localhost:%s/" % port
    import urllib.request
    levels = json.load(urllib.request.urlopen(base + "api/cottage-levels"))
    failed = False
    for name, run in (("desktop", desktop), ("phone", phone)):
        page = Page(base, gpu="--gpu" in args)
        print(name)
        try:
            run(page, shots, levels) if run is desktop else run(page, shots)
        except AssertionError as error:
            print("    FAIL  %s" % error)
            failed = True
        finally:
            page.close()
    print("VARIANTS %s" % ("FAILED" if failed else "all passed"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
