"""Layered ("shadow-box") cards: a troop's battle art split into cut-out sheets at different heights, like a hand-cut
layered trading card. The same art, only cut: the depth pass (<id>_z.png) slices it into nested cut-outs (everything
nearer than each cut), the hero cut-out (<id>_cut.png) is the top sheet, and a few pieces of the ground are cut loose as
flying debris. Every sheet has a thick black edge. scripts/deck/card3d/card3d.gd builds the stack (Card3D._shadowbox).

    python3 tools/gen_shadowbox.py <troop id> [bold|woven] ...

Styles:
  bold   Renown and above: an inset frame of stepped rings, the scene behind it, the hero and the debris bursting past
         the frame on every side; minimal text (the name and the POWER number float above it all).
  woven  Bronze and Valour: the whole card is the scene, the text (rules glass, stat pills) woven between the sheets;
         the fragments in front only touch the text's edges; a raised top-left label and a badge tile.

Writes assets/gen/shadowbox/<id>_<style>/: sheet_<n>.png (the card at 4 px per unit on a canvas with room round it for
the pop-out) and layout.json (each sheet's height, its holo flag, the standing slivers, the text heights)."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ART = os.path.join(ROOT, "assets", "gen", "battleart")
OUT = os.path.join(ROOT, "assets", "gen", "shadowbox")
FONT = os.path.join(HERE, "honours", "fonts", "BarlowSemiCondensed-ExtraBold.ttf")
GW, GH = 120.0, 168.0
P = 4  # px per card unit
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
"""
# the rules panel and the stats row of the honours face (tools/gen_honours.py LAYOUT / RAISED_BOX): woven fragments
# keep off their middle
TEXT_BOX = (5.5, 135.2, 109.0, 22.0)
STYLE = {
    "bold": {"margin": 30.0, "inset": 11.0, "edge": 3, "hero_k": 1.24},
    "woven": {"margin": 14.0, "inset": 3.5, "edge": 2, "hero_k": 1.06},
}


def rr_mask(size, box, r):
    m = Image.new("L", size, 0)
    x, y, w, h = box
    ImageDraw.Draw(m).rounded_rectangle([x, y, x + w, y + h], radius=r, fill=255)
    return np.asarray(m) > 127


def clean(m, min_px=160, smooth=1.6):
    """A cut-out's outline: smoothed (a paper cut, not pixels), specks dropped, pinholes filled."""
    f = ndimage.gaussian_filter(m.astype(np.float32), smooth) > 0.5
    f = ndimage.binary_fill_holes(f) if f.sum() < 4e5 else f
    lab, n = ndimage.label(f)
    if n:
        sizes = ndimage.sum(f, lab, range(1, n + 1))
        keep = np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s >= min_px])
        f = f & keep
    return f


def sheet(rgb, m, edge):
    """RGBA: the art inside the cut, a thick black edge round it, clear outside."""
    dil = ndimage.binary_dilation(m, iterations=edge) if edge > 0 else m
    out = np.zeros(m.shape + (4,), np.uint8)
    out[dil, 3] = 255
    out[m, :3] = rgb[m]
    # a soft dark rim just inside the cut sells the paper's thickness
    inner = m & ~ndimage.binary_erosion(m, iterations=2)
    out[inner, :3] = (rgb[inner] * 0.55).astype(np.uint8)
    out = Image.fromarray(out, "RGBA").filter(ImageFilter.SMOOTH)
    return out


def ring(size, outer, inner, r_out, r_in, base, holo):
    """A frame ring (between two rounded boxes), lit from the top left, in the rarity's colour (light if holo)."""
    W, H = size
    m = rr_mask(size, outer, r_out) & ~rr_mask(size, inner, r_in)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((yy / H) * 0.65 + (xx / W) * 0.35, 0, 1)
    base = np.array(base, np.float32)
    hi = base + (255 - base) * 0.55
    lo = base * 0.45
    col = hi * (1 - t[..., None]) + lo * t[..., None]
    if holo:
        col = col * 0.6 + 255 * 0.35
    out = np.zeros((H, W, 4), np.uint8)
    out[m, :3] = col[m].astype(np.uint8)
    out[m, 3] = 255
    dil = ndimage.binary_dilation(m, iterations=2) & ~m
    out[dil, 3] = 255  # the black edge
    return Image.fromarray(out, "RGBA")


def debris(rgb, near, rng, n, canvas, place):
    """Chunks of the ground cut loose: an irregular polygon of the art near the front, set flying round the frame."""
    W, H = canvas
    out = np.zeros((H, W, 4), np.uint8)
    ys, xs = np.nonzero(near)
    if len(ys) == 0:
        return Image.fromarray(out, "RGBA")
    for i in range(n):
        k = rng.integers(len(ys))
        cy, cx = ys[k], xs[k]
        r = rng.uniform(5.0, 11.0) * P
        pts = []
        nv = rng.integers(5, 8)
        for j in range(nv):
            a = 2 * math.pi * j / nv + rng.uniform(-0.3, 0.3)
            rr = r * rng.uniform(0.6, 1.0)
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        tx, ty = place(i, n)
        poly = Image.new("L", (W, H), 0)
        ImageDraw.Draw(poly).polygon([(tx + x, ty + y) for x, y in pts], fill=255)
        pm = np.asarray(poly) > 127
        yy, xx = np.nonzero(pm)
        sy = np.clip(cy + (yy - ty), 0, rgb.shape[0] - 1).astype(int)
        sx = np.clip(cx + (xx - tx), 0, rgb.shape[1] - 1).astype(int)
        out[yy, xx, :3] = rgb[sy, sx]
        out[yy, xx, 3] = 255
    m = out[..., 3] > 0
    dil = ndimage.binary_dilation(m, iterations=3) & ~m
    out[dil, 3] = 255
    out[dil, :3] = 0
    return Image.fromarray(out, "RGBA")


def build(rid, style):
    S = STYLE[style]
    M = S["margin"]
    W, H = int((GW + 2 * M) * P), int((GH + 2 * M) * P)
    o = int(M * P)
    card = (int(GW * P), int(GH * P))
    art = Image.open(os.path.join(ART, rid + ".png")).convert("RGB").resize(card, Image.LANCZOS)
    z = np.asarray(Image.open(os.path.join(ART, rid + "_z.png")).convert("L").resize(card, Image.BILINEAR), np.float32) / 255
    cut = np.asarray(Image.open(os.path.join(ART, rid + "_cut.png")).convert("RGBA").resize(card, Image.LANCZOS))[..., 3] > 110
    rgb = np.zeros((H, W, 3), np.uint8)
    rgb[o:o + card[1], o:o + card[0]] = np.asarray(art)
    zz = np.ones((H, W), np.float32)
    zz[o:o + card[1], o:o + card[0]] = z
    hero = np.zeros((H, W), bool)
    hero[o:o + card[1], o:o + card[0]] = cut
    ground = zz < 0.97
    q = np.percentile(zz[ground], [70, 45, 22]) if ground.any() else [0.7, 0.45, 0.22]
    ins = S["inset"]
    win = rr_mask((W, H), (o + ins * P, o + ins * P, (GW - 2 * ins) * P, (GH - 2 * ins) * P), 4 * P)
    cardm = rr_mask((W, H), (o, o, GW * P, GH * P), 7 * P)
    tb = TEXT_BOX
    text_in = rr_mask((W, H), (o + (tb[0] + 1.0) * P, o + (tb[1] + 1.5) * P, (tb[2] - 2.0) * P, (tb[3] - 3.0) * P), 2 * P)
    rng = np.random.default_rng(abs(hash(rid)) % 2 ** 31)
    sheets = []
    d = os.path.join(OUT, "%s_%s" % (rid, style))
    os.makedirs(d, exist_ok=True)

    def add(im, z_, holo=False, kind="scene"):
        n = len(sheets)
        p = os.path.join(d, "sheet_%d.png" % n)
        im.save(p, optimize=True)
        if not os.path.exists(p + ".import"):
            open(p + ".import", "w").write(IMPORT)
        sheets.append({"file": "sheet_%d.png" % n, "z": round(z_, 4), "holo": holo, "kind": kind})

    clipm = win if style == "bold" else cardm
    # the back: the whole scene
    add(sheet(rgb, clipm, 0), 0.008)
    # the frame: stepped rings (bold: three stepping down into the art; woven: two at the card's edge), in grey: Card3D
    # tints them in the rarity's colour (gold on Gold, rainbow holo on Glory)
    steps = [(0.0, 4.0, 0.1), (4.0, 7.5, 0.075), (7.5, ins, 0.05)] if style == "bold" else [(0.0, 2.0, 0.05), (2.0, ins, 0.035)]
    for a0, a1, fz in steps:
        add(ring((W, H), (o + a0 * P, o + a0 * P, (GW - 2 * a0) * P, (GH - 2 * a0) * P),
                 (o + a1 * P, o + a1 * P, (GW - 2 * a1) * P, (GH - 2 * a1) * P), max(2, 7 - a0) * P, max(2, 7 - a1) * P,
                 (200, 200, 205), False), fz, holo=True, kind="frame")
    # the nested cuts: each holds everything nearer than its depth
    zs = [0.03, 0.055, 0.08] if style == "bold" else [0.02, 0.04, 0.07]
    for i, t in enumerate(q):
        m = clean((zz <= t) & clipm & ~hero)
        if style == "woven" and i == 2:
            m = m & ~text_in  # the fragments in front only touch the text's edges
        if i == 2:
            # the nearest cut: its loose fragments at their own heights (two sheets, alternating)
            lab, n = ndimage.label(m)
            a = np.isin(lab, list(range(1, n + 1, 2)))
            b = m & ~a
            add(sheet(rgb, a, S["edge"]), zs[i], holo=style == "bold")
            add(sheet(rgb, b, S["edge"]), zs[i] + 0.022, holo=style == "bold")
        else:
            add(sheet(rgb, m, S["edge"]), zs[i])
    # the hero, bigger and bursting past the frame
    k = S["hero_k"]
    ys, xs = np.nonzero(hero)
    if len(ys):
        cy, cx = (ys.min() + ys.max()) / 2.0, (xs.min() + xs.max()) / 2.0
        hm = Image.fromarray((hero * 255).astype(np.uint8))
        hr = Image.fromarray(rgb)
        aff = (1 / k, 0, cx - cx / k, 0, 1 / k, cy - cy / k)
        hm2 = np.asarray(hm.transform((W, H), Image.AFFINE, aff, Image.BILINEAR)) > 127
        hr2 = np.asarray(hr.transform((W, H), Image.AFFINE, aff, Image.BILINEAR))
        hm2 = clean(hm2, 400, 1.2)
        if style == "woven":
            hm2 = hm2 & ~text_in
        add(sheet(hr2, hm2, S["edge"]), 0.15 if style == "bold" else 0.1, holo=True, kind="hero")
    # flying debris round the frame (bold)
    if style == "bold":
        def place(i, n):
            # round the window's border, some well outside the card
            a = 2 * math.pi * (i + rng.uniform(0, 0.6)) / n
            rx, ry = (GW / 2 + rng.uniform(-4, 14)) * P, (GH / 2 + rng.uniform(-4, 14)) * P
            return W / 2 + rx * math.cos(a), H / 2 + ry * math.sin(a)
        near = (zz <= q[2]) & clipm
        add(debris(rgb, near, rng, 5, (W, H), place), 0.19, holo=True, kind="debris")
        add(debris(rgb, near, rng, 4, (W, H), place), 0.24, holo=True, kind="debris")
    if style == "woven":
        # the raised top-left label (sticking up past the card's top edge; the floating name sits on it) and a badge tile
        # with the troop's class: grey, tinted in the rarity's colour by Card3D
        lab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lab)
        x0, y0, x1, y1 = o + 15.0 * P, o - 6.0 * P, o + 88.0 * P, o + 24.0 * P
        dr.rounded_rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], radius=7 * P, fill=(0, 0, 0, 255))
        dr.rounded_rectangle([x0, y0, x1, y1], radius=6 * P, fill=(215, 215, 220, 255))
        dr.rounded_rectangle([x0 + 2 * P, y0 + 2 * P, x1 - 2 * P, y1 - 2 * P], radius=4.5 * P, fill=(22, 22, 30, 255))
        add(lab, 0.11, holo=True, kind="label")
        U = json.load(open(os.path.join(ROOT, "data", "deck", "recruits.json")))["units"].get(rid, {})
        txt = str(U.get("cls_name", "")).upper()
        if txt:
            f = ImageFont.truetype(FONT, int(5.2 * P))
            tw = int(f.getlength(txt))
            bx1 = o + (GW - 6.0) * P
            bx0 = bx1 - tw - 6 * P
            by0 = o + 26.0 * P
            tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dt = ImageDraw.Draw(tile)
            dt.rounded_rectangle([bx0 - 3, by0 - 3, bx1 + 3, by0 + 9 * P + 3], radius=2.4 * P, fill=(0, 0, 0, 255))
            dt.rounded_rectangle([bx0, by0, bx1, by0 + 9 * P], radius=2 * P, fill=(215, 215, 220, 255))
            dt.rounded_rectangle([bx0 + 1.2 * P, by0 + 1.2 * P, bx1 - 1.2 * P, by0 + 7.8 * P], radius=1.4 * P, fill=(22, 22, 30, 255))
            dt.text((bx0 + 3 * P, by0 + 1.6 * P), txt, font=f, fill=(255, 250, 238, 255))
            add(tile, 0.085, holo=False, kind="badge")
    layout = {"style": style, "canvas": [-M, -M, GW + 2 * M, GH + 2 * M], "sheets": sheets, "inset": ins}
    # the standing slivers: thin light strips rising out of the art (x across the card, y span, height)
    layout["fins"] = [{"x": round(float(rng.uniform(16, 104)), 1), "y0": round(float(rng.uniform(30, 70)), 1),
                       "len": round(float(rng.uniform(30, 60)), 1), "h": round(float(rng.uniform(0.06, 0.14)), 3)}
                      for _ in range(5 if style == "bold" else 4)]
    # the text's heights (Card3D raises the pieces to these): bold keeps only the name and the POWER number, on top
    if style == "bold":
        layout["text"] = {"name": 0.2, "power": 0.21}
    else:
        layout["text"] = {"name": 0.12, "power": 0.12, "rules": 0.05, "stats": 0.06}
    json.dump(layout, open(os.path.join(d, "layout.json"), "w"), indent=1)
    print(rid, style, len(sheets), "sheets")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    style = args[-1] if args[-1] in STYLE else "bold"
    for rid in [a for a in args if a not in STYLE]:
        build(rid, style)


if __name__ == "__main__":
    main()
