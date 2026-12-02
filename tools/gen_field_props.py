#!/usr/bin/env python3
"""Battlefield dressing for the 3D (HD-2D) field, in assets/gen/field/: grass and reeds, rocks and boulders, the mess
of old battles (weapons stuck in the ground, arrow clusters, dropped shields and helmets, skeletons, bone piles, torn
banners, wrecked carts, barrels, crates, stakes), fire (animated strips), smoke, embers, and top-down ground decals
(craters, scorch, mud tracks) for the painted terrain.

REPLACED-style: chunky pixel shapes, a dark outline, a key light from the upper left (rim-lit edges) and cool shadowed
far sides. Grass, reeds and rocks are drawn in neutral light colours and tinted per region in game.
Animated sprites are horizontal strips of equal frames. Usage: python3 tools/gen_field_props.py
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art as G  # noqa: E402

OUT = "field"


def canvas(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def P(d, x, y, c, a=255):
    d.point((x, y), fill=(int(c[0]), int(c[1]), int(c[2]), a))


def R(d, x0, y0, x1, y1, c, a=255):
    d.rectangle((x0, y0, x1, y1), fill=(int(c[0]), int(c[1]), int(c[2]), a))


def finish(img, name, rim=True):
    img = G.outline(img)
    if rim:
        img = G.rim_shade(img)
    G.save(img, OUT, name + ".png")


def strip(frames, name, rim=False):
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for k, f in enumerate(frames):
        f = G.outline(f)
        if rim:
            f = G.rim_shade(f)
        out.paste(f, (k * w, 0))
    G.save(out, OUT, name + ".png")


# ---------------------------------------------------------------- plants and stones (neutral, tinted in game)
def grass(name, w, h, blades, seed, lean=0.0):
    r = random.Random(seed)
    img, d = canvas(w, h)
    for k in range(blades):
        x = r.randint(1, w - 2)
        hh = r.randint(h // 2, h - 1)
        bend = r.uniform(-1.2, 1.2) + lean
        for j in range(hh):
            t = j / max(1, hh - 1)
            xx = int(round(x + bend * t * t * 3))
            c = G.shade((200, 220, 170), 0.6 + 0.45 * t)
            if 0 <= xx < w:
                P(d, xx, h - 1 - j, c)
        if r.random() < 0.25:  # a seed head
            xx = int(round(x + bend * 3))
            if 0 <= xx < w:
                P(d, xx, h - hh, (235, 225, 170))
    finish(img, name, rim=False)


def reeds(name, seed):
    r = random.Random(seed)
    w, h = 12, 20
    img, d = canvas(w, h)
    for k in range(6):
        x = 1 + k * 2 + r.randint(-1, 0)
        hh = r.randint(12, 19)
        for j in range(hh):
            P(d, x, h - 1 - j, G.shade((190, 210, 150), 0.65 + 0.4 * j / hh))
        if r.random() < 0.6:  # a cattail head
            R(d, x, h - hh, x, h - hh + 3, (120, 80, 50))
    finish(img, name, rim=False)


def rock(name, w, h, seed, moss=False):
    r = random.Random(seed)
    img, d = canvas(w, h)
    cx, cy = w / 2, h * 0.62
    pts = []
    for k in range(9):
        a = math.pi * 2 * k / 9
        rr = r.uniform(0.75, 1.0)
        pts.append((cx + math.cos(a) * (w / 2 - 1) * rr, cy + math.sin(a) * (h * 0.55 - 1) * rr * (0.75 if math.sin(a) > 0 else 1.0)))
    d.polygon(pts, fill=(170, 170, 175, 255))
    # facets: light top-left, dark bottom-right, a crack or two
    for y in range(h):
        for x in range(w):
            p = img.getpixel((x, y))
            if p[3] == 0:
                continue
            k = 1.15 - 0.55 * ((x / w) * 0.4 + (y / h) * 0.6)
            if r.random() < 0.12:
                k *= 0.9
            c = G.shade((170, 170, 175), k)
            if moss and y < h * 0.5 and r.random() < 0.5:
                c = (110, 140, 80)
            P(d, x, y, c)
    for k in range(max(1, w // 10)):
        x = r.randint(2, w - 3)
        y = r.randint(int(h * 0.3), h - 3)
        for j in range(r.randint(2, 4)):
            P(d, x, y + j, (90, 90, 96))
            x += r.choice((-1, 0, 1))
    finish(img, name)


# ---------------------------------------------------------------- the mess of old battles
def sword_stuck():
    img, d = canvas(8, 18)
    R(d, 3, 6, 4, 17, (200, 205, 215))  # blade, buried point at the bottom
    P(d, 3, 7, (240, 245, 250))
    R(d, 0, 4, 7, 5, (150, 110, 60))  # crossguard
    R(d, 3, 0, 4, 3, (100, 70, 45))  # grip
    P(d, 3, 0, (210, 180, 90))  # pommel
    finish(img, "sword_stuck")


def spear_stuck():
    img, d = canvas(6, 28)
    R(d, 2, 4, 3, 27, (130, 95, 60))
    d.polygon([(1, 4), (2, 0), (3, 0), (4, 4)], fill=(200, 205, 215, 255))
    R(d, 1, 8, 4, 10, (170, 60, 50))  # a rag tied below the head
    finish(img, "spear_stuck")


def arrows():
    img, d = canvas(12, 14)
    for k, (x, lean) in enumerate(((3, -1), (6, 0), (9, 1))):
        for j in range(10):
            P(d, x + (lean * j) // 4, 13 - j, (150, 115, 70))
        top = (x + lean * 2, 3)
        R(d, top[0] - 1, top[1] - 2, top[0] + 1, top[1], (230, 225, 210))  # fletching
    finish(img, "arrows")


def shield_down():
    img, d = canvas(14, 9)
    d.ellipse((0, 0, 13, 8), fill=(150, 100, 60, 255))
    d.ellipse((2, 1, 11, 7), fill=(170, 60, 50, 255))
    d.ellipse((5, 3, 8, 5), fill=(200, 190, 150, 255))  # boss
    R(d, 9, 2, 12, 4, (60, 40, 30))  # a split
    finish(img, "shield_down")


def helmet():
    img, d = canvas(9, 7)
    d.pieslice((0, 0, 8, 12), 180, 360, fill=(160, 165, 175, 255))
    R(d, 0, 5, 8, 6, (120, 125, 135))
    P(d, 2, 2, (220, 225, 235))
    finish(img, "helmet")


def skeleton():
    img, d = canvas(22, 10)
    bone = (225, 218, 196)
    d.ellipse((1, 2, 6, 7), fill=bone + (255,))  # skull
    P(d, 3, 4, (40, 30, 30))
    P(d, 4, 4, (40, 30, 30))
    R(d, 7, 4, 15, 4, bone)  # spine
    for x in range(8, 14, 2):  # ribs
        R(d, x, 2, x, 6, bone)
    d.line((15, 4, 20, 2), fill=bone + (255,))  # legs
    d.line((15, 5, 21, 7), fill=bone + (255,))
    d.line((9, 6, 7, 9), fill=bone + (255,))  # an arm
    finish(img, "skeleton", rim=False)


def bones():
    img, d = canvas(14, 8)
    bone = (225, 218, 196)
    d.line((1, 6, 12, 2), fill=bone + (255,), width=1)
    d.line((2, 2, 11, 6), fill=bone + (255,), width=1)
    d.ellipse((5, 1, 9, 5), fill=bone + (255,))
    P(d, 6, 3, (40, 30, 30))
    finish(img, "bones", rim=False)


def banner_torn():
    img, d = canvas(14, 32)
    R(d, 1, 0, 2, 31, (110, 80, 50))  # pole, leaning a touch
    cloth = (235, 235, 235)  # tinted in game
    for y in range(3, 20):
        w = 10 - max(0, y - 12) // 2
        for x in range(3, 3 + w):
            if (x * 7 + y * 3) % 11 == 0 and y > 8:
                continue  # holes
            P(d, x, y, G.shade(cloth, 0.75 + 0.25 * ((x + y) % 3) / 2))
    for x in range(3, 13, 3):  # ragged bottom edge
        R(d, x, 20, x, 21 + (x % 2) * 2, cloth)
    finish(img, "banner_torn")


def cart_wreck():
    img, d = canvas(36, 22)
    wood = (140, 100, 62)
    d.polygon([(2, 12), (30, 6), (32, 11), (4, 17)], fill=wood + (255,))  # tilted bed
    for x in range(6, 30, 5):
        d.line((x, 15 - (x - 6) * 6 // 24, x + 1, 10 - (x - 6) * 6 // 24), fill=G.rgba(G.shade(wood, 0.7)))
    d.ellipse((6, 13, 16, 21), outline=(90, 62, 40, 255))  # a wheel on the ground
    d.line((11, 13, 11, 21), fill=(90, 62, 40, 255))
    d.line((6, 17, 16, 17), fill=(90, 62, 40, 255))
    d.line((30, 9, 35, 4), fill=G.rgba(wood))  # a broken shaft
    finish(img, "cart_wreck")


def barrel():
    img, d = canvas(10, 13)
    d.rounded_rectangle((0, 0, 9, 12), radius=3, fill=(150, 105, 62, 255))
    for y in (2, 9):
        R(d, 0, y, 9, y, (90, 90, 96))
    for x in (3, 6):
        R(d, x, 0, x, 12, (125, 88, 52))
    finish(img, "barrel")


def crate():
    img, d = canvas(12, 11)
    R(d, 0, 0, 11, 10, (170, 128, 78))
    d.line((0, 0, 11, 10), fill=(120, 88, 52, 255))
    R(d, 0, 0, 11, 1, (130, 96, 58))
    finish(img, "crate")


def stakes():
    img, d = canvas(24, 16)
    for k, x in enumerate(range(2, 22, 5)):
        lean = 3 if k % 2 == 0 else -2
        d.line((x, 15, x + lean, 3 + (k % 2) * 2), fill=(140, 100, 60, 255), width=2)
        P(d, x + lean, 2 + (k % 2) * 2, (200, 180, 140))
    d.line((0, 12, 23, 10), fill=(110, 80, 50, 255), width=1)
    finish(img, "stakes")


def tent_ruin():
    img, d = canvas(26, 16)
    d.polygon([(1, 15), (10, 4), (16, 9), (25, 15)], fill=(200, 185, 150, 255))
    d.line((10, 4, 9, 0), fill=(110, 80, 50, 255))  # a snapped pole
    for x in range(4, 24, 4):
        P(d, x, 13, (150, 135, 110))
    R(d, 13, 10, 17, 15, (60, 45, 40))  # torn opening
    finish(img, "tent_ruin")


# ---------------------------------------------------------------- fire, smoke, embers
def fire_frames(w, h, n, seed, big=False):
    out = []
    for f in range(n):
        r = random.Random(seed + f * 13)
        img, d = canvas(w, h)
        # logs
        R(d, 2, h - 3, w - 3, h - 2, (90, 60, 40))
        d.line((3, h - 1, w - 4, h - 4), fill=(110, 74, 46, 255))
        # flame: stacked tongues, white-yellow core
        for k in range(3 if not big else 5):
            cx = w / 2 + r.uniform(-w * 0.18, w * 0.18)
            top = r.uniform(h * 0.08, h * 0.35)
            for y in range(int(top), h - 3):
                t = (y - top) / max(1, (h - 3 - top))
                half = (w * 0.32) * math.sin(t * math.pi * 0.9) * (0.7 + 0.3 * r.random())
                for x in range(int(cx - half), int(cx + half) + 1):
                    if 0 <= x < w:
                        core = abs(x - cx) < half * 0.45 and t > 0.35
                        c = (255, 240, 170) if core else ((255, 160, 50) if t > 0.25 else (230, 80, 40))
                        P(d, x, y, c)
        for k in range(3):
            P(d, int(w / 2 + r.uniform(-w / 3, w / 3)), int(r.uniform(0, h * 0.3)), (255, 200, 90))
        out.append(img)
    return out


def brazier_frames():
    out = []
    for f, img in enumerate(fire_frames(10, 12, 4, 77)):
        b, d = canvas(10, 20)
        b.paste(img, (0, 0), img)
        R(d, 1, 11, 8, 13, (90, 90, 96))  # bowl
        d.line((2, 13, 1, 19), fill=(70, 70, 76, 255))
        d.line((7, 13, 8, 19), fill=(70, 70, 76, 255))
        d.line((4, 13, 5, 19), fill=(70, 70, 76, 255))
        out.append(b)
    return out


def smoke():
    img, d = canvas(16, 16)
    r = random.Random(5)
    for k in range(5):
        x, y = r.randint(4, 11), r.randint(4, 11)
        rr = r.randint(3, 5)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, 150))
    G.save(img, OUT, "smoke.png")


def ember():
    img, d = canvas(3, 3)
    P(d, 1, 1, (255, 230, 150))
    P(d, 0, 1, (255, 140, 60), 180)
    P(d, 2, 1, (255, 140, 60), 180)
    P(d, 1, 0, (255, 140, 60), 180)
    P(d, 1, 2, (255, 140, 60), 180)
    G.save(img, OUT, "ember.png")


# ---------------------------------------------------------------- top-down ground decals (for the painted terrain)
def decal_crater():
    w, h = 36, 36
    img, d = canvas(w, h)
    r = random.Random(3)
    for y in range(h):
        for x in range(w):
            dx, dy = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
            rr = math.sqrt(dx * dx + dy * dy) + r.uniform(-0.06, 0.06)
            if rr < 0.55:
                P(d, x, y, (35, 28, 24), 210)
            elif rr < 0.78:
                P(d, x, y, (70, 55, 45), 170)
            elif rr < 0.95 and r.random() < 0.6:
                P(d, x, y, (150, 120, 90), 120)  # thrown-up earth on the rim
    G.save(img, OUT, "decal_crater.png")


def decal_scorch():
    w, h = 40, 40
    img, d = canvas(w, h)
    r = random.Random(9)
    for y in range(h):
        for x in range(w):
            dx, dy = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
            rr = math.sqrt(dx * dx + dy * dy) + r.uniform(-0.15, 0.15)
            if rr < 0.85:
                a = int(200 * (1.0 - rr / 0.85))
                if r.random() < 0.85:
                    P(d, x, y, (20, 16, 14), max(0, a))
    for k in range(6):  # a few embers left in the ash
        P(d, r.randint(14, 25), r.randint(14, 25), (255, 120, 50), 220)
    G.save(img, OUT, "decal_scorch.png")


def decal_mud():
    w, h = 64, 24
    img, d = canvas(w, h)
    r = random.Random(11)
    for track in (6, 16):  # two wheel ruts
        for x in range(w):
            y = track + int(2 * math.sin(x * 0.12))
            for t in range(-1, 2):
                if r.random() < 0.85:
                    P(d, x, y + t, (60, 45, 35), 170)
    for k in range(40):  # trampled hoof and foot prints
        P(d, r.randint(0, w - 1), r.randint(0, h - 1), (70, 52, 40), 130)
    G.save(img, OUT, "decal_mud.png")


def main():
    grass("grass_a", 12, 10, 7, 1)
    grass("grass_b", 16, 15, 10, 2, lean=0.3)
    grass("grass_c", 10, 6, 6, 3)
    grass("grass_d", 14, 12, 9, 4, lean=-0.4)
    reeds("reeds", 5)
    rock("rock_s", 9, 7, 1)
    rock("rock_m", 15, 11, 2)
    rock("rock_l", 24, 18, 3, moss=True)
    rock("boulder", 34, 26, 4, moss=True)
    sword_stuck()
    spear_stuck()
    arrows()
    shield_down()
    helmet()
    skeleton()
    bones()
    banner_torn()
    cart_wreck()
    barrel()
    crate()
    stakes()
    tent_ruin()
    strip(fire_frames(12, 16, 4, 21), "fire")
    strip(fire_frames(20, 26, 4, 31, big=True), "fire_big")
    strip(brazier_frames(), "brazier")
    smoke()
    ember()
    decal_crater()
    decal_scorch()
    decal_mud()
    print("field props: 32 sprites")


if __name__ == "__main__":
    main()
