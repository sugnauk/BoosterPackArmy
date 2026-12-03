"""L45 English Medieval Army: Henry V's army on the muddy field of Agincourt (1415). English
red with St George's cross on white, royal blue and gold: livery-jacketed brawlers, kettle-
hatted spearmen with St George heaters, longbowmen in padded jacks, a tabor drummer, men-at-
arms in full plate with pig-faced bascinets and pollaxes, and shieldmen bearing the royal
arms. Boss (Age IV climax): Henry V in plate and a crowned bascinet, the quartered royal
arms on tabard and shield, sword raised; a St George war-flag and a stepped gold dais."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_eng_red": "#b8333f", "b32_eng_red_dark": "#6c1c24",
    "b32_eng_blue": "#2c3f8a", "b32_eng_blue_dark": "#18234f",
}
SHADE_EXTRA = {"b32_eng_red": "b32_eng_red_dark", "b32_eng_red_dark": "black",
               "b32_eng_blue": "b32_eng_blue_dark", "b32_eng_blue_dark": "black"}

PLATE = {"torso": "b32_steel", "sleeve": "b32_steel", "forearm": "b32_steel", "thigh": "b32_steel",
         "shin": "b32_steel", "kilt": "b32_mail", "hem": "b32_mail_dark", "skirt_bottom": 0.33,
         "pauldrons": "b32_steel", "hands": "b32_steel_dark", "boots": "b32_steel", "beard": None}

FACTION = {
    "id": "english_medieval_army", "level": 45, "age": 4, "name": "English Medieval Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b32_white", "torso_detail": "tunic",
              "sleeve": "b32_white", "kilt": "b32_white", "hem": "b32_eng_red", "skirt_bottom": 0.29,
              "belt": "leather_dark", "buckle": "iron", "thigh": "b32_eng_red", "shin": "b32_eng_red",
              "boots": "leather_dark", "closed_helmets": CLOSED, "surcoat": "b32_white",
              "surcoat_emblem": "b32_cross", "surcoat_emblem_color": "b32_eng_red", "shield_field": "b32_white",
              "shield_rim": "leather_dark", "emblem": "b32_cross", "emblem_color": "b32_eng_red",
              "spear_tip": "iron", "blade": "b32_steel", "hilt": "iron_dark", "flag": "b32_white"},
    "units": {
        "english_medieval_brawlers": {
            "name": "English Medieval Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "beard": "hair_brown", "sleeve": None, "kilt": "b32_white", "gear": ["wraps", "b32_surcoat"]},
        "english_medieval_spearmen": {
            "name": "English Medieval Spearmen", "role": "Spear infantry", "pose": "spear_ready",
            "helmet": "b32_kettle", "coif": "b32_mail", "torso": "b32_quilt", "sleeve": "b32_quilt",
            "kilt": "b32_white", "spear_len": 1.4, "gear": ["spear", "b32_heater", "b32_surcoat"]},
        "english_longbowmen": {
            "name": "English Longbowmen", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_hood",
            "helmet_color": "b32_eng_red", "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_white",
            "beard": "hair_brown", "bow": "wood", "bow_size": 0.45, "arrow_tip": "iron", "fletch": "b32_white",
            "gear": ["bow", "quiver", "b32_surcoat"]},
        "english_medieval_war_drummers": {
            "name": "English Medieval War Drummers", "role": "Signal support", "pose": "drum", "helmet": "cap",
            "helmet_color": "b32_eng_red", "torso": "b32_eng_red", "sleeve": "b32_white", "kilt": "b32_eng_red",
            "hem": "b32_white", "strap": "b32_white", "drum_body": "b32_eng_red", "drum_r": 0.1, "gear": ["drum"]},
        "men_at_arms": {
            "name": "Men-at-Arms", "role": "Elite infantry", "pose": "b32_pole", "scale": 1.08, **PLATE,
            "helmet": "b32_bascinet_visor", "pole_head": "pollaxe", "pole_len": 1.35, "pole_below": 0.3,
            "gear": ["b32_pole", "b32_plate"]},
        "english_shieldman": {
            "name": "English Shieldman", "role": "Shield infantry", "pose": "sword_ready", "helmet": "b32_bascinet",
            "torso": "b32_eng_red", "sleeve": "b32_mail", "forearm": "b32_steel", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "plate": "b32_steel", "plate_legs": False, "shield_r": 0.16,
            "shield_field": "b32_eng_red", "emblem": "b32_quarters", "emblem_color": "b32_eng_red",
            "emblem_color2": "b32_eng_blue", "blade_shape": "straight", "blade_len": 0.4,
            "gear": ["sword", "b32_heater", "b32_plate"]},
        "henry_v": {
            "name": "Henry V", "role": "Age climax boss", "boss": True, "pose": "sword_strike", **PLATE,
            "helmet": "b32_bascinet", "helm_crown": "gold", "jewel": "b32_eng_red", "aventail": "b32_mail",
            "surcoat": "b32_eng_red", "surcoat_emblem": "b32_quarters", "surcoat_emblem_color": "b32_eng_red",
            "surcoat_color2": "b32_eng_blue", "surcoat_emblem_size": 1.0, "kilt": "b32_eng_red", "hem": "gold",
            "cape": "b32_eng_blue", "clasp": "gold", "hilt": "gold", "blade_shape": "straight", "blade_len": 0.44,
            "shield_r": 0.15, "shield_field": "b32_eng_red", "shield_rim": "gold", "emblem": "b32_quarters",
            "emblem_color": "b32_eng_red", "emblem_color2": "b32_eng_blue",
            "gear": ["sword", "b32_heater", "b32_plate", "b32_surcoat"],
            "boss_banner": "b32_white", "boss_banner2": "b32_eng_red", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "b32_eng_red", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_crimson", "boss_ring": "dais", "boss_base": "b32_eng_blue_dark"},
    },
}
