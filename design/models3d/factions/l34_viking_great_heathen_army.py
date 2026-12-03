"""L34 Viking Great Heathen Army: the micel here that landed in East Anglia (865). Sea blue
and undyed wool with ochre: bare-chested brawlers, dane-axe men in spectacle helmets, javelin
skirmishers, a hide drummer, mail-shirted shield warriors behind painted round shields, and
a braided shieldmaiden with spear and shield. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_vik_blue": "#4a5ab8", "b32_vik_blue_dark": "#28316b",
    "b32_vik_ochre": "#b9852f", "b32_vik_ochre_dark": "#7a5418",
    "b32_vik_wool": "#a89a80", "b32_vik_wool_dark": "#73674f",
    "b32_vik_blond": "#c79a52",
}
SHADE_EXTRA = {"b32_vik_blue": "b32_vik_blue_dark", "b32_vik_blue_dark": "black",
               "b32_vik_ochre": "b32_vik_ochre_dark", "b32_vik_ochre_dark": "leather_dark",
               "b32_vik_wool": "b32_vik_wool_dark", "b32_vik_wool_dark": "leather_dark", "b32_vik_blond": "hair_brown"}

FACTION = {
    "id": "viking_great_heathen_army", "level": 34, "age": 3, "name": "Viking Great Heathen Army",
    "style": {"skin": "skin", "hair": "b32_vik_blond", "beard": "b32_vik_blond", "beard_style": "full",
              "torso": "b32_vik_blue", "torso_detail": "tunic", "sleeve": "b32_vik_blue", "kilt": "b32_vik_blue",
              "hem": "b32_vik_ochre", "skirt_bottom": 0.3, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_vik_wool", "shin": "b32_vik_wool", "leg_wraps": "leather", "feet": "leather",
              "foot_skin": "leather", "closed_helmets": CLOSED, "shield_field": "b32_vik_blue",
              "shield_rim": "leather_dark", "emblem_color": "b32_white", "spear_tip": "iron", "blade": "iron",
              "hilt": "iron_dark", "flag": "b32_vik_blue"},
    "units": {
        "viking_brawlers": {
            "name": "Viking Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "long_hair": True, "torso": "skin", "torso_detail": "muscle", "sleeve": None, "kilt": "b32_vik_wool",
            "trousers": True, "thigh": "b32_vik_wool", "armbands": "iron", "warpaint": "b32_vik_blue",
            "belt": "leather", "gear": ["wraps"]},
        "norse_axemen": {
            "name": "Norse Axemen", "role": "Melee infantry", "pose": "b32_pole", "helmet": "b32_spangen",
            "helmet_trim": "iron_dark", "spectacles": True, "torso": "b32_vik_wool", "sleeve": "b32_vik_wool",
            "kilt": "b32_vik_wool", "hem": "b32_vik_blue", "strap": "leather", "pole_head": "dane_axe",
            "pole_len": 1.25, "pole_below": 0.3, "gear": ["b32_pole"]},
        "viking_skirmishers": {
            "name": "Viking Skirmishers", "role": "Skirmisher", "pose": "throw", "helmet": "cap",
            "helmet_color": "leather", "beard": "hair_red", "hair": "hair_red", "torso": "b32_vik_ochre",
            "sleeve": None, "kilt": "b32_vik_ochre", "hem": "b32_vik_blue", "strap": "leather", "gear": ["javelin"]},
        "viking_war_drummers": {
            "name": "Viking War Drummers", "role": "Signal support", "pose": "drum", "helmet": "band",
            "band": "b32_vik_ochre", "long_hair": True, "torso": "b32_vik_blue", "sleeve": None,
            "kilt": "b32_vik_wool", "strap": "leather", "drum_body": "leather_light", "drum_r": 0.12,
            "gear": ["drum", "pelt_cloak"], "pelt": "fur"},
        "shield_warriors": {
            "name": "Shield Warriors", "role": "Shield infantry", "pose": "sword_ready", "helmet": "b32_nasal",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_vik_blue", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "shield_r": 0.21, "emblem": "b32_pinwheel", "emblem_color": "b32_white",
            "blade_shape": "straight", "gear": ["sword", "b32_round", "b32_mail"]},
        "shieldmaiden": {
            "name": "Shieldmaiden", "role": "Shield infantry", "pose": "spear_ready", "helmet": "band",
            "band": "b32_vik_blue", "beard": None, "long_hair": True, "hair": "b32_vik_blond",
            "torso": "b32_vik_ochre", "sleeve": "b32_vik_ochre", "kilt": "b32_vik_blue", "hem": "b32_vik_ochre",
            "skirt_bottom": 0.24, "necklace": "b32_vik_blue", "shield_field": "b32_vik_ochre",
            "emblem": "b32_bend", "emblem_color": "b32_vik_blue", "spear_len": 1.3,
            "gear": ["spear", "b32_round", "necklace"]},
    },
}
