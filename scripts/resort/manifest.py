"""What the resort page may load, written to resort/manifest.json. Free.

    python3 scripts/resort/manifest.py

Lists what is on disk now: the resort's own small meshes (resort/meshes/), the cottage's (cottage/meshes/), the
people's card sheets (resort/cards/), the rough stand-ins of raw TRELLIS meshes (resort/rough/), the pictures things
were made from (resort/pictures/), the far views (resort/postcards/) and the rigged puppets. A piece that is not
listed is drawn as a plain block of its size, so the page works at every stage of the making.
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = os.path.join(REPO, "resort")


def names(folder, ext):
    return sorted(f[:-len(ext)] for f in os.listdir(folder) if f.endswith(ext)) if os.path.isdir(folder) else []


def main():
    figures = {}
    for who in names(os.path.join(R, "cards"), ".json"):
        for base in ("resort/figures", "cottage/figures"):
            if os.path.exists(os.path.join(REPO, base, who, who + "-walk.glb")):
                figures[who] = {"walk": "%s/%s/%s-walk.glb" % (base, who, who),
                                "still": "%s/%s/%s" % (base, who, "lowpoly.glb" if base.startswith("resort") else "profiles/lowpoly.glb")}
    doc = {
        "about": "What the resort page may load (scripts/resort/manifest.py). A piece not listed here is drawn as a plain block.",
        "meshes": {**{n: "cottage/meshes/%s.glb" % n for n in names(os.path.join(REPO, "cottage", "meshes"), ".glb")},
                   **{n: "resort/meshes/%s.glb" % n for n in names(os.path.join(R, "meshes"), ".glb")}},
        "cards": names(os.path.join(R, "cards"), ".json"),
        "rough": names(os.path.join(R, "rough"), ".glb"),
        "pictures": names(os.path.join(R, "pictures"), ".jpg"),
        "postcards": names(os.path.join(R, "postcards"), ".png"),
        "figures": figures,
    }
    json.dump(doc, open(os.path.join(R, "manifest.json"), "w"), indent=1)
    print("MANIFEST %d meshes (%d the resort's own), %d sheets of cards, %d rough stand-ins, %d pictures, %d far views, %d puppets" % (
        len(doc["meshes"]), len(names(os.path.join(R, "meshes"), ".glb")), len(doc["cards"]), len(doc["rough"]), len(doc["pictures"]), len(doc["postcards"]), len(figures)))


if __name__ == "__main__":
    main()
