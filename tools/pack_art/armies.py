"""Per-army pack art inputs: which models stand on an army or boss pack, the army's colours (sampled from its lineup
render), the flag it flies, and the render jobs for its cut-out (lead troop + two behind + flag, or the boss alone)."""
import colorsys
import glob
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw

from scenes import M, ROOT, S, U

sys.path.insert(0, os.path.join(ROOT, "tools"))
import campaign_stages as CS  # noqa: E402


def infos():
    by = {}
    for f in glob.glob(M + "*/_info.json"):
        i = json.load(open(f))
        if "name" in i:
            by[i["name"].lower()] = i
    return by


LIVING = {"humanoid", "cavalry", "chariot", "elephant", "beast", "myth_beast", "myth_cavalry", "myth_spirit", "b85_mech",
          "b85_beast", "pb_beast", "pb_elephant"}


def rows():
    """One row per art id: wave, age number, army model dir, lead + support unit ids, boss unit id (or None)."""
    by = infos()
    out = {}
    for r in CS.campaign():
        i = by[r["army"].lower()]
        tu = [u for u in i["units"] if not u.get("boss")]
        good = [u for u in tu if u.get("type", "humanoid") in LIVING]
        lead = tu[4] if len(tu) > 4 and tu[4] in good else (good or tu)[-1]
        rest = [u["id"] for u in good if u is not lead and u.get("type", "humanoid") == "humanoid"]
        rest += [u["id"] for u in tu if u is not lead and u["id"] not in rest and u.get("type") != "pb_house"]
        lead = lead["id"]
        boss = [u for u in i["units"] if u.get("boss")]
        out[r["art_id"]] = {"wave": r["wave"], "age": r["age_n"], "army": r["army"], "dir": i["id"], "lead": lead, "support": rest[:2],
                            "boss": boss[0]["id"] if (r["boss"] and boss) else None, "boss_name": r["boss"],
                            "boss_type": boss[0].get("type", "humanoid") if boss else ""}
    return out


def palette(dir_):
    """The army's two strongest colours from its lineup render (the backdrop is neutral grey, so the saturated
    pixels are the troops). Skin and leather browns count for little; returns (field, charge) as RGB tuples."""
    im = Image.open(M + dir_ + "/_lineup.jpg").convert("RGB").resize((240, 100))
    bins = [0.0] * 36
    acc = [[0.0, 0.0, 0.0] for _ in range(36)]
    for r, g, b in im.getdata():
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s < 0.3 or v < 0.2:
            continue
        w = s * s * v
        hd = h * 360
        if 8 <= hd <= 40 and v < 0.8:   # skin, leather, wood
            w *= 0.12
        if 40 < hd <= 60:                # gold trim counts less than the army's colour
            w *= 0.5
        k = int(hd / 10) % 36
        bins[k] += w
        for c, x in enumerate((r, g, b)):
            acc[k][c] += x * w
    order = sorted(range(36), key=lambda k: -bins[k])
    if bins[order[0]] <= 0:
        return (150, 40, 40), (236, 200, 110)

    def col(k):
        rgb = [acc[k][c] / bins[k] / 255 for c in range(3)]
        h, s, v = colorsys.rgb_to_hsv(*rgb)
        hd = h * 360
        if 15 <= hd < 32:          # brown -> ochre red
            h, s, v = 10 / 360, max(s, 0.78), max(v, 0.58)
        elif 32 <= hd < 62:        # khaki -> gold
            h, s, v = 42 / 360, max(s, 0.8), max(v, 0.8)
        elif 62 <= hd < 100:       # olive -> green
            h, s, v = 130 / 360, max(s, 0.65), max(v, 0.5)
        return tuple(int(x * 255) for x in colorsys.hsv_to_rgb(h, min(1.0, s * 1.1), min(0.86, max(0.45, v))))

    a = order[0]
    second = next((k for k in order[1:] if bins[k] > bins[a] * 0.12 and min(abs(k - a), 36 - abs(k - a)) >= 6), None)
    field = col(a)
    if second is None:
        charge = (240, 226, 190) if sum(field) < 420 else (40, 30, 30)
    else:
        charge = col(second)
        # the charge must read against the field: push it light or dark
        if abs(sum(charge) - sum(field)) < 160:
            charge = (240, 226, 190) if sum(field) < 420 else (40, 30, 30)
    return field, charge


CHARGES = ["sun", "star", "disc", "chevron", "bars", "lozenge"]


def charge_for(name):
    n = name.lower()
    if any(w in n for w in ("crusader", "templar", "hospitaller", "teutonic", "knight")):
        return "cross"
    return CHARGES[int(hashlib.md5(n.encode()).hexdigest(), 16) % len(CHARGES)]


def flag_image(path, field, charge_col, charge):
    """The cloth printed on a flag: field, a charge, gold edges."""
    W, H = 320, 200
    im = Image.new("RGBA", (W, H), field + (255,))
    d = ImageDraw.Draw(im)
    cx, cy, r = W * 0.42, H * 0.5, H * 0.3
    c = charge_col + (255,)
    if charge == "cross":
        t = r * 0.34
        d.polygon([(cx - t, cy - r), (cx + t, cy - r), (cx + t * 0.5, cy - t), (cx + r, cy - t), (cx + r, cy + t),
                   (cx + t * 0.5, cy + t), (cx + t, cy + r), (cx - t, cy + r), (cx - t * 0.5, cy + t), (cx - r, cy + t),
                   (cx - r, cy - t), (cx - t * 0.5, cy - t)], fill=c)
    elif charge == "sun":
        for k in range(12):
            a = k * math.pi / 6
            d.polygon([(cx + math.cos(a - .14) * r * .6, cy + math.sin(a - .14) * r * .6), (cx + math.cos(a) * r * 1.2, cy + math.sin(a) * r * 1.2),
                       (cx + math.cos(a + .14) * r * .6, cy + math.sin(a + .14) * r * .6)], fill=c)
        d.ellipse([cx - r * .62, cy - r * .62, cx + r * .62, cy + r * .62], fill=c)
    elif charge == "star":
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5
            rr = r * (1.15 if k % 2 == 0 else 0.48)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        d.polygon(pts, fill=c)
    elif charge == "disc":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
        d.ellipse([cx - r * .5, cy - r * .5, cx + r * .5, cy + r * .5], fill=field + (255,))
    elif charge == "chevron":
        d.polygon([(0, H * 0.78), (W * 0.5, H * 0.22), (W, H * 0.78), (W, H), (W * 0.5, H * 0.5), (0, H)], fill=c)
    elif charge == "bars":
        for k in range(3):
            d.rectangle([0, H * (0.18 + k * 0.26), W, H * (0.18 + k * 0.26) + H * 0.1], fill=c)
    else:
        d.polygon([(cx, cy - r * 1.2), (cx + r, cy), (cx, cy + r * 1.2), (cx - r, cy)], fill=c)
    d.rectangle([0, 0, W, 8], fill=(232, 196, 100, 255))
    d.rectangle([0, H - 8, W, H], fill=(232, 196, 100, 255))
    im.save(path)
    return path


def _lights(sid):
    r = S[sid]
    return {k: r[k] for k in ("sky", "suns", "ambient") if k in r}


def army_job(art, R, out, flag, w=480, h=768, samples=28):
    """An army's cut-out on a clear background: the lead troop up front, two troops behind, the army's flag flying
    between them. Lit with its age's sky and sun, framed with its age's camera, so it sits on the age plate where the
    scene's own lead stood."""
    sid = "age_%d" % R["age"]
    d = R["dir"] + "/"
    units = [U(d + R["lead"] + ".glb", 0, 0, -14)]
    for k, t in enumerate(R["support"]):
        units.append(U(d + t + ".glb", (-1.7, 1.9)[k], 2.2 + k * 0.6, -10 + k * 6, ("Walk", "Attack")[k], 6 + k * 9, hero=False))
    j = dict(_lights(sid))
    j.update({"units": units, "props": [], "hills": [], "points": list(S[sid].get("points", [])),
              "pieces": [{"kind": "flag", "x": -1.2, "y": 4.2, "s": 1.0, "pole": 2.7, "w": 1.7, "h": 1.05, "rot": 12,
                          "phase": (art % 7) * 0.9, "image": flag}],
              "ground": {"c": [0.4, 0.4, 0.4], "c2": [0.4, 0.4, 0.4], "catcher": True},
              "cam": dict(S[sid]["cam"]), "w": w, "h": h, "samples": samples, "out": out, "transparent": True})
    j["cam"]["fstop"] = 0
    j["cam"]["fitx"] = 0.62  # a wide lead (a beast, a chariot) is framed by its width, not its height
    return j


def boss_job(R, out, w=480, h=768, samples=32):
    """A boss alone on a clear background, shot from low down: red fire-light from below and in front, a hard white-
    gold rim from behind so the silhouette reads crisp against the burning skyline."""
    d = R["dir"] + "/"
    big = R["boss_type"] not in ("humanoid", "")
    j = {"units": [U(d + R["boss"] + ".glb", 0, 0, -16, "Attack", 10)],
         "pieces": [], "props": [], "hills": [],
                  "sky": {"top": [0.06, 0.02, 0.03], "mid": [0.3, 0.06, 0.04], "mid_at": 0.08, "horizon": [0.5, 0.18, 0.1], "hi": 0.42},
         "ambient": [0.36, 0.26, 0.28, 0.5],
         "suns": [{"az": 150, "el": 24, "energy": 12.0, "color": [1.0, 0.86, 0.62], "soft": 0.6},    # rim from behind, right
                  {"az": -145, "el": 30, "energy": 8.0, "color": [1.0, 0.62, 0.4], "soft": 0.6},     # rim from behind, left
                  {"az": -25, "el": 20, "energy": 2.2, "color": [0.92, 0.88, 0.95]}],               # a cool key so the face reads
         "points": [{"x": 0.6, "y": -2.4, "z": 0.1, "energy": 170 * (2.2 if big else 1.0), "color": [1.0, 0.32, 0.1], "size": 1.0}],
         "cam": {"az": 6, "el": -7, "lens": 26, "fit": 0.84, "fitx": 0.9, "target_z": 0.5, "shift_y": 0.0, "roll": -1, "fstop": 0},
         "w": w, "h": h, "samples": samples, "out": out, "transparent": True}
    return j
