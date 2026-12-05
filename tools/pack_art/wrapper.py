"""The booster pack wrapper (Ember Poster): a rendered battle scene full-bleed under a crinkled foil wrapper, an
embossed foil border, crimped seals with a real sheen and a perforated tear line, a struck coin badge, a bevelled
gold-leaf title, debossed small print. Bosses get a scorched wrapper, the Legend and Mythic a prism-gold finish.

The game stacks four layers, all on the same OW x OH frame:
  back   the scene and the wrapper (everything but the hero and the words)
  pop    the hero, cut out with its rim baked in (cropped, with its rect), and its soft glow and shadow as a small
         _glow layer under it; the game lifts it over the title
         area, tilts it with the pack, and enlarges it on small tiles so the pack reads as one big hero
  front  the kicker, and on the fixed packs the gold-leaf title and sub line (cropped, with its rect); army and boss
         packs get their title drawn by the game instead, in the same spots
  foil   an L mask: where the foil sweep shows (border, seals, coin, title; the sky on the Legend and Mythic)
plus one shared normal map of the crinkle, border and seals for the sweep's glints."""
import math

import numpy as np
from PIL import Image, ImageFilter

import emblems as E
from packlib import (CH, CW, OH, OW, SEAL, SS, blur, crimp_ribs, fit_text, font, grid, hexc, holo, mask_img, mix,
                     mirror_seal, noise, over, pouch_mask, radial, ramp, seal_zones, stamp_text, streaks, text_mask)

X, Y = grid()
MASK = pouch_mask()
TOP, BOT = seal_zones(X, Y)
LIGHT = np.array([-0.45, -0.65, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
GOLD_STOPS = [hexc("4a2a06"), hexc("9a6a1c"), hexc("e0b04a"), hexc("fff0b0"), hexc("ffffff")]
LEGEND_STOPS = [hexc("3a1a04"), hexc("b07818"), hexc("ffd860"), hexc("fffae0"), hexc("ffffff")]
IRON_STOPS = [hexc("0c0d10"), hexc("2a2c32"), hexc("5a5e66"), hexc("b8bec8"), hexc("ffffff")]
BOSS_RED = hexc("c02a1a")
CRINKLE_SEED = 17

# where the words sit (design units on the 240 x 384 pack); the game reads these from packs.json
KICK_Y, TITLE_Y, SUB_Y = 282, 311, 338
TITLE_PX, TITLE_W = 48, 214
STRIP = 22.2   # the tear line: the strip above it comes off when the pack is opened


def normals(h, k=1.0):
    gy, gx = np.gradient(h)
    n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def lit(n, spec_pow=24):
    d = np.clip((n * LIGHT).sum(-1), 0, 1)
    hv = LIGHT + np.array([0, 0, 1.0])
    hv = hv / np.linalg.norm(hv)
    s = np.clip((n * hv).sum(-1), 0, 1) ** spec_pow
    return d, s


def crinkle(seed):
    """The wrapper's crinkle: soft creases (ridged noise plus a few long folds), as a height field."""
    n1 = noise(seed, scale=6, octaves=4)
    ridged = 1 - np.abs(n1 - 0.5) * 2
    rng = np.random.default_rng(seed)
    folds = np.zeros((CH, CW), np.float32)
    for _ in range(4):
        a = rng.uniform(0, math.pi)
        c = rng.uniform(-0.2, 1.2)
        u = X * math.cos(a) + Y * math.sin(a) * (CH / CW)
        folds += np.exp(-((u - c) / rng.uniform(0.02, 0.05)) ** 2) * rng.uniform(0.3, 1.0)
    return ridged ** 3 * 0.5 + blur(folds, 3) * 0.35


def _blend(canvas, rgb, a, x0, y0):
    """rgb (a colour or an array) over the canvas through mask a placed at x0, y0 (canvas may be transparent)."""
    h, w = a.shape
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(CW, x0 + w), min(CH, y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    sa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0][..., None]
    c = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] if np.ndim(rgb) == 3 else rgb
    reg = canvas[Y0:Y1, X0:X1]
    da = reg[..., 3:4]
    oa = sa + da * (1 - sa)
    reg[..., :3] = (c * sa + reg[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    reg[..., 3:4] = oa


def _blend_mask(m, a, x0, y0):
    h, w = a.shape
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(CW, x0 + w), min(CH, y0 + h)
    if X1 > X0 and Y1 > Y0:
        m[Y0:Y1, X0:X1] = np.maximum(m[Y0:Y1, X0:X1], a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0])


def bevel_text(canvas, s, kind, px, max_w, cx, cy, stops=GOLD_STOPS, track=0, stroke=hexc("120a04"), sw=2.2,
               holo_mask=None):
    """Gold leaf: the text as a bevelled relief (height from a blurred mask), lit with a specular, mapped through a
    metal ramp, a dark outline and a soft drop shadow."""
    m = fit_text(s, kind, int(px * SS), int(max_w), track=int(track * SS))
    pad = int(10 * SS)
    big = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad), 0)
    big.paste(m, (pad, pad))
    a = np.asarray(big, np.float32) / 255
    hgt = np.asarray(big.filter(ImageFilter.GaussianBlur(1.6 * SS)), np.float32) / 255
    hgt = np.minimum(hgt, a)
    d, sp = lit(normals(hgt * 6.0), 30)
    v = np.linspace(0, 1, a.shape[0])[:, None]
    rgb = ramp(np.clip(0.22 + 0.42 * d + 0.12 * (1 - v) + 0.7 * sp, 0, 0.92), stops)
    rng = np.random.default_rng(len(s))
    leaf = np.asarray(Image.fromarray((rng.random((a.shape[0] // 6 + 1, a.shape[1] // 6 + 1)) * 255).astype(np.uint8))
                      .resize((a.shape[1], a.shape[0]), Image.NEAREST).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255
    rgb = rgb * (0.93 + 0.1 * leaf[..., None])
    x0, y0 = int(cx - big.width / 2), int(cy - big.height / 2)
    sh = np.asarray(big.filter(ImageFilter.GaussianBlur(4 * SS)), np.float32) / 255
    _blend(canvas, np.zeros(3), sh * 0.85, x0, y0 + int(3 * SS))
    st = np.asarray(big.filter(ImageFilter.MaxFilter(int(2 * sw * SS) | 1)), np.float32) / 255
    _blend(canvas, stroke, st, x0, y0)
    _blend(canvas, rgb, a, x0, y0)
    if holo_mask is not None:
        _blend_mask(holo_mask, a, x0, y0)


def coin(canvas, cx, cy, r, label, holo_mask, boss=False):
    """An embossed gold coin with a bevelled rim and the age numeral (a skull, a star, an icon) struck into it."""
    d = np.sqrt((X * CW - cx) ** 2 + (Y * CH - cy) ** 2) / r
    disc = np.clip((1 - d) * r / 1.5, 0, 1)
    hgt = np.clip(1 - d, 0, 1) ** 0.4 * 0.6 + np.clip((d - 0.78) * 8, 0, 1) * np.clip((1 - d) * 8, 0, 1) * 0.6
    dd, sp = lit(normals(hgt * r * 0.25), 26)
    stops = GOLD_STOPS if not boss else [hexc("1a0204"), hexc("6a0a0c"), hexc("c02a1a"), hexc("ffb080"), hexc("ffffff")]
    rgb = ramp(np.clip(0.3 + 0.55 * dd + 0.8 * sp, 0, 1), stops)
    sh = blur(disc, 3 * SS)
    canvas[..., :3] *= (1 - np.roll(sh, int(2 * SS), 0) * 0.6)[..., None]
    canvas[..., :3] = mix(canvas[..., :3], rgb, disc[..., None])
    holo_mask[:] = np.maximum(holo_mask, disc * 0.8)
    if label == "skull":
        canvas[:] = over(canvas, E.skull(cx, cy - r * 0.08, r * 0.5, hexc("f8ecd8"), hexc("2a0406")))
    elif label in ("star", "sword", "banner", "gem"):
        canvas[:] = over(canvas, E.icon(label, cx, cy, r * 0.55, hexc("4a2a06")))
    else:
        m = fit_text(label, "title", int(r * 1.1), int(r * 1.3))
        stamp_text(canvas, m, cx, cy + r * 0.06 + SS, hexc("fff0c0"))
        stamp_text(canvas, m, cx, cy + r * 0.06, hexc("4a2a06"))


def seal_height():
    ribs = crimp_ribs(X, period=4 * SS)
    zone = np.maximum(TOP, BOT)
    band = np.exp(-((Y * CH - (CH - 1 - SEAL + 4 * SS)) / (2.5 * SS)) ** 2)
    return mirror_seal((ribs * 0.9 + band * 1.4) * zone), zone


def seals(canvas, holo_mask, kind):
    """Crimped seals: deep ribs and a pressed band, lit through their normals; iron for most, gold for the Legend,
    ember-red for a boss; the perforated tear line and its notches across the top."""
    h, zone = seal_height()
    d, sp = lit(normals(h * 3.2), 18)
    stops = {"legend": GOLD_STOPS, "boss": [hexc("080204"), hexc("2a0a08"), hexc("6a1a10"), hexc("ff8a50"), hexc("fff0d0")]}.get(kind, IRON_STOPS)
    tone = np.clip(0.18 + 0.55 * d + 0.9 * sp + 0.25 * streaks(X, Y, seed=11, n=3, width=0.05), 0, 1)
    canvas[..., :3] = mix(canvas[..., :3], ramp(tone, stops), zone[..., None])
    holo_mask[:] = np.maximum(holo_mask, zone * (0.9 if kind in ("legend", "mythic") else 0.55))
    # the bottom seal's perforated line and side notches (evenly spaced about the centre, left-right symmetric)
    cx, yy = (CW - 1) / 2, CH - 1 - SEAL + 7.8 * SS
    xs = [cx + k * 6 * SS for k in range(-60, 61) if 10 * SS <= cx + k * 6 * SS <= CW - 1 - 10 * SS]
    perf = mask_img(lambda dr: [dr.ellipse([x - 1.2 * SS, yy - 1.2 * SS, x + 1.2 * SS, yy + 1.2 * SS], fill=255) for x in xs])
    perf = np.maximum(perf, perf[:, ::-1])
    canvas[..., :3] = mix(canvas[..., :3], np.zeros(3), perf[..., None] * 0.85)
    yc = CH - 1 - SEAL + 8 * SS
    notch = mask_img(lambda dr: [dr.polygon([(x0, yc - 4 * SS), (x0 + sg * 7 * SS, yc), (x0, yc + 4 * SS)], fill=255)
                                 for x0, sg in ((-0.5, 1), (CW - 0.5, -1))])
    notch = np.clip((blur(notch, 1.0 * SS) - 0.5) / 0.2 + 0.5, 0, 1)  # (rounded, like the pouch's edge)
    notch = np.maximum(notch, notch[:, ::-1])
    canvas[..., 3] *= (1 - notch)
    # the top seal: the bottom one's exact mirror (height, teeth, ribs, dots, notches, light); its words go on after
    n = int(TOP[:, 0].sum())
    canvas[:] = mirror_seal(canvas, n)
    holo_mask[:] = mirror_seal(holo_mask, n)


def border_height():
    inset, wdt = 5 * SS, 4.5 * SS
    dx = np.minimum(X * CW, CW - X * CW)
    ring = blur(((dx > inset) & (dx < inset + wdt)).astype(np.float32) * (1 - np.maximum(TOP, BOT)), 0.8)
    guil = 0.5 + 0.5 * np.sin((X * CW + Y * CH) / (0.9 * SS))
    return ring * (1.0 - 0.1 * guil), ring


def border(canvas, holo_mask, col, kind):
    """An embossed foil border inside the pouch's edge, with a debossed guilloche (fine diagonal lines)."""
    h, ring = border_height()
    d, sp = lit(normals(blur(h, 1.0) * 4.0), 22)
    stops = GOLD_STOPS if kind in ("legend", "boss") else [col * 0.15, col * 0.5, col, mix(col, np.ones(3), 0.6), np.ones(3)]
    canvas[..., :3] = mix(canvas[..., :3], ramp(np.clip(0.25 + 0.6 * d + 0.9 * sp, 0, 1), stops), ring[..., None])
    holo_mask[:] = np.maximum(holo_mask, ring)


def scorch(canvas, seed):
    """A scorched wrapper: charred, burnt-through edges with a glowing ember rim, soot blooms on the body."""
    n = noise(seed, scale=10, octaves=4)
    dx = np.minimum(np.minimum(X, 1 - X) * CW / (40 * SS), np.minimum(Y, 1 - Y) * CH / (60 * SS))
    burn = np.clip(1.0 - dx - n * 0.9 + 0.25, 0, 1)
    char = np.clip((burn - 0.35) * 4, 0, 1)
    hole = np.clip((burn - 0.72) * 10, 0, 1)
    rim = np.clip(1 - np.abs(burn - 0.7) * 14, 0, 1)
    canvas[..., :3] *= (1 - char * 0.82)[..., None]
    canvas[..., :3] = mix(canvas[..., :3], hexc("ff6a1a"), (rim * 0.9)[..., None])
    canvas[..., :3] += (blur(rim, 3 * SS) * 0.5)[..., None] * hexc("ff3a0a")
    canvas[..., 3] *= (1 - hole)
    soot = np.clip((noise(seed + 9, scale=4, octaves=3) - 0.6) * 3, 0, 1) * 0.35
    canvas[..., :3] *= (1 - soot)[..., None]


def small_print(canvas, lines, y, col):
    for i, s in enumerate(lines):
        m = text_mask(s, font("body5", int(6.5 * SS)), track=int(0.9 * SS))
        stamp_text(canvas, m, CW / 2, y + i * 8 * SS + SS * 0.8, col * 0.9)
        stamp_text(canvas, m, CW / 2, y + i * 8 * SS, hexc("0a0806"))


def sparkles(canvas, holo_mask, seed, n=18, col=hexc("fff6d0")):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        cx, cy = rng.uniform(16 * SS, CW - 16 * SS), rng.uniform(SEAL + 10 * SS, CH * 0.62)
        r = rng.uniform(4, 11) * SS
        dx, dy = np.abs(X * CW - cx), np.abs(Y * CH - cy)
        star = np.exp(-(dx / (0.7 * SS)) ** 2 - (dy / r) ** 2) + np.exp(-(dy / (0.7 * SS)) ** 2 - (dx / r) ** 2)
        star = np.clip(star + np.exp(-((dx ** 2 + dy ** 2) / (2.2 * SS) ** 2)) * 0.8, 0, 1)
        canvas[..., :3] = mix(canvas[..., :3], col, star[..., None])
        holo_mask[:] = np.maximum(holo_mask, star)


def grade(rgb):
    """The poster grade: an S-curve around mid grey and a touch more saturation."""
    v = np.clip((rgb - 0.5) * 1.18 + 0.5, 0, 1)
    v = v * v * (3 - 2 * v) * 0.35 + v * 0.65
    g = v.mean(-1, keepdims=True)
    return np.clip(g + (v - g) * 1.15, 0, 1)


def foot():
    """The deep foot the title sits on (0..1 by canvas row)."""
    return np.clip((Y * CH - 236 * SS) / (80 * SS), 0, 1) ** 1.2


def load(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode).resize((CW, CH), Image.LANCZOS), np.float32) / 255


def hero_pop(cut, P):
    """The hero from a cut-out render (same frame as the scene): graded like the scene, a warm rim; a boss gets a crisp
    dark outline, a hard gold rim from behind and red fire-light from below. Darkened into the foot like the scene
    behind it. Returns (hero, soft): two RGBA canvases, the hero with crisp edges, and its soft surround (a backlight
    glow in the pack's colour, and the contact shadow under an army's troops), which ships much smaller."""
    main, deep, acc = P["col"]
    boss = P["kind"] == "boss"
    hc = load(cut, "RGBA")
    a0 = hc[..., 3]
    # the troops (solid, with their anti-aliased edge) apart from their soft shadow on the ground
    core = Image.fromarray(((a0 > 0.9) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(int(2 * SS) | 1))
    ha = a0 * (np.asarray(core, np.float32) / 255)
    shadow = a0 - ha
    out = np.zeros((CH, CW, 4), np.float32)
    rgb = grade(hc[..., :3])
    rgb = np.clip((rgb - 0.5) * 1.1 + 0.52, 0, 1)
    glow = np.clip(blur(ha, 14 * SS) * 1.4, 0, 1) * (1 - ha)
    soft = np.zeros((CH, CW, 4), np.float32)
    soft[..., :3] = hexc("ff3a10") if boss else acc
    soft[..., 3] = glow * (0.5 if boss else 0.42)
    soft = over(soft, np.concatenate([np.zeros((CH, CW, 3), np.float32), (shadow * 0.85)[..., None]], -1))
    if boss:
        # fire from below: the lower body warms toward ember red
        ys = np.where(ha.max(1) > 0.05)[0]
        if len(ys):
            t = np.clip((Y * CH - ys[0]) / max(1, ys[-1] - ys[0]), 0, 1)
            rgb = mix(rgb, rgb * hexc("ff6a30") * 1.25, (t ** 1.6 * 0.3)[..., None])
        # the crisp outline: the silhouette grown 1.6 units, near black
        al = Image.fromarray((ha * 255).astype(np.uint8))
        ol = np.asarray(al.filter(ImageFilter.MaxFilter(int(3.2 * SS) | 1)), np.float32) / 255
        out = over(out, np.concatenate([np.broadcast_to(hexc("0a0204"), (CH, CW, 3)), ol[..., None]], -1).astype(np.float32))
    out = over(out, np.concatenate([np.clip(rgb, 0, 1), ha[..., None]], -1))
    # rims: light from behind catches the edges facing away from the camera (top and both sides)
    sh = np.roll(np.roll(ha, int(2 * SS), 0), int(2 * SS), 1)
    edge = blur(np.clip(ha - sh, 0, 1), 0.8)
    if boss:  # a broader, hotter rim
        sh = np.roll(np.roll(ha, int(3 * SS), 0), int(2.5 * SS), 1)
        edge = blur(np.clip(ha - sh, 0, 1), 1.0)
    rim_col, k = (hexc("fff0c0"), 1.3) if boss else (hexc("ffe0b0"), 0.55)
    out[..., :3] = np.clip(out[..., :3] + (edge * k)[..., None] * rim_col, 0, 1)
    if boss:
        sh2 = np.roll(np.roll(ha, int(2 * SS), 0), -int(2 * SS), 1)
        e2 = blur(np.clip(ha - sh2, 0, 1), 0.8)
        out[..., :3] = np.clip(out[..., :3] + (e2 * 0.7)[..., None] * hexc("ffb070"), 0, 1)
    f = foot()
    out[..., :3] = mix(out[..., :3], deep * 0.25, (f * 0.86)[..., None])
    # never over the top seal: the strip tears off there
    clip = np.clip((Y * CH - (SEAL + 6 * SS)) / (8 * SS), 0, 1)
    out[..., 3] *= clip
    soft[..., 3] *= clip * (1 - out[..., 3])
    return out, soft


def crop(canvas, shrink=1):
    """Cut a layer back to the shipped frame and crop it to its ink: (image, [x, y, w, h] in shipped px). shrink: ship
    the image that many times smaller (a soft layer; the game stretches it back over its rect)."""
    im = Image.fromarray((np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").resize((OW, OH), Image.LANCZOS)
    bb = im.getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox()
    if not bb:
        return None, None
    bb = (max(0, bb[0] - 1), max(0, bb[1] - 1), min(OW, bb[2] + 1), min(OH, bb[3] + 1))
    out = im.crop(bb)
    if shrink > 1:
        out = out.resize((max(1, out.width // shrink), max(1, out.height // shrink)), Image.LANCZOS)
    return out, [bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]]


def front(P):
    """The words over the hero: the kicker always; the gold-leaf title and the sub line on the fixed packs."""
    main, deep, acc = P["col"]
    kind = P["kind"]
    boss = kind == "boss"
    c = np.zeros((CH, CW, 4), np.float32)
    holo_mask = np.zeros((CH, CW), np.float32)
    kick = {"era": "AGE BOOSTER", "shop": "BOOSTER", "legend": "LEGEND BOOSTER", "army": "ARMY PACK", "boss": "BOSS PACK"}[kind]
    m = fit_text(kick, "body", 10 * SS, int(CW - 40 * SS), track=int(2.4 * SS))
    stamp_text(c, m, CW / 2, KICK_Y * SS, acc if not boss else hexc("ff8a5a"), stroke=hexc("05070a"), sw=int(1.2 * SS))
    if P.get("title"):
        bevel_text(c, P["title"], "title", TITLE_PX, TITLE_W * SS, CW / 2, TITLE_Y * SS,
                   LEGEND_STOPS if kind == "legend" else GOLD_STOPS, holo_mask=holo_mask)
        m = fit_text(P["sub"], "body", 9 * SS, int(CW - 40 * SS), track=int(0.8 * SS))
        stamp_text(c, m, CW / 2, SUB_Y * SS, hexc("e6d6b0"), stroke=hexc("05070a"), sw=int(1 * SS))
    return c, holo_mask


def back(P):
    """The wrapper over the scene. P: id, kind (era / shop / legend / army / boss), col (main, deep, accent),
    scene (post-processed render), num (coin), code (small print set code), age (small print)."""
    main, deep, acc = P["col"]
    kind = P["kind"]
    boss = kind == "boss"
    c = np.zeros((CH, CW, 4), np.float32)
    c[..., 3] = 1
    c[..., :3] = grade(load(P["scene"]))
    holo_mask = np.zeros((CH, CW), np.float32)
    lum = c[..., :3].mean(-1, keepdims=True)
    c[..., :3] = mix(c[..., :3], c[..., :3] * 0.6 + main * 0.4 * lum * 1.6, 0.0 if boss else 0.25)
    top = np.clip(1 - (Y * CH - SEAL) / (50 * SS), 0, 1)
    c[..., :3] *= (1 - top * 0.45)[..., None]
    c[..., :3] = mix(c[..., :3], deep * 0.25, (foot() * 0.86)[..., None])
    if kind == "legend":
        burst = (0.5 + 0.5 * np.cos(np.arctan2((Y - 0.42) * CH, (X - 0.5) * CW) * 14)) ** 6 * radial(X, Y, 0.5, 0.42, 0.8)
        c[..., :3] = np.clip(c[..., :3] + burst[..., None] * hexc("ffd880") * 0.18, 0, 1)
    cr = crinkle(CRINKLE_SEED)
    dcr, scr = lit(normals(blur(cr, 1.2) * 5), 40)
    c[..., :3] = np.clip(c[..., :3] * (0.93 + 0.12 * dcr)[..., None] + (scr * 0.1)[..., None], 0, 1)
    if kind == "legend" or P.get("prism"):
        sky = np.clip(1 - (Y * CH - SEAL) / (150 * SS), 0, 1)
        c[..., :3] = mix(c[..., :3], holo(X, Y, freq=2.4), (sky * 0.22)[..., None])
        holo_mask[:] = np.maximum(holo_mask, sky * 0.6)
        sparkles(c, holo_mask, 5, 22)
    border(c, holo_mask, BOSS_RED if boss else main, kind)
    seals(c, holo_mask, kind if not P.get("prism") else "mythic")
    coin(c, 32 * SS, 58 * SS, 16 * SS, "skull" if boss else P.get("num", "star"), holo_mask, boss=boss)
    m = text_mask("BOOSTER PACK ARMY", font("body", int(8 * SS)), track=int(1.6 * SS))
    stamp_text(c, m, CW / 2, 15 * SS + SS, hexc("000000"))
    stamp_text(c, m, CW / 2, 15 * SS, hexc("f0e6cc") if kind != "legend" else hexc("3a2406"))
    # one line, where the top seal's title sits (mirrored), clear of the bottom perforation
    small_print(c, ["SET %s · 5 CARDS · %s" % (P["code"], P.get("age", "ANY AGE"))],
                CH - 15 * SS, col=hexc("ffe8c0") if kind != "legend" else hexc("fff8e0"))
    if boss:
        scorch(c, 31)
    c[..., 3] *= MASK
    a = c[..., 3]
    big = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    c = over(np.concatenate([np.zeros((CH, CW, 3), np.float32), big[..., None]], -1), c)
    img = Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").resize((OW, OH), Image.LANCZOS)
    return img, holo_mask * c[..., 3]


def foil_img(m):
    return Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), "L").resize((OW, OH), Image.LANCZOS)


def shared_normal():
    """One normal map for every pack's foil glints: the crinkle, the border's guilloche and the seals' ribs."""
    h = crinkle(CRINKLE_SEED) * 1.2 + border_height()[0] * 1.5 + seal_height()[0] * 2.5
    nm = normals(blur(h, 1.0) * 3)
    return Image.fromarray(((nm * 0.5 + 0.5) * 255).astype(np.uint8), "RGB").resize((OW, OH), Image.LANCZOS)
