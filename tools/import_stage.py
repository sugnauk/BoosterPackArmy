#!/usr/bin/env python3
"""Import a stage's art from a zip: units/*.png (side views, plus optional <unit>_front.png and <unit>_back.png)
and roster.csv (level, army, unit, role, file, width_px, height_px,
anchor). Copies the sprites to design/art/wNNN/ (the featured boss as boss_<name>.png), writes sprites.json in the
roster's order and adds the stage to design/art/README.md.

Usage: python3 tools/import_stage.py <stage.zip>
"""
import csv
import io
import json
import os
import re
import sys
import zipfile

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def main():
    z = zipfile.ZipFile(sys.argv[1])
    names = {os.path.normpath(n): n for n in z.namelist()}
    rcsv = next(n for n in z.namelist() if n.endswith("roster.csv"))
    base = os.path.dirname(rcsv)
    rows = list(csv.DictReader(io.TextIOWrapper(z.open(rcsv), encoding="utf-8")))
    wave = int(rows[0]["level"])
    army = rows[0]["army"]
    od = os.path.join(ROOT, "design", "art", "w%03d" % wave)
    os.makedirs(od, exist_ok=True)
    meta = {"wave": wave, "army": army, "source": os.path.basename(sys.argv[1]), "sprites": []}
    for r in rows:
        src = names[os.path.normpath(os.path.join(base, r["file"]))]
        im = Image.open(io.BytesIO(z.read(src))).convert("RGBA")
        a = np.array(im)
        if ((a[..., 3] > 0) & (a[..., 3] < 255)).any():
            print("warning: %s has soft (semi-transparent) pixels" % r["file"])
        boss = "boss" in r["role"].lower()
        name = ("boss_" if boss else "") + slug(r["unit"] if boss else os.path.splitext(os.path.basename(r["file"]))[0])
        im.save(os.path.join(od, name + ".png"))
        # the front and back views, when supplied (<file>_front.png, <file>_back.png)
        views = []
        for v in ("front", "back"):
            stem, ext = os.path.splitext(r["file"])
            key = os.path.normpath(os.path.join(base, stem + "_" + v + ext))
            if key in names:
                Image.open(io.BytesIO(z.read(names[key]))).convert("RGBA").save(os.path.join(od, "%s_%s.png" % (name, v)))
                views.append(v)
        bb = im.getbbox()
        meta["sprites"].append({"name": name, "unit": ("BOSS: " if boss else "") + r["unit"], "role": r["role"],
                                "w": im.width, "h": im.height, "art_h": bb[3] - bb[1], "views": ["side"] + views})
        print("%-22s %-28s %dx%d  %s" % (name, r["unit"], im.width, im.height, " ".join(["side"] + views)))
    with open(os.path.join(od, "sprites.json"), "w") as f:
        json.dump(meta, f, indent=1)
    # the art README's table
    p = os.path.join(ROOT, "design", "art", "README.md")
    s = open(p).read()
    if not re.search(r"^\| %d \|" % wave, s, re.M):
        boss = next((m["unit"][6:] for m in meta["sprites"] if m["unit"].startswith("BOSS: ")), "")
        hs = [m["art_h"] for m in meta["sprites"] if m["w"] <= 24]
        line = "| %d | %s%s | Imported from %s (soldiers %d-%d px). |" % (
            wave, army, (" + " + boss) if boss else "", meta["source"], min(hs) if hs else 0, max(hs) if hs else 0)
        s = s.rstrip("\n") + "\n" + line + "\n"
        open(p, "w").write(s)
    print("wave %d (%s): %d sprites" % (wave, army, len(rows)))


if __name__ == "__main__":
    main()
