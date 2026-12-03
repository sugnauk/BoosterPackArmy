"""L38 Holy Roman Empire: Barbarossa's imperial guard holding a stone bridge. Imperial blue
with the black eagle on gold: kettle-hatted footmen with eagle heater shields, mail
spearmen behind kite shields, German crossbowmen with pavises slung on their backs, a
drummer, imperial knights in great helms and eagle surcoats with pennoned lances, and
halberd-armed guards. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_hre_blue": "#4a66b8", "b32_hre_blue_dark": "#283a70",
    "b32_hre_gold": "#e1b234", "b32_hre_gold_dark": "#a07a1c",
}
SHADE_EXTRA = {"b32_hre_blue": "b32_hre_blue_dark", "b32_hre_blue_dark": "black",
               "b32_hre_gold": "b32_hre_gold_dark", "b32_hre_gold_dark": "bronze_dark"}

FACTION = {
    "id": "holy_roman_empire", "level": 38, "age": 4, "name": "Holy Roman Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_hre_blue", "torso_detail": "tunic", "sleeve": "b32_hre_blue", "kilt": "b32_hre_blue",
              "hem": "b32_hre_gold", "skirt_bottom": 0.27, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_hre_blue_dark", "shin": "b32_hre_blue_dark", "feet": "leather", "foot_skin": "leather",
              "closed_helmets": CLOSED, "shield_field": "b32_hre_gold", "shield_rim": "b32_black",
              "emblem": "b32_eagle", "emblem_color": "b32_black", "spear_tip": "iron", "blade": "iron",
              "hilt": "iron_dark", "flag": "b32_hre_gold"},
    "units": {
        "imperial_footmen": {
            "name": "Imperial Footmen", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_kettle",
            "coif": "b32_mail", "torso": "b32_hre_blue", "sleeve": "b32_quilt", "kilt": "b32_hre_blue",
            "blade_shape": "straight", "blade_len": 0.38, "gear": ["sword", "b32_heater", "b32_gambeson"]},
        "mail_spearmen": {
            "name": "Mail Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b32_nasal",
            "coif": "b32_mail", "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "beard": None, "shield_field": "b32_hre_blue", "emblem": "b32_bend",
            "emblem_color": "b32_hre_gold", "spear_len": 1.4, "gear": ["spear", "b32_kite", "b32_mail"]},
        "german_crossbowmen": {
            "name": "German Crossbowmen", "role": "Ranged infantry", "pose": "b32_xbow", "helmet": "b32_kettle",
            "torso": "b32_hre_gold", "sleeve": "b32_hre_blue", "kilt": "b32_hre_gold", "hem": "b32_hre_blue",
            "pavise": "b32_hre_gold", "gear": ["b32_crossbow", "b32_pavise"]},
        "imperial_drummer": {
            "name": "Imperial Drummer", "role": "Signal support", "pose": "drum", "helmet": "cap",
            "helmet_color": "b32_hre_gold", "helmet_trim": "b32_black", "beard": None,
            "torso": "b32_hre_gold", "sleeve": "b32_hre_blue", "kilt": "b32_hre_blue", "hem": "b32_hre_gold",
            "strap": "b32_black", "drum_body": "b32_hre_blue", "drum_r": 0.11, "gear": ["drum"]},
        "imperial_knights": {
            "name": "Imperial Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_great_helm", "helm_cross": "b32_hre_gold", "beard": None, "torso": "b32_mail",
            "sleeve": "b32_mail", "kilt": "b32_hre_gold", "hem": "b32_black", "boots": "b32_mail",
            "surcoat": "b32_hre_gold", "surcoat_emblem": "b32_eagle", "surcoat_emblem_color": "b32_black",
            "spear_len": 1.9, "pennon": "b32_hre_gold", "pennon2": "b32_black", "shield_r": 0.13,
            "shield_normal": (0.6, -0.5, 0.05), "gear": ["b32_lance", "b32_heater", "b32_surcoat"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "b32_hre_gold", "cloth_trim": "b32_black", "plume": "b32_hre_gold"}},
        "imperial_footman": {
            "name": "Imperial Footman", "role": "Melee infantry", "pose": "b32_pole_level", "helmet": "b32_nasal",
            "coif": "b32_mail", "torso": "b32_mail", "sleeve": "b32_mail", "kilt": "b32_hre_blue",
            "surcoat": "b32_hre_blue", "surcoat_emblem": "b32_eagle", "surcoat_emblem_color": "b32_hre_gold",
            "pole_head": "halberd", "pole_len": 1.45, "pole_below": 0.25, "attack": "b32_pole_thrust",
            "gear": ["b32_pole", "b32_surcoat"]},
    },
}
