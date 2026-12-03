"""L3 Trojan Army: Anatolian bronze scale, Trojan-blue kilts and shields,
Phrygian-peaked helmets, cream ox-hide body shields. Boss: Hector."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "trojan_blue": "#3b5a8c", "trojan_blue_dark": "#22345a", "trojan_cream": "#e8d6ab",
    "trojan_cream_dark": "#b9a276", "trojan_wine": "#962b26", "trojan_wine_dark": "#5e1714",
}
SHADE_EXTRA = {"trojan_blue": "trojan_blue_dark", "trojan_blue_dark": "black", "trojan_cream": "trojan_cream_dark",
               "trojan_cream_dark": "leather_light", "trojan_wine": "trojan_wine_dark", "trojan_wine_dark": "black"}


def _sh(c):
    return SHADE_EXTRA.get(c) or kit.shade(c)


# ---------------------------------------------------------------- helpers ----
def trojan_oval(k, C, U, V, N, rx, ry, pinch, z0, z1, color, bone, n=20):
    """Flat (possibly waisted) oval plate between N-offsets z0..z1 (now kit.Kit.plate)."""
    k.plate(C, U, V, N, rx, ry, z0, z1, color, bone, pinch=pinch, n=n, waist=0.3)


trojan_shield_frame = kit.shield_frame


# ---------------------------------------------------------------- helmets ----
@kit.helmet("trojan_helm")  # bronze dome with forward Phrygian peak, brow visor, long cheek guards
def h_trojan_helm(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.008, 0.93), (0.25, 0.245, 0.16), M, "head", bevel=0.4)
    k.box((0, 0.0, 0.868), (0.26, 0.254, 0.02), trim, "head")
    k.box((0, -0.135, 0.875), (0.23, 0.05, 0.018), trim, "head", rot=(-18, 0, 0))   # brow visor
    for sx in (-1, 1):
        k.box((sx * 0.117, -0.045, 0.785), (0.026, 0.095, 0.14), M, "head", taper=(1, 0.7))
        k.ico((sx * 0.131, -0.07, 0.8), 0.012, trim, "head")
    k.box((0, 0.125, 0.8), (0.24, 0.035, 0.11), M, "head", rot=(20, 0, 0))            # neck guard
    if u.get("crest"):
        k.box((0, 0.0, 1.0), (0.03, 0.2, 0.04), trim, "head")
        u["_crest_top"] = Vector((0, 0.01, 1.02))
    else:  # forward-curling Phrygian apex
        k.cyl((0, 0.01, 0.98), (0, -0.03, 1.06), 0.07, 0.04, 8, M, "head")
        k.cyl((0, -0.03, 1.06), (0, -0.085, 1.07), 0.04, 0.012, 6, M, "head")
        k.ico((0, -0.088, 1.07), 0.016, trim, "head")


@kit.helmet("trojan_phrygian_cap")  # soft felt cap with flopping tip and ear flaps (archers)
def h_trojan_cap(k, u):
    c = u.get("helmet_color", "trojan_blue_dark")
    k.chamfer((0, 0.01, 0.925), (0.245, 0.24, 0.13), c, "head", bevel=0.35)
    k.cyl((0, 0.0, 0.96), (0, -0.03, 1.07), 0.095, 0.05, 8, c, "head")
    k.cyl((0, -0.03, 1.07), (0, -0.11, 1.04), 0.05, 0.018, 6, c, "head")
    k.box((0, 0, 0.872), (0.25, 0.245, 0.022), u.get("helmet_trim", "trojan_cream"), "head")
    for sx in (-1, 1):
        k.box((sx * 0.117, 0.0, 0.8), (0.024, 0.1, 0.14), c, "head", taper=(1, 0.8))
    k.box((0, 0.11, 0.82), (0.22, 0.03, 0.12), c, "head")


# ------------------------------------------------------------------- gear ----
@kit.gear("trojan_oval_shield")  # tall cream ox-hide body shield, slightly waisted, central rib
def g_trojan_oval(k, J, u):
    C, U, V, N = trojan_shield_frame(J, u)
    r = u.get("shield_r", 0.19)
    rx, ry = r, r * 1.55
    rim, field = u.get("shield_rim", "leather_dark"), u.get("shield_field", "trojan_cream")
    trojan_oval(k, C, U, V, N, rx * 1.06, ry * 1.04, 0.12, -0.03, 0.0, rim, "forearm.L")
    trojan_oval(k, C, U, V, N, rx, ry, 0.12, 0.0, 0.014, field, "forearm.L")
    k.beam(C + V * ry * 0.92 + N * 0.016, C - V * ry * 0.92 + N * 0.016, 0.03, 0.016, rim, "forearm.L", up=N)
    kit.EMBLEMS["boss"](k, C + N * 0.014, U, V, N, u, u.get("emblem_color", "bronze"), "forearm.L")
    for sv in (-1, 1):  # rim rivets
        for x in (-0.7, 0.0, 0.7):
            k.stud(C + U * x * rx + V * sv * ry * (0.96 - 0.25 * abs(x)) + N * 0.014, 0.009, rim, "forearm.L", n=N)
    for (x, y) in ((-0.45, 0.45), (0.4, -0.5), (0.5, 0.25)):  # hide spots
        k.box(None, (rx * 0.22, ry * 0.12, 0.004), _sh(field), "forearm.L",
              mat=kit.basis_mat(U, V, N, C + U * x * rx + V * y * ry + N * 0.016))


def trojan_plate(k, F, U, V, N, x, y, w, h, ang, color, bone, lift=0.006, depth=0.012):
    """Flat box on a shield face: centre (x, y), size w x h, rotated ang deg in-plane."""
    a = math.radians(ang)
    u2 = U * math.cos(a) + V * math.sin(a)
    v2 = N.cross(u2).normalized()
    k.box(None, (w, h, depth), color, bone, mat=kit.basis_mat(u2, v2, N, F + U * x + V * y + N * lift))


@kit.gear("trojan_horse_emblem", hands="")  # cream horse head (the horse-taming Trojans) on the shield face
def g_trojan_horse(k, J, u):
    C, U, V, N = trojan_shield_frame(J, u)
    F = C + N * 0.016
    R = u.get("shield_r", 0.175) * 0.84 * 1.2
    ec, mc = u.get("horse_emblem_color", "trojan_cream"), u.get("horse_mane", "trojan_wine")
    for (x, y, w, h, ang, c, lift) in (
            (-0.12, -0.28, 0.34, 0.56, -22, ec, 0.006),   # neck
            (-0.04, 0.26, 0.34, 0.3, 0, ec, 0.007),       # skull
            (0.17, 0.12, 0.5, 0.24, -38, ec, 0.008),      # long face
            (-0.13, 0.48, 0.09, 0.2, 12, ec, 0.006),      # ear
            (-0.34, -0.12, 0.12, 0.66, -22, mc, 0.009),   # mane
            (-0.24, 0.32, 0.16, 0.14, 20, mc, 0.009),     # forelock
            (0.0, 0.28, 0.07, 0.07, 0, "black", 0.012),   # eye
            (-0.16, -0.58, 0.44, 0.06, 0, mc, 0.009)):    # neck cut
        trojan_plate(k, F, U, V, N, x * R, y * R, w * R, h * R, ang, c, "forearm.L", lift=lift)


@kit.gear("trojan_lituus_horn", hands="R")  # tall J-shaped war horn raised above the head
def g_trojan_horn(k, J, u):
    w = J["wrist_R"]
    c = u.get("horn_color", "bronze")
    k.cyl(w + Vector((0.0, -0.01, -0.02)), Vector((-0.02, -0.12, 0.79)), 0.012, 0.014, 6, c, "hand.R")
    pts = [w + Vector(p) for p in ((0, 0, -0.02), (0.01, -0.01, 0.14), (0.02, -0.02, 0.28), (0.02, -0.06, 0.38),
                                     (0.02, -0.13, 0.42), (0.02, -0.2, 0.39), (0.02, -0.24, 0.32))]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.cyl(a, b, 0.017 + i * 0.004, 0.019 + i * 0.005, 8, c, "hand.R")
    e = pts[-1]
    k.cyl(e, e + Vector((0, -0.02, -0.07)), 0.045, 0.075, 12, c, "hand.R")
    k.cyl(e + Vector((0, -0.02, -0.07)), e + Vector((0, -0.022, -0.078)), 0.075, 0.075, 12, kit.shade(c), "hand.R")
    for p in pts[1:4]:
        k.cyl(p - Vector((0, 0, 0.012)), p + Vector((0, 0, 0.012)), 0.028, 0.028, 8, kit.shade(c), "hand.R")
    k.cyl(w + Vector((0, -0.01, 0.06)), w + Vector((0, -0.012, 0.09)), 0.02, 0.02, 8, "trojan_blue", "hand.R")


# ------------------------------------------------------------------- poses ---
kit.POSES["trojan_shieldwall"] = {
    "lean": 6, "twist": -8, "head": (0, 0, 6),
    "elbow_L": (0.2, -0.07, 0.52), "wrist_L": (0.11, -0.2, 0.5),
    "shield_normal": (0.15, -1, 0.03), "shield_offset": (0.0, -0.04, 0.0),
    "elbow_R": (-0.22, 0.02, 0.5), "wrist_R": (-0.2, -0.08, 0.43), "sword_dir": (0.05, -0.55, 0.85),
    "knee_L": (0.1, -0.07, 0.22), "ankle_L": (0.11, -0.1, 0.055),
    "knee_R": (-0.1, 0.03, 0.22), "ankle_R": (-0.11, 0.05, 0.055)}
kit.POSES["trojan_spear_lunge"] = {
    **kit.LUNGE, "lean": 7, "twist": -12, "head": (0, 0, 10),
    "elbow_R": (-0.24, 0.03, 0.56), "wrist_R": (-0.2, -0.08, 0.62),
    "spear_dir": (0.08, -1, 0.5), "spear_grip": 0.45,
    "elbow_L": (0.2, -0.09, 0.53), "wrist_L": (0.15, -0.21, 0.52)}
kit.POSES["trojan_hector"] = {  # noble defender: wide braced stance, great shield forward, spear planted upright
    "lean": 2, "twist": -10, "head": (-8, 0, 8),
    "elbow_L": (0.22, -0.06, 0.53), "wrist_L": (0.15, -0.2, 0.52),
    "shield_normal": (0.35, -1, 0.0), "shield_offset": (0.03, -0.04, 0.0),
    "elbow_R": (-0.26, -0.01, 0.53), "wrist_R": (-0.27, -0.09, 0.6),
    "spear_dir": (0.0, -0.06, 1), "spear_grip": 0.42, "spear_len": 1.3,
    "knee_L": (0.13, -0.07, 0.22), "ankle_L": (0.15, -0.11, 0.055),
    "knee_R": (-0.13, 0.03, 0.22), "ankle_R": (-0.15, 0.06, 0.055)}

# ------------------------------------------------------------ attack clips --
# Spear attacks now live in the kit ATTACKS registry ("thrust" drives along the
# spear's line, "couch" levels an upright spear and charges). Old names kept.
kit.ATTACKS["trojan_thrust"] = kit.ATTACKS["thrust"]
kit.ATTACKS["trojan_couch"] = kit.ATTACKS["couch"]

# ------------------------------------------------------------------ faction --
FACTION = {
    "id": "trojan_army", "level": 3, "age": 1, "name": "Trojan Army",
    "style": {"skin": "skin_tan", "hair": "hair_black", "torso": "bronze", "torso_hi": "bronze_dark",
              "torso_detail": "scale", "kilt": "trojan_blue", "hem": "trojan_cream", "feet": "leather",
              "helmet": "trojan_helm", "helmet_trim": "bronze_dark", "belt": "leather_dark", "buckle": "bronze_light",
              "shield_field": "trojan_blue", "shield_rim": "bronze", "emblem": None, "flag": "trojan_blue",
              "skin_shade": "skin_dark"},
    "units": {
        "trojan_shieldbearers": {"role": "Shield infantry", "pose": "trojan_shieldwall", "busy_L": True,
                                 "shield_field": "trojan_cream", "shield_rim": "leather_dark", "shield_r": 0.19,
                                 "bracers": "leather", "attack": "swing",
                                 "gear": ["sword", "trojan_oval_shield"]},
        "trojan_spearmen": {"role": "Spear infantry", "pose": "trojan_spear_lunge", "torso": "leather_light",
                            "torso_hi": "leather", "sleeve": "trojan_cream", "greaves": None,
                            "leg_wraps": "trojan_cream", "spear_len": 1.25, "attack": "thrust", "gear": ["spear"]},
        "trojan_archers": {"role": "Ranged infantry", "pose": "bow", "helmet": "trojan_phrygian_cap",
                           "torso": "trojan_cream", "torso_detail": "tunic", "sleeve": "trojan_cream",
                           "leg_wraps": "trojan_blue_dark", "quiver_color": "trojan_wine", "fletch": "trojan_cream",
                           "bow": "wood_dark", "bow_recurve": 0.05, "gear": ["bow", "quiver"]},
        "trojan_signalers": {"role": "Signal support", "pose": "horn", "helmet": None, "beard": "hair_black",
                             "torso": "trojan_cream", "torso_detail": "tunic", "strap": "trojan_blue",
                             "armbands": "bronze", "gear": ["trojan_lituus_horn"], "attack": "horn"},
        "trojan_chariots": {"role": "Chariot", "type": "chariot", "chariot_color": "trojan_blue",
                            "chariot_trim": "bronze", "chariot_emblem": "trojan_cream", "plume": "trojan_wine",
                            "horse": {"coat": "horse_bay", "mane": "horse_black"},
                            "crew": [{"pose": "drive", "helmet": None, "beard": "hair_black",
                                      "torso": "trojan_blue", "torso_detail": "tunic", "sleeve": "trojan_blue", "at": (0.12, 0.18)},
                                     {"pose": "spear_ready", "crest": "trojan_wine", "crest_size": 0.11,
                                      "shield_r": 0.16, "emblem": "boss", "attack": "couch", "at": (-0.08, 0.26),
                                      "gear": ["spear", "shield"]}]},
        "trojan_royal_guard": {"role": "Elite infantry", "pose": "sword_ready", "scale": 1.15,
                               "crest": "trojan_blue", "crest2": "trojan_cream", "crest_size": 0.14,
                               "cape": "trojan_cream", "clasp": "bronze_light", "torso_hi": "bronze_light",
                               "torso_trim": "bronze_dark", "greaves": "bronze", "bracers": "bronze_dark",
                               "pteruges": "trojan_cream", "shield_r": 0.18, "emblem": "boss",
                               "emblem_color": "bronze_light", "blade": "bronze_light",
                               "gear": ["sword", "shield"]},
        "hector": {"role": "Featured boss", "boss": True, "pose": "trojan_hector", "beard": "hair_black",
                   "helmet_trim": "gold", "crest": "trojan_wine", "crest2": "gold", "crest_size": 0.19,
                   "torso_detail": "muscle", "torso": "bronze", "torso_hi": "bronze_light", "torso_trim": "gold",
                   "cape": "trojan_wine", "clasp": "gold", "pauldrons": "bronze_light", "pteruges": "trojan_cream",
                   "greaves": "gold", "bracers": "gold", "shield_r": 0.22, "shield_rim": "gold",
                   "shield_field": "trojan_blue", "horse_emblem_color": "trojan_cream", "horse_mane": "gold",
                   "boss_banner": "trojan_blue", "boss_banner2": "trojan_cream", "boss_emblem_color": "trojan_cream",
                   "glow": "glow_blue", "glow2": "glow_cyan", "boss_ring": "studded", "boss_trim": "bronze_light",
                   "boss_banner_style": "square", "boss_emblem": "disc", "attack": "couch",
                   "gear": ["spear", "shield", "trojan_horse_emblem"]},
    },
}
