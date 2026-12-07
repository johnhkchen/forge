"""A look at the resort in a headless Chrome at phone size: open a part of it, do something, save pictures. Free.

    python3 scripts/resort/look.py BEAT OUT.png [--port 8094] [--js "code"] [--wait 2] [--shots 3] [--every 1.5] [--wide]

BEAT is pavilion, ride, district, forge or tour. --js runs in the page before the first picture (the game is
`window.forgeResort.game`). --shots N saves OUT-1.png … OUT-N.png, --every seconds apart. --wide looks at a desktop
size instead. Prints the page's state and what a picture costs, and anything the page complained of.
"""
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import Page  # noqa: E402

PHONE = (390, 844, 3, True)


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    beat, out = sys.argv[1], sys.argv[2]
    port, js, wait, count, every = opt("--port", 8094), opt("--js", ""), opt("--wait", 2.0), opt("--shots", 1), opt("--every", 1.5)
    page = Page("http://127.0.0.1:%d/" % port, gpu=True)
    try:
        page.size(*((1280, 800, 1, False) if "--wide" in sys.argv else PHONE))
        page.tab.ask("Runtime.enable")
        page.open("#/resort" + ("" if beat == "pavilion" else "/" + beat))
        try:
            page.until("window.forgeResort && window.forgeResort.ready", 40)
        except AssertionError as error:
            print("NOT READY", error, page.value("JSON.stringify(window.forgeResort ? window.forgeResort.state() : null)"))
        if js:
            print("JS", page.value(js, wait=True))
        time.sleep(wait)
        xs = [float(x) for x in opt("--xs", "").split(",") if x]   # --xs "x1,x2": stand the visitor at each x in turn, a picture at each
        count = len(xs) or count
        for k in range(count):
            path = out if count == 1 else out.replace(".png", "-%d.png" % (k + 1))
            if xs:
                page.value("(() => { const g = window.forgeResort.game; g.place.you.mover.pos.x = %s; g.rig.fresh = true; })()" % xs[k])
                time.sleep(every)
            page.picture(path)
            print("STATE", page.value("JSON.stringify(window.forgeResort.state())"))
            if k < count - 1:
                time.sleep(every)
        print("COST", page.value("JSON.stringify(window.forgeResort.reading())"))
        for event in getattr(page.tab, "events", []) or []:
            if event.get("method") in ("Runtime.exceptionThrown", "Runtime.consoleAPICalled"):
                print("PAGE", json.dumps(event.get("params"))[:500])
    finally:
        page.close()


if __name__ == "__main__":
    main()
