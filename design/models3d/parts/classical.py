"""Classical-era parts (Greece, Macedon; reusable for the Hellenistic and Roman levels).

Helmets (u["helmet"]): attic, phrygian (Thracian, forward-curving apex), boeotian (cavalry,
flared brim), petasos (broad-brim travelling hat), kausia (Macedonian flat beret),
wreath (laurel). Options as for kit helmets: helmet_color, helmet_trim, crest, plume;
phrygian also side_plumes (colour). The wreath shows the hair: set hair_under (hats cover it).

Gear: linothorax (worn: shoulder yoke, waist band, optional gorgoneion "gorgon": colour;
colours linothorax / lino_trim), sarissa (the Macedonian pike, in the right hand; uses
spear_dir / spear_len / spear_grip like "spear", default length 2.2), aulos (double pipes
at the mouth, both hands), pelte (crescent wicker shield on the left arm: pelte_color,
pelte_rim, pelte_r).
Emblems: vergina_star, theban_club, sigma.  Poses: aulos.
Attacks: pike (levelled two-handed sarissa drive), aulos (inhale, then a skyward blast).
"""
import math
from mathutils import Vector
import kit
from kit import Pose, body_keys, std_keys, shade

PALETTE_EXTRA = {
    "linen_white": "#efe7d2",      # linothorax / chiton
    "laurel": "#78a840", "laurel_dark": "#4b6e28",
}
SHADE_EXTRA = {"linen_white": "linen", "laurel": "laurel_dark", "laurel_dark": "black"}


# ---- helmets -------------------------------------------------------------------------
@kit.helmet("attic")  # open-faced bronze helmet: brow peak, hinged cheek guards, neck guard
def h_attic(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.008, 0.935), (0.252, 0.248, 0.15), M, "head", bevel=0.32)
    k.box((0, 0.0, 0.868), (0.262, 0.256, 0.016), trim, "head")
    k.box((0, -0.126, 0.876), (0.23, 0.03, 0.03), M, "head", taper=(1, 1.4))           # brow peak
    k.box((0, -0.142, 0.866), (0.2, 0.01, 0.012), trim, "head")
    k.box((0, -0.121, 0.9), (0.12, 0.01, 0.04), trim, "head", taper=(0.2, 1))          # embossed brow spiral
    kit.cheek_guards(k, M, trim, x=0.118, y=-0.045, z=0.785, d=0.09, h=0.13, flare=4)
    k.box((0, 0.118, 0.83), (0.245, 0.03, 0.1), M, "head")
    k.box((0, 0.134, 0.774), (0.235, 0.03, 0.06), M, "head", rot=(28, 0, 0))
    k.box((0, 0.0, 1.0), (0.026, 0.2, 0.014), trim, "head")                            # crest holder
    u["_crest_top"] = Vector((0, 0.01, 1.0))


@kit.helmet("phrygian")  # Thracian / Phrygian helmet: tall apex curling forward, big cheek guards
def h_phrygian(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.01, 0.935), (0.25, 0.246, 0.15), M, "head", bevel=0.3)
    k.box((0, 0.0, 0.868), (0.26, 0.254, 0.016), trim, "head")
    # the apex: three tapering segments rising and curling forward
    pts = [Vector((0, 0.02, 0.98)), Vector((0, 0.0, 1.06)), Vector((0, -0.05, 1.11)), Vector((0, -0.1, 1.11))]
    rs = [0.1, 0.075, 0.05, 0.03]
    for i in range(3):
        k.cyl(pts[i], pts[i + 1], rs[i], rs[i + 1], 8, M, "head")
    k.ico(pts[3], 0.032, M, "head")
    k.box((0, -0.13, 0.872), (0.23, 0.03, 0.026), M, "head", taper=(1, 1.5))          # peak
    k.box((0, -0.145, 0.862), (0.2, 0.01, 0.012), trim, "head")
    kit.cheek_guards(k, M, trim, x=0.12, y=-0.035, z=0.78, d=0.11, h=0.15, flare=3)
    for sx in (-1, 1):  # bearded cheek-guard embossing
        k.box((sx * 0.133, -0.06, 0.75), (0.006, 0.05, 0.05), trim, "head", taper=(1, 0.5), rot=(0, sx * -3, 0))
    k.box((0, 0.118, 0.83), (0.24, 0.03, 0.1), M, "head")
    if u.get("side_plumes"):
        for sx in (-1, 1):
            b = Vector((sx * 0.12, 0.02, 0.93))
            k.cyl(b, b + Vector((sx * 0.06, 0.05, 0.2)), 0.024, 0.006, 5, u["side_plumes"], "head")
    u["_crest_top"] = Vector((0, -0.02, 1.1))


@kit.helmet("boeotian")  # cavalry helmet: domed bowl, wide flared brim folded down at the sides
def h_boeotian(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.005, 0.93), (0.245, 0.24, 0.16), M, "head", bevel=0.45)
    k.cyl((0, 0, 0.872), (0, 0, 0.884), 0.19, 0.19, 12, M, "head")
    kit.helm_band(k, 0.885, 0.13, trim, h=0.014, sides=12)
    for i in range(6):  # brim folds
        a = math.radians(30 + 60 * i)
        o = Vector((math.cos(a), math.sin(a), 0))
        k.box(o * 0.17 + Vector((0, 0, 0.85)), (0.08, 0.03, 0.05), M, "head", rot=(0, 0, math.degrees(a) + 90))
    k.cyl((0, 0, 0.865), (0, 0, 0.874), 0.196, 0.196, 12, trim, "head")
    k.box((0, -0.05, 0.99), (0.02, 0.18, 0.04), trim, "head")                          # front ridge
    u["_crest_top"] = Vector((0, 0.0, 1.0))


@kit.helmet("petasos")  # broad-brimmed felt travelling hat with a chin cord
def h_petasos(k, u):
    M = u.get("helmet_color", "linen")
    k.cyl((0, 0.01, 0.89), (0, 0.01, 1.0), 0.13, 0.1, 10, M, "head")
    k.cyl((0, 0.01, 0.9), (0, 0.01, 0.875), 0.124, 0.205, 12, M, "head")
    k.cyl((0, 0.01, 0.875), (0, 0.01, 0.868), 0.205, 0.205, 12, shade(M), "head")
    k.cyl((0, 0.01, 0.905), (0, 0.01, 0.925), 0.118, 0.114, 10, u.get("helmet_trim", shade(M)), "head")
    for sx in (-1, 1):
        k.box((sx * 0.105, -0.03, 0.8), (0.006, 0.006, 0.12), "leather_dark", "head", rot=(0, sx * 8, 0))


@kit.helmet("kausia")  # Macedonian flat felt beret
def h_kausia(k, u):
    M = u.get("helmet_color", "linen")
    k.cyl((0, 0.01, 0.885), (0, 0.01, 0.93), 0.126, 0.13, 12, M, "head")
    k.chamfer((0, 0.015, 0.95), (0.3, 0.29, 0.05), M, "head", bevel=0.45)
    k.cyl((0, 0.01, 0.89), (0, 0.01, 0.91), 0.132, 0.132, 12, u.get("helmet_trim", shade(M)), "head")


@kit.helmet("wreath")  # laurel wreath over the hair
def h_wreath(k, u):
    c = u.get("helmet_color", "laurel")
    k.ring((0, 0.005, 0.9), (0, 0.12, 1), 0.122, 14, (0.042, 0.024, 0.036), c, "head", color2=shade(c))
    k.ring((0, 0.005, 0.93), (0, 0.12, 1), 0.118, 12, (0.04, 0.022, 0.032), shade(c), "head", color2=c, start=14)
    for sx in (-1, 1):  # ribbon ends at the back
        k.box((sx * 0.03, 0.125, 0.85), (0.02, 0.01, 0.1), u.get("wreath_ribbon", "red"), "head", rot=(10, 0, 0))


# ---- gear ---------------------------------------------------------------------------
@kit.gear("linothorax", hands="")
def g_linothorax(k, J, u):
    """Layered linen cuirass: shoulder yoke laced down to the chest, waist band, trims."""
    c, tr = u.get("linothorax", "linen_white"), u.get("lino_trim", "bronze")
    for sx in (-1, 1):
        k.box((sx * 0.075, 0.0, 0.703), (0.1, 0.172, 0.03), c, "spine")                   # yoke over the shoulder
        k.box((sx * 0.07, -0.084, 0.668), (0.075, 0.014, 0.075), c, "spine", taper=(1, 1))  # yoke flap
        k.box((sx * 0.07, -0.092, 0.636), (0.075, 0.006, 0.012), tr, "spine")
        k.stud((sx * 0.07, -0.094, 0.66), 0.01, tr, "spine", n=(0, -1, 0))
        k.box((sx * 0.13, -0.002, 0.56), (0.008, 0.15, 0.2), shade(c), "spine")           # side seams
    k.box((0, -0.084, 0.505), (0.22, 0.012, 0.03), tr, "spine")                            # waist band
    k.box((0, -0.083, 0.545), (0.2, 0.01, 0.012), shade(c), "spine")
    if u.get("gorgon"):
        k.cyl((0, -0.08, 0.6), (0, -0.095, 0.6), 0.028, 0.028, 8, u["gorgon"], "spine")
        k.stud((0, -0.096, 0.6), 0.014, shade(u["gorgon"]), "spine", n=(0, -1, 0))


@kit.gear("sarissa", hands="R")
def g_sarissa(k, J, u):
    """The sarissa: a very long pike (iron leaf head, bronze butt-spike), held upright on
    the march and levelled two-handed by the "pike" attack."""
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.06, 1))).normalized()
    L, g = u.get("spear_len", 2.2), u.get("spear_grip", 0.22)
    a, b = w - d * L * g, w + d * L * (1 - g)
    k.cyl(a, b, 0.012, 0.01, 6, u.get("shaft", "wood"), "hand.R")
    k.cyl(a.lerp(b, 0.5) - d * 0.02, a.lerp(b, 0.5) + d * 0.02, 0.016, 0.016, 6, "bronze_dark", "hand.R")  # joining tube
    kit.grip_wrap(k, w, d, u.get("grip", "leather_dark"), "hand.R", r=0.0155, step=0.035)
    k.leaf(b, d, 0.13, 0.026, 0.009, u.get("spear_tip", "iron"), "hand.R", mid=0.3)
    k.cyl(b - d * 0.02, b + d * 0.01, 0.014, 0.012, 6, shade(u.get("spear_tip", "iron")), "hand.R")
    k.cyl(a, a - d * 0.1, 0.016, 0.0, 5, "bronze", "hand.R")
    if u.get("pennon"):
        side = d.cross(Vector((1, 0, 0))).normalized()
        k.box(None, (0.006, 0.12, 0.07), u["pennon"], "hand.R",
              mat=kit.basis_mat(Vector((1, 0, 0)), side, d, b - d * 0.12 + side * 0.06))


@kit.gear("aulos", hands="LR")
def g_aulos(k, J, u):
    """Double pipes from the mouth to the hands (bound to the head, so they stay at the lips)."""
    c, band = u.get("aulos_color", "wood_dark"), u.get("aulos_band", "bronze")
    for s, sx in (("R", -1), ("L", 1)):
        m = Vector((sx * 0.012, -0.112, 0.772))
        w = J["wrist_" + s]
        d = (w - m)
        end = m + d * 1.45
        k.cyl(m, end, 0.009, 0.014, 5, c, "head")
        k.cyl(end - d.normalized() * 0.03, end, 0.017, 0.022, 6, band, "head")
        k.cyl(m.lerp(end, 0.35), m.lerp(end, 0.38), 0.013, 0.013, 5, band, "head")
    k.box((0, -0.112, 0.782), (0.06, 0.012, 0.018), "leather_dark", "head")                # phorbeia (mouth band)
    k.box((0, -0.02, 0.8), (0.23, 0.2, 0.012), "leather_dark", "head", rot=(-10, 0, 0))


@kit.gear("pelte", hands="L")
def g_pelte(k, J, u):
    """Thracian crescent shield of wicker covered in hide."""
    C, U, V, N = kit.shield_frame(J, u)
    r = u.get("pelte_r", 0.16)
    field, rim = u.get("pelte_color", "leather_light"), u.get("pelte_rim", "leather_dark")

    def outline(sc):
        pts = []
        for i in range(9):  # outer arc through the bottom
            a = math.radians(160 + 220 * i / 8)
            pts.append((math.cos(a) * r * sc, math.sin(a) * r * sc))
        for i in range(5):  # the crescent notch
            a = math.radians(-25 - 130 * i / 4)
            pts.append((math.cos(a) * r * 0.62 * sc, r * 0.78 + math.sin(a) * r * 0.62 * sc))
        return pts
    k.prism(outline(1.08), U, V, N, C - N * 0.012, 0.02, rim, "forearm.L")
    k.prism(outline(1.0), U, V, N, C, 0.02, field, "forearm.L")
    for i in range(3):
        k.box(None, (r * 1.5, 0.008, 0.004), shade(field), "forearm.L",
              mat=kit.basis_mat(U, V, N, C + N * 0.011 + V * (-0.6 + i * 0.35) * r))
    k.stud(C + N * 0.012, 0.02, u.get("pelte_boss", "bronze"), "forearm.L", n=N)


# ---- emblems --------------------------------------------------------------------------
@kit.emblem("vergina_star")  # the Argead sun / star of Macedon
def e_vergina(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.cyl(F, F + N * 0.012, 0.03 * s, 0.03 * s, 8, ec, bone)
    for i in range(8):
        a = 2 * math.pi * i / 8
        k.strip(F, U, V, N, (math.cos(a) * 0.03 * s, math.sin(a) * 0.03 * s),
                (math.cos(a) * (0.12 if i % 2 == 0 else 0.095) * s, math.sin(a) * (0.12 if i % 2 == 0 else 0.095) * s),
                0.022 * s, 0.01, ec, bone, lift=0.004)


@kit.emblem("theban_club")  # the club of Herakles (Thebes / Boeotia)
def e_club(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.strip(F, U, V, N, (-0.09 * s, -0.1 * s), (-0.02 * s, -0.02 * s), 0.026 * s, 0.01, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (-0.03 * s, -0.03 * s), (0.02 * s, 0.03 * s), 0.045 * s, 0.011, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (0.01 * s, 0.02 * s), (0.07 * s, 0.09 * s), 0.07 * s, 0.012, ec, bone, lift=0.004)


@kit.emblem("sigma")  # Sicyon's sigma (a city of the coalition)
def e_sigma(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    for a, b in (((0.07, 0.09), (-0.07, 0.09)), ((-0.07, 0.09), (0.02, 0.0)), ((0.02, 0.0), (-0.07, -0.09)),
                 ((-0.07, -0.09), (0.07, -0.09))):
        k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), 0.026 * s, 0.01, ec, bone, lift=0.004)


# ---- poses ----------------------------------------------------------------------------
kit.POSES["aulos"] = {"lean": -2, "head": (-6, 0, 0),
                      "elbow_R": (-0.19, -0.1, 0.55), "wrist_R": (-0.07, -0.2, 0.64),
                      "elbow_L": (0.19, -0.1, 0.55), "wrist_L": (0.07, -0.2, 0.64),
                      "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}


# ---- attacks --------------------------------------------------------------------------
@kit.attack("pike")
def a_pike(c):
    """Sarissa: brought down level at the shoulder, the left hand closing on the shaft
    ahead of the right, then driven forward with the whole body; a slow, heavy recovery."""
    gap = 0.24
    sh_r = Vector(c["arms"]["R"][0])
    wl0 = Vector(c["arms"]["L"][2])
    keys = []
    for wrist, aim in (((0.06, 0.12, -0.1), (0.04, -1, 0.03)), ((0.0, -0.12, -0.08), (0.03, -1, -0.04)),
                       ((0.0, -0.1, -0.1), (0.03, -1, -0.06))):
        P = Pose(c)
        P.arm("R", wrist=wrist, aim=aim, pole=(1, 0.5, 0))
        wr = sh_r + Vector((-wrist[0], wrist[1], wrist[2]))
        P.arm("L", dw=tuple(wr + Vector(aim).normalized() * gap - wl0), pole=(1, 0.2, -0.6))
        keys.append(P)
    return body_keys(c, *keys, reach=0.8, twist=0.6, follow_t=0.7)


@kit.attack("aulos")
def a_aulos(c):
    """Piper: hunch and fill the lungs, then rear back and blast the pipes skyward."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.R("spine", x=12); P0.R("head", x=8)
    P1.R("spine", x=-12); P1.R("head", x=-16)
    P2.R("spine", x=-10); P2.R("head", x=-14)
    for s in "RL":
        P0.arm(s, dw=(0, 0.02, -0.03))
        P1.arm(s, dw=(0, -0.025, 0.055))
        P2.arm(s, dw=(0, -0.02, 0.045))
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.012, -0.022))
        for s in "RL":
            P0.R("thigh." + s, x=-8); P0.R("shin." + s, x=16)
        P1.R("hips", tr=(0, 0.0, 0.008))
    return std_keys(c, P0, P1, P2, follow_t=0.76)


kit.ATTACK_FROM_GEAR[:0] = [("sarissa", "pike"), ("aulos", "aulos")]
