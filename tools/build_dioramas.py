"""The 3D cards' dioramas: each honours card's window shows its battle as a small live scene of the game's own low-poly
models (scripts/deck/card3d/card_diorama.gd), built from the same recipe as its rendered battle art
(tools/battle_art/battles.py). This exports what the game needs of each recipe to data/deck/dioramas.json:

  units   [model key (Units3D: <faction>/<unit>), x, y, rot (degrees), clip, frame, hero]   (Blender's x, y: y away)
  props   [name (Props3D), x, y, s, rot]                                                   (missing props dropped)
  hills   [x, y, r, h, [r, g, b]];  water [x, y, sx, sy, [r, g, b]];  fires [x, y, s]
  ground, sky, suns, points (lights), ambient, fog [r, g, b, density], cam {az, el}

    python3 tools/build_dioramas.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "battle_art"))
OUT = os.path.join(ROOT, "data", "deck", "dioramas.json")


def key(glb):
    p = glb.replace("\\", "/").split("/models3d/out/")[-1]
    return p[:-4] if p.endswith(".glb") else p


def main():
    import battles
    units3d = json.load(open(os.path.join(ROOT, "data", "deck", "units3d.json")))["units"]
    props3d = json.load(open(os.path.join(ROOT, "assets", "gen", "props3d", "props3d.json")))["props"]
    r2 = lambda v: round(float(v), 2)
    out = {}
    for rid, R in sorted(battles.B.items()):
        units = []
        for u in R["units"]:
            k = key(u["glb"])
            if k not in units3d:
                continue
            units.append([k, r2(u["x"]), r2(u["y"]), r2(u.get("rot", 0)), u.get("action", "Idle"), int(u.get("frame", 0)),
                          bool(u.get("hero", False))])
        if not units or not units[0][6]:
            continue
        props = [[p["name"], r2(p["x"]), r2(p["y"]), r2(p.get("s", 1)), r2(p.get("rot", 0))]
                 for p in R.get("props", []) if p["name"] in props3d]
        pieces = R.get("pieces", [])
        post = R.get("post", {})
        fog = post.get("fog", [0.8, 0.8, 0.85])
        out[rid] = {
            "units": units,
            "props": props,
            "hills": [[r2(h["x"]), r2(h["y"]), r2(h["r"]), r2(h["h"]), [r2(c) for c in h.get("c", [0.5, 0.5, 0.5])]]
                      for h in R.get("hills", [])],
            "water": [[r2(p["x"]), r2(p["y"]), r2(p.get("sx", 100)), r2(p.get("sy", 20)), [r2(c) for c in p.get("c", [0.3, 0.4, 0.5])]]
                      for p in pieces if p["kind"] == "water"],
            "fires": [[r2(p["x"]), r2(p["y"]), r2(p.get("s", 1))] for p in pieces if p["kind"] == "fire"],
            "ground": R.get("ground", {}),
            "sky": R.get("sky", {}),
            "suns": R.get("suns", []),
            "points": R.get("points", []),
            "ambient": R.get("ambient", [0.6, 0.6, 0.65, 0.6]),
            "fog": [r2(c) for c in fog[:3]] + [r2(post.get("fog_d", 1.5))],
            "cam": {"az": R.get("cam", {}).get("az", 0), "el": R.get("cam", {}).get("el", 3)},
        }
    json.dump(out, open(OUT, "w"), separators=(",", ":"), sort_keys=True)
    print("dioramas:", len(out), "->", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
