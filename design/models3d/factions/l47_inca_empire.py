"""L47 Inca Empire: the army of Tawantinsuyu on the Andean terraces. Inca red and yellow with
black-and-white tocapu and green feathers: brawlers in unku tunics and llautu headbands,
mace warriors with bronze star-maces and chequered shields, slingers, a wankar drummer,
champions in feather-crested helmets with two-handed macanas, and levy spearmen. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_inca_red": "#b8352a", "b32_inca_red_dark": "#6c1c16",
    "b32_inca_yellow": "#e0a92a", "b32_inca_green": "#6aa84a", "b32_inca_cane": "#b99a5a",
    "b32_inca_wool": "#9a7a56",
}
SHADE_EXTRA = {"b32_inca_red": "b32_inca_red_dark", "b32_inca_red_dark": "black", "b32_inca_yellow": "bronze",
               "b32_inca_green": "tunic_green", "b32_inca_cane": "leather_light", "b32_inca_wool": "leather"}

FACTION = {
    "id": "inca_empire", "level": 47, "age": 5, "name": "Inca Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": "b32_inca_red",
              "torso_detail": None, "sleeve": None, "kilt": "b32_inca_red", "hem": "b32_black", "skirt_bottom": 0.3,
              "belt": "b32_inca_yellow", "buckle": None, "feet": "leather", "foot_skin": "skin_tan",
              "closed_helmets": CLOSED, "helmet": "b32_llautu", "helmet_color": "b32_inca_red",
              "helmet_trim": "b32_inca_yellow", "tocapu": "b32_black", "tocapu2": "b32_white",
              "tocapu3": "b32_inca_yellow", "shield_field": "b32_inca_red", "emblem_color": "b32_inca_yellow",
              "spear_tip": "bronze_light", "flag": "b32_inca_red", "hair_under": True},
    "units": {
        "inca_brawlers": {
            "name": "Inca Brawlers", "role": "Melee infantry", "pose": "brawler", "armbands": "b32_inca_yellow",
            "gear": ["wraps", "b32_unku"]},
        "mace_warriors": {
            "name": "Mace Warriors", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_inca_helm",
            "helmet_color": "b32_inca_cane", "helmet_trim": "bronze", "hair_under": False, "torso": "b32_inca_green",
            "kilt": "b32_inca_green", "mace_head": "bronze", "shield_r": 0.13, "fringe": "b32_inca_red",
            "gear": ["b32_star_mace", "b32_inca_shield", "b32_unku"]},
        "slingers": {
            "name": "Slingers", "role": "Ranged infantry", "pose": "sling", "torso": "b32_inca_yellow",
            "kilt": "b32_inca_yellow", "helmet_color": "b32_black", "feathers": ["b32_feather_red"],
            "strap": "b32_inca_red", "gear": ["sling", "b32_unku"]},
        "inca_war_drummers": {
            "name": "Inca War Drummers", "role": "Signal support", "pose": "drum", "torso": "b32_inca_red",
            "feathers": ["b32_feather_green", "b32_feather_yellow", "b32_feather_green"], "strap": "b32_inca_yellow",
            "drum_body": "b32_inca_yellow", "drum_r": 0.12, "gear": ["drum", "b32_unku"]},
        "inca_champions": {
            "name": "Inca Champions", "role": "Elite infantry", "pose": "b32_pole", "scale": 1.12,
            "helmet": "b32_inca_helm", "helmet_color": "gold", "helmet_trim": "b32_inca_red", "hair_under": False,
            "helm_feathers": ["b32_feather_red", "b32_feather_yellow", "b32_feather_green", "b32_feather_yellow",
                              "b32_feather_red"],
            "torso": "b32_inca_red", "kilt": "b32_inca_red", "collar": "gold", "armbands": "gold",
            "cape": "b32_feather_green", "clasp": "gold", "pole_head": "macana", "macana": "b32_black",
            "pole_len": 1.0, "pole_below": 0.2, "gear": ["b32_pole", "b32_unku"]},
        "levy_spearman": {
            "name": "Levy Spearman", "role": "Spear infantry", "pose": "spear_ready", "torso": "b32_inca_wool",
            "kilt": "b32_inca_wool", "helmet_color": "b32_inca_wool", "spear_len": 1.6, "tocapu3": "b32_inca_red",
            "gear": ["spear", "b32_unku"]},
    },
}
