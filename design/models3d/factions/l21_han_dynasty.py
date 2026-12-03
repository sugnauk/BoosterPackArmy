"""L21 Han Dynasty: the walled northern frontier. Han teal robes and trousers under black-
laced iron lamellar, iron lamellar hoods with red tassels, red lacquered shields. Spearmen
in shield line, crossbowmen with bronze-locked crossbows, a big red studded war drum,
elite cavalry with ji halberds on 'heavenly' horses, and headscarved levy spearmen.
No boss."""
import kit

PALETTE_EXTRA = {
    "b15_han_teal": "#59bdc6", "b15_han_teal_dark": "#235459", "b15_han_teal_light": "#b9f2f7",
    "b15_han_red": "#a3302a", "b15_han_red_dark": "#5c1a16",
}
SHADE_EXTRA = {"b15_han_teal": "b15_han_teal_dark", "b15_han_teal_dark": "black",
               "b15_han_teal_light": "b15_han_teal", "b15_han_red": "b15_han_red_dark", "b15_han_red_dark": "black"}

LAM = {"lam": "iron", "lam2": "iron_dark", "lam_studs": None, "torso_trim": "black"}

FACTION = {
    "id": "han_dynasty", "level": 21, "age": 2, "name": "Han Dynasty",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b15_han_teal", "torso_detail": "tunic", "kilt": "b15_han_teal", "hem": "b15_han_red",
              "skirt_bottom": 0.29, "sleeve": "b15_han_teal", "thigh": "b15_han_teal_light",
              "shin": "b15_han_teal_light", "feet": "black", "boots": "black", "belt": "black",
              "buckle": "gold", "helmet": "b15_han_helm", "tassel": "b15_han_red", "flag": "b15_han_red",
              "spear_tip": "iron", "shaft": "black", "blade": "iron", "shield_field": "b15_han_red",
              "shield_rim": "black", "emblem": None},
    "units": {
        "han_brawlers": {
            "name": "Han Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "hair_style": "topknot", "torso": "skin", "torso_detail": "muscle", "sleeve": None,
            "kilt": "b15_han_red", "hem": "black", "skirt_bottom": 0.33, "belt": "b15_han_teal",
            "armbands": "b15_han_red", "boots": None, "feet": "leather_dark", "gear": ["wraps"]},
        "han_spearmen": {
            **LAM, "name": "Han Spearmen", "role": "Spear infantry", "pose": "b15_shieldwall", "lam_skirt": True,
            "spear_len": 1.4, "shield_shape": "tall", "shield_r": 0.17, "gear": ["spear", "shield", "b15_lamellar"]},
        "han_crossbowmen": {
            **LAM, "name": "Han Crossbowmen", "role": "Ranged infantry", "pose": "b15_xbow",
            "lam_rows": (0.52, 0.58, 0.64), "lam_shoulders": False, "xbow": "black", "prod": "b15_han_red_dark",
            "lock": "bronze", "quiver_color": "b15_han_red", "fletch": "b15_han_teal_light",
            "gear": ["b15_crossbow", "b15_lamellar"]},
        "han_war_drummers": {
            "name": "Han War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_headscarf",
            "helmet_color": "b15_han_red", "torso": "b15_han_red", "kilt": "b15_han_red", "sleeve": "b15_han_red",
            "hem": "black", "drum_body": "b15_han_red", "drum_studs": "gold", "drum_band": "b15_han_teal",
            "drum_r": 0.15, "gear": ["b15_war_drum"]},
        "elite_cavalry": {
            **LAM, "name": "Elite Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_spear",
            "lam_skirt": True, "spear_len": 1.6, "cape": "b15_han_red", "clasp": "gold", "attack": "thrust",
            "spear_dir": (0.04, -1, -0.05), "busy_L": True, "gear": ["zhou_ji", "b15_lamellar"],
            "horse": {"coat": "horse_grey", "mane": "horse_black", "socks": "horse_black"},
            "tack": {"saddle": "b15_han_red", "saddle_trim": "black", "plume": "b15_han_red", "bit": "gold"}},
        "levy_spearman": {
            "name": "Levy Spearman", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b15_headscarf",
            "helmet_color": "b15_han_teal_light", "torso": "linen", "kilt": "linen", "sleeve": "linen",
            "hem": "b15_han_teal", "boots": None, "feet": "leather", "leg_wraps": "linen_dark", "beard": None,
            "spear_len": 1.25, "busy_L": False, "shaft": "wood", "gear": ["spear"]},
    },
}
