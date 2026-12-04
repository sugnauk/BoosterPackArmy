#!/usr/bin/env python3
"""The app icon, from the logo's look: a square of the dark iron booster wrapper (crimped gunmetal top, the
ember-lit torn bottom edge) with "ARMY" in the logo's banded ember lettering, "BOOSTER" / "PACK" above it.

Usage: python3 tools/gen_app_icon.py   (then `godot --headless --import`)
Draws on a 64x64 art grid (full bleed, so a phone's round or squircle mask keeps the wrapper) and writes:
  icon.svg                          the project icon (window, favicon, boot): the art grid as run-length rects
  assets/pwa/icon_144.png, _180, _512   the web app (home-screen) icons
Shares its drawing helpers and fonts with tools/gen_logo.py.
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_logo import F, H, INK, text_mask, dilate, fill_grad, solid, outlined  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 64  # the art grid


def art() -> Image.Image:
    img = Image.new("RGBA", (N, N), (0, 0, 0, 255))
    rng = random.Random(7)
    top, bot = 7, 56
    # the torn bottom edge
    tear = []
    y = bot
    for x in range(N):
        y = max(bot - 3, min(bot + 2, y + rng.choice((-1, 0, 0, 1))))
        tear.append((x, y))
    # the foil body: diagonal sheen bands, heat rising from the tear
    bands = [H(c) for c in ("161414", "1c1a19", "242120", "2c2826", "242120", "1c1a19", "161414", "121010")]
    ember = H("ff6a1a")
    px = img.load()
    for yy in range(N):
        for x in range(N):
            c = bands[int(((x * 0.55 + yy) / 9.0) % len(bands))]
            d = tear[x][1] - yy
            if d < 10:
                t = max(0.0, 1 - max(0, d) / 10) ** 2 * 0.6
                c = tuple(int(c[i] + (ember[i] - c[i]) * t) for i in range(3)) + (255,)
            px[x, yy] = c
    # below the tear: the burnt dark inside of the wrapper
    for (x, yy) in tear:
        for y2 in range(yy + 2, N):
            px[x, y2] = H("0c0909")
    # a few battle scratches
    d = ImageDraw.Draw(img)
    r3 = random.Random(3)
    for _ in range(7):
        x, yy = r3.randint(4, N - 6), r3.randint(top + 3, bot - 6)
        ln = r3.randint(2, 5)
        ang = r3.choice((-0.5, 0.3, 0.6, 2.6))
        d.line([(x, yy), (x + ln * math.cos(ang), yy + ln * math.sin(ang))], fill=(120, 110, 100, 110))
    # the crimped top: ribbed gunmetal with zigzag teeth on top
    for x in range(N):
        for yy in range(0, top):
            px[x, yy] = H("2a2624") if x % 2 == 0 else H("4a4440")
        tooth = (x % 4) in (1, 2)
        px[x, 0] = H("121010") if not tooth else px[x, 0]
    for x in range(N):
        px[x, top] = H(INK)
    # the ember-lit tear: pale top, hot core, burnt underside
    for (x, yy) in tear:
        if 0 <= yy - 1 < N:
            px[x, yy - 1] = H("ffd080")
        for y2 in (yy, yy + 1):
            if 0 <= y2 < N:
                px[x, y2] = H("ff7a2a")
        if yy + 2 < N:
            px[x, yy + 2] = H("8a2a08")
    # the words: "BOOSTER" over "PACK" (one line won't fit 64 px crisply), then "ARMY" big
    y = top + 2
    for word in ("BOOSTER", "PACK"):
        m = text_mask(word, F("silkscreen-latin-700-normal.woff2", 8), 0)
        sm = outlined(m, solid(m, H("c8beb4")), H(INK), 1)
        img.alpha_composite(sm, ((N - sm.width) // 2, y))
        y += sm.height - 1
    size = 30
    big = text_mask("ARMY", F("jersey-25-latin-400-normal.woff2", size))
    while (big.width > N - 6 or big.height > bot - y - 4) and size > 10:
        size -= 1
        big = text_mask("ARMY", F("jersey-25-latin-400-normal.woff2", size))
    bf = fill_grad(big, [H(c) for c in ("fff0c8", "ffc070", "ff8a2a", "d0501a", "7a2208")])
    bi = outlined(big, bf, H(INK), 1, shadow=H(INK), sh_off=(0, 2))
    img.alpha_composite(bi, ((N - bi.width) // 2, y + 1))
    return img


def write_svg(img: Image.Image, path: str) -> None:
    """The art grid as crisp run-length rects (one per run of same-coloured pixels in a row)."""
    px = img.load()
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 %d %d" '
           'shape-rendering="crispEdges">' % (N, N)]
    for y in range(N):
        x = 0
        while x < N:
            c = px[x, y]
            x2 = x
            while x2 + 1 < N and px[x2 + 1, y] == c:
                x2 += 1
            out.append('<rect x="%d" y="%d" width="%d" height="1" fill="#%02x%02x%02x"/>' % (x, y, x2 - x + 1, c[0], c[1], c[2]))
            x = x2 + 1
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("".join(out))


def main() -> None:
    img = art()
    write_svg(img, os.path.join(ROOT, "icon.svg"))
    big = img.resize((N * 8, N * 8), Image.NEAREST)  # 512: an exact 8x
    os.makedirs(os.path.join(ROOT, "assets", "pwa"), exist_ok=True)
    for s in (144, 180, 512):
        out = big if s == 512 else big.resize((s, s), Image.LANCZOS)
        p = os.path.join(ROOT, "assets", "pwa", "icon_%d.png" % s)
        out.convert("RGB").save(p, optimize=True)
        print(os.path.relpath(p, ROOT), out.size)
    print("icon.svg", os.path.getsize(os.path.join(ROOT, "icon.svg")), "bytes")


if __name__ == "__main__":
    main()
