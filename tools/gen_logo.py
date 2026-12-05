#!/usr/bin/env python3
"""The game's logo: "BOOSTER PACK ARMY" on a torn foil booster wrapper, as pixel art.

The game now ships the low-poly version, tools/gen_logo3d.py, built from this script's masks and helpers (run that
one, not this, to make assets/gen/ui/logo.png; this one still draws the pixel original there if run on its own).

Usage: python3 tools/gen_logo.py   (then `godot --headless --import`; tools/gen_web_shell.py inlines it in the loader)
Writes assets/gen/ui/logo.png: drawn on a 190x76 art grid and scaled up 3x nearest-neighbour (crisp at 1:1 on the
1280x720 title screen). The wrapper is dark iron: a near-black body with faint diagonal sheen bands and a few
scratches, a crimped gunmetal top, and a jagged torn bottom edge that glows like a cooling ember (heat rising into the
iron above it); "BOOSTER PACK" in Silkscreen Bold, "ARMY" in Jersey 25 with a banded ember fill (pale gold to deep
orange), a thick outline and a drop shadow. The fonts it draws with live in tools/fonts/ (SIL Open Font License, see the
OFL-*.txt files there); they are only used here, not shipped with the game.
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "assets", "gen", "ui", "logo.png")
S = 3  # art px -> screen px
INK = "050304"


def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def H(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def text_mask(txt, font, spacing=0):
    """A 1-bit mask of the text, tight-cropped."""
    w = int(font.getlength(txt)) + 8 + spacing * len(txt)
    asc, desc = font.getmetrics()
    m = Image.new("L", (w, asc + desc + 8), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    if spacing:
        x = 4
        for ch in txt:
            d.text((x, 4), ch, fill=255, font=font)
            x += font.getlength(ch) + spacing
    else:
        d.text((4, 4), txt, fill=255, font=font)
    return m.crop(m.getbbox())


def dilate(m, r=1):
    """Grow the mask by r px (padded first, so nothing wraps round the edges)."""
    pm = pad(m, r)
    out = pm.copy()
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            out = ImageChops.lighter(out, ImageChops.offset(pm, dx, dy))
    return out.crop((r, r, r + m.width, r + m.height))


def pad(m, p):
    o = Image.new("L", (m.width + 2 * p, m.height + 2 * p), 0)
    o.paste(m, (p, p))
    return o


def fill_grad(mask, stops):
    """A vertical gradient in hard pixel bands through `stops`."""
    w, h = mask.size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px, mp, n = img.load(), mask.load(), len(stops)
    for y in range(h):
        for x in range(w):
            if mp[x, y] > 127:
                px[x, y] = stops[min(n - 1, int(y / max(1, h - 1) * n))]
    return img


def solid(mask, c):
    img = Image.new("RGBA", mask.size, c)
    img.putalpha(mask.point(lambda v: 255 if v > 127 else 0))
    return img


def outlined(mask, fillimg, outline, r=1, shadow=None, sh_off=(0, 2)):
    """Fill + outline (+ drop shadow) in one padded RGBA image."""
    p = r + 1 + (max(sh_off) if shadow else 0)
    m = pad(mask, p)
    f = Image.new("RGBA", m.size, (0, 0, 0, 0))
    f.paste(fillimg, (p, p))
    o = dilate(m, r)
    img = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if shadow:
        img.alpha_composite(solid(ImageChops.offset(o, *sh_off), shadow))
    img.alpha_composite(solid(o, outline))
    img.alpha_composite(f)
    return img


def logo():
    W, Hh = 190, 76
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    rng = random.Random(4)
    top, bot = 10, 64
    # the foil body, with a jagged torn bottom edge
    body = Image.new("L", (W, Hh), 0)
    bd = ImageDraw.Draw(body)
    bd.rectangle([6, top, W - 7, bot], fill=255)
    tear = []
    y = bot
    for x in range(6, W - 6):
        y = max(bot - 5, min(bot + 3, y + rng.choice((-1, 0, 0, 1))))
        tear.append((x, y))
    for (x, yy) in tear:
        bd.line([(x, yy), (x, Hh)], fill=0)
    foil = Image.new("RGBA", (W, Hh))
    fp = foil.load()
    bands = [H(c) for c in ("161414", "1c1a19", "242120", "2c2826", "242120", "1c1a19", "161414", "121010")]
    ember = H("ff6a1a")
    for yy in range(Hh):
        for x in range(W):
            c = bands[int(((x * 0.55 + yy) / 22.0) % len(bands))]
            d = bot - yy  # heat rising from the torn edge
            if d < 14:
                t = max(0.0, 1 - d / 14) ** 2 * 0.55
                c = tuple(int(c[i] + (ember[i] - c[i]) * t) for i in range(3)) + (255,)
            fp[x, yy] = c
    # battle scratches
    sc = ImageDraw.Draw(foil)
    r3 = random.Random(11)
    for _ in range(25):
        x, yy = r3.randint(8, W - 10), r3.randint(top + 2, bot - 4)
        ln = r3.randint(3, 9)
        ang = r3.choice((-0.5, -0.35, 0.3, 0.6, 2.6))
        sc.line([(x, yy), (x + ln * math.cos(ang), yy + ln * math.sin(ang))], fill=(120, 110, 100, 110))
    foil.putalpha(body)
    # the crimped top: zigzag teeth, gunmetal with a ribbed stripe
    crimp = Image.new("L", (W, Hh), 0)
    cd = ImageDraw.Draw(crimp)
    cd.rectangle([6, top - 6, W - 7, top + 3], fill=255)
    for x in range(6, W - 6, 4):
        cd.polygon([(x, top - 6), (x + 2, top - 8), (x + 4, top - 6)], fill=255)
    cr = solid(crimp, H("4a4440"))
    cp = cr.load()
    for x in range(6, W - 6):
        for yy in range(top - 8, top + 4):
            if cp[x, yy][3] and x % 2 == 0:
                cp[x, yy] = H("2a2624")
    # the ember-lit tear: a hot core line with a pale top and a dark burnt underside
    paper = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    pd = ImageDraw.Draw(paper)
    for (x, yy) in tear:
        pd.line([(x, yy - 2), (x, yy - 2)], fill=H("ffd080"))
        pd.line([(x, yy - 1), (x, yy + 1)], fill=H("ff7a2a"))
        pd.line([(x, yy + 2), (x, yy + 2)], fill=H("8a2a08"))
    img.alpha_composite(solid(dilate(ImageChops.lighter(body, crimp), 1), H(INK)))
    img.alpha_composite(foil)
    img.alpha_composite(cr)
    img.alpha_composite(paper)
    # the words
    small = text_mask("BOOSTER PACK", F("silkscreen-latin-700-normal.woff2", 8), 1)
    big = text_mask("ARMY", F("jersey-25-latin-400-normal.woff2", 50))
    sm = outlined(small, solid(small, H("c8beb4")), H(INK), 1)
    img.alpha_composite(sm, ((W - sm.width) // 2, 15))
    bf = fill_grad(big, [H(c) for c in ("fff0c8", "ffc070", "ff8a2a", "d0501a", "7a2208")])
    bi = outlined(big, bf, H(INK), 2, shadow=H(INK), sh_off=(0, 3))
    img.alpha_composite(bi, ((W - bi.width) // 2, 24))
    img = img.crop(img.getbbox())
    img = img.resize((img.width * S, img.height * S), Image.NEAREST)
    img.save(OUT)
    print(os.path.relpath(OUT, ROOT), img.size)


if __name__ == "__main__":
    logo()
