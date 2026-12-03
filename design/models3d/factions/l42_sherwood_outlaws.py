"""L42 Sherwood Outlaws: the outlaws of Sherwood grove. Lincoln green and russet browns:
bare-knuckle brawlers, a towering quarterstaff fighter, hooded longbowmen, a forest trapper
with a gin trap and rope coil, a red-clad champion with sword and buckler, and a crouching
scout with a long knife. Boss: Robin Hood with his longbow, feathered cap and green hood;
a green pennant and a studded green ring."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_sh_green": "#3f7a35", "b32_sh_green_dark": "#23461d",
    "b32_sh_russet": "#7d4a2a", "b32_sh_russet_dark": "#4c2c18",
    "b32_sh_scarlet": "#b42a26",
}
SHADE_EXTRA = {"b32_sh_green": "b32_sh_green_dark", "b32_sh_green_dark": "black",
               "b32_sh_russet": "b32_sh_russet_dark", "b32_sh_russet_dark": "black", "b32_sh_scarlet": "red_dark"}

FACTION = {
    "id": "sherwood_outlaws", "level": 42, "age": 4, "name": "Sherwood Outlaws",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_sh_green", "torso_detail": "tunic", "sleeve": "b32_sh_green", "kilt": "b32_sh_green",
              "hem": "b32_sh_green_dark", "skirt_bottom": 0.3, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_sh_russet", "shin": "b32_sh_russet", "boots": "leather", "closed_helmets": CLOSED,
              "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark", "flag": "b32_sh_green",
              "bow": "wood", "arrow_tip": "iron", "fletch": "b32_white"},
    "units": {
        "outlaw_brawlers": {
            "name": "Outlaw Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "torso": "b32_sh_russet", "sleeve": None, "kilt": "b32_sh_russet", "hem": "b32_sh_russet_dark",
            "thigh": "b32_sh_green_dark", "shin": "b32_sh_green_dark", "hair": "hair_red", "beard": "hair_red",
            "gear": ["wraps"]},
        "staff_fighters": {
            "name": "Staff Fighters", "role": "Melee infantry", "pose": "b32_staff_hold", "scale": 1.12,
            "helmet": "b32_hood", "helmet_color": "b32_sh_russet", "torso": "b32_sh_green", "sleeve": None,
            "kilt": "b32_sh_green", "pole_head": "staff", "pole_len": 1.6, "pole_below": 0.55,
            "shaft": "wood_dark", "gear": ["b32_pole"]},
        "sherwood_longbowmen": {
            "name": "Sherwood Longbowmen", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_hood",
            "helmet_color": "b32_sh_green", "torso": "b32_sh_russet", "sleeve": "b32_sh_russet",
            "kilt": "b32_sh_russet", "bow_size": 0.44, "quiver_color": "leather_dark", "gear": ["bow", "quiver"]},
        "forest_trapper": {
            "name": "Forest Trapper", "role": "Trap specialist", "pose": "throw", "helmet": "cap",
            "helmet_color": "fur", "torso": "b32_sh_russet", "sleeve": "b32_sh_russet", "kilt": "fur",
            "hem": "fur_dark", "pelt": "fur", "hair": "hair_black", "beard": "hair_black",
            "gear": ["b32_trap", "pelt_cloak"]},
        "outlaw_champion": {
            "name": "Outlaw Champion", "role": "Elite infantry", "pose": "sword_strike", "scale": 1.12,
            "helmet": "b32_cap", "helmet_color": "b32_sh_scarlet", "hood_feather": "b32_white",
            "torso": "b32_sh_scarlet", "sleeve": "b32_sh_scarlet", "kilt": "b32_sh_scarlet", "hem": "gold",
            "beard": None, "cape": "b32_sh_green", "clasp": "iron", "blade_shape": "straight", "blade_len": 0.4,
            "shield_field": "b32_steel", "gear": ["sword", "b32_buckler"]},
        "merry_men_scout": {
            "name": "Merry Men Scout", "role": "Scout", "pose": "sword_ready", "crouch": 0.06,
            "helmet": "b32_hood", "helmet_color": "b32_sh_green_dark", "torso": "b32_sh_green",
            "sleeve": "b32_sh_russet", "kilt": "b32_sh_green", "beard": None, "blade_len": 0.22, "lean": 10,
            "horn_color": "bone", "gear": ["sword", "quiver"]},
        "robin_hood": {
            "name": "Robin Hood", "role": "Featured boss", "boss": True, "pose": "bow", "helmet": "b32_cap",
            "helmet_color": "b32_sh_green", "hood_feather": "b32_sh_scarlet", "hair": "hair_brown",
            "beard": "hair_brown", "beard_style": "full", "torso": "b32_sh_green", "sleeve": "b32_sh_green",
            "kilt": "b32_sh_green", "hem": "gold", "cape": "b32_sh_green_dark", "clasp": "gold",
            "bracers": "leather_dark", "belt": "leather_dark", "buckle": "gold", "bow_size": 0.46,
            "fletch": "b32_sh_scarlet", "quiver_color": "leather_dark", "gear": ["bow", "quiver"],
            "boss_banner": "b32_sh_green", "boss_banner2": "gold", "boss_banner_style": "pennant",
            "boss_emblem": "chevron", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_green", "glow2": "glow_olive", "boss_ring": "studded", "boss_base": "b32_sh_green_dark"},
    },
}
