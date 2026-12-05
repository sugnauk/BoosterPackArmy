"""Card v2, round 5: a distinct identity for the two lower honour tiers (Bronze Honour and Valour), three options
each, on the art-first finish face. Builds on card3/card4. Frost is gone from the finish list."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import card3 as C, card4 as K, icons
from card3 import GW, GH, mix, font
from card4 import layer, soft_text, gradient, info_dot, SHORT, VAL_SHORT, _corners

TXT = (255, 248, 236)


# ------------------------------------------------------------------ metal frames with texture
def ring_mask(c, width, r=7.0):
    m = Image.new("L", (c.W, c.H), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, c.W - 1, c.H - 1], radius=r * c.k, fill=255)
    d.rounded_rectangle(c.K(width, width, GW - width, GH - width), radius=max(1.5, r - width + 1) * c.k, fill=0)
    return m


def noise(c, cells, seed, smooth=True):
    rng = np.random.default_rng(seed)
    gw, gh = cells
    im = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8)).resize((c.W, c.H), Image.BICUBIC if smooth else Image.NEAREST)
    return np.asarray(im).astype(np.float32) / 255


def metal_frame(c, base, hi, lo, width=3.6, texture="brushed", accent=None, seed=1, inner_rule=None, outer_rule=(10, 8, 8)):
    """Frame ring filled with a lit metal: vertical light gradient + a texture (brushed, patina, hammered, lacquer)."""
    m = np.asarray(ring_mask(c, width)).astype(np.float32) / 255
    v = np.linspace(0, 1, c.H)[:, None]
    u = np.linspace(0, 1, c.W)[None, :]
    light = np.clip(1.0 - 0.55 * v - 0.25 * u + 0.35 * np.exp(-((u + v - 0.35) / 0.12) ** 2), 0, 1.3)
    base, hi, lo = [np.array(x, np.float32) / 255 for x in (base, hi, lo)]
    col = lo + (hi - lo) * np.clip(light, 0, 1)[..., None] * 0.9 + base * 0.15
    if texture == "brushed":
        streak = np.asarray(Image.fromarray((np.random.default_rng(seed).random((c.H, 1)) * 255).astype(np.uint8)).resize((c.W, c.H))).astype(np.float32) / 255
        col *= (0.9 + 0.2 * streak)[..., None]
    elif texture == "patina":
        n = noise(c, (26, 36), seed) * 0.6 + noise(c, (70, 98), seed + 1) * 0.4
        pat = np.clip((n - 0.45) * 4, 0, 1)
        col = col * (1 - pat[..., None] * 0.75) + np.array(accent or (0.32, 0.62, 0.52)) * pat[..., None] * 0.75
        col *= (0.92 + 0.16 * noise(c, (140, 196), seed + 2))[..., None]
    elif texture == "hammered":
        n = noise(c, (34, 48), seed) * 0.7 + noise(c, (80, 112), seed + 3) * 0.3
        gy, gx = np.gradient(n * 6 * c.k)
        dent = np.clip(0.5 + (gx * 0.5 - gy * 0.7), 0, 1)
        col *= (0.8 + 0.4 * dent)[..., None]
    elif texture == "lacquer":
        col = col * 0.85 + 0.25 * np.exp(-((u - v * 0.6 - 0.3) / 0.05) ** 2)[..., None]
    a = np.zeros((c.H, c.W, 4), np.float32)
    a[..., :3] = np.clip(col, 0, 1) * 255
    a[..., 3] = m * 255
    c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA"))
    c.frame_mask.paste(255, mask=ring_mask(c, width))
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    r = 7.0
    d.rounded_rectangle([0.4 * c.k, 0.4 * c.k, c.W - 1 - 0.4 * c.k, c.H - 1 - 0.4 * c.k], radius=r * c.k, outline=tuple(outer_rule) + (255,),
                        width=max(1, int(0.6 * c.k)))
    d.rounded_rectangle(c.K(1.2, 1.2, GW - 1.2, GH - 1.2), radius=(r - 1) * c.k, outline=tuple((hi * 255).astype(int)) + (150,),
                        width=max(1, int(0.3 * c.k)))
    if inner_rule:
        for i, (colr, wd, off) in enumerate(inner_rule):
            w0 = width - 0.4 + off
            d.rounded_rectangle(c.K(w0, w0, GW - w0, GH - w0), radius=max(1.5, r - w0 + 1) * c.k, outline=tuple(colr) + (255,),
                                width=max(1, int(wd * c.k)))
    c.im.alpha_composite(ov)


def edge_motif(c, kind, col, alpha=0.22, depth=12):
    """A faint repeating motif on the art, only near the frame (fades out toward the middle)."""
    u = np.linspace(0, GW, c.W)[None, :]
    v = np.linspace(0, GH, c.H)[:, None]
    ed = np.minimum(np.minimum(u, GW - u), np.minimum(v, GH - v))
    fade = np.clip(1 - (ed - 3) / depth, 0, 1)
    if kind == "chevron":
        p = (np.abs(((u / 3.0) % 2) - 1) * 3 + v) % 4.0
        pat = (p < 0.7).astype(np.float32)
    elif kind == "scale":
        ry = (v / 3.2)
        rx = u / 3.2 + (np.floor(ry) % 2) * 0.5
        fy, fx = ry % 1, rx % 1
        pat = (np.abs(np.hypot(fx - 0.5, fy) - 0.5) < 0.07).astype(np.float32)
    elif kind == "laurel":
        p = np.sin(u * 1.4) * np.sin(v * 1.4)
        pat = (np.abs(p) > 0.92).astype(np.float32)
    else:
        pat = np.zeros_like(fade)
    a = np.zeros((c.H, c.W, 4), np.float32)
    a[..., :3] = col
    a[..., 3] = pat * fade * alpha * 255
    c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(0.2 * c.k)))


# ------------------------------------------------------------------ crests and medals
def medal_ribbon(c, x, y_medal, r=3.6, w=5.4, stripes=((120, 30, 30), (240, 220, 170), (30, 90, 70), (240, 220, 170), (120, 30, 30)),
                 metal=((205, 127, 70), (255, 200, 140), (110, 60, 30))):
    """Campaign medal hanging from a striped ribbon that comes down from the card's top edge."""
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    sw = w / len(stripes)
    for i, s in enumerate(stripes):
        d.polygon([((x - w / 2 + i * sw) * k, 0), ((x - w / 2 + (i + 1) * sw) * k, 0), ((x - w / 2 + (i + 1) * sw) * k, (y_medal - 3.2) * k),
                   ((x - w / 2 + i * sw) * k, (y_medal - 3.2) * k)], fill=tuple(s) + (255,))
    d.polygon([((x - w / 2) * k, (y_medal - 3.2) * k), ((x + w / 2) * k, (y_medal - 3.2) * k), (x * k, (y_medal - 1.6) * k)], fill=(60, 20, 20, 255))
    base, hi, lo = metal
    sc = r / 3.6
    d.ellipse([(x - r) * k, (y_medal - r) * k, (x + r) * k, (y_medal + r) * k], fill=tuple(lo) + (255,))
    d.ellipse([(x - r + 0.5) * k, (y_medal - r + 0.5) * k, (x + r - 0.5) * k, (y_medal + r - 0.5) * k], fill=tuple(base) + (255,))
    d.ellipse([(x - r + 0.5) * k, (y_medal - r + 0.5) * k, (x + r - 1.4) * k, (y_medal + r - 1.6) * k], fill=tuple(mix(base, hi, 0.5)) + (255,))
    # embossed star
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = (2.2 if i % 2 == 0 else 0.95) * sc
        pts.append(((x + math.cos(a) * rr) * k, (y_medal + math.sin(a) * rr) * k))
    d.polygon(pts, fill=tuple(hi) + (255,), outline=tuple(lo) + (255,))
    c.im.alpha_composite(ov)


def laurel_wreath(c, cx, cy, rx, ry, leaf=(232, 180, 80), dark=(140, 30, 30), berries=True, open_top=True):
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    for side in (-1, 1):
        for i in range(8):
            t = 0.15 + i * 0.1
            ang = math.pi / 2 + side * t * math.pi
            px, py = cx + math.cos(ang) * rx, cy + math.sin(ang) * ry
            leafim = Image.new("RGBA", (int(3.4 * k), int(3.4 * k)), (0, 0, 0, 0))
            ImageDraw.Draw(leafim).ellipse([0.2 * k, 1.1 * k, 3.2 * k, 2.3 * k], fill=tuple(leaf) + (255,), outline=tuple(mix(leaf, (0, 0, 0), 0.5)) + (255,))
            leafim = leafim.rotate(-math.degrees(ang) + (60 if side > 0 else -60) + 90, resample=Image.BICUBIC)
            ov.alpha_composite(leafim, (int(px * k - leafim.width / 2), int(py * k - leafim.height / 2)))
            if berries and i % 3 == 1:
                bx, by = cx + math.cos(ang) * rx * 0.82, cy + math.sin(ang) * ry * 0.82
                d.ellipse([(bx - 0.5) * k, (by - 0.5) * k, (bx + 0.5) * k, (by + 0.5) * k], fill=tuple(dark) + (255,))
    # ribbon tie at the bottom
    d.polygon([((cx - 1.8) * k, (cy + ry) * k), ((cx + 1.8) * k, (cy + ry) * k), ((cx + 2.6) * k, (cy + ry + 2.4) * k), ((cx + 1.2) * k, (cy + ry + 1.6) * k),
               (cx * k, (cy + ry + 0.6) * k), ((cx - 1.2) * k, (cy + ry + 1.6) * k), ((cx - 2.6) * k, (cy + ry + 2.4) * k)], fill=tuple(dark) + (255,))
    c.im.alpha_composite(ov)


def swords_shield(c, x, y, s=4.2, field=(150, 24, 32), metal=(230, 190, 100)):
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    for sgn in (-1, 1):
        x0, y0, x1, y1 = x - sgn * s * 1.15, y - s * 1.1, x + sgn * s * 1.15, y + s * 1.25
        d.line([(x0 * k, y0 * k), (x1 * k, y1 * k)], fill=(225, 225, 230, 255), width=max(1, int(0.7 * k)))
        hx, hy = x0 + (x1 - x0) * 0.78, y0 + (y1 - y0) * 0.78
        d.line([((hx - 1.0) * k, (hy + sgn * 1.0 * 0) * k - 0.9 * k), ((hx + 1.0) * k, hy * k + 0.9 * k)], fill=tuple(metal) + (255,), width=max(1, int(0.6 * k)))
    poly = [(x - s * 0.8, y - s * 0.85), (x + s * 0.8, y - s * 0.85), (x + s * 0.8, y + s * 0.2), (x, y + s * 1.05), (x - s * 0.8, y + s * 0.2)]
    d.polygon([(px * k, py * k) for px, py in poly], fill=tuple(field) + (255,), outline=tuple(metal) + (255,), width=max(1, int(0.5 * k)))
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = (1.5 if i % 2 == 0 else 0.65)
        pts.append(((x + math.cos(a) * rr) * k, (y - 0.1 + math.sin(a) * rr) * k))
    d.polygon(pts, fill=tuple(metal) + (255,))
    c.im.alpha_composite(ov)


def war_banner(c, x, w=10, h=22, col=(150, 24, 32), edge=(240, 190, 90)):
    """A swallow-tailed banner hanging from the top edge."""
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    d.rectangle([(x - 0.6) * k, 0, (x + w + 0.6) * k, 1.2 * k], fill=tuple(edge) + (255,))
    poly = [(x, 0.6), (x + w, 0.6), (x + w, h), (x + w / 2, h - 3.4), (x, h)]
    d.polygon([(px * k, py * k) for px, py in poly], fill=tuple(col) + (255,), outline=tuple(edge) + (255,), width=max(1, int(0.45 * k)))
    d.polygon([(px * k, py * k) for px, py in [(x + 0.8, 1.4), (x + w - 0.8, 1.4), (x + w - 0.8, h - 1.4), (x + w / 2, h - 4.6), (x + 0.8, h - 1.4)]],
              outline=tuple(edge) + (160,), width=max(1, int(0.25 * k)))
    c.im.alpha_composite(ov)


# ------------------------------------------------------------------ the notched brackets, by tier
NOTCH = {"bronze": ((205, 127, 70), (255, 205, 150), 1), "valour": ((150, 22, 30), (250, 200, 100), 2),
         "renown": ((200, 205, 215), (255, 255, 255), 3), "glory": ((236, 170, 230), (255, 240, 255), 3),
         "immortal": ((245, 205, 100), (255, 245, 200), 3)}


def notched(tier, scale=1.0):
    col, edge, teeth = NOTCH[tier]

    def tile(d, k, im):
        # a smooth bracket hugging the card's rounded corner: a dark keyline, the metal band, a bright inner hairline,
        # round caps; a round gem on the bend and round studs along both arms
        T, L, o = 2.0 * scale, 16 * scale, 1.9
        R = 7.0 - o + T * 0.5           # the band follows the card's corner radius (7 units)
        cx = cy = o + R
        m = o + T * 0.5                 # the band's centre line
        r = R - T * 0.5
        dk = (20, 14, 8, 255)

        def band(colr, w):
            wi = max(1, int(round(w * k)))
            d.arc([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], 180, 270, fill=colr, width=wi)
            d.line([(cx * k, m * k), (L * k, m * k)], fill=colr, width=wi)
            d.line([(m * k, cy * k), (m * k, L * k)], fill=colr, width=wi)
            for (x, y) in ((L, m), (m, L)):
                d.ellipse([(x - w / 2) * k, (y - w / 2) * k, (x + w / 2) * k, (y + w / 2) * k], fill=colr)
        band(dk, T + 0.7)
        band(tuple(col) + (255,), T)
        band(tuple(edge) + (170,), T * 0.28)
        gx, gy, gr = cx - r * 0.7071, cy - r * 0.7071, 1.35 * scale
        d.ellipse([(gx - gr - 0.35) * k, (gy - gr - 0.35) * k, (gx + gr + 0.35) * k, (gy + gr + 0.35) * k], fill=dk)
        d.ellipse([(gx - gr) * k, (gy - gr) * k, (gx + gr) * k, (gy + gr) * k], fill=tuple(edge) + (255,))
        d.ellipse([(gx - gr * 0.45) * k, (gy - gr * 0.6) * k, (gx + gr * 0.05) * k, (gy - gr * 0.1) * k], fill=(255, 255, 255, 200))
        for i in range(teeth):
            x = L - 2.4 - i * 2.4
            for (px, py) in ((x, m), (m, x)):
                d.ellipse([(px - 0.55) * k, (py - 0.55) * k, (px + 0.55) * k, (py + 0.55) * k], fill=tuple(edge) + (255,), outline=dk)
    return lambda c: _corners(c, tile, size=int(24 * scale))


# ------------------------------------------------------------------ tier styles: three options each
def _plaque(c, box, base, hi, lo, rivets=True):
    """A bevelled metal name plaque (Bronze B2)."""
    x0, y0, x1, y1 = box
    m = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(m).rounded_rectangle(c.K(*box), radius=1.6 * c.k, fill=255)
    v = np.linspace(0, GH, c.H)[:, None]
    t = np.clip((v - y0) / (y1 - y0), 0, 1)
    col = np.array(hi) * (1 - t[..., None]) * 0.9 + np.array(lo) * t[..., None]
    col = col * np.ones((1, c.W, 1))
    a = np.zeros((c.H, c.W, 4), np.float32)
    a[..., :3] = col * (0.92 + 0.12 * noise(c, (200, 6), 5))[..., None]
    a[..., 3] = np.asarray(m)
    c.im.alpha_composite(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"))
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(c.K(*box), radius=1.6 * c.k, outline=tuple(lo) + (255,), width=max(1, int(0.4 * c.k)))
    d.line(c.K(x0 + 1.2, y0 + 0.6, x1 - 1.2, y0 + 0.6), fill=tuple(mix(hi, (255, 255, 255), 0.5)) + (200,), width=max(1, int(0.3 * c.k)))
    if rivets:
        for rx in (x0 + 1.8, x1 - 1.8):
            ry = (y0 + y1) / 2
            d.ellipse(c.K(rx - 0.8, ry - 0.8, rx + 0.8, ry + 0.8), fill=tuple(hi) + (255,), outline=tuple(lo) + (255,))
    c.im.alpha_composite(ov)


def _banner_bar(c, box, col=(110, 16, 24), edge=(240, 190, 90)):
    """A swallow-tailed crimson banner behind the name (Valour V2)."""
    x0, y0, x1, y1 = box
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    mid = (y0 + y1) / 2
    poly = [(x0, y0), (x1, y0), (x1 - 2.6, mid), (x1, y1), (x0, y1)]
    d.polygon([(px * c.k, py * c.k) for px, py in poly], fill=tuple(col) + (215,), outline=tuple(edge) + (255,), width=max(1, int(0.45 * c.k)))
    d.line(c.K(x0 + 0.8, y1 - 1.0, x1 - 2.4, y1 - 1.0), fill=tuple(edge) + (120,), width=max(1, int(0.25 * c.k)))
    c.im.alpha_composite(ov)


BRONZE = ((205, 127, 70), (255, 200, 140), (92, 52, 24))
STEEL = ((70, 70, 76), (150, 150, 158), (22, 22, 26))


def style(tier, opt):
    """Returns the hooks for one tier option: frame, motif, crest, name bar, name_x, notch, valour-order look."""
    s = {"name_x": 6.5, "motif": None, "under_name": None, "crest": None, "frame": None, "notch": tier, "order": "plain",
         "label": ""}
    if tier == "bronze":
        if opt == 1:
            s.update(label="B1 · Medal & patina",
                     frame=lambda c: metal_frame(c, *BRONZE, width=5.0, texture="patina", seed=3,
                                                 inner_rule=[((255, 205, 150), 0.4, 0.0), ((92, 52, 24), 0.4, 1.0)]),
                     crest=lambda c: medal_ribbon(c, 13.0, 15.0, r=5.4, w=7.6), name_x=21.5,
                     motif=lambda c: edge_motif(c, "laurel", (255, 200, 140), 0.18, 10))
        elif opt == 2:
            s.update(label="B2 · Bronze plaque",
                     frame=lambda c: metal_frame(c, *BRONZE, width=5.0, texture="brushed", seed=4,
                                                 inner_rule=[((255, 210, 160), 0.4, 0.0)]),
                     under_name=lambda c: _plaque(c, (4.2, 3.6, GW - 4.2, 16.8), (205, 127, 70), (255, 214, 160), (120, 66, 30)),
                     name_ink=(58, 30, 10),
                     motif=lambda c: edge_motif(c, "chevron", (255, 190, 120), 0.16, 9))
        else:
            def ribbon_bar(c):
                ov = layer(c)
                d = ImageDraw.Draw(ov)
                stripes = [(30, 90, 70), (240, 220, 170), (170, 40, 40), (240, 220, 170), (30, 90, 70)]
                x0, x1, y0, y1 = 30, GW - 30, -0.2, 5.4
                w = (x1 - x0) / len(stripes)
                for i, col in enumerate(stripes):
                    d.rectangle(c.K(x0 + i * w, y0, x0 + (i + 1) * w, y1), fill=tuple(col) + (255,))
                d.rectangle(c.K(x0, y0, x1, y1), outline=(92, 52, 24, 255), width=max(1, int(0.4 * c.k)))
                pts = []
                for i in range(10):
                    an = -math.pi / 2 + i * math.pi / 5
                    rr = 2.4 if i % 2 == 0 else 1.0
                    pts.append(((GW / 2 + math.cos(an) * rr * 1.3) * c.k, (2.7 + math.sin(an) * rr * 1.3) * c.k))
                d.polygon(pts, fill=(255, 205, 150, 255), outline=(92, 52, 24, 255))
                c.im.alpha_composite(ov)
            s.update(label="B3 · Campaign ribbon",
                     frame=lambda c: metal_frame(c, *BRONZE, width=5.0, texture="brushed", seed=5,
                                                 inner_rule=[((30, 90, 70), 0.9, 0.0), ((255, 205, 150), 0.35, 1.1)]),
                     crest=ribbon_bar)
    elif tier == "valour":
        if opt == 1:
            s.update(label="V1 · Blackened steel & red-gold laurel",
                     frame=lambda c: metal_frame(c, *STEEL, width=5.4, texture="hammered", seed=7,
                                                 inner_rule=[((190, 24, 34), 1.3, 0.0), ((240, 190, 90), 0.45, 1.5)]),
                     crest=lambda c: laurel_wreath(c, GW - 16.5, 10.6, 10.0, 7.4, (245, 186, 70), (190, 24, 34)),
                     motif=lambda c: edge_motif(c, "scale", (240, 120, 100), 0.2, 11), order="steel")
        elif opt == 2:
            s.update(label="V2 · War banner",
                     frame=lambda c: metal_frame(c, (130, 20, 28), (210, 60, 60), (60, 8, 12), width=5.2, texture="lacquer",
                                                 inner_rule=[((240, 190, 90), 0.6, 0.0)]),
                     crest=lambda c: (war_banner(c, 6.0, 14, 30), swords_shield(c, 13.0, 12.0, 4.6)), name_x=22,
                     under_name=lambda c: _banner_bar(c, (20, 4.6, GW - 30, 15.8)), order="scroll")
        else:
            def ember(c):
                u = np.linspace(0, GW, c.W)[None, :]
                v = np.linspace(0, GH, c.H)[:, None]
                ed = np.minimum(np.minimum(u, GW - u), np.minimum(v, GH - v))
                g = np.exp(-np.clip(ed - 5, 0, None) / 5.0) * (ed > 4.5)
                n = noise(c, (40, 56), 12)
                a = np.zeros((c.H, c.W, 4), np.float32)
                a[..., :3] = np.array([255, 110, 30])
                a[..., 3] = np.clip(g * (0.6 + 0.8 * n), 0, 1) * 235
                c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA"))
            s.update(label="V3 · Iron & ember",
                     frame=lambda c: metal_frame(c, (40, 36, 34), (110, 100, 94), (12, 10, 10), width=5.4, texture="hammered", seed=9,
                                                 inner_rule=[((255, 120, 40), 0.8, 0.0)]),
                     motif=ember, crest=lambda c: swords_shield(c, 13.0, 11.4, 5.0), name_x=21.5, order="ember")
    return s


def valour_order(c, y, kind):
    """The second ability, shown as its own clearly marked block."""
    box = (6.0, y - 0.6, GW - 6.0, y + 12.8)
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    if kind == "steel":
        d.rounded_rectangle(c.K(*box), radius=1.6 * c.k, fill=(70, 10, 16, 150), outline=(240, 190, 90, 220), width=max(1, int(0.35 * c.k)))
        d.rectangle(c.K(box[0], box[1], box[0] + 1.4, box[3]), fill=(200, 30, 40, 255))
    elif kind == "scroll":
        d.rounded_rectangle(c.K(*box), radius=1.0 * c.k, fill=(232, 214, 176, 235), outline=(120, 70, 30, 255), width=max(1, int(0.35 * c.k)))
        sx, sy, r = GW - 11, y + 6.2, 3.0
        d.ellipse(c.K(sx - r, sy - r, sx + r, sy + r), fill=(170, 24, 34, 255), outline=(110, 10, 16, 255))
        d.text((sx * c.k, sy * c.k), "V", font=font("title", 3.6 * c.k), fill=(255, 210, 170), anchor="mm")
    else:
        d.rounded_rectangle(c.K(*box), radius=1.6 * c.k, fill=(40, 12, 6, 160), outline=(255, 120, 40, 220), width=max(1, int(0.35 * c.k)))
        d.rectangle(c.K(box[0], box[1], box[0] + 1.4, box[3]), fill=(255, 110, 30, 255))
    c.im.alpha_composite(ov)
    ink = (50, 20, 10) if kind == "scroll" else TXT
    accent = (150, 20, 28) if kind == "scroll" else (255, 190, 120)
    c.text(VAL_SHORT[0], (9.2, y + 0.2, GW - 44, y + 6.6), "bold", 6.6, accent, shadow=kind != "scroll")
    # badge
    bx1 = GW - (16 if kind == "scroll" else 8.5)
    f = font("bold", 3.9 * c.k)
    w = f.getlength("VALOUR ORDER") / c.k + 3
    ov = layer(c)
    ImageDraw.Draw(ov).rounded_rectangle(c.K(bx1 - w, y + 0.8, bx1, y + 5.6), radius=1.2 * c.k,
                                         fill=(150, 20, 28, 255) if kind != "ember" else (200, 80, 20, 255), outline=(240, 190, 90, 255),
                                         width=max(1, int(0.3 * c.k)))
    c.im.alpha_composite(ov)
    c.text("VALOUR ORDER", (bx1 - w, y + 1.0, bx1, y + 5.6), "bold", 3.9, (255, 230, 170), "c", shadow=False)
    c.text(VAL_SHORT[1], (9.2, y + 6.4, GW - (17 if kind == "scroll" else 8), y + 12.2), "body", 5.5, ink, minsize=4.6, shadow=kind != "scroll")


def card_tier(t, scene, tier="bronze", opt=1, S=2.0, phase=0.3, art_fx=None, mid_fx=None, cut=None, breakout=False, rid=None,
              marks=None):
    """The art-first finish face with a tier style. Renown/Glory/Immortal keep the round-4 look + notched brackets."""
    st = style(tier, opt) if tier in ("bronze", "valour") else {"name_x": 6.5, "motif": None, "under_name": None, "crest": None,
                                                                 "frame": None, "notch": tier, "order": "plain"}
    if tier in ("renown", "glory", "immortal"):
        st["crest"] = lambda cc: globals()["EMBLEM"][tier](cc)
        st["name_x"] = 21.5
    valour = tier == "valour"
    c = C.Card(S)
    c.im.paste(C.cover(scene, c.W, c.H).convert("RGBA"), (0, 0))
    if art_fx:
        art_fx(c)
    if st["motif"]:
        st["motif"](c)
    if st["frame"]:
        st["frame"](c)
    else:
        body, trim = {"renown": ((228, 228, 236), (255, 255, 255)), "glory": ((236, 220, 240), (255, 255, 255)),
                      "immortal": ((196, 150, 60), (255, 236, 170))}.get(tier, (C.FAM_COL[C.FAMILY[t["cls"]]], (226, 196, 140)))
        C.frame(c, "round", body, trim, width=2.3)
    gradient(c, 0, 30, 0.55, 0.0)
    pan0 = GH - (47 if valour else 33)
    gradient(c, pan0 - 22, GH, 0.0, 0.55)
    tint = (30, 18, 4) if tier == "immortal" else ((14, 6, 8) if valour else (8, 8, 14))
    C.panel(c, (5, pan0, GW - 5, GH - 5), 110, tint, r=3.0)
    if cut is not None and breakout:
        a = np.asarray(C.cover(cut, c.W, c.H)).astype(np.float32)
        a[int((pan0 - 1) * c.k):, :, 3] = 0
        c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), "RGBA"))
    if st["notch"] in NOTCH:
        notched(st["notch"], 1.25 if tier in ("bronze", "valour") else 1.0)(c)
    if mid_fx:
        mid_fx(c)
    if st["under_name"]:
        st["under_name"](c)
    if st["crest"]:
        st["crest"](c)
    acc = (255, 214, 120) if tier != "immortal" else (255, 232, 160)
    nx = st["name_x"]
    if st.get("name_ink"):
        c.text(t["name"], (nx + 1.5, 4.6, GW - 30, 15.6), "title", 11.0, st["name_ink"], shadow=False, minsize=8)
    else:
        soft_text(c, t["name"], (nx, 4.6, GW - 30, 15.6), "title", 11.0, TXT)
    mt = C.might(t) * (1.44 if valour else 1)
    if st.get("name_ink"):
        c.text(C.fnum(round(mt)), (GW - 30, 4.4, GW - 8.5, 15.6), "title", 11.5, (110, 40, 16), "r", shadow=False)
    else:
        soft_text(c, C.fnum(round(mt)), (GW - 30, 4.4, GW - 7.5, 15.6), "title", 11.5, acc, "r")
    soft_text(c, "%s · %s · ×%d" % (C.ROM[t["age"]], t["cls"], t["n"]), (nx + 0.3, 16.6 if st["under_name"] else 15.4, GW - 40, 22.4 if st["under_name"] else 21.4),
              "bold", 5.0, (236, 228, 212))
    C.tier_badge(c, tier, GW - 6, 20.6 if valour and opt == 1 else 16.2, 0.85)
    y = pan0 + 1.8
    c.icon(icons.STAT["flag"], 7.5, y + 0.4, 5.4, (0, 0, 0), (235, 90, 60))
    c.text(t["ability_name"], (14, y, GW - 16, y + 6.6), "bold", 6.8, acc)
    info_dot(c, GW - 10, y + 3.3)
    c.text(SHORT.get(rid, t["ability"][:46]), (7.5, y + 6.6, GW - 7.5, y + 12.6), "body", 5.6, TXT, minsize=4.8)
    if valour:
        valour_order(c, y + 14.0, st["order"])
    sy = GH - 18.6
    ov = layer(c)
    ImageDraw.Draw(ov).line(c.K(7.5, sy - 0.8, GW - 7.5, sy - 0.8), fill=(255, 255, 255, 50), width=max(1, int(0.3 * c.k)))
    c.im.alpha_composite(ov)
    keys = ["atk", "hp", "every", "rng", "spd", "arm"]
    cw = (GW - 15) / 6
    for i, kk in enumerate(keys):
        x0 = 7.5 + i * cw
        c.icon(icons.STAT[kk], x0, sy + 1.0, 4.4, (0, 0, 0), C.STAT_HI[kk])
        boosted = valour and kk in ("atk", "hp")
        c.text(C.stat_value(t, kk, 1.2 if valour else 1.0), (x0 + 5.0, sy + 0.2, x0 + cw - 0.8, sy + 6.6), "num", 5.6,
               (255, 200, 90) if boosted else TXT, "l", minsize=4.6)
    fy = GH - 10.4
    c.icon(icons.RARITY[t["r"]], 7.5, fy + 0.6, 3.6, (0, 0, 0), C.RAR_COL[t["r"]])
    c.text(C.RAR_NAME[t["r"]].upper(), (12.4, fy, 50, fy + 4.6), "bold", 4.0, C.RAR_COL[t["r"]], shadow=False)
    if valour:
        c.text("+20% ATK · HP", (40, fy, 80, fy + 4.6), "bold", 4.0, (255, 200, 90), "c", shadow=False)
    c.text("%s · %03d/150" % (C.ROM[t["age"]], t["no"]), (55, fy, GW - 7.5, fy + 4.6), "bold", 4.0, (210, 200, 185), "r", shadow=False)
    if marks:
        marks(c)
    return c


# ------------------------------------------------------------------ Fire: the elemental counterpart of Frost A
def fx_fire_a(phase):
    """Fire A, built like Frost A turned hot: flame tongues lick in from the sides (rising, fading upward) where Frost
    grows crystals; a charred rim with molten-gold ember crackle where Frost has its frosted rim; heat shimmer on the art
    near the edges; a warm orange-to-crimson iridescent band; glowing sparks drifting up where Frost has glints."""
    def f(c):
        a = K.arr(c)
        H, W = c.H, c.W
        u, v = K.uv(c)
        ug, vg = u * GW, v * GH
        ed = np.minimum(np.minimum(ug, GW - ug), np.minimum(vg, GH - vg))
        side = np.minimum(ug, GW - ug)
        rng = np.random.default_rng(31)
        n1 = noise(c, (24, 34), 31)
        # heat shimmer: horizontal wobble of the art near the edges, scrolling upward with the phase
        near = np.clip(1 - (ed - 4) / 16, 0, 1)
        dx = (np.sin(vg * 1.7 + phase * 6.283 * 2 + n1 * 6) * 0.9 * c.k * near).astype(int)
        xx = np.clip(np.arange(W)[None, :] + dx, 0, W - 1)
        art = a[np.arange(H)[:, None], xx, :3]
        warm = art * np.array([1.1, 0.88, 0.72]) + np.array([0.05, 0.015, 0.0])
        # flames from the sides and the bottom corners, scrolling upward
        fl = np.asarray(Image.fromarray((rng.random((60, 30)) * 255).astype(np.uint8)).resize((W, H * 2), Image.BICUBIC)).astype(np.float32) / 255
        off = int((phase % 1.0) * H)
        fl = fl[H - off: 2 * H - off] if off > 0 else fl[H:2 * H]
        fl2 = noise(c, (70, 40), 33)
        reach = 9 + 15 * fl + 5 * fl2 - (1 - v) * 10          # taller low down, shorter toward the top
        flame = np.clip((reach - side) / 7, 0, 1) * np.clip(v * 1.6 - 0.1, 0, 1)
        flame = np.maximum(flame, np.clip((reach * 0.9 - (GH - vg)) / 6, 0, 1))
        fcol = np.where(flame[..., None] > 0.75, np.array([1.0, 0.92, 0.6]),
                        np.where(flame[..., None] > 0.4, np.array([1.0, 0.55, 0.12]), np.array([0.75, 0.12, 0.05])))
        out = warm * (1 - flame[..., None] * 0.35) + fcol * (flame ** 1.2)[..., None] * 0.85
        # charred rim with molten crackle
        cell, gap, _ = K._voronoi(c, 160, 35, sm=2)
        crack = np.clip(1 - gap / 0.0045, 0, 1)
        rim = np.clip((8 + n1 * 6 - ed) / 6, 0, 1)
        char = np.clip((3.6 + n1 * 3 - ed) / 3, 0, 1)
        out = out * (1 - (rim * 0.55 + char * 0.35)[..., None]) + np.array([0.08, 0.03, 0.02]) * (char * 0.35)[..., None]
        hue = 0.5 + 0.5 * np.cos(6.283 * (u * 0.8 + v * 0.6 - phase))
        molten = np.array([1.0, 0.82, 0.35]) * hue[..., None] + np.array([0.95, 0.25, 0.08]) * (1 - hue[..., None])
        pulse = 0.65 + 0.35 * np.cos(6.283 * (phase * 2 + cell * 0.13))
        out += molten * (crack * rim * pulse)[..., None] * 1.1
        # warm iridescent band (orange - crimson - gold), like Frost's light band
        band = K.band(u, v, phase, 0.14)
        irid = np.array([1.0, 0.45, 0.1]) * (0.5 + 0.5 * np.cos(6.283 * (u + v + phase)))[..., None] \
            + np.array([0.85, 0.1, 0.2]) * (0.5 - 0.5 * np.cos(6.283 * (u + v + phase)))[..., None]
        out += irid * (band * (0.18 + 0.5 * rim + 0.4 * flame))[..., None] * 0.6
        a[..., :3] = out
        K.put(c, a)
        # sparks drifting up (with short trails), thickest near the sides and bottom
        ov = layer(c)
        d = ImageDraw.Draw(ov)
        n = 90
        xs = rng.random(n)
        xs = np.where(rng.random(n) < 0.7, np.where(xs < 0.5, xs * 0.35, 1 - (1 - xs) * 0.35), xs)
        sp = 0.5 + rng.random(n)
        ys = (rng.random(n) - phase * 0.45 * sp) % 1.0
        for x, y, s_ in zip(xs, ys, rng.random(n)):
            X, Y = x * W + math.sin(y * 20 + s_ * 6) * 2 * c.k, y * H
            r = (0.3 + 0.55 * s_) * c.k
            d.line([(X, Y), (X - 0.6 * c.k, Y + 3.5 * r)], fill=(255, 120, 30, 120), width=max(1, int(r)))
            d.ellipse([X - r * 2.6, Y - r * 2.6, X + r * 2.6, Y + r * 2.6], fill=(255, 110, 20, 45))
            d.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 225, 140, 255))
        c.im.alpha_composite(ov.filter(ImageFilter.GaussianBlur(0.25 * c.k)))
    return f


# ------------------------------------------------------------------ top-left emblems for the upper tiers (richer per tier)
def _star(d, x, y, r1, r2, k, fill, outline=None, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        a = rot + i * math.pi / n
        rr = r1 if i % 2 == 0 else r2
        pts.append(((x + math.cos(a) * rr) * k, (y + math.sin(a) * rr) * k))
    d.polygon(pts, fill=fill, outline=outline)


def emblem_renown(c, x=13.0, y=15.0):
    """Silver star medal inside a small laurel, on a blue-and-white ribbon."""
    medal_ribbon(c, x, y, r=5.4, w=7.6, stripes=((30, 60, 140), (235, 240, 250), (30, 60, 140), (235, 240, 250), (30, 60, 140)),
                 metal=((205, 210, 222), (255, 255, 255), (90, 96, 110)))
    laurel_wreath(c, x, y - 0.4, 6.4, 6.0, (220, 226, 236), (30, 60, 140), berries=False)


def emblem_glory(c, x=13.0, y=15.0):
    """Pearl sunburst with prismatic rays, on a violet ribbon."""
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    for i in range(16):
        a = i / 16 * 2 * math.pi
        hue = C.rainbow(np.array([i / 16]))[0]
        col = tuple(int(v * 255) for v in (0.5 + 0.5 * hue)) + (255,)
        r = 8.0 if i % 2 == 0 else 6.4
        d.polygon([(x * k, y * k), ((x + math.cos(a - 0.12) * 3) * k, (y + math.sin(a - 0.12) * 3) * k),
                   ((x + math.cos(a) * r) * k, (y + math.sin(a) * r) * k), ((x + math.cos(a + 0.12) * 3) * k, (y + math.sin(a + 0.12) * 3) * k)],
                  fill=col)
    c.im.alpha_composite(ov)
    medal_ribbon(c, x, y, r=5.0, w=7.6, stripes=((110, 40, 150), (240, 220, 250), (110, 40, 150), (240, 220, 250), (110, 40, 150)),
                 metal=((236, 226, 240), (255, 255, 255), (130, 110, 150)))


def emblem_immortal(c, x=13.0, y=16.0):
    """Gold medal with a ruby, a crown on top and a gold laurel, on a crimson-and-gold ribbon."""
    laurel_wreath(c, x, y - 0.2, 7.2, 6.8, (250, 205, 90), (170, 24, 34), berries=True)
    medal_ribbon(c, x, y, r=5.4, w=8.4, stripes=((150, 20, 30), (250, 210, 100), (150, 20, 30), (250, 210, 100), (150, 20, 30)),
                 metal=((240, 190, 80), (255, 245, 200), (120, 80, 20)))
    ov = layer(c)
    d = ImageDraw.Draw(ov)
    k = c.k
    cy = y - 6.6
    crown = [(x - 4.2, cy + 2.2), (x - 4.2, cy - 1.0), (x - 2.4, cy + 0.6), (x, cy - 2.2), (x + 2.4, cy + 0.6), (x + 4.2, cy - 1.0), (x + 4.2, cy + 2.2)]
    d.polygon([(px * k, py * k) for px, py in crown], fill=(250, 205, 90, 255), outline=(120, 80, 20, 255))
    for px in (x - 4.2, x, x + 4.2):
        d.ellipse([(px - 0.6) * k, (cy - 2.6 if px == x else cy - 1.6) * k, (px + 0.6) * k, (cy - 1.4 if px == x else cy - 0.4) * k], fill=(255, 245, 210, 255))
    r = 1.3
    d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], fill=(200, 20, 40, 255), outline=(255, 220, 150, 255))
    c.im.alpha_composite(ov)


EMBLEM = {"renown": emblem_renown, "glory": emblem_glory, "immortal": emblem_immortal}
