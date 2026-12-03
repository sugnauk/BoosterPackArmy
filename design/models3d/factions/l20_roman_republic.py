"""L20 Roman Republic: Caesar's legions in a fortified camp. Republic green tunics under
iron mail, Montefortino helmets with Polybius' three upright feathers, curved scuta painted
green with Jupiter's golden winged thunderbolt, gladius and pilum. Wolf-skinned velites
with parma and javelins, drummers, centurions with transverse crests, greaves and phalerae,
an aquilifer in a bearskin raising the eagle. Boss: Julius Caesar in a laurel wreath and
gilded muscle cuirass, crimson paludamentum, gladius pointing the legion on; eagle-disc
standard and a red glow."""
import kit

PALETTE_EXTRA = {
    "b15_rome_green": "#59c677", "b15_rome_green_dark": "#235932", "b15_rome_green_light": "#b9f7ca",
    "b15_rome_black": "#262126", "b15_rome_bear": "#5b3a24",
}
SHADE_EXTRA = {"b15_rome_green": "b15_rome_green_dark", "b15_rome_green_dark": "black",
               "b15_rome_green_light": "b15_rome_green", "b15_rome_black": "black", "b15_rome_bear": "bear_dark"}

MAIL = {"torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "iron_dark"}

kit.POSES["b15_legion"] = {  # gladius held low at the hip behind the scutum
    **kit.SHIELD_UP, "lean": 5, "twist": -8, "head": (0, 0, 6),
    "elbow_R": (-0.23, 0.04, 0.5), "wrist_R": (-0.19, -0.1, 0.47), "sword_dir": (0.05, -1, 0.2),
    "wrist_L": (0.12, -0.2, 0.5), "elbow_L": (0.21, -0.06, 0.52),
    "knee_L": (0.10, -0.07, 0.22), "ankle_L": (0.11, -0.10, 0.055),
    "knee_R": (-0.10, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055)}

FACTION = {
    "id": "roman_republic", "level": 20, "age": 2, "name": "Roman Republic",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b15_rome_green",
              "torso_detail": "tunic", "kilt": "b15_rome_green", "hem": "b15_rome_green_dark", "feet": "leather",
              "belt": "leather_dark", "buckle": "bronze_light", "helmet": "b15_montefortino",
              "helm_feathers": "b15_rome_black", "shield_field": "b15_rome_green", "shield_rim": "bronze",
              "emblem": "b15_wings", "emblem_color": "gold", "boss_color": "iron", "blade": "iron",
              "blade_shape": "straight", "blade_len": 0.28, "hilt": "bone", "spear_tip": "iron",
              "flag": "crimson", "crest": "crimson", "crest2": "black"},
    "units": {
        "roman_brawlers": {
            "name": "Roman Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "torso": "skin", "torso_detail": "muscle", "kilt": "b15_rome_green", "skirt_bottom": 0.33,
            "belt": "leather", "gear": ["wraps"]},
        "legionaries": {
            **MAIL, "name": "Legionaries", "role": "Shield infantry", "pose": "b15_legion", "attack": "thrust_low",
            "sleeve": "b15_rome_green", "pteruges": "leather", "gear": ["sword", "b15_scutum"]},
        "roman_skirmishers": {
            "name": "Roman Skirmishers", "role": "Skirmisher", "pose": "throw", "helmet": "b15_pelt_hood",
            "pelt": "b15_wolf", "torso": "b15_rome_green_light", "kilt": "b15_rome_green_light",
            "hem": "b15_rome_green", "shield_r": 0.12, "emblem": "boss", "emblem_color": "iron",
            "shield_field": "b15_rome_green", "shield_studs": False, "shield_normal": (0.6, -1, 0.1),
            "spare_javelins": None, "busy_L": True, "gear": ["b15_pilum", "shield"], "attack": "throw"},
        "roman_war_drummers": {
            "name": "Roman War Drummers", "role": "Signal support", "pose": "drum", "helm_feathers": None,
            "torso": "b15_rome_green", "strap": "leather", "drum_body": "b15_rome_green_dark", "gear": ["drum"]},
        "centurions": {
            **MAIL, "name": "Centurions", "role": "Command support", "pose": "command", "attack": "command",
            "scale": 1.1, "helm_feathers": None, "helmet_color": "b15_steel", "helmet_trim": "gold",
            "crest": "crimson", "crest2": "plume_white", "crest_transverse": True, "crest_size": 0.14,
            "sleeve": "b15_rome_green", "pteruges": "leather", "greaves": "b15_steel", "cape": "crimson",
            "clasp": "gold", "phalerae": "gold", "shield_normal": (1, -0.55, 0.05),
            "gear": ["sword", "b15_scutum", "b15_phalerae"]},
        "roman_standard_bearer": {
            **MAIL, "name": "Roman Standard Bearer", "role": "Signal support", "pose": "banner",
            "helmet": "b15_pelt_hood", "pelt": "b15_rome_bear", "pelt_eye": "black", "sleeve": "b15_rome_green",
            "pteruges": "leather", "flag": "crimson", "gear": ["b15_aquila"]},
        "julius_caesar": {
            "name": "Julius Caesar", "role": "Featured boss", "boss": True, "pose": "command", "attack": "command",
            "helmet": "wreath", "helmet_color": "gold", "hair_under": True, "hair": "hair_brown",
            "hair_style": "bald_front", "torso": "gold", "torso_hi": "bronze_light", "torso_detail": "muscle",
            "torso_trim": "bronze", "kilt": "linen_white", "hem": "gold", "pteruges": "crimson", "sleeve": None,
            "cape": "crimson", "clasp": "gold", "boots": "leather_dark", "bracers": "gold", "sash": "crimson",
            "blade_len": 0.32, "hilt": "gold", "busy_L": False,
            "boss_banner": "crimson", "boss_banner2": "b15_rome_green", "boss_banner_style": "standard",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_red", "glow2": "glow_crimson", "boss_ring": "spiked", "boss_base": "b15_rome_green_dark",
            "gear": ["sword"]},
    },
}
