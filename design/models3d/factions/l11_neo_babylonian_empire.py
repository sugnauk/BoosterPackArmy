"""L11 Neo-Babylonian Empire: Ishtar-gate lapis blue and gold, rosette bands,
striding-lion shields, bronze crested helmets, tall striped shields."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "babylon_blue": "#2556b8", "babylon_blue_dark": "#16336f",
    "babylon_gold": "#ebbb3c", "babylon_gold_dark": "#a87d1e",
    "babylon_brick": "#b5835a",
}
SHADE_EXTRA = {"babylon_blue": "babylon_blue_dark", "babylon_blue_dark": "black",
               "babylon_gold": "babylon_gold_dark", "babylon_gold_dark": "bronze_dark",
               "babylon_brick": "leather_light"}

# ---- poses -------------------------------------------------------------------
kit.POSES["babylon_volley"] = {  # levy archer loosing a high arcing volley
    "lean": -6, "twist": -26, "head": (-14, 0, 24),
    "elbow_L": (0.14, -0.12, 0.72), "wrist_L": (0.08, -0.22, 0.84),
    "elbow_R": (-0.21, 0.06, 0.64), "wrist_R": (-0.06, -0.06, 0.66),
    "knee_L": (0.11, -0.08, 0.22), "ankle_L": (0.12, -0.12, 0.055),
    "knee_R": (-0.10, 0.04, 0.215), "ankle_R": (-0.11, 0.08, 0.055),
}
kit.POSES["babylon_champion"] = {  # blade raised high over the lion shield
    **kit.SHIELD_UP, **kit.LUNGE, "lean": 6, "twist": -18, "head": (-4, 0, 12),
    "elbow_R": (-0.26, 0.05, 0.76), "wrist_R": (-0.20, 0.0, 0.92),
    "sword_dir": (0.25, 0.25, 1),
}


shield_frame = kit.shield_frame


# ---- gear --------------------------------------------------------------------
@kit.emblem("babylon_lion")  # striding Ishtar-gate lion: usable as u["emblem"] on any kit shield
def e_lion(k, F, U, V, N, u, ec, bone):
    F = F + N * 0.002
    c = u.get("lion_color", "babylon_gold")
    m = u.get("lion_mane", "babylon_gold_dark")
    s = u.get("lion_scale", 1.0)
    S = lambda a, b, w, lift=0.004, col=c: k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s),
                                                    w * s, 0.01, col, "forearm.L", lift=lift)
    S((-0.06, 0.0), (0.045, 0.005), 0.05)                     # body
    S((0.05, 0.02), (0.075, 0.035), 0.065, 0.006, m)          # mane
    S((0.075, 0.035), (0.1, 0.03), 0.04, 0.008)               # head / muzzle
    for x0, x1 in ((-0.05, -0.065), (-0.025, -0.02), (0.03, 0.025), (0.05, 0.062)):
        S((x0, -0.01), (x1, -0.065), 0.016)                   # legs
    S((-0.065, 0.005), (-0.095, 0.045), 0.012)               # tail
    S((-0.095, 0.045), (-0.085, 0.06), 0.02, 0.006, m)       # tail tuft


@kit.gear("babylon_lion_emblem", hands="")  # old gear name, kept for compatibility
def g_lion(k, J, u):
    C, U, V, N = shield_frame(J, u)
    e_lion(k, C + N * 0.016, U, V, N, u, u.get("lion_color", "babylon_gold"), "forearm.L")


@kit.gear("babylon_rosettes", hands="")  # Ishtar-gate rosette band across chest and kilt hem
def g_rosettes(k, J, u):
    c1, c2 = u.get("rosette", "babylon_gold"), u.get("rosette2", "white")
    for i in range(5 if u.get("rosette_chest", True) else 0):
        x = -0.1 + i * 0.05
        k.box((x, -0.083, 0.645), (0.026, 0.01, 0.026), c1, "spine", rot=(0, 45, 0))
        k.box((x, -0.087, 0.645), (0.01, 0.01, 0.01), c2, "spine")
    hb = u.get("skirt_bottom", 0.29)
    k.ring((0, 0, hb + 0.035), (0, 0, 1), 0.152, 12, (0.024, 0.012, 0.024), c1, "hips", color2=c2,
           start=190, arc=160)


@kit.gear("babylon_dragon_drum", hands="")  # gold mushhushshu dragon panel on the drum
def g_dragon_drum(k, J, u):
    c = Vector(u.get("drum_pos", (0, -0.2, 0.40)))
    r = u.get("drum_r", 0.11)
    g = "babylon_gold"
    f = c + Vector((0, -r - 0.004, 0))
    k.box(f + Vector((0, 0, 0)), (0.08, 0.01, 0.022), g, "spine")               # body
    k.box(f + Vector((0.05, 0, 0.025)), (0.018, 0.01, 0.05), g, "spine", rot=(0, -20, 0))  # neck
    k.box(f + Vector((0.065, 0, 0.05)), (0.03, 0.01, 0.014), g, "spine")         # head
    k.box(f + Vector((0.06, 0, 0.065)), (0.006, 0.01, 0.02), g, "spine")         # horn
    k.box(f + Vector((-0.05, 0, 0.015)), (0.03, 0.01, 0.01), g, "spine", rot=(0, 30, 0))  # tail
    for x in (-0.025, 0.025):
        k.box(f + Vector((x, 0, -0.025)), (0.01, 0.01, 0.03), g, "spine")


@kit.gear("babylon_spare_arrows", hands="")  # arrows in the bow hand's quiver at the hip
def g_hip_quiver(k, J, u):
    k.cyl((-0.14, 0.02, 0.30), (-0.17, 0.03, 0.56), 0.035, 0.04, 6, u.get("quiver_color", "leather"), "hips")
    for dx in (-0.012, 0.012):
        k.cyl((-0.17 + dx, 0.03, 0.56), (-0.18 + dx, 0.035, 0.62), 0.006, 0.006, 3, "wood", "hips")
        k.box((-0.18 + dx, 0.035, 0.63), (0.016, 0.006, 0.035), "white", "hips")


# ---- faction -----------------------------------------------------------------
FACTION = {
    "id": "neo_babylonian_empire", "level": 11, "age": 1, "name": "Neo-Babylonian Empire",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "square",
              "torso": "babylon_blue", "kilt": "babylon_blue", "torso_detail": "tunic",
              "hem": "babylon_gold", "belt": "babylon_gold_dark", "buckle": "babylon_gold",
              "feet": "leather", "helmet_color": "bronze", "helmet_trim": "babylon_blue",
              "shield_field": "babylon_blue", "shield_rim": "babylon_gold", "emblem_color": "babylon_gold",
              "spear_tip": "bronze_light", "blade": "bronze_light", "hilt": "babylon_gold_dark",
              "flag": "babylon_blue"},
    "units": {
        "neo-babylonian_brawlers": {
            "role": "Melee infantry", "pose": "brawler", "hair": None, "torso": "skin",
            "torso_detail": "muscle", "kilt": "babylon_blue", "armbands": "babylon_gold",
            "belt": "babylon_gold_dark", "skirt_bottom": 0.31, "rosette_chest": False, "gear": ["wraps", "babylon_rosettes"]},
        "spearmen": {
            "role": "Spear infantry", "pose": "phalanx", "helmet": "conical", "helmet_color": "bronze_light",
            "sleeve": "babylon_blue", "torso_trim": "babylon_gold", "long_hair": True,
            "shield_shape": "rect", "shield_r": 0.2, "shield_field": "babylon_blue", "shield_rim": "white",
            "emblem": "stripes", "emblem_color": "babylon_gold",
            "gear": ["spear", "shield", "babylon_rosettes"]},
        "archers": {
            "role": "Ranged infantry", "pose": "bow", "helmet": "band", "band": "babylon_gold",
            "long_hair": True, "sleeve": "babylon_blue", "cape": "red_dark", "clasp": "babylon_gold",
            "quiver_color": "red", "fletch": "babylon_gold", "bow": "wood_dark", "bow_tips": "babylon_gold",
            "bracers": "leather", "gear": ["bow", "quiver", "babylon_rosettes"]},
        "neo-babylonian_war_drummers": {
            "role": "Signal support", "pose": "drum", "hair": None, "torso": "skin", "torso_detail": "muscle",
            "strap": "babylon_blue", "drum_body": "babylon_blue", "armbands": "babylon_gold", "rosette_chest": False,
            "gear": ["drum", "babylon_dragon_drum", "babylon_rosettes"]},
        "neo-babylonian_champions": {
            "role": "Elite infantry", "pose": "babylon_champion", "scale": 1.15,
            "helmet": "dome", "helmet_color": "bronze_light", "helmet_trim": "babylon_gold",
            "crest": "babylon_blue", "crest2": "babylon_gold", "crest_size": 0.15, "long_hair": True,
            "torso": "bronze", "torso_hi": "babylon_gold", "torso_detail": "scale", "torso_trim": "babylon_blue",
            "kilt": "babylon_blue", "pteruges": "babylon_gold", "sleeve": "babylon_blue",
            "pauldrons": "babylon_gold", "bracers": "babylon_gold", "greaves": "bronze",
            "cape": "babylon_blue", "clasp": "babylon_gold",
            "shield_r": 0.19, "shield_field": "babylon_blue", "shield_rim": "babylon_gold", "emblem": "babylon_lion",
            "lion_scale": 1.25, "blade_len": 0.36, "blade_shape": "straight",
            "gear": ["sword", "shield"]},
        "levy_archer": {
            "role": "Ranged infantry", "pose": "babylon_volley", "helmet": None, "torso": "linen",
            "kilt": "linen", "hem": "linen_dark", "belt": "babylon_blue", "buckle": None, "beard": None,
            "hair": "hair_brown", "feet": "skin", "bow": "wood",
            "gear": ["bow", "babylon_spare_arrows"]},
    },
}
