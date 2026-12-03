"""L14 Macedonian Empire: the army of Philip and Alexander, in the empire's sea-teal with
white linen and bronze, gold for the king. Pankration brawlers, the pezhetairoi phalanx
with towering sarissas and small star-blazoned shields, kausia-hatted slingers, drummers,
Companion cavalry with the xyston lance, prodromoi scouts with javelins. Boss: Alexander
the Great on Bucephalus (black, white blaze), gilded Phrygian helmet with white plumes,
purple cloak, kopis raised; Vergina-star standard and a teal glow ring."""
import kit

PALETTE_EXTRA = {
    "mac_teal": "#59c6a8", "mac_teal_dark": "#23594a", "mac_teal_light": "#b9f7e6",
    "mac_purple": "#5e2a6e", "mac_purple_dark": "#38173f",
    "horse_chestnut": "#9a5a2e", "horse_chestnut_dark": "#5f3418",
}
SHADE_EXTRA = {"mac_teal": "mac_teal_dark", "mac_teal_dark": "black", "mac_teal_light": "mac_teal",
               "mac_purple": "mac_purple_dark", "mac_purple_dark": "black",
               "horse_chestnut": "horse_chestnut_dark", "horse_chestnut_dark": "black"}

# pezhetairos: sarissa upright on the march, the small shield slung on the left forearm
kit.POSES["mac_sarissa"] = {
    **kit.SHIELD_UP, "lean": 2, "twist": -6, "head": (0, 0, 4),
    "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.12, 0.45),
    "spear_dir": (0, -0.05, 1), "spear_grip": 0.2,
    "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055),
}

FACTION = {
    "id": "macedonian_empire", "level": 14, "age": 2, "name": "Macedonian Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None,
              "torso": "linen_white", "torso_hi": "linen_white", "torso_detail": "tunic", "kilt": "mac_teal",
              "hem": "mac_teal_dark", "feet": "leather", "belt": "leather_dark", "lino_trim": "mac_teal",
              "crest": "mac_teal", "shield_field": "mac_teal", "shield_rim": "bronze", "emblem": "vergina_star",
              "emblem_color": "gold", "flag": "mac_teal"},
    "units": {
        "macedonian_brawlers": {
            "name": "Macedonian Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "skin",
            "torso_hi": "skin", "torso_detail": "muscle", "beard": "hair_brown", "beard_style": "full",
            "kilt": "mac_teal", "skirt_bottom": 0.33, "belt": "mac_teal_dark", "buckle": "gold",
            "armbands": "mac_teal_dark", "gear": ["wraps"]},
        "phalangites": {
            "name": "Phalangites", "role": "Spear infantry", "pose": "mac_sarissa", "helmet": "phrygian",
            "helmet_trim": "bronze_dark", "crest_size": 0.11, "pteruges": "linen_white", "greaves": "bronze",
            "shield_r": 0.13, "spear_len": 2.2, "spear_grip": 0.2, "spear_tip": "iron",
            "gear": ["sarissa", "shield", "linothorax"]},
        "macedonian_skirmishers": {
            "name": "Macedonian Skirmishers", "role": "Skirmisher", "pose": "sling", "helmet": "kausia",
            "helmet_color": "linen", "helmet_trim": "mac_teal", "torso": "mac_teal", "torso_hi": "mac_teal",
            "kilt": "mac_teal", "hem": "linen_white", "strap": "leather", "beard": "hair_black",
            "hair": "hair_black", "gear": ["sling"]},
        "macedonian_war_drummers": {
            "name": "Macedonian War Drummers", "role": "Signal support", "pose": "drum", "helmet": "attic",
            "crest": "mac_teal_light", "torso": "mac_teal", "torso_hi": "mac_teal", "kilt": "linen_white",
            "hem": "mac_teal", "strap": "leather", "drum_body": "mac_teal", "drum_r": 0.12, "gear": ["drum"]},
        "companion_cavalry": {
            "name": "Companion Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "boeotian", "helmet_trim": "gold", "torso": "linen_white", "pteruges": "linen_white",
            "cape": "mac_teal", "clasp": "gold", "boots": "leather", "spear_len": 1.75, "spear_tip": "iron",
            "attack": "couch", "gear": ["spear", "linothorax"], "busy_L": True,
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "mac_teal", "cloth_trim": "gold", "plume": "linen_white"}},
        "companion_scout": {
            "name": "Companion Scout", "role": "Scout cavalry", "type": "cavalry", "pose": "ride_javelin",
            "helmet": "petasos", "helmet_color": "linen", "helmet_trim": "mac_teal", "torso": "mac_teal",
            "torso_hi": "mac_teal", "kilt": "mac_teal", "hem": "linen_white", "cape": "linen_white",
            "boots": "leather_light", "gear": ["javelin"],
            "horse": {"coat": "horse_chestnut", "mane": "horse_chestnut_dark", "blaze": "horse_white"},
            "tack": {"saddle": None, "cloth": "linen_white", "cloth_trim": "mac_teal"}},
        "alexander_the_great": {
            "name": "Alexander the Great", "role": "Featured boss", "boss": True, "type": "cavalry",
            "pose": "ride_sword", "helmet": "phrygian", "helmet_color": "gold", "helmet_trim": "bronze",
            "side_plumes": "plume_white", "crest": "plume_white", "crest_size": 0.13, "hair": "hair_brown",
            "linothorax": "gold", "lino_trim": "linen_white", "gorgon": "mac_teal", "torso": "gold",
            "torso_hi": "gold", "pteruges": "linen_white", "kilt": "mac_purple", "hem": "gold",
            "cape": "mac_purple", "clasp": "gold", "boots": "leather_dark", "bracers": "gold",
            "sword_style": "kopis", "blade": "iron", "gear": ["sword", "linothorax"], "busy_L": True,
            "horse": {"coat": "horse_black", "mane": "horse_black", "blaze": "horse_white"},
            "tack": {"saddle": None, "cloth": "mac_purple", "cloth_trim": "gold", "plume": "plume_white",
                     "bit": "gold"},
            "boss_banner": "mac_teal", "boss_banner2": "gold", "boss_banner_style": "standard",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_teal", "glow2": "glow_cyan", "boss_ring": "double", "boss_base": "mac_teal_dark"},
    },
}
