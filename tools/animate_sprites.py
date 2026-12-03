#!/usr/bin/env python3
"""Animate the campaign's single-pose unit art (design/art/wNNN/*.png) into the game's 8-frame strips, moving
whole rows and columns of the drawing (never resampling), so every frame stays the supplied pixels:

  0-1 idle     breathing: the upper body settles a pixel and rises
  2-3 walk     the legs stride apart and back together, the body bobs (beasts: the legs pace, the head nods)
  4   wind-up  the upper body leans back
  5   strike   it lunges forward
  6   hurt     a recoil: leaning back and sinking
  views    side (E; the game mirrors it for W), se and ne three-quarter views (turned from the side view by
           tools/directions.py unless drawn as <unit>_se.png / <unit>_ne.png), front and back (toward / away from the camera, turned the same way unless drawn)
  7   dead     knocked over: the drawing on its back (beasts and chariots collapse in place; the 3D battlefield
           lays this frame flat)

A unit whose folder also has drawn frames (<unit>_f0.png ... <unit>_f7.png) uses those instead.
Frames are square (the game's strip layout), the unit standing at the bottom centre.
Writes assets/gen/campaign/wNNN/<unit>.png and design/art/wNNN/_anim.png (a preview of every strip).
Usage: python3 tools/animate_sprites.py            every stage folder
       python3 tools/animate_sprites.py 3 5        just these waves
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units_rig as R  # noqa: E402
import directions as D  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "design", "art")
OUT = os.path.join(ROOT, "assets", "gen", "campaign")
PAD = 6  # room around the art for leaning, swinging and striding


def art(a):
    """The art's box: top, bottom, left, right (inclusive)."""
    ys, xs = np.where(a[..., 3] > 0)
    return ys.min(), ys.max(), xs.min(), xs.max()


def shift_rows(a, fn, y0=0, y1=None):
    """Shift every row y in [y0, y1] sideways by fn(y) pixels (positive: forward, to the right)."""
    out = a.copy()
    H, W = a.shape[:2]
    y1 = H - 1 if y1 is None else y1
    for y in range(y0, y1 + 1):
        d = int(fn(y))
        if d == 0:
            continue
        out[y] = 0
        if d > 0:
            out[y, d:] = a[y, :W - d]
        else:
            out[y, :W + d] = a[y, -d:]
    return out


def move(a, dx, dy, rows=None):
    """Move a block of rows (all, by default) by dx, dy, leaving the rest."""
    H, W = a.shape[:2]
    y0, y1 = rows if rows else (0, H - 1)
    blk = a[y0:y1 + 1].copy()
    out = a.copy()
    out[y0:y1 + 1] = 0
    for y in range(blk.shape[0]):
        yy = y0 + y + dy
        if not (0 <= yy < H):
            continue
        src = blk[y]
        dst = np.zeros_like(src)
        if dx >= 0:
            dst[dx:] = src[:W - dx] if dx else src
        else:
            dst[:W + dx] = src[-dx:]
        m = dst[..., 3] > 0
        out[yy][m] = dst[m]
    return out


def drop_row(a, y):
    """Remove row y, pulling everything above it down a pixel (the breath out)."""
    out = a.copy()
    out[1:y + 1] = a[0:y]
    out[0] = 0
    return out


def stride(a, hip, cx, k):
    """Legs (rows below the hip): k = +1 the front leg forward and the back leg back, -1 drawn together."""
    out = a.copy()
    H, W = a.shape[:2]
    for y in range(hip, H):
        t = (y - hip + 1) / max(1, H - hip)  # feet move most
        d = int(round(t * 1.5))
        if d == 0:
            continue
        row = a[y]
        new = np.zeros_like(row)
        for x in range(W):
            if row[x, 3] == 0:
                continue
            nx = x + (d if x >= cx else -d) * k
            if 0 <= nx < W:
                new[nx] = row[x]
        out[y] = new
    return out


def quad_pace(a, hip, k):
    """A beast's legs: each leg (found from the feet on the ground) steps as a whole, alternate legs forward and back."""
    out = a.copy()
    H, W = a.shape[:2]
    foot = None
    for y in range(H - 1, hip, -1):
        if a[y, :, 3].any():
            foot = max(hip, y - 2)
            break
    if foot is None:
        return out
    runs = []
    row = a[foot, :, 3] > 0
    x = 0
    while x < W:
        if row[x]:
            s0 = x
            while x < W and row[x]:
                x += 1
            runs.append((s0 - 1, x))  # a pixel of margin either side
        x += 1
    if len(runs) < 2:
        return out
    for y in range(hip, H):
        t = (y - hip + 1) / max(1, H - hip)
        d = int(round(t * 1.5))
        if d == 0:
            continue
        src = a[y]
        new = src.copy()
        for i, (x0, x1) in enumerate(runs):
            new[max(0, x0):x1] = 0
        for i, (x0, x1) in enumerate(runs):
            dd = (d if i % 2 == 0 else -d) * k
            for x in range(max(0, x0), min(W, x1)):
                if src[x, 3] > 0 and 0 <= x + dd < W:
                    new[x + dd] = src[x]
        out[y] = new
    return out


def lean(a, top, hip, px):
    """Lean the upper body: the top of the art moves px pixels, sliding to nothing at the hip."""
    return shift_rows(a, lambda y: round(px * (hip - y) / max(1, hip - top)) if y < hip else 0, 0, hip)


def darken(a, k):
    out = a.copy()
    out[..., :3] = (out[..., :3] * k).astype(np.uint8)
    return out


VEHICLE = ("chariot", "wagon", "cart", "siege", "engine", "tank", "artillery", "cannon", "bombard", "car", "truck",
           "halftrack", "carrier", "battery", "catapult", "ram", "tower", "ship", "boat", "barge")


def frames(img, name="", beast=None):
    """The 8 frames of one unit from its single pose: parts turn about real joints (tools/units_rig.py)."""
    src = np.array(img.convert("RGBA"))
    t0, b0, l0, r0 = art(src)
    src = src[t0:b0 + 1, l0:r0 + 1]
    h, w = src.shape[:2]
    S = max(w, h) + PAD * 2
    base = np.zeros((S, S, 4), np.uint8)
    ox = (S - w) // 2
    oy = S - h
    base[oy:, ox:ox + w] = src
    top, bot = oy, S - 1
    if beast is None:
        beast = w > h * 1.15  # wide units (beasts, chariots, cavalry); a turned view says what its side view is
    F = []
    if not beast:
        hip = top + int(h * 0.6)
        cx = ox + w / 2.0
        upper, pelvis, legs = R.split_humanoid(base, top, bot, hip)

        def pose(up_deg=0.0, up_dx=0, up_dy=0, leg_deg=(0.0, 0.0), all_dy=0):
            parts = []
            for k, (L, hx) in enumerate(legs):
                d = leg_deg[k] if k < len(leg_deg) else 0.0
                parts.append(R.rotsprite(L, (hx, hip + 1), d))
            u = R.shift(R.rotsprite(upper, (cx, hip), up_deg), up_dx, up_dy)
            back = parts[0] if parts else np.zeros_like(base)
            front = parts[1:] if len(parts) > 1 else []
            # the original pixels around the waist sit underneath, so a turning part never opens a gap
            filler = np.zeros_like(base)
            filler[hip - 3:hip + 2] = base[hip - 3:hip + 2]  # the body side of the hip only (no leg ghosts)
            out = R.over(filler, back, pelvis, u, *front)
            out = R.fill_joint(out, base, hip - 4, hip + 4)
            return R.shift(out, 0, all_dy) if all_dy else out

        F.append(base)                                                   # idle
        F.append(pose(up_dy=1))                                          # breathe
        F.append(pose(leg_deg=(-20.0, 20.0)))                            # stride
        F.append(pose(leg_deg=(12.0, -12.0), up_dy=1))                   # passing
        F.append(pose(up_deg=14.0, up_dx=-1, leg_deg=(-6.0, 6.0)))       # wind up: lean back
        F.append(pose(up_deg=-20.0, up_dx=1, leg_deg=(-10.0, 18.0)))     # strike: swing through
        F.append(pose(up_deg=18.0, up_dx=-1, up_dy=1, leg_deg=(8.0, -4.0)))  # hurt: recoil
    else:
        belly = top + int(h * 0.62)
        cx, cy = ox + w / 2.0, top + h * 0.45
        vehicle = any(v in name.lower() for v in VEHICLE)
        body, legs = R.split_beast(base, top, bot, belly, vehicle)
        heavy = not vehicle and len(legs) <= 3  # a thick-legged animal (a bear): a slower, rolling gait
        if heavy:
            # thick legs are short under a deep body: split lower so fur and harness stay on the body
            belly = top + int(h * 0.72)
            body, legs = R.split_beast(base, top, bot, belly, vehicle)
        amp_walk = 10.0 if heavy else 18.0
        nod = 2.5 if heavy else 0.0

        def pose(body_deg=0.0, dx=0, dy=0, phase=0.0, amp=0.0, front_kick=0.0):
            parts = []
            for k, (L, hx) in enumerate(legs):
                d = amp * (1 if (k % 2 == 0) else -1) * phase
                if k == len(legs) - 1:
                    d += front_kick
                parts.append(R.rotsprite(L, (hx, belly), d))
            b2 = R.shift(R.rotsprite(body, (cx, cy), body_deg), dx, dy)
            filler = np.zeros_like(base)
            filler[belly - 2:belly + 1] = base[belly - 2:belly + 1]  # the body side of the joint only (no leg ghosts)
            out = R.over(R.shift(filler, dx, dy), *parts, b2)
            return R.fill_joint(out, R.shift(base, dx, dy), belly - 3 + dy, belly + 5 + dy)

        F.append(base)
        F.append(pose(dy=1))
        F.append(pose(phase=1.0, amp=amp_walk, body_deg=-nod))
        F.append(pose(phase=-1.0, amp=amp_walk, dy=1, body_deg=nod))
        F.append(pose(body_deg=7.0, dx=-1, front_kick=20.0))   # rear up
        F.append(pose(body_deg=-6.0, dx=2, front_kick=-10.0))  # lunge
        F.append(pose(body_deg=5.0, dx=-2, dy=1))              # recoil
        F.append(darken(R.shift(base, 0, 1), 0.85))            # collapse in place (laid flat by the battlefield)
        return F, S
    # dead: knocked onto its back, head to the left
    dead = Image.fromarray(darken(src, 0.92), "RGBA").rotate(90, expand=True)
    d = np.zeros((S, S, 4), np.uint8)
    dw, dh = dead.size
    if dw > S or dh > S:
        dead = dead.crop((max(0, (dw - S) // 2), 0, max(0, (dw - S) // 2) + min(dw, S), min(dh, S)))
        dw, dh = dead.size
    d[S - dh:, (S - dw) // 2:(S - dw) // 2 + dw] = np.array(dead)
    F.append(d)
    return F, S


def drawn_frames(folder, name):
    paths = [os.path.join(folder, "%s_f%d.png" % (name, k)) for k in range(8)]
    if all(os.path.exists(p) for p in paths):
        ims = [np.array(Image.open(p).convert("RGBA")) for p in paths]
        S = max(max(i.shape[:2]) for i in ims)
        out = []
        for i in ims:
            c = np.zeros((S, S, 4), np.uint8)
            c[S - i.shape[0]:, (S - i.shape[1]) // 2:(S - i.shape[1]) // 2 + i.shape[1]] = i
            out.append(c)
        return out, S
    return None


def stage(wave):
    folder = os.path.join(ART, "w%03d" % wave)
    meta = json.load(open(os.path.join(folder, "sprites.json")))
    od = os.path.join(OUT, "w%03d" % wave)
    os.makedirs(od, exist_ok=True)
    strips = []
    units = []
    for sp in meta["sprites"]:
        name = sp["name"]
        views = []
        # the side view, then the front and back views when drawn (each animated the same way)
        side_img = Image.open(os.path.join(folder, name + ".png")).convert("RGBA")
        sa = D.crop(np.array(side_img))
        kind = "humanoid"
        if sa.shape[1] > sa.shape[0] * 1.15:
            kind = "vehicle" if any(k in (sp["unit"] + " " + name).lower() for k in VEHICLE) else "beast"
        for v, nm in (("side", name), ("se", name + "_se"), ("ne", name + "_ne"), ("front", name + "_front"),
                      ("back", name + "_back")):
            got = drawn_frames(folder, nm)
            if os.path.exists(os.path.join(folder, nm + ".png")):
                pose_img = Image.open(os.path.join(folder, nm + ".png"))
            elif not got:
                # turned from the side view (tools/directions.py), unless drawn: the three-quarter views, and toward
                # (front) and away from (back) the camera
                a = D.crop(np.array(side_img))
                pose_img = Image.fromarray({"se": lambda x: D.se(x, kind), "ne": lambda x: D.ne(x, kind), "front": lambda x: D.front(x, kind),
                                            "back": lambda x: D.back(x, kind)}[v](a), "RGBA")
            F, S = got if got else frames(pose_img, sp["unit"] + " " + name, beast=kind != "humanoid")
            if not got:
                F = [R.drop_specks(f, 4 if S < 40 else 10) for f in F]
            strip = np.concatenate(F, axis=1)
            Image.fromarray(strip, "RGBA").save(os.path.join(od, nm + ".png"))
            views.append(v)
            strips.append((sp["unit"] + ("" if v == "side" else " (%s)" % v), strip))
            if v == "side":
                side_S = S
        units.append({"name": name, "unit": sp["unit"], "frame": side_S, "art_h": sp.get("art_h", side_S),
                      "views": views})
    with open(os.path.join(od, "units.json"), "w") as f:
        json.dump({"wave": wave, "units": units}, f, indent=1)
    # preview: each strip at 3x on a ground colour
    k = 3
    Wd = max(s.shape[1] for _, s in strips) * k + 20
    Hd = sum(s.shape[0] * k + 8 for _, s in strips) + 12
    prev = Image.new("RGBA", (Wd, Hd), (200, 196, 186, 255))
    y = 6
    for _, s in strips:
        im = Image.fromarray(s, "RGBA")
        prev.alpha_composite(im.resize((im.width * k, im.height * k), Image.NEAREST), (10, y))
        y += im.height * k + 8
    prev.save(os.path.join(folder, "_anim.png"))
    return len(units)


def main():
    waves = [int(a) for a in sys.argv[1:]] or sorted(int(d[1:]) for d in os.listdir(ART)
                                                       if d.startswith("w") and d[1:].isdigit()
                                                       and os.path.exists(os.path.join(ART, d, "sprites.json")))
    for w in waves:
        print("wave %d: %d units animated" % (w, stage(w)))


if __name__ == "__main__":
    main()
