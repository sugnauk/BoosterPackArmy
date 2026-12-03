"""L36 Norman Advance Guard: the first Norman landing parties on the English pasture. Blue and
yellow with mail and iron: nasal-helmed infantry behind kite shields, quilted spearmen with
overhand spears, crossbowmen with their bows shouldered, an oliphant horn blower, Norman
knights with pennoned lances and bareheaded bowmen. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_nor_blue": "#33549e", "b32_nor_blue_dark": "#1d3160",
    "b32_nor_yellow": "#d6a92e", "b32_nor_yellow_dark": "#93701a",
}
SHADE_EXTRA = {"b32_nor_blue": "b32_nor_blue_dark", "b32_nor_blue_dark": "black",
               "b32_nor_yellow": "b32_nor_yellow_dark", "b32_nor_yellow_dark": "leather_dark"}

FACTION = {
    "id": "norman_advance_guard", "level": 36, "age": 4, "name": "Norman Advance Guard",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b32_nor_blue", "torso_detail": "tunic",
              "sleeve": "b32_nor_blue", "kilt": "b32_nor_blue", "hem": "b32_nor_yellow", "skirt_bottom": 0.27,
              "belt": "leather_dark", "buckle": "iron", "thigh": "linen_dark", "shin": "linen_dark",
              "leg_wraps": "leather_dark", "feet": "leather", "foot_skin": "leather", "closed_helmets": CLOSED,
              "shield_field": "b32_nor_blue", "shield_rim": "leather_dark", "emblem_color": "b32_nor_yellow",
              "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark", "flag": "b32_nor_blue"},
    "units": {
        "norman_infantry": {
            "name": "Norman Infantry", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_nasal",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "skirt_bottom": 0.24, "blade_shape": "straight", "blade_len": 0.38,
            "emblem": "b32_bayeux", "gear": ["sword", "b32_kite", "b32_mail"]},
        "kite_shield_spearmen": {
            "name": "Kite-Shield Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "b32_nasal",
            "coif": "b32_quilt", "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_quilt",
            "hem": "b32_quilt_dark", "shield_field": "b32_nor_yellow", "emblem": "b32_cross",
            "emblem_color": "b32_nor_blue", "spear_len": 1.35, "gear": ["spear", "b32_kite", "b32_gambeson"]},
        "crossbowmen": {
            "name": "Crossbowmen", "role": "Ranged infantry", "pose": "b32_xbow", "helmet": "cap",
            "helmet_color": "iron", "torso": "b32_nor_blue", "sleeve": "b32_quilt", "kilt": "b32_nor_blue",
            "beard": "hair_brown", "gear": ["b32_crossbow", "b32_gambeson"]},
        "horn_blower": {
            "name": "Horn Blower", "role": "Signal support", "pose": "horn", "helmet": None,
            "torso": "b32_nor_yellow", "sleeve": "b32_nor_yellow", "kilt": "b32_nor_yellow", "hem": "b32_nor_blue",
            "cape": "b32_nor_blue", "clasp": "iron", "horn_color": "ivory", "horn_band": "gold", "gear": ["horn"]},
        "norman_knights": {
            "name": "Norman Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_nasal", "coif": "b32_mail", "torso": "b32_mail", "torso_detail": None,
            "sleeve": "b32_mail", "kilt": "b32_mail", "hem": "b32_mail_dark", "boots": "b32_mail",
            "spear_len": 1.85, "pennon": "b32_nor_yellow", "pennon2": "b32_nor_blue", "shield_r": 0.13,
            "shield_normal": (0.6, -0.5, 0.05), "emblem": "b32_bayeux", "gear": ["b32_lance", "b32_kite", "b32_mail"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"saddle": "b32_nor_blue", "saddle_trim": "b32_nor_yellow"}},
        "norman_bowman": {
            "name": "Norman Bowman", "role": "Ranged infantry", "pose": "bow", "helmet": None,
            "torso": "b32_nor_yellow", "sleeve": None, "kilt": "b32_nor_yellow", "hem": "b32_nor_blue",
            "skirt_bottom": 0.31, "bow": "wood", "arrow_tip": "iron", "gear": ["bow", "quiver"]},
    },
}
