"""L5 Achaean Army: Mycenaean / Homeric host. Boar's-tusk helmets, layered linen
linothorax, olive-green kilts, dark ox-hide figure-of-eight shields for the
Myrmidons, Dendra-style bronze plate for the champions. Boss: Achilles."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "achaean_green": "#5a7a52", "achaean_green_dark": "#34482f", "achaean_myrm": "#3b302a",
    "achaean_myrm_hi": "#65503c", "achaean_plume": "#f1e4bf", "achaean_plume_dark": "#c9b88a",
    "achaean_blond": "#c79a4e", "achaean_slate": "#57524c", "achaean_slate_dark": "#36322e",
}
SHADE_EXTRA = {"achaean_green": "achaean_green_dark", "achaean_green_dark": "black", "achaean_myrm": "black",
               "achaean_myrm_hi": "achaean_myrm", "achaean_plume": "achaean_plume_dark",
               "achaean_plume_dark": "linen_dark", "achaean_blond": "hair_brown",
               "achaean_slate": "achaean_slate_dark", "achaean_slate_dark": "black"}


def _sh(c):
    return SHADE_EXTRA.get(c) or kit.shade(c)


achaean_shield_frame = kit.shield_frame


def achaean_plate(k, F, U, V, N, x, y, w, h, ang, color, bone, lift=0.006, depth=0.012):
    a = math.radians(ang)
    u2 = U * math.cos(a) + V * math.sin(a)
    v2 = N.cross(u2).normalized()
    k.box(None, (w, h, depth), color, bone, mat=kit.basis_mat(u2, v2, N, F + U * x + V * y + N * lift))


def achaean_fig8(k, C, U, V, N, rx, ry, pinch, z0, z1, color, bone, n=24):
    """Figure-of-eight outline plate (two lobes, pinched waist) - now kit.Kit.plate."""
    k.plate(C, U, V, N, rx, ry, z0, z1, color, bone, pinch=pinch, n=n, waist=0.28)


# ---------------------------------------------------------------- helmets ----
@kit.helmet("achaean_tusk_helm")  # boar's-tusk helmet in custom colours, cheek guards + crest knob
def h_achaean_tusk(k, u):
    a, b = u.get("tusk_a", "bone"), u.get("tusk_b", "leather")
    for i, z in enumerate((0.875, 0.92, 0.965)):
        r = 0.13 - i * 0.022
        k.cyl((0, 0, z - 0.02), (0, 0, z + 0.025), r + 0.004, r - 0.014, 12, a if i % 2 == 0 else b, "head")
    k.cyl((0, 0, 0.99), (0, 0, 1.04), 0.06, 0.02, 8, b, "head")
    k.cyl((0, 0, 1.03), (0, 0, 1.075), 0.022, 0.03, 6, u.get("helmet_trim", "bronze"), "head")
    for sx in (-1, 1):
        k.box((sx * 0.117, -0.035, 0.795), (0.024, 0.09, 0.14), b, "head", taper=(1, 0.75))
        k.ico((sx * 0.13, -0.055, 0.8), 0.012, u.get("helmet_trim", "bronze"), "head")
    k.box((0, 0.115, 0.81), (0.23, 0.03, 0.1), b, "head")
    if u.get("tusk_tail"):  # horsehair tail from the knob
        k.beam((0, 0.02, 1.07), (0, 0.15, 0.98), 0.04, 0.05, u["tusk_tail"], "head")
        k.beam((0, 0.15, 0.98), (0, 0.19, 0.83), 0.035, 0.045, _sh(u["tusk_tail"]), "head")
    u["_crest_top"] = Vector((0, 0, 1.07))


@kit.helmet("achaean_plume_helm")  # rounded bronze helmet with a great sweeping horsehair plume
def h_achaean_plume(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    pl = u.get("plume", "achaean_plume")
    k.chamfer((0, 0.005, 0.925), (0.252, 0.247, 0.16), M, "head", bevel=0.42)
    k.box((0, 0.0, 0.866), (0.26, 0.254, 0.02), trim, "head")
    k.box((0, 0.0, 0.985), (0.035, 0.235, 0.03), trim, "head")         # ridge
    for i, z in enumerate((0.9, 0.94)):                                 # tusk-style bands
        k.cyl((0, 0, z - 0.008), (0, 0, z + 0.008), 0.128 - i * 0.01, 0.126 - i * 0.012, 12, trim, "head")
    for sx in (-1, 1):
        k.box((sx * 0.118, -0.045, 0.785), (0.025, 0.095, 0.14), M, "head", taper=(1, 0.7))
        k.ico((sx * 0.132, -0.07, 0.8), 0.013, trim, "head")
    k.box((0, 0.12, 0.81), (0.235, 0.032, 0.1), M, "head", rot=(20, 0, 0))
    k.box((0, -0.128, 0.875), (0.18, 0.025, 0.02), trim, "head")
    k.cyl((0, 0.0, 0.99), (0, 0.0, 1.05), 0.032, 0.024, 6, trim, "head")
    s = u.get("plume_size", 1.0)
    pts = [Vector(p) for p in ((0, -0.1, 1.03), (0, -0.065, 1.13), (0, 0.0, 1.185), (0, 0.065, 1.17),
                               (0, 0.11, 1.1), (0, 0.13, 1.0), (0, 0.13, 0.88))]
    pts = [Vector((0, p.y * s, 1.0 + (p.z - 1.0) * s)) for p in pts]
    ws = (0.07, 0.09, 0.1, 0.1, 0.085, 0.065)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        c = pl if i % 2 == 0 else _sh(pl)
        k.beam(a, b, ws[i] * s, 0.12 * s, c, "head", taper=(0.95, 0.9))
        k.ico(b, (ws[i] * 0.5 * s, 0.05 * s, 0.05 * s), pl, "head")


# ------------------------------------------------------------------- gear ----
@kit.gear("achaean_linothorax", hands="")  # layered linen corslet: shoulder flaps, ties, coloured bands
def g_achaean_lino(k, J, u):
    c = u.get("torso", "linen")
    band = u.get("lino_band", "achaean_green")
    for sx in (-1, 1):
        k.chamfer((sx * 0.072, 0.0, 0.712), (0.085, 0.175, 0.03), c, "spine", bevel=0.3, rot=(0, sx * 8, 0))
        k.box((sx * 0.072, -0.083, 0.672), (0.026, 0.012, 0.06), band, "spine")
        k.box((sx * 0.072, -0.083, 0.64), (0.034, 0.014, 0.018), u.get("lino_tie", "bronze_light"), "spine")
    for z in (0.53, 0.6):
        w = 0.21 + 0.07 * (z - 0.45) / 0.25 + 0.012
        k.box((0, -0.002, z), (w, 0.168, 0.026), band, "spine")


@kit.gear("achaean_dendra", hands="")  # Dendra-style bronze plate: hoops, tall collar, big shoulder guards
def g_achaean_dendra(k, J, u):
    b, b2 = u.get("dendra", "bronze"), u.get("dendra_hi", "bronze_light")
    for i, z in enumerate((0.48, 0.53, 0.58, 0.63)):
        w = 0.21 + 0.07 * (z - 0.45) / 0.25 + 0.018
        k.box((0, 0, z), (w, 0.172 + 0.004 * i, 0.034), b if i % 2 else b2, "spine")
    k.cyl((0, -0.004, 0.67), (0, -0.004, 0.745), 0.1, 0.078, 10, b, "spine")
    k.cyl((0, -0.004, 0.735), (0, -0.004, 0.75), 0.079, 0.079, 10, b2, "spine")
    for sx in (-1, 1):
        sh = J["shoulder_" + ("L" if sx > 0 else "R")]
        k.chamfer(sh + Vector((sx * 0.02, 0, 0.0)), (0.11, 0.17, 0.09), b2, "spine", bevel=0.35, rot=(0, sx * 25, 0))
        k.box(sh + Vector((sx * 0.05, 0, -0.045)), (0.04, 0.15, 0.03), b, "spine", rot=(0, sx * 25, 0))
    for i, (z, r) in enumerate(((0.43, 0.13), (0.37, 0.142))):   # hip hoops
        k.cyl((0, 0, z), (0, 0, z - 0.045), r, r + 0.007, 10, b if i % 2 else b2, "hips", twist=0.31)


@kit.gear("achaean_fig8_shield")  # Mycenaean figure-of-eight ox-hide body shield
def g_achaean_fig8(k, J, u):
    C, U, V, N = achaean_shield_frame(J, u)
    r = u.get("shield_r", 0.17)
    rx, ry = r * 1.05, r * 1.75
    rim, field = u.get("shield_rim", "leather_dark"), u.get("shield_field", "achaean_myrm_hi")
    achaean_fig8(k, C, U, V, N, rx * 1.06, ry * 1.04, 0.32, -0.035, 0.0, rim, "forearm.L")
    achaean_fig8(k, C, U, V, N, rx, ry, 0.32, 0.0, 0.014, field, "forearm.L")
    k.beam(C + V * ry * 0.95 + N * 0.016, C - V * ry * 0.95 + N * 0.016, 0.028, 0.018, rim, "forearm.L", up=N)
    spots = u.get("hide_spots", "achaean_plume")
    for (x, y, w, h) in ((-0.5, 0.5, 0.3, 0.16), (0.45, 0.35, 0.22, 0.12), (-0.35, -0.45, 0.24, 0.14),
                         (0.5, -0.6, 0.2, 0.12), (0.2, 0.75, 0.18, 0.08)):
        achaean_plate(k, C + N * 0.014, U, V, N, x * rx, y * ry, w * rx, h * ry, 0, spots, "forearm.L",
                      lift=0.002, depth=0.006)


@kit.gear("achaean_ant_emblem", hands="")  # Myrmidon ("ant-men") emblem on a round shield face
def g_achaean_ant(k, J, u):
    C, U, V, N = achaean_shield_frame(J, u)
    F = C + N * 0.016
    R = u.get("shield_r", 0.175) * 0.84
    c = u.get("ant_color", "achaean_plume")
    for (x, y, w, h, ang) in ((0, 0.42, 0.2, 0.18, 0), (0, 0.12, 0.17, 0.3, 0), (0, -0.32, 0.3, 0.46, 0),
                              (-0.06, 0.6, 0.04, 0.2, 30), (0.06, 0.6, 0.04, 0.2, -30)):
        achaean_plate(k, F, U, V, N, x * R, y * R, w * R, h * R, ang, c, "forearm.L", lift=0.007)
    for sx in (-1, 1):
        for (y, ang) in ((0.22, 25), (0.12, 0), (0.02, -25)):
            achaean_plate(k, F, U, V, N, sx * 0.22 * R, y * R + sx * 0, 0.34 * R, 0.045 * R, sx * ang, c,
                          "forearm.L", lift=0.006)


@kit.gear("achaean_rings_emblem", hands="")  # concentric rings on a round shield (Achilles)
def g_achaean_rings(k, J, u):
    C, U, V, N = achaean_shield_frame(J, u)
    F = C + N * 0.016
    r = u.get("shield_r", 0.175)
    cols = u.get("ring_colors", ("gold", "achaean_green", "bronze_light", "achaean_green_dark"))
    for i, (f, c) in enumerate(zip((0.7, 0.54, 0.38, 0.22), cols)):
        k.cyl(F + N * (0.002 + i * 0.003), F + N * (0.006 + i * 0.003), r * f, r * f, 16, c, "forearm.L")
    k.cyl(F + N * 0.015, F + N * 0.05, r * 0.12, r * 0.04, 10, "gold", "forearm.L")


@kit.gear("achaean_pennant_banner", hands="R")  # pole with swallow-tailed pennant and horns-of-consecration finial
def g_achaean_pennant(k, J, u):
    w = J["wrist_R"]
    x, y = w.x, w.y
    a, b = Vector((x, y, 0.0)), Vector((x, y, 1.42))
    k.cyl(a, b, 0.014, 0.014, 6, "wood", "hand.R")
    g = u.get("finial", "gold")
    k.box(b + Vector((0, 0, 0.015)), (0.12, 0.035, 0.03), g, "hand.R")
    for sx in (-1, 1):
        k.cyl(b + Vector((sx * 0.045, 0, 0.03)), b + Vector((sx * 0.07, 0, 0.13)), 0.016, 0.004, 5, g, "hand.R")
    k.cyl(b + Vector((0, 0, 0.03)), b + Vector((0, 0, 0.07)), 0.012, 0.012, 5, g, "hand.R")
    c1, c2 = u.get("flag", "achaean_green"), u.get("flag2", "achaean_plume")
    L, top = 0.4, 1.38
    for i, (z, c) in enumerate(((top - 0.035, c1), (top - 0.1, c2), (top - 0.165, c1))):
        k.box((x, y + L * 0.5, z), (0.014, L, 0.066), c, "hand.R")
    for sz in (-1, 1):  # swallow tail
        k.box((x, y + L + 0.06, top - 0.1 + sz * 0.05), (0.014, 0.12, 0.09), c1, "hand.R", rot=(sz * -20, 0, 0))
    k.box((x, y + 0.02, top - 0.1), (0.03, 0.04, 0.22), "leather_dark", "hand.R")


# ------------------------------------------------------------------- poses ---
kit.POSES["achaean_sword_high"] = {  # sword raised high, free hand out for balance
    **kit.LUNGE, "lean": 6, "twist": -14, "head": (0, 0, 10),
    "elbow_R": (-0.27, 0.07, 0.72), "wrist_R": (-0.22, 0.03, 0.86), "sword_dir": (0.15, 0.35, 1),
    "elbow_L": (0.23, -0.06, 0.52), "wrist_L": (0.2, -0.17, 0.48)}
kit.POSES["achaean_myrm_crouch"] = {  # hunched behind the body shield, spear angled up from the hip
    "lean": 13, "twist": -10, "head": (-10, 0, 8),
    "elbow_L": (0.2, -0.07, 0.52), "wrist_L": (0.11, -0.19, 0.5),
    "shield_normal": (0.2, -1, 0.05), "shield_offset": (0.0, -0.04, -0.02),
    "elbow_R": (-0.23, 0.02, 0.5), "wrist_R": (-0.2, -0.1, 0.47),
    "spear_dir": (0.06, -0.75, 0.66), "spear_grip": 0.42, "spear_len": 1.2,
    "knee_L": (0.11, -0.09, 0.22), "ankle_L": (0.12, -0.13, 0.055),
    "knee_R": (-0.11, 0.05, 0.21), "ankle_R": (-0.12, 0.1, 0.055)}
kit.POSES["achaean_achilles"] = {  # spear cocked overhead, shield driven forward, deep lunge
    "lean": 11, "twist": -20, "head": (-6, 0, 14),
    "elbow_R": (-0.26, 0.07, 0.76), "wrist_R": (-0.19, -0.01, 0.9),
    "spear_dir": (0.06, -1, -0.16), "spear_grip": 0.55, "spear_len": 1.35,
    "elbow_L": (0.22, -0.08, 0.55), "wrist_L": (0.15, -0.22, 0.56),
    "shield_normal": (0.4, -1, 0.1), "shield_offset": (0.03, -0.04, 0.0),
    "knee_L": (0.13, -0.11, 0.22), "ankle_L": (0.15, -0.18, 0.055),
    "knee_R": (-0.12, 0.08, 0.21), "ankle_R": (-0.15, 0.17, 0.055)}


# ------------------------------------------------------------ attack clips --
# Spear attacks come from the kit ATTACKS registry; old names kept as aliases.
kit.ATTACKS["achaean_thrust"] = kit.ATTACKS["thrust"]
kit.ATTACKS["achaean_couch"] = kit.ATTACKS["couch"]

# ------------------------------------------------------------------ faction --
FACTION = {
    "id": "achaean_army", "level": 5, "age": 1, "name": "Achaean Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "torso": "linen",
              "torso_detail": "tunic", "kilt": "achaean_green", "hem": "achaean_green_dark", "feet": "leather",
              "helmet": "boar_tusk", "helmet_trim": "bronze", "belt": "leather", "buckle": "bronze_light",
              "shield_field": "achaean_green", "shield_rim": "bronze", "emblem": None,
              "flag": "achaean_green", "skin_shade": "skin_dark"},
    "units": {
        "achaean_swordsmen": {"role": "Melee infantry", "pose": "achaean_sword_high", "torso": "linen",
                              "pteruges": "linen_dark", "lino_band": "achaean_green", "leg_wraps": "linen",
                              "blade": "bronze_light", "blade_len": 0.36, "attack": "swing",
                              "gear": ["sword", "achaean_linothorax"]},
        "myrmidon_spearmen": {"role": "Spear infantry", "pose": "achaean_myrm_crouch", "helmet": "achaean_tusk_helm",
                              "tusk_a": "achaean_myrm_hi", "tusk_b": "achaean_myrm", "helmet_trim": "bronze_dark",
                              "tusk_tail": "achaean_myrm", "torso": "achaean_myrm", "torso_hi": "achaean_myrm_hi",
                              "torso_detail": "scale", "kilt": "achaean_myrm", "hem": "bronze_dark",
                              "sleeve": "achaean_myrm", "greaves": "achaean_myrm_hi", "beard": "hair_black",
                              "hair": "hair_black", "shield_field": "achaean_myrm_hi", "shield_rim": "achaean_myrm",
                              "hide_spots": "achaean_plume_dark", "shield_r": 0.17, "busy_L": True,
                              "spear_tip": "bronze", "attack": "thrust",
                              "gear": ["spear", "achaean_fig8_shield"]},
        "achaean_archers": {"role": "Ranged infantry", "pose": "bow", "kneel": "R", "bow_recurve": 0.04,
                            "helmet": "cap", "helmet_color": "achaean_green",
                            "torso": "linen", "sleeve": "linen", "beard": None, "leg_wraps": "achaean_green_dark",
                            "quiver_color": "leather", "fletch": "achaean_plume", "gear": ["bow", "quiver"]},
        "war_standard_bearer": {"role": "Signal support", "pose": "banner", "torso": "linen", "sleeve": "linen",
                                "kilt": "linen", "hem": "achaean_green", "strap": "achaean_green",
                                "flag": "achaean_green", "flag2": "achaean_plume", "attack": "wave",
                                "gear": ["achaean_pennant_banner"]},
        "myrmidon_champions": {"role": "Elite infantry", "pose": "sword_strike", "scale": 1.15,
                               "helmet": "achaean_plume_helm", "plume": "achaean_myrm", "plume_size": 0.85,
                               "helmet_color": "bronze", "torso": "bronze", "torso_detail": "plain",
                               "kilt": "achaean_myrm", "hem": "bronze_dark", "greaves": "bronze",
                               "bracers": "bronze_dark", "beard": "hair_black", "hair": "hair_black",
                               "shield_r": 0.18, "shield_field": "achaean_myrm", "shield_rim": "bronze",
                               "ant_color": "bronze_light", "blade_len": 0.36, "attack": "swing",
                               "gear": ["sword", "shield", "achaean_ant_emblem", "achaean_dendra"]},
        "greek_chariot_guard": {"role": "Chariot", "type": "chariot", "chariot_color": "achaean_slate",
                                "chariot_trim": "bronze", "chariot_emblem": "achaean_plume", "plume": "achaean_plume",
                                "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
                                "crew": [{"pose": "drive", "helmet": None, "hair": "hair_black", "beard": "hair_black",
                                          "torso": "achaean_green", "sleeve": "achaean_green", "at": (0.12, 0.18)},
                                         {"pose": "spear_ready", "torso": "linen", "lino_band": "achaean_green",
                                          "shield_r": 0.15, "emblem": "boss", "attack": "couch",
                                          "at": (-0.08, 0.26),
                                          "gear": ["spear", "shield", "achaean_linothorax"]}]},
        "achilles": {"role": "Featured boss", "boss": True, "pose": "achaean_achilles", "beard": None,
                     "hair": "achaean_blond", "long_hair": True,
                     "helmet": "achaean_plume_helm", "helmet_color": "gold", "helmet_trim": "bronze_light",
                     "plume": "achaean_plume", "plume_size": 1.2,
                     "torso": "gold", "torso_hi": "bronze_light", "torso_detail": "scale", "torso_trim": "bronze_light",
                     "pauldrons": "gold", "cape": "achaean_green", "clasp": "gold", "kilt": "achaean_green",
                     "hem": "gold", "pteruges": "bronze_light", "greaves": "gold", "bracers": "gold",
                     "armbands": "gold", "shield_r": 0.21, "shield_rim": "gold", "shield_field": "achaean_green_dark",
                     "spear_tip": "gold", "spear_head_style": "broad", "boss_banner": "achaean_green",
                     "boss_banner2": "achaean_plume", "boss_emblem": "sun", "boss_emblem_color": "gold",
                     "glow": "glow_green", "glow2": "glow_olive", "boss_ring": "flames", "boss_trim": "bronze_light",
                     "boss_banner_style": "pennant", "attack": "thrust",
                     "gear": ["spear", "shield", "achaean_rings_emblem"]},
    },
}
