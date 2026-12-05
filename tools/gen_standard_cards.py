"""The card faces' frame and the Standard card face ("S2 Field plate", tools/honours/card6.py's v2): a plate in the
card's rarity colour with a small recessed window, and in it the troop's own low-poly model alone in an action pose
(tools/battle_art/standard_poses.py), or for other cards their portrait. The game draws the text and the power number
(scripts/deck/card_face.gd); this makes the art layers, in assets/gen/standard/:
  plate_<rarity>.png   the plate, 240x336 (the card at 2x): the rarity rim, the plate in a deep tone of the rarity, an
                       embossed lozenge pattern, the window cut out (clear) with a bevelled lip in a light tone of it
  rim_<rarity>.png     the rim alone (clear inside), over the honours faces: the rarity stays visible on every finish
  badge_<rarity>.png   the power badge's frame (top right; the game writes the number in it), 70x45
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
S = 4.0       # the frames: 480x672 (the 120x168 card grid at 4x), mipmapped, so a big zoom or the 3D card is sharp
S_WIN = 3.0   # the window's figure and spotlight
# the window, in card units (120x168): scripts/deck/card_face.gd STD_WIN has the same numbers
WIN = (9.0, 25.0, GW - 9.0, GH - 66.0)
WIN_PX = (int((WIN[2] - WIN[0]) * S_WIN), int((WIN[3] - WIN[1]) * S_WIN))
FAMILIES = sorted(set(C.FAMILY.values()))
RAR = ["common", "uncommon", "rare", "epic", "legendary", "mythic", "secret"]
# the one rarity ladder (data/world.json rarity_colors), as the frame's base colours
LAD = {"common": (150, 154, 164), "uncommon": (58, 176, 84), "rare": (56, 128, 236), "epic": (146, 74, 230),
       "legendary": (240, 150, 38), "mythic": (214, 38, 48), "secret": (236, 222, 176),
       # the 3D card's face (scripts/deck/card3d/card3d.gd): a neutral gunmetal plate, its rarity on the slab's edge
       "window": (62, 64, 72)}
SS = 4  # supersampling for the smooth frame
BADGE = (GW - 35.0, 0.0, GW, 22.5)  # scripts/deck/card_face.gd BADGE has the same numbers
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


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


class Smooth:
    """A supersampled RGBA canvas in card units, for the clean frame (no pixel steps)."""
    def __init__(self, w=GW, h=GH):
        self.k = S * SS
        self.im = Image.new("RGBA", (int(w * self.k), int(h * self.k)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.w, self.h = w, h

    def K(self, *v):
        return [x * self.k for x in v]

    def rr(self, box, r, fill=None, outline=None, w=0.0):
        self.d.rounded_rectangle(self.K(*box), radius=r * self.k, fill=fill, outline=outline,
                                 width=max(1, int(w * self.k)) if outline else 0)

    def mask(self, box, r):
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).rounded_rectangle(self.K(*box), radius=r * self.k, fill=255)
        return m

    def grad(self, box, r, top, bot, m=None):
        W, H = self.im.size
        a = np.linspace(0, 1, H)[:, None, None]
        arr = np.array(top, np.float32)[None, None, :] * (1 - a) + np.array(bot, np.float32)[None, None, :] * a
        arr = np.repeat(arr, W, axis=1)
        g = Image.fromarray(np.concatenate([arr, np.full((H, W, 1), 255.0)], 2).astype(np.uint8), "RGBA")
        g.putalpha(m if m is not None else self.mask(box, r))
        self.im.alpha_composite(g)

    def bevel(self, box, r, base, w=1.2):
        """A lit chamfer along the top and left of a rounded box, a shaded one along the bottom and right."""
        W, H = self.im.size
        yy, xx = np.mgrid[0:H, 0:W]
        x0, y0, x1, y1 = self.K(*box)
        lit = ((xx - x0) / max(1, x1 - x0) + (yy - y0) / max(1, y1 - y0)) < 0.95
        for col, sel, amt in ((mix(base, (255, 255, 255), 0.62), lit, 220), (mix(base, (0, 0, 0), 0.6), ~lit, 200)):
            ring = Image.new("L", self.im.size, 0)
            ImageDraw.Draw(ring).rounded_rectangle(self.K(*box), radius=r * self.k, outline=amt, width=int(w * self.k))
            a = np.asarray(ring).copy()
            a[~sel] = 0
            lay = Image.new("RGBA", self.im.size, col + (0,))
            lay.putalpha(Image.fromarray(a))
            self.im.alpha_composite(lay)

    def done(self):
        return self.im.resize((int(self.w * S), int(self.h * S)), Image.LANCZOS)


def rim(r, inside=False):
    """The frame every face wears: one solid rounded slab in the rarity colour, lit from the top left like the 3D card's
    edge (a bright chamfer top and left, a shaded one bottom and right), a dark hairline outside and a recessed step in.
    The corners are solid: no pixel steps, no notches. inside: also fill the face (the plate's dark base)."""
    base = LAD[r]
    c = Smooth()
    c.rr((0, 0, GW, GH), 8.2, fill=(10, 10, 14))
    c.grad((0.7, 0.7, GW - 0.7, GH - 0.7), 7.6, mix(base, (255, 255, 255), 0.22), mix(base, (0, 0, 0), 0.2))
    c.bevel((0.7, 0.7, GW - 0.7, GH - 0.7), 7.6, base)
    c.rr((4.2, 4.2, GW - 4.2, GH - 4.2), 4.8, fill=mix(base, (0, 0, 0), 0.55))
    c.rr((5.0, 5.0, GW - 5.0, GH - 5.0), 4.2, fill=(10, 10, 14))
    if not inside:
        # clear the face, keeping a thin dark lip just inside the step
        a = np.asarray(c.im).copy()
        hole = np.asarray(c.mask((5.6, 5.6, GW - 5.6, GH - 5.6), 3.8)) > 127
        a[hole] = 0
        c.im = Image.fromarray(a, "RGBA")
    return c


def badge(r):
    """The power badge's frame: a bevelled pill in a light tone of the rarity, dark inside for the number."""
    base = LAD[r]
    x0, y0, x1, y1 = BADGE
    c = Smooth(x1 - x0, y1 - y0)
    w, h = x1 - x0, y1 - y0
    c.rr((0, 0, w, h), 7.0, fill=(10, 10, 14))
    c.grad((0.8, 0.8, w - 0.8, h - 0.8), 6.4, mix(base, (255, 255, 255), 0.45), mix(base, (0, 0, 0), 0.1))
    c.bevel((0.8, 0.8, w - 0.8, h - 0.8), 6.4, mix(base, (255, 255, 255), 0.3), 0.9)
    c.rr((2.4, 2.4, w - 2.4, h - 2.4), 4.6, fill=(16, 17, 22))
    return c.done()


def plate(r):
    base = LAD[r]
    c = rim(r, inside=True)
    # the plate: a deep tone of the rarity, lighter at the top
    c.grad(None, 0, mix(base, (10, 10, 14), 0.58), mix(base, (8, 8, 12), 0.82), c.mask((5.0, 5.0, GW - 5.0, GH - 5.0), 4.2))
    # the faint embossed lozenge pattern
    W, H = c.im.size
    u = np.linspace(0, GW, W)[None, :]
    w = np.linspace(0, GH, H)[:, None]
    lz = np.minimum(np.abs(((u + w) / 7.0) % 1.0 - 0.5), np.abs(((u - w) / 7.0) % 1.0 - 0.5))
    lines = (lz < 0.04).astype(np.float32) * np.asarray(c.mask((5.0, 5.0, GW - 5.0, GH - 5.0), 4.2), np.float32) / 255.0
    o = int(0.35 * c.k)
    lit = np.clip(lines - np.roll(np.roll(lines, o, 0), o, 1), 0, 1)
    dark = np.clip(lines - np.roll(np.roll(lines, -o, 0), -o, 1), 0, 1)
    ov = np.zeros((H, W, 4), np.float32)
    ov[..., :3] = 255.0 * lit[..., None]
    ov[..., 3] = lit * 22 + dark * 36
    c.im.alpha_composite(Image.fromarray(ov.astype(np.uint8), "RGBA"))
    # the ability box's well
    well = c.mask((7.0, WIN[3] + 2.0, GW - 7.0, GH - 7.0), 2.6)
    sh = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 56), mask=well)
    c.im.alpha_composite(sh)
    # the window: a bevelled lip in a light tone of the rarity, then cut out with an inner shadow from the top
    c.rr((WIN[0] - 1.2, WIN[1] - 1.2, WIN[2] + 1.2, WIN[3] + 1.2), 3.6, fill=mix(base, (255, 255, 255), 0.3))
    c.bevel((WIN[0] - 1.2, WIN[1] - 1.2, WIN[2] + 1.2, WIN[3] + 1.2), 3.6, mix(base, (255, 255, 255), 0.2), 0.6)
    a = np.asarray(c.im).copy()
    hm = np.asarray(c.mask(WIN, 2.8), np.float32) / 255.0
    shd = np.asarray(Image.fromarray((hm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0 * c.k)), np.float32) / 255.0
    shd = np.roll(shd, int(1.6 * c.k), 0)
    inner = np.clip(1.0 - shd, 0, 1) * hm
    a[..., :3] = (a[..., :3] * (1 - hm[..., None]) + np.array([4, 4, 8]) * hm[..., None]).astype(np.uint8)
    a[..., 3] = (a[..., 3] * (1 - hm) + 200 * inner * hm).astype(np.uint8)
    c.im = Image.fromarray(a, "RGBA")
    return c.done()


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


def _save(im, path):
    im.save(path, optimize=True)
    if not os.path.exists(path + ".import"):
        open(path + ".import", "w").write(IMPORT)


def main():
    os.makedirs(os.path.join(OUT, "fig"), exist_ok=True)
    if "--figs" not in sys.argv:
        for r in RAR:
            _save(plate(r), os.path.join(OUT, "plate_%s.png" % r))
            _save(rim(r).done(), os.path.join(OUT, "rim_%s.png" % r))
            _save(badge(r), os.path.join(OUT, "badge_%s.png" % r))
        _save(plate("window"), os.path.join(OUT, "plate_window.png"))
        _save(badge("window"), os.path.join(OUT, "badge_window.png"))
        for r in RAR + ["window"]:
            for kind in ("plate", "rim", "badge"):
                if os.path.exists(os.path.join(OUT, "%s_%s.png" % (kind, r))):
                    mipmapped(os.path.join(OUT, "%s_%s.png" % (kind, r)))
        for fam in FAMILIES:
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
