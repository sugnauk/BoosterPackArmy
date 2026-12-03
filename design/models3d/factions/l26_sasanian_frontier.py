"""L26 Sasanian Frontier: the Persian border host. Sasanian crimson and dark green with
gold over mail: spangenhelm infantry behind tall wicker-and-hide shields, long spearmen in
mail, composite bowmen, a standard bearer carrying the Derafsh Kaviani (purple banner, gold
star, jewels and tassels), the savaran cataphracts veiled in mail aventails on mail-barded
horses with the kontos, and capped scout horse archers. No boss."""
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_sas_red": "#9a2f3c", "b15_sas_red_dark": "#561520",
    "b15_sas_green": "#3f6b4a", "b15_sas_green_dark": "#24402b",
    "b15_sas_purple": "#5a2a78", "b15_sas_wicker": "#b99b5c",
}
SHADE_EXTRA = {"b15_sas_red": "b15_sas_red_dark", "b15_sas_red_dark": "black",
               "b15_sas_green": "b15_sas_green_dark", "b15_sas_green_dark": "black", "b15_sas_purple": "black", "b15_sas_wicker": "leather_light"}

MAIL = {"torso": "b15_mail", "torso_hi": "b15_mail_dark", "torso_detail": "scale", "torso_trim": "gold",
        "sleeve": "b15_mail"}

FACTION = {
    "id": "sasanian_frontier", "level": 26, "age": 3, "name": "Sasanian Frontier",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "square",
              "long_hair": True, "torso": "b15_sas_red", "torso_detail": "tunic", "kilt": "b15_sas_red",
              "hem": "gold", "sleeve": "b15_sas_red", "thigh": "b15_sas_green", "shin": "b15_sas_green",
              "boots": "leather_dark", "belt": "gold", "buckle": "b15_sas_red", "helmet": "b15_spangen",
              "helmet_color": "iron", "helmet_trim": "gold", "flag": "b15_sas_purple", "spear_tip": "iron",
              "blade": "iron", "shield_field": "b15_sas_wicker", "shield_rim": "b15_sas_red", "emblem": None,
              "plume": None},
    "units": {
        "shield_infantry": {
            "name": "Shield Infantry", "role": "Shield infantry", "pose": "b15_shieldwall", "shield_shape": "wicker",
            "shield_r": 0.2, "shield_field": "b15_sas_wicker", "spear_len": 1.2, "torso": "b15_sas_green",
            "kilt": "b15_sas_green", "sleeve": "b15_sas_green", "thigh": "b15_sas_red", "shin": "b15_sas_red",
            "gear": ["spear", "shield"]},
        "long_spearmen": {
            **MAIL, "name": "Long Spearmen", "role": "Spear infantry", "pose": "b15_levelled", "attack": "thrust",
            "spear_len": 1.8, "spear_grip": 0.3, "kilt": "b15_mail", "hem": "b15_mail_dark", "skirt_bottom": 0.24,
            "plume": "b15_sas_red", "gear": ["spear"]},
        "composite_bowmen": {
            "name": "Composite Bowmen", "role": "Ranged infantry", "pose": "bow", "helmet": "hood",
            "helmet_color": "b15_sas_green", "hood_band": "gold", "bow_recurve": 0.07, "bow": "wood_dark",
            "bow_tips": "gold", "quiver_color": "b15_sas_red", "fletch": "white", "bracers": "gold",
            "gear": ["bow", "quiver"]},
        "zoroastrian_standard_bearer": {
            "name": "Zoroastrian Standard Bearer", "role": "Signal support", "pose": "banner",
            "torso": "linen_white", "kilt": "linen_white", "long_robe": "linen_white", "hem": "gold",
            "sleeve": "linen_white", "collar": "gold", "plume": "linen_white", "flag": "b15_sas_purple",
            "jewel": "red", "gear": ["b15_derafsh"]},
        "cataphracts": {
            **MAIL, "name": "Cataphracts", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "aventail": "b15_mail", "plume": "b15_sas_red", "kilt": "b15_mail", "forearm": "b15_mail_dark",
            "thigh": "b15_mail_dark", "shin": "b15_mail", "cape": "b15_sas_red", "clasp": "gold",
            "spear_len": 2.1, "spear_grip": 0.32, "vamplate": False, "pennon": "b15_sas_red",
            "attack": "couch", "busy_L": True, "gear": ["b15_lance"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "build": b15.armoured_horse, "horse_armour": "b15_mail", "horse_armour2": "b15_mail_dark",
            "tack": {"saddle": None, "cloth": "b15_sas_red", "cloth_trim": "gold",
                     "plume": "b15_sas_red", "bit": "gold"}},
        "sasanian_scout": {
            "name": "Sasanian Scout", "role": "Scout cavalry", "type": "cavalry", "pose": "ride_bow",
            "helmet": "phrygian", "helmet_color": "b15_sas_red", "helmet_trim": "gold", "crest": None,
            "torso": "b15_sas_green", "kilt": "b15_sas_green", "sleeve": "b15_sas_green", "beard_style": "full",
            "bow_recurve": 0.07, "quiver_color": "b15_sas_red", "gear": ["bow", "quiver"],
            "horse": {"coat": "horse_bay",
                      "mane": "horse_black", "blaze": "horse_white", "body": (0.23, 0.6, 0.27)},
            "tack": {"saddle": "b15_sas_red", "saddle_trim": "gold"}},
    },
}
