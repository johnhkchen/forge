"""Tries the look lab the way the director would, in a headless Chrome at phone size. No Blender, no model, no Codex.

    python3 scripts/looks/test_looklab.py [--shots DIR]

It copies looks/ to a temporary folder and starts a gallery of its own on it, so the real looks/feedback.json is
never touched. What it shows:

  refused  a write that isn't a real verdict on a real option of a real round is refused, and nothing is written
  page     #/looks shows every option of the newest round, with every picture and prompt there to fetch, and no
           sideways scrolling on a phone
  answer   a finger on Keep, on "More like this", a typed note and the round's note are each saved to
           feedback.json at once, with the round, the option's id and the time
  again    opening the page again shows what was saved
  front    the front page links to it

--shots DIR also saves pictures of the page: phone and desktop.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "world"))
from test_walkabout import DESKTOP, PHONE, Page, check, free_port  # noqa: E402  (the gallery in a headless Chrome tab)


def post(base, path, body, headers=None, raw=None):
    request = urllib.request.Request(base + path, data=raw if raw is not None else json.dumps(body).encode(), method="POST",
                                     headers=dict({"Content-Type": "application/json"}, **(headers or {})))
    try:
        with urllib.request.urlopen(request) as answer:
            return answer.status, json.load(answer)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def tap(page, selector):
    """A finger on the middle of something, scrolled into view first."""
    page.value("document.querySelector(%s).scrollIntoView({block: 'center'})" % json.dumps(selector))
    time.sleep(0.3)
    x, y, w, h = page.box(selector)
    page.touch("touchStart", x + w / 2, y + h / 2)
    page.touch("touchEnd")
    time.sleep(0.5)


def loaded(page, selector):
    """Waits for the pictures inside something (they are fetched only when scrolled near)."""
    page.value("document.querySelectorAll(%s).forEach((i) => { i.loading = 'eager'; })" % json.dumps(selector + " img"))
    page.until("[...document.querySelectorAll(%s)].every((i) => i.complete && i.naturalWidth > 0)" % json.dumps(selector + " img"), 30)


def run(shots_dir=None):
    looks = tempfile.mkdtemp(prefix="forge-looks-")
    shutil.copytree(os.path.join(REPO, "looks"), looks, dirs_exist_ok=True, ignore=shutil.ignore_patterns("full", "feedback.json"))
    saved = lambda: json.load(open(os.path.join(looks, "feedback.json"))) if os.path.exists(os.path.join(looks, "feedback.json")) else None
    port = free_port()
    server = subprocess.Popen([sys.executable, os.path.join(REPO, "scripts", "gallery.py"), "--port", str(port)],
                              env=dict(os.environ, FORGE_LOOKS=looks), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d/" % port
    page = None
    try:
        for _ in range(50):
            try:
                lab = json.load(urllib.request.urlopen(base + "api/looks"))
                break
            except OSError:
                time.sleep(0.2)
        round_ = lab["rounds"][-1]
        n = round_["round"]
        options = [o for s in round_["sections"] for o in s["options"]]
        first = next(o for o in options if o.get("verdict") is not False)
        # (an option that takes a note and no verdict: whichever round has one)
        note_round, note_only = next((r["round"], o) for r in lab["rounds"] for s in r["sections"] for o in s["options"] if o.get("verdict") is False)

        print("  refused: only a real answer on a real option is written")
        for label, path, body, want, extra in (
            ("a verdict that isn't one", "api/looks/%d/%s/feedback" % (n, first["id"]), {"verdict": "love"}, 400, {}),
            ("an option that isn't there", "api/looks/%d/no-such-option/feedback" % n, {"verdict": "keep"}, 404, {}),
            ("a round that isn't there", "api/looks/99/%s/feedback" % first["id"], {"verdict": "keep"}, 404, {}),
            ("a field nobody asked for", "api/looks/%d/%s/feedback" % (n, first["id"]), {"verdict": "keep", "path": "../x"}, 400, {}),
            ("a note that is too long", "api/looks/%d/%s/feedback" % (n, first["id"]), {"note": "x" * 2001}, 400, {}),
            ("more that isn't yes or no", "api/looks/%d/%s/feedback" % (n, first["id"]), {"more": "yes"}, 400, {}),
            ("a verdict where only a note is taken", "api/looks/%d/%s/feedback" % (note_round, note_only["id"]), {"verdict": "keep"}, 400, {}),
            ("a round note with no text", "api/looks/%d/note" % n, {"note": "hi"}, 400, {}),
            ("a page from somewhere else", "api/looks/%d/%s/feedback" % (n, first["id"]), {"verdict": "keep"}, 403, {"Origin": "http://elsewhere.example"}),
            ("something that isn't JSON", "api/looks/%d/%s/feedback" % (n, first["id"]), {"verdict": "keep"}, 415, {"Content-Type": "text/plain"}),
            ("a path with dots in it", "api/looks/%d/../feedback" % n, {"verdict": "keep"}, 404, {}),
        ):
            status, said = post(base, path, body, extra)
            check("%s is refused (%d)" % (label, want), status == want and "error" in said, (status, said))
        check("nothing was written", saved() is None)

        print("  page: every option, every picture, no sideways scroll on a phone")
        page = Page(base)
        page.size(*PHONE)
        for earlier in lab["rounds"]:  # (every round stays on the page; the newest is looked at last, and answered below)
            theirs = [o for s in earlier["sections"] for o in s["options"]]
            page.open("#/looks/%d" % earlier["round"] if earlier is not round_ else "#/looks")
            page.until("document.querySelectorAll('.looklab-option[id]').length >= %d && document.querySelector('.looklab-kicker').textContent.includes('round %d')" % (len(theirs), earlier["round"]))
            ids = json.loads(page.value("JSON.stringify([...document.querySelectorAll('.looklab-option[id]')].map((e) => e.id.slice(5)))"))
            check("round %d: all %d options are on the page, by id" % (earlier["round"], len(theirs)), ids == [o["id"] for o in theirs], ids)
            for o in theirs:
                for p in o.get("pictures") or []:
                    for key in ("file", "prompt"):
                        if p.get(key):
                            with urllib.request.urlopen(base + "looks/round-%d/%s" % (earlier["round"], p[key])) as got:
                                check("%s is served" % p[key], got.status == 200 and int(got.headers["Content-Length"]) > 100)
            check("round %d: the page is no wider than the phone" % earlier["round"], page.value("document.documentElement.scrollWidth <= window.innerWidth"), page.value("document.documentElement.scrollWidth"))
            if any(o.get("spec") for o in theirs):
                check("the spec is on the page, rule by rule", page.value("document.querySelectorAll('.looklab-spec-rules li').length") == len(lab["spec"]["rules"]))
            if any(o.get("play") for o in theirs):
                check("every vignette has its caption", page.value("document.querySelectorAll('.looklab-play').length") == sum(1 for o in theirs if o.get("play")))
            if len(lab["rounds"]) > 1:
                check("the other rounds are a tap away", page.value("document.querySelectorAll('.looklab > .versions a').length") == len(lab["rounds"]))
        check("a button is big enough for a thumb", page.value("Math.min(...[...document.querySelectorAll('.looklab-chips .chip')].map((c) => c.getBoundingClientRect().height)) >= 44"))
        if shots_dir:
            page.picture(os.path.join(shots_dir, "looklab-phone-top.png"))

        print("  answer: each tap is saved at once")
        card = "#look-%s" % first["id"]
        tap(page, card + " .looklab-keep")
        page.until("document.querySelector(%s).textContent.startsWith('Saved')" % json.dumps(card + " .looklab-said"), 10)
        mine = saved()["rounds"][str(n)]["options"][first["id"]]
        check("Keep is in feedback.json, with the time", mine.get("verdict") == "keep" and mine.get("at"), mine)
        tap(page, card + " .looklab-more")
        time.sleep(0.5)
        check("\"More like this\" is saved", saved()["rounds"][str(n)]["options"][first["id"]].get("more") is True)
        page.value("(() => { const t = document.querySelector(%s); t.value = 'Thicker line. Try it on the troll.'; })()" % json.dumps(card + " textarea"))
        tap(page, card + " .looklab-save")
        time.sleep(0.6)
        mine = saved()["rounds"][str(n)]["options"][first["id"]]
        check("the note is saved, and the verdict kept", mine.get("note") == "Thicker line. Try it on the troll." and mine.get("verdict") == "keep" and mine.get("more") is True, mine)
        check("the tally counts it", "1 keep" in page.value("document.querySelector('.looklab-tally').textContent"))
        check("the card shows the verdict", page.value("document.querySelector(%s).dataset.verdict" % json.dumps(card)) == "keep")
        if shots_dir:
            page.picture(os.path.join(shots_dir, "looklab-phone-answered.png"))
        page.value("(() => { const t = document.querySelector('#looks-round-note textarea'); t.value = 'More wood. Fewer pegs.'; })()")
        tap(page, "#looks-round-note .looklab-save")
        time.sleep(0.6)
        check("the round's note is saved", (saved()["rounds"][str(n)].get("note") or {}).get("text") == "More wood. Fewer pegs.", saved()["rounds"][str(n)])
        check("every save is in the history, in order", [h.get("option") for h in saved()["history"]] == [first["id"]] * 3 + [None], saved()["history"])
        tap(page, card + " .looklab-keep")
        time.sleep(0.6)
        check("a second tap takes the verdict back", saved()["rounds"][str(n)]["options"][first["id"]].get("verdict") is None)
        tap(page, card + " .looklab-drop")
        time.sleep(0.6)

        print("  again: the page shows what was saved")
        page.open("#/looks")
        page.until("document.querySelectorAll('.looklab-option[id]').length >= %d" % len(options))
        check("Drop is pressed", page.value("document.querySelector(%s).getAttribute('aria-pressed')" % json.dumps(card + " .looklab-drop")) == "true")
        check("\"More like this\" is pressed", page.value("document.querySelector(%s).getAttribute('aria-pressed')" % json.dumps(card + " .looklab-more")) == "true")
        check("the note is in its box", page.value("document.querySelector(%s).value" % json.dumps(card + " textarea")) == "Thicker line. Try it on the troll.")
        check("the round's note is in its box", page.value("document.querySelector('#looks-round-note textarea').value") == "More wood. Fewer pegs.")
        digest = subprocess.run([sys.executable, os.path.join(HERE, "looklab.py"), "feedback"], env=dict(os.environ, FORGE_LOOKS=looks), capture_output=True, text=True).stdout
        check("`looklab.py feedback` reads it back for the next round", first["id"] in digest and "MORE LIKE THIS" in digest and "More wood. Fewer pegs." in digest, digest)
        if shots_dir:
            for name, selector in [(s["id"], "#look-" + s["options"][0]["id"]) for s in round_["sections"]]:
                page.value("document.querySelector(%s)?.scrollIntoView({block: 'start'})" % json.dumps(selector))
                loaded(page, selector)
                time.sleep(0.5)
                page.picture(os.path.join(shots_dir, "looklab-phone-%s.png" % name))
            page.size(*DESKTOP)
            page.open("#/looks")
            page.until("document.querySelectorAll('.looklab-option[id]').length >= %d" % len(options))
            for name, selector in [("top", ".looklab")] + [(s["id"], "#look-" + s["options"][-1]["id"]) for s in round_["sections"][:2]]:
                page.value("document.querySelector(%s)?.scrollIntoView({block: 'start'})" % json.dumps(selector))
                loaded(page, selector)
                time.sleep(0.5)
                page.picture(os.path.join(shots_dir, "looklab-desktop-%s.png" % name))
            page.size(*PHONE)

        print("  front: the front page links to it")
        page.open("#/")
        page.until("Boolean(document.querySelector('.looklab-front'))", 30)
        check("the front page has the look lab's card", page.value("document.querySelector('.looklab-front').getAttribute('href')") == "#/looks")
        check("and the masthead a link", page.value("Boolean(document.querySelector('.site-nav a[href=\"#/looks\"]'))"))
        print("look lab: all ok")
    finally:
        if page:
            page.close()
        server.terminate()
        shutil.rmtree(looks, ignore_errors=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots")
    run(parser.parse_args().shots)
