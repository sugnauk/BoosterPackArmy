"""Card v2, round 6: three options for a revamped Standard face (the base tier), in the art-first language of the honours
tiers: the battle shot fills the card, bigger text, the ability box always shown, and plainer than Bronze Honour (no
metal texture, no crest, no foil). Mockup only: the game still draws Standard cards with DeckCardView.

    python3 tools/honours/card6.py OUT_DIR        -> std_sheet.png (1280x720) and std_phone.png (844x390)
    python3 tools/honours/card6.py --v2 OUT_DIR   -> std2_sheet.png / std2_phone.png (S2 v2, needs
                                                     tools/battle_art/standard_poses.py's renders)"""
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import card3 as C  # noqa: E402
import card4 as K  # noqa: E402
from card3 import GW, GH  # noqa: E402

# Handjet Bold, the game's title face (assets/fonts): woff2 when this FreeType reads it, else Barlow ExtraBold
HJ = os.path.join(ROOT, "assets", "fonts", "handjet-latin-700-normal.woff2")
try:
    ImageFont.truetype(HJ, 20)
    C.F["hand"] = HJ
except OSError:
    C.F["hand"] = C.F["title"]
U = json.load(open(os.path.join(ROOT, "data", "deck", "recruits.json")))["units"]
ART = os.path.join(ROOT, "assets", "gen", "battleart", "%s.png")
ROM = C.ROM
TXT = (255, 248, 236)
ACC = (255, 214, 120)
RAR = {"common": (200, 196, 186), "uncommon": (110, 210, 130), "rare": (100, 170, 250), "epic": (200, 120, 250),
       "legendary": (255, 190, 70)}
S = 3.0


def stats(u):
    return [("ATK", "%.1f" % u["dmg"]), ("HP", "%g" % round(u["hp"])), ("RNG", str(u["rng"])), ("SPD", str(int(u["speed"] * 25)))]


def text_block(c, u, y0, ink=TXT, acc=ACC, x0=7.0, x1=GW - 7.0):
    """The ability box's contents: name, one-liner, then the stat row."""
    c.text(u["ability_name"], (x0, y0 + 1.5, x1, y0 + 9.5), "title", 8.4, acc, minsize=6.5, shadow=False)
    c.text(u["ability_short"], (x0, y0 + 9.5, x1, y0 + 24.0), "body", 6.6, ink, wrap_=True, minsize=5.6, valign="t",
           lead=1.08, shadow=False)
    sy = GH - 19.5
    cw = (x1 - x0) / 4
    for i, (k, v) in enumerate(stats(u)):
        x = x0 + i * cw
        c.text(k, (x, sy + 2.2, x + 9.0, sy + 8.0), "bold", 4.6, (190, 182, 168), shadow=False)
        c.text(v, (x + 9.0, sy, x + cw - 1.0, sy + 9.5), "hand", 10.5, ink, shadow=False)


def head(c, u, x0=7.0, y0=5.0, big=14.0):
    c.text(u["name"], (x0, y0, GW - 26.0, y0 + 13.0), "hand", big, TXT, minsize=10.0)
    c.text("%s · %s" % (ROM[u["age"]], u["cls_name"]), (x0 + 0.3, y0 + 12.6, GW - 26.0, y0 + 19.0), "bold", 5.6,
           (236, 228, 212))
    c.text("×%d" % u["n"], (GW - 25.0, y0, GW - 7.0, y0 + 13.0), "hand", 13.0, ACC, "r")


def design_a(u, art, r):
    """S1 Muster: full-bleed art, a thin matte pewter frame, dark scrims top and bottom, the ability in a smoked panel."""
    c = C.Card(S)
    c.im.paste(C.cover(art, c.W, c.H).convert("RGBA"), (0, 0))
    K.gradient(c, 0, 34, 0.7, 0.0)
    pan0 = GH - 44.0
    K.gradient(c, pan0 - 20, GH, 0.0, 0.6)
    C.frame(c, "round", (112, 110, 106), (190, 186, 178), width=2.0)
    C.panel(c, (5, pan0, GW - 5, GH - 5), 150, (10, 10, 14), r=3.0)
    head(c, u)
    text_block(c, u, pan0)
    _rar_tag(c, r, GH - 6.8)
    return c.done("round")


def design_b(u, art, r):
    """S2 Field plate: the art in a big inset window over a flat plate in the troop's family colour."""
    fam = C.FAMILY.get(u["cls_name"], "foot")
    body = C.FAM_COL[fam]
    c = C.Card(S)
    d = ImageDraw.Draw(c.im)
    c.rrect((0, 0, GW, GH), 7.0, fill=tuple(int(x * 0.55) for x in body) + (255,))
    win = (4.0, 4.0, GW - 4.0, GH - 50.0)
    a = C.cover(art, int((win[2] - win[0]) * c.k), int((win[3] - win[1]) * c.k)).convert("RGBA")
    m = Image.new("L", a.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, a.size[0] - 1, a.size[1] - 1), radius=4.0 * c.k, fill=255)
    c.im.paste(a, (int(win[0] * c.k), int(win[1] * c.k)), m)
    d.rounded_rectangle(c.K(*win), radius=4.0 * c.k, outline=(235, 228, 214, 200), width=max(1, int(0.5 * c.k)))
    # the name strip straddles the window's foot
    c.rrect((4.0, win[3] - 9.0, GW - 4.0, win[3] + 6.0), 2.0, fill=tuple(body) + (240,))
    c.text(u["name"], (8.0, win[3] - 8.6, GW - 26.0, win[3] + 5.0), "hand", 12.5, TXT, minsize=9.0)
    c.text("×%d" % u["n"], (GW - 26.0, win[3] - 8.6, GW - 8.0, win[3] + 5.0), "hand", 12.0, ACC, "r")
    c.text("%s · %s" % (ROM[u["age"]], u["cls_name"]), (8.0, win[1] + 2.0, GW - 8.0, win[1] + 9.0), "bold", 5.6, TXT)
    text_block(c, u, win[3] + 6.5)
    _rar_tag(c, r, GH - 6.8)
    C.frame(c, "round", tuple(int(x * 0.8) for x in body), (210, 204, 192), width=1.4)
    return c.done("round")


def design_c(u, art, r):
    """S3 Keyline: frameless full-bleed art with a rarity keyline, the text on a frosted glass card at the foot."""
    c = C.Card(S)
    c.im.paste(C.cover(art, c.W, c.H).convert("RGBA"), (0, 0))
    K.gradient(c, 0, 30, 0.6, 0.0)
    pan0 = GH - 46.0
    # frosted glass: the art behind blurred and darkened
    from PIL import ImageFilter
    box = [int(v) for v in c.K(4.0, pan0, GW - 4.0, GH - 4.0)]
    g = c.im.crop(box).filter(ImageFilter.GaussianBlur(3.0 * c.k))
    g = Image.blend(g, Image.new("RGBA", g.size, (12, 12, 18, 255)), 0.55)
    m = Image.new("L", g.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, g.size[0] - 1, g.size[1] - 1), radius=4.0 * c.k, fill=255)
    c.im.paste(g, box[:2], m)
    ImageDraw.Draw(c.im).rounded_rectangle(box, radius=4.0 * c.k, outline=(255, 255, 255, 60), width=max(1, int(0.3 * c.k)))
    head(c, u, big=15.0)
    text_block(c, u, pan0 + 1.0)
    # the keyline in the card's rarity colour
    ImageDraw.Draw(c.im).rounded_rectangle(c.K(0.8, 0.8, GW - 0.8, GH - 0.8), radius=6.4 * c.k, outline=RAR[r] + (255,),
                                           width=int(1.3 * c.k))
    _rar_tag(c, r, GH - 6.8)
    return c.done("round")


def _rar_tag(c, r, y):
    c.text(r.upper(), (7.5, y - 2.4, 50.0, y + 2.4), "bold", 4.4, tuple(min(255, int(v * 1.1)) for v in RAR[r]), shadow=False)


FIG = os.path.join(ROOT, "build", "battle_art", "s", "std_%s.png")


def design_b2(u, fig, r):
    """S2 Field plate v2 (the pick, with less picture): a plate in the troop's family colour, a small recessed window
    with a soft spotlight, and in it the troop's own model alone in an action pose with its ground shadow
    (tools/battle_art/standard_poses.py); its head and weapon may break over the window's top edge."""
    fam = C.FAMILY.get(u["cls_name"], "foot")
    body = np.array(C.FAM_COL[fam], np.float32)
    c = C.Card(S)
    # the plate: the family colour, darker toward the foot, with a faint brushed grain
    v = np.linspace(0, 1, c.H)[:, None, None]
    grain = (np.random.default_rng(3).random((c.H, 1, 1)) - 0.5) * 0.05
    plate = body * (0.62 - 0.22 * v + grain) * np.ones((1, c.W, 1))
    a = np.dstack([np.clip(plate, 0, 255), np.full((c.H, c.W), 255.0)]).astype(np.uint8)
    c.im.alpha_composite(Image.fromarray(a, "RGBA"))
    head(c, u, y0=4.5, big=13.5)
    # the window: smaller, recessed (inner shadow), a soft spotlight in a lighter tint of the plate
    win = (9.0, 25.0, GW - 9.0, GH - 66.0)
    ww, wh = int((win[2] - win[0]) * c.k), int((win[3] - win[1]) * c.k)
    yy, xx = np.mgrid[0:wh, 0:ww].astype(np.float32)
    rr = np.hypot((xx / ww - 0.5) * 1.2, (yy / wh - 0.72) * 1.0)
    glow = np.clip(1.0 - rr * 1.5, 0, 1) ** 1.6
    wc = body * (0.95 + 0.55 * glow[..., None]) + 18 * glow[..., None]
    wa = np.dstack([np.clip(wc, 0, 255), np.full((wh, ww), 255.0)]).astype(np.uint8)
    wim = Image.fromarray(wa, "RGBA")
    m = Image.new("L", (ww, wh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, ww - 1, wh - 1), radius=3.0 * c.k, fill=255)
    from PIL import ImageFilter
    inner = Image.new("L", (ww, wh), 0)
    ImageDraw.Draw(inner).rounded_rectangle((int(2 * c.k), int(2.6 * c.k), ww - int(2 * c.k), wh), radius=3.0 * c.k, fill=255)
    inner = inner.filter(ImageFilter.GaussianBlur(2.2 * c.k))
    shade = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
    shade.putalpha(Image.fromarray((150 - np.asarray(inner, np.float32) / 255 * 150).astype(np.uint8)))
    wim.alpha_composite(shade)
    c.im.paste(wim, (int(win[0] * c.k), int(win[1] * c.k)), m)
    ImageDraw.Draw(c.im).rounded_rectangle(c.K(*win), radius=3.0 * c.k, outline=(235, 228, 214, 110), width=max(1, int(0.35 * c.k)))
    # the figure (with its contact shadow), feet near the window's foot, allowed to rise past its top edge
    bb = fig.getbbox()
    f = fig.crop(bb)
    fh = (win[3] - win[1] + 7.0) * c.k
    f = f.resize((int(f.width * fh / f.height), int(fh)), Image.LANCZOS)
    if f.width > (win[2] - win[0] + 6.0) * c.k:
        s2 = (win[2] - win[0] + 6.0) * c.k / f.width
        f = f.resize((int(f.width * s2), int(f.height * s2)), Image.LANCZOS)
    fx = int((win[0] + win[2]) / 2 * c.k - f.width / 2)
    fy = int((win[3] - 1.5) * c.k - f.height)
    c.im.alpha_composite(f, (fx, fy))
    text_block(c, u, win[3] + 3.0)
    _rar_tag(c, r, GH - 6.8)
    C.frame(c, "round", tuple(int(x * 0.8) for x in body), (210, 204, 192), width=1.4)
    return c.done("round")


def main_v2(out):
    """The v2 sheet: S2 v2 on three troops, big and at hand size."""
    ids = ["hoplite", "cretan_archers", "companion"]
    row = [design_b2(U[i], Image.open(FIG % i).convert("RGBA"), U[i]["r"]) for i in ids]
    bg = (14, 12, 16)
    sh = Image.new("RGB", (1280, 720), bg)
    d = ImageDraw.Draw(sh)
    d.text((24, 10), "Standard tier: S2 Field plate v2", font=C.font("hand", 30), fill=TXT)
    d.text((24, 46), "less picture, more plate · the troop's own model alone in an action pose · ground shadow · plate-tinted spotlight",
           font=C.font("bold", 15), fill=(190, 182, 168))
    for j, cimg in enumerate(row):
        b = cimg.resize((300, 420), Image.LANCZOS)
        sh.paste(b, (24 + j * 316, 84), b)
    d.text((990, 84), "At hand size:", font=C.font("bold", 15), fill=(190, 182, 168))
    for j, cimg in enumerate(row):
        s3 = cimg.resize((92, 129), Image.LANCZOS)
        sh.paste(s3, (990 + (j % 2) * 100, 112 + (j // 2) * 140), s3)
    d.text((24, 520), "Poses: Attack clip frames (strike lunge, bow drawn, cavalry charge); rendered alone by the battle-art pipeline.",
           font=C.font("bold", 15), fill=(190, 182, 168))
    sh.save(os.path.join(out, "std2_sheet.png"))
    ph = Image.new("RGB", (844, 390), bg)
    d = ImageDraw.Draw(ph)
    d.text((14, 10), "S2 v2 at phone size (844x390)", font=C.font("hand", 20), fill=ACC)
    for j, cimg in enumerate(row):
        s4 = cimg.resize((150, 210), Image.LANCZOS)
        ph.paste(s4, (14 + j * 162, 44), s4)
    for j, cimg in enumerate(row):
        s5 = cimg.resize((92, 129), Image.LANCZOS)
        ph.paste(s5, (520 + j * 100, 44), s5)
    d.text((520, 184), "hand / shop size", font=C.font("bold", 14), fill=(190, 182, 168))
    ph.save(os.path.join(out, "std2_phone.png"))
    print("wrote v2", out)


DESIGNS = [("S1 · Muster", design_a, ["hoplite", "legionary", "qin_crossbow"]),
           ("S2 · Field plate", design_b, ["han_halberdier", "companion", "myrmidons"]),
           ("S3 · Keyline", design_c, ["immortals", "war_chariot", "praetorian"])]


def main(out):
    os.makedirs(out, exist_ok=True)
    cards = []
    for label, fn, ids in DESIGNS:
        row = []
        for i in ids:
            u = U[i]
            row.append(fn(u, Image.open(ART % i).convert("RGB"), u["r"]))
        cards.append((label, row))
    bg = (14, 12, 16)
    big = C.font("hand", 30)
    sm = C.font("bold", 15)
    # the sheet: per design a big card and two smaller ones
    sh = Image.new("RGB", (1280, 720), bg)
    d = ImageDraw.Draw(sh)
    d.text((24, 10), "Standard tier: three revamp options", font=big, fill=TXT)
    d.text((24, 46), "full-bleed battle art · bigger text · ability box always shown · plainer than Bronze Honour",
           font=sm, fill=(190, 182, 168))
    for g, (label, row) in enumerate(cards):
        x0 = 20 + g * 420
        d.text((x0, 76), label, font=C.font("hand", 24), fill=ACC)
        hero = row[0].resize((262, 367), Image.LANCZOS)
        sh.paste(hero, (x0, 110), hero)
        for j, cimg in enumerate(row[1:]):
            s2 = cimg.resize((128, 179), Image.LANCZOS)
            sh.paste(s2, (x0 + 272, 110 + j * 188), s2)
    # base-tier check: next to a Bronze Honour face of the same size
    d.text((24, 492), "At hand size (as on a phone):", font=sm, fill=(190, 182, 168))
    x = 24
    for label, row in cards:
        for cimg in row:
            s3 = cimg.resize((92, 129), Image.LANCZOS)
            sh.paste(s3, (x, 516), s3)
            x += 100
        x += 12
    sh.save(os.path.join(out, "std_sheet.png"))
    # the phone: 844x390 landscape, two cards of each design at hand size
    ph = Image.new("RGB", (844, 390), bg)
    d = ImageDraw.Draw(ph)
    x = 14
    for label, row in cards:
        d.text((x, 12), label, font=C.font("hand", 20), fill=ACC)
        for cimg in row[:2]:
            s4 = cimg.resize((128, 179), Image.LANCZOS)
            ph.paste(s4, (x, 44), s4)
            x += 136
        x += 4
    d.text((14, 240), "Cards at 128x179: the size a hand or the shop shows on an 844x390 phone.", font=C.font("bold", 14),
           fill=(190, 182, 168))
    ph.save(os.path.join(out, "std_phone.png"))
    print("wrote", out, "(title face: %s)" % os.path.basename(C.F["hand"]))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    (main_v2 if "--v2" in sys.argv else main)(a[0] if a else ".")
