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
    "panel": 42, "panel_valour": 56, "ability_dy": 1.6, "stats_y": 147.9, "foot_y": 158.8, "order_dy": 19.0,
    # the floating POWER number and its label (card_face.gd power_badge): set down and in from the top right corner, inside
    # the frame, so it stands out of the card rather than sitting on its edge (the Standard face's badge stays at the top)
    "power": [83.5, 4.5, 35.0, 22.5],
}
# the medal (the tier's crest, top left) is drawn by tools/honours/card5.py at the mockups' place, then set this much
# right and down (card units): its ribbon hangs from a clasp inside the frame, not from the card's top edge
CREST_SHIFT = (1.2, 5.5)
# the clasp the ribbon hangs from: its width, by tier (the ribbon's own width; Valour's crest has no ribbon)
CLASP_W = {"bronze": 7.6, "renown": 7.6, "glory": 7.6, "immortal": 8.4}
# the medal's and the POWER number's shadow on the flat face: (offset x, y, blur, strength), card units (baked into
# raised_shadow_<tier>.png for the medal; card_face.gd draws the number's); the 3D card casts its own (RAISED_CAST)
FLOAT_SHADOW = {"crest": [1.0, 1.5, 0.9, 0.7], "power": [0.8, 1.1, 0.6, 0.55]}


# ---------------------------------------------------------------------------------------------- the raised elements
# The honours face's text stands on raised pieces in the tier's metal: the name plate and the POWER badge (furthest
# forward), the rules glass and four struck-metal stat medallions. The flat card draws them baked (raised_<tier>.png,
# with raised_shadow_<tier>.png under them and raised_accent.png tinted in the card's rarity); the 3D card (Card3D) lifts each
# one off the face as a real slab at its own depth, its lettering embossed and lit. Boxes in card units (x, y, w, h).
RAISED_BOX = {
    "name": [17.0, 2.2, 69.0, 21.6],
    "power": [82.5, 5.3, 34.4, 22.0],
    "rules": [5.5, 126.2, 109.0, 21.4],
    "rules_valour": [5.5, 112.2, 109.0, 35.4],
    # the stat badges: a round medallion each, its icon struck in it (the number stands beside it)
    "stats": [[7.5 + i * 26.25 - 0.5, 147.9, 9.2, 9.2] for i in range(4)],
    "crest": [2.0 + CREST_SHIFT[0], CREST_SHIFT[1] - 1.0, 18.4, 25.6],
}
# (deep, mid, bright) of each tier's metal: bronze, iron and ember (Valour), gilt (Renown), polished gold (Glory),
# molten gold (Immortal)
METAL = {"bronze": [(92, 48, 22), (184, 112, 58), (255, 204, 150)], "valour": [(52, 40, 40), (132, 108, 104), (250, 196, 120)],
         "renown": [(110, 84, 36), (214, 182, 112), (255, 244, 205)], "glory": [(122, 84, 14), (236, 186, 64), (255, 248, 210)],
         "immortal": [(96, 40, 6), (228, 140, 30), (255, 226, 140)]}
# the pieces whose letters float free (no plate, no frame): the name and the POWER number
# and, standing just off the face at slightly different depths (a fine texture as the card turns), the class line, the
# ability's name and rule, the stat numbers (level with their medallions), the footer, and the crest
FLOAT = ["name", "power", "sub", "abil", "rule", "statn", "foot", "crest"]
# how far forward each piece stands (world units in front of the card's face) and how thick it is
RAISED_DEPTH = {"name": [0.075, 0.05], "power": [0.085, 0.056], "stats": [0.012, 0.016], "rules": [0.016, 0.008],
                "sub": [0.05, 0.016], "abil": [0.031, 0.01], "rule": [0.026, 0.005], "statn": [0.012, 0.016], "foot": [0.004, 0.006],
                "crest": [0.034, 0.03]}
# the floating pieces that cast a shadow of their own shape on the 3D card's face: [strength, reach] (how far at most it
# falls from them, world units: a card unit is 0.01); the rest only glow
RAISED_CAST = {"crest": [0.72, 0.028], "power": [0.6, 0.03]}


def _boxes(valour=False):
    B = RAISED_BOX
    out = [("name", B["name"]), ("power", B["power"]), ("rules", B["rules_valour"] if valour else B["rules"])]
    out += [("stats", b) for b in B["stats"]]
    return out


def raised(tier):
    """The tier's raised pieces (RGBA, the card at 4x), the rarity accent lines (white), and their soft shadow."""
    from PIL import ImageDraw, ImageFilter
    k = S * 4  # supersampled
    W_, H_ = int(GW * k), int(GH * k)
    lo, mid, hi = [np.array(c, np.float32) for c in METAL[tier]]
    out = np.zeros((H_, W_, 4), np.float32)
    acc = Image.new("L", (W_, H_), 0)
    shadow = Image.new("L", (W_, H_), 0)
    yy = np.arange(H_, dtype=np.float32)[:, None] / k
    xx = np.arange(W_, dtype=np.float32)[None, :] / k

    def rmask(box, r):
        m = Image.new("L", (W_, H_), 0)
        x, y, w, h = box
        ImageDraw.Draw(m).rounded_rectangle([x * k, y * k, (x + w) * k, (y + h) * k], radius=r * k, fill=255)
        return np.asarray(m, np.float32) / 255.0

    def comp(rgb, a):
        a = np.clip(a, 0, 1)[..., None]
        out[..., :3] = rgb * a + out[..., :3] * (1 - a)
        out[..., 3:] = a + out[..., 3:] * (1 - a)

    for kind, box in _boxes(tier == "valour"):
        if kind in FLOAT:
            continue  # the name and the POWER number float: their letters alone, no plate
        x, y, w, h = box
        glass = kind == "rules"
        r = 2.4 if kind != "stats" else h / 2.0
        rim = 0.75 if glass else (1.3 if kind != "stats" else 1.0)
        outer = rmask(box, r)
        inner = rmask((x + rim, y + rim, w - 2 * rim, h - 2 * rim), max(0.3, r - rim))
        ImageDraw.Draw(shadow).rounded_rectangle([x * k, y * k, (x + w) * k, (y + h) * k], radius=r * k, fill=255)
        # the metal rim: lit from the top left (a bright chamfer above and left, a deep one below and right)
        t = np.clip((yy - y) / h, 0, 1) * 0.7 + np.clip((xx - x) / w, 0, 1) * 0.3
        metal = hi * (1 - t[..., None]) * 0.55 + mid * 0.45 + lo * t[..., None] * 0.55
        ring = outer - inner
        edge_hi = np.clip(outer - rmask((x + 0.35, y + 0.35, w - 0.35, h - 0.35), r), 0, 1)
        edge_lo = np.clip(outer - rmask((x, y, w - 0.35, h - 0.35), r), 0, 1)
        metal = metal + edge_hi[..., None] * 60 - edge_lo[..., None] * 70
        comp(metal, ring)
        if glass:
            # the rules glass: a smoky tint with a gloss falling from its top edge
            g = np.clip(1.0 - (yy - y) / (h * 0.45), 0, 1) ** 2
            rgb = np.array([16, 18, 28], np.float32) * (1 - g[..., None]) + np.array([235, 240, 255], np.float32) * g[..., None]
            comp(rgb, inner * (0.42 + 0.14 * g))
        else:
            # the enamel field: deep, a soft sheen at the top, a fine inner keyline of the metal
            g = np.clip(1.0 - (yy - y - rim) / (h * 0.5), 0, 1)
            rgb = np.array([12, 12, 18], np.float32) + np.array([40, 40, 54], np.float32) * g[..., None]
            comp(rgb, inner * 0.9)
            key = inner - rmask((x + rim + 0.35, y + rim + 0.35, w - 2 * rim - 0.7, h - 2 * rim - 0.7), max(0.3, r - rim - 0.35))
            comp(mid * 0.8, np.clip(key, 0, 1) * 0.8)
            # the rarity accent: a thin enamel line just inside the rim
            a = inner - rmask((x + rim + 0.5, y + rim + 0.5, w - 2 * rim - 1.0, h - 2 * rim - 1.0), max(0.3, r - rim - 0.5))
            ImageDraw.Draw(acc)  # (kept for clarity)
            acc = Image.fromarray(np.maximum(np.asarray(acc, np.float32), np.clip(a - np.clip(key, 0, 1), 0, 1) * 255).astype(np.uint8))
    size = (int(GW * S), int(GH * S))
    im = Image.fromarray(np.clip(out * np.array([1, 1, 1, 255], np.float32), 0, 255).astype(np.uint8), "RGBA").resize(size, Image.LANCZOS)
    a = np.zeros((H_, W_, 4), np.uint8)
    a[..., :3] = 255
    a[..., 3] = np.asarray(acc)
    accent = Image.fromarray(a, "RGBA").resize(size, Image.LANCZOS)
    sh = shadow.filter(ImageFilter.GaussianBlur(1.4 * k))
    s2 = np.zeros((H_, W_, 4), np.uint8)
    s2[..., 3] = (np.asarray(sh, np.float32) * 0.62).astype(np.uint8)
    shadow_im = Image.fromarray(s2, "RGBA").resize(size, Image.LANCZOS)
    return im, accent, shadow_im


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
    # (no corner brackets: the art runs clean to the card's rounded edge)
    if st.get("under_name"):
        st["under_name"](t)
    # the crest (the tier's medal on its ribbon) on its own layer: the 3D card stands it off the face
    cr = C.Card(S)
    if st["crest"]:
        st["crest"](cr)
        _shift(cr, *CREST_SHIFT)
        if tier in CLASP_W:
            _clasp(cr, 13.0 + CREST_SHIFT[0], CREST_SHIFT[1], CLASP_W[tier], tier)
    p = LAYOUT["power"]
    C.tier_badge(t, tier, p[0] + p[2] - 6.0, p[1] + 24.0, 0.85)  # (under the floating POWER number)
    y = pan0 + LAYOUT["ability_dy"]
    K.info_dot(t, GW - 10, y + 3.3)
    if valour:
        _order_box(t, y + LAYOUT["order_dy"])
    from PIL import ImageDraw
    ov = K.layer(t)
    t.im.alpha_composite(ov)
    return under, t.done("round"), mask, cr.done("round")


def _shift(c, dx, dy):
    """Move everything drawn on a layer by (dx, dy) card units."""
    im = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    im.alpha_composite(c.im, (int(round(dx * c.k)), int(round(dy * c.k))))
    c.im = im
    from PIL import ImageDraw
    c.d = ImageDraw.Draw(im)


def _clasp(c, x, y, w, tier):
    """The bar the medal's ribbon hangs from, pinned inside the frame: a small bar of the tier's metal across the ribbon's
    top end, lit from the top left."""
    from PIL import ImageDraw
    lo, mid, hi = METAL[tier]
    ov = K.layer(c)
    d = ImageDraw.Draw(ov)
    x0, x1, y0, y1 = x - w / 2 - 0.9, x + w / 2 + 0.9, y - 0.9, y + 1.3
    d.rounded_rectangle(c.K(x0, y0, x1, y1), radius=0.7 * c.k, fill=tuple(lo) + (255,))
    d.rounded_rectangle(c.K(x0 + 0.3, y0 + 0.25, x1 - 0.3, y1 - 0.4), radius=0.5 * c.k, fill=tuple(mid) + (255,))
    d.rounded_rectangle(c.K(x0 + 0.5, y0 + 0.35, x1 - 0.5, y0 + 0.95), radius=0.3 * c.k, fill=tuple(hi) + (255,))
    for px in (x0 + 0.9, x1 - 0.9):  # the pins
        d.ellipse(c.K(px - 0.35, y + 0.2 - 0.35, px + 0.35, y + 0.2 + 0.35), fill=tuple(lo) + (255,))
    c.im.alpha_composite(ov)


def float_shadow(crest):
    """The medal's soft shadow on the flat face, in its own shape (FLOAT_SHADOW["crest"]): 0..255, the face's size."""
    from PIL import ImageFilter
    dx, dy, blur, k = FLOAT_SHADOW["crest"]
    a = crest.getchannel("A")
    sh = Image.new("L", a.size, 0)
    sh.paste(a, (int(round(dx * S)), int(round(dy * S))))
    sh = sh.filter(ImageFilter.GaussianBlur(blur * S))
    return np.asarray(sh, np.float32) * k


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
            "bands": BANDS, "chance": CHANCE, "own_band": OWN_BAND,
            "raised": {"box": RAISED_BOX, "metal": {t: [list(c) for c in METAL[t]] for t in TIERS}, "depth": RAISED_DEPTH, "float": FLOAT,
                       "cast": RAISED_CAST, "shadow": FLOAT_SHADOW}}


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
        under, top, mask, crest = overlays(t)
        crest.save(os.path.join(OUT, "crest_%s.png" % t))
        mipmapped(os.path.join(OUT, "crest_%s.png" % t))
        under.save(os.path.join(OUT, "under_%s.png" % t))
        top.save(os.path.join(OUT, "top_%s.png" % t))
        mask.save(os.path.join(OUT, "mask_%s.png" % t))
        rz, acc, sh = raised(t)
        # the medal's own shadow joins the plates' (both hidden on the 3D card, which casts its own)
        sh = np.asarray(sh).copy()
        sh[..., 3] = np.clip(np.maximum(sh[..., 3].astype(np.float32), float_shadow(crest)), 0, 255).astype(np.uint8)
        sh = Image.fromarray(sh, "RGBA")
        rz.save(os.path.join(OUT, "raised_%s.png" % t))
        sh.save(os.path.join(OUT, "raised_shadow_%s.png" % t))
        if t == TIERS[0]:
            acc.save(os.path.join(OUT, "raised_accent.png"))
            mipmapped(os.path.join(OUT, "raised_accent.png"))
        for k in ("under", "top", "raised", "raised_shadow"):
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
