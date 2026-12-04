"""Engines and guns for the player's troops of Ages V-VII (prefix pb_), in the kit's language and the house look
(parts/player.py): every one flies the house banner and carries the plaque.

Builders ("type": ...):
  pb_trebuchet   counterweight trebuchet on rollers, two men at the winches; Attack: the arm swings up and over
                 (the counterweight box hanging plumb), the stone leaves the sling at the impact. Part "pb_trebuchet".
  pb_rocket_cart Ming fire-arrow cart: a barrow with a hive of rocket arrows (the volley flies at the shot) and its
                 crew (pusher and lighter).
  pb_gatling     six-barrelled gun on a light carriage with a hopper and a side crank: the barrels spin through the
                 attack (part "pb_spin") with a run of flashes.
  pb_cannon      parts/band_49_66's gun on its carriage (cannon_style, gun_scale, crew) with the house banner on the
                 trail and the plaque on the cheeks or bed; u["team"] = {"horse": spec, "tack": {...}, "rider":
                 humanoid or None, "at": (x, y)}: a horse of the gun team standing by (idle through the attack).
  pb_war_wagon   parts/band_32_48's wagon fort section with the plaque on its flanks, the house banner at the back.
"""
import math
from mathutils import Vector
import kit
from kit import Pose, beats, env, ease_out, impact, solve, shade, T, euler, IMPACT, ANTIC, FOLLOW
from parts import anim_vehicles as av
from parts import player as house
from parts import band_49_66 as b49
from parts import band_32_48 as b32
from parts.player_builds import _crew, _wheel

TAU = 2 * math.pi

PALETTE_EXTRA = {
    "pb_lincoln": "#3f6a31", "pb_lincoln_dark": "#284520", "pb_doublet": "#8c2f39", "pb_silk": "#2f7d86",
    "pb_black_armour": "#2f3237", "pb_bandana": "#b33a2e", "pb_apron": "#e6dfcb", "pb_blood": "#7d1c1c",
    "pb_tunic_inca": "#c98a2b", "pb_padded": "#b79f78", "pb_greatcoat": "#7d8088", "pb_greatcoat_dark": "#51535a",
}
SHADE_EXTRA = {"pb_lincoln": "pb_lincoln_dark", "pb_lincoln_dark": "black", "pb_doublet": "red_dark",
               "pb_silk": "teal", "pb_black_armour": "black", "pb_bandana": "red_dark", "pb_apron": "linen_dark",
               "pb_blood": "black", "pb_tunic_inca": "leather", "pb_padded": "leather_light",
               "pb_greatcoat": "pb_greatcoat_dark", "pb_greatcoat_dark": "black"}


def banner(k, base, h, bone, size=1.0, sx=1):
    """The house banner on a pole from `base` (unit space) up h: a finial, a swallow-tailed flag in the house
    colour with a field-coloured border and the plaque."""
    b = Vector(base)
    top = b + Vector((0, 0, h))
    k.cyl(b, top, 0.014, 0.012, 6, "wood_dark", bone)
    k.cyl(top, top + Vector((0, 0, 0.05)), 0.016, 0.0, 6, "player_metal", bone)
    w, fh = 0.28 * size, 0.2 * size
    o = top - Vector((0, 0, 0.02))
    U, V, N = Vector((sx, 0, 0)), Vector((0, 0, -1)), Vector((0, -1, 0))
    pts = [(0, 0), (w, 0), (w * 0.78, fh * 0.5), (w, fh), (0, fh)]
    k.prism(pts, U, V, N, o, 0.01, "player_pri", bone)
    k.prism([(0, 0), (w, 0), (w, 0.022 * size), (0, 0.022 * size)], U, V, N, o - N * 0.006, 0.008, "player_sec",
            bone)
    k.prism([(0, fh - 0.022 * size), (w, fh - 0.022 * size), (w, fh), (0, fh)], U, V, N, o - N * 0.006, 0.008,
            "player_sec", bone)
    c = o + U * w * 0.4 + V * fh * 0.5
    for ny in (-1, 1):  # both faces, the crown upright and unmirrored from either side
        house.plaque(k, c + Vector((0, ny * 0.009, 0)), (ny, 0, 0), (0, 0, 1), (0, ny, 0), 0.055 * size, bone)


# ---- the guns ---------------------------------------------------------------------------
def cannon(u):
    k = b49.cannon(u)
    st, gs = u.get("cannon_style", "field"), u.get("gun_scale", 1.0)
    if st == "bombard":
        for sx in (-1, 1):
            house.plaque(k, (sx * 0.165 * gs, 0.05 * gs, 0.22 * gs), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.06 * gs,
                         "carriage")
        banner(k, (0.0, 0.5 * gs, 0.17 * gs), 0.95, "carriage", 1.0)
    else:
        for sx in (-1, 1):  # on the cheeks, behind the wheels
            house.plaque(k, (sx * 0.075 * gs, 0.36 * gs, 0.2 * gs), (0, -sx, 0), (0, 0.35, 1), (sx, 0, 0),
                         0.045 * gs, "carriage")
        banner(k, (0.0, 0.6 * gs, 0.08 * gs), 0.85, "carriage", 0.85)
    tm = u.get("team")
    if tm:
        x, y = tm.get("at", (0.0, 1.05))
        M = T((x, y, 0))
        hs = {"kind": "horse", "phase": 0.3, **tm.get("horse", {})}
        tack = dict(tm.get("tack", {}))
        rider = tm.get("rider")
        q = {**kit.QUADS["horse"], **hs}
        seat = q.get("seat_z", q["body_c"][2] + q["body"][2] / 2) + 0.035
        Mr = M @ T((0, 0.03, seat - 0.37))
        if rider:
            tack.setdefault("rein_to", kit._driver_hands(rider, Mr))
        kit.quadruped(k, hs, prefix="team_", M0=M, parent="@root", tack=tack)
        k.parts[-1]["kind"] = "pb_team"
        if rider:
            ru = {kk: v for kk, v in u.items() if kk not in ("crew", "team", "type", "scale", "name", "role",
                                                            "cannon_style", "carriage", "barrel_color", "gear")}
            ru.update(rider)
            ru.setdefault("pose", "ride")
            ru.setdefault("skirt_bottom", 0.33)
            kit.humanoid(ru, k, M0=Mr, prefix="rider_", parent="team_body", mounted=True)
    return k


@kit.part_anim("pb_team")
def team_frame(c, clip, t):
    """A gun team's horse: walks with the gun, stands (idles) while it fires."""
    return kit.PART_ANIMS["quad"](c, "Idle" if clip == "Attack" else clip, t)


def war_wagon(u):
    """The house war wagon: the band's armoured wagon, its walls raised by a row of tall house-painted pavises
    (each with the plaque), a hide awning over the back and the house banner."""
    k = b32.war_wagon({**u, "wagon_emblem": "house"})
    paint, rim = u.get("pavise_paint", "player_pri"), "player_metal"
    for sx in (-1, 1):
        x = sx * 0.3
        for y in (-0.3, 0.0, 0.3):
            k.box((x, y, 0.74), (0.025, 0.27, 0.36), paint, "hull", rot=(0, sx * 8, 0))
            k.box((x + sx * 0.004, y, 0.93), (0.03, 0.28, 0.025), rim, "hull", rot=(0, sx * 8, 0))
            house.plaque(k, (x + sx * 0.022, y, 0.76), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.05, "hull")
    for y in (0.22, 0.36, 0.5):  # the awning hoops over the back
        for i in range(6):
            a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
            p0 = (0.27 * math.cos(a0), y, 0.66 + 0.3 * math.sin(a0))
            p1 = (0.27 * math.cos(a1), y, 0.66 + 0.3 * math.sin(a1))
            k.cyl(p0, p1, 0.012, 0.012, 4, "wood_dark", "hull")
    for i in range(6):  # the hide awning
        a0, a1 = math.pi * i / 6, math.pi * (i + 1) / 6
        c = Vector((0.27 * (math.cos(a0) + math.cos(a1)) / 2, 0.36, 0.66 + 0.3 * (math.sin(a0) + math.sin(a1)) / 2))
        ang = math.degrees((a0 + a1) / 2)
        k.box(c, (0.15, 0.3, 0.012), u.get("awning", "player_sec"), "hull", rot=(0, 90 - ang, 0))
    banner(k, (0.2, 0.45, 0.33), 1.05, "hull", 0.9)
    return k


# ---- the trebuchet ----------------------------------------------------------------------
def trebuchet(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    wood, wd, iron = u.get("wood", "wood"), u.get("wood_dark", "wood_dark"), "iron_dark"
    ax = Vector((0, 0.0, 1.12))
    k.bone("frame", (0, 0.0, 0.2), (0, -0.2, 0.2), "root")
    for sx in (-1, 1):
        x = sx * 0.24
        k.box((x, 0.0, 0.14), (0.07, 1.3, 0.08), wd, "frame")                       # sill
        for y in (-0.42, 0.42):                                                       # the A-frame legs
            k.beam((x, y, 0.16), (x, 0.0, ax.z + 0.04), 0.06, 0.06, wood, "frame")
        k.beam((x, -0.3, 0.55), (x, 0.3, 0.55), 0.04, 0.04, wood, "frame")           # brace
        k.cyl((x, 0, ax.z - 0.04), (x, 0, ax.z + 0.07), 0.05, 0.05, 8, iron, "frame")
        k.cyl((x, 0.5, 0.3), (x + sx * 0.08, 0.5, 0.3), 0.06, 0.06, 8, wd, "frame")  # winch drum
        for a in (0, 90):                                                             # winch spokes
            d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a))))
            k.cyl(Vector((x + sx * 0.1, 0.5, 0.3)) - d * 0.14, Vector((x + sx * 0.1, 0.5, 0.3)) + d * 0.14, 0.012,
                  0.012, 4, wood, "frame")
    for y in (-0.55, 0.55):
        k.box((0, y, 0.14), (0.55, 0.07, 0.07), wd, "frame")
    k.cyl((-0.3, 0, ax.z), (0.3, 0, ax.z), 0.03, 0.03, 8, iron, "frame")              # the axle
    for sx in (-1, 1):  # the plaque on the frame's flanks
        house.plaque(k, (sx * 0.285, 0.18, 0.4), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.085, "frame")
    banner(k, (0.3, -0.42, 0.18), 1.35, "frame", 1.0)
    # the arm: long end back and down (cocked), short end forward and up
    a0 = math.radians(48)
    L, S = 1.25, 0.42
    tip = ax + Vector((0, L * math.cos(a0), -L * math.sin(a0)))
    short = ax + Vector((0, -S * math.cos(a0), S * math.sin(a0)))
    k.bone("arm", ax, ax + Vector((0, -0.2, 0)), "frame")
    k.cyl(short, tip, 0.07, 0.045, 8, wood, "arm")
    for t in (0.1, 0.45):
        p = short.lerp(tip, t)
        k.cyl(p - (tip - short).normalized() * 0.02, p + (tip - short).normalized() * 0.02, 0.062, 0.062, 8, iron,
              "arm")
    k.ico(tip, 0.035, iron, "arm")
    # the counterweight box, hanging from the short end
    k.bone("weight", short, short + Vector((0, 0, -0.2)), "arm")
    k.cyl(short, short + Vector((0, 0, -0.12)), 0.012, 0.012, 4, iron, "weight")
    wc = short + Vector((0, 0, -0.28))
    k.box(wc, (0.34, 0.3, 0.3), "player_pri", "weight", taper=(0.8, 0.8))
    k.box(wc + Vector((0, 0, 0.16)), (0.36, 0.32, 0.03), "player_metal", "weight")
    k.box(wc + Vector((0, 0, -0.16)), (0.28, 0.24, 0.03), "player_metal", "weight")
    for sx in (-1, 1):
        house.plaque(k, wc + Vector((sx * 0.155, 0, 0)), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.08, "weight")
    # the sling and its stone, lying in the trough behind
    k.bone("stone", tip, tip + Vector((0, 0.1, 0)), "arm")
    sp = tip + Vector((0, 0.14, -0.1))
    k.cyl(tip, sp, 0.006, 0.006, 4, "linen_dark", "stone")
    k.ico(sp, 0.07, "stone", "stone")
    k.scaled.add("stone")
    # rollers
    wheels = []
    for sx in (-1, 1):
        for y in (-0.45, 0.45):
            nm = f"wheel.{'L' if sx > 0 else 'R'}{'F' if y < 0 else 'B'}"
            _wheel(k, Vector((sx * 0.31, y, 0.1)), 0.1, nm, "frame", sx=sx, solid=True, color=wd)
            wheels.append(nm)
    crew = u.get("crew", [])
    spots = [((0.55, 0.45), -70), ((-0.55, 0.45), 70)]
    for i, c in enumerate(crew[:2]):
        (x, y), f = c.get("at", spots[i][0]), c.get("face", spots[i][1])
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, f)), i, "root")
    k.parts.append({"kind": "pb_trebuchet", "prefix": "", "wheels": wheels, "phase": u.get("anim_phase", 0.0)})
    return k


@kit.part_anim("pb_trebuchet")
def trebuchet_frame(c, clip, t):
    P = Pose(c)
    a = TAU * ((t + c["phase"]) % 1.0)
    if clip == "Walk":
        turns = max(1, round(0.9 / (TAU * 0.1)))
        for w in c["wheels"]:
            P.R(w, x=360.0 * turns * t)
        P.R("frame", x=0.6 * math.sin(2 * a), tr=(0, 0, 0.004 * abs(math.sin(2 * a))))
        P.R("arm", x=1.5 * math.sin(2 * a - 0.6))
        P.R("weight", x=-1.5 * math.sin(2 * a - 0.6))
    elif clip == "Attack":  # released: the long arm whips up and over, the box drops plumb; then winched back
        sw = env(t, [(0, 0), (ANTIC, -4), (IMPACT, 135, ease_out), (FOLLOW, 118), (0.8, 60), (1, 0)])
        P.R("arm", x=sw)
        P.R("weight", x=-sw)
        P.scale("stone", 0.0 if IMPACT <= t < 0.92 else 1.0)
        j = impact(t)
        P.R("frame", x=-1.2 * j, tr=(0, -0.02 * j, 0))
    else:
        P.R("arm", x=0.6 * math.sin(a))
        P.R("weight", x=-0.6 * math.sin(a))
    return solve(P, c["prefix"])


# ---- the fire-arrow cart ----------------------------------------------------------------
def rocket_cart(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    wood, wd = u.get("wood", "wood"), u.get("wood_dark", "wood_dark")
    paint = u.get("panel", "player_pri")
    k.bone("carriage", (0, 0.05, 0.25), (0, -0.15, 0.25), "root")
    k.box((0, 0.05, 0.3), (0.34, 0.5, 0.05), wd, "carriage")
    for sx in (-1, 1):  # the barrow's handles reaching back to the pusher
        k.beam((sx * 0.12, 0.15, 0.3), (sx * 0.17, 0.72, 0.42), 0.035, 0.035, wood, "carriage")
        k.beam((sx * 0.12, 0.25, 0.3), (sx * 0.12, 0.3, 0.02), 0.03, 0.03, wd, "carriage")  # legs
    k.cyl((-0.24, 0.0, 0.2), (0.24, 0.0, 0.2), 0.02, 0.02, 6, "iron_dark", "carriage")
    wheels = []
    for sx in (-1, 1):
        nm = "wheel." + ("L" if sx > 0 else "R")
        _wheel(k, Vector((sx * 0.22, 0.0, 0.2)), 0.2, nm, "carriage", spokes=8, color=wd, sx=sx)
        wheels.append(nm)
    # the hive: a tilted box of rocket arrows, its face a honeycomb of tips
    zc = 0.52
    k.bone("barrel", (0, 0.02, zc), (0, -0.2, zc), "carriage")
    H = T((0, 0.02, zc)) @ euler((-14, 0, 0))
    k.box(None, (0.34, 0.42, 0.3), paint, "barrel", mat=H)
    k.box(None, (0.36, 0.03, 0.32), "player_metal", "barrel", mat=H @ T((0, -0.215, 0)))
    k.box(None, (0.36, 0.03, 0.32), "player_metal", "barrel", mat=H @ T((0, 0.2, 0)))
    k.box(None, (0.3, 0.012, 0.26), "black", "barrel", mat=H @ T((0, -0.235, 0)))
    for i in range(4):
        for j in range(3):
            p = H @ Vector((-0.105 + i * 0.07, -0.245, -0.08 + j * 0.08))
            k.box(p, (0.014, 0.03, 0.014), "iron", "barrel")
    for sx in (-1, 1):
        house.plaque(k, H @ Vector((sx * 0.172, 0.0, 0.0)), (0, -sx, 0), (0, 0, 1), (sx, 0, 0), 0.08, "barrel")
    k.box(None, (0.2, 0.3, 0.06), "player_sec", "barrel", mat=H @ T((0, 0, 0.18)), taper=(0.6, 1))  # the lid
    # the volley: a sheaf of arrows that flies at the shot
    k.bone("volley", (0, 0.1, zc + 0.03), (0, -0.2, zc + 0.03), "barrel")
    for x, z in ((-0.08, -0.05), (0.0, 0.03), (0.08, -0.05), (-0.04, 0.08), (0.05, 0.08)):
        p0 = H @ Vector((x, 0.0, z))
        d = (H.to_3x3() @ Vector((0, -1, 0))).normalized()
        k.cyl(p0, p0 + d * 0.45, 0.007, 0.007, 4, "wood", "volley")
        k.leaf(p0 + d * 0.45, d, 0.05, 0.016, 0.006, "iron", "volley")
        k.cyl(p0 + d * 0.3, p0 + d * 0.38, 0.018, 0.018, 5, "red", "volley")  # the rocket tube
    k.scaled.add("volley")
    b49._fx_bones(k, {"_fx_t0": IMPACT}, H @ Vector((0, -0.26, 0)), (0, -1, 0.25), "barrel", size=1.2)
    banner(k, (-0.17, 0.25, 0.32), 0.75, "carriage", 0.75, sx=-1)
    crew = u.get("crew", [])
    spots = [((0.0, 0.85), 0), ((0.4, 0.05), -30)]
    for i, c in enumerate(crew[:2]):
        (x, y), f = c.get("at", spots[i][0]), c.get("face", spots[i][1])
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, f)), i, "root")
    av.wheeled_gun(k, "carriage", "barrel", wheels, 0.2, recoil=0.02, flash=None)
    k.parts.append({"kind": "pb_bolt", "prefix": "", "bone": "volley"})
    return k


# ---- the Gatling gun ----------------------------------------------------------------------
def gatling(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    car, trim = u.get("carriage", "player_sec"), "iron_dark"
    metal = u.get("metal", "player_metal")
    k.bone("carriage", (0, 0.05, 0.27), (0, -0.15, 0.27), "root")
    for sx in (-1, 1):
        k.beam((sx * 0.07, -0.05, 0.36), (sx * 0.04, 0.62, 0.04), 0.035, 0.08, car, "carriage", up=(1, 0, 0))
    k.box((0, 0.58, 0.06), (0.12, 0.1, 0.05), car, "carriage")
    k.cyl((-0.24, 0.0, 0.27), (0.24, 0.0, 0.27), 0.022, 0.022, 6, trim, "carriage")
    for sx in (-1, 1):
        house.plaque(k, (sx * 0.095, 0.3, 0.22), (0, -sx, 0), (0, 0.35, 1), (sx, 0, 0), 0.05, "carriage")
    wheels = []
    for sx in (-1, 1):
        nm = "wheel." + ("L" if sx > 0 else "R")
        _wheel(k, Vector((sx * 0.24, 0.0, 0.27)), 0.27, nm, "carriage", spokes=12, color="wood_dark", sx=sx)
        wheels.append(nm)
    zc = 0.5
    k.bone("barrel", (0, 0.05, zc), (0, -0.15, zc), "carriage")
    k.box((0, 0.12, zc), (0.16, 0.22, 0.14), metal, "barrel")                 # the breech casing
    k.box((0, 0.12, zc + 0.11), (0.1, 0.1, 0.1), "iron_dark", "barrel", taper=(1.4, 1))  # the hopper
    k.cyl((0.08, 0.16, zc), (0.17, 0.16, zc), 0.012, 0.012, 5, "iron_dark", "barrel")    # crank shaft
    k.cyl((0.17, 0.16, zc), (0.17, 0.16, zc - 0.09), 0.01, 0.01, 5, "iron_dark", "barrel")
    k.cyl((0.17, 0.16, zc - 0.09), (0.21, 0.16, zc - 0.09), 0.014, 0.014, 5, "wood", "barrel")
    k.bone("spin", (0, 0.0, zc), (0, -0.2, zc), "barrel")
    for i in range(6):
        a = TAU * i / 6
        o = Vector((0.04 * math.cos(a), 0, 0.04 * math.sin(a)))
        k.cyl(Vector((0, 0.0, zc)) + o, Vector((0, -0.52, zc)) + o, 0.013, 0.013, 5, "iron", "spin")
    for y in (-0.08, -0.48):
        k.cyl((0, y - 0.015, zc), (0, y + 0.015, zc), 0.06, 0.06, 8, metal, "spin")
    b49._fx_bones(k, {"_fx_t0": IMPACT}, (0, -0.54, zc), (0, -1, 0.02), "barrel", size=1.0)
    banner(k, (0.0, 0.6, 0.08), 0.8, "carriage", 0.75)
    crew = u.get("crew", [])
    spots = [((0.3, 0.32), -25), ((-0.3, 0.3), 25)]
    for i, c in enumerate(crew[:2]):
        (x, y), f = c.get("at", spots[i][0]), c.get("face", spots[i][1])
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, f)), i, "root")
    av.wheeled_gun(k, "carriage", "barrel", wheels, 0.27, recoil=0.015, flash=None)
    k.parts.append({"kind": "pb_spin", "prefix": "", "bone": "spin"})
    return k


@kit.part_anim("pb_spin")
def spin_frame(c, clip, t):
    """The barrel cluster turning through the burst (two whole turns, easing in and out)."""
    P = Pose(c)
    if clip == "Attack":
        u = env(t, [(0, 0), (ANTIC, 0), (0.9, 1, ease_out), (1, 1)])
        P.R(c["bone"], y=720.0 * u)
    return solve(P, c["prefix"])


@kit.gear("pb_ground_arrows", hands="")
def g_ground_arrows(k, J, u):
    """A longbowman's arrows stuck in the ground before his feet."""
    for i, (x, y, lean) in enumerate(((-0.16, -0.2, 12), (-0.11, -0.24, -8), (-0.2, -0.26, 4), (-0.14, -0.29, 16))):
        b = Vector((x, y, 0.0))
        d = Vector((math.sin(math.radians(lean)), -0.15, 1)).normalized()
        k.cyl(b - d * 0.02, b + d * 0.32, 0.006, 0.006, 4, "wood", "root")
        k.box(b + d * 0.29, (0.004, 0.012, 0.05), u.get("fletch", "white"), "root")


@kit.gear("pb_saw", hands="R")
def g_saw(k, J, u):
    """A surgeon's bow saw in the right hand."""
    w = Vector(J["wrist_R"])
    d = Vector((0.1, -0.5, 0.85)).normalized()
    k.cyl(w - d * 0.03, w + d * 0.05, 0.018, 0.016, 6, "wood_dark", "hand.R")
    a, b = w + d * 0.05, w + d * 0.3
    k.box(a.lerp(b, 0.5) + Vector((0.0, -0.03, 0.0)), (0.008, 0.05, 0.26), "iron", "hand.R",
          rot=(-math.degrees(math.atan2(d.y, d.z)), 0, 0))
    k.cyl(a, a + Vector((0, 0.07, 0.03)), 0.008, 0.008, 4, "wood_dark", "hand.R")
    k.cyl(b, b + Vector((0, 0.07, 0.03)), 0.008, 0.008, 4, "wood_dark", "hand.R")
    k.cyl(a + Vector((0, 0.07, 0.03)), b + Vector((0, 0.07, 0.03)), 0.007, 0.007, 4, "wood_dark", "hand.R")


@kit.gear("pb_apron", hands="")
def g_apron(k, J, u):
    """A long working apron over the chest and legs, stained."""
    c, st = u.get("apron", "pb_apron"), u.get("apron_stain", "pb_blood")
    k.box((0, -0.088, 0.56), (0.15, 0.012, 0.22), c, "spine")
    k.box((0, -0.15, 0.3), (0.2, 0.012, 0.3), c, "hips", rot=(8, 0, 0))
    for x, z, s_ in ((0.03, 0.3, 0.05), (-0.04, 0.22, 0.035), (0.02, 0.55, 0.04)):
        bone = "hips" if z < 0.45 else "spine"
        y = -0.16 if bone == "hips" else -0.096
        k.box((x, y, z), (s_, 0.006, s_ * 0.8), st, bone, rot=(8 if bone == "hips" else 0, 0, 20))


@kit.gear("pb_hussar_wings", hands="")
def g_hussar_wings(k, J, u):
    """Winged hussar's wings: a feathered arc on a rod rising from the back (one or two)."""
    col, rod = u.get("wing_feathers", "white"), u.get("wing_rod", "player_metal")
    for sx in ((-1, 1) if u.get("two_wings", True) else (1,)):
        base = Vector((sx * 0.07, 0.1, 0.5))
        pts = [base + Vector((sx * 0.02 * i, 0.03 * math.sin(i * 0.5), 0.1 * i)) for i in range(8)]
        pts = [p + Vector((0, 0.08 * ((i / 7) ** 2), 0)) - Vector((0, 0, 0.03 * ((i / 7) ** 2))) for i, p in
               enumerate(pts)]
        for i in range(7):
            k.cyl(pts[i], pts[i + 1], 0.012, 0.011, 4, rod, "spine")
            k.box(pts[i] + Vector((0, -0.03, 0.02)), (0.012, 0.08, 0.05), col if i % 2 else u.get(
                "wing_feathers2", "b49_feather_white"), "spine", rot=(-30 + 8 * i, 0, 0))


@kit.gear("pb_grenade_pouch", hands="")
def g_grenade_pouch(k, J, u):
    """A grenadier's pouch on the right hip, with a brass grenade badge and the house plaque on its flap."""
    k.box((0.13, -0.03, 0.42), (0.07, 0.1, 0.08), u.get("pouch", "leather"), "spine")
    k.stud((0.168, -0.03, 0.43), 0.02, u.get("pouch_badge", "player_metal"), "spine", n=(1, 0, 0))
    k.ico(Vector((0.17, -0.03, 0.47)), 0.016, "iron_dark", "spine")


@kit.gear("pb_gabions", hands="")
def g_gabions(k, J, u):
    """A sapper's gabions: two wicker baskets of earth set down beside him, and a spade across his back."""
    for x, y, h in ((0.3, 0.12, 0.3), (0.26, 0.38, 0.24)):
        k.cyl((x, y, 0.0), (x, y, h), 0.11, 0.11, 8, "wood", "root")
        for z in (0.06, h * 0.5, h - 0.04):
            k.cyl((x, y, z - 0.012), (x, y, z + 0.012), 0.115, 0.115, 8, "leather_dark", "root")
        k.cyl((x, y, h), (x, y, h + 0.015), 0.1, 0.1, 8, "leather", "root")
    a, b = Vector((-0.1, 0.12, 0.28)), Vector((0.12, 0.11, 0.78))  # spade slung on the back
    k.cyl(a, b, 0.014, 0.014, 5, "wood", "spine")
    k.box(a.lerp(b, -0.08), (0.08, 0.012, 0.1), "iron", "spine", rot=(0, -24, 0))


kit.BUILDERS.update({"pb_trebuchet": trebuchet, "pb_rocket_cart": rocket_cart, "pb_gatling": gatling,
                     "pb_cannon": cannon, "pb_war_wagon": war_wagon})
