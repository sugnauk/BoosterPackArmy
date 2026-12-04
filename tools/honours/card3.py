"""Card v2, round 3: full-bleed layout A (Field Manual) in the clear (non-pixel) look.
Every card: the troop's own scene edge to edge, name/ability/stats on translucent panels, a real frame with deliberate
corners, a small honours-tier badge. Finishes are numpy passes on the card image (the shader ideas)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import icons

HERE = os.path.dirname(os.path.abspath(__file__))
GW, GH = 120, 168
SS = 2  # supersampling
F = {"title": "BarlowSemiCondensed-ExtraBold.ttf", "bold": "BarlowSemiCondensed-SemiBold.ttf",
     "body": "BarlowSemiCondensed-Medium.ttf", "reg": "BarlowSemiCondensed-Regular.ttf", "num": "BarlowSemiCondensed-Bold.ttf"}
_fc = {}


def font(kind, px):
    px = max(5, int(round(px)))
    if (kind, px) not in _fc:
        _fc[(kind, px)] = ImageFont.truetype(os.path.join(HERE, "fonts", F[kind]), px)
    return _fc[(kind, px)]


ROM = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
FAMILY = {"Light infantry": "foot", "Heavy infantry": "foot", "Shield infantry": "foot", "Spearmen": "foot",
          "Elite infantry": "foot", "Archers": "ranged", "Skirmishers": "ranged", "Light cavalry": "mounted",
          "Heavy cavalry": "mounted", "Artillery": "engine", "Siege units": "engine", "Engineers": "engine",
          "Support": "command", "Royal guard": "command"}
FAM_COL = {"foot": (70, 88, 112), "ranged": (62, 96, 58), "mounted": (84, 56, 38), "engine": (92, 80, 66),
           "command": (90, 54, 108)}
RAR_COL = {"C": (200, 196, 186), "U": (110, 210, 130), "R": (100, 170, 250), "E": (200, 120, 250), "L": (255, 190, 70)}
RAR_NAME = {"C": "Common", "U": "Uncommon", "R": "Rare", "E": "Epic", "L": "Legendary"}
STAT_HI = {"atk": (255, 170, 140), "hp": (150, 220, 255), "every": (235, 225, 165), "rng": (170, 240, 170),
           "spd": (240, 200, 140), "arm": (195, 205, 225), "n": (230, 220, 200)}
TIER = {"standard": ("STANDARD", (200, 196, 186)), "bronze": ("BRONZE HONOUR", (214, 140, 80)),
        "valour": ("VALOUR", (240, 80, 70)), "renown": ("RENOWN", (120, 200, 255)),
        "glory": ("GLORY", (255, 150, 240)), "immortal": ("IMMORTAL", (255, 210, 90))}


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def might(t):
    return round(t["n"] * t["hp"] * t["atk"] / t["every"] / 10.0)


def fnum(x):
    return ("%.1f" % x).rstrip("0").rstrip(".") if abs(x - round(x)) > 0.04 else "%d" % round(x)


def stat_value(t, k, mult=1.0):
    r1 = lambda x: fnum(round(x)) if x >= 10 and mult != 1.0 else fnum(x)
    return {"atk": lambda: r1(t["atk"] * mult), "hp": lambda: r1(t["hp"] * mult), "every": lambda: fnum(t["every"]) + "s",
            "rng": lambda: str(t["rng"]), "spd": lambda: fnum(t["spd"]), "arm": lambda: t["armour"].split(" / ")[0],
            "n": lambda: "×%d" % t["n"]}[k]()


def wrap(f, s, w):
    out = []
    for para in s.split("\n"):
        cur = ""
        for word in para.split(" "):
            tt = (cur + " " + word) if cur else word
            if f.getlength(tt) <= w or not cur:
                cur = tt
            else:
                out.append(cur)
                cur = word
        out.append(cur)
    return out


def smooth_icon(art, px, ink, hi):
    """A pixel-art icon redrawn smooth: upscale, blur, re-threshold (stands in for vector icons)."""
    im = icons.icon(art, tuple(ink) + (255,), tuple(hi) + (255,))
    k = max(2, int(round(px / im.height)))
    big = im.resize((im.width * k * 4, im.height * k * 4), Image.NEAREST).filter(ImageFilter.GaussianBlur(k * 1.3))
    a = np.asarray(big).astype(np.float32)
    al = np.clip((a[..., 3] - 90) * 3, 0, 255)
    a[..., 3] = al
    a[..., :3] = np.where(al[..., None] > 0, a[..., :3] / np.maximum(a[..., 3:4] / 255 + 1e-3, 1e-3) * 0 + a[..., :3], 0)
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    return out.resize((int(round(im.width * px / im.height)), int(round(px))), Image.LANCZOS)


class Card:
    def __init__(self, S):
        self.S = S
        self.k = S * SS
        self.W, self.H = int(round(GW * self.k)), int(round(GH * self.k))
        self.im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.panel_mask = Image.new("L", (self.W, self.H), 0)
        self.frame_mask = Image.new("L", (self.W, self.H), 0)

    def K(self, *v):
        return [x * self.k for x in v]

    def rrect(self, box, r, fill=None, outline=None, width=0, draw=None):
        (draw or self.d).rounded_rectangle(self.K(*box), radius=r * self.k, fill=fill, outline=outline,
                                           width=int(round(width * self.k)) if width else 0)

    def overlay(self, fn):
        ov = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        fn(ImageDraw.Draw(ov))
        self.im.alpha_composite(ov)

    def text(self, s, box, kind, size, col, align="l", wrap_=False, minsize=None, valign="c", lead=1.14, shadow=True,
             track=0.0):
        x0, y0, x1, y1 = self.K(*box)
        bw, bh = x1 - x0, y1 - y0
        sz = size * self.k
        minsz = (minsize or size * 0.8) * self.k
        while True:
            f = font(kind, sz)
            lines = wrap(f, s, bw) if wrap_ else [s]
            lh = sz * lead
            tot = lh * len(lines) if wrap_ else sz
            if (tot <= bh + 0.3 * self.k and max(f.getlength(l) for l in lines) <= bw) or sz <= minsz:
                break
            sz -= 0.25 * self.k
        if not wrap_:
            while f.getlength(lines[0]) > bw and len(lines[0]) > 2:
                lines[0] = lines[0][:-2] + "…"
        asc, desc = f.getmetrics()
        y = y0 + (bh - tot) / 2 if valign == "c" else y0
        sh = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for l in lines:
            lw = f.getlength(l)
            x = x0 if align == "l" else (x1 - lw if align == "r" else x0 + (bw - lw) / 2)
            ty = y - (asc - sz * 0.74) if not wrap_ else y + (lh - sz) / 2 - (asc - sz * 0.74)
            if shadow:
                sd.text((x, ty + 0.6 * self.k), l, font=f, fill=(0, 0, 0, 170))
            self.d.text((x, ty), l, font=f, fill=col) if False else None
            y += lh
            sd.text((x, ty), l, font=f, fill=tuple(col) + (255,) if len(col) == 3 else col)
        if shadow:
            # soften the shadow a touch
            pass
        self.im.alpha_composite(sh)

    def icon(self, art, x, y, size, ink, hi):
        ic = smooth_icon(art, size * self.k, ink, hi)
        self.im.alpha_composite(ic, (int(x * self.k), int(y * self.k)))

    def done(self, corner="round"):
        mask = corner_mask(self, corner)
        out = self.im.copy()
        a = np.asarray(out).copy()
        a[..., 3] = (a[..., 3].astype(np.float32) * np.asarray(mask).astype(np.float32) / 255).astype(np.uint8)
        out = Image.fromarray(a, "RGBA")
        return out.resize((int(round(GW * self.S)), int(round(GH * self.S))), Image.LANCZOS)


CORNER_R = {"round": 7.0, "caps": 3.0, "bracket": 5.0}


def corner_mask(c, corner):
    m = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, c.W - 1, c.H - 1], radius=CORNER_R[corner] * c.k, fill=255)
    if hasattr(c, "extra_mask"):
        m = ImageChops.multiply(m, c.extra_mask)
    return m


# ------------------------------------------------------------------ the frame
def frame(c, corner, body, trim, inner=(16, 12, 10), width=3.4, metal=None):
    r = CORNER_R[corner]
    W, H = GW, GH
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # border ring = outer rounded rect minus inner rounded rect
    ring = Image.new("L", (c.W, c.H), 0)
    rd = ImageDraw.Draw(ring)
    rd.rounded_rectangle([0, 0, c.W - 1, c.H - 1], radius=r * c.k, fill=255)
    rd.rounded_rectangle(c.K(width, width, W - width, H - width), radius=max(1.5, r - width + 1) * c.k, fill=0)
    # vertical gradient body
    g = np.zeros((c.H, c.W, 4), np.float32)
    t = np.linspace(0, 1, c.H)[:, None]
    lo = np.array(mix(body, (0, 0, 0), 0.35), np.float32)
    hi = np.array(mix(body, (255, 255, 255), 0.18), np.float32)
    g[..., :3] = hi * (1 - t[..., None]) + lo * t[..., None]
    g[..., 3] = np.asarray(ring)
    c.im.alpha_composite(Image.fromarray(g.astype(np.uint8), "RGBA"))
    c.frame_mask.paste(255, mask=ring)
    d.rounded_rectangle([0.5 * c.k, 0.5 * c.k, c.W - 1 - 0.5 * c.k, c.H - 1 - 0.5 * c.k], radius=r * c.k, outline=(10, 8, 8, 255),
                        width=int(0.7 * c.k))
    d.rounded_rectangle(c.K(width - 0.5, width - 0.5, W - width + 0.5, H - width + 0.5), radius=max(1.5, r - width + 1) * c.k,
                        outline=tuple(trim) + (255,), width=max(1, int(0.55 * c.k)))
    d.rounded_rectangle(c.K(1.3, 1.3, W - 1.3, H - 1.3), radius=(r - 1) * c.k, outline=tuple(mix(body, (255, 255, 255), 0.4)) + (160,),
                        width=max(1, int(0.3 * c.k)))
    c.im.alpha_composite(ov)
    if corner == "caps":
        caps(c, metal or (214, 172, 96))
    if corner == "bracket":
        brackets(c, trim)


def caps(c, col):
    """Solid metal corner caps: an L-plate with a bevel and a rivet on each corner."""
    L, T = 15, 5.2
    hi, lo = mix(col, (255, 255, 255), 0.45), mix(col, (0, 0, 0), 0.45)
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        def P(x, y):
            return ((GW - x) if sx else x) * c.k, ((GH - y) if sy else y) * c.k
        poly = [P(0, 3), P(3, 0), P(L, 0), P(L - 2, T), P(T, T), P(T, L - 2), P(0, L)]
        d.polygon(poly, fill=tuple(col) + (255,), outline=(20, 14, 8, 255))
        d.line([P(3.2, 0.9), P(L - 0.8, 0.9)], fill=tuple(hi) + (255,), width=max(1, int(0.5 * c.k)))
        d.line([P(0.9, 3.2), P(0.9, L - 0.8)], fill=tuple(hi) + (255,), width=max(1, int(0.5 * c.k)))
        d.line([P(T + 0.4, T), P(L - 2.2, T)], fill=tuple(lo) + (255,), width=max(1, int(0.5 * c.k)))
        cx, cy = P(2.8, 2.8)
        rr = 1.2 * c.k
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=tuple(hi) + (255,), outline=tuple(lo) + (255,))
    c.im.alpha_composite(ov)
    c.frame_mask.paste(255, mask=ov.split()[3])


def brackets(c, col):
    """Heraldic brackets: a fine inner rule with a small diamond-and-hook bracket at each corner."""
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w = max(1, int(0.45 * c.k))
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        def P(x, y):
            return ((GW - x) if sx else x) * c.k, ((GH - y) if sy else y) * c.k
        d.line([P(5, 12), P(5, 5), P(12, 5)], fill=tuple(col) + (255,), width=w * 2)
        d.line([P(7.2, 16), P(7.2, 7.2), P(16, 7.2)], fill=tuple(col) + (200,), width=w)
        cx, cy = P(5, 5)
        rr = 2.0 * c.k
        d.polygon([(cx, cy - rr), (cx + rr, cy), (cx, cy + rr), (cx - rr, cy)], fill=tuple(col) + (255,), outline=(20, 14, 8, 255))
    c.im.alpha_composite(ov)


# ------------------------------------------------------------------ panels
def panel(c, box, alpha=150, tint=(8, 8, 12), edge=(255, 255, 255), r=3.0):
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(c.K(*box), radius=r * c.k, fill=tuple(tint) + (alpha,))
    d.rounded_rectangle(c.K(*box), radius=r * c.k, outline=tuple(edge) + (70,), width=max(1, int(0.35 * c.k)))
    # blur what's behind the panel a little (frosted glass), then lay the tint
    x0, y0, x1, y1 = [int(v) for v in c.K(*box)]
    reg = c.im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(1.6 * c.k))
    m = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(m).rounded_rectangle(c.K(*box), radius=r * c.k, fill=255)
    c.im.paste(reg, (x0, y0), m.crop((x0, y0, x1, y1)))
    c.im.alpha_composite(ov)
    c.panel_mask.paste(255, mask=m)


def tier_badge(c, tier, x, y, scale=1.0):
    name, col = TIER[tier]
    f = font("bold", 4.6 * scale * c.k)
    w = f.getlength(name) / c.k + 7 * scale
    h = 6.4 * scale
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(c.K(x - w, y, x, y + h), radius=h / 2 * c.k, fill=(12, 10, 12, 205), outline=tuple(col) + (255,),
                        width=max(1, int(0.4 * c.k)))
    cx, cy = (x - w + 3.1 * scale) * c.k, (y + h / 2) * c.k
    rr = 1.5 * scale * c.k
    d.polygon([(cx, cy - rr), (cx + rr, cy), (cx, cy + rr), (cx - rr, cy)], fill=tuple(col) + (255,))
    c.im.alpha_composite(ov)
    c.text(name, (x - w + 5.2 * scale, y + 0.2, x - 1.4 * scale, y + h), "bold", 4.6 * scale, col, "l", shadow=False)


# ------------------------------------------------------------------ the layout
def cover(img, W, H, focus=(0.5, 0.5), zoom=1.0):
    s = max(W / img.width, H / img.height) * zoom
    im = img.resize((int(math.ceil(img.width * s)), int(math.ceil(img.height * s))), Image.LANCZOS)
    cx = int(min(max(focus[0] * im.width - W / 2, 0), im.width - W))
    cy = int(min(max(focus[1] * im.height - H / 2, 0), im.height - H))
    return im.crop((cx, cy, cx + W, cy + H))


def card(t, scene, S=3.0, corner="round", tier="standard", finish="normal", phase=0.3, art_fx=None, valour=None,
         marks=(), cut=None, breakout=False, frame_style=None, mid_fx=None, deco=None, name_x=8, seal=True):
    """scene: PIL RGB image (the troop's backdrop render after post). art_fx(c) runs on the art before the frame;
    finish passes that need the frame run after it."""
    c = Card(S)
    c.im.paste(cover(scene, c.W, c.H).convert("RGBA"), (0, 0))
    if art_fx:
        art_fx(c)
    fam = FAMILY[t["cls"]]
    body = FAM_COL[fam]
    trim = (226, 196, 140)
    wl = tier == "valour"
    thin = tier in ("renown", "glory", "immortal") and finish in ("fullart", "rainbow", "gold")
    if wl:
        body, trim = (120, 24, 30), (240, 190, 90)
    if finish == "gold":
        body, trim = (196, 150, 60), (255, 236, 170)
    if thin:
        frame(c, corner, body if finish == "gold" else (230, 230, 236), trim, width=2.2, metal=(230, 200, 120))
    else:
        frame(c, corner, body, trim, metal=(214, 172, 96) if not wl else (240, 190, 90))
    # panels
    top = (5, 5, GW - 5, 26)
    bot0 = 70 if valour else 88
    bot = (5, bot0, GW - 5, GH - 5)
    tint = (30, 18, 4) if finish == "gold" else (8, 8, 14)
    panel(c, top, 150, tint)
    panel(c, bot, 165, tint)
    if cut is not None and breakout:
        # the troop breaks out: its cut-out drawn again over the frame and the top panel (not over the rules panel)
        a = np.asarray(cover(cut, c.W, c.H)).astype(np.float32)
        a[int((bot0 - 1) * c.k):, :, 3] = 0
        c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA"))
    if deco:
        deco(c)
    if mid_fx:
        mid_fx(c)
    txt = (255, 248, 236)
    acc = (255, 214, 120) if finish != "gold" else (255, 230, 150)
    # name and Might
    c.text(t["name"], (name_x, 5.6, GW - 47, 17.5), "title", 11.5, txt, minsize=8)
    mt = might(t) * (1.44 if wl else 1)
    c.text(fnum(round(mt)), (GW - 31, 5.4, GW - 8, 17.5), "title", 12.5, acc, "r")
    c.text("MIGHT", (GW - 46, 8.2, GW - 30, 14.5), "bold", 4.6, (220, 210, 190), "r", shadow=False)
    # age / class line
    y = 18.2
    ac = (70, 46, 26)
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    if seal:
        ImageDraw.Draw(ov).ellipse(c.K(8, y - 0.4, 15.2, y + 6.8), fill=(214, 172, 96, 255), outline=(40, 26, 12, 255))
        c.im.alpha_composite(ov)
        c.text(ROM[t["age"]], (8, y - 0.2, 15.2, y + 6.6), "title", 5.2, (50, 30, 10), "c", shadow=False)
    c.icon(icons.CLASS[t["cls"]], 17, y - 0.2, 7.2, (12, 10, 10), (240, 228, 200))
    sub = "%s  ·  %s  ·  ×%d troops" % (t["cls"], t["age_name"], t["n"])
    c.text(sub, (25.5, y - 0.3, GW - 8, y + 6.8), "bold", 5.4, (232, 222, 204), "l", minsize=4.4)
    # tier badge, under the name panel on the right
    tier_badge(c, tier, GW - 6, 27.6)
    # ability (or two)
    def ability(name, text, y0, y1, tag, tagcol, size):
        c.icon(icons.STAT["flag"], 8, y0 + 0.6, 6.2, (0, 0, 0), (235, 90, 60) if tag == "ABILITY" else (255, 200, 90))
        c.text(name, (15.5, y0, GW - 34, y0 + 7.4), "bold", 7.6, acc)
        c.text(tag, (GW - 40, y0 + 1.2, GW - 8.5, y0 + 6.6), "bold", 4.4, tagcol, "r", shadow=False)
        c.text(text, (8, y0 + 8.4, GW - 8, y1), "body", size, txt, wrap_=True, valign="t", minsize=size * 0.8, lead=1.12)
    if valour:
        ability(t["ability_name"], t["ability"], bot0 + 2.2, bot0 + 33, "ABILITY", (200, 190, 170), 6.4)
        ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).line(c.K(8, bot0 + 34.3, GW - 8, bot0 + 34.3), fill=(240, 120, 90, 180), width=max(1, int(0.4 * c.k)))
        c.im.alpha_composite(ov)
        ability(valour["name"], valour["text"], bot0 + 35.5, bot0 + 62, "VALOUR ORDER", (255, 150, 120), 6.4)
        sy = bot0 + 62.5
    else:
        ability(t["ability_name"], t["ability"], bot0 + 2.2, bot0 + 40.2, "ABILITY", (200, 190, 170), 7.0)
        sy = bot0 + 40.4
    # synergy
    kind, _, rest = t["synergy_short"].partition(": ")
    c.icon(icons.STAT["link"], 8, sy + 0.4, 5.6, acc, acc)
    c.text(kind.upper(), (15, sy + 0.2, 34, sy + 5.6), "bold", 4.6, acc, shadow=False)
    c.text(rest, (8, sy + 5.8, GW - 8, sy + (12.2 if valour else 18.6)), "reg", 5.9, (236, 228, 214), wrap_=True, valign="t", minsize=4.6 if valour else 5.0, lead=1.06)
    # stats
    st = GH - 18.6
    keys = ["atk", "hp", "every", "rng", "spd", "arm"]
    cw = (GW - 16) / 6
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i, k in enumerate(keys):
        x0 = 8 + i * cw
        od.rounded_rectangle(c.K(x0, st, x0 + cw - 1.2, st + 8), radius=1.6 * c.k, fill=(255, 255, 255, 26))
    c.im.alpha_composite(ov)
    for i, k in enumerate(keys):
        x0 = 8 + i * cw
        c.icon(icons.STAT[k], x0 + 0.9, st + 1.3, 5.4, (0, 0, 0), STAT_HI[k])
        boosted = wl and k in ("atk", "hp")
        c.text(stat_value(t, k, 1.2 if wl else 1.0), (x0 + 6.6, st + 0.3, x0 + cw - 1.6, st + 7.8), "num", 6.8,
               (255, 214, 110) if boosted else txt, "c", minsize=5.4)
    # footer
    fy = GH - 9.8
    c.icon(icons.RARITY[t["r"]], 8, fy + 0.5, 4.2, (0, 0, 0), RAR_COL[t["r"]])
    c.text(RAR_NAME[t["r"]].upper(), (13.5, fy, 50, fy + 5), "bold", 4.6, RAR_COL[t["r"]], shadow=False)
    c.text("%s · %03d/150" % (ROM[t["age"]], t["no"]), (55, fy, GW - 8, fy + 5), "bold", 4.6, (210, 200, 185), "r", shadow=False)
    return c


# ------------------------------------------------------------------ finish passes (numpy on the supersampled card)
def arr(c):
    return np.asarray(c.im).astype(np.float32) / 255.0


def put(c, a):
    c.im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA")
    c.d = ImageDraw.Draw(c.im)


def uv(c):
    v, u = np.mgrid[0:c.H, 0:c.W].astype(np.float32)
    return u / c.W, v / c.H


def lozenge(u, v, n):
    a = np.abs(((u * n + v * n * 1.0) % 1.0) - 0.5) + np.abs(((u * n - v * n * 1.0) % 1.0) - 0.5)
    return np.clip((0.3 - a) * 8, 0, 1)


def rainbow(h):
    return 0.5 + 0.5 * np.cos(6.2831 * (h[..., None] + np.array([0.0, 0.33, 0.67])))


def sparkle(c, density, phase, seed=3, size=1.0):
    rng = np.random.default_rng(seed)
    n = int(density * c.W * c.H / 10000)
    out = np.zeros((c.H, c.W), np.float32)
    xs, ys = rng.integers(0, c.W, n), rng.integers(0, c.H, n)
    tw = (0.5 + 0.5 * np.sin(phase * 25 + rng.random(n) * 40)) ** 6
    out[ys, xs] = tw
    img = Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(size * c.k * 0.4))
    return np.asarray(img).astype(np.float32) / 255 * 3


def band(u, v, phase, w=0.16):
    d = u * 0.8 + v * 0.6 - (phase * 2.4 - 0.4)
    return np.clip(1 - np.abs(d) / w, 0, 1)


def fx_holo(phase):
    def f(c):
        a = arr(c)
        u, v = uv(c)
        lum = a[..., :3].mean(axis=2)
        k = (0.12 + 0.5 * band(u, v, phase, 0.22) + 0.16 * lozenge(u, v, 14)) * (0.4 + 0.6 * lum)
        a[..., :3] += rainbow(u * 0.9 + v * 0.7 + phase) * k[..., None] * 0.7 + sparkle(c, 6, phase)[..., None] * 0.6
        put(c, a)
    return f


def fx_reverse(c, phase):
    """Reverse holo: foil on the frame and the panels, the art stays matte."""
    a = arr(c)
    u, v = uv(c)
    m = np.maximum(np.asarray(c.frame_mask), np.asarray(c.panel_mask)).astype(np.float32) / 255
    k = (0.18 + 0.6 * band(u, v, phase, 0.25) + 0.25 * lozenge(u, v, 22)) * m
    a[..., :3] += rainbow(u * 1.2 - v * 0.5 + phase) * k[..., None] * 0.45 + sparkle(c, 10, phase)[..., None] * m[..., None] * 0.5
    put(c, a)


def fx_cracked(phase):
    def f(c):
        a = arr(c)
        u, v = uv(c)
        rng = np.random.default_rng(7)
        pts = rng.random((70, 2))
        sm = 4
        gu, gv = u[::sm, ::sm], v[::sm, ::sm] * 1.4
        dd = (gu[..., None] - pts[:, 0]) ** 2 + (gv[..., None] - pts[:, 1] * 1.4) ** 2
        srt = np.sort(dd, axis=2)
        idx = np.argmin(dd, axis=2)
        edge = np.clip(1 - (np.sqrt(srt[..., 1]) - np.sqrt(srt[..., 0])) / 0.006, 0, 1)
        facet = rng.random(70)[idx]
        up = lambda x: np.asarray(Image.fromarray((x * 255).astype(np.uint8)).resize((c.W, c.H), Image.BILINEAR)).astype(np.float32) / 255
        facet, edge = up(facet), up(edge)
        lit = np.clip(np.cos(6.2831 * (facet + phase)) * 0.5 + 0.5, 0, 1) ** 3
        silver = np.array([0.85, 0.92, 1.0])
        a[..., :3] = a[..., :3] * (0.85 + 0.1 * facet[..., None]) + silver * (lit * 0.32 + edge * 0.5)[..., None] \
            + rainbow(facet * 2 + phase) * (lit * 0.12)[..., None]
        put(c, a)
    return f


def fx_etched(phase):
    def f(c):
        a = arr(c)
        u, v = uv(c)
        lum = a[..., :3] @ np.array([0.3, 0.55, 0.15])
        lb = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2 * c.k))).astype(np.float32) / 255
        gy, gx = np.gradient(lb * 18)
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        ang = phase * 6.2831
        L = np.array([math.cos(ang) * 0.6, math.sin(ang) * 0.6 - 0.3, 0.75])
        L /= np.linalg.norm(L)
        diff = np.clip(n @ L, 0, 1)
        spec = np.clip(n @ (L + np.array([0, 0, 1.0])) / np.linalg.norm(L + np.array([0, 0, 1.0])), 0, 1) ** 40
        hatch = (np.sin((u * 1.0 + v * 1.4) * c.W * 0.9) > 0.6).astype(np.float32) * 0.06
        grey = lum[..., None] * np.array([1.0, 0.92, 0.78])
        base = a[..., :3] * 0.35 + grey * 0.65
        a[..., :3] = base * (0.55 + 0.6 * diff[..., None]) + spec[..., None] * np.array([1.0, 0.9, 0.7]) * 0.9 - hatch[..., None]
        put(c, a)
    return f


def fx_starfield(phase, sky):
    """Glory: the sky becomes a starfield nebula; stars sparkle over the whole art."""
    def f(c):
        a = arr(c)
        u, v = uv(c)
        s = np.asarray(cover(sky, c.W, c.H)).astype(np.float32) / 255
        rng = np.random.default_rng(2)
        neb = np.asarray(Image.fromarray((rng.random((40, 30)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC)).astype(np.float32) / 255
        nebc = np.dstack([0.25 + 0.5 * neb, 0.1 + 0.2 * (1 - neb), 0.45 + 0.4 * neb]) * (0.35 + 0.65 * (1 - v)[..., None])
        stars = sparkle(c, 40, phase, 11, 0.6)
        bg = nebc * 0.75 + stars[..., None]
        a[..., :3] = a[..., :3] * (1 - s[..., None]) * np.array([0.8, 0.82, 1.0]) + bg * s[..., None]
        a[..., :3] += sparkle(c, 8, phase, 5)[..., None] * 0.7 + rainbow(u - v + phase) * band(u, v, phase, 0.1)[..., None] * 0.25
        put(c, a)
    return f


def fx_ember(phase):
    def f(c):
        a = arr(c)
        u, v = uv(c)
        lum = a[..., :3].mean(axis=2)
        a[..., :3] = a[..., :3] * np.array([1.05, 0.78, 0.6]) * 0.85 + (v ** 3)[..., None] * np.array([0.6, 0.18, 0.02])
        rng = np.random.default_rng(4)
        n = 160
        xs = rng.random(n)
        ys = (rng.random(n) - phase * 0.3 * (0.5 + rng.random(n))) % 1.0
        layer = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for x, y, s in zip(xs, ys, rng.random(n)):
            r = (0.25 + 0.6 * s) * c.k
            X, Y = x * c.W, y * c.H
            d.ellipse([X - r * 3, Y - r * 3, X + r * 3, Y + r * 3], fill=(255, 110, 20, 40))
            d.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 220, 120, 255))
        layer = layer.filter(ImageFilter.GaussianBlur(0.3 * c.k))
        put(c, a)
        c.im.alpha_composite(layer)
    return f


def fx_frost(phase):
    def f(c):
        a = arr(c)
        u, v = uv(c)
        a[..., :3] = a[..., :3] * np.array([0.82, 0.92, 1.08]) + 0.05
        rng = np.random.default_rng(9)
        noise = np.asarray(Image.fromarray((rng.random((84, 60)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC)).astype(np.float32) / 255
        fine = rng.random((c.H, c.W)).astype(np.float32)
        ed = np.minimum(np.minimum(u, 1 - u) * 0.72, np.minimum(v, 1 - v))
        rime = np.clip((0.16 + noise * 0.12 - ed) / 0.05, 0, 1)
        crystal = (fine > 0.86) * np.clip((0.22 + noise * 0.1 - ed) / 0.06, 0, 1)
        a[..., :3] = a[..., :3] * (1 - rime[..., None] * 0.8) + np.array([0.9, 0.96, 1.0]) * (rime * 0.8)[..., None] + crystal[..., None] * 0.5
        a[..., :3] += sparkle(c, 8, phase, 12)[..., None] * 0.5
        put(c, a)
    return f


def fx_scarred(c, phase):
    """Battle-Scarred: torn top-right corner, scorch, blood-spatter foil, scratches."""
    a = arr(c)
    u, v = uv(c)
    rng = np.random.default_rng(21)
    # torn corner
    tear = Image.new("L", (c.W, c.H), 255)
    pts = [(c.W, 0)]
    for i in range(14):
        t = i / 13
        pts.append((c.W * (0.55 + 0.45 * t) + rng.uniform(-1, 1) * 2 * c.k, c.H * 0.22 * (1 - t) + rng.uniform(-1, 1) * 2 * c.k))
    ImageDraw.Draw(tear).polygon([(c.W * 0.55, 0)] + pts[1:] + [(c.W, 0)], fill=0)
    tear = tear.filter(ImageFilter.GaussianBlur(0.4 * c.k))
    tm = np.asarray(tear).astype(np.float32) / 255
    near = np.asarray(tear.filter(ImageFilter.GaussianBlur(6 * c.k))).astype(np.float32) / 255
    scorch = np.clip((1 - near) * 2.2, 0, 1) * tm
    edge = np.clip(1 - np.minimum(np.minimum(u, 1 - u) * 1.4, np.minimum(v, 1 - v)) / 0.06, 0, 1)
    burn = np.clip(scorch + edge * 0.6, 0, 1)
    a[..., :3] = a[..., :3] * (1 - burn[..., None] * 0.85) + np.array([0.35, 0.12, 0.02]) * (burn * (1 - burn) * 1.2)[..., None]
    # blood spatter (metallic: a moving sheen)
    sp = Image.new("L", (c.W, c.H), 0)
    d = ImageDraw.Draw(sp)
    for cx, cy, R in [(0.22, 0.42, 6), (0.78, 0.5, 4), (0.15, 0.85, 3)]:
        X, Y = cx * c.W, cy * c.H
        for _ in range(26):
            r = rng.uniform(0.3, 1.0) * R * c.k * rng.random() ** 2
            dx, dy = rng.normal(0, R * 1.6) * c.k, rng.normal(0, R * 1.6) * c.k
            d.ellipse([X + dx - r, Y + dy - r, X + dx + r, Y + dy + r], fill=255)
        d.ellipse([X - R * c.k * 0.8, Y - R * c.k * 0.6, X + R * c.k * 0.8, Y + R * c.k * 0.6], fill=255)
    spm = np.asarray(sp.filter(ImageFilter.GaussianBlur(0.3 * c.k))).astype(np.float32) / 255
    sheen = band(u, v, phase, 0.2)
    a[..., :3] = a[..., :3] * (1 - spm[..., None] * 0.9) + (np.array([0.42, 0.02, 0.03]) + sheen[..., None] * np.array([0.6, 0.25, 0.2])) * spm[..., None] * 0.9
    # scratches
    sc_ = Image.new("L", (c.W, c.H), 0)
    d = ImageDraw.Draw(sc_)
    for _ in range(7):
        x, y = rng.uniform(0.1, 0.9) * c.W, rng.uniform(0.15, 0.6) * c.H
        L = rng.uniform(8, 20) * c.k
        ang = rng.uniform(-0.6, -0.2)
        d.line([x, y, x + math.cos(ang) * L, y + math.sin(ang) * L], fill=180, width=max(1, int(0.3 * c.k)))
    scm = np.asarray(sc_).astype(np.float32) / 255
    a[..., :3] = a[..., :3] * (1 - scm[..., None] * 0.5) + scm[..., None] * 0.35
    a[..., 3] *= tm
    put(c, a)
    c.extra_mask = Image.fromarray((tm * 255).astype(np.uint8))


def fx_rainbow(c, phase):
    a = arr(c)
    u, v = uv(c)
    lum = a[..., :3].mean(axis=2)
    rb = 0.3 + 0.8 * rainbow((u * 0.9 + v * 0.65 + lum * 0.4 + phase) % 1.0)
    val = a[..., :3].max(axis=2, keepdims=True)
    tinted = rb / np.maximum(rb.max(axis=2, keepdims=True), 1e-3) * val
    out = a[..., :3] * 0.4 + tinted * 0.6 + 0.1 * (1 - a[..., :3])
    out += band(u, v, phase, 0.12)[..., None] * 0.3 + sparkle(c, 10, phase, 8)[..., None] * 0.8
    a[..., :3] = out
    put(c, a)


def gild_img(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    lum = np.clip((a @ np.array([0.3, 0.55, 0.15]) - 0.06) / 0.85, 0, 1) ** 0.9
    stops = np.array([[30, 16, 4], [110, 66, 16], [205, 150, 52], [255, 224, 140], [255, 250, 225]], np.float32) / 255
    x = lum * 4
    i = np.clip(np.floor(x).astype(int), 0, 3)
    f = (x - i)[..., None]
    g = stops[i] * (1 - f) + stops[i + 1] * f
    return Image.fromarray((g * 255).astype(np.uint8), "RGB")


def fx_gold_sheen(c, phase):
    a = arr(c)
    u, v = uv(c)
    a[..., :3] += (band(u, v, phase, 0.1) ** 1.5 * 0.5)[..., None] * np.array([1.0, 0.9, 0.6]) + sparkle(c, 8, phase, 9)[..., None] * 0.7
    put(c, a)


def black_figure(scene, cutimg):
    """Era Alt Art, Classical: Attic black-figure pottery from the hero cut-out (terracotta ground, black glaze
    figures with incised detail lines, meander and tongue bands)."""
    W, H = scene.size
    terr = np.zeros((H, W, 3), np.float32)
    v = np.linspace(0, 1, H)[:, None]
    terr[...] = np.array([0.80, 0.42, 0.2]) * (1 - 0.18 * np.abs(v - 0.4))[..., None]
    rng = np.random.default_rng(3)
    terr *= (0.95 + 0.05 * rng.random((H, W)))[..., None]
    cut = np.asarray(cutimg.convert("RGBA").resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    al = cut[..., 3]
    lum = cut[..., :3].mean(axis=2)
    gy, gx = np.gradient(np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255)
    inc = np.clip((np.hypot(gx, gy) - 0.035) * 14, 0, 1) * (al > 0.9)
    glaze = np.array([0.06, 0.04, 0.03])
    out = terr * (1 - al[..., None]) + glaze * al[..., None]
    out = out * (1 - inc[..., None] * 0.85) + np.array([0.8, 0.42, 0.2]) * inc[..., None] * 0.85
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    # ground line + meander band under the figures
    ys = np.where(al.max(axis=1) > 0.5)[0]
    gy0 = int(ys.max() + 3) if len(ys) else int(H * 0.6)
    d.rectangle([0, gy0, W, gy0 + 2], fill=(16, 10, 8))
    m = 14
    for x in range(-m, W + m, m):
        y = gy0 + 6
        d.line([(x, y + m - 2), (x, y), (x + m - 3, y), (x + m - 3, y + m - 6), (x + 4, y + m - 6), (x + 4, y + 4), (x + m - 7, y + 4)],
               fill=(16, 10, 8), width=2)
    d.rectangle([0, gy0 + m + 8, W, gy0 + m + 10], fill=(16, 10, 8))
    # tongue band on top
    for x in range(0, W, 12):
        d.pieslice([x, -8, x + 11, 14], 0, 180, fill=(16, 10, 8))
    d.rectangle([0, 14, W, 16], fill=(16, 10, 8))
    return img


# ------------------------------------------------------------------ collector marks (stamps; stack on any finish)
def mark_first_muster(c, x, y, r=10):
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    X, Y, R = x * c.k, y * c.k, r * c.k
    col = (200, 40, 40, 215)
    d.ellipse([X - R, Y - R, X + R, Y + R], outline=col, width=int(0.8 * c.k))
    d.ellipse([X - R * 0.78, Y - R * 0.78, X + R * 0.78, Y + R * 0.78], outline=col, width=int(0.4 * c.k))
    f = font("bold", 3.6 * c.k)
    s = "FIRST MUSTER · FIRST MUSTER · "
    for i, ch in enumerate(s):
        ang = -math.pi / 2 + i / len(s) * 6.2831
        cx, cy = X + math.cos(ang) * R * 0.89, Y + math.sin(ang) * R * 0.89
        g = Image.new("RGBA", (int(f.size * 1.6), int(f.size * 1.6)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((f.size * 0.3, 0), ch, font=f, fill=col)
        g = g.rotate(-math.degrees(ang) - 90, resample=Image.BICUBIC)
        ov.alpha_composite(g, (int(cx - g.width / 2), int(cy - g.height / 2)))
    f2 = font("title", 6 * c.k)
    d.text((X, Y - 1.2 * c.k), "I", font=f2, fill=col, anchor="mm")
    d.text((X, Y + 3.6 * c.k), "STAGE 1", font=font("bold", 2.8 * c.k), fill=col, anchor="mm")
    ov = ov.rotate(-14, center=(X, Y), resample=Image.BICUBIC)
    c.im.alpha_composite(ov)


def mark_royal_seal(c, x, y, r=7.5, field=(40, 70, 160), charge=(240, 200, 80)):
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    X, Y, R = x * c.k, y * c.k, r * c.k
    rng = np.random.default_rng(5)
    pts = [(X + math.cos(a) * R * (1 + 0.08 * rng.standard_normal()), Y + math.sin(a) * R * (1 + 0.08 * rng.standard_normal()))
           for a in np.linspace(0, 6.283, 28, endpoint=False)]
    d.polygon(pts, fill=(150, 20, 26, 255))
    d.ellipse([X - R * 0.72, Y - R * 0.72, X + R * 0.72, Y + R * 0.72], fill=(170, 30, 34, 255), outline=(110, 10, 16, 255), width=int(0.4 * c.k))
    # the player's heraldry: a shield with a chevron
    s = R * 0.5
    sh = [(X - s, Y - s), (X + s, Y - s), (X + s, Y + s * 0.2), (X, Y + s * 1.05), (X - s, Y + s * 0.2)]
    d.polygon(sh, fill=tuple(field) + (255,), outline=(60, 8, 10, 255))
    d.polygon([(X - s, Y + s * 0.15), (X, Y - s * 0.55), (X + s, Y + s * 0.15), (X + s, Y + s * 0.45), (X, Y - s * 0.2), (X - s, Y + s * 0.45)],
              fill=tuple(charge) + (255,))
    d.ellipse([X - R * 0.55, Y - R * 0.95, X - R * 0.1, Y - R * 0.6], fill=(220, 120, 120, 120))
    c.im.alpha_composite(ov)


def mark_numbered(c, x, y, s="07/100"):
    f = font("num", 5.2 * c.k)
    w = f.getlength(s) / c.k + 5
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(c.K(x - w, y, x, y + 7), radius=1.5 * c.k, fill=(40, 30, 10, 220), outline=(255, 214, 120, 255), width=int(0.4 * c.k))
    c.im.alpha_composite(ov)
    c.text(s, (x - w, y + 0.2, x, y + 7), "num", 5.2, (255, 226, 150), "c", shadow=False)


def mark_champion(c, x, y, kills=214):
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w, h = 40, 7.5
    d.polygon([tuple(c.K(x - 3, y + 1.5)), tuple(c.K(x + 1, y + h / 2 + 1.5)), tuple(c.K(x - 3, y + h + 1.5)), tuple(c.K(x + 4, y + h + 1.5)),
               tuple(c.K(x + 4, y + 1.5))], fill=(120, 20, 20, 255))
    d.rounded_rectangle(c.K(x, y, x + w, y + h), radius=1 * c.k, fill=(176, 36, 40, 245), outline=(255, 210, 110, 255), width=int(0.4 * c.k))
    # laurel sprigs
    for side in (-1, 1):
        cx = x + w / 2 + side * (w / 2 - 3)
        for i in range(4):
            ex, ey = cx - side * i * 1.3, y + 1.4 + i * 1.3
            d.ellipse(c.K(ex - 0.9, ey - 0.5, ex + 0.9, ey + 0.5), fill=(255, 210, 110, 255))
    c.im.alpha_composite(ov)
    c.text("CHAMPION · %d KILLS" % kills, (x + 5, y + 0.4, x + w - 5, y + h), "bold", 4.4, (255, 236, 180), "c", shadow=False)
