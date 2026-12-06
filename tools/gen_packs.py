#!/usr/bin/env python3
"""Every booster pack's art (Ember Poster): a rendered battle scene under a crinkled foil wrapper with crimped seals,
an embossed foil border, a struck coin badge and a gold-leaf title (tools/pack_art/wrapper.py says how).

The scenes come from tools/gen_pack_scenes.py (Blender, slow; it writes build/pack_art/s/). This script composites
them into assets/gen/packs/, 300 x 480 each, as layers the game stacks (scripts/deck/pack_art.gd):
  <id>.png          the back: scene + wrapper           <id>_foil.png   where the foil sweep shows (L)
  <id>_pop.png      the hero, cropped (rect in json)     <id>_front.png  the kicker and title, cropped (rect in json)
  <id>_pop_glow.png the hero's soft glow and shadow, a sixth of the size (rect in json: the game stretches it back)
  foil_normal.png   one crinkle / seal / border normal map for every pack's glints
Fixed packs (a hero and a baked title each):
  age_1 .. age_10   one per campaign age (the free pack after a fight, the shop's Age booster)
  shop_attack, shop_recruit, shop_support, shop_elite, shop_mythic, legend
Army and boss packs share a back and get their own hero; the game writes their title:
  plate_1 .. plate_10 + army_<art>   an army's lead troop, two of its troops and its flag on its age's battlefield
  boss + boss_<art>                  each of the 47 bosses on the one burning skyline
Wrapper finishes (tools/pack_art/finishes.py), the cosmetic foils of the rarer boosters, laid over any back by the game:
  fin_<finish>.png  its paint             fin_<finish>_fx.png  its cut / foil / anim / stain mask
packs.json: the frame, the tear strip, where the words go, every pack, army and boss, and the finishes.

Usage: python3 tools/gen_packs.py [id ...]   (everything, or just these ids; packs.json is always rewritten)
       python3 tools/gen_packs.py --finishes (just the finishes: needs no scenes; packs.json keeps everything else)
"""
import glob
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "pack_art"))
sys.path.insert(0, HERE)
import armies  # noqa: E402
import campaign_stages as CS  # noqa: E402
import finishes as FIN  # noqa: E402
import wrapper as WR  # noqa: E402
from packlib import OH, OW, hexc  # noqa: E402

OUT = os.path.join(ROOT, "assets", "gen", "packs")
SCN = os.path.join(ROOT, "build", "pack_art", "s")
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
SHORT = ["ANCIENT", "CLASSICAL", "LEGENDS", "MYTH", "MEDIEVAL", "GUNPOWDER", "REVOLUTION", "WORLD WARS", "MODERN", "FAR FUTURE"]
# an age's colour: main, deep, light accent (no olive, no khaki)
AGE_COL = [("d08a2a", "4a2a0c", "ffd890"), ("b8323a", "3c0c12", "ffb0a0"), ("3a62c4", "101c44", "b8ccff"),
           ("8a46d8", "24104a", "e2c4ff"), ("1f9a68", "06301e", "a8f0cc"), ("1688a8", "062a3a", "a8e8f8"),
           ("d8ccb0", "4a3e2a", "fff6dc"), ("c0541e", "3a1406", "ffc09a"), ("7898bc", "1a2638", "d8e6f6"),
           ("18d0d8", "0a0a24", "ff5ae0")]
BOSS_COL = ("c0201c", "0c0406", "ffcc70")
SHOP = [("shop_attack", "ATTACK", "WAR CAMP · BRAWLERS", ("c43a2a", "2a0a08", "ffb890"), "sword", False),
        ("shop_recruit", "RECRUIT", "WAR CAMP · ALL COMERS", ("aeb6c8", "1a1e28", "eef2fa"), "banner", False),
        ("shop_support", "SUPPORT", "WAR CAMP · BANNERS & DRUMS", ("2f9a6a", "0a2a1c", "b0f0cc"), "banner", False),
        ("shop_elite", "ELITE", "RARE OR BETTER", ("4a7ae0", "0c1840", "d0e0ff"), "star", False),
        ("shop_mythic", "MYTHIC", "EPIC OR BETTER", ("a050e8", "1c0838", "ffd0ff"), "gem", True)]
STRIP = int(round(WR.STRIP * OH / 384))  # shipped rows above the perforation
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=1
compress/lossy_quality=0.8
mipmaps/generate=true
"""


def C(t):
    return tuple(hexc(h) for h in t)


def scene(name):
    p = os.path.join(SCN, name + ".png")
    if not os.path.exists(p):
        sys.exit("missing %s: run tools/gen_pack_scenes.py first" % p)
    return p


RECTS_PATH = os.path.join(SCN, "rects.json")
RECTS = json.load(open(RECTS_PATH)) if os.path.exists(RECTS_PATH) else {}  # cropped layers' rects, kept for partial runs


def save(im, name, rect=None, mips=True, lossless=False):
    if rect is not None:
        RECTS[name] = rect
    im.save(os.path.join(OUT, name + ".png"), optimize=True)
    imp = os.path.join(OUT, name + ".png.import")
    if not os.path.exists(imp):  # the game ships these lossy (WebP); godot --headless --import fills in the rest
        t = IMPORT if mips else IMPORT.replace("mipmaps/generate=true", "mipmaps/generate=false")
        if lossless:  # a mask whose channels are data: kept exact, and its colour kept where its alpha is 0
            t = t.replace("compress/mode=1", "compress/mode=0") + "process/fix_alpha_border=false\n"
        open(imp, "w").write(t)


def finishes():
    """Every wrapper finish's two layers; returns the packs.json block."""
    out = dict(FIN.table(), finishes={})
    for fid in FIN.FINISHES:
        paint, fx, e = FIN.build(fid)
        save(paint, "fin_" + fid)
        save(fx, "fin_%s_fx" % fid, lossless=True)
        out["finishes"][fid] = e
        print("fin_" + fid, flush=True)
    return out


def fixed():
    P = []
    for i in range(10):
        P.append({"id": "age_%d" % (i + 1), "kind": "era", "title": SHORT[i], "num": ROMAN[i], "col": C(AGE_COL[i]),
                  "sub": "AGE %s · %s" % (ROMAN[i], CS.AGES[i].split(" · ", 1)[-1].upper()), "code": "AGE-" + ROMAN[i],
                  "age": "AGE " + ROMAN[i], "name": "%s Booster" % CS.AGES[i].split(" · ", 1)[-1]})
    for sid, t, sub, col, icon, prism in SHOP:
        P.append({"id": sid, "kind": "shop", "title": t, "sub": sub, "col": C(col), "num": icon, "prism": prism, "code": "CAMP",
                  "name": t.title() + " Booster"})
    P.append({"id": "legend", "kind": "legend", "title": "LEGEND", "sub": "A HERO FOR YOUR WAR COUNCIL", "num": "star",
              "col": C(("e0b040", "3a2606", "fff0b0")), "code": "LGND", "name": "Legend Booster"})
    for p in P:
        p["scene"] = scene("bg_%s_battle_post" % p["id"])
        p["cut"] = scene(p["id"] + "_battle_cut")
    return P


def shared():
    P = []
    for i in range(10):
        P.append({"id": "plate_%d" % (i + 1), "kind": "army", "num": ROMAN[i], "col": C(AGE_COL[i]), "code": "ARM-" + ROMAN[i],
                  "age": "AGE " + ROMAN[i], "scene": scene("plate_%d_battle_post" % (i + 1))})
    P.append({"id": "boss", "kind": "boss", "col": C(BOSS_COL), "code": "BOSS", "scene": scene("boss_battle_post")})
    return P


def hero(cut, P, name):
    """A hero layer and its soft glow (a sixth of the size and no mipmaps: it is all blur, and only ever stretched)."""
    h, soft = WR.hero_pop(cut, P)
    img, rect = WR.crop(h)
    save(img, name, rect)
    img, rect = WR.crop(soft, shrink=6)
    save(img, name + "_glow", rect, mips=False)


def make(P, want):
    """A pack's back, foil, front (and pop when it has a hero). Returns its packs.json entry."""
    e = {"kind": P["kind"]}
    if P.get("name"):
        e["name"] = P["name"]
    if want and P["id"] not in want:
        return e, False
    img, foil = WR.back(P)
    fr, fholo = WR.front(P)
    foil = foil.clip(0, 1)
    foil = foil + fholo * 0.9 * (1 - foil)
    save(img, P["id"])
    save(WR.foil_img(foil), P["id"] + "_foil")
    fimg, frect = WR.crop(fr)
    save(fimg, P["id"] + "_front", frect)
    if P.get("cut"):
        hero(P["cut"], P, P["id"] + "_pop")
    return e, True


def main():
    want = set(a for a in sys.argv[1:] if not a.startswith("--"))
    os.makedirs(OUT, exist_ok=True)
    if "--finishes" in sys.argv:
        path = os.path.join(OUT, "packs.json")
        meta = json.load(open(path))
        meta["finish"] = finishes()
        json.dump(meta, open(path, "w"), indent=1)
        print("packs.json: %d finishes" % len(meta["finish"]["finishes"]))
        return
    if not want:
        for f in glob.glob(os.path.join(OUT, "*.png")) + glob.glob(os.path.join(OUT, "*.png.import")):
            os.remove(f)
        save(WR.shared_normal(), "foil_normal")
    packs, arm, bos = {}, {}, {}
    for P in fixed() + shared():
        e, did = make(P, want)
        packs[P["id"]] = e
        if did:
            print(P["id"], flush=True)
    R = armies.rows()
    for art, r in sorted(R.items()):
        boss = r["boss"] is not None
        key = ("boss_%d" if boss else "army_%d") % art
        age = r["age"]
        col = C(BOSS_COL) if boss else C(AGE_COL[age - 1])
        if not want or key in want:
            hero(scene(key), {"kind": "boss" if boss else "army", "col": col}, key)
            print(key, flush=True)
        if boss:
            bos[str(art)] = {"title": r["boss_name"].upper(), "sub": r["army"].upper(), "age": age}
        else:
            arm[str(art)] = {"title": r["army"].upper(), "sub": "AGE %s · STAGE %d" % (ROMAN[age - 1], r["wave"]),
                             "plate": "plate_%d" % age, "age": age}
    for pid, e in packs.items():
        for layer in ("pop", "pop_glow", "front"):
            if "%s_%s" % (pid, layer) in RECTS:
                e[layer] = RECTS["%s_%s" % (pid, layer)]
    for d, pre in ((arm, "army_%s"), (bos, "boss_%s")):
        for art, e in d.items():
            e["pop"] = RECTS[pre % art]
            e["pop_glow"] = RECTS[pre % art + "_glow"]
    k = OH / 384
    meta = {"version": 2, "size": [OW, OH], "strip": STRIP,
            "kick_y": round(WR.KICK_Y * k, 1), "title_y": round(WR.TITLE_Y * k, 1), "title_w": round(WR.TITLE_W * k, 1),
            "title_px": round(WR.TITLE_PX * k * 0.82, 1), "sub_y": round(WR.SUB_Y * k, 1),
            "packs": packs, "armies": arm, "bosses": bos, "finish": finishes(),
            "ages": [{"name": CS.AGES[i], "first": (CS.AGE_END[i - 1] + 1) if i else 1, "last": CS.AGE_END[i]} for i in range(10)]}
    json.dump(meta, open(os.path.join(OUT, "packs.json"), "w"), indent=1)
    json.dump(RECTS, open(RECTS_PATH, "w"))
    print("packs.json: %d packs, %d armies, %d bosses" % (len(packs), len(arm), len(bos)))


if __name__ == "__main__":
    main()
