"""Tries the Rooms page (gallery/rooms.js) in a headless Chrome at phone size, with touch. No model, nothing paid.

    python3 scripts/rooms/test_rooms_page.py [--port 8064] [--shots DIR] [--quick | --no-smoke]

It starts a gallery of its own on a free port (or uses the one on --port), opens `#/rooms`, and furnishes a
room the way a thumb would: real taps on the catalogue, a real finger dragging a bed. The page tells it what
it holds (`window.forgeRooms`). What it shows:

  phone     the page fits a phone's width with nothing to scroll sideways; the guest is a person (a story, wants,
            a wrinkle), and the plan, the clock and the catalogue are there
  never refused   every thing in the catalogue and every belonging, in every room: a tap sets it down, a finger
            drags it, Turn turns it four times, and it is taken out again, and not one of those is refused.
            (--quick does one room.) A bed turned in a corner too tight for it still turns, and is drawn out of
            order with the reason on it; a thing dropped on another stays where it was dropped
  small things   a lamp tapped while a table is selected goes onto it; a second tap on the same spot picks what is
            underneath; Next surface moves a small thing on; a table carries its lamp when dragged
  delights  setting out what the guest brought, where it belongs, is noticed at once; during the stay the guest
            says so in a bubble on the plan, at the hour it happens, and the clock is marked there
  why       a tap on a moodlet shows on the plan what it was judged on, at its hour, with the rule in plain words;
            "I disagree" with a note is saved by the gallery (only when the test runs its own gallery, so the
            repo's rooms/feedback.json is never written by a test)
  live      moodlets are kept short: what is new this hour and the strongest feelings, the rest folded away;
            the needs are listed with the weakest marked; checkout writes the review, delights first
  answers   each guest's two worked answers load, room and all, and are four stars or better on the page

--shots DIR also saves pictures of the page.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
import shots  # noqa: E402
from test_walkabout import Page, check, free_port, PHONE  # noqa: E402

ROOMS = ["room-2", "room-7", "bungalow-1", "bungalow-5"]
GUESTS = ["ninja", "dancer", "lamplighters", "bakers", "troll"]


def state(page):
    return json.loads(page.value("JSON.stringify(window.forgeRooms.state())"))


def click(page, selector):
    """Not a thing under test: just get there."""
    page.value("document.querySelector(%s).click()" % json.dumps(selector))


def tap(page, selector, wait=0.12):
    """A finger on the middle of something, after scrolling it into view."""
    page.value("document.querySelector(%s).scrollIntoView({block: 'center', inline: 'center'})" % json.dumps(selector))
    time.sleep(0.05)
    x, y, w, h = page.box(selector)
    page.touch("touchStart", x + w / 2, y + h / 2)
    page.touch("touchEnd")
    time.sleep(wait)


def drag(page, selector, dx, dy, off=0):
    page.value("document.querySelector('.rooms-plan').scrollIntoView({block: 'center'})")
    time.sleep(0.05)
    x, y, w, h = page.box(selector)
    x, y = x + w / 2 + off, y + h / 2 + off
    page.touch("touchStart", x, y)
    for step in range(1, 6):
        page.touch("touchMove", x + dx * step / 5, y + dy * step / 5)
    page.touch("touchEnd")
    time.sleep(0.12)


def open_at(page, guest, room):
    page.open("#/rooms/%s/%s" % (guest, room))
    page.until("!!(window.forgeRooms && document.querySelector('.rooms-plan .floor'))")
    page.value("window.forgeRooms.set([])")


def smoke(page, quick):
    """Every thing, in every room: put down, dragged, turned four times, taken out. None of it may be refused."""
    special = set()
    count = 0
    for n, room in enumerate(ROOMS[:1] if quick else ROOMS):
        guest = GUESTS[n % len(GUESTS)]
        open_at(page, guest, room)
        groups = json.loads(page.value("JSON.stringify([...document.querySelectorAll('[data-group]')].map((b) => b.dataset.group))"))
        for group in groups:
            click(page, '[data-group="%s"]' % group)
            kinds = json.loads(page.value("JSON.stringify([...document.querySelectorAll('.rooms-shelf')][0].querySelectorAll('[data-kind]').length ? [...[...document.querySelectorAll('.rooms-shelf')][0].querySelectorAll('[data-kind]')].map((b) => b.dataset.kind) : [])"))
            for kind in kinds:
                where = "%s in %s" % (kind, room)
                page.value("window.forgeRooms.set([])")
                tap(page, '.rooms-thing[data-kind="%s"]' % kind)
                s = state(page)
                if not (len(s["items"]) == 1 and s["items"][0]["kind"] == kind and s["selected"] == 0):
                    check("a tap sets down the %s" % where, False, s)
                it = s["items"][0]
                if "x" in it:
                    drag(page, '.rooms-item[data-kind="%s"]' % kind, 34, 26)
                    moved = state(page)["items"]
                    if not (len(moved) == 1 and "x" in moved[0]):
                        check("a finger drags the %s" % where, False, moved)
                    if moved[0]["x"] == it["x"] and moved[0]["y"] == it["y"]:
                        drag(page, '.rooms-item[data-kind="%s"]' % kind, -34, -26)  # it was against a wall that way: the other way then
                        again = state(page)["items"][0]
                        if again["x"] == it["x"] and again["y"] == it["y"]:
                            check("a finger drags the %s" % where, False, again)
                    tap(page, '.rooms-item[data-kind="%s"]' % kind)  # picked up again, as a thumb would
                has_turn = page.value("!!document.querySelector('[data-do=turn]')")
                if not has_turn:
                    special.add("%s: fitted to the room, so there is nothing to turn" % kind)
                else:
                    seen = []
                    for _ in range(4):
                        before = state(page)["items"][0]
                        tap(page, "[data-do=turn]", 0.08)
                        after = state(page)["items"][0]
                        seen.append((after.get("rot"), after.get("window"), after.get("x"), after.get("y")))
                        if "window" in it:
                            windows = page.value("document.querySelectorAll('.rooms-plan .window').length")
                            if windows > 1 and after["window"] == before["window"]:
                                check("Turn moves the %s to the next window" % where, False, after)
                            special.add("%s: hangs at a window, so Turn means the next window" % kind)
                        elif after.get("rot") == before.get("rot"):
                            check("Turn turns the %s" % where, False, (before, after))
                    last = state(page)["items"][0]
                    if "x" in it and "window" not in it and last.get("rot", 0) % 360 != moved[0].get("rot", 0) % 360:
                        check("four turns bring the %s round again" % where, False, last)
                    if "x" in it and len(set(seen)) < 2:
                        check("the %s turned" % where, False, seen)
                    if page.value("document.querySelector('[data-do=turn]').textContent") == "Next wall":
                        special.add("%s: hangs on a wall, so Turn means the next wall round" % kind)
                note = state(page)["note"] or ""
                if any(no in note for no in ("doesn't fit", "No room to turn it", "No room for the", "No floor left", "No wall left", "can't go", "cannot go")):
                    check("nothing said to the player refuses the %s" % where, False, note)
                tap(page, "[data-do=remove]", 0.08)
                if state(page)["items"]:
                    check("the %s is taken out" % where, False, state(page)["items"])
                count += 1
        for kit in json.loads(page.value("JSON.stringify([...document.querySelectorAll('[data-kit]')].map((b) => b.dataset.kit))")):
            page.value("window.forgeRooms.set([])")
            tap(page, '[data-kit="%s"]' % kit)
            if len(state(page)["items"]) < 2:
                check("the %s kit is set down in %s" % (kit, room), False, state(page))
    check("%d things put down, dragged, turned four times and taken out, with not one refusal" % count, count >= (30 if quick else 140), count)
    return sorted(special)


def checks(page, shots_dir, own_server, quick):
    picture = lambda name: shots_dir and page.picture(os.path.join(shots_dir, name + ".png"))

    print("  phone")
    open_at(page, "troll", "bungalow-5")
    check("nothing to scroll sideways", not page.value("document.documentElement.scrollWidth > window.innerWidth + 1"))
    check("the plan fills the width and shows the room's door, windows and outlets", page.box(".rooms-plan")[2] > 330 and page.value("document.querySelectorAll('.rooms-plan .window, .rooms-plan .door, .rooms-plan .socket').length") >= 10)
    check("the masthead has a link to it", page.value("!!document.querySelector('.site-nav a[href=\"#/rooms\"]')"))
    brief = page.value("document.querySelector('.rooms-brief').textContent")
    check("the guest is a person: a story, what they want, the wrinkle, and the job", "lizardkin" in brief and "What they want" in brief and "The wrinkle" in brief and "make the troll happy" in brief and page.value("document.querySelectorAll('.rooms-brief li').length") in (2, 3))
    check("their own things come first in the catalogue, each with what it means to them", page.value("document.querySelectorAll('.rooms-thing.own').length") == 3 and "does not drink from other cups" in page.value("document.querySelector('.rooms-shelf').textContent"))

    print("  never refused")
    special = [] if quick == "none" else smoke(page, quick)
    for line in special:
        print("          special case: %s" % line)
    open_at(page, "troll", "room-7")
    page.value("window.forgeRooms.set([{kind:'bed-long',x:0.875,y:1.125,rot:0},{kind:'wardrobe',x:2.25,y:0.3125,rot:0}])")
    tap(page, '.rooms-item[data-kind="bed-long"]')
    tap(page, "[data-do=turn]")
    s = state(page)
    check("a bed turned where it no longer fits still turns, about its own middle", s["items"][0]["rot"] == 90 and s["items"][0]["x"] == 0.875 and s["items"][0]["y"] == 1.125, s["items"][0])
    check("it is drawn out of order, with the reason written on it", page.value("document.querySelectorAll('.rooms-item.invalid').length") >= 1 and "sticks out of the room" in page.value("document.querySelector('.trouble-tag').textContent") and "sticks out of the room" in s["troubles"])
    check("and the stay notes it, in a moodlet, without stopping anything", "In the way" in s["gripes"] and s["stars"] >= 1)
    scale = page.box(".rooms-plan")[2] / (3.75 + 1.1)  # screen px per metre
    drag(page, '.rooms-item[data-kind="bed-long"]', 1.0 * scale, 0.9 * scale)
    tap(page, "[data-do=turn]")
    bed = state(page)["items"][0]
    check("dragged and turned again, it is where the finger left it", bed["rot"] == 180 and abs(bed["x"] - 1.875) < 0.2, bed)
    drag(page, '.rooms-item[data-kind="wardrobe"]', (bed["x"] - 2.25) * scale, (bed["y"] - 0.3125) * scale, 6)
    s = state(page)
    check("a wardrobe dropped on the bed stays where it was dropped", abs(s["items"][1]["x"] - bed["x"]) < 0.3 and abs(s["items"][1]["y"] - bed["y"]) < 0.3, s["items"][1])
    check("both say what they overlap", "overlaps the wardrobe" in s["troubles"] and "overlaps the long sturdy bed" in s["troubles"], s["troubles"])
    picture("rooms-out-of-order")

    print("  small things")
    page.value("window.forgeRooms.set([{kind:'bed-long',x:1.875,y:1.875,rot:0}])")
    click(page, '[data-group="Beds"]')
    tap(page, '.rooms-thing[data-kind="bedside"]')
    click(page, '[data-group="Light"]')
    tap(page, '.rooms-thing[data-kind="lamp-bedside"]')
    s = state(page)
    table, lamp = s["items"][1], s["items"][2]
    check("a lamp tapped while a table is selected goes onto that table", abs(lamp["x"] - table["x"]) <= 0.25 and abs(lamp["y"] - table["y"]) <= 0.25, (table, lamp))
    check("the lamp just set down is the thing in hand", s["selected"] == 2)
    tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    check("a tap on it again picks up the table under it", state(page)["selected"] == 1)
    tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    check("and another picks up the lamp again", state(page)["selected"] == 2)
    click(page, '[data-group="Luggage and clothes"]')
    tap(page, '.rooms-thing[data-kind="dresser"]')
    tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    if state(page)["selected"] != 2:
        tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    tap(page, "[data-do=surface]")
    s = state(page)
    chest = s["items"][3]
    check("Next surface moves the lamp onto the chest of drawers", abs(s["items"][2]["x"] - chest["x"]) <= 0.5 and abs(s["items"][2]["y"] - chest["y"]) <= 0.5, (s["items"][2], chest))
    before = s["items"][3]
    drag(page, '.rooms-item[data-kind="dresser"]', 0.4 * scale, 0.5 * scale, 12)
    s = state(page)
    check("a chest of drawers carries its lamp when dragged", (s["items"][3]["x"], s["items"][3]["y"]) != (before["x"], before["y"]) and abs(s["items"][2]["x"] - s["items"][3]["x"]) <= 0.5 and abs(s["items"][2]["y"] - s["items"][3]["y"]) <= 0.5, s["items"][2:])
    tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    if state(page)["selected"] != 2:
        tap(page, '.rooms-item[data-kind="lamp-bedside"]')
    check("while a lamp is in hand its reach is drawn round it", state(page)["selected"] == 2 and page.value("document.querySelectorAll('.rooms-plan .reach').length") == 1)
    click(page, "[data-do=sun]")
    check("Today's sun draws where the sun will fall, hour by hour", page.value("document.querySelectorAll('.rooms-plan .sun.ghost').length") >= 3 and page.value("document.querySelectorAll('.rooms-plan .sun-hour').length") >= 3)
    click(page, "[data-do=sun]")

    print("  delights")
    open_at(page, "troll", "bungalow-5")
    page.value("window.forgeRooms.set([{kind:'bed-long',x:1.875,y:1.125,rot:0},{kind:'dresser',x:3.75,y:4.25,rot:180},{kind:'kettle',x:3.5,y:4.25,rot:0},{kind:'armchair',x:2.6,y:3.9,rot:180}])")
    check("with nothing of his set out, no delight is found and the page says what he might love", state(page)["delights"] == [] and page.value("document.querySelectorAll('.rooms-delight').length") == 4 and "does not drink from other cups" in page.value("document.querySelector('.rooms-delight').textContent"))
    tap(page, '.rooms-item[data-kind="dresser"]')
    click(page, '[data-group="Their things"]')
    tap(page, '.rooms-thing[data-kind="own:teacup"]', 0.3)
    s = state(page)
    check("his own cup, tapped onto the chest of drawers by the kettle, is noticed at once", "his-cup" in s["delights"] and "will love that" in (s["note"] or ""), s)
    check("and the heart for it is filled in", "♥" in page.value("document.querySelector('.rooms-hearts-row').textContent") and page.value("document.querySelectorAll('.rooms-delight.found').length") == 1)
    click(page, "[data-mode=live]")
    page.value("window.forgeRooms.at(16.8)")
    check("during the stay he says so, in a bubble on the plan, at tea time", "My cup" in (page.value("document.querySelector('.rooms-plan .bubble') && document.querySelector('.rooms-plan .bubble').textContent") or ""))
    check("the clock is marked where it happens, and it is listed under Noticed", page.value("document.querySelectorAll('.rooms-mark').length") == 1 and "His cup, by the kettle" in page.value("document.querySelector('.rooms-live').textContent"))
    page.value("window.forgeRooms.at(16.2)")
    check("before tea time he has not noticed yet", not page.value("!!document.querySelector('.rooms-plan .bubble')"))
    picture("rooms-delight")

    print("  why")
    click(page, "[data-mode=furnish]")
    click(page, '[data-answer="0"]')
    click(page, "[data-mode=live]")
    page.value("window.forgeRooms.at(31.9)")
    page.value("document.querySelector('.rooms-all').open = true")
    tap(page, '.rooms-all [data-check="night-path:27"] .rooms-moodlet-face', 0.5)
    s = state(page)
    check("a tap on the night-walk moodlet shows the path he walked, at the hour he walked it", s["shown"] == "night-path:27" and s["t"] == 27 and page.value("document.querySelectorAll('.rooms-plan .ev-path').length") == 1, s["shown"])
    check("with the rule in plain words", "from the open side of the bed to the bathroom door" in page.value("document.querySelector('.rooms-moodlet.open .rooms-rule').textContent"))
    picture("rooms-why")
    tap(page, '.rooms-moodlet.open [data-disagree]', 0.3)
    check("I disagree opens a place for a note", page.value("!!document.querySelector('.rooms-disagree-note')"))
    if own_server:
        page.value("document.querySelector('.rooms-disagree-note').value = 'He would cut the corner.'")
        tap(page, ".rooms-disagree-form [data-send]", 0.6)
        saved = json.load(urllib.request.urlopen(page.base + "api/rooms/feedback"))
        check("the gallery keeps the disagreement: who, where, which moodlet, the rule, the note and the room as it stood", len(saved) == 1 and saved[0]["guest"] == "troll" and saved[0]["id"] == "night-path:27" and saved[0]["note"] == "He would cut the corner." and len(saved[0]["items"]) > 5 and "bathroom" in saved[0]["rule"], saved)
        check("and the page says thank you", "Noted" in page.value("document.querySelector('.rooms-said').textContent"))
    else:
        print("    skipped  sending a disagreement (this gallery is not the test's own)")
    page.value("window.forgeRooms.at(31.9)")
    page.value("document.querySelector('.rooms-all').open = true")
    click(page, '.rooms-all [data-check="first-view"] .rooms-moodlet-face')
    check("the first-look moodlet shows its five lines of sight from the door, at the hour he arrived", page.value("document.querySelectorAll('.rooms-plan .ev-line').length") == 5 and state(page)["t"] == 15.5)

    print("  live")
    page.value("window.forgeRooms.at(17.3)")
    fresh = page.value("document.querySelectorAll('[data-list=fresh] li').length")
    everything = page.value("document.querySelectorAll('.rooms-all li').length")
    check("the list is short: what is new this hour and the strongest feelings, the rest folded away", 0 < fresh <= 12 and page.value("document.querySelectorAll('[data-list=top] li').length") <= 6 and everything > fresh and not page.value("document.querySelector('.rooms-all').open"), (fresh, everything))
    tap(page, ".rooms-play")
    time.sleep(0.8)
    moved = state(page)["t"]
    tap(page, ".rooms-play")
    check("Play runs the clock and Pause stops it", moved > 17.3 and abs(state(page)["t"] - moved) < 0.5, moved)
    check("every need he has is listed", page.value("document.querySelectorAll('.rooms-need').length") >= 9)
    tap(page, ".rooms-checkout", 0.4)
    review = page.value("[...document.querySelectorAll('.rooms-review-line p')].map((p) => p.textContent).join(' | ')")
    check("checkout writes the review in his voice, the delights first", "I had not asked, and yet" in review.split(" | ")[1] and "my own cup" in review and "The cave troll" in page.value("document.querySelector('.rooms-review').textContent"), review)
    check("any line of it can be disagreed with", page.value("document.querySelectorAll('.rooms-review [data-disagree]').length") >= 3)
    picture("rooms-review")

    print("  answers")
    for guest in GUESTS:
        for n in (0, 1):
            page.open("#/rooms/%s" % guest)
            page.until("!!(window.forgeRooms && document.querySelector('[data-answer]'))")
            click(page, '[data-answer="%d"]' % n)
            s = state(page)
            name = page.value("document.querySelectorAll('[data-answer]')[%d].textContent" % n)
            check("%s, \"%s\": %s stars in %s, nothing out of order" % (guest, name.replace("See one way: ", ""), s["stars"], s["room"]), s["stars"] >= 4 and s["canCheckOut"] and not s["troubles"], s["troubles"])
            if guest == "lamplighters" and n == 0:
                click(page, "[data-mode=live]")
                page.value("window.forgeRooms.at(17.4)")
                picture("rooms-sunset")
    check("nothing to scroll sideways after all that", not page.value("document.documentElement.scrollWidth > window.innerWidth + 1"))


def run(port=None, shots_dir=None, quick=False):
    if not os.path.exists(shots.CHROME):
        print("    skipped: no Chrome at %s" % shots.CHROME)
        return
    server = None
    if not port:
        port = free_port()
        kept = os.path.join(tempfile.mkdtemp(prefix="forge-rooms-"), "feedback.json")  # the test's disagreements go here, not in the repo
        server = subprocess.Popen([sys.executable, os.path.join(REPO, "scripts", "gallery.py"), "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, FORGE_ROOMS_FEEDBACK=kept))
    base = "http://127.0.0.1:%s/" % port
    page = None
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "rooms.js")
                break
            except OSError:
                time.sleep(0.25)
        page = Page(base)
        page.size(*PHONE)
        checks(page, shots_dir, server is not None, quick)
    finally:
        if page:
            page.close()
        if server:
            server.terminate()


def main():
    args = sys.argv[1:]
    opt = lambda flag: args[args.index(flag) + 1] if flag in args else None
    print("rooms: the page, in a headless Chrome at phone size")
    try:
        run(opt("--port"), opt("--shots") and os.path.abspath(opt("--shots")), "none" if "--no-smoke" in args else "--quick" in args)
    except Exception as e:  # a failed check, or a page that never answered
        print("    FAILED: %s: %s" % (type(e).__name__, str(e)[:800]))
        print("1 rooms page case failed")
        return 1
    print("the rooms page case passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
