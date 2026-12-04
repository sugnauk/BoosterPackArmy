"""Builders for the player's troops that no campaign army has (prefix pb_; set "type": "pb_<name>").

  pb_pair      two figures side by side as one soldier (the Assyrian archer and the spearman holding his reed
               shield): u["pair"] = [spec, spec], each a humanoid override dict with "at": (x, y) and an
               optional "face" (degrees about Z); the unit's other keys are shared by both.
  pb_ram       a battering ram: a wheeled timber shed (roof hides, panels in u["panel"]), the ram beam slung
               inside with a bronze head (u["ram_head"]); Walk rolls it, Attack swings the ram back and drives
               it home (part animation "pb_ram").
  pb_scorpion  a torsion bolt-thrower on a tripod with its crew (u["crew"], at most two): animated with
               anim_vehicles.wheeled_gun (the bolt flies at the shot, arms snap forward).
  pb_siphon    the Greek fire siphon: a bronze tank on a two-wheeled cart, bellows, a nozzle on a swivel and its
               crew; Attack pumps and spits a jet of glowing fire (part animation "pb_siphon").
"""
import math
from mathutils import Vector
import kit
from kit import Pose, beats, env, ease_out, impact, solve, shade, T, euler, IMPACT, ANTIC, FOLLOW
from parts import anim_vehicles as av
from parts import player as house

TAU = 2 * math.pi


def _crew(k, u, spec, M, i, parent):
    cu = {k2: v for k2, v in u.items() if k2 not in ("crew", "pair", "scale", "boss", "build", "type", "role", "name")}
    cu.update(spec)
    return kit.humanoid(cu, k, M0=M, prefix=f"c{i + 1}_", parent=parent)


def _wheel(k, c, r, nm, parent, spokes=6, color="wood", rim="iron_dark", sx=1, solid=False):
    ax = Vector((1, 0, 0))
    k.bone(nm, c, c + ax * sx * 0.08, parent)
    k.cyl(c - ax * 0.035, c + ax * 0.035, 0.035, 0.035, 8, shade(color), nm)
    if solid:  # a plank disc
        k.cyl(c - ax * 0.025, c + ax * 0.025, r * 0.94, r * 0.94, 12, color, nm)
        k.ring(c, ax, r, 12, (2 * math.pi * r / 12 * 1.12, r * 0.08, 0.06), rim, nm)
        k.box(c + ax * sx * 0.027, (0.006, r * 1.6, 0.03), shade(color), nm)
        return
    k.ring(c, ax, r * 0.92, 14, (2 * math.pi * r * 0.92 / 14 * 1.12, r * 0.13, 0.045), color, nm)
    k.ring(c, ax, r, 14, (2 * math.pi * r / 14 * 1.12, r * 0.06, 0.05), rim, nm)
    R = kit.frame(ax)
    for i in range(spokes):
        a = TAU * i / spokes
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        k.cyl(c + o * 0.03, c + o * r * 0.86, 0.013, 0.011, 4, color, nm)


# ---- two men as one soldier ----------------------------------------------------------
def pair(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    for i, c in enumerate(u["pair"]):
        x, y = c.get("at", (0, 0))
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, c.get("face", 0))), i, "root")
    return k


# ---- the battering ram ---------------------------------------------------------------
def ram(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    wood, wd = u.get("wood", "wood"), u.get("wood_dark", "wood_dark")
    hide, panel = u.get("hide", "leather_light"), u.get("panel", "red")
    trim, head = u.get("trim", "bronze"), u.get("ram_head", "bronze")
    z0 = 0.2  # chassis height
    k.bone("shed", (0, 0.1, z0), (0, -0.2, z0), "root")
    # chassis: two long beams and cross bars
    for sx in (-1, 1):
        k.box((sx * 0.25, 0.0, z0), (0.07, 1.2, 0.08), wd, "shed")
    for y in (-0.5, 0.0, 0.5):
        k.box((0, y, z0 + 0.02), (0.56, 0.07, 0.05), wd, "shed")
    # corner posts and the gabled roof frame
    for sx in (-1, 1):
        for y in (-0.52, -0.06, 0.4):
            k.box((sx * 0.25, y, z0 + 0.27), (0.06, 0.06, 0.46), wood, "shed")
        k.box((sx * 0.25, -0.06, z0 + 0.5), (0.06, 1.0, 0.05), wood, "shed")
    # side panels in the army colour (wicker screens painted), riveted trim
    for sx in (-1, 1):
        k.box((sx * 0.27, -0.06, z0 + 0.27), (0.025, 0.9, 0.34), panel, "shed")
        k.box((sx * 0.284, -0.06, z0 + 0.43), (0.012, 0.92, 0.03), trim, "shed")
        k.box((sx * 0.284, -0.06, z0 + 0.11), (0.012, 0.92, 0.03), trim, "shed")
        for y in (-0.4, -0.06, 0.28):
            k.stud((sx * 0.29, y, z0 + 0.27), 0.022, trim, "shed", n=(sx, 0, 0))
    # roof: two slopes of wet hides, a ridge pole, hides hanging over the eaves
    for sx in (-1, 1):
        k.box(None, (0.36, 1.08, 0.035), hide, "shed",
              mat=T((sx * 0.14, -0.06, z0 + 0.62)) @ euler((0, sx * 32, 0)))
        for i, y in enumerate((-0.45, -0.18, 0.09, 0.36)):
            k.box((sx * 0.31, y, z0 + 0.49), (0.02, 0.22, 0.1), shade(hide) if i % 2 else hide, "shed",
                  taper=(1, 0.8))
    k.cyl((0, -0.62, z0 + 0.72), (0, 0.5, z0 + 0.72), 0.03, 0.03, 6, wd, "shed")
    # front turret / hood over the ram's mouth
    k.box((0, -0.56, z0 + 0.5), (0.5, 0.04, 0.24), panel, "shed")
    k.box((0, -0.575, z0 + 0.62), (0.52, 0.03, 0.03), trim, "shed")
    if u.get("plaque", True):  # the house plaque on the hood and on both flanks
        house.plaque(k, (0, -0.585, z0 + 0.5), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.09, "shed")
        for sx in (-1, 1):
            house.plaque(k, (sx * 0.295, -0.06, z0 + 0.27), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.1, "shed")
    # the ram: a long beam slung from the roof on two ropes, a bronze head
    k.bone("ram", (0, 0.0, z0 + 0.28), (0, -0.3, z0 + 0.28), "shed")
    k.cyl((0, 0.45, z0 + 0.28), (0, -0.66, z0 + 0.28), 0.055, 0.05, 8, wd, "ram")
    for y in (0.3, -0.1, -0.45):
        k.cyl((0, y - 0.015, z0 + 0.28), (0, y + 0.015, z0 + 0.28), 0.06, 0.06, 8, "iron_dark", "ram")
    k.cyl((0, -0.66, z0 + 0.28), (0, -0.74, z0 + 0.28), 0.075, 0.075, 8, head, "ram")
    k.cyl((0, -0.74, z0 + 0.28), (0, -0.86, z0 + 0.28), 0.075, 0.03, 8, head, "ram")
    for sx in (-1, 1):  # the ram's-head horns curling back
        k.cyl((sx * 0.05, -0.74, z0 + 0.33), (sx * 0.1, -0.66, z0 + 0.36), 0.025, 0.012, 5, shade(head), "ram")
    for y in (0.2, -0.25):
        k.cyl((0, y, z0 + 0.33), (0, y, z0 + 0.6), 0.01, 0.01, 4, "linen_dark", "ram")
    # four plank wheels
    names = []
    for sx in (-1, 1):
        for y in (-0.38, 0.32):
            nm = f"wheel.{'L' if sx > 0 else 'R'}{'F' if y < 0 else 'B'}"
            _wheel(k, Vector((sx * 0.32, y, 0.16)), 0.16, nm, "shed", sx=sx, solid=True, color=wood)
            names.append(nm)
    k.parts.append({"kind": "pb_ram", "prefix": "", "wheels": names, "radius": 0.16, "phase": u.get("anim_phase", 0)})
    return k


@kit.part_anim("pb_ram")
def ram_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    if clip == "Walk":
        turns = max(1, round(0.9 / (TAU * c["radius"])))
        for w in c["wheels"]:
            P.R(w, x=360.0 * turns * t)
        P.R("shed", x=0.8 * math.sin(2 * a), tr=(0, 0, 0.005 * abs(math.sin(2 * a))))
        P.R("ram", tr=(0, 0.02 * math.sin(2 * a - 0.8), 0))
    elif clip == "Attack":  # drawn back on its ropes, then swung forward into the gate
        back = env(t, [(0, 0), (ANTIC, 1), (IMPACT, -1, ease_out), (FOLLOW, -0.8), (1, 0)])
        P.R("ram", x=-2 * back, tr=(0, 0.16 * back, 0.015 * abs(back)))
        j = impact(t)
        P.R("shed", x=1.2 * j, tr=(0, 0.02 * j, 0))
    else:
        P.R("ram", tr=(0, 0.01 * math.sin(a), 0))
    return solve(P, c["prefix"])


# ---- the scorpion -----------------------------------------------------------------------
def scorpion(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    wood, wd, metal = u.get("wood", "wood"), u.get("wood_dark", "wood_dark"), u.get("metal", "bronze")
    paint = u.get("panel", "red")
    zc = 0.58  # the stock's height
    k.bone("carriage", (0, 0.05, 0.3), (0, -0.2, 0.3), "root")
    # the engine itself is modelled small and scaled up about the pivot (a man-high machine)
    k.set_xf(["barrel", "bolt"], T((0, 0.05, zc)) @ kit.Matrix.Diagonal((1.35, 1.35, 1.35, 1)) @ T((0, -0.05, -zc)))
    # tripod
    for a in (90, 210, 330):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        k.beam((0, 0.05, 0.48), Vector((0, 0.05, 0)) + d * 0.34, 0.04, 0.04, wd, "carriage")
    k.cyl((0, 0.05, 0.44), (0, 0.05, 0.54), 0.055, 0.045, 8, metal, "carriage")
    k.bone("barrel", (0, 0.05, zc), (0, -0.25, zc), "carriage")
    # the frame: twin spring housings (painted shield across them), the stock and the slider
    k.box((0, -0.18, zc + 0.02), (0.34, 0.06, 0.2), paint, "barrel")
    k.box((0, -0.215, zc + 0.02), (0.36, 0.012, 0.04), metal, "barrel")
    for sx in (-1, 1):
        k.cyl((sx * 0.1, -0.15, zc - 0.1), (sx * 0.1, -0.15, zc + 0.14), 0.035, 0.035, 8, metal, "barrel")
        k.cyl((sx * 0.1, -0.15, zc + 0.14), (sx * 0.1, -0.15, zc + 0.17), 0.045, 0.045, 8, shade(metal), "barrel")
        k.beam((sx * 0.1, -0.12, zc), (sx * 0.28, 0.05, zc), 0.025, 0.03, wd, "barrel")  # arms drawn back
        k.cyl((sx * 0.28, 0.05, zc), (0, 0.18, zc), 0.006, 0.006, 4, "linen_dark", "barrel")  # string
    k.box((0, 0.05, zc - 0.03), (0.07, 0.62, 0.05), wood, "barrel")
    k.box((0, 0.3, zc - 0.03), (0.05, 0.1, 0.04), metal, "barrel")
    k.cyl((0.04, 0.3, zc - 0.03), (0.08, 0.3, zc - 0.03), 0.012, 0.012, 5, wd, "barrel")  # winch handle
    if u.get("plaque", True):
        house.plaque(k, (0, -0.222, zc + 0.02), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.07, "barrel")
    # the bolt (flies at the shot as the "flash" bone pops back)
    k.bone("bolt", (0, 0.12, zc + 0.01), (0, -0.2, zc + 0.01), "barrel")
    k.cyl((0, 0.15, zc + 0.01), (0, -0.4, zc + 0.01), 0.01, 0.01, 4, wd, "bolt")
    k.leaf((0, -0.4, zc + 0.01), (0, -1, 0), 0.08, 0.025, 0.008, "iron", "bolt")
    for sx in (-1, 1):
        k.box((sx * 0.012, 0.12, zc + 0.01), (0.004, 0.06, 0.025), u.get("fletch", "white"), "bolt")
    k.scaled.add("bolt")
    crew = u.get("crew", [])
    spots = [((0.28, 0.4), -20), ((-0.3, 0.25), 25)]
    for i, c in enumerate(crew[:2]):
        (x, y), f = c.get("at", spots[i][0]), c.get("face", spots[i][1])
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, f)), i, "root")
    av.wheeled_gun(k, "carriage", "barrel", [], 0.2, recoil=0.03, flash=None)
    k.parts.append({"kind": "pb_bolt", "prefix": "", "bone": "bolt"})
    return k


@kit.part_anim("pb_bolt")
def bolt_frame(c, clip, t):
    """The bolt: loaded at rest, gone (flying: scaled away) from the shot until it is reloaded."""
    P = Pose(c)
    if clip == "Attack":
        if IMPACT <= t < 0.9:
            u = (t - IMPACT) / (0.9 - IMPACT)
            P.R(c["bone"], tr=(0, -2.4 * min(1.0, u * 3), 0.0))
            P.scale(c["bone"], 0.0 if u > 0.33 else 1.0)
        elif t >= 0.9:
            P.scale(c["bone"], (t - 0.9) / 0.1)
    return solve(P, c["prefix"])


# ---- the Greek fire siphon --------------------------------------------------------------
def siphon(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    wood, metal, paint = u.get("wood", "wood"), u.get("metal", "bronze"), u.get("panel", "red")
    k.bone("carriage", (0, 0.05, 0.26), (0, -0.2, 0.26), "root")
    # the cart: a bed, side boards in the army colour, a pole behind
    k.box((0, 0.05, 0.3), (0.42, 0.7, 0.05), wood, "carriage")
    for sx in (-1, 1):
        k.box((sx * 0.21, 0.05, 0.37), (0.025, 0.7, 0.12), paint, "carriage")
        k.box((sx * 0.222, 0.05, 0.43), (0.012, 0.72, 0.025), metal, "carriage")
    k.cyl((-0.28, 0.1, 0.2), (0.28, 0.1, 0.2), 0.022, 0.022, 6, "iron_dark", "carriage")
    k.beam((0, 0.4, 0.3), (0, 0.72, 0.1), 0.05, 0.05, "wood_dark", "carriage")
    # the bronze tank (a barrel on its side) with bands and a firebox under it
    k.cyl((0, 0.32, 0.5), (0, -0.12, 0.5), 0.13, 0.13, 10, metal, "carriage")
    for y in (0.26, 0.1, -0.06):
        k.cyl((0, y - 0.012, 0.5), (0, y + 0.012, 0.5), 0.138, 0.138, 10, shade(metal), "carriage")
    k.ico((0, -0.13, 0.5), (0.13, 0.05, 0.13), metal, "carriage")
    k.box((0, 0.1, 0.37), (0.16, 0.2, 0.08), "iron_dark", "carriage")
    k.ico((0, 0.1, 0.4), 0.05, "glow_orange", "carriage")
    # the bellows on top (pumped in the attack)
    k.bone("bellows", (0, 0.2, 0.64), (0, 0.0, 0.64), "carriage")
    k.box((0, 0.2, 0.66), (0.14, 0.2, 0.05), "leather", "bellows", taper=(0.7, 1))
    k.box((0, 0.2, 0.69), (0.16, 0.24, 0.015), "wood_dark", "bellows")
    k.cyl((0, 0.32, 0.69), (0, 0.42, 0.72), 0.012, 0.012, 4, "wood_dark", "bellows")
    # the nozzle: a swivelling bronze tube ending in a beast's head
    k.bone("barrel", (0, -0.15, 0.52), (0, -0.4, 0.55), "carriage")
    k.cyl((0, -0.15, 0.52), (0, -0.55, 0.56), 0.035, 0.03, 8, metal, "barrel")
    k.ico((0, -0.58, 0.565), (0.05, 0.07, 0.05), u.get("nozzle", "gold"), "barrel")
    k.box((0, -0.62, 0.59), (0.02, 0.04, 0.03), shade(metal), "barrel")
    # the fire jet (scaled from nothing at the shot)
    k.bone("flash", (0, -0.64, 0.565), (0, -0.7, 0.565), "barrel")
    k.leaf((0, -0.64, 0.565), (0, -1, 0.04), 0.7, 0.12, 0.1, "glow_orange", "flash", mid=0.65)
    k.leaf((0, -0.66, 0.565), (0, -1, 0.04), 0.45, 0.07, 0.06, "glow_gold", "flash", mid=0.5)
    k.ico((0, -1.25, 0.59), 0.13, "glow_red", "flash")
    k.scaled.add("flash")
    for sx, nm in ((1, "wheel.L"), (-1, "wheel.R")):
        _wheel(k, Vector((sx * 0.29, 0.1, 0.2)), 0.2, nm, "carriage", sx=sx, color=u.get("wheel", "wood_dark"))
    crew = u.get("crew", [])
    spots = [((0.36, 0.36), -25), ((-0.34, 0.2), 20)]
    for i, c in enumerate(crew[:2]):
        (x, y), f = c.get("at", spots[i][0]), c.get("face", spots[i][1])
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, f)), i, "root")
    av.wheeled_gun(k, "carriage", "barrel", ["wheel.L", "wheel.R"], 0.2, recoil=0.02, flash=None)
    k.parts.append({"kind": "pb_siphon", "prefix": ""})
    return k


@kit.part_anim("pb_siphon")
def siphon_frame(c, clip, t):
    P = Pose(c)
    if clip == "Attack":
        w, k_ = beats(t)
        P.R("bellows", x=-8 * w + 6 * k_, tr=(0, 0, -0.03 * w))
        jet = env(t, [(0, 0), (IMPACT - 0.02, 0), (IMPACT + 0.03, 1, ease_out), (0.78, 0.9), (0.9, 0)])
        P.scale("flash", max(0.0, jet))
    else:
        P.scale("flash", 0.0)
        if clip == "Walk":
            P.R("bellows", x=1.5 * math.sin(TAU * 2 * t))
    return solve(P, c["prefix"])


# ---- held gear ----------------------------------------------------------------------------
@kit.gear("pb_axe_left", hands="L")
def g_axe_left(k, J, u):
    """A second hand axe in the left hand (a berserker's pair), mirrored from the kit axe."""
    w = J["wrist_L"]
    fd = (J["wrist_L"] - J["elbow_L"]).normalized()
    d = (fd + Vector((0, -0.3, 0.7))).normalized()
    L = u.get("axe_len", 0.36)
    a, b = w - d * 0.08, w + d * L
    k.cyl(a, b, 0.014, 0.013, 6, u.get("shaft", "wood"), "hand.L")
    kit.grip_wrap(k, w, d, u.get("grip", "leather_dark"), "hand.L", r=0.017)
    bd = d.cross(Vector((0, 0, 1)))
    bd = (-bd if bd.y > 0 else bd) if bd.length > 0.1 else Vector((0, -1, 0))
    kit.axe_head(k, b - d * 0.06, d, bd.normalized(), u, bone="hand.L", size=u.get("axe_size", 1.0))


@kit.gear("pb_lantern", hands="R")
def g_lantern(k, J, u):
    """A lantern hanging from the right hand: a metal frame round a glowing light."""
    w = J["wrist_R"] + Vector((0, -0.01, -0.06))
    m = u.get("lantern_metal", "player_metal")
    k.cyl(w + Vector((0, 0, 0.05)), w, 0.006, 0.006, 4, m, "hand.R")
    c = w + Vector((0, 0, -0.06))
    k.box(c + Vector((0, 0, 0.05)), (0.07, 0.07, 0.015), m, "hand.R", taper=(0.6, 0.6))
    k.box(c, (0.05, 0.05, 0.07), u.get("lantern_light", "glow_amber"), "hand.R")
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(c + Vector((sx * 0.028, sy * 0.028, 0)), (0.01, 0.01, 0.08), m, "hand.R")
    k.box(c + Vector((0, 0, -0.04)), (0.07, 0.07, 0.012), m, "hand.R")


@kit.gear("pb_reliquary", hands="L")
def g_reliquary(k, J, u):
    """A gilded reliquary casket carried in the left hand, a little roof and a cross."""
    w = J["wrist_L"] + Vector((-0.02, -0.06, 0.02))
    g = u.get("reliquary", "player_metal")
    k.box(w, (0.12, 0.08, 0.07), g, "hand.L")
    k.box(w + Vector((0, 0, 0.05)), (0.13, 0.09, 0.035), shade(g), "hand.L", taper=(0.5, 1))
    k.box(w + Vector((0, -0.042, 0)), (0.06, 0.006, 0.04), u.get("reliquary_jewel", "player_sec"), "hand.L")
    k.box(w + Vector((0, 0, 0.1)), (0.012, 0.012, 0.06), g, "hand.L")
    k.box(w + Vector((0, 0, 0.11)), (0.04, 0.012, 0.012), g, "hand.L")


kit.BUILDERS.update({"pb_pair": pair, "pb_ram": ram, "pb_scorpion": scorpion, "pb_siphon": siphon})
