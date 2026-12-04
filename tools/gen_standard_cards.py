"""The Standard card face ("S2 Field plate", tools/honours/card6.py's v2): a plate in the troop's family colour with a
small recessed window, and in it the troop's own low-poly model alone in an action pose (tools/battle_art/standard_poses.py).
The game draws the text (scripts/deck/card_face.gd build_standard); this makes the art layers, in assets/gen/standard/:
  plate_<family>.png   the plate, 240x336 (the card at 2x): brushed metal in the family colour, an embossed lozenge
                       pattern, a crisp double frame line, the window cut out (clear) with its inner shadow
  spot_<family>.png    the window's back: a soft spotlight in a lighter tint of the plate (window size, 204x154)
  emblem_<class>.png   the class's emblem, embossed, for the faint watermark on the plate (64x64)
  fig/<troop>.png      the troop's figure at window size (204x154), feet on the window's foot, with its ground shadow

    python3 tools/gen_standard_cards.py            plates, spots, emblems, and every figure already rendered
    python3 tools/gen_standard_cards.py --figs     figures only
Then `godot --headless --import` for the .import files."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "honours"))
import card3 as C  # noqa: E402
import icons  # noqa: E402
from card3 import GW, GH  # noqa: E402

OUT = os.path.join(ROOT, "assets", "gen", "standard")
RENDERS = os.path.join(ROOT, "build", "battle_art", "s", "std_%s.png")
S = 2.0
# the window, in card units (120x168): scripts/deck/card_face.gd STD_WIN has the same numbers
WIN = (9.0, 25.0, GW - 9.0, GH - 66.0)
WIN_PX = (int((WIN[2] - WIN[0]) * S), int((WIN[3] - WIN[1]) * S))
FAMILIES = sorted(set(C.FAMILY.values()))
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=false
"""


def _emboss(c, mask, depth=0.5, hi=70, lo=110, fill=None):
    """Raise a mask out of the plate: a light edge up-left, a dark edge down-right (and a fill, if given)."""
    m = np.asarray(mask, np.float32) / 255.0
    o = max(1, int(depth * c.k))
    up = np.roll(np.roll(m, -o, 0), -o, 1)
    dn = np.roll(np.roll(m, o, 0), o, 1)
    a = np.zeros((c.H, c.W, 4), np.float32)
    lit = np.clip(m - dn, 0, 1)
    dark = np.clip(m - up, 0, 1)
    a[..., :3] = 255.0 * lit[..., None]
    a[..., 3] = lit * hi + dark * lo
    if fill is not None:
        a[..., :3] = np.where((m > 0.5)[..., None] & (lit < 0.2)[..., None], np.array(fill[:3], np.float32), a[..., :3])
        a[..., 3] = np.maximum(a[..., 3], m * fill[3] * (lit < 0.2))
    c.im.alpha_composite(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"))


def plate(fam):
    body = np.array(C.FAM_COL[fam], np.float32)
    c = C.Card(S)
    v = np.linspace(0, 1, c.H)[:, None, None]
    rng = np.random.default_rng(3)
    grain = (rng.random((c.H, 1, 1)) - 0.5) * 0.06 + (rng.random((1, c.W, 1)) - 0.5) * 0.015
    pl = body * (0.66 - 0.24 * v + grain) * np.ones((1, c.W, 1))
    c.im.alpha_composite(Image.fromarray(np.dstack([np.clip(pl, 0, 255), np.full((c.H, c.W), 255.0)]).astype(np.uint8), "RGBA"))
    # the embossed lozenge pattern (faint), fading toward the plate's middle
    u = np.linspace(0, GW, c.W)[None, :]
    w = np.linspace(0, GH, c.H)[:, None]
    lz = np.minimum(np.abs(((u + w) / 7.0) % 1.0 - 0.5), np.abs(((u - w) / 7.0) % 1.0 - 0.5))
    lines = (lz < 0.045).astype(np.float32) * 255
    _emboss(c, Image.fromarray(lines.astype(np.uint8)), 0.35, hi=26, lo=40)
    # the window: cut out, a bevelled lip, an inner shadow falling into it from the top
    hole = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(hole).rounded_rectangle(c.K(*WIN), radius=3.0 * c.k, fill=255)
    lip = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(lip).rounded_rectangle(c.K(WIN[0] - 1.2, WIN[1] - 1.2, WIN[2] + 1.2, WIN[3] + 1.2), radius=4.0 * c.k, fill=255)
    _emboss(c, lip, 0.45, hi=90, lo=120)
    a = np.asarray(c.im).copy()
    hm = np.asarray(hole, np.float32) / 255.0
    sh = np.asarray(Image.fromarray((hm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0 * c.k)), np.float32) / 255.0
    sh = np.roll(sh, int(1.6 * c.k), 0)
    inner = np.clip(1.0 - sh, 0, 1) * hm          # shadow inside the hole, strongest at the top and the sides
    a[..., :3] = (a[..., :3] * (1 - hm[..., None]) + np.array([4, 4, 8]) * hm[..., None]).astype(np.uint8)
    a[..., 3] = (a[..., 3] * (1 - hm) + 200 * inner * hm).astype(np.uint8)
    c.im = Image.fromarray(a, "RGBA")
    c.d = ImageDraw.Draw(c.im)
    d = ImageDraw.Draw(c.im)
    d.rounded_rectangle(c.K(*WIN), radius=3.0 * c.k, outline=(240, 232, 214, 120), width=max(1, int(0.3 * c.k)))
    # the ability box's well (a faint sunk panel)
    well = Image.new("L", (c.W, c.H), 0)
    ImageDraw.Draw(well).rounded_rectangle(c.K(6.0, WIN[3] + 2.0, GW - 6.0, GH - 5.0), radius=2.5 * c.k, fill=255)
    _emboss(c, well, -0.35, hi=40, lo=60)
    c.im.alpha_composite(Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0)))
    ov = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
    ov.paste((0, 0, 0, 60), mask=well)
    c.im.alpha_composite(ov)
    # a crisp, richer frame: a dark keyline, the family metal, a thin gold rule inside
    C.frame(c, "round", tuple(int(x * 0.85) for x in body), (226, 200, 140), width=1.6)
    d = ImageDraw.Draw(c.im)
    d.rounded_rectangle(c.K(2.6, 2.6, GW - 2.6, GH - 2.6), radius=5.0 * c.k, outline=(232, 204, 138, 230), width=max(1, int(0.35 * c.k)))
    d.rounded_rectangle(c.K(0.3, 0.3, GW - 0.3, GH - 0.3), radius=7.0 * c.k, outline=(6, 5, 5, 255), width=max(1, int(0.6 * c.k)))
    return c.done("round")


def spot(fam):
    body = np.array(C.FAM_COL[fam], np.float32)
    ww, wh = WIN_PX[0] * 2, WIN_PX[1] * 2
    yy, xx = np.mgrid[0:wh, 0:ww].astype(np.float32)
    rr = np.hypot((xx / ww - 0.5) * 1.2, (yy / wh - 0.72))
    glow = np.clip(1.0 - rr * 1.5, 0, 1) ** 1.6
    col = body * (0.95 + 0.55 * glow[..., None]) + 18 * glow[..., None]
    im = Image.fromarray(np.dstack([np.clip(col, 0, 255), np.full((wh, ww), 255.0)]).astype(np.uint8), "RGBA")
    return im.resize(WIN_PX, Image.LANCZOS)


def emblem(cls):
    """The class icon, smooth and embossed: light from the top left, as if struck into the plate."""
    ic = icons.icon(icons.CLASS[cls], ink=(255, 255, 255, 255), hi=(255, 255, 255, 255))
    big = ic.resize((54, 54), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.2))
    m = Image.new("L", (64, 64), 0)
    m.paste(big.split()[3], (5, 5))
    m = m.point(lambda x: 255 if x > 110 else 0).filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(m, np.float32) / 255.0
    up = np.roll(np.roll(a, -2, 0), -2, 1)
    dn = np.roll(np.roll(a, 2, 0), 2, 1)
    out = np.zeros((64, 64, 4), np.float32)
    lit = np.clip(a - dn, 0, 1)
    dark = np.clip(a - up, 0, 1)
    out[..., :3] = 255 * lit[..., None]
    out[..., 3] = np.clip(lit * 200 + dark * 230 + a * 50, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def fig(rid):
    """A render (420x420, clear, with its ground shadow) placed in the window: feet near its foot, centred."""
    src = Image.open(RENDERS % rid).convert("RGBA")
    f = src.crop(src.getbbox())
    ww, wh = WIN_PX
    k = min((wh - 4) / f.height, (ww - 8) / f.width)
    f = f.resize((max(1, int(f.width * k)), max(1, int(f.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", WIN_PX, (0, 0, 0, 0))
    out.alpha_composite(f, ((ww - f.width) // 2, wh - 2 - f.height))
    return out


def _save(im, path):
    im.save(path, optimize=True)
    if not os.path.exists(path + ".import"):
        open(path + ".import", "w").write(IMPORT)


def main():
    os.makedirs(os.path.join(OUT, "fig"), exist_ok=True)
    if "--figs" not in sys.argv:
        for fam in FAMILIES:
            _save(plate(fam), os.path.join(OUT, "plate_%s.png" % fam))
            _save(spot(fam), os.path.join(OUT, "spot_%s.png" % fam))
        for cls in C.FAMILY:
            _save(emblem(cls), os.path.join(OUT, "emblem_%s.png" % cls.lower().replace(" ", "_")))
    models = json.load(open(os.path.join(ROOT, "data", "deck", "recruit_models.json")))["units"]
    n = 0
    for rid in sorted(models):
        if os.path.exists(RENDERS % rid):
            _save(fig(rid), os.path.join(OUT, "fig", rid + ".png"))
            n += 1
    print("standard cards: %d figures" % n)


if __name__ == "__main__":
    main()
