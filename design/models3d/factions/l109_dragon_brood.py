"""L109 Dragon Brood (the Age of Myth, stage 40; a scorched caldera): red and black, ash and ember. Hooded dragon
cultists with curved blades, small scaly kobold spearmen, winged fire drakes, dragon priests, war drakes and green
wyrmlings. Boss: Ashfang the Elder Dragon, a great red-black dragon."""
PALETTE_EXTRA = {"myth_db_red": "#9a2c22", "myth_db_red_dark": "#4a120d", "myth_db_kobold": "#a5643a"}
SHADE_EXTRA = {"myth_db_red": "myth_db_red_dark", "myth_db_red_dark": "black", "myth_db_kobold": "leather_dark"}
R, RD = "myth_db_red", "myth_db_red_dark"

FACTION = {
    "id": "dragon_brood", "level": 109, "age": 4, "name": "Dragon Brood",
    "style": {"skin": "skin", "hair": "hair_black", "torso": R, "torso_detail": "tunic", "kilt": RD, "hem": "gold",
              "feet": "black", "belt": "black", "helmet_color": "iron_dark", "blade": "iron", "spear_tip": "iron",
              "shield_field": R, "shield_rim": "black", "flag": R, "glow": "glow_orange"},
    "units": {
        "dragon_cultists": {
            "name": "Dragon Cultists", "role": "Melee infantry", "pose": "sword_strike", "helmet": "hood",
            "helmet_color": RD, "blade_shape": "falchion", "gear": ["sword"]},
        "kobold_spearmen": {
            "name": "Kobold Spearmen", "role": "Spear infantry", "pose": "spear_ready", "scale": 0.78,
            "skin": "myth_db_kobold", "torso": "myth_db_kobold", "torso_detail": "scale", "hair": None,
            "helmet": "conical", "gear": ["spear", "shield"]},
        "fire_drakes": {
            "name": "Fire Drakes", "role": "Artillery", "type": "myth_beast", "default_scale": 1.1,
            "beast": {"kind": "myth_drake"}, "fire": True, "glow": "glow_orange"},
        "dragon_priests": {
            "name": "Dragon Priests", "role": "Healing support", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": "black", "long_robe": R, "staff_top": "orb", "orb": "glow_orange", "gear": ["staff"]},
        "drakes": {
            "name": "Drakes", "role": "War beast", "type": "myth_beast", "default_scale": 1.3,
            "beast": {"kind": "myth_drake", "coat": RD, "mane": "black"}, "wing_color": R},
        "wyrmlings": {
            "name": "Wyrmlings", "role": "Skirmisher", "type": "myth_beast", "default_scale": 0.8,
            "beast": {"kind": "myth_wyrmling"}, "glow": "glow_green"},
        "ashfang_the_elder_dragon": {
            "name": "Ashfang the Elder Dragon", "role": "Featured boss", "boss": True, "type": "myth_beast",
            "scale": 2.4, "beast": {"kind": "myth_drake", "coat": R, "mane": "black"}, "wing_color": RD, "fire": True,
            "glow": "glow_orange", "boss_ring": "runes", "boss_base": RD},
    },
}
