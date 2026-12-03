"""L31 Eastern Roman Empire: Belisarius' army before the walls of Constantinople. Eastern
Roman green with imperial purple and gold over iron lamellar: skutatoi in plumed
spangenhelms behind great oval shields with the Chi-Rho, felt-capped slingers, drummers,
bucellarii (the general's household horse) with pennoned kontaria, lamellar klibania and
purple saddle cloths, and levy archers. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_byz_green": "#59c663", "b15_byz_green_dark": "#235928", "b15_byz_green_light": "#b9f7bf",
    "b15_byz_purple": "#5c2470", "b15_byz_purple_dark": "#341240",
}
SHADE_EXTRA = {"b15_byz_green": "b15_byz_green_dark", "b15_byz_green_dark": "black",
               "b15_byz_green_light": "b15_byz_green", "b15_byz_purple": "b15_byz_purple_dark",
               "b15_byz_purple_dark": "black"}

LAM = {"lam": "iron", "lam2": "iron_dark", "lam_studs": "gold", "torso_trim": "gold",
       "lam_rows": (0.5, 0.56, 0.62)}

FACTION = {
    "id": "eastern_roman_empire", "level": 31, "age": 3, "name": "Eastern Roman Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b15_byz_green", "torso_detail": "tunic", "kilt": "b15_byz_green", "hem": "gold",
              "sleeve": "b15_byz_green", "thigh": "b15_byz_green_light", "shin": "b15_byz_green_light",
              "boots": "leather_dark", "belt": "leather_dark", "buckle": "gold", "helmet": "b15_spangen",
              "helmet_color": "iron", "helmet_trim": "gold", "plume": None, "flag": "b15_byz_purple",
              "spear_tip": "iron", "blade": "iron", "shield_field": "b15_byz_green", "shield_rim": "gold",
              "emblem": "b15_chi_rho", "emblem_color": "gold"},
    "units": {
        "eastern_roman_brawlers": {
            "name": "Eastern Roman Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "torso": "skin", "torso_detail": "muscle", "sleeve": None, "kilt": "b15_byz_purple", "hem": "gold",
            "skirt_bottom": 0.33, "boots": None, "feet": "leather", "gear": ["wraps"]},
        "skutatoi": {
            **LAM, "name": "Skutatoi", "role": "Shield infantry", "pose": "b15_shieldwall", "plume": "b15_byz_purple",
            "lam_skirt": True, "shield_shape": "oval", "shield_r": 0.17, "spear_len": 1.4,
            "gear": ["spear", "shield", "b15_lamellar"]},
        "eastern_roman_skirmishers": {
            "name": "Eastern Roman Skirmishers", "role": "Skirmisher", "pose": "sling", "helmet": "pilos",
            "helmet_color": "linen", "helmet_trim": "b15_byz_green_dark", "torso": "b15_byz_green_light",
            "kilt": "b15_byz_green_light", "sleeve": "b15_byz_green_light", "thigh": "linen", "shin": "linen",
            "hem": "b15_byz_green", "boots": None, "feet": "leather", "leg_wraps": "leather",
            "strap": "leather", "gear": ["sling"]},
        "eastern_roman_war_drummers": {
            "name": "Eastern Roman War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_spangen",
            "cheek_guards": False, "nose_guard": False, "plume": "b15_byz_purple", "torso": "b15_byz_purple",
            "kilt": "b15_byz_purple", "sleeve": "b15_byz_purple", "strap": "gold", "drum_body": "b15_byz_green",
            "gear": ["drum"]},
        "bucellarii": {
            **LAM, "name": "Bucellarii", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "plume": "b15_byz_purple", "cape": "b15_byz_purple", "clasp": "gold", "spear_len": 1.8,
            "vamplate": False, "spear_tip": "iron", "pennon": "b15_byz_purple", "pennon2": "gold",
            "attack": "couch", "busy_L": True, "shield_r": 0.13, "gear": ["b15_lance", "shield", "b15_lamellar"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": None, "cloth": "b15_byz_purple", "cloth_trim": "gold", "plume": "b15_byz_purple",
                     "bit": "gold"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "cap",
            "helmet_color": "leather", "torso": "tunic_brown", "kilt": "tunic_brown", "sleeve": "tunic_brown",
            "hem": "b15_byz_green", "thigh": "linen", "shin": "linen", "boots": None, "feet": "leather",
            "leg_wraps": "leather_dark", "bow_recurve": 0.05, "quiver_color": "leather", "gear": ["bow", "quiver"]},
    },
}
