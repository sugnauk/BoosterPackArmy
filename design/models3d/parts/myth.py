"""The Age of Myth's bodies and arcane gear for the player's troops (prefix pb_), in the kit's language: chamfered
blocks, one palette colour a face, one bone a part, the house rhythm of kit.beats.

Builders ("type": ...):
  pb_flyer     a winged beast: kind "wyvern" (two legs, membrane wings), "dragon" (four legs, membrane wings, horns,
               u["crown"] for a horned crown, u["breath"] for fire), "eagle" (feathered wings, beak, talons). Coat
               colours: coat, coat2 (back / plates), belly, wing, wing2 (spars / feather tips), horn, eye. A rider:
               u["rider"] (humanoid overrides, mounted on the back) with u["saddle"] (the house caparison: a cloth in
               saddle colour, polished trim, the plaque on both flanks). Hovers: Walk is two wing beats a loop with the
               body bobbing on the downstroke, Idle a slow beat, Attack rears back with the wings high and dives in
               (neck and talons striking; fire from the jaws with "breath"). Part animation "pb_flyer".
  pb_beast     a kit quadruped (u["beast"] spec; QUADS adds "wolf") in the house caparison: cloth, collar and
               harness (u["harness"] colour, studded), the plaque on both flanks.
  pb_handler   a hunter on foot with a hound at heel (u["hound"] = quadruped spec, small wolf by default).
  pb_elephant  the kit war elephant re-coated as a woolly mammoth: shaggy fur skirts, a domed hairy head, long
               curling tusks (u["tusk"]), howdah and crew as kit.elephant.

Gear: pb_mage_hat (helmet: wide brim, tall bent cone, band), pb_reptile (helmet: a dragonkin's snout, horns and
frills over the head; give the unit a scaly skin colour), pb_tail (a reptile tail from the hips), pb_wand (short wand,
glowing tip), pb_fireball (a fireball in the right hand that flies on the throw), pb_rune_circle (a floating ring of
runes before the chest), pb_orbit_stones (rune stones circling both hands), pb_ice_staff (a staff crowned with ice
shards and a frost orb). Emblem: pb_runes (glowing runes round the house plaque).
"""
import math
from mathutils import Vector
import kit
from kit import Pose, beats, env, ease_out, impact, solve, shade, T, euler, ANTIC, IMPACT, FOLLOW
from parts import player as house

TAU = 2 * math.pi

PALETTE_EXTRA = {
    "pb_wyvern": "#4f8a3a", "pb_wyvern_dark": "#2f5a24", "pb_wyvern_belly": "#c9c27a",
    "pb_dragon": "#2a2630", "pb_dragon_dark": "#17141b", "pb_dragon_gold": "#d6a531",
    "pb_eagle": "#b0782e", "pb_eagle_dark": "#6e4a1c", "pb_eagle_head": "#f0e6cc", "pb_beak": "#f0b532",
    "pb_wolf": "#8c8a86", "pb_wolf_dark": "#55534f", "pb_wolf_light": "#c9c4b8",
    "pb_mammoth": "#6a4428", "pb_mammoth_dark": "#43291a",
    "pb_scale": "#5f8f4a", "pb_scale_dark": "#3c5f2e",
    "pb_robe_violet": "#5b3a8c", "pb_robe_red": "#a02a24", "pb_robe_white": "#e9ecef", "pb_robe_grey": "#8d8f93",
    "pb_robe_green": "#4c6b38", "pb_ice": "#bfe8f6",
}
SHADE_EXTRA = {"pb_wyvern": "pb_wyvern_dark", "pb_wyvern_dark": "black", "pb_dragon": "pb_dragon_dark",
               "pb_dragon_dark": "black", "pb_dragon_gold": "bronze", "pb_eagle": "pb_eagle_dark",
               "pb_eagle_dark": "black", "pb_eagle_head": "linen", "pb_wolf": "pb_wolf_dark",
               "pb_wolf_dark": "black", "pb_wolf_light": "pb_wolf", "pb_mammoth": "pb_mammoth_dark",
               "pb_mammoth_dark": "black", "pb_scale": "pb_scale_dark", "pb_scale_dark": "black",
               "pb_robe_violet": "purple", "pb_robe_red": "red_dark", "pb_robe_white": "linen",
               "pb_robe_grey": "iron_dark", "pb_robe_green": "tunic_green", "pb_ice": "glow_cyan"}

kit.QUADS["wolf"] = dict(
    body_c=(0, 0, 0.36), body=(0.17, 0.46, 0.17), chest=((0, -0.17, 0.39), (0.19, 0.17, 0.21)),
    rump=((0, 0.16, 0.36), (0.16, 0.15, 0.16)), leg_x=0.06, leg_yf=-0.17, leg_yb=0.17, hip_z=0.31, knee_z=0.16,
    leg_r=0.03, foot="paw", neck=((0, -0.2, 0.43), (0, -0.3, 0.5), 0.065, 0.055), head_dir=(0, -1, -0.25),
    head_len=0.2, head_w=0.1, tail=((0, 0.24, 0.42), (0, 0.44, 0.3)), coat="pb_wolf", mane="pb_wolf_dark",
    muzzle="pb_wolf_light", ears=True)


def slab(k, pts, thick, color, bone):
    """A thin plate through the 3D outline pts (roughly planar), thickened along Z."""
    n = len(pts)
    P = [Vector(p) for p in pts]
    verts = [p - Vector((0, 0, thick / 2)) for p in P] + [p + Vector((0, 0, thick / 2)) for p in P]
    faces = [list(range(n))[::-1], [n + i for i in range(n)]]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    k.add(verts, faces, color, bone)


# ---- the flyer ------------------------------------------------------------------------------
FLYERS = {  # kind -> body proportions (unit space at scale 1.0)
    "wyvern": dict(bc=(0, 0.02, 0.74), body=(0.3, 0.62, 0.3), legs=2, neck=((0, -0.28, 0.82), (0, -0.44, 0.98),
                   (0, -0.56, 1.08)), head_len=0.26, tail=((0, 0.3, 0.74), (0, 0.56, 0.66), (0, 0.84, 0.6),
                   (0, 1.08, 0.6)), wing=((0.14, -0.1, 0.9), (0.6, 0.0, 1.02), (1.02, 0.18, 1.06)), span=1.0),
    "dragon": dict(bc=(0, 0.02, 0.72), body=(0.42, 0.78, 0.38), legs=4, neck=((0, -0.36, 0.84), (0, -0.56, 1.02),
                   (0, -0.7, 1.12)), head_len=0.32, tail=((0, 0.38, 0.72), (0, 0.7, 0.62), (0, 1.02, 0.54),
                   (0, 1.32, 0.5)), wing=((0.18, -0.14, 0.94), (0.68, 0.0, 1.1), (1.15, 0.22, 1.14)), span=1.0),
    "eagle": dict(bc=(0, 0.0, 0.74), body=(0.32, 0.56, 0.32), legs=2, neck=((0, -0.26, 0.86), (0, -0.34, 0.96),
                  (0, -0.42, 1.02)), head_len=0.18, tail=((0, 0.28, 0.76), (0, 0.42, 0.72), (0, 0.52, 0.7),
                  (0, 0.6, 0.7)), wing=((0.15, -0.08, 0.9), (0.6, 0.02, 1.0), (1.05, 0.14, 1.04)), span=1.0),
}


def _wing(k, s, sx, u, kind):
    sh, el, tp = (Vector((sx * p[0], p[1], p[2])) for p in s["wing"])
    W, Wt = "wing." + ("L" if sx > 0 else "R"), "wingtip." + ("L" if sx > 0 else "R")
    k.bone(W, sh, el, "body")
    k.bone(Wt, el, tp, W)
    col, col2 = u.get("wing", u.get("coat")), u.get("wing2", shade(u.get("coat")))
    if kind == "eagle":  # a broad feathered wing, the primaries splayed at the tip
        inner = [sh, el, el + Vector((0, 0.34, -0.02)), sh + Vector((0, 0.3, -0.04))]
        slab(k, inner, 0.05, col, W)
        outer = [el, tp, tp + Vector((sx * 0.02, 0.2, -0.02)), el + Vector((0, 0.34, -0.02))]
        slab(k, outer, 0.035, col, Wt)
        for i in range(5):  # feather tips along the trailing edge
            f = i / 4
            p = el.lerp(tp, f) + Vector((0, 0.3 - 0.1 * f, -0.02))
            k.box(p + Vector((sx * 0.02, 0.06, 0)), (0.07, 0.16, 0.02), col2, Wt, rot=(0, 0, sx * (10 + 8 * i)))
        for i in range(3):
            p = sh.lerp(el, 0.2 + 0.3 * i) + Vector((0, 0.32, -0.04))
            k.box(p + Vector((0, 0.05, 0)), (0.12, 0.12, 0.025), col2, W)
        k.cyl(sh, el, 0.05, 0.04, 6, col, W)
        return
    # membrane wing: an arm (two bones) with finger spars, the membrane between them
    bone_c = u.get("coat2", shade(u["coat"]))
    k.cyl(sh, el, 0.04, 0.032, 6, bone_c, W)
    k.cyl(el, tp, 0.03, 0.012, 6, bone_c, Wt)
    k.ico(el, 0.04, bone_c, Wt)
    k.cyl(tp, tp + Vector((sx * 0.04, -0.06, 0.02)), 0.018, 0.0, 4, u.get("horn", "bone"), Wt)  # the thumb claw
    trail = [Vector((sx * 0.92, 0.42, 0.98)), Vector((sx * 0.62, 0.38, 0.92)), Vector((sx * 0.36, 0.36, 0.86)),
             Vector((sx * 0.14, 0.24, 0.84))]
    m = s.get("span", 1.0)
    trail = [Vector((p.x * m, p.y * m, p.z)) for p in trail]
    slab(k, [sh, el, trail[1], trail[2], trail[3]], 0.016, col, W)
    slab(k, [el, tp, trail[0], trail[1]], 0.016, col, Wt)
    for p in (trail[0], trail[1]):  # the finger spars
        k.cyl(el, p, 0.014, 0.008, 4, col2, Wt)


def flyer(u):
    kind = u.get("kind", "wyvern")
    s = FLYERS[kind]
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    coat, coat2 = u["coat"], u.get("coat2", shade(u["coat"]))
    belly = u.get("belly", coat2)
    bc = Vector(s["bc"])
    bx, by, bz = s["body"]
    k.bone("body", bc + Vector((0, 0.2, 0)), bc + Vector((0, -0.2, 0)), "root")
    k.chamfer(bc, s["body"], coat, "body", bevel=0.3, taper=(0.85, 0.9))
    k.chamfer(bc + Vector((0, -by * 0.32, 0.02)), (bx * 1.05, by * 0.36, bz * 1.05), coat, "body", bevel=0.35)
    k.chamfer(bc + Vector((0, 0, -bz * 0.38)), (bx * 0.8, by * 0.8, bz * 0.3), belly, "body", bevel=0.3)
    if kind != "eagle":
        for i in range(5):  # dorsal spines / ridge plates
            y = bc.y - by * 0.35 + by * 0.18 * i
            k.box((0, y, bc.z + bz * 0.52), (0.03, 0.06, 0.07), coat2, "body", taper=(0.3, 0.5))
    else:
        for i in range(3):  # layered back feathers
            k.box((0, bc.y - 0.1 + i * 0.12, bc.z + bz * 0.5), (bx * 0.9, 0.12, 0.03), coat2 if i % 2 else coat,
                  "body", rot=(-8, 0, 0))
    # neck and head
    n0, n1, n2 = (Vector(p) for p in s["neck"])
    k.bone("neck", n0, n1, "body")
    k.bone("neck2", n1, n2, "neck")
    r = 0.09 if kind != "dragon" else 0.12
    k.cyl(n0, n1, r * 1.1, r, 8, coat, "neck")
    k.cyl(n1, n2, r, r * 0.9, 8, coat, "neck2")
    if kind != "eagle":
        for a, b, bn in ((n0, n1, "neck"), (n1, n2, "neck2")):
            k.box(a.lerp(b, 0.5) + Vector((0, 0.03, r * 0.9)), (0.025, 0.05, 0.06), coat2, bn, taper=(0.3, 0.5))
    L = s["head_len"]
    hd = Vector((0, -1, -0.12)).normalized()
    hc = n2 + hd * L * 0.45
    k.bone("head", n2, n2 + hd * L, "neck2")
    eye = u.get("eye", "glow_gold")
    if kind == "eagle":
        k.chamfer(hc + Vector((0, 0.03, 0.02)), (0.15, 0.17, 0.15), u.get("head_color", "pb_eagle_head"), "head",
                  bevel=0.35)
        beak = u.get("beak", "pb_beak")
        k.box(hc + Vector((0, -0.1, 0.0)), (0.07, 0.09, 0.07), beak, "head", taper=(0.7, 0.7))
        k.box(hc + Vector((0, -0.155, -0.03)), (0.04, 0.04, 0.07), beak, "head", taper=(0.5, 0.4), rot=(25, 0, 0))
        for sx in (-1, 1):
            k.box(hc + Vector((sx * 0.072, -0.04, 0.04)), (0.012, 0.03, 0.025), "black", "head")
            k.box(hc + Vector((sx * 0.06, -0.035, 0.065)), (0.03, 0.05, 0.012), shade(beak), "head")  # brow
    else:
        hw = 0.15 if kind == "wyvern" else 0.2
        k.chamfer(hc, (hw, L * 0.7, hw * 0.85), coat, "head", bevel=0.3)
        k.chamfer(hc + Vector((0, -L * 0.42, -0.02)), (hw * 0.75, L * 0.5, hw * 0.5), coat, "head", bevel=0.3,
                  taper=(0.8, 0.8))
        k.box(hc + Vector((0, -L * 0.42, -hw * 0.32)), (hw * 0.7, L * 0.48, 0.03), "red_dark", "head")  # the mouth
        for sx in (-1, 1):
            for i in range(3):
                k.box(hc + Vector((sx * hw * 0.3, -L * (0.25 + 0.12 * i), -hw * 0.3)), (0.012, 0.012, 0.03),
                      "teeth", "head", taper=(0.3, 0.3), rot=(180, 0, 0))
            k.box(hc + Vector((sx * hw * 0.5, -L * 0.1, hw * 0.2)), (0.012, 0.04, 0.025), eye, "head")
            horn = u.get("horn", "bone")
            k.cyl(hc + Vector((sx * hw * 0.32, L * 0.15, hw * 0.35)),
                  hc + Vector((sx * hw * 0.55, L * 0.75, hw * 0.75)), 0.025 if kind == "wyvern" else 0.035, 0.0, 5,
                  horn, "head")
            if u.get("crown"):  # a horned crown: a ring of horns swept back
                for j in range(3):
                    a = 0.25 + 0.25 * j
                    k.cyl(hc + Vector((sx * hw * (0.2 + 0.1 * j), L * (0.1 - 0.15 * j), hw * 0.38)),
                          hc + Vector((sx * hw * (0.45 + 0.15 * j), L * (0.45 - 0.1 * j), hw * (0.9 + a))),
                          0.022, 0.0, 4, horn, "head")
            k.box(hc + Vector((sx * hw * 0.55, L * 0.15, -0.02)), (0.02, 0.08, 0.07), coat2, "head",
                  taper=(0.5, 1), rot=(0, sx * 20, 0))  # the frill
        if u.get("crown"):
            k.cyl(hc + Vector((0, 0.03, hw * 0.4)), hc + Vector((0, 0.03, hw * 0.48)), hw * 0.5, hw * 0.45, 8,
                  u.get("crown_color", "player_metal"), "head")
        if u.get("breath"):  # the fire, scaled from nothing when it breathes
            fp = hc + Vector((0, -L * 0.7, -0.03))
            k.bone("flash", fp, fp + hd * 0.05, "head")
            k.leaf(fp, hd + Vector((0, 0, -0.25)), 1.0, 0.18, 0.15, "glow_orange", "flash", mid=0.7)
            k.leaf(fp, hd + Vector((0, 0, -0.25)), 0.7, 0.1, 0.09, "glow_gold", "flash", mid=0.55)
            k.ico(fp + (hd + Vector((0, 0, -0.25))).normalized() * 0.95, 0.16, "glow_red", "flash")
            k.scaled.add("flash")
    # tail
    tp = [Vector(p) for p in s["tail"]]
    names = ["tail", "tail2", "tail3"]
    for i in range(3):
        k.bone(names[i], tp[i], tp[i + 1], "body" if i == 0 else names[i - 1])
        if kind == "eagle":
            for j, ang in enumerate((-30, -12, 0, 12, 30)):  # the tail fan
                if i == 2:
                    d = Vector((math.sin(math.radians(ang)), math.cos(math.radians(ang)), 0))
                    k.box(tp[i] + d * 0.1, (0.07, 0.2, 0.02), u.get("wing2", coat2) if j % 2 else coat, names[i],
                          rot=(0, 0, -ang))
            if i < 2:
                k.cyl(tp[i], tp[i + 1], 0.09, 0.07, 6, coat, names[i])
            continue
        k.cyl(tp[i], tp[i + 1], 0.08 * (1 - 0.3 * i) * (1.3 if kind == "dragon" else 1.0),
              0.06 * (1 - 0.35 * i) * (1.3 if kind == "dragon" else 1.0), 7, coat, names[i])
        k.box(tp[i].lerp(tp[i + 1], 0.5) + Vector((0, 0, 0.06 * (1 - 0.3 * i))), (0.02, 0.05, 0.05), coat2,
              names[i], taper=(0.3, 0.5))
    if kind != "eagle":  # the tail blade
        k.leaf(tp[3] - (tp[3] - tp[2]).normalized() * 0.04, (tp[3] - tp[2]).normalized(), 0.16, 0.07, 0.015,
               coat2, "tail3", side=Vector((1, 0, 0)))
    # wings
    for sx in (1, -1):
        _wing(k, s, sx, {**u, "coat": coat, "coat2": coat2}, kind)
    # legs (dangling while it flies)
    legs = []
    spots = [("B", 0.2)] + ([("F", -0.24)] if s["legs"] == 4 else [])
    for fb, y in spots:
        for sx in (1, -1):
            n = f"leg.{fb}{'L' if sx > 0 else 'R'}"
            hip = Vector((sx * bx * 0.42, bc.y + y * by / 0.62, bc.z - 0.05))
            knee = hip + Vector((sx * 0.03, -0.12 if fb == "B" else -0.06, -0.16))
            foot = knee + Vector((0, 0.1 if fb == "B" else 0.04, -0.2))
            k.bone(n, hip, knee, "body")
            k.bone(n + ".low", knee, foot, n)
            leg_c = u.get("leg", coat)
            k.cyl(hip + Vector((0, 0, 0.04)), knee, 0.065 if kind != "dragon" else 0.08, 0.045, 7, leg_c, n)
            k.cyl(knee, foot, 0.04, 0.032, 6, u.get("shank", leg_c), n + ".low")
            k.ico(knee, 0.045, leg_c, n + ".low")
            claw = u.get("claw", "claw")
            for cx in (-0.03, 0.0, 0.03):
                k.cyl(foot, foot + Vector((cx, -0.07, -0.03)), 0.014, 0.0, 4, claw, n + ".low")
            k.cyl(foot, foot + Vector((0, 0.05, -0.03)), 0.012, 0.0, 4, claw, n + ".low")
            legs.append(n)
    # rider and the house caparison
    top = bc.z + bz * 0.5
    if u.get("saddle"):
        cl = u["saddle"]
        drop = bz * 0.75
        k.box((0, bc.y + 0.02, top + 0.01), (bx * 0.85, 0.3, 0.03), cl, "body")
        for sx in (-1, 1):
            k.box((sx * (bx / 2 + 0.012), bc.y + 0.02, top - drop / 2), (0.016, 0.3, drop), cl, "body")
            k.box((sx * (bx / 2 + 0.02), bc.y + 0.02, top - drop), (0.02, 0.32, 0.025), "player_metal", "body")
            house.plaque(k, (sx * (bx / 2 + 0.026), bc.y + 0.02, top - drop * 0.45), (0, -sx, 0), (0, 0, 1),
                         (sx, 0, 0), 0.07, "body")
        if u.get("rider"):
            k.box((0, bc.y + 0.0, top + 0.04), (0.17, 0.2, 0.04), "leather", "body")
    if not u.get("rider") and u.get("collar_plaque", True):  # unridden: a polished collar, the plaque on its breast
        k.cyl(n0 + (n1 - n0) * 0.15, n0 + (n1 - n0) * 0.4, r * 1.25, r * 1.2, 8, "player_metal", "neck")
        house.plaque(k, n0 + Vector((0, -r * 1.3, -0.04)), (-1, 0, 0), (0, 0.3, 1), (0, -1, 0.3), 0.08, "neck")
    if u.get("rider"):
        ru = {kk: v for kk, v in u.items() if kk not in ("rider", "type", "kind", "scale", "coat", "coat2", "wing",
                                                         "wing2", "belly", "saddle", "horn", "eye", "leg", "claw",
                                                         "breath", "crown", "name", "role")}
        ru.update(u["rider"])
        ru.setdefault("pose", "ride")
        ru.setdefault("skirt_bottom", 0.33)
        kit.humanoid(ru, k, M0=T((0, bc.y + 0.02, top + 0.035 - 0.37)), prefix="rider_", parent="body",
                     mounted=True)
    k.parts.append({"kind": "pb_flyer", "prefix": "", "legs": legs, "breath": bool(u.get("breath")),
                    "eagle": kind == "eagle", "phase": u.get("anim_phase", 0.0), "heavy": kind == "dragon"})
    return k


@kit.part_anim("pb_flyer")
def flyer_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    s = math.sin
    beats_n = 1 if clip == "Idle" else 2
    amp = 0.6 if clip == "Idle" else 1.0
    if c["heavy"]:
        amp *= 0.8
    f = beats_n * a
    if clip != "Attack":  # hovering: wings beat, the body rides up on the downstroke, neck and tail trail
        P.R("wing.L", y=-32 * amp * s(f))
        P.R("wing.R", y=32 * amp * s(f))
        P.R("wingtip.L", y=-22 * amp * s(f - 0.7))
        P.R("wingtip.R", y=22 * amp * s(f - 0.7))
        P.R("body", x=2 * amp * s(f + 0.4), tr=(0, 0, 0.035 * amp * s(f + math.pi * 0.5)))
        P.R("neck", x=-3 * amp * s(f - 0.3))
        P.R("neck2", x=-3 * amp * s(f - 0.6))
        P.R("head", x=4 * amp * s(f - 0.9), z=4 * s(a))
        for i, n in enumerate(("tail", "tail2", "tail3")):
            P.R(n, x=4 * amp * s(f - 0.8 - i * 0.5), z=7 * s(a - 0.6 - i * 0.6))
        for n in c["legs"]:
            P.R(n, x=6 * amp * s(f - 1.0))
            P.R(n + ".low", x=-8 * amp * s(f - 1.3))
        if c["breath"]:
            P.scale("flash", 0.0)
        return solve(P, c["prefix"])
    w, k_ = beats(t)
    j = impact(t)
    flap = s(TAU * t)  # one beat through the strike
    P.R("body", x=-16 * w + 12 * k_, tr=(0, -0.22 * k_, 0.06 * w - 0.06 * k_ - 0.02 * j))
    P.R("wing.L", y=-55 * w + 35 * k_ - 8 * flap)
    P.R("wing.R", y=55 * w - 35 * k_ + 8 * flap)
    P.R("wingtip.L", y=-25 * w + 30 * k_)
    P.R("wingtip.R", y=25 * w - 30 * k_)
    P.R("neck", x=-22 * w + 26 * k_)
    P.R("neck2", x=-14 * w + 16 * k_)
    P.R("head", x=-12 * w + (6 if c["breath"] else 18) * k_)
    for i, n in enumerate(("tail", "tail2", "tail3")):
        P.R(n, x=8 * w - 6 * k_, z=10 * s(TAU * t - i * 0.6))
    for n in c["legs"]:  # talons thrown forward into the strike
        P.R(n, x=(18 * w - (55 if c["eagle"] else 30) * k_))
        P.R(n + ".low", x=-20 * w + 10 * k_)
    if c["breath"]:
        P.scale("flash", max(0.0, env(t, [(0, 0), (IMPACT - 0.03, 0), (IMPACT + 0.04, 1, ease_out), (0.82, 0.9),
                                            (0.93, 0.0)])))
    return solve(P, c["prefix"])


# ---- beasts in the house caparison ---------------------------------------------------------
def _caparison(k, q, M0, u, prefix):
    old = k.prefix
    k.prefix = prefix
    bc = Vector(q["body_c"])
    bw, bl, bh = q["body"]
    top = bc.z + bh / 2
    h = u.get("harness")
    if h:  # an iron-studded harness: girth and breast straps
        for y in (bc.y - bl * 0.2, bc.y + bl * 0.15):
            k.box(M0 @ Vector((0, y, bc.z)), (bw + 0.03, 0.05, bh + 0.03), h, "body")
            for sx in (-1, 1):
                for z in (bc.z - bh * 0.25, bc.z + bh * 0.2):
                    k.stud(M0 @ Vector((sx * (bw / 2 + 0.017), y, z)), 0.018, "player_metal", "body", n=(sx, 0, 0))
        k.box(M0 @ Vector((0, bc.y - bl * 0.5 - 0.03, bc.z + bh * 0.1)), (bw * 0.9, 0.04, 0.06), h, "body")
    for sx in (-1, 1):
        house.plaque(k, M0 @ Vector((sx * (bw / 2 + 0.03), bc.y + 0.02, bc.z + bh * 0.05)), (0, -sx, 0), (0, 0, 1),
                     (sx, 0, 0), u.get("plaque_r", 0.075), "body")
    k.prefix = old


def beast(u):
    k = kit.Kit(u.get("scale", 1.35))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    spec = u["beast"]
    kit.quadruped(k, spec, prefix="", parent="root", tack=u.get("tack"))
    _caparison(k, {**kit.QUADS[spec["kind"]], **spec}, kit.I4, u, "")
    return k


def handler(u):
    """A hunter on foot with his hound at heel (both animate: the man marches, the hound trots and lunges)."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    hu = {kk: v for kk, v in u.items() if kk not in ("hound", "hound_tack", "type", "scale", "name", "role")}
    kit.humanoid(hu, k, M0=T((0.1, 0.08, 0)), prefix="c1_", parent="root")
    hs = {"kind": "wolf", "phase": 0.25, **u.get("hound", {})}
    M = T((-0.24, -0.22, 0)) @ kit.Matrix.Diagonal((0.85, 0.85, 0.85, 1))
    kit.quadruped(k, hs, prefix="h_", M0=M, parent="@root", tack=u.get("hound_tack", {"collar": "player_pri",
                                                                                      "collar_spikes": "player_metal"}))
    return k


def mammoth(u):
    k = kit.elephant(u)
    q = {**kit.QUADS["elephant"], **u.get("beast", {})}
    old = k.prefix
    k.prefix = "beast_"
    fur, fd = u.get("fur", "pb_mammoth"), u.get("fur_dark", "pb_mammoth_dark")
    bc = Vector(q["body_c"])
    bw, bl, bh = q["body"]
    for sx in (-1, 1):  # shaggy skirts down the flanks
        for i in range(6):
            y = bc.y - bl * 0.45 + bl * 0.18 * i
            k.box((sx * (bw / 2 + 0.03), y, bc.z - bh * 0.32), (0.05, 0.19, 0.34), fur if i % 2 else fd, "body",
                  taper=(1, 0.7))
    for i in range(4):  # the high domed shoulders' mane
        k.box((0, bc.y - bl * 0.35 + i * 0.12, bc.z + bh * 0.52), (bw * 0.7, 0.14, 0.1), fd, "body", taper=(0.7, 1))
    n1 = Vector(q["neck"][1])
    hc = n1 + Vector((0, -0.17, 0.02))
    k.chamfer(hc + Vector((0, 0.02, 0.3)), (0.34, 0.3, 0.2), fd, "head", bevel=0.4)  # the hairy dome
    tusk = u.get("tusk", "ivory")
    for sx in (-1, 1):  # long tusks sweeping down, out and up
        p0 = hc + Vector((sx * 0.1, -0.18, -0.16))
        pts = [p0, p0 + Vector((sx * 0.06, -0.18, -0.2)), p0 + Vector((sx * 0.16, -0.38, -0.18)),
               p0 + Vector((sx * 0.14, -0.52, 0.04)), p0 + Vector((sx * 0.04, -0.52, 0.22))]
        for i in range(4):
            k.cyl(pts[i], pts[i + 1], 0.045 - i * 0.009, 0.036 - i * 0.009 if i < 3 else 0.0, 6, tusk, "head")
    k.prefix = old
    return k


kit.BUILDERS.update({"pb_flyer": flyer, "pb_beast": beast, "pb_handler": handler, "pb_elephant": mammoth})


# ---- arcane gear --------------------------------------------------------------------------
@kit.helmet("pb_mage_hat")
def h_mage_hat(k, u):
    c = u.get("helmet_color", "pb_robe_violet")
    k.cyl((0, 0.01, 0.9), (0, 0.01, 0.93), 0.2, 0.19, 12, c, "head")
    k.cyl((0, 0.01, 0.93), (0, 0.03, 1.1), 0.13, 0.08, 10, c, "head")
    k.cyl((0, 0.03, 1.1), (0, 0.1, 1.25), 0.08, 0.0, 8, c, "head")
    k.cyl((0, 0.01, 0.93), (0, 0.01, 0.965), 0.132, 0.128, 10, u.get("helmet_trim", "player_metal"), "head")
    k.stud((0, -0.12, 0.95), 0.02, u.get("hat_jewel", "glow_gold"), "head")
    u["plume_at"] = u.get("plume_at", (0.09, 0.04, 0.97))


@kit.helmet("pb_reptile")
def h_reptile(k, u):
    """A dragonkin's head over the kit head (skin = scale colour): snout, horns swept back, frills, a crest."""
    sk = u.get("skin", "pb_scale")
    k.chamfer((0, -0.17, 0.79), (0.15, 0.17, 0.11), sk, "head", bevel=0.3, taper=(0.8, 0.8))  # the snout
    k.box((0, -0.2, 0.745), (0.13, 0.14, 0.02), "red_dark", "head")
    for sx in (-1, 1):
        k.box((sx * 0.04, -0.25, 0.81), (0.015, 0.015, 0.012), "black", "head")  # nostrils
        k.cyl((sx * 0.08, 0.02, 0.92), (sx * 0.12, 0.16, 1.02), 0.025, 0.0, 5, u.get("horn", "bone"), "head")
        k.box((sx * 0.125, 0.04, 0.82), (0.02, 0.09, 0.1), shade(sk), "head", taper=(0.5, 1), rot=(0, sx * 25, 0))
        k.box((sx * 0.05, -0.1, 0.885), (0.03, 0.025, 0.018), u.get("eye", "glow_gold"), "head")
    for i in range(3):
        k.box((0, 0.02 + i * 0.05, 0.96 - i * 0.03), (0.02, 0.05, 0.06), shade(sk), "head", taper=(0.3, 0.6))


@kit.gear("pb_tail", hands="")
def g_tail(k, J, u):
    sk = u.get("skin", "pb_scale")
    pts = [Vector((0, 0.1, 0.4)), Vector((0, 0.25, 0.28)), Vector((0, 0.4, 0.16)), Vector((0, 0.52, 0.1))]
    for i in range(3):
        k.cyl(pts[i], pts[i + 1], 0.05 - i * 0.014, 0.038 - i * 0.014 if i < 2 else 0.0, 6, sk, "hips")


@kit.gear("pb_wand", hands="R")
def g_wand(k, J, u):
    w = J["wrist_R"]
    d = (w - J["elbow_R"]).normalized() + Vector((0, -0.6, 0.3))
    d.normalize()
    k.cyl(w - d * 0.04, w + d * 0.24, 0.01, 0.008, 5, u.get("wand", "wood_dark"), "hand.R")
    k.cyl(w + d * 0.02, w + d * 0.05, 0.014, 0.014, 5, "player_metal", "hand.R")
    k.ico(w + d * 0.27, 0.03, u.get("wand_glow", "glow_cyan"), "hand.R")


@kit.gear("pb_fireball", hands="R")
def g_fireball(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0.02, -0.85, 0.42)))
    p = w + Vector((0, -0.02, 0.07))
    kit.add_proj(u, p, d)
    k.ico(p, 0.1, "glow_orange", "proj", sub=1)
    k.ico(p + Vector((0, -0.03, 0.0)), 0.07, "glow_gold", "proj", sub=1)
    for i in range(4):
        a = TAU * i / 4
        k.leaf(p + Vector((0.04 * math.cos(a), 0.04, 0.04 * math.sin(a))), (0.3 * math.cos(a), 1, 0.3 * math.sin(a)),
               0.1, 0.025, 0.02, "glow_red", "proj")


@kit.gear("pb_rune_circle", hands="")
def g_rune_circle(k, J, u):
    c = Vector(u.get("circle_at", (0, -0.3, 0.62)))
    ax = (0, -1, 0.15)
    k.ring(c, ax, 0.16, 12, (0.07, 0.016, 0.02), u.get("rune", "glow_violet"), "spine",
           color2=u.get("rune2", "glow_purple"))
    k.ring(c, ax, 0.09, 6, (0.05, 0.014, 0.016), u.get("rune2", "glow_purple"), "spine")
    k.stud(c, 0.03, u.get("rune", "glow_violet"), "spine")


@kit.gear("pb_orbit_stones", hands="")
def g_orbit(k, J, u):
    for side in "RL":
        w = J["wrist_" + side]
        for i in range(3):
            a = TAU * i / 3 + (0.5 if side == "L" else 0)
            p = w + Vector((0.11 * math.cos(a), -0.06 + 0.09 * math.sin(a), 0.08 + 0.04 * math.sin(a * 2)))
            k.ico(p, 0.032, u.get("stone_color", "stone"), "hand." + side, rot=(20 * i, 10, 0))
            k.box(p + Vector((0, -0.032, 0)), (0.025, 0.006, 0.025), u.get("rune", "glow_green"), "hand." + side)


@kit.gear("pb_ice_staff", hands="R")
def g_ice_staff(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y - 0.02, 0.0)), Vector((w.x, w.y - 0.04, 1.12))
    k.cyl(a, b, 0.016, 0.014, 6, u.get("staff_color", "pb_robe_white"), "hand.R")
    k.cyl(b - Vector((0, 0, 0.05)), b, 0.022, 0.022, 6, "player_metal", "hand.R")
    k.ico(b + Vector((0, 0, 0.07)), 0.05, u.get("orb", "glow_cyan"), "hand.R")
    for i in range(5):
        an = TAU * i / 5
        d = Vector((0.5 * math.cos(an), 0.5 * math.sin(an), 1)).normalized()
        k.leaf(b + Vector((0, 0, 0.02)), d, 0.16 if i % 2 else 0.12, 0.025, 0.015, "pb_ice", "hand.R")


@kit.emblem("pb_runes")
def e_runes(k, F, U, V, N, u, ec, bone):
    s = u.get("shield_r", 0.175) / 0.175
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        c = F + (U * math.cos(a) * 0.68 + V * math.sin(a) * 1.05) * 0.13 * s
        k.box(None, (0.018 * s, 0.05 * s, 0.006), u.get("rune", "glow_cyan"), bone,
              mat=kit.basis_mat(U, V, N, c) @ T((0, 0, 0.004)) @ euler((0, 0, 30 * (i % 3 - 1))))
    house.plaque(k, F, U, V, N, 0.07 * s, bone)
