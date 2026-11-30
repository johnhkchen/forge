"""Tries the Rooms page (gallery/rooms.js) in a headless Chrome at phone size. No model, nothing paid.

    python3 scripts/rooms/test_rooms_page.py [--port 8064] [--shots DIR]

It starts a gallery of its own on a free port (or uses the one on --port), opens `#/rooms`, and furnishes a
room the way a thumb would: real taps on the catalogue, a real finger dragging a bed. The page tells it what
it holds (`window.forgeRooms`). What it shows:

  phone     the page fits a phone's width with nothing to scroll sideways; the plan, the clock and the catalogue are there
  furnish   a tap on a catalogue card sets the thing down in the room and the stay is lived again at once;
            a small thing goes onto the table that is selected; a kit sets its pieces down together
  drag      a finger drags a bed, it lands on the grid inside the walls, and its lamp rides with its table;
            dropped on top of something it goes back
  turn      Turn turns it; Take out takes it out
  budget    the cost counts up, and a room over budget cannot be checked out of
  live      the worked layout is a four-star stay; the clock moves the guest and the sun; moodlets build up
            hour by hour; the needs are listed with the weakest marked; checkout writes the review
  guests    choosing another guest or room changes the brief, the plan and the link, and keeps each layout

--shots DIR also saves pictures of the page: furnishing, the afternoon, the night, the review.
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
import shots  # noqa: E402
from test_walkabout import Page, check, free_port, PHONE  # noqa: E402


def state(page):
    return json.loads(page.value("JSON.stringify(window.forgeRooms.state())"))


def tap(page, selector):
    """A finger on the middle of something, after scrolling it into view."""
    page.value("document.querySelector(%s).scrollIntoView({block: 'center', inline: 'center'})" % json.dumps(selector))
    time.sleep(0.15)
    x, y, w, h = page.box(selector)
    page.touch("touchStart", x + w / 2, y + h / 2)
    page.touch("touchEnd")
    time.sleep(0.25)


def drag(page, selector, dx, dy, off=0):
    page.value("document.querySelector('.rooms-plan').scrollIntoView({block: 'center'})")
    time.sleep(0.15)
    x, y, w, h = page.box(selector)
    x, y = x + w / 2 + off, y + h / 2 + off
    page.touch("touchStart", x, y)
    for step in range(1, 9):
        page.touch("touchMove", x + dx * step / 8, y + dy * step / 8)
        time.sleep(0.02)
    page.touch("touchEnd")
    time.sleep(0.25)


def checks(page, shots_dir):
    page.open("#/rooms/lincoln/room-7")
    page.until("!!(window.forgeRooms && document.querySelector('.rooms-plan .floor'))")
    page.value("window.forgeRooms.set([])")
    picture = lambda name: shots_dir and page.picture(os.path.join(shots_dir, name + ".png"))

    print("  phone")
    check("nothing to scroll sideways", not page.value("document.documentElement.scrollWidth > window.innerWidth + 1"))
    check("the plan fills the width and shows the room's door, window and outlets", page.box(".rooms-plan")[2] > 330 and page.value("document.querySelectorAll('.rooms-plan .window, .rooms-plan .door, .rooms-plan .socket').length") >= 10)
    check("the masthead has a link to it", page.value("!!document.querySelector('.site-nav a[href=\"#/rooms\"]')"))
    check("it says whose stay it is and what they need", "Lincoln" in page.value("document.querySelector('.rooms-brief').textContent") and page.value("document.querySelectorAll('.rooms-brief li').length") >= 4)

    print("  furnish")
    before = state(page)
    tap(page, '.rooms-thing[data-kind="bed-long"]')
    s = state(page)
    check("a tap on the long bed sets it down in the room", len(s["items"]) == 1 and s["items"][0]["kind"] == "bed-long" and s["cost"] == 379)
    check("and the stay is lived again: no more sleeping on the floor", "Slept on the floor" in before["gripes"] and "Slept on the floor" not in s["gripes"] and s["note"])
    tap(page, '.rooms-furnish .chip:nth-child(1)')
    tap(page, '.rooms-thing[data-kind="bedside"]')
    tap(page, '.rooms-furnish .chip:nth-child(2)')
    tap(page, '.rooms-thing[data-kind="lamp-bedside"]')
    s = state(page)
    table, lamp = s["items"][1], s["items"][2]
    check("a lamp tapped while a table is selected goes onto that table", abs(lamp["x"] - table["x"]) <= 0.25 and abs(lamp["y"] - table["y"]) <= 0.25, (table, lamp))
    tap(page, '.rooms-thing[data-kit="call-setup"]')
    s = state(page)
    check("a kit sets down a desk, a chair and a lamp together", [i["kind"] for i in s["items"][3:]] == ["desk", "chair-desk", "lamp-desk"])
    check("and the desk is usable as it lands", "Worked on the bed" not in s["gripes"] and "Stood at the desk" not in s["gripes"], s["gripes"])

    print("  drag")
    page.value("window.forgeRooms.set([{kind:'bed-long',x:1.875,y:1.875,rot:0},{kind:'bedside',x:3.0,y:1.0,rot:0},{kind:'lamp-bedside',x:2.875,y:0.875,rot:0}])")
    scale = page.box(".rooms-plan")[2] / (3.75 + 1.1)  # screen px per metre
    drag(page, '.rooms-item[data-kind="bed-long"]', -0.5 * scale, -0.6 * scale)
    bed = state(page)["items"][0]
    check("a finger drags the bed", abs(bed["x"] - 1.375) < 0.2 and abs(bed["y"] - 1.25) < 0.2, bed)
    check("it lands on the grid", ((bed["x"] - 0.875) / 0.125) % 1 == 0 and ((bed["y"] - 1.125) / 0.125) % 1 == 0, bed)
    drag(page, '.rooms-item[data-kind="bed-long"]', -3 * scale, -3 * scale)
    bed = state(page)["items"][0]
    check("pushed at the corner, it stops against the walls", bed["x"] == 0.875 and bed["y"] == 1.125, bed)
    drag(page, '.rooms-item[data-kind="bedside"]', 0.5 * scale, 1.0 * scale, 10)
    s = state(page)
    check("a table carries its lamp with it", s["items"][1]["x"] - s["items"][2]["x"] == 0.125 and s["items"][1]["y"] - s["items"][2]["y"] == 0.125 and s["items"][1]["y"] > 1.5, s["items"][1:])
    was = dict(s["items"][1])
    drag(page, '.rooms-item[data-kind="bedside"]', (0.875 - was["x"]) * scale, (1.125 - was["y"]) * scale, 10)
    now = state(page)["items"][1]
    box = lambda it, w, d: (it["x"] - w / 2, it["y"] - d / 2, it["x"] + w / 2, it["y"] + d / 2)
    a, b = box(now, 0.5, 0.5), box(bed, 1.75, 2.25)
    check("dropped on the bed, it does not stay there", not (a[0] < b[2] - 0.02 and b[0] < a[2] - 0.02 and a[1] < b[3] - 0.02 and b[1] < a[3] - 0.02), now)

    print("  turn")
    tap(page, '.rooms-item[data-kind="bed-long"]')
    check("a tap selects a thing and offers what can be done with it", state(page)["selected"] == 0 and "Long sturdy bed" in page.value("document.querySelector('.rooms-tools').textContent"))
    page.value("[...document.querySelectorAll('.rooms-tools button')].find((b) => b.textContent === 'Turn').click()")
    check("Turn turns it a quarter", state(page)["items"][0]["rot"] == 90)
    page.value("[...document.querySelectorAll('.rooms-tools button')].find((b) => b.textContent === 'Take out').click()")
    check("Take out takes it out", [i["kind"] for i in state(page)["items"]] == ["bedside", "lamp-bedside"])

    print("  budget")
    page.value("window.forgeRooms.set([{kind:'bed-long',x:2.125,y:1.125,rot:0},{kind:'wardrobe',x:0.5,y:0.3125,rot:0},{kind:'armchair',x:0.5,y:1.5,rot:0},{kind:'dresser',x:0.5,y:3.4,rot:0}])")
    s = state(page)
    check("the cost counts up, and over the budget the room is not valid", s["cost"] == 836 and not s["valid"] and "over" in page.value("document.querySelector('.rooms-money').textContent"))
    page.value("[...document.querySelectorAll('.rooms-modes button')].find((b) => b.textContent === 'Live').click()")
    check("a room over budget cannot be checked out of, and says by how much", not page.value("!!document.querySelector('.rooms-checkout')") and "76 credits over" in page.value("document.querySelector('.rooms-live').textContent"))

    print("  live")
    page.value("[...document.querySelectorAll('.rooms-modes button')].find((b) => b.textContent === 'Furnish').click()")
    page.value("[...document.querySelectorAll('.rooms-ends button')].find((b) => b.textContent.includes('housekeeper')).click()")
    s = state(page)
    check("the housekeeper's layout is a four-star stay, in budget", s["stars"] >= 4 and s["valid"], s)
    picture("rooms-furnish")
    page.value("[...document.querySelectorAll('.rooms-modes button')].find((b) => b.textContent === 'Live').click()")
    page.value("window.forgeRooms.at(17.1)")
    early = page.value("document.querySelectorAll('.rooms-live > .rooms-moodlets li').length")
    where = page.value("(() => { const g = document.querySelector('.rooms-plan .guest'); return g.getAttribute('cx') + ',' + g.getAttribute('cy'); })()")
    page.value("window.forgeRooms.at(18.5)")
    check("the clock moves the guest", page.value("(() => { const g = document.querySelector('.rooms-plan .guest'); return g.getAttribute('cx') + ',' + g.getAttribute('cy'); })()") != where and "ledger" in page.value("document.querySelector('.rooms-doing').textContent"))
    page.value("window.forgeRooms.at(26.1)")
    night = page.value("document.querySelectorAll('.rooms-live > .rooms-moodlets li').length")
    check("moodlets build up through the stay, each with its cause", night > early and page.value("[...document.querySelectorAll('.rooms-moodlet-cause')].every((el) => el.textContent.length > 5)"), (early, night))
    check("at night the room is dark and the night light glows", page.value("!!document.querySelector('.rooms-plan .night') && document.querySelectorAll('.rooms-plan .glow').length >= 1"))
    picture("rooms-night")
    page.value("window.forgeRooms.at(8)")  # the page takes any hour: 8 am on the plan, to look at the east sun
    check("in the morning the east window throws sun on the floor", page.value("document.querySelectorAll('.rooms-plan .sun').length") == 1)
    page.value("window.forgeRooms.at(18.5)")
    check("and in the evening it does not", page.value("document.querySelectorAll('.rooms-plan .sun').length") == 0)
    tap(page, ".rooms-play")
    time.sleep(1.0)
    moved = state(page)["t"]
    tap(page, ".rooms-play")
    check("Play runs the clock and Pause stops it", moved > 18.5 and abs(state(page)["t"] - moved) < 0.5, moved)
    check("every need the guest has is listed, the weakest marked", page.value("document.querySelectorAll('.rooms-need').length") >= 9 and page.value("document.querySelectorAll('.rooms-need.lowest').length") == 1)
    tap(page, ".rooms-checkout")
    review = page.value("document.querySelector('.rooms-review') && document.querySelector('.rooms-review').textContent")
    check("checkout writes the review, in Lincoln's voice, naming things from the stay", bool(review) and "Young Lincoln" in review and "glad of" in review, review)
    picture("rooms-review")

    print("  guests")
    page.value("[...document.querySelectorAll('.rooms-pick button')].find((b) => b.textContent === 'Mint Bungalow').click()")
    page.value("[...document.querySelectorAll('.rooms-pick button')].find((b) => b.textContent === 'The shadow ninja').click()")
    s = state(page)
    check("another guest and room: the brief, the plan and the link follow", s["guest"] == "ninja" and s["room"] == "bungalow-5" and page.value("location.hash") == "#/rooms/ninja/bungalow-5" and page.value("!!document.querySelector('.rooms-plan .patio')") and "prints" in page.value("document.querySelector('.rooms-brief').textContent"))
    page.value("[...document.querySelectorAll('.rooms-modes button')].find((b) => b.textContent === 'Furnish').click()")
    page.value("[...document.querySelectorAll('.rooms-ends button')].find((b) => b.textContent.includes('housekeeper')).click()")
    page.value("window.forgeRooms.at(34)")
    picture("rooms-bungalow")
    check("nothing to scroll sideways here either", not page.value("document.documentElement.scrollWidth > window.innerWidth + 1"))
    page.value("[...document.querySelectorAll('.rooms-pick button')].find((b) => b.textContent === 'Young Lincoln').click()")
    page.value("[...document.querySelectorAll('.rooms-pick button')].find((b) => b.textContent === 'Room 7').click()")
    check("each guest's room is kept as it was left", len(state(page)["items"]) == 14)


def run(port=None, shots_dir=None):
    if not os.path.exists(shots.CHROME):
        print("    skipped: no Chrome at %s" % shots.CHROME)
        return
    server = None
    if not port:
        port = free_port()
        server = subprocess.Popen([sys.executable, os.path.join(REPO, "scripts", "gallery.py"), "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        checks(page, shots_dir)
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
        run(opt("--port"), opt("--shots") and os.path.abspath(opt("--shots")))
    except Exception as e:  # a failed check, or a page that never answered
        print("    FAILED: %s: %s" % (type(e).__name__, str(e)[:800]))
        print("1 rooms page case failed")
        return 1
    print("the rooms page case passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
