"""Card v2, round 4: corner decorations for the rounded frame, the art-first layout for finish cards (Bronze Honour and
up), and reworked Etched / Cracked Ice / Frost passes (two versions each). Builds on card3."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import card3 as C
import icons
from card3 import GW, GH, mix, font, arr, put, uv, rainbow, sparkle, band

# one short line per troop: the ability's gist for the art-first face (full rules text opens on tap)
SHORT = {
    "hoplite": "Two ranks fight at once.",
    "legionary": "Pilum volley at ×2 ATK just before contact.",
    "qin_crossbow": "Staggered: +40% fire rate; bolts pierce.",
    "war_chariot": "On Flank: hits 6 soldiers a pass, 3 passes.",
    "companion": "First blow after a charge hits ×2.",
    "war_elephant": "Mass-4 charge; knocks 2 back; ×3 vs walls.",
    "praetorian": "Shield wall: nothing reaches the king.",
    "myrmidons": "Won duels heal 10%; +15% ATK near the king.",
    "immortals": "Once, below half: 20% rejoin from the rear.",
    "han_halberdier": "Hooks cavalry down: stun 1 s.",
}
VAL_SHORT = ("Hetairoi", "Nearby cavalry charge with it; first blows ×2.")

TIER_COL = {"standard": (200, 196, 186), "bronze": (205, 127, 70), "valour": (190, 36, 44), "renown": (120, 190, 255),
            "glory": (240, 150, 230), "immortal": (245, 205, 100)}


# ------------------------------------------------------------------ helpers
def layer(c):
    return Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))


def soft_text(c, s, box, kind, size, col, align="l", glow=1.3, alpha=210):
    """Text straight on the art with a soft dark halo instead of a panel."""
    x0, y0, x1, y1 = c.K(*box)
    sz = size * c.k
    f = font(kind, sz)
    while f.getlength(s) > (x1 - x0) and sz > size * 0.7 * c.k:
        sz -= 0.25 * c.k
        f = font(kind, sz)
    asc, _ = f.getmetrics()
    lw = f.getlength(s)
    x = x0 if align == "l" else (x1 - lw if align == "r" else x0 + (x1 - x0 - lw) / 2)
    y = y0 + (y1 - y0 - sz) / 2 - (asc - sz * 0.74)
    sh = layer(c)
    ImageDraw.Draw(sh).text((x, y + 0.4 * c.k), s, font=f, fill=(0, 0, 0, 255))
    a = sh.split()[3].filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(glow * c.k))
    sh = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: min(255, int(v * alpha / 255 * 1.4))))
    c.im.alpha_composite(sh)
    t = layer(c)
    ImageDraw.Draw(t).text((x, y), s, font=f, fill=tuple(col) + (255,))
    c.im.alpha_composite(t)
    return lw / c.k


def gradient(c, y0, y1, a0, a1, col=(0, 0, 0)):
    g = np.zeros((c.H, c.W, 4), np.float32)
    v = np.linspace(0, GH, c.H)
    t = np.clip((v - y0) / (y1 - y0), 0, 1)
    al = (a0 + (a1 - a0) * t) * ((v >= y0) & (v <= y1))
    g[..., :3] = col
    g[..., 3] = al[:, None] * 255
    c.im.alpha_composite(Image.fromarray(g.astype(np.uint8), "RGBA"))


def info_dot(c, x, y, r=2.4, col=(235, 225, 205)):
    """The 'tap for the full rules' hint."""
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    d.ellipse(c.K(x - r, y - r, x + r, y + r), outline=tuple(col) + (230,), width=max(1, int(0.35 * c.k)))
    c.im.alpha_composite(ov)
    c.text("i", (x - r, y - r + 0.2, x + r, y + r), "title", 3.8, col, "c", shadow=False)


# ------------------------------------------------------------------ art-first face for finish cards
def card_finish(t, scene, S=2.0, corner="round", tier="bronze", finish="holo", phase=0.3, art_fx=None, valour=False,
                cut=None, breakout=False, mid_fx=None, deco=None, rid=None):
    c = C.Card(S)
    c.im.paste(C.cover(scene, c.W, c.H).convert("RGBA"), (0, 0))
    if art_fx:
        art_fx(c)
    fam = C.FAMILY[t["cls"]]
    body, trim = C.FAM_COL[fam], (226, 196, 140)
    if tier == "valour":
        body, trim = (120, 24, 30), (240, 190, 90)
    elif tier in ("renown", "glory"):
        body, trim = (228, 228, 236), (255, 255, 255)
    elif tier == "immortal":
        body, trim = (196, 150, 60), (255, 236, 170)
    C.frame(c, corner, body, trim, width=2.3)
    # soft scrims instead of solid bars: a little dark at the top for the name, more at the bottom for the strip
    gradient(c, 0, 30, 0.55, 0.0)
    pan0 = GH - (45 if valour else 33)
    gradient(c, pan0 - 22, GH, 0.0, 0.55)
    tint = (30, 18, 4) if tier == "immortal" else (8, 8, 14)
    C.panel(c, (5, pan0, GW - 5, GH - 5), 105, tint, r=3.0)
    if cut is not None and breakout:
        a = np.asarray(C.cover(cut, c.W, c.H)).astype(np.float32)
        a[int((pan0 - 1) * c.k):, :, 3] = 0
        c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA"))
    if deco:
        deco(c)
    if mid_fx:
        mid_fx(c)
    txt = (255, 248, 236)
    acc = (255, 214, 120) if tier != "immortal" else (255, 232, 160)
    # name + Might over the art
    soft_text(c, t["name"], (6.5, 4.6, GW - 30, 15.6), "title", 11.0, txt)
    mt = C.might(t) * (1.44 if valour else 1)
    soft_text(c, C.fnum(round(mt)), (GW - 30, 4.4, GW - 6.5, 15.6), "title", 11.5, acc, "r")
    soft_text(c, "%s · %s · ×%d" % (C.ROM[t["age"]], t["cls"], t["n"]), (6.8, 15.4, GW - 40, 21.4), "bold", 5.0, (236, 228, 212))
    C.tier_badge(c, tier, GW - 6, 16.2, 0.85)
    # ability: name + one short line, full text on tap
    y = pan0 + 1.8
    c.icon(icons.STAT["flag"], 7.5, y + 0.4, 5.4, (0, 0, 0), (235, 90, 60))
    c.text(t["ability_name"], (14, y, GW - 16, y + 6.6), "bold", 6.8, acc)
    info_dot(c, GW - 10, y + 3.3)
    c.text(SHORT.get(rid, t["ability"][:46]), (7.5, y + 6.6, GW - 7.5, y + 12.6), "body", 5.6, txt, minsize=4.8)
    if valour:
        y2 = y + 13.4
        c.icon(icons.STAT["flag"], 7.5, y2 + 0.4, 5.4, (0, 0, 0), (255, 200, 90))
        c.text(VAL_SHORT[0], (14, y2, GW - 40, y2 + 6.6), "bold", 6.8, (255, 170, 140))
        c.text("VALOUR ORDER", (GW - 44, y2 + 1.2, GW - 16, y2 + 5.8), "bold", 4.0, (255, 150, 120), "r", shadow=False)
        c.text(VAL_SHORT[1], (7.5, y2 + 6.6, GW - 7.5, y2 + 12.6), "body", 5.6, txt, minsize=4.8)
    # slim stat strip
    st = GH - 18.6
    ov = layer(c)
    ImageDraw.Draw(ov).line(c.K(7.5, st - 0.8, GW - 7.5, st - 0.8), fill=(255, 255, 255, 50), width=max(1, int(0.3 * c.k)))
    c.im.alpha_composite(ov)
    keys = ["atk", "hp", "every", "rng", "spd", "arm"]
    cw = (GW - 15) / 6
    for i, k in enumerate(keys):
        x0 = 7.5 + i * cw
        c.icon(icons.STAT[k], x0, st + 1.0, 4.4, (0, 0, 0), C.STAT_HI[k])
        boosted = valour and k in ("atk", "hp")
        c.text(C.stat_value(t, k, 1.2 if valour else 1.0), (x0 + 5.0, st + 0.2, x0 + cw - 0.8, st + 6.6), "num", 5.6,
               (255, 214, 110) if boosted else txt, "l", minsize=4.6)
    fy = GH - 10.4
    c.icon(icons.RARITY[t["r"]], 7.5, fy + 0.6, 3.6, (0, 0, 0), C.RAR_COL[t["r"]])
    c.text(C.RAR_NAME[t["r"]].upper(), (12.4, fy, 50, fy + 4.6), "bold", 4.0, C.RAR_COL[t["r"]], shadow=False)
    c.text("%s · %03d/150" % (C.ROM[t["age"]], t["no"]), (55, fy, GW - 7.5, fy + 4.6), "bold", 4.0, (210, 200, 185), "r", shadow=False)
    return c


# ------------------------------------------------------------------ corner decorations (all on the rounded card)
def _corners(c, tile_fn, size=24, which=(0, 1, 2, 3)):
    """Draw one top-left tile (in card units) and mirror it into the chosen corners (0 TL, 1 TR, 2 BL, 3 BR)."""
    n = int(size * c.k)
    tile = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    tile_fn(ImageDraw.Draw(tile), c.k, tile)
    ov = layer(c)
    for i in which:
        t = tile
        if i in (1, 3):
            t = t.transpose(Image.FLIP_LEFT_RIGHT)
        if i in (2, 3):
            t = t.transpose(Image.FLIP_TOP_BOTTOM)
        ov.alpha_composite(t, (0 if i in (0, 2) else c.W - n, 0 if i in (0, 1) else c.H - n))
    c.im.alpha_composite(ov)


def deco_filigree(col=(232, 196, 120)):
    dk = (40, 26, 10, 255)

    def tile(d, k, im):
        w = max(1, int(0.5 * k))
        C_ = tuple(col) + (255,)
        # rule along both edges ending in a scroll curl
        d.line([(2.3 * k, 9 * k), (2.3 * k, 18 * k)], fill=C_, width=w)
        d.line([(9 * k, 2.3 * k), (18 * k, 2.3 * k)], fill=C_, width=w)
        for (cx, cy, a0, a1) in [(2.3 + 1.6, 19.4, 180, 450), (19.4, 2.3 + 1.6, 270, 540)]:
            r = 1.6 * k
            d.arc([cx * k - r, cy * k - r, cx * k + r, cy * k + r], a0, a1 - 90, fill=C_, width=w)
        # double S-curl hugging the corner radius
        for r_, wid in ((6.2, w + 1), (4.4, w)):
            d.arc([2.3 * k, 2.3 * k, (2.3 + 2 * r_) * k, (2.3 + 2 * r_) * k], 180, 270, fill=C_, width=wid)
        for (cx, cy) in [(9.2, 3.6), (3.6, 9.2)]:
            r = 1.3 * k
            d.ellipse([cx * k - r, cy * k - r, cx * k + r, cy * k + r], outline=C_, width=w)
        # leaf / fleur at the diagonal
        cx, cy = 4.9 * k, 4.9 * k
        d.polygon([(cx, cy - 2.1 * k), (cx + 1.0 * k, cy), (cx, cy + 2.1 * k), (cx - 1.0 * k, cy)], fill=C_, outline=dk)
        d.polygon([(cx - 2.1 * k, cy), (cx, cy - 1.0 * k), (cx + 2.1 * k, cy), (cx, cy + 1.0 * k)], fill=C_, outline=dk)
        d.ellipse([cx - 0.7 * k, cy - 0.7 * k, cx + 0.7 * k, cy + 0.7 * k], fill=(255, 240, 200, 255))
    return lambda c: _corners(c, tile)


def deco_rivets(col=(176, 170, 160)):
    def tile(d, k, im):
        L, T = 17, 4.6
        R = C.CORNER_R["round"]
        # plate: outer edge follows the card's 7-unit radius; inner edge is a smaller concave arc
        m = Image.new("L", im.size, 0)
        md = ImageDraw.Draw(m)
        md.rounded_rectangle([0, 0, 40 * k, 40 * k], radius=R * k, fill=255)
        md.rectangle([T * k, T * k, 40 * k, 40 * k], fill=0)
        md.pieslice([T * k - 3 * k, T * k - 3 * k, T * k + 3 * k, T * k + 3 * k], 180, 270, fill=255)
        md.rectangle([L * k, 0, 40 * k, 40 * k], fill=0)
        md.rectangle([0, L * k, 40 * k, 40 * k], fill=0)
        g = np.zeros((im.size[1], im.size[0], 4), np.float32)
        yy, xx = np.mgrid[0:im.size[1], 0:im.size[0]] / (L * k)
        sh = np.clip(1.15 - (xx + yy) * 0.7, 0.45, 1.2)
        g[..., :3] = np.array(col)[None, None] * sh[..., None]
        g[..., 3] = np.asarray(m)
        im.alpha_composite(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGBA"))
        d.line([(L * k - 1, 0.6 * k), (L * k - 1, T * k)], fill=(30, 26, 22, 255), width=max(1, int(0.4 * k)))
        d.line([(0.6 * k, L * k - 1), (T * k, L * k - 1)], fill=(30, 26, 22, 255), width=max(1, int(0.4 * k)))
        for (x, y) in [(2.5, 2.5), (11, 2.3), (2.3, 11)]:
            r = 1.1 * k
            d.ellipse([x * k - r, y * k - r, x * k + r, y * k + r], fill=(220, 214, 204, 255), outline=(40, 36, 30, 255), width=max(1, int(0.3 * k)))
            d.ellipse([x * k - r * 0.45, y * k - r * 0.6, x * k + r * 0.1, y * k - r * 0.1], fill=(255, 255, 255, 220))
    return lambda c: _corners(c, tile)


def deco_laurel(col=(222, 186, 96)):
    def tile(d, k, im):
        C_ = tuple(col) + (255,)
        dk = tuple(mix(col, (0, 0, 0), 0.5)) + (255,)
        # two sprigs leaving the corner along each edge
        for axis in (0, 1):
            for i in range(6):
                s = 4.2 + i * 2.2
                bx, by = (s, 2.6) if axis == 0 else (2.6, s)
                for side in (-1, 1):
                    ang = (math.radians(35) if axis == 0 else math.radians(55)) * side
                    lx = bx + (0.9 * side if axis == 1 else 0.6)
                    ly = by + (0.9 * side if axis == 0 else 0.6)
                    leaf = Image.new("RGBA", (int(3.2 * k), int(3.2 * k)), (0, 0, 0, 0))
                    ld = ImageDraw.Draw(leaf)
                    ld.ellipse([0.2 * k, 1.05 * k, 3.0 * k, 2.15 * k], fill=C_, outline=dk)
                    rot = (0 if axis == 0 else 90) + (30 if side > 0 else -30) + (180 if axis == 0 and side < 0 else 0)
                    leaf = leaf.rotate(rot, resample=Image.BICUBIC)
                    im.alpha_composite(leaf, (int(lx * k - leaf.width / 2), int(ly * k - leaf.height / 2)))
            d.line([(4 * k, 2.6 * k), (17 * k, 2.6 * k)] if axis == 0 else [(2.6 * k, 4 * k), (2.6 * k, 17 * k)], fill=dk, width=max(1, int(0.35 * k)))
        r = 1.8 * k
        d.ellipse([3.2 * k - r, 3.2 * k - r, 3.2 * k + r, 3.2 * k + r], fill=C_, outline=dk, width=max(1, int(0.3 * k)))
        d.ellipse([3.2 * k - r * 0.4, 3.2 * k - r * 0.4, 3.2 * k + r * 0.4, 3.2 * k + r * 0.4], fill=(255, 245, 210, 255))
    return lambda c: _corners(c, tile)


def deco_shields(field=(70, 88, 112), col=(232, 196, 120)):
    """Small heater shields on the two lower corners; plain gold rules on the upper two."""
    def shield(d, k, im):
        C_ = tuple(col) + (255,)
        d.line([(2.4 * k, 8 * k), (2.4 * k, 16 * k)], fill=C_, width=max(1, int(0.5 * k)))
        d.line([(8 * k, 2.4 * k), (16 * k, 2.4 * k)], fill=C_, width=max(1, int(0.5 * k)))
        x, y, s = 5.6, 5.4, 3.6
        poly = [(x - s, y - s), (x + s, y - s), (x + s, y + s * 0.25), (x, y + s * 1.25), (x - s, y + s * 0.25)]
        d.polygon([(px * k, py * k) for px, py in poly], fill=tuple(field) + (255,), outline=C_, width=max(1, int(0.5 * k)))
        d.polygon([(px * k, py * k) for px, py in [(x - s, y - s), (x, y - s), (x, y + s * 1.25), (x - s, y + s * 0.25)]],
                  fill=tuple(mix(field, (255, 255, 255), 0.25)) + (255,))
        d.line([(x * k, (y - s) * k), (x * k, (y + s * 1.2) * k)], fill=C_, width=max(1, int(0.4 * k)))
        d.line([((x - s) * k, (y - 0.2) * k), ((x + s) * k, (y - 0.2) * k)], fill=C_, width=max(1, int(0.4 * k)))

    def rule(d, k, im):
        C_ = tuple(col) + (255,)
        d.arc([2.4 * k, 2.4 * k, 14 * k, 14 * k], 180, 270, fill=C_, width=max(1, int(0.5 * k)))
        d.line([(2.4 * k, 8 * k), (2.4 * k, 14 * k)], fill=C_, width=max(1, int(0.5 * k)))
        d.line([(8 * k, 2.4 * k), (14 * k, 2.4 * k)], fill=C_, width=max(1, int(0.5 * k)))
    return lambda c: (_corners(c, rule, which=(0, 1)), _corners(c, shield, which=(2, 3)))


def deco_medallion(t, gem_col):
    """Age seal medallion over the top-left corner (replaces the in-line seal) and a faceted class gem centred on the
    bottom edge."""
    def f(c):
        ov = layer(c)
        d = ImageDraw.Draw(ov)
        k = c.k
        cx, cy, r = 6.6, 6.6, 5.8
        d.ellipse([(cx - r - 0.7) * k, (cy - r - 0.7) * k, (cx + r + 0.7) * k, (cy + r + 0.7) * k], fill=(30, 20, 10, 255))
        d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=(214, 172, 96, 255))
        d.ellipse([(cx - r * 0.78) * k, (cy - r * 0.78) * k, (cx + r * 0.78) * k, (cy + r * 0.78) * k], outline=(120, 84, 30, 255),
                  width=max(1, int(0.35 * k)))
        for i in range(16):
            a = i / 16 * 6.283
            d.ellipse([(cx + math.cos(a) * r * 0.9 - 0.3) * k, (cy + math.sin(a) * r * 0.9 - 0.3) * k,
                       (cx + math.cos(a) * r * 0.9 + 0.3) * k, (cy + math.sin(a) * r * 0.9 + 0.3) * k], fill=(255, 230, 160, 255))
        # gem on the bottom edge
        gx, gy, gw, gh = GW / 2, GH - 2.6, 5.2, 3.4
        d.polygon([((gx - gw - 1.6) * k, gy * k), ((gx + gw + 1.6) * k, gy * k)], outline=(30, 20, 10, 255))
        d.rounded_rectangle([(gx - gw - 3) * k, (gy - 1.2) * k, (gx + gw + 3) * k, (gy + 1.2) * k], radius=1.2 * k, fill=(214, 172, 96, 255),
                            outline=(30, 20, 10, 255), width=max(1, int(0.3 * k)))
        pts = [(gx - gw, gy), (gx - gw * 0.45, gy - gh), (gx + gw * 0.45, gy - gh), (gx + gw, gy), (gx + gw * 0.45, gy + gh), (gx - gw * 0.45, gy + gh)]
        d.polygon([(x * k, y * k) for x, y in pts], fill=tuple(gem_col) + (255,), outline=(20, 14, 10, 255))
        d.polygon([(x * k, y * k) for x, y in [(gx - gw * 0.45, gy - gh), (gx + gw * 0.45, gy - gh), (gx + gw * 0.2, gy - gh * 0.3), (gx - gw * 0.2, gy - gh * 0.3)]],
                  fill=tuple(mix(gem_col, (255, 255, 255), 0.55)) + (255,))
        d.polygon([(x * k, y * k) for x, y in [(gx - gw, gy), (gx - gw * 0.2, gy - gh * 0.3), (gx - gw * 0.2, gy + gh * 0.3), (gx - gw * 0.45, gy + gh)]],
                  fill=tuple(mix(gem_col, (255, 255, 255), 0.25)) + (255,))
        d.polygon([(x * k, y * k) for x, y in [(gx + gw, gy), (gx + gw * 0.2, gy - gh * 0.3), (gx + gw * 0.2, gy + gh * 0.3), (gx + gw * 0.45, gy + gh)]],
                  fill=tuple(mix(gem_col, (0, 0, 0), 0.3)) + (255,))
        c.im.alpha_composite(ov)
        c.text(C.ROM[t["age"]], (cx - r, cy - r + 0.4, cx + r, cy + r), "title", 6.4, (60, 34, 10), "c", shadow=False)
    return f


def deco_notched(tier):
    col = {"bronze": (205, 127, 70), "valour": (196, 36, 44), "immortal": (245, 205, 100), "standard": (190, 186, 176)}[tier]
    edge = (255, 220, 140) if tier == "valour" else tuple(mix(col, (255, 255, 255), 0.45))

    def tile(d, k, im):
        T, L, n = 2.2, 16, 4.6
        # thick L with a stepped notch, set inside the frame
        poly = [(1.9, 6), (1.9 + T, 6), (1.9 + T, 1.9 + T), (6, 1.9 + T), (6, 1.9), (L, 1.9), (L, 1.9 + T * 0.55), (n + 4, 1.9 + T * 0.55),
                (n + 4, 1.9 + T * 1.6), (1.9 + T * 1.6, 1.9 + T * 1.6), (1.9 + T * 1.6, n + 4), (1.9 + T * 0.55, n + 4), (1.9 + T * 0.55, L), (1.9, L)]
        d.polygon([(x * k, y * k) for x, y in poly], fill=tuple(col) + (255,), outline=tuple(edge) + (255,))
        cx, cy, r = 4.3, 4.3, 1.4
        d.polygon([(cx * k, (cy - r) * k), ((cx + r) * k, cy * k), (cx * k, (cy + r) * k), ((cx - r) * k, cy * k)], fill=tuple(edge) + (255,),
                  outline=(20, 14, 8, 255))
        for i in range(3 if tier == "immortal" else (2 if tier == "valour" else 1)):
            x = L - 2.2 - i * 2.2
            d.polygon([(x * k, 1.9 * k), ((x + 1.0) * k, 1.9 * k), ((x + 0.5) * k, (1.9 + T * 0.9) * k)], fill=tuple(edge) + (255,))
            d.polygon([(1.9 * k, x * k), (1.9 * k, (x + 1.0) * k), ((1.9 + T * 0.9) * k, (x + 0.5) * k)], fill=tuple(edge) + (255,))
    return lambda c: _corners(c, tile)


# ------------------------------------------------------------------ reworked finishes
def _blur(x, r):
    return np.asarray(Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def _lum(a):
    return a[..., :3] @ np.array([0.3, 0.55, 0.15])


def _shade(H, phase, strength=14, power=36):
    gy, gx = np.gradient(H * strength)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ang = phase * 6.2831
    L = np.array([math.cos(ang) * 0.7, math.sin(ang) * 0.7 - 0.2, 0.6])
    L /= np.linalg.norm(L)
    Hh = L + np.array([0, 0, 1.0])
    Hh /= np.linalg.norm(Hh)
    diff = np.clip(n @ L, 0, 1)
    spec = np.clip(n @ Hh, 0, 1)
    return n, diff, spec ** power, spec ** 6


def _not_panel(c):
    return 1 - np.asarray(c.panel_mask).astype(np.float32) / 255


def fx_etched_a(phase):
    """Etched A, deep emboss: the art's contours become raised ridges, fine topographic etch lines follow its
    brightness, and the frame rim is embossed too; a moving light rakes across all of it."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        lum = _lum(a)
        lb = _blur(lum, 1.0 * c.k)
        gy, gx = np.gradient(lb)
        edges = np.clip(np.hypot(gx, gy) * c.k * 9 - 0.15, 0, 1)
        iso = (0.5 + 0.5 * np.sin(_blur(lum, 2.5 * c.k) * 2 * math.pi * 11)) ** 6           # contour-following etch lines
        fr = np.asarray(c.frame_mask).astype(np.float32) / 255
        rim = _blur(fr, 0.8 * c.k)
        H = _blur(np.clip(edges * 1.0 + iso * 0.3 + rim * 0.9, 0, 1.5) / 1.5, 0.5 * c.k)
        n, diff, spec, broad = _shade(H, phase, 16, 40)
        hue = rainbow((n[..., 0] * 0.6 + n[..., 1] * 0.4 + phase + u * 0.3) % 1.0)
        m = _not_panel(c)[..., None]
        base = a[..., :3] * (0.72 + 0.4 * diff[..., None])
        sheen = spec[..., None] * (0.55 + 0.45 * hue) * 0.8 + broad[..., None] * 0.08 * hue + iso[..., None] * 0.04
        a[..., :3] = a[..., :3] * (1 - m) + (base + sheen) * m
        put(c, a)
    return f


def fx_etched_b(phase):
    """Etched B, engraved plate: banknote-style line engraving whose line width follows the art's darkness; the lines
    are raised and catch a silver-gold sheen; contours raised as well."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        lum = _lum(a)
        lb = _blur(lum, 0.8 * c.k)
        freq = c.W / (1.6 * c.k)
        s = np.sin((u * 0.8 + v * 1.0 + lb * 0.06) * freq * 2 * math.pi / 1.3)
        dark = np.clip(0.85 - lb * 1.1, 0.04, 0.8)
        lines = np.clip((s - (1 - 2 * dark)) * 3, 0, 1)
        gy, gx = np.gradient(lb)
        edges = np.clip(np.hypot(gx, gy) * c.k * 10 - 0.2, 0, 1)
        fr = _blur(np.asarray(c.frame_mask).astype(np.float32) / 255, 0.8 * c.k)
        H = _blur(np.clip(lines * 0.7 + edges + fr * 0.8, 0, 1.4) / 1.4, 0.35 * c.k)
        n, diff, spec, broad = _shade(H, phase, 16, 30)
        metal = np.array([0.86, 0.82, 0.72])
        m = _not_panel(c)[..., None]
        ink = a[..., :3] * 0.85 + lum[..., None] * metal * 0.15
        out = ink * (1 - lines[..., None] * 0.45) * (0.8 + 0.3 * diff[..., None])
        out = out + spec[..., None] * np.array([1.0, 0.92, 0.7]) * 0.9 + broad[..., None] * 0.06
        a[..., :3] = a[..., :3] * (1 - m) + out * m
        put(c, a)
    return f


def _voronoi(c, n, seed, aspect=1.4, sm=3):
    rng = np.random.default_rng(seed)
    u, v = uv(c)
    pts = rng.random((n, 2))
    gu, gv = u[::sm, ::sm], v[::sm, ::sm] * aspect
    dd = (gu[..., None] - pts[:, 0]) ** 2 + (gv[..., None] - pts[:, 1] * aspect) ** 2
    idx = np.argsort(dd, axis=2)[..., :2]
    d0 = np.sqrt(np.take_along_axis(dd, idx[..., :1], 2)[..., 0])
    d1 = np.sqrt(np.take_along_axis(dd, idx[..., 1:2], 2)[..., 0])
    cell = Image.fromarray(idx[..., 0].astype(np.uint8)).resize((c.W, c.H), Image.NEAREST)
    gap = Image.fromarray(np.clip((d1 - d0) * 255 * 6, 0, 255).astype(np.uint8)).resize((c.W, c.H), Image.BILINEAR)
    return np.asarray(cell).astype(int), np.asarray(gap).astype(np.float32) / 255 / 6, rng


def _shards(c, a, cell, edge, rng, ncell, phase, shift=1.3):
    """Light each shard as a tilted mirror, offset the art inside it like refracting glass."""
    tilt = rng.normal(0, 1, (ncell, 2)) * 0.55
    ang = phase * 6.2831
    L = np.array([math.cos(ang), math.sin(ang)])
    lit = np.clip(tilt @ L * 0.9 + 0.25, -0.4, 1.4)
    off = (tilt * shift * c.k).astype(int)
    yy, xx = np.mgrid[0:c.H, 0:c.W]
    sx = np.clip(xx + off[cell, 0], 0, c.W - 1)
    sy = np.clip(yy + off[cell, 1], 0, c.H - 1)
    art = a[sy, sx, :3]
    l = lit[cell]
    ice = np.array([0.82, 0.92, 1.0])
    out = art * (0.78 + 0.22 * np.clip(l, 0, 1))[..., None] + ice * (np.clip(l - 0.55, 0, 1) ** 1.5 * 0.85)[..., None]
    out += rainbow((l * 0.7 + phase + cell * 0.037) % 1.0) * (np.clip(l - 0.75, 0, 1) * 0.35)[..., None]
    return out, l


def _glints(c, pts_xy, phase, size=2.2, arms=4, seed=1, col=(1.0, 1.0, 1.0)):
    rng = np.random.default_rng(seed)
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    for (x, y) in pts_xy:
        tw = (0.5 + 0.5 * math.sin(phase * 25 + rng.random() * 40)) ** 3
        if tw < 0.15:
            continue
        L = size * c.k * (0.6 + tw)
        for i in range(arms):
            a = i * math.pi / arms + 0.3
            d.line([(x - math.cos(a) * L, y - math.sin(a) * L), (x + math.cos(a) * L, y + math.sin(a) * L)],
                   fill=(255, 255, 255, int(220 * tw)), width=max(1, int(0.3 * c.k)))
        r = 0.6 * c.k * (0.5 + tw)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(255 * tw)))
    return ov.filter(ImageFilter.GaussianBlur(0.25 * c.k))


def fx_cracked_a(phase):
    """Cracked Ice A, shattered glass: Voronoi shards, each a tilted mirror that offsets the art and flashes as the light
    turns; bright crack lines with a prismatic fringe; star glints at the crack junctions."""
    def f(c):
        a = arr(c)
        N = 110
        cell, gap, rng = _voronoi(c, N, 7)
        out, l = _shards(c, a, cell, gap, rng, N, phase)
        crack = np.clip(1 - gap / 0.0035, 0, 1)
        fringe = np.clip(1 - np.abs(gap - 0.006) / 0.003, 0, 1)
        out = out * (1 - crack[..., None] * 0.9) + np.array([0.95, 0.98, 1.0]) * crack[..., None] * 0.95
        out += rainbow((gap * 140 + phase) % 1.0) * fringe[..., None] * 0.25
        out = out * np.array([0.92, 0.97, 1.05]) + 0.03
        a[..., :3] = out
        put(c, a)
        jy, jx = np.where((crack > 0.9)[::9, ::9])
        pick = rng.choice(len(jx), size=min(26, len(jx)), replace=False)
        c.im.alpha_composite(_glints(c, [(jx[i] * 9, jy[i] * 9) for i in pick], phase, 2.6, 4, 3))
        c.im.alpha_composite(_glints(c, [(x * c.W, y * c.H) for x, y in rng.random((40, 2))], phase + 0.37, 1.0, 2, 4))
    return f


def fx_cracked_b(phase):
    """Cracked Ice B, impact sheet: a star of cracks from one impact point plus concentric breaks; the polar shards
    each catch the light separately; frost-white crack lines and glints along them."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        cx, cy = 0.68, 0.3
        dx, dy = (u - cx), (v - cy) * GH / GW
        r = np.hypot(dx, dy)
        th = (np.arctan2(dy, dx) / (2 * math.pi)) % 1.0
        rng = np.random.default_rng(11)
        nsec = 15
        bounds = np.sort(rng.random(nsec))
        wob = 0.004 * np.sin(r * 60 + th * 30)
        sec = np.searchsorted(bounds, (th + wob) % 1.0) % nsec
        rings = np.array([0.07, 0.17, 0.3, 0.5, 0.8])
        ring = np.searchsorted(rings, r + 0.015 * np.sin(th * 60 + r * 20))
        cell = sec * 8 + ring
        ncell = nsec * 8
        # crack lines: near a sector boundary or a ring
        dth = np.min(np.abs(((th + wob)[..., None] - bounds + 0.5) % 1.0 - 0.5), axis=2) * 2 * math.pi * r
        dr = np.min(np.abs((r + 0.015 * np.sin(th * 60 + r * 20))[..., None] - rings), axis=2)
        ring_on = rng.random((nsec, 8)) < 0.55
        dr = dr + (~ring_on[sec, np.clip(ring, 0, 7)]) * 1.0
        crack = np.clip(1 - np.minimum(dth, dr) / 0.003, 0, 1)
        out, l = _shards(c, a, cell, None, rng, ncell, phase, 1.6)
        hub = np.clip(1 - r / 0.03, 0, 1) * 0.6
        out = out * (1 - crack[..., None] * 0.9) + np.array([0.96, 0.99, 1.0]) * crack[..., None] + hub[..., None] * 0.5
        out += rainbow((r * 8 - phase) % 1.0) * (np.clip(1 - dr / 0.01, 0, 1) * 0.18)[..., None]
        a[..., :3] = out * np.array([0.93, 0.97, 1.05]) + 0.02
        put(c, a)
        pts = []
        for i in range(nsec):
            for rr in rings[:4]:
                ang = bounds[i] * 2 * math.pi
                pts.append(((cx + math.cos(ang) * rr) * c.W, (cy + math.sin(ang) * rr * GW / GH) * c.H))
        c.im.alpha_composite(_glints(c, pts, phase, 2.4, 4, 5))
    return f


_dendrite_cache = {}


def _dendrites(c, seed=3, n=90, depth=26, scale=1.0):
    key = (c.W, c.H, seed, n, depth, scale)
    if key in _dendrite_cache:
        return _dendrite_cache[key]
    rng = np.random.default_rng(seed)
    m = Image.new("L", (c.W, c.H), 0)
    d = ImageDraw.Draw(m)
    k = c.k

    def grow(x, y, ang, L, w, lvl):
        if L < 0.6 or lvl > 4:
            return
        step = 0.9
        s = 0.0
        while s < L:
            nx, ny = x + math.cos(ang) * step * k, y + math.sin(ang) * step * k
            d.line([(x, y), (nx, ny)], fill=255, width=max(1, int(w * k)))
            x, y = nx, ny
            s += step
            ang += rng.normal(0, 0.06)
            if rng.random() < 0.55:
                for side in (-1, 1):
                    if rng.random() < 0.8:
                        grow(x, y, ang + side * math.radians(60), (L - s) * 0.42, w * 0.7, lvl + 1)
    for i in range(n):
        side = rng.integers(0, 4)
        t = rng.random()
        if side == 0:
            x, y, ang = t * c.W, 1.5 * k, math.pi / 2
        elif side == 1:
            x, y, ang = t * c.W, c.H - 1.5 * k, -math.pi / 2
        elif side == 2:
            x, y, ang = 1.5 * k, t * c.H, 0.0
        else:
            x, y, ang = c.W - 1.5 * k, t * c.H, math.pi
        corner = min(t, 1 - t)
        L = depth * scale * rng.uniform(0.35, 1.0) * (1.6 if corner < 0.15 else 1.0)
        grow(x, y, ang + rng.normal(0, 0.35), L, 0.42, 0)
    a = np.asarray(m).astype(np.float32) / 255
    _dendrite_cache[key] = a
    return a


def fx_frost_a(phase):
    """Frost A, rime: fern-like ice crystals grow in from every edge (thickest in the corners) over a cold grade and a
    frosted rim; six-armed glints twinkle on the crystal tips."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        den = _dendrites(c)
        glow = _blur(den, 1.2 * c.k)
        ed = np.minimum(np.minimum(u, 1 - u) * GW, np.minimum(v, 1 - v) * GH)
        rng = np.random.default_rng(9)
        noise = np.asarray(Image.fromarray((rng.random((42, 30)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC)).astype(np.float32) / 255
        haze = np.clip((9 + noise * 7 - ed) / 9, 0, 1) ** 1.5
        cold = a[..., :3] * np.array([0.8, 0.9, 1.06]) + np.array([0.02, 0.05, 0.1])
        ice = np.array([0.9, 0.96, 1.0])
        out = cold * (1 - haze[..., None] * 0.55) + ice * haze[..., None] * 0.55
        sheen = 0.6 + 0.4 * np.cos(6.2831 * (u * 0.7 + v * 0.5 - phase))
        out = out * (1 - den[..., None] * 0.85) + ice * (den * sheen)[..., None] * 0.95 + glow[..., None] * np.array([0.5, 0.7, 0.9]) * 0.35
        out += rainbow((u + v + phase) % 1.0) * (den * band(u, v, phase, 0.12))[..., None] * 0.35
        a[..., :3] = out
        put(c, a)
        ys, xs = np.where(den[::7, ::7] > 0.5)
        pick = rng.choice(len(xs), size=min(34, len(xs)), replace=False)
        c.im.alpha_composite(_glints(c, [(xs[i] * 7, ys[i] * 7) for i in pick], phase, 2.0, 3, 6))
    return f


def fx_frost_b(phase):
    """Frost B, hoarfrost glass: a hexagonal frost-crystal plate, dense at the edges and fading to clear in the middle;
    every hex facet catches the light on its own; snowflake glints."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        s = 2.6 / GW                       # hex size
        x, y = u / s, v * GH / GW / s
        q = (x * 2 / 3)
        r = (-x / 3 + math.sqrt(3) / 3 * y)
        # cube round
        cx, cz = q, r
        cy_ = -cx - cz
        rx, ry, rz = np.round(cx), np.round(cy_), np.round(cz)
        dx, dy, dz = np.abs(rx - cx), np.abs(ry - cy_), np.abs(rz - cz)
        fix_x = (dx > dy) & (dx > dz)
        fix_y = ~fix_x & (dy > dz)
        rx = np.where(fix_x, -ry - rz, rx)
        ry = np.where(fix_y, -rx - rz, ry)
        rz = np.where(~fix_x & ~fix_y, -rx - ry, rz)
        hexd = np.maximum(np.maximum(np.abs(rx - cx), np.abs(ry - cy_)), np.abs(rz - cz))
        cell = ((rx * 73856093).astype(np.int64) ^ (rz * 19349663).astype(np.int64)) % 997
        rng = np.random.default_rng(13)
        tilt = rng.normal(0, 1, (997, 2))
        ang = phase * 6.2831
        lit = np.clip(tilt[cell] @ np.array([math.cos(ang), math.sin(ang)]) * 0.6 + 0.2, 0, 1.2)
        ed = np.minimum(np.minimum(u, 1 - u) * GW, np.minimum(v, 1 - v) * GH)
        noise = np.asarray(Image.fromarray((rng.random((30, 22)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC)).astype(np.float32) / 255
        cover = np.clip((18 + noise * 26 - ed) / 20, 0, 1) ** 1.3
        edge = np.clip((hexd - 0.44) / 0.06, 0, 1) * (0.4 + 0.6 * noise)
        ice = np.array([0.88, 0.95, 1.0])
        cold = a[..., :3] * np.array([0.82, 0.92, 1.06]) + np.array([0.02, 0.04, 0.08])
        frosted = _blur(cold.mean(axis=2), 1.5 * c.k)[..., None] * 0.4 + ice * 0.45
        out = cold * (1 - cover[..., None] * 0.7) + frosted * cover[..., None] * 0.7
        out += (ice * (lit ** 2 * 0.45 * cover))[..., None] if False else ice * (lit ** 2 * 0.45 * cover)[..., None]
        out = out * (1 - (edge * cover * 0.3)[..., None]) + ice * (edge * cover * 0.35)[..., None]
        a[..., :3] = out
        put(c, a)
        # snowflake glints
        ov = layer(c)
        d = ImageDraw.Draw(ov)
        for (px, py) in rng.random((14, 2)):
            ex = min(px, 1 - px) * GW
            ey = min(py, 1 - py) * GH
            if min(ex, ey) > 30:
                continue
            tw = (0.5 + 0.5 * math.sin(phase * 25 + px * 40)) ** 2
            X, Y, L = px * c.W, py * c.H, (2.0 + 2 * tw) * c.k
            for i in range(6):
                t = i * math.pi / 3
                ex_, ey_ = X + math.cos(t) * L, Y + math.sin(t) * L
                d.line([(X, Y), (ex_, ey_)], fill=(255, 255, 255, int(150 + 100 * tw)), width=max(1, int(0.3 * c.k)))
                for sgn in (-1, 1):
                    bx, by = X + math.cos(t) * L * 0.6, Y + math.sin(t) * L * 0.6
                    d.line([(bx, by), (bx + math.cos(t + sgn * 0.8) * L * 0.3, by + math.sin(t + sgn * 0.8) * L * 0.3)],
                           fill=(255, 255, 255, int(120 + 100 * tw)), width=max(1, int(0.25 * c.k)))
        c.im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(0.2 * c.k)))
    return f


def outside_panels(fx, keep_frame=False):
    """Run a finish pass, then put the panels back as they were (the rules strip never sits under foil);
    keep_frame also restores the frame ring (for passes that displace pixels)."""
    def f(c):
        before = np.asarray(c.im).astype(np.float32)
        fx(c)
        m = np.asarray(c.panel_mask).astype(np.float32) / 255
        if keep_frame:
            m = np.maximum(m, np.asarray(c.frame_mask).astype(np.float32) / 255)
        m = m[..., None]
        after = np.asarray(c.im).astype(np.float32)
        c.im = Image.fromarray((after * (1 - m) + before * m).astype(np.uint8), "RGBA")
        c.d = ImageDraw.Draw(c.im)
    return f
