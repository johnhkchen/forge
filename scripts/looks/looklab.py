"""The look lab: rounds of options for how the game should look, and what the director said about each.

    python3 scripts/looks/looklab.py feedback [ROUND]     what the director said, for whoever makes the next round
    python3 scripts/looks/looklab.py check                every round's pictures and prompts are where round.json says

A round is looks/round-<n>/round.json: sections, each a list of options. An option has an id that never changes
once a round is shown ("m-cloisonne-painted"), a name, one line of why it is here, its pictures (each with the
prompt that made it beside it, img/<name>.prompt), and its rules, each paired with the pipeline reason for it.
looks/toon-matter.json is the draft material spec, shown as the last section of the newest round.

The director's feedback is one file, looks/feedback.json, and the gallery is the only thing that writes it
(POST /api/looks/<round>/<option>/feedback and /api/looks/<round>/note, scripts/gallery.py). Every word is
checked here first: the round and the option must exist, a verdict is keep, maybe or drop, and a note is short.

    {"rounds": {"1": {"note":    {"text": "...", "at": "2026-11-29 21:40"},
                      "options": {"m-cloisonne-painted": {"verdict": "keep", "more": true, "note": "...",
                                                          "at": "2026-11-29 21:41"}}}},
     "history": [{"at": "...", "round": 1, "option": "m-cloisonne-painted", "verdict": "keep", ...}]}

"rounds" is how things stand now; "history" is every save in order, so a changed mind is not lost. `more` means
"more like this": the next round should branch from that option. The next round reads it with `feedback` above
(or Lab().feedback_for(n)), keeps an option's id if it carries it forward, and gives new options new ids.
"""
import json
import os
import re
import sys
import threading
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOOKS = os.environ.get("FORGE_LOOKS") or os.path.join(ROOT, "looks")  # (a test points this at a copy, so it never writes the real feedback)
VERDICTS = ("keep", "maybe", "drop")
NOTE_CHARS = 2000
ROUND = re.compile(r"^[1-9][0-9]{0,2}$")
OPTION = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
WRITING = threading.Lock()  # the gallery answers several phones at once; one save at a time


def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w") as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(temp, path)


def now():
    return time.strftime("%Y-%m-%d %H:%M", time.localtime())


class Lab:
    def __init__(self, folder=LOOKS):
        self.folder = folder
        self.path = os.path.join(folder, "feedback.json")

    # ---- reading ----

    def rounds(self):
        """Every round's round.json, oldest first."""
        out = []
        for name in os.listdir(self.folder) if os.path.isdir(self.folder) else []:
            card = read_json(os.path.join(self.folder, name, "round.json")) if name.startswith("round-") and ROUND.match(name[6:]) else None
            if card and card.get("round") == int(name[6:]):
                out.append(card)
        return sorted(out, key=lambda r: r["round"])

    def round(self, n):
        if not ROUND.match(str(n)):
            raise ValueError("no such round")
        card = read_json(os.path.join(self.folder, "round-%d" % int(n), "round.json"))
        if not card:
            raise ValueError("no such round")
        return card

    @staticmethod
    def options(card):
        return {o["id"]: o for s in card.get("sections") or [] for o in s.get("options") or []}

    def feedback(self):
        said = read_json(self.path) or {}
        said.setdefault("rounds", {})
        said.setdefault("history", [])
        return said

    def summary(self):
        """What the page needs: every round, the spec, and the feedback as it stands."""
        return {"rounds": self.rounds(), "spec": read_json(os.path.join(self.folder, "toon-matter.json")),
                "feedback": self.feedback()["rounds"], "verdicts": list(VERDICTS), "note_chars": NOTE_CHARS}

    def feedback_for(self, n):
        """One round's feedback, option by option, with each option's name: what the next round starts from."""
        card = self.round(n)
        said = self.feedback()["rounds"].get(str(card["round"])) or {}
        options = []
        for section in card.get("sections") or []:
            for o in section.get("options") or []:
                mine = (said.get("options") or {}).get(o["id"]) or {}
                options.append({"id": o["id"], "section": section["id"], "name": o["name"], "verdict": mine.get("verdict"),
                                "more": bool(mine.get("more")), "note": mine.get("note") or "", "at": mine.get("at")})
        return {"round": card["round"], "note": said.get("note"), "options": options}

    # ---- writing (each one checked) ----

    def say(self, n, option, body):
        """The director's word on one option: any of verdict (keep, maybe, drop, or null to take it back), more
        (more like this: true or false) and note (text; empty takes it back). What is not sent stays as it was."""
        card = self.round(n)
        if not OPTION.match(str(option)) or option not in self.options(card):
            raise ValueError("no such option")
        if not isinstance(body, dict) or not body or set(body) - {"verdict", "more", "note"}:
            raise ValueError("send any of: verdict, more, note")
        change = {}
        if "verdict" in body:
            if body["verdict"] is not None and body["verdict"] not in VERDICTS:
                raise ValueError("a verdict is one of: %s" % ", ".join(VERDICTS))
            if body["verdict"] is not None and self.options(card)[option].get("verdict") is False:
                raise ValueError("this one takes a note, not a verdict")
            change["verdict"] = body["verdict"]
        if "more" in body:
            if not isinstance(body["more"], bool):
                raise ValueError("more is true or false")
            change["more"] = body["more"]
        if "note" in body:
            change["note"] = self.note(body["note"])
        with WRITING:
            said = self.feedback()
            mine = said["rounds"].setdefault(str(card["round"]), {}).setdefault("options", {}).setdefault(option, {})
            mine.update(change, at=now())
            said["history"].append(dict(change, at=mine["at"], round=card["round"], option=option))
            write_json(self.path, said)
        return mine

    def say_round(self, n, body):
        """A note on the round as a whole."""
        card = self.round(n)
        if not isinstance(body, dict) or set(body) != {"text"}:
            raise ValueError("send the note as text")
        note = {"text": self.note(body["text"]), "at": now()}
        with WRITING:
            said = self.feedback()
            said["rounds"].setdefault(str(card["round"]), {})["note"] = note
            said["history"].append({"at": note["at"], "round": card["round"], "option": None, "note": note["text"]})
            write_json(self.path, said)
        return note

    @staticmethod
    def note(text):
        if not isinstance(text, str):
            raise ValueError("a note is text")
        text = text.strip()
        if len(text) > NOTE_CHARS:
            raise ValueError("a note is at most %d characters" % NOTE_CHARS)
        if any(ord(c) < 32 and c not in "\n\t" for c in text):
            raise ValueError("a note is plain text")
        return text

    # ---- checking a round's files ----

    def problems(self):
        out = []
        for card in self.rounds():
            folder = os.path.join(self.folder, "round-%d" % card["round"])
            seen = set()
            for section in card.get("sections") or []:
                for o in section.get("options") or []:
                    if not OPTION.match(o.get("id", "")) or o["id"] in seen:
                        out.append("round %d: bad or repeated option id %r" % (card["round"], o.get("id")))
                    seen.add(o.get("id"))
                    for picture in o.get("pictures") or []:
                        for key in ("file", "prompt"):
                            if picture.get(key) and not os.path.isfile(os.path.join(folder, picture[key])):
                                out.append("round %d, %s: %s is missing" % (card["round"], o["id"], picture[key]))
        return out


if __name__ == "__main__":
    lab = Lab()
    what = sys.argv[1] if len(sys.argv) > 1 else "feedback"
    if what == "check":
        found = lab.problems()
        print("\n".join(found) or "every picture and prompt is there")
        sys.exit(1 if found else 0)
    n = sys.argv[2] if len(sys.argv) > 2 else (lab.rounds() or [{"round": 1}])[-1]["round"]
    said = lab.feedback_for(n)
    print("Round %d" % said["round"])
    print("On the round as a whole: %s" % ((said["note"] or {}).get("text") or "(nothing yet)"))
    for o in said["options"]:
        if o["verdict"] or o["more"] or o["note"]:
            print("\n%-26s %-5s %s  %s" % (o["id"], o["verdict"] or "-", "MORE LIKE THIS" if o["more"] else "", o["name"]))
            if o["note"]:
                print("    " + o["note"].replace("\n", "\n    "))
    quiet = [o["id"] for o in said["options"] if not (o["verdict"] or o["more"] or o["note"])]
    print("\nNothing said yet about: %s" % (", ".join(quiet) or "(none)"))
