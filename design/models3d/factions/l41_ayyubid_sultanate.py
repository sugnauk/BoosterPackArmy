"""L41 Ayyubid Sultanate: Saladin's army among the desert dunes. Ayyubid yellow and deep
magenta: wrestler brawlers in sirwal trousers, spearmen in spiked turban-helmets and
mail-lined kazaghands with round shields, mounted archers with recurve bows, naqqara
kettle-drummers, mamluk heavy cavalry in gilded lamellar with lances, and turbaned levy
spearmen. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_ayy_yellow": "#d9a52b", "b32_ayy_yellow_dark": "#94701a",
    "b32_ayy_magenta": "#a8398f", "b32_ayy_magenta_dark": "#5e1f50",
    "b32_ayy_sand": "#d8c49a",
}
SHADE_EXTRA = {"b32_ayy_yellow": "b32_ayy_yellow_dark", "b32_ayy_yellow_dark": "bronze_dark",
               "b32_ayy_magenta": "b32_ayy_magenta_dark", "b32_ayy_magenta_dark": "black", "b32_ayy_sand": "linen_dark"}

FACTION = {
    "id": "ayyubid_sultanate", "level": 41, "age": 4, "name": "Ayyubid Sultanate",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b32_ayy_magenta", "torso_detail": "tunic", "sleeve": "b32_ayy_magenta",
              "kilt": "b32_ayy_magenta", "hem": "b32_ayy_yellow", "skirt_bottom": 0.27, "belt": "b32_ayy_yellow",
              "buckle": "gold", "thigh": "b32_ayy_sand", "shin": "b32_ayy_sand", "boots": "leather_dark",
              "closed_helmets": CLOSED, "helmet": "b32_turban", "helmet_color": "b32_white",
              "shield_field": "b32_ayy_yellow", "shield_rim": "b32_ayy_magenta_dark", "emblem": "rings",
              "emblem_color": "b32_ayy_magenta", "emblem_color2": "b32_ayy_yellow", "spear_tip": "iron",
              "blade": "iron", "hilt": "gold", "flag": "b32_ayy_yellow"},
    "units": {
        "ayyubid_brawlers": {
            "name": "Ayyubid Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet_color": "b32_ayy_sand",
            "torso": "skin_tan", "torso_detail": "muscle", "sleeve": None, "trousers": True, "kilt": "b32_ayy_magenta",
            "thigh": "b32_ayy_magenta", "shin": "b32_ayy_magenta", "boots": None, "feet": "leather",
            "sash": "b32_ayy_yellow", "armbands": "gold", "gear": ["wraps"]},
        "ayyubid_spearmen": {
            "name": "Ayyubid Spearmen", "role": "Spear infantry", "pose": "spear_ready", "turban_spike": True,
            "turban_tail": True, "sleeve": "b32_mail", "forearm": "b32_mail", "spear_len": 1.4,
            "shield_r": 0.18, "shield_boss": "gold", "gear": ["spear", "b32_round"]},
        "mounted_archers": {
            "name": "Mounted Archers", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_bow",
            "turban_tail": True, "torso": "b32_ayy_yellow", "sleeve": "b32_ayy_yellow", "kilt": "b32_ayy_yellow",
            "hem": "b32_ayy_magenta", "bow": "leather_dark", "bow_recurve": 0.06, "bow_tips": "bone",
            "arrow_tip": "iron", "quiver_color": "b32_ayy_magenta", "gear": ["bow", "quiver"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": "b32_ayy_magenta", "saddle_trim": "b32_ayy_yellow"}},
        "ayyubid_war_drummers": {
            "name": "Ayyubid War Drummers", "role": "Signal support", "pose": "drum", "helmet_color": "b32_ayy_yellow",
            "torso": "b32_ayy_magenta", "long_robe": "b32_ayy_magenta", "hem": "b32_ayy_yellow", "boots": None,
            "feet": "leather", "drum_body": "bronze", "drum_r": 0.135, "drum_pos": (0, -0.2, 0.45),
            "strap": "b32_ayy_yellow", "gear": ["drum"]},
        "heavy_cavalry": {
            "name": "Heavy Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "turban_spike": True, "helmet_metal": "gold", "torso": "b32_ayy_yellow", "torso_hi": "bronze",
            "torso_detail": "scale", "torso_trim": "gold", "sleeve": "b32_mail", "kilt": "b32_ayy_magenta",
            "cape": "b32_ayy_magenta", "clasp": "gold", "spear_len": 1.8, "pennon": "b32_ayy_yellow",
            "pennon2": "b32_ayy_magenta", "shield_r": 0.15, "shield_field": "b32_ayy_magenta",
            "emblem_color": "b32_ayy_yellow", "emblem_color2": "gold", "shield_boss": "gold",
            "gear": ["b32_lance", "b32_round"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "socks": "horse_white"},
            "tack": {"saddle": None, "cloth": "b32_ayy_yellow", "cloth_trim": "b32_ayy_magenta"}},
        "levy_spearman": {
            "name": "Levy Spearman", "role": "Spear infantry", "pose": "spear_ready", "helmet_color": "b32_ayy_sand",
            "torso": "b32_ayy_sand", "sleeve": None, "kilt": "b32_ayy_sand", "hem": "b32_ayy_magenta",
            "skirt_bottom": 0.24, "boots": None, "thigh": "skin_tan", "shin": "skin_tan", "feet": "leather",
            "beard_style": "full", "spear_len": 1.55, "gear": ["spear"]},
    },
}
