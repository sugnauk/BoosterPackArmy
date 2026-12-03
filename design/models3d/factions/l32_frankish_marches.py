"""L32 Frankish Marches: the march-wardens of the Frankish border forests (8th century).
Forest green and undyed wool with madder red: axemen with planked round shields and long
moustaches, spangenhelm-less levies in leather caps with spears, javelinmen with angons,
a tonsured royal chaplain with a processional cross, mounted retainers in mail and
spangenhelms with spears, and bowmen in hoods. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_frank_green": "#4f9a55", "b32_frank_green_dark": "#2c5a31",
    "b32_frank_madder": "#9a3b2a", "b32_frank_madder_dark": "#5c2218",
    "b32_frank_wool": "#b8a57e", "b32_frank_wool_dark": "#857452",
    "b32_hair_blond": "#b48a4a",
}
SHADE_EXTRA = {"b32_frank_green": "b32_frank_green_dark", "b32_frank_green_dark": "black",
               "b32_frank_madder": "b32_frank_madder_dark", "b32_frank_madder_dark": "black",
               "b32_frank_wool": "b32_frank_wool_dark", "b32_frank_wool_dark": "leather_dark",
               "b32_hair_blond": "hair_brown"}

LEGS = {"thigh": "b32_frank_wool", "shin": "b32_frank_wool", "leg_wraps": "leather_dark", "feet": "leather",
        "foot_skin": "leather"}

FACTION = {
    "id": "frankish_marches", "level": 32, "age": 3, "name": "Frankish Marches",
    "style": {"skin": "skin", "hair": "b32_hair_blond", "beard": "b32_hair_blond", "beard_style": "full",
              "torso": "b32_frank_green", "torso_detail": "tunic", "sleeve": "b32_frank_green",
              "kilt": "b32_frank_green", "hem": "b32_frank_madder", "skirt_bottom": 0.27, "belt": "leather_dark",
              "buckle": "bronze_light", "closed_helmets": CLOSED, **LEGS,
              "shield_field": "b32_frank_green", "shield_rim": "leather_dark", "emblem_color": "b32_frank_madder",
              "flag": "b32_frank_green", "spear_tip": "iron", "blade": "iron"},
    "units": {
        "frankish_axemen": {
            "name": "Frankish Axemen", "role": "Melee infantry", "pose": "sword_ready", "long_hair": True,
            "helmet": None, "torso": "b32_frank_madder", "sleeve": "b32_frank_madder", "kilt": "b32_frank_madder",
            "hem": "b32_frank_green", "axe_beard": False, "axe_len": 0.4, "axe_side": "forward",
            "sword_dir": (0.05, -0.55, 0.85), "emblem": "b32_pinwheel", "emblem_color": "b32_frank_wool",
            "shield_field": "b32_frank_madder", "gear": ["axe", "b32_round"]},
        "spear_levies": {
            "name": "Spear Levies", "role": "Spear infantry", "pose": "spear_ready", "helmet": "cap",
            "helmet_color": "leather", "torso": "b32_frank_wool", "sleeve": "b32_frank_wool",
            "kilt": "b32_frank_wool", "hem": "b32_frank_wool_dark", "beard_style": "full", "hair": "hair_brown",
            "beard": "hair_brown", "thigh": "b32_frank_green_dark", "shin": "b32_frank_green_dark",
            "spear_len": 1.35, "emblem": "b32_cross", "emblem_color": "b32_frank_wool", "shield_r": 0.17,
            "gear": ["spear", "b32_round"]},
        "javelinmen": {
            "name": "Javelinmen", "role": "Skirmisher", "pose": "throw", "helmet": None, "beard": None,
            "hair": "hair_brown", "torso": "b32_frank_green", "kilt": "b32_frank_green", "skirt_bottom": 0.31,
            "sleeve": None, "strap": "leather", "spear_tip": "iron", "gear": ["javelin"]},
        "royal_chaplain": {
            "name": "Royal Chaplain", "role": "Healing support", "pose": "b32_heal", "helmet": "b32_tonsure",
            "hair_under": True, "hair": "hair_brown", "beard": None, "torso": "tunic_brown",
            "sleeve": "tunic_brown", "kilt": "tunic_brown", "long_robe": "tunic_brown", "hem": "tunic_brown_dark",
            "belt": "linen", "buckle": None, "sash": "linen", "cape": "b32_frank_green", "clasp": "bronze_light",
            "staff_metal": "gold", "jewel": "b32_frank_madder", "staff_cloth": "b32_white",
            "gear": ["b32_cross_staff"]},
        "mounted_retainers": {
            "name": "Mounted Retainers", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "b32_spangen", "helmet_trim": "bronze", "torso": "b32_mail",
            "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail", "hem": "b32_mail_dark",
            "cape": "b32_frank_green", "clasp": "bronze_light", "boots": "leather_dark", "spear_len": 1.5,
            "spear_tip": "iron", "shield_r": 0.17, "emblem": "b32_pinwheel", "emblem_color": "b32_frank_madder",
            "gear": ["spear", "b32_round", "b32_mail"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "socks": "horse_white"},
            "tack": {"saddle": "b32_frank_green", "saddle_trim": "b32_frank_madder"}},
        "frankish_bowman": {
            "name": "Frankish Bowman", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_hood",
            "helmet_color": "b32_frank_green", "beard": "hair_brown", "hair": "hair_brown",
            "torso": "b32_frank_wool", "sleeve": "b32_frank_wool", "kilt": "b32_frank_wool",
            "hem": "b32_frank_green", "bow": "wood", "bow_size": 0.33, "arrow_tip": "iron",
            "quiver_color": "leather", "gear": ["bow", "quiver"]},
    },
}
