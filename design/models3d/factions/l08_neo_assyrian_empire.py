"""L8 Neo-Assyrian Empire: conical iron helmets, iron scale armour, square curled
beards, red-and-indigo fringed kilts, tall oval shields, siege engineers."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "assyria_red": "#8e3324", "assyria_red_dark": "#5a1f17",
    "assyria_blue": "#2f3c6e", "assyria_blue_dark": "#1c2446",
    "assyria_tan": "#a8825a", "assyria_tan_dark": "#76583a",
}
SHADE_EXTRA = {"assyria_red": "assyria_red_dark", "assyria_red_dark": "black",
               "assyria_blue": "assyria_blue_dark", "assyria_blue_dark": "black",
               "assyria_tan": "assyria_tan_dark", "assyria_tan_dark": "leather_dark"}

# ---- poses -------------------------------------------------------------------
kit.POSES["assyria_engineer"] = {  # maul shouldered, rope coil in the left fist
    "lean": 6, "twist": 8, "head": (0, 0, -8),
    "elbow_R": (-0.25, 0.03, 0.53), "wrist_R": (-0.20, -0.09, 0.63),
    "elbow_L": (0.21, -0.03, 0.50), "wrist_L": (0.20, -0.10, 0.39),
    "maul_dir": (0.08, 0.5, 0.86),
    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055),
    "knee_R": (-0.10, 0.03, 0.215), "ankle_R": (-0.11, 0.06, 0.055),
}
kit.POSES["assyria_levy"] = {  # spear grounded upright, left fist on the hip
    "lean": 2, "twist": -6, "head": (0, 0, 6),
    "elbow_R": (-0.23, -0.02, 0.51), "wrist_R": (-0.21, -0.12, 0.46),
    "elbow_L": (0.25, 0.05, 0.53), "wrist_L": (0.17, -0.02, 0.45),
    "spear_dir": (0, -0.08, 1), "spear_grip": 0.38, "spear_len": 1.2,
    "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055),
}


# ---- gear --------------------------------------------------------------------
kit.GEAR["assyria_fringe"] = kit.GEAR["fringe"]  # moved to the kit (tasselled kilt hem)
kit.GEAR_HANDS["assyria_fringe"] = ""


@kit.gear("assyria_scale_skirt", hands="")  # iron lamellar coat continuing over the hips
def g_scale_skirt(k, J, u):
    c1, c2 = u.get("torso", "iron"), u.get("torso_hi", "iron_dark")
    for row, (z, r) in enumerate(((0.43, 0.122), (0.385, 0.134), (0.34, 0.146))):
        k.ring((0, 0, z), (0, 0, 1), r, 12, (2 * math.pi * r / 12 * 1.06, 0.016, 0.052), c1 if row % 2 else c2,
               "hips", color2=c2 if row % 2 else c1, start=15 * row)


@kit.gear("assyria_siege_maul", hands="R")  # heavy iron-headed maul for breaching gates
def g_maul(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("maul_dir", (0, -0.3, 1))).normalized()
    side = d.cross(Vector((1, 0, 0))).normalized()
    k.cyl(w - d * 0.09, w + d * 0.40, 0.015, 0.015, 6, "wood", "hand.R")
    k.cyl(w - d * 0.05, w + d * 0.05, 0.019, 0.019, 6, "leather_dark", "hand.R")
    h = w + d * 0.43
    k.beam(h - side * 0.085, h + side * 0.085, 0.075, 0.075, "iron", "hand.R", up=d)
    for t in (-0.065, 0.065):
        k.beam(h + side * (t - 0.012), h + side * (t + 0.012), 0.085, 0.085, "iron_dark", "hand.R", up=d)
    k.cyl(h - side * 0.085, h - side * 0.13, 0.03, 0.0, 4, "iron_dark", "hand.R")  # spike back


@kit.gear("assyria_ladder", hands="")  # scaling ladder strapped to the back
def g_ladder(k, J, u):
    for sx in (-1, 1):
        k.cyl((sx * 0.075, 0.125, 0.16), (sx * 0.075, 0.175, 1.1), 0.013, 0.013, 4, "wood", "spine")
    for i in range(7):
        t = 0.06 + i * 0.145
        y, z = 0.125 + 0.05 * t, 0.16 + 0.94 * t
        k.cyl((-0.075, y + 0.004, z), (0.075, y + 0.004, z), 0.009, 0.009, 4, "wood_dark", "spine")
    k.box((0, 0.1, 0.56), (0.2, 0.02, 0.03), "leather_dark", "spine")  # strap


@kit.gear("assyria_rope", hands="L")  # coil of rope in the left hand
def g_rope(k, J, u):
    w = J["wrist_L"]
    k.ring(w + Vector((0.01, -0.01, -0.06)), (1, 0, 0), 0.055, 9, (0.044, 0.022, 0.026), "linen_dark", "hand.L",
           color2="linen")


@kit.gear("assyria_tool_belt", hands="")  # chisel + mallet pouch on the belt
def g_tool_belt(k, J, u):
    k.box((-0.12, -0.04, 0.41), (0.06, 0.08, 0.08), "leather_dark", "spine")
    k.cyl((-0.13, -0.05, 0.44), (-0.13, -0.05, 0.52), 0.01, 0.01, 4, "wood", "spine")
    k.box((-0.13, -0.05, 0.53), (0.05, 0.03, 0.03), "iron", "spine")


# ---- faction -----------------------------------------------------------------
FACTION = {
    "id": "neo_assyrian_empire", "level": 8, "age": 1, "name": "Neo-Assyrian Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "square",
              "long_hair": True, "torso": "assyria_blue", "kilt": "assyria_red", "torso_detail": "tunic",
              "belt": "assyria_red_dark", "buckle": "bronze",
              "helmet": "conical", "helmet_color": "iron", "helmet_trim": "bronze",
              "feet": "leather", "skirt_bottom": 0.27, "fringe": "assyria_red",
              "shield_field": "assyria_red", "shield_rim": "bronze", "emblem": "boss", "emblem_color": "bronze_light",
              "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark", "flag": "assyria_red"},
    "units": {
        "neo-assyrian_brawlers": {
            "role": "Melee infantry", "pose": "club_raise", "torso_detail": "tunic",
            "kilt": "assyria_blue", "fringe": "assyria_blue_dark", "torso": "assyria_red", "torso_trim": "assyria_blue",
            "sleeve": "assyria_red", "belt": "assyria_blue_dark", "bracers": "leather",
            "mace_head": "iron", "gear": ["mace", "assyria_fringe"]},
        "heavy_infantry": {
            "role": "Elite infantry", "pose": "sword_strike", "scale": 1.15,
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "bronze",
            "kilt": "assyria_red", "skirt_bottom": 0.25, "sleeve": "assyria_red", "bracers": "bronze",
            "greaves": "iron", "pauldrons": "iron", "helmet_trim": "bronze_light",
            "shield_shape": "tall", "shield_r": 0.2, "shield_normal": (0.8, -1, 0.05),
            "shield_offset": (0.04, -0.02, -0.03), "blade_len": 0.34,
            "gear": ["sword", "shield", "assyria_scale_skirt", "assyria_fringe"]},
        "neo-assyrian_skirmishers": {
            "role": "Skirmisher", "pose": "sling", "helmet": "band", "band": "assyria_red",
            "torso": "assyria_blue", "kilt": "assyria_blue", "fringe": "assyria_red", "sleeve": "assyria_blue",
            "belt": "leather", "gear": ["sling", "assyria_fringe"]},
        "neo-assyrian_war_drummers": {
            "role": "Signal support", "pose": "drum", "strap": "leather", "drum_body": "assyria_red",
            "torso": "assyria_blue", "kilt": "assyria_red", "sleeve": "assyria_blue",
            "gear": ["drum", "assyria_fringe"]},
        "siege_engineers": {
            "role": "Engineer", "pose": "assyria_engineer", "crouch": 0.05, "attack": "swing", "helmet": "cap",
            "helmet_color": "leather", "torso": "assyria_tan", "kilt": "leather",
            "torso_detail": "tunic", "belt": "leather_dark", "buckle": "iron", "bracers": "leather",
            "leg_wraps": "assyria_tan_dark", "fringe": "assyria_tan_dark", "strap": "leather_dark",
            "gear": ["assyria_siege_maul", "assyria_ladder", "assyria_rope", "assyria_tool_belt",
                     "assyria_fringe"]},
        "levy_spearman": {
            "role": "Spear infantry", "pose": "assyria_levy", "helmet": "band", "band": "assyria_red",
            "torso": "linen", "kilt": "linen", "belt": "assyria_red", "buckle": None,
            "fringe": "linen_dark", "feet": "skin_tan", "gear": ["spear", "assyria_fringe"]},
    },
}
