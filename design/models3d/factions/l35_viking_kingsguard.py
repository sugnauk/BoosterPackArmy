"""L35 Viking Kingsguard: Ragnar's hird landing from the longships. Raven black and blood red
with sea blue: mail-shirted axemen with bearded axes and red-and-black shields, an overhand
shieldwall, axe throwers, a drummer, bear-hooded berserkers with dane axes and a grey-bearded
skald with his lyre. Boss (Age III climax): Ragnar Lothbrok in a gilded spectacle helmet,
mail and red cloak, his "hairy breeches", axe raised over a raven shield, the raven banner
on his back and a rune ring."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_kg_red": "#a32a24", "b32_kg_red_dark": "#5e1612",
    "b32_kg_blue": "#3a4aa0", "b32_kg_blue_dark": "#20295e",
    "b32_kg_wool": "#9c907a",
}
SHADE_EXTRA = {"b32_kg_red": "b32_kg_red_dark", "b32_kg_red_dark": "black", "b32_kg_blue": "b32_kg_blue_dark",
               "b32_kg_blue_dark": "black", "b32_kg_wool": "leather_light"}

FACTION = {
    "id": "viking_kingsguard", "level": 35, "age": 3, "name": "Viking Kingsguard",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_black", "torso_detail": "tunic", "sleeve": "b32_black", "kilt": "b32_black",
              "hem": "b32_kg_red", "skirt_bottom": 0.3, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_kg_wool", "shin": "b32_kg_wool", "leg_wraps": "leather_dark", "feet": "leather",
              "foot_skin": "leather", "closed_helmets": CLOSED, "shield_field": "b32_black",
              "shield_rim": "leather_dark", "emblem_color": "b32_kg_red", "spear_tip": "iron", "blade": "iron",
              "hilt": "iron_dark", "flag": "b32_kg_red"},
    "units": {
        "norse_axemen": {
            "name": "Norse Axemen", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_spangen",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_kg_red", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "axe_len": 0.42, "axe_side": "forward", "sword_dir": (0.05, -0.55, 0.85),
            "emblem": "b32_pinwheel", "gear": ["axe", "b32_round", "b32_mail"]},
        "shieldwall_warriors": {
            "name": "Shieldwall Warriors", "role": "Shield infantry", "pose": "phalanx", "helmet": "b32_nasal",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_black", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "shield_r": 0.23, "shield_field": "b32_kg_red", "emblem": "b32_pinwheel",
            "emblem_color": "b32_black", "spear_len": 1.3, "gear": ["spear", "b32_round", "b32_mail"]},
        "axe_throwers": {
            "name": "Axe Throwers", "role": "Ranged infantry", "pose": "throw", "helmet": None, "long_hair": True,
            "hair": "hair_red", "beard": "hair_red", "torso": "leather", "sleeve": None, "kilt": "b32_kg_blue",
            "hem": "b32_kg_red", "strap": "leather_dark", "gear": ["b32_throw_axe"]},
        "war_drummers": {
            "name": "War Drummers", "role": "Signal support", "pose": "drum", "helmet": "cap",
            "helmet_color": "iron", "torso": "b32_kg_blue", "sleeve": "b32_kg_blue", "kilt": "b32_kg_blue",
            "hem": "b32_kg_red", "strap": "leather", "drum_body": "b32_kg_red", "drum_r": 0.12, "gear": ["drum"]},
        "berserkers": {
            "name": "Berserkers", "role": "Shock infantry", "pose": "b32_pole", "helmet": "b32_bear_hood",
            "scale": 1.08, "torso": "skin", "torso_detail": "muscle", "sleeve": None, "kilt": "fur",
            "hem": "fur_dark", "thigh": "fur", "shin": "fur", "leg_wraps": None, "warpaint": "b32_kg_blue",
            "armbands": "iron", "hair": "hair_red", "beard": "hair_red", "lean": 8, "pole_head": "dane_axe",
            "pole_len": 1.3, "pole_below": 0.3, "gear": ["b32_pole"]},
        "norse_skald": {
            "name": "Norse Skald", "role": "Signal support", "pose": "b32_skald", "helmet": "b32_hood",
            "helmet_color": "b32_kg_blue", "hair": "hair_grey", "beard": "hair_grey", "torso": "b32_kg_wool",
            "sleeve": "b32_kg_wool", "kilt": "b32_kg_wool", "long_robe": "b32_kg_wool", "hem": "b32_kg_blue",
            "cape": "b32_kg_red", "clasp": "gold", "lyre": "wood", "gear": ["b32_lyre"]},
        "ragnar_lothbrok": {
            "name": "Ragnar Lothbrok", "role": "Age climax boss", "boss": True, "pose": "sword_strike",
            "helmet": "b32_spangen", "spectacles": True, "helmet_color": "iron", "helmet_trim": "gold",
            "hair": "b32_vik_blond", "beard": "b32_vik_blond", "long_hair": True, "torso": "b32_mail",
            "torso_detail": None, "sleeve": "b32_mail", "bracers": "gold", "armbands": "gold",
            "kilt": "b32_mail", "hem": "gold", "thigh": "fur", "shin": "fur", "leg_wraps": "gold",
            "cape": "b32_kg_red", "clasp": "gold", "axe_len": 0.46, "axe_size": 1.2, "axe_side": "forward",
            "blade": "b32_steel", "shield_r": 0.21, "shield_field": "b32_kg_red", "shield_rim": "gold",
            "shield_boss": "gold", "emblem": "b32_raven", "emblem_color": "b32_black",
            "back_banner": "raven", "back_flag": "b32_white", "back_fringe": "b32_kg_red",
            "gear": ["axe", "b32_round", "b32_mail", "b32_back_banner"],
            "boss_banner": False, "boss_trim": "gold", "glow": "glow_blue", "glow2": "glow_cyan",
            "boss_ring": "runes", "boss_base": "b32_black"},
    },
}
