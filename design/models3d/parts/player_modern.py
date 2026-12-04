"""The player's machines of the World Wars, the modern age and the far future (player/age8-10), in the house look.

pb_house    any band vehicle / gun / team builder (u["base"]: b67_tracked, b67_wheeled, b67_gun, b67_crew, b85_team,
            b85_tank, b85_mech, ...) with its own parameters and the house dress laid over it (decorate()): national
            markings off, the house plaque where they were, house-colour stripes, the house pennant on an aerial,
            and extras: a sandbag ring, ammunition crates.
pb_divebomber  gull-winged dive bomber with a siren and a bomb (av.hover)
pb_gunship     attack helicopter: tandem cockpit, stub wings with rocket pods, a chin gun (av.hover + tail rotor)
pb_launcher_truck  six-wheeled truck with a launcher on a turntable: "pod" (a block of rocket tubes) or "missiles"
                   (two long cruise missiles in their canisters) (av.tank)
pb_skimmer     two-seat hover skimmer with side guns (av.hover)
pb_swarm       a cloud of small quad drones (welding arms or guns), each on its own bone, flying together (av.hover)
pb_quadwalker  four-legged walker carrying a long rail lance (pb_quad legs + av.tank for the lance recoil)

decorate(k, u) reads: plaques [(at, normal, size, bone)], stripes [(centre, size, bone, rot)], flag (at, height,
bone, size), sandbags (centre, radius, count, gap_deg), crates [(at, rot_deg)]. Normals are +-x, +-y or +z.
Gear: pb_ghillie, pb_riot_shield, pb_nvg, pb_jump_pack, pb_nanite_cloud, pb_phase_echo, pb_stretcher_back,
pb_robe, pb_psi_halo.
"""
import math
from mathutils import Vector
import kit
from kit import Pose, beats, env, ease_out, solve, shade, T, euler, IMPACT, ANTIC, FOLLOW
from parts import anim_vehicles as av
from parts import player as house
from parts import band_67_84 as b67
from parts import band_85_100 as b85
from parts.player_gunpowder import banner

V = Vector
TAU = 2 * math.pi

PALETTE_EXTRA = {
    "pb_slate": "#5b6876", "pb_slate_dark": "#3c4652", "pb_drab": "#6e6a4f", "pb_drab_dark": "#4a4733",
    "pb_night": "#2c3340", "pb_night_dark": "#1b2029", "pb_ghillie": "#5f6b3a", "pb_ghillie2": "#7c7448",
    "pb_facepaint": "#4a4a3c", "pb_commando": "#355a3a", "pb_white_armour": "#e6e9ee", "pb_white_armour_dark": "#a9afb8",
    "pb_brass_bot": "#c2953e", "pb_brass_bot_dark": "#7f5f22", "pb_shield_black": "#1f2228",
    "pb_sand": "#b9a77a", "pb_sand_dark": "#857553",
}
SHADE_EXTRA = {"pb_slate": "pb_slate_dark", "pb_slate_dark": "black", "pb_drab": "pb_drab_dark",
               "pb_drab_dark": "black", "pb_night": "pb_night_dark", "pb_night_dark": "black",
               "pb_ghillie": "pb_drab_dark", "pb_ghillie2": "pb_drab", "pb_facepaint": "black",
               "pb_commando": "pb_night", "pb_white_armour": "pb_white_armour_dark",
               "pb_white_armour_dark": "pb_slate", "pb_brass_bot": "pb_brass_bot_dark",
               "pb_brass_bot_dark": "black", "pb_shield_black": "black", "pb_sand": "pb_sand_dark",
               "pb_sand_dark": "pb_drab_dark"}


# ---- the house dress over any machine ----------------------------------------------------
def _uvn(n):
    n = V(n).normalized()
    if abs(n.z) > 0.9:
        return V((1, 0, 0)), V((0, -1, 0)), n
    U = V((0, 0, 1)).cross(n).normalized() * -1   # right as seen from outside
    return U, V((0, 0, 1)), n


def plaque_at(k, at, n, s, bone):
    U, Vv, N = _uvn(n)
    house.plaque(k, V(at) + N * 0.004, U, Vv, N, s, bone)


def sandbag_ring(k, c, r, n, gap=60.0, bone="root", col="pb_sand"):
    c = V(tuple(c) + (0.0,) * (3 - len(c)))
    for row, (rr, z, off) in enumerate(((r, 0.035, 0.0), (r * 0.98, 0.1, 0.5))):
        for i in range(n):
            a = math.radians(-90 + gap / 2 + (360 - gap) * (i + off) / n)
            if (360 - gap) * (i + off) / n > 360 - gap:
                continue
            p = c + V((math.cos(a) * rr, math.sin(a) * rr, z))
            k.chamfer(p, (0.15, 0.08, 0.07), col if (i + row) % 3 else shade(col), bone, bevel=0.4,
                      rot=(0, 0, math.degrees(a) + 90))


def crate(k, at, rot, bone="root", col="pb_drab"):
    at = tuple(at) + (0.0,) * (3 - len(at))
    k.box(V(at) + V((0, 0, 0.045)), (0.16, 0.1, 0.09), col, bone, rot=(0, 0, rot))
    k.box(V(at) + V((0, 0, 0.092)), (0.165, 0.105, 0.012), shade(col), bone, rot=(0, 0, rot))
    k.box(V(at) + V((0, 0, 0.05)), (0.17, 0.02, 0.02), "player_pri", bone, rot=(0, 0, rot))


def decorate(k, u):
    for at, n, s, bone in u.get("plaques", ()):
        plaque_at(k, at, n, s, bone)
    for c, size, bone, *rot in u.get("stripes", ()):
        k.box(c, size, u.get("stripe", "player_pri"), bone, rot=rot[0] if rot else (0, 0, 0))
    for c, size, col, bone in u.get("boxes", ()):
        k.box(c, size, col, bone)
    if u.get("flag"):
        at, h, bone, size = u["flag"]
        banner(k, at, h, bone, size)
    if u.get("sandbags"):
        c, r, n, gap = u["sandbags"]
        sandbag_ring(k, c, r, n, gap)
    for at, rot in u.get("crates", ()):
        crate(k, at, rot)
    return k


def house_build(u):
    """A band builder (u["base"]) with its national markings off and the house dress over it."""
    base = kit.BUILDERS[u["base"]]
    k = base({**u, "marking": None, "boss": False})
    return decorate(k, u)


# ---- the gull-winged dive bomber ----------------------------------------------------------
def divebomber(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    z = u.get("hover_z", 0.9)
    col, under, acc = u.get("body", "pb_slate"), u.get("body2", "pb_sand"), u.get("accent", "player_pri")
    k.bone("body", (0, 0, z), (0, -0.2, z), "root")
    k.chamfer((0, -0.22, z), (0.16, 0.36, 0.17), col, "body", bevel=0.35)              # engine / cockpit
    k.beam((0, -0.05, z), (0, 0.62, z + 0.03), 0.14, 0.12, col, "body", taper=(0.3, 0.4))
    k.cyl((0, -0.4, z), (0, -0.46, z), 0.08, 0.07, 10, acc, "body")                    # cowl ring
    k.chamfer((0, -0.02, z + 0.1), (0.1, 0.34, 0.08), "b67_glass", "body", bevel=0.4)   # long greenhouse
    for y in (-0.1, 0.02, 0.14):
        k.box((0, y, z + 0.14), (0.105, 0.012, 0.012), col, "body")
    # inverted gull wings: down from the root to the knee, then out and up
    for sx in (-1, 1):
        r0, kn, tip = V((sx * 0.07, -0.08, z - 0.04)), V((sx * 0.32, -0.08, z - 0.13)), V((sx * 0.82, -0.04, z - 0.05))
        k.beam(r0, kn, 0.24, 0.035, col, "body")
        k.beam(kn, tip, 0.22, 0.03, col, "body", taper=(0.55, 1))
        k.beam(kn + V((0, 0, -0.018)), tip + V((0, 0, -0.016)), 0.2, 0.006, under, "body", taper=(0.55, 1))
        k.box(tip + V((-sx * 0.06, 0.0, 0.005)), (0.1, 0.12, 0.012), acc, "body")      # house wingtips
        plaque_at(k, kn.lerp(tip, 0.55) + V((0, 0, 0.02)), (0, 0, 1), 0.05, "body")
        # fixed spatted undercarriage from the knee, the siren on the leg
        k.beam(kn + V((0, 0, -0.01)), kn + V((0, -0.03, -0.2)), 0.05, 0.03, col, "body")
        k.chamfer(kn + V((0, -0.04, -0.23)), (0.06, 0.16, 0.08), col, "body", bevel=0.45)
        if sx > 0:
            k.cyl(kn + V((0.035, -0.12, -0.12)), kn + V((0.035, -0.06, -0.12)), 0.018, 0.022, 6, "b67_gunmetal", "body")
            k.box(kn + V((0.035, -0.125, -0.12)), (0.045, 0.006, 0.006), "b67_gunmetal", "body")
        # dive brakes under the wing
        k.box(kn.lerp(tip, 0.4) + V((0, 0.03, -0.04)), (0.18, 0.012, 0.03), "b67_gunmetal", "body")
    # tail
    k.beam((0, 0.52, z + 0.04), (0, 0.6, z + 0.24), 0.14, 0.02, col, "body", taper=(0.6, 1))
    k.box((0, 0.6, z + 0.12), (0.02, 0.1, 0.12), acc, "body")
    for sx in (-1, 1):
        k.beam((0, 0.56, z + 0.04), (sx * 0.26, 0.6, z + 0.05), 0.12, 0.016, col, "body", taper=(0.6, 1))
    # the bomb under the belly on its crutch
    k.cyl((0, -0.22, z - 0.15), (0, 0.12, z - 0.15), 0.045, 0.04, 8, "b67_gunmetal", "body")
    k.cyl((0, 0.12, z - 0.15), (0, 0.2, z - 0.15), 0.04, 0.0, 8, "b67_gunmetal", "body")
    for a in range(4):
        o = V((math.cos(a * math.pi / 2), 0, math.sin(a * math.pi / 2))) * 0.06
        k.box(V((0, 0.17, z - 0.15)) + o * 0.6, (0.006 if a % 2 == 0 else 0.06, 0.06, 0.06 if a % 2 == 0 else 0.006),
              "b67_gunmetal", "body")
    k.box((0, -0.05, z - 0.1), (0.02, 0.12, 0.06), "b67_gunmetal", "body")
    for sx in (-1, 1):  # the fuselage plaques
        plaque_at(k, (sx * 0.075, 0.25, z + 0.02), (sx, 0, 0), 0.045, "body")
    # propeller
    k.bone("prop", (0, -0.47, z), (0, -0.55, z), "body")
    k.cyl((0, -0.46, z), (0, -0.53, z), 0.03, 0.0, 8, acc, "prop")
    for a in (0, 120, 240):
        d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        k.beam(V((0, -0.48, z)), V((0, -0.48, z)) + d * 0.28, 0.045, 0.01, "black", "prop", up=(0, 1, 0))
    k.bone("gun", (0, -0.3, z - 0.02), (0, -0.4, z - 0.02), "body")
    for sx in (-1, 1):
        k.cyl((sx * 0.45, -0.14, z - 0.1), (sx * 0.45, -0.3, z - 0.1), 0.008, 0.008, 5, "black", "gun")
    b85.glow_flash(k, (0.45, -0.32, z - 0.1), (0, -1, 0), "flash", "gun", size=0.05)
    av.hover(k, "body", ["prop"], "y", gun="gun", bank=1.2, flash="flash", phase=0.2)
    pilot = u.get("pilot")
    if pilot:
        spec = {**house.dress({"helmet": "b67_flying", "helmet_color": "leather", "goggles": "b67_steel",
                               **pilot}, house=None, tuft=False), "_aboard": True, "pose": "ride"}
        kit.humanoid(spec, k, M0=T((0, 0.02, z - 0.28)), prefix="p_", parent="body", mounted=True)
    return k


# ---- the attack helicopter ---------------------------------------------------------------
def gunship(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    z = u.get("hover_z", 0.85)
    col, acc = u.get("body", "pb_slate"), u.get("accent", "player_pri")
    k.bone("body", (0, 0, z), (0, -0.2, z), "root")
    k.chamfer((0, -0.06, z), (0.22, 0.62, 0.22), col, "body", bevel=0.3, taper=(0.8, 0.85))    # narrow fuselage
    k.chamfer((0, -0.3, z + 0.1), (0.15, 0.2, 0.1), "b67_glass", "body", bevel=0.4)            # front seat
    k.chamfer((0, -0.1, z + 0.15), (0.15, 0.2, 0.12), "b67_glass", "body", bevel=0.4)          # rear seat (stepped)
    k.box((0, -0.36, z - 0.02), (0.16, 0.12, 0.12), col, "body", taper=(0.7, 0.6), rot=(-25, 0, 0))  # nose
    k.chamfer((0, 0.08, z + 0.16), (0.2, 0.3, 0.12), col, "body", bevel=0.3)                    # engine hump
    for sx in (-1, 1):
        k.cyl((sx * 0.1, 0.02, z + 0.15), (sx * 0.1, 0.2, z + 0.15), 0.05, 0.05, 8, shade(col), "body")
    k.beam((0, 0.2, z + 0.04), (0, 0.95, z + 0.12), 0.08, 0.07, col, "body", taper=(0.55, 0.6))   # tail boom
    k.box((0, 0.94, z + 0.22), (0.02, 0.12, 0.22), col, "body", taper=(1, 0.6))                  # fin
    k.box((0, 0.94, z + 0.27), (0.025, 0.1, 0.06), acc, "body")
    k.beam((-0.16, 0.86, z + 0.1), (0.16, 0.86, z + 0.1), 0.07, 0.012, col, "body")             # stabiliser
    k.box((0, 0.55, z + 0.08), (0.085, 0.3, 0.02), acc, "body")                                  # house stripe
    # stub wings with rocket pods
    for sx in (-1, 1):
        k.beam((sx * 0.1, -0.02, z - 0.02), (sx * 0.36, -0.02, z - 0.04), 0.14, 0.025, col, "body")
        for xo in (0.2, 0.32):
            c = V((sx * xo, -0.03, z - 0.1))
            k.cyl(c + V((0, -0.12, 0)), c + V((0, 0.12, 0)), 0.04, 0.04, 8, "b67_gunmetal", "body")
            k.ring(c + V((0, -0.12, 0)), (0, 1, 0), 0.03, 6, (0.016, 0.01, 0.004), "black", "body")
            k.cyl(c + V((0, -0.08, 0)), c + V((0, -0.06, 0)), 0.043, 0.043, 8, acc, "body")
        plaque_at(k, (sx * 0.112, -0.2, z + 0.0), (sx, 0, 0), 0.05, "body")
    # skids
    for sx in (-1, 1):
        k.beam((sx * 0.15, -0.35, z - 0.22), (sx * 0.15, 0.25, z - 0.22), 0.02, 0.02, "b67_gunmetal", "body")
        for y in (-0.2, 0.12):
            k.cyl((sx * 0.15, y, z - 0.22), (sx * 0.09, y, z - 0.08), 0.01, 0.01, 4, "b67_gunmetal", "body")
    k.bone("rotor", (0, -0.02, z + 0.27), (0, -0.02, z + 0.37), "body")
    k.cyl((0, -0.02, z + 0.22), (0, -0.02, z + 0.29), 0.03, 0.03, 6, "b67_gunmetal", "rotor")
    for a in range(4):
        d = V((math.cos(a * math.pi / 2), math.sin(a * math.pi / 2), 0))
        k.beam(V((0, -0.02, z + 0.29)), V((0, -0.02, z + 0.29)) + d * 0.82, 0.06, 0.012, "black", "rotor",
               up=(0, 0, 1) if a % 2 else (0, 0, 1))
    k.bone("tail_rotor", (0.03, 0.94, z + 0.2), (0.1, 0.94, z + 0.2), "body")
    for d in (1, -1):
        k.beam((0.03, 0.94, z + 0.2), (0.03, 0.94, z + 0.2 + d * 0.16), 0.03, 0.01, "black", "tail_rotor", up=(0, 1, 0))
    k.bone("gun", (0, -0.36, z - 0.12), (0, -0.5, z - 0.12), "body")
    k.ico((0, -0.36, z - 0.11), 0.045, "b67_gunmetal", "gun")
    k.cyl((0, -0.38, z - 0.12), (0, -0.56, z - 0.12), 0.012, 0.012, 5, "black", "gun")
    b85.glow_flash(k, (0, -0.58, z - 0.12), (0, -1, 0), "flash", "gun", size=0.05)
    av.hover(k, "body", ["rotor"], "z", gun="gun", flash="flash", phase=0.1)
    k.parts.append({"kind": "hover_tail", "prefix": k.prefix, "rotor": "tail_rotor"})
    return k


# ---- launcher trucks -----------------------------------------------------------------------
def launcher_truck(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    col, acc = u.get("body", "pb_slate"), u.get("accent", "player_pri")
    wr = 0.11
    k.bone("hull", (0, 0, 0.3), (0, -0.2, 0.3), "root")
    k.box((0, 0.05, 0.2), (0.16, 1.3, 0.06), "b67_gunmetal", "hull")                              # chassis
    k.chamfer((0, -0.5, 0.35), (0.5, 0.3, 0.3), col, "hull", bevel=0.18, taper=(1, 0.86))         # cab
    k.box((0, -0.655, 0.4), (0.42, 0.012, 0.11), "b67_glass", "hull")
    for sx in (-1, 1):
        k.box((sx * 0.252, -0.5, 0.4), (0.006, 0.18, 0.09), "b67_glass", "hull")
        plaque_at(k, (sx * 0.25, -0.46, 0.27), (sx, 0, 0), 0.05, "hull")
        k.box((sx * 0.253, 0.15, 0.27), (0.006, 0.8, 0.04), acc, "hull")                         # house stripe
    k.box((0, -0.5, 0.505), (0.4, 0.22, 0.02), acc, "hull")                                        # cab roof panel
    k.box((0, 0.15, 0.25), (0.5, 0.85, 0.05), col, "hull")                                         # bed
    wheels = []
    for i, y in enumerate((-0.45, 0.12, 0.42)):
        for sx, s in ((1, "L"), (-1, "R")):
            nm = f"wheel.{s}{i}"
            c = V((sx * 0.24, y, wr))
            k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
            b67.wheel(k, c, wr, 0.08, nm, "road", side=sx, hub=col)
            wheels.append(nm)
    k.bone("turret", (0, 0.2, 0.3), (0, 0.2, 0.4), "hull")
    k.cyl((0, 0.2, 0.28), (0, 0.2, 0.33), 0.16, 0.16, 10, "b67_gunmetal", "turret")
    style = u.get("launcher", "pod")
    if style == "pod":  # a block of 8 x 5 rocket tubes, elevated
        k.bone("gun", (0, 0.2, 0.4), (0, 0.05, 0.46), "turret")
        M = T((0, 0.2, 0.43)) @ euler((22, 0, 0))
        w, h, L = 0.4, 0.24, 0.62
        k.box(None, (w, L, h), col, "gun", mat=M)
        face = M @ V((0, -L / 2 - 0.002, 0))
        for i in range(8):
            for j in range(5):
                p = M @ V((-w / 2 + w * (i + 0.5) / 8, -L / 2 - 0.003, -h / 2 + h * (j + 0.5) / 5))
                k.box(None, (0.03, 0.006, 0.03), "black", "gun", mat=T(p) @ euler((22, 0, 0)))
        for sx in (-1, 1):
            p = M @ V((sx * (w / 2 + 0.003), 0.05, 0))
            plaque_at(k, p, (sx, 0, 0), 0.06, "gun")
        k.box(None, (w + 0.01, 0.04, h + 0.01), acc, "gun", mat=M @ T((0, L * 0.3, 0)))
        muzzle = face
        flash_d = (M.to_3x3() @ V((0, -1, 0))).normalized()
    else:  # two long cruise-missile canisters
        k.bone("gun", (0, 0.35, 0.42), (0, 0.15, 0.5), "turret")
        M = T((0, 0.15, 0.48)) @ euler((14, 0, 0))
        for sx in (-1, 1):
            k.cyl(M @ V((sx * 0.1, -0.5, 0)), M @ V((sx * 0.1, 0.55, 0)), 0.085, 0.085, 10, col, "gun")
            for y in (-0.42, 0.0, 0.42):
                k.cyl(M @ V((sx * 0.1, y - 0.015, 0)), M @ V((sx * 0.1, y + 0.015, 0)), 0.09, 0.09, 10, acc, "gun")
            k.cyl(M @ V((sx * 0.1, -0.51, 0)), M @ V((sx * 0.1, -0.53, 0)), 0.07, 0.04, 10, "pb_white_armour", "gun")
            plaque_at(k, M @ V((sx * 0.188, 0.15, 0)), (sx, 0, 0), 0.055, "gun")
        k.beam(M @ V((0, 0.3, -0.12)), V((0, 0.55, 0.28)), 0.06, 0.04, "b67_gunmetal", "hull")       # the ram
        muzzle = M @ V((0.1, -0.55, 0))
        flash_d = (M.to_3x3() @ V((0, -1, 0))).normalized()
    b85.glow_flash(k, muzzle, flash_d, "flash", "gun", size=0.1)
    banner(k, (-0.2, -0.38, 0.5), 0.45, "hull", 0.6)
    av.tank(k, "hull", "turret", "gun", wheels, radius=wr, recoil=0.03, flash="flash")
    return k


# ---- the hover skimmer -------------------------------------------------------------------
def skimmer(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    z = u.get("hover_z", 0.42)
    col, acc, g = u.get("body", "player_sec"), u.get("accent", "player_pri"), u.get("glow", "glow_cyan")
    k.bone("body", (0, 0.1, z), (0, -0.1, z), "root")
    k.chamfer((0, 0.0, z), (0.32, 0.95, 0.12), col, "body", bevel=0.35, taper=(0.7, 0.85))        # slim hull
    k.box((0, -0.5, z - 0.01), (0.22, 0.2, 0.08), col, "body", taper=(0.3, 0.2), rot=(-80, 0, 0))   # needle nose
    k.box((0, -0.1, z + 0.065), (0.2, 0.5, 0.012), acc, "body")
    for sx in (-1, 1):  # outrigger pods with side guns
        k.chamfer((sx * 0.3, 0.08, z - 0.03), (0.1, 0.55, 0.08), shade(col), "body", bevel=0.35)
        k.beam((sx * 0.1, 0.05, z - 0.02), (sx * 0.27, 0.05, z - 0.03), 0.14, 0.02, col, "body")
        k.box((sx * 0.3, 0.38, z - 0.03), (0.07, 0.04, 0.05), g, "body")                          # thruster
        k.box((sx * 0.3, 0.1, z - 0.085), (0.08, 0.4, 0.012), g, "body")                          # lift strip
        plaque_at(k, (sx * 0.352, 0.1, z - 0.02), (sx, 0, 0), 0.04, "body")
        k.box((sx * 0.06, 0.0, z - 0.065), (0.06, 0.6, 0.01), g, "body")
    k.bone("gun", (0, -0.2, z), (0, -0.35, z), "body")
    for sx in (-1, 1):
        k.cyl((sx * 0.3, -0.2, z - 0.03), (sx * 0.3, -0.42, z - 0.03), 0.016, 0.012, 6, "b85_gunmetal", "gun")
        k.box((sx * 0.3, -0.43, z - 0.03), (0.02, 0.02, 0.02), g, "gun")
    b85.glow_flash(k, (0.3, -0.45, z - 0.03), (0, -1, 0), "flash", "gun", size=0.05, col=g, col2="glow_white")
    for i, (y, sp) in enumerate(((-0.12, u.get("pilot")), (0.16, u.get("gunner")))):  # two seats in tandem
        if sp is None:
            continue
        spec = {**sp, "_aboard": True}
        spec.setdefault("pose", "ride")
        kit.humanoid(spec, k, M0=T((0, y, z - 0.33)), prefix=f"s{i + 1}_", parent="body", mounted=True)
    banner(k, (0.0, 0.42, z + 0.05), 0.4, "body", 0.55)
    av.hover(k, "body", [], "z", gun="gun", bank=1.4, flash="flash", phase=0.25)
    return k


# ---- drone swarms --------------------------------------------------------------------------
def swarm(u):
    """u["drones"] = [(x, y, z, scale), ...]; u["arm"] = weld | gun."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    col, acc, g = u.get("body", "player_sec"), u.get("accent", "player_pri"), u.get("glow", "glow_cyan")
    k.bone("body", (0, 0.1, 0.6), (0, -0.1, 0.6), "root")
    rotors, flashes = [], []
    for i, (x, y, z, s) in enumerate(u["drones"]):
        nm = f"drone.{i}"
        c = V((x, y, z))
        k.bone(nm, c, c + V((0, -0.1, 0)), "body")
        k.chamfer(c, (0.12 * s, 0.14 * s, 0.05 * s), col, nm, bevel=0.35)
        k.box(c + V((0, 0, 0.028 * s)), (0.07 * s, 0.08 * s, 0.006), acc, nm)
        plaque_at(k, c + V((0, -0.07 * s, 0)), (0, -1, 0), 0.025 * s, nm)
        for j, (dx, dy) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            p = c + V((dx * 0.1 * s, dy * 0.1 * s, 0.01 * s))
            k.beam(c, p, 0.018 * s, 0.012 * s, shade(col), nm)
            rn = f"rotor.{i}.{j}"
            k.bone(rn, p, p + V((0, 0, 0.04)), nm)
            k.cyl(p, p + V((0, 0, 0.012 * s)), 0.012 * s, 0.012 * s, 5, "black", rn)
            k.beam(p + V((-0.06 * s, 0, 0.014 * s)), p + V((0.06 * s, 0, 0.014 * s)), 0.018 * s, 0.004, "black", rn,
                   up=(0, 1, 0))
            k.ring(p + V((0, 0, 0.012 * s)), (0, 0, 1), 0.065 * s, 8, (0.05 * s, 0.006, 0.012 * s), shade(col), nm)
            rotors.append(rn)
        k.ico(c + V((0, -0.05 * s, -0.035 * s)), 0.022 * s, g, nm)
        if u.get("arm", "weld") == "weld":
            for sx in (-1, 1):
                a0 = c + V((sx * 0.03 * s, -0.04 * s, -0.025 * s))
                a1 = a0 + V((sx * 0.02, -0.06 * s, -0.04 * s))
                a2 = a1 + V((0, -0.05 * s, 0.01))
                k.cyl(a0, a1, 0.007, 0.007, 4, "b85_gunmetal", nm)
                k.cyl(a1, a2, 0.006, 0.005, 4, "b85_gunmetal", nm)
                k.ico(a2, 0.01, "glow_white" if sx > 0 else g, nm)
        else:
            k.cyl(c + V((0, -0.06 * s, -0.03 * s)), c + V((0, -0.16 * s, -0.03 * s)), 0.008, 0.008, 5, "black", nm)
        fl = f"flash{i}"
        b85.glow_flash(k, c + V((0, -0.18 * s, -0.03 * s)), (0, -1, 0), fl, nm, size=0.03, col=g, col2="glow_white")
        flashes.append(fl)
    av.hover(k, "body", rotors, "z", gun=None, bank=1.6, flash=None, phase=0.35)
    for fl in flashes:
        k.scaled.add(k.full(fl))
    k.parts.append({"kind": "pb_swarm", "prefix": k.prefix, "drones": [f"drone.{i}" for i in range(len(u["drones"]))],
                    "flash": flashes})
    return k


@kit.part_anim("pb_swarm")
def swarm_frame(c, clip, t):
    """Each drone of the swarm bobs and weaves on its own phase."""
    P = Pose(c)
    for i, b in enumerate(c["drones"]):
        a = TAU * ((t + 0.27 * i) % 1.0)
        amp = 1.6 if clip == "Walk" else 1.0
        P.R(b, z=8 * math.sin(a + i), tr=(0.02 * amp * math.sin(a + 1.3 * i), 0.015 * math.cos(a + i),
                                           0.025 * amp * math.sin(2 * a + i)))
    for i, f in enumerate(c["flash"]):
        if clip == "Attack":
            t0 = IMPACT + 0.05 * i
            P.scale(f, max(0.0, env(t, [(0, 0), (t0 - 0.004, 0), (t0 + 0.01, 1.25, ease_out), (t0 + 0.06, 0)])))
        else:
            P.scale(f, 0.0)
    return solve(P, c["prefix"])


# ---- the four-legged rail walker ------------------------------------------------------------
def quadwalker(u):
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    col, acc, g = u.get("body", "player_sec"), u.get("accent", "player_pri"), u.get("glow", "glow_cyan")
    hz = 0.55
    k.bone("hull", (0, 0.1, hz), (0, -0.1, hz), "root")
    k.chamfer((0, 0.02, hz), (0.36, 0.5, 0.16), col, "hull", bevel=0.3, taper=(0.85, 0.9))
    k.chamfer((0, -0.25, hz + 0.03), (0.2, 0.14, 0.1), shade(col), "hull", bevel=0.35)              # sensor head
    k.box((0, -0.322, hz + 0.04), (0.12, 0.006, 0.025), g, "hull")
    k.box((0, 0.02, hz + 0.085), (0.24, 0.36, 0.012), acc, "hull")
    for sx in (-1, 1):
        plaque_at(k, (sx * 0.17, 0.05, hz), (sx, 0, 0), 0.05, "hull")
    legs = []
    for i, (sx, sy) in enumerate(((1, -1), (-1, -1), (1, 1), (-1, 1))):
        s_ = ("L" if sx > 0 else "R") + ("f" if sy < 0 else "b")
        hip = V((sx * 0.17, sy * 0.18, hz - 0.02))
        knee = hip + V((sx * 0.18, sy * 0.06, 0.12))
        foot = V((sx * 0.36, sy * 0.32, 0.03))
        k.bone("thigh." + s_, hip, knee, "hull")
        k.bone("shin." + s_, knee, foot, "thigh." + s_)
        k.ico(hip, 0.05, "b85_gunmetal", "thigh." + s_)
        k.beam(hip, knee, 0.07, 0.07, col, "thigh." + s_)
        k.ico(knee, 0.045, acc, "shin." + s_)
        k.beam(knee, foot, 0.05, 0.05, shade(col), "shin." + s_, taper=(0.7, 0.7))
        k.chamfer(foot + V((0, 0, -0.005)), (0.09, 0.09, 0.04), "b85_gunmetal", "shin." + s_, bevel=0.4)
        legs.append(("thigh." + s_, "shin." + s_))
    k.bone("turret", (0, 0.05, hz + 0.09), (0, 0.05, hz + 0.19), "hull")
    k.chamfer((0, 0.05, hz + 0.13), (0.18, 0.22, 0.08), col, "turret", bevel=0.3)
    k.bone("gun", (0, -0.05, hz + 0.15), (0, -0.2, hz + 0.15), "turret")
    L = u.get("rail_len", 1.15)
    for sx in (-1, 1):  # the twin rails of the lance
        k.box((sx * 0.035, -0.05 - L / 2, hz + 0.15), (0.022, L, 0.05), "b85_gunmetal", "gun")
        k.box((sx * 0.024, -0.05 - L / 2, hz + 0.15), (0.006, L * 0.96, 0.03), g, "gun")
    for y in (0.1, 0.35, 0.65, 0.95):
        k.box((0, -0.05 - L * y, hz + 0.15), (0.1, 0.03, 0.07), acc if y == 0.1 else col, "gun")
    k.cyl((0, 0.0, hz + 0.15), (0, 0.12, hz + 0.15), 0.05, 0.05, 8, col, "gun")
    b85.glow_flash(k, (0, -0.07 - L, hz + 0.15), (0, -1, 0), "flash", "gun", size=0.08, col=g, col2="glow_white")
    av.tank(k, "hull", "turret", "gun", [], radius=0.1, recoil=0.05, flash="flash")
    k.parts.append({"kind": "pb_quad", "prefix": k.prefix, "legs": legs})
    return k


@kit.part_anim("pb_quad")
def quad_frame(c, clip, t):
    """The walker's four legs: a diagonal trot on Walk, braced (knees bent) through the shot."""
    P = Pose(c)
    a = TAU * t
    for i, (th, sh) in enumerate(c["legs"]):
        ph = 0.0 if i in (0, 3) else math.pi
        if clip == "Walk":
            sw, v = math.sin(a + ph), math.cos(a + ph)
            P.R(th, x=-16 * sw, y=6 * max(0.0, v) * (1 if i % 2 == 0 else -1))
            P.R(sh, x=14 * max(0.0, v))
        elif clip == "Attack":
            w, k_ = beats(t)
            P.R(th, y=(8 * w + 6 * k_) * (1 if i % 2 == 0 else -1))
            P.R(sh, x=-6 * w)
        else:
            P.R(th, x=1.5 * math.sin(a + ph))
    return solve(P, c["prefix"])


# ---- gear --------------------------------------------------------------------------------------
@kit.gear("pb_ghillie", hands="")
def g_ghillie(k, J, u):
    """A ghillie suit: shaggy strips of burlap over the head, back and shoulders."""
    c1, c2 = u.get("ghillie", "pb_ghillie"), u.get("ghillie2", "pb_ghillie2")
    for i in range(14):
        a = i * 2.4
        x = 0.14 * math.sin(a)
        y = 0.03 + 0.06 * math.cos(a)
        z = 0.5 + 0.035 * (i % 5)
        k.box((x, y, z), (0.05, 0.03, 0.16), c1 if i % 2 else c2, "spine", rot=(10 * math.cos(a), 25 * math.sin(a), a * 20))
    for i in range(8):
        a = i * TAU / 8
        k.box((0.08 * math.cos(a), 0.03 + 0.07 * math.sin(a), 0.96), (0.04, 0.03, 0.1), c2 if i % 2 else c1, "head",
              rot=(25 * math.sin(a), -25 * math.cos(a), 0))
    for i in range(6):
        a = i * 1.1
        k.box((0.12 * math.sin(a), 0.02, 0.34 - 0.02 * i), (0.05, 0.02, 0.12), c1, "hips", rot=(0, 15 * math.sin(a), 0))


@kit.gear("pb_riot_shield", hands="L")
def g_riot_shield(k, J, u):
    """A tall black ballistic shield on the left arm: a view port and the house plaque."""
    w = Vector(J["wrist_L"])
    c = w + Vector((0.0, -0.08, 0.02))
    col = u.get("shield_color", "pb_shield_black")
    k.chamfer(c, (0.34, 0.04, 0.6), col, "hand.L", bevel=0.15)
    k.box(c + Vector((0, -0.022, 0.21)), (0.18, 0.006, 0.06), "b67_glass", "hand.L")
    k.box(c + Vector((0, -0.022, -0.22)), (0.3, 0.006, 0.03), u.get("shield_band", "player_pri"), "hand.L")
    house.plaque(k, c + Vector((0, -0.024, 0.0)), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.07, "hand.L")


@kit.gear("pb_nvg", hands="")
def g_nvg(k, J, u):
    """Night-vision goggles flipped down over the eyes on a helmet mount."""
    k.box((0, -0.12, 0.93), (0.04, 0.04, 0.05), "b85_gunmetal", "head")
    for sx in (-1, 1):
        k.cyl((sx * 0.035, -0.13, 0.885), (sx * 0.035, -0.19, 0.885), 0.022, 0.02, 6, "b85_gunmetal", "head")
        k.cyl((sx * 0.035, -0.19, 0.885), (sx * 0.035, -0.195, 0.885), 0.016, 0.016, 6, u.get("nvg_glow", "glow_green"),
              "head")


@kit.gear("pb_jump_pack", hands="")
def g_jump_pack(k, J, u):
    """A jump pack: twin thrusters on the back with glowing nozzles, a house-colour cowl and the plaque."""
    col, g = u.get("pack_color", "player_sec"), u.get("glow", "glow_cyan")
    k.chamfer((0, 0.12, 0.6), (0.24, 0.1, 0.24), col, "spine", bevel=0.3)
    k.box((0, 0.172, 0.63), (0.16, 0.006, 0.12), u.get("pack_trim", "player_pri"), "spine")
    for sx in (-1, 1):
        k.cyl((sx * 0.09, 0.16, 0.72), (sx * 0.09, 0.16, 0.42), 0.05, 0.045, 8, "b85_gunmetal", "spine")
        k.cyl((sx * 0.09, 0.16, 0.42), (sx * 0.09, 0.16, 0.36), 0.045, 0.06, 8, "b85_gunmetal_dark", "spine")
        k.cyl((sx * 0.09, 0.16, 0.37), (sx * 0.09, 0.16, 0.28), 0.04, 0.0, 6, g, "spine")
        k.beam((sx * 0.12, 0.14, 0.66), (sx * 0.24, 0.16, 0.6), 0.05, 0.014, col, "spine")    # small vanes
    house.plaque(k, (0, 0.176, 0.66), (1, 0, 0), (0, 0, 1), (0, 1, 0), 0.045, "spine")


@kit.gear("pb_nanite_cloud", hands="")
def g_nanite_cloud(k, J, u):
    """A cloud of silver nanites swirling round both gauntlets, with a glowing core."""
    g = u.get("nanite_glow", "glow_white")
    for side in ("R", "L"):
        w = Vector(J["wrist_" + side])
        bone = "hand." + side
        for i in range(10):
            a = i * 2.39996
            r = 0.06 + 0.025 * (i % 3)
            p = w + Vector((r * math.cos(a), r * math.sin(a) * 0.6, 0.03 + 0.06 * math.sin(a * 1.7)))
            k.ico(p, 0.009 + 0.004 * (i % 2), "b85_steel" if i % 3 else g, bone, sub=1)
        k.ico(w + Vector((0, -0.02, 0.0)), 0.025, g, bone)
        k.cyl(w + Vector((0, 0.03, 0)), w + Vector((0, -0.04, 0)), 0.045, 0.045, 8, u.get("gauntlet", "player_sec"),
              bone)


@kit.gear("pb_phase_echo", hands="")
def g_phase_echo(k, J, u):
    """Phase armour flickering: thin glowing after-images of the shoulders and helm, offset to one side."""
    g = u.get("phase_glow", "glow_violet")
    for o in (0.05, 0.09):
        k.box((o, 0.03 + o * 0.3, 0.6), (0.3, 0.012, 0.2), g, "spine", rot=(0, 0, 4))
        k.box((o * 0.9, 0.02 + o * 0.3, 0.92), (0.16, 0.012, 0.18), g, "head", rot=(0, 0, 4))
    for z in (0.45, 0.7):
        k.box((0.15, 0.04, z), (0.012, 0.18, 0.012), g, "spine")


@kit.gear("pb_stretcher_back", hands="")
def g_stretcher_back(k, J, u):
    """A rolled stretcher slung across the back: two poles and the furled canvas."""
    for x in (-0.03, 0.03):
        k.cyl((x - 0.18, 0.12, 0.42), (x + 0.2, 0.12, 0.8), 0.012, 0.012, 5, "wood", "spine")
    k.cyl((-0.13, 0.13, 0.49), (0.15, 0.13, 0.73), 0.045, 0.045, 8, u.get("stretcher", "linen"), "spine")


@kit.gear("pb_robe", hands="")
def g_robe(k, J, u):
    """A long caster's robe over the armour: house-colour skirt panels to the shins, a trim hem and a tabard
    with the plaque."""
    col, tr = u.get("robe", "player_sec"), u.get("robe_trim", "player_pri")
    for sx in (-1, 1):
        k.box((sx * 0.07, -0.02, 0.24), (0.12, 0.2, 0.36), col, "hips", rot=(0, sx * 4, 0), taper=(1.2, 1.1))
        k.box((sx * 0.07, -0.02, 0.07), (0.15, 0.22, 0.03), tr, "hips")
    k.box((0, -0.105, 0.55), (0.16, 0.012, 0.3), tr, "spine", taper=(1, 0.9))
    k.box((0, -0.112, 0.55), (0.12, 0.012, 0.26), col, "spine", taper=(1, 0.9))
    house.plaque(k, (0, -0.12, 0.6), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.045, "spine")
    k.box((0, 0.11, 0.62), (0.3, 0.02, 0.26), col, "spine")                                # the hood on the back
    k.box((0, 0.125, 0.75), (0.2, 0.03, 0.06), tr, "spine")


@kit.gear("pb_psi_halo", hands="")
def g_psi_halo(k, J, u):
    """A psionic halo ring over the head and glowing runes on the brow."""
    g = u.get("psi_glow", "glow_violet")
    k.ring((0, 0.04, 1.1), (0, 0.4, 1), 0.13, 12, (0.07, 0.012, 0.012), g, "head")
    k.box((0, -0.13, 0.95), (0.05, 0.006, 0.012), g, "head")


kit.BUILDERS.update({"pb_house": house_build, "pb_divebomber": divebomber, "pb_gunship": gunship,
                     "pb_launcher_truck": launcher_truck, "pb_skimmer": skimmer, "pb_swarm": swarm,
                     "pb_quadwalker": quadwalker})
