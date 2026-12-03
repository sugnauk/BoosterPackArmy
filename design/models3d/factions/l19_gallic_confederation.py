"""L19 Gallic Confederation: the tribes on a wooded hill. Gallic gold-ochre with checked
red trousers, gold torcs and drooping moustaches: bare-chested, lime-spiked, woad-painted
warriors with long swords, spearmen in iron caps behind long oval shields with the
triskele, slingers, drummers under horned helmets, mailed noble cavalry, and hooded levy
archers. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_gaul": "#c6b159", "b15_gaul_dark": "#594e23", "b15_gaul_light": "#f7ebb9",
    "b15_gaul_check": "#9c3a26", "b15_gaul_woad": "#3d5fa8", "b15_gaul_lime": "#e7dcc0",
    "b15_gaul_green": "#4d6d3a",
}
SHADE_EXTRA = {"b15_gaul": "b15_gaul_dark", "b15_gaul_dark": "black", "b15_gaul_light": "b15_gaul",
               "b15_gaul_check": "red_dark", "b15_gaul_woad": "tunic_blue", "b15_gaul_lime": "linen",
               "b15_gaul_green": "tunic_green"}

FACTION = {
    "id": "gallic_confederation", "level": 19, "age": 2, "name": "Gallic Confederation",
    "style": {"skin": "skin", "hair": "hair_red", "beard": None, "torso": "b15_gaul", "torso_detail": "tunic",
              "kilt": "b15_gaul", "hem": "b15_gaul_dark", "skirt_bottom": 0.36, "trousers": True,
              "thigh": "b15_gaul_green", "shin": "b15_gaul_green", "plaid": "b15_gaul_check", "feet": "leather",
              "belt": "leather_dark", "buckle": "bronze_light", "moustache": "hair_red", "torc": "gold",
              "shield_shape": "oval", "shield_r": 0.15, "shield_field": "b15_gaul", "shield_rim": "wood_dark",
              "emblem": "b15_triskele", "emblem_color": "b15_gaul_check", "add_boss": True, "boss_color": "iron",
              "spear_tip": "iron", "blade": "iron", "flag": "b15_gaul"},
    "units": {
        "celtic_warriors": {
            "name": "Celtic Warriors", "role": "Melee infantry", "pose": "club_raise", "torso": "skin",
            "torso_detail": "muscle", "sleeve": None, "hair": "b15_gaul_lime", "hair_style": "wild",
            "moustache": "b15_gaul_lime", "warpaint": "b15_gaul_woad", "kilt": "b15_gaul_check", "hem": "b15_gaul",
            "thigh": "b15_gaul_check", "shin": "b15_gaul_check", "plaid": "b15_gaul", "armbands": "gold",
            "blade_shape": "straight", "blade_len": 0.46, "sword_dir": (0.1, 0.3, 1),
            "gear": ["sword", "b15_torc", "b15_moustache", "b15_plaid"]},
        "gallic_spearmen": {
            "name": "Gallic Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "b15_celtic",
            "torso": "b15_gaul_check", "kilt": "b15_gaul_check", "spear_len": 1.3,
            "gear": ["spear", "shield", "b15_torc", "b15_moustache", "b15_plaid"]},
        "gallic_skirmishers": {
            "name": "Gallic Skirmishers", "role": "Skirmisher", "pose": "sling", "hair": "hair_brown",
            "moustache": "hair_brown", "torso": "b15_gaul_green", "kilt": "b15_gaul_green", "hem": "b15_gaul",
            "thigh": "b15_gaul", "shin": "b15_gaul", "plaid": "b15_gaul_green", "strap": "leather",
            "gear": ["sling", "b15_moustache", "b15_plaid"]},
        "gallic_war_drummers": {
            "name": "Gallic War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_celtic",
            "helmet_color": "bronze", "helmet_trim": "bronze_dark", "helm_horns": "bronze_light",
            "torso": "b15_gaul_check", "kilt": "b15_gaul_check", "strap": "leather", "drum_body": "b15_gaul_dark",
            "gear": ["drum", "b15_torc", "b15_moustache", "b15_plaid"]},
        "gallic_cavalry": {
            "name": "Gallic Cavalry", "role": "Light cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "b15_celtic", "helmet_color": "bronze", "helmet_trim": "gold", "torso": "iron",
            "torso_hi": "iron_dark", "torso_detail": "scale", "kilt": "b15_gaul_check", "cape": "b15_gaul",
            "clasp": "gold", "boots": "leather", "spear_len": 1.4, "busy_L": True, "shield_r": 0.13,
            "gear": ["spear", "shield", "b15_torc", "b15_moustache"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": "b15_gaul_check", "saddle_trim": "gold", "plume": "b15_gaul"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "hood",
            "helmet_color": "b15_gaul_dark", "torso": "tunic_brown", "kilt": "tunic_brown", "thigh": "b15_gaul",
            "shin": "b15_gaul", "plaid": "b15_gaul_dark", "hair": "hair_brown", "quiver_color": "leather",
            "gear": ["bow", "quiver", "b15_plaid"]},
    },
}
