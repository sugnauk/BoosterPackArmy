"""Honours card faces: the art for the art-first face that finish cards wear (scripts/deck/card_face.gd), and the finish
table it reads (data/deck/finishes.json).

    python3 tools/gen_honours.py

Writes, into assets/gen/honours/ (240x336, the 120x168 card grid at 2x):
  under_<tier>.png   frame, edge motif, scrims and the rules panel: drawn over the art, under the finish pass
  top_<tier>.png     tier-notched corner brackets, the top-left emblem, the tier badge, the info dot, the Valour Order box
  mask_<tier>.png    R = the rules panel, G = the frame ring (the finish pass leaves the panel alone)
  fx_frost.png       R = ice crystals grown in from the edges, G = their glow, B = rim haze noise
  fx_cracked.png     R = shard facet value, G = distance to the nearest crack, B = shard tilt angle
  fx_fire.png        R = rim noise, G = distance to the nearest ember crack, B = crack cell value
Tiers: bronze (B1 medal & patina), valour (V3 iron & ember), renown, glory, immortal. Standard cards keep the old face.

The drawing code is tools/honours/ (card3/card4/card5: the round-5 mockups). The finish passes themselves are shader
modes in shaders/card_face.gdshader; Fire's numbers live in FIRE below (and its uniforms), so it is easy to tweak."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "honours"))
import card3 as C  # noqa: E402
import card4 as K  # noqa: E402
import card5 as T5  # noqa: E402
from card3 import GW, GH  # noqa: E402

OUT = os.path.join(ROOT, "assets", "gen", "honours")
DATA = os.path.join(ROOT, "data", "deck", "finishes.json")
S = 4.0       # the faces: 480x672 (the 120x168 card grid at 4x), mipmapped (smooth at grid size, sharp in 3D)
S_FX = 2.0    # the finish maps
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
"""
TIERS = ["bronze", "valour", "renown", "glory", "immortal"]
OPT = {"bronze": 1, "valour": 3}

# ---------------------------------------------------------------------------------------------- the finish table
# Finishes are rolled per card (CardFinish.roll_pack), and only Rare or better cards get one. Each finish belongs to a
# rarity band and is open to that band and every band above it: four for Rare (Bronze Honour), four for Epic (Renown),
# four for Legendary, Mythic and Secret (Glory, with Gold the Immortal one and the rarest). A card rolls CHANCE[band]
# for a finish; it comes from its own band OWN_BAND of the time, else evenly from a lower band; within a band, by "w".
# Then a pack's finishes are dealt out best-first to its rarest cards, so a lower-rarity card never outshines a higher
# one. Valour is its own roll for a Rare-or-better card and stacks with a Bronze Honour surface.
BANDS = ["rare", "epic", "legendary"]
FIN = [
    # id, name, tier, shader mode, band, weight in the band
    ("holo", "Holo", "bronze", 1, "rare", 1.0),
    ("reverse", "Reverse Holo", "bronze", 2, "rare", 1.0),
    ("etched", "Etched", "bronze", 4, "rare", 1.0),
    ("frost", "Frost", "bronze", 5, "rare", 1.0),
    ("cracked", "Cracked Ice", "renown", 3, "epic", 1.0),
    ("fire", "Fire", "renown", 6, "epic", 1.0),
    ("fullart", "Full Art", "renown", 7, "epic", 1.0),
    ("scarred", "Battle-Scarred", "renown", 9, "epic", 1.0),
    ("altart", "Era Alt Art", "glory", 8, "legendary", 1.0),
    ("rainbow", "Rainbow", "glory", 10, "legendary", 1.0),
    ("starfield", "Starfield", "glory", 11, "legendary", 1.0),
    ("gold", "Gold", "immortal", 12, "legendary", 0.6),   # 0.6 / 3.6 of the band x 60% own band = 1 in 10 Legendary+ finishes
]
CHANCE = {"rare": 0.25, "epic": 0.33, "legendary": 0.5}
OWN_BAND = 0.6
# Fire A (edge flames): every number the shader's fire mode reads. Tweak here, re-run, done.
FIRE = {
    "reach": 9.0,          # how far the flames lick in from the sides (card units, of 120)
    "reach_var": 15.0,     # + this much, by the flame noise
    "taper": 10.0,         # flames are this much shorter at the top than at the bottom
    "speed": 1.0,          # flame scroll speed (card heights per cycle)
    "rim": 8.0,            # width of the charred rim
    "crackle": 1.1,        # brightness of the molten crackle in the rim
    "shimmer": 0.9,        # heat shimmer on the art near the edges (card units)
    "band": 0.6,           # strength of the orange-crimson light band
    "sparks": 90.0,        # sparks drifting up
    "cycle": 4.0,          # seconds per loop
    "hot": [1.0, 0.92, 0.6], "mid": [1.0, 0.55, 0.12], "cool": [0.75, 0.12, 0.05],
}
VALOUR = {
    "mult": 1.2,           # ATK and HP
    "odds": 15,            # 1 in N packs, on a Rare-or-better card
    "order_name": "Rally to the Colours",
    "order_text": "Units within 2 plots get +10% ATK.",
    "fx": {"k": "buff", "stat": "atk", "op": "mult", "v": 1.1, "r": 2, "to": "all"},
}
MARKS = {
    "first_muster": {"name": "First Muster", "text": "One card of a run's first pack."},
    "royal_seal": {"name": "Royal Seal", "text": "Sealed by the king: 1 in 120 packs.", "odds": 120},
    "numbered": {"name": "Numbered", "text": "One of 150: 1 in 250 packs.", "odds": 250},
    "champion": {"name": "Champion", "text": "Fought in the battle that beat an age's climax boss."},
}
# where the face's text sits (card units, 120x168): card_face.gd draws it over the overlays
LAYOUT = {
    "name": [21.5, 4.6, 90.0, 15.6], "name_x_std": 6.5, "might": [90.0, 4.4, 112.5, 15.6], "sub": [21.8, 15.4, 80.0, 21.4],
    "panel": 33, "panel_valour": 47, "ability_dy": 1.8, "stats_y": 149.4, "foot_y": 157.6, "order_dy": 14.0,
}


def overlays(tier):
    """The art-free layers of one tier's face, in card_tier()'s drawing order."""
    st = T5.style(tier, OPT[tier]) if tier in OPT else {"motif": None, "frame": None, "crest": None, "under_name": None,
                                                         "order": "plain"}
    if tier in T5.EMBLEM:
        st["crest"] = T5.EMBLEM[tier]
    valour = tier == "valour"
    c = C.Card(S)
    if st["motif"]:
        st["motif"](c)
    if st["frame"]:
        st["frame"](c)
    else:
        body, trim = {"renown": ((228, 228, 236), (255, 255, 255)), "glory": ((236, 220, 240), (255, 255, 255)),
                      "immortal": ((196, 150, 60), (255, 236, 170))}[tier]
        C.frame(c, "round", body, trim, width=2.3)
    K.gradient(c, 0, 30, 0.55, 0.0)
    pan0 = GH - (LAYOUT["panel_valour"] if valour else LAYOUT["panel"])
    K.gradient(c, pan0 - 22, GH, 0.0, 0.55)
    tint = (30, 18, 4) if tier == "immortal" else ((14, 6, 8) if valour else (8, 8, 14))
    C.panel(c, (5, pan0, GW - 5, GH - 5), 110, tint, r=3.0)
    under = c.done("round")
    mask = np.zeros((c.H, c.W, 4), np.uint8)
    mask[..., 0] = np.asarray(c.panel_mask)
    mask[..., 1] = np.asarray(c.frame_mask)
    mask[..., 3] = 255
    mask = Image.fromarray(mask, "RGBA").resize(under.size, Image.LANCZOS)
    t = C.Card(S)
    T5.notched(tier, 1.25 if tier in OPT else 1.0)(t)
    if st.get("under_name"):
        st["under_name"](t)
    if st["crest"]:
        st["crest"](t)
    C.tier_badge(t, tier, GW - 6, 16.2, 0.85)
    y = pan0 + LAYOUT["ability_dy"]
    K.info_dot(t, GW - 10, y + 3.3)
    if valour:
        _order_box(t, y + LAYOUT["order_dy"])
    from PIL import ImageDraw
    ov = K.layer(t)
    sy = GH - 18.6
    ImageDraw.Draw(ov).line(t.K(7.5, sy - 0.8, GW - 7.5, sy - 0.8), fill=(255, 255, 255, 50), width=max(1, int(0.3 * t.k)))
    t.im.alpha_composite(ov)
    return under, t.done("round"), mask


def _order_box(c, y):
    """The Valour Order block (V3 ember look) with its badge; card_face.gd writes the order's name and text in it."""
    from PIL import ImageDraw
    box = (6.0, y - 0.6, GW - 6.0, y + 12.8)
    ov = K.layer(c)
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(c.K(*box), radius=1.6 * c.k, fill=(40, 12, 6, 160), outline=(255, 120, 40, 220), width=max(1, int(0.35 * c.k)))
    d.rectangle(c.K(box[0], box[1], box[0] + 1.4, box[3]), fill=(255, 110, 30, 255))
    c.im.alpha_composite(ov)
    bx1 = GW - 8.5
    f = C.font("bold", 3.9 * c.k)
    w = f.getlength("VALOUR ORDER") / c.k + 3
    ov = K.layer(c)
    ImageDraw.Draw(ov).rounded_rectangle(c.K(bx1 - w, y + 0.8, bx1, y + 5.6), radius=1.2 * c.k, fill=(200, 80, 20, 255),
                                         outline=(240, 190, 90, 255), width=max(1, int(0.3 * c.k)))
    c.im.alpha_composite(ov)
    c.text("VALOUR ORDER", (bx1 - w, y + 1.0, bx1, y + 5.6), "bold", 3.9, (255, 230, 170), "c", shadow=False)


def fx_maps():
    c = C.Card(S_FX)
    W, H = int(GW * S_FX), int(GH * S_FX)
    sm = lambda a: np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS))
    # frost: the dendrites of Frost A, their glow, the haze noise
    den = K._dendrites(c)
    glow = K._blur(den, 1.2 * c.k)
    rng = np.random.default_rng(9)
    haze = np.asarray(Image.fromarray((rng.random((42, 30)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC)).astype(np.float32) / 255
    out = {"frost": np.dstack([sm(den), sm(np.clip(glow * 1.6, 0, 1)), sm(haze), np.full((H, W), 255, np.uint8)])}
    # cracked: Cracked Ice A's shards
    N = 110
    cell, gap, rng2 = K._voronoi(c, N, 7)
    facet = rng2.random(N)[cell]
    tilt = np.random.default_rng(70).random(N)[cell]
    out["cracked"] = np.dstack([sm(facet), sm(np.clip(gap / 0.012, 0, 1)), sm(tilt), np.full((H, W), 255, np.uint8)])
    # fire: the rim noise and the ember crackle of Fire A
    n1 = T5.noise(c, (24, 34), 31)
    cell2, gap2, _ = K._voronoi(c, 160, 35, sm=2)
    out["fire"] = np.dstack([sm(n1), sm(np.clip(gap2 / 0.012, 0, 1)), sm((cell2 * 0.13) % 1.0), np.full((H, W), 255, np.uint8)])
    return {k: Image.fromarray(v.astype(np.uint8), "RGBA") for k, v in out.items()}


def table():
    fins = {}
    for fid, name, tier, mode, band, w in FIN:
        fins[fid] = {"name": name, "tier": tier, "mode": mode, "band": band, "w": w}
    tiers = {t: {"name": C.TIER[t][0].title(), "col": list(C.TIER[t][1]), "under": "res://assets/gen/honours/under_%s.png" % t,
                 "top": "res://assets/gen/honours/top_%s.png" % t, "mask": "res://assets/gen/honours/mask_%s.png" % t}
             for t in TIERS}
    return {"_note": "Generated by tools/gen_honours.py; edit the script, not this file.",
            "finishes": fins, "tiers": tiers, "valour": VALOUR, "fire": FIRE, "marks": MARKS, "layout": LAYOUT,
            "bands": BANDS, "chance": CHANCE, "own_band": OWN_BAND}


def mipmapped(path):
    """Ask Godot for mipmaps on a frame image (it is drawn from 4x down to grid size, smoothly at every size): flips the
    flag in an existing .import (keeping its uid) or writes a new one."""
    imp = path + ".import"
    if os.path.exists(imp):
        s = open(imp).read()
        if "mipmaps/generate=false" in s:
            open(imp, "w").write(s.replace("mipmaps/generate=false", "mipmaps/generate=true"))
    else:
        open(imp, "w").write(IMPORT.replace("mipmaps/generate=false", "mipmaps/generate=true"))


def main():
    os.makedirs(OUT, exist_ok=True)
    for t in TIERS:
        under, top, mask = overlays(t)
        under.save(os.path.join(OUT, "under_%s.png" % t))
        top.save(os.path.join(OUT, "top_%s.png" % t))
        mask.save(os.path.join(OUT, "mask_%s.png" % t))
        for k in ("under", "top"):
            mipmapped(os.path.join(OUT, "%s_%s.png" % (k, t)))
        print("tier", t)
    for k, im in fx_maps().items():
        im.save(os.path.join(OUT, "fx_%s.png" % k))
        print("fx", k)
    with open(DATA, "w") as f:
        json.dump(table(), f, indent=1, ensure_ascii=False)
    print("wrote", DATA)


if __name__ == "__main__":
    main()
