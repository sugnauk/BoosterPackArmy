"""L24 Ptolemaic Egypt: Cleopatra's court at the Nile palace quay. Lapis blue, Nile
turquoise and gold over white linen, Greek kit worn by Egyptian soldiers: striped-headcloth
guards with khopesh and round-topped shields, native pikemen levelling the sarissa,
feathered Nubian archers with great bows, a shaven priest-healer with an ankh staff,
gilded cataphracts on barded horses, and marines of the royal barge with boat hooks.
Boss: Cleopatra VII in the vulture crown with horns and sun disc, white pleated gown,
broad gold collar and lapis cloak, raising her golden sceptre; sun standard on a dais."""
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_pte_lapis": "#2c58a6", "b15_pte_lapis_dark": "#18326a",
    "b15_pte_turq": "#3fb3a8", "b15_pte_turq_dark": "#1f6b64",
}
SHADE_EXTRA = {"b15_pte_lapis": "b15_pte_lapis_dark", "b15_pte_lapis_dark": "black",
               "b15_pte_turq": "b15_pte_turq_dark", "b15_pte_turq_dark": "black"}

FACTION = {
    "id": "ptolemaic_egypt", "level": 24, "age": 2, "name": "Ptolemaic Egypt",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": "linen_white",
              "torso_detail": "tunic", "kilt": "linen_white", "hem": "b15_pte_lapis", "feet": "leather",
              "belt": "b15_pte_lapis", "buckle": "gold", "collar": None, "shield_field": "b15_pte_lapis",
              "shield_rim": "gold", "emblem": None, "flag": "b15_pte_lapis", "spear_tip": "bronze_light",
              "blade": "bronze_light"},
    "units": {
        "egyptian_guards": {
            "name": "Egyptian Guards", "role": "Shield infantry", "pose": "sword_ready", "helmet": "hood",
            "helmet_color": "linen_white", "hood_stripes": "b15_pte_lapis", "hood_band": "gold",
            "torso": "b15_pte_turq", "torso_detail": "scale", "torso_hi": "b15_pte_turq_dark",
            "torso_trim": "gold", "collar": "gold", "skirt_bottom": 0.27, "shield_shape": "tall", "shield_r": 0.19,
            "shield_field": "b15_pte_turq", "emblem": "sun", "emblem_color": "gold", "blade_shape": "sickle",
            "busy_L": True, "gear": ["sword", "shield"]},
        "royal_pikemen": {
            "name": "Royal Pikemen", "role": "Spear infantry", "pose": "b15_levelled", "attack": "pike",
            "helmet": "attic", "helmet_color": "bronze", "crest": "b15_pte_lapis", "crest2": "linen_white",
            "crest_size": 0.1, "linothorax": "b15_pte_lapis", "lino_trim": "gold", "pteruges": "linen_white",
            "spear_len": 2.0, "spear_grip": 0.3, "spear_dir": (0.08, -1, 0.08), "gear": ["sarissa", "linothorax"]},
        "nubian_archers": {
            "name": "Nubian Archers", "role": "Ranged infantry", "pose": "bow", "skin": "skin_deep",
            "skin_shade": "eye", "helmet": "band", "band": "red", "feathers": ["plume_white"],
            "torso": "skin_deep", "torso_detail": "muscle", "kilt": "linen_white", "hem": "red", "sash": "red",
            "bow_size": 0.42, "bow": "wood_dark", "bow_tips": "ivory", "quiver_color": "leather_light",
            "armbands": "gold", "gear": ["bow", "quiver"]},
        "court_healer": {
            "name": "Court Healer", "role": "Healing support", "pose": "cast", "attack": "cast", "helmet": None,
            "hair": None, "torso": "linen_white", "kilt": "linen_white", "long_robe": "linen_white",
            "hem": "gold", "collar": "b15_pte_turq", "robe_sash": "b15_pte_lapis", "sleeve": "linen_white",
            "orb": "glow_teal", "jewel": "b15_pte_turq", "pelt": "fur_light",
            "gear": ["b15_ankh_sceptre", "b15_robe_sash", "b15_satchel"], "satchel": "b15_pte_turq",
            "satchel_mark": "gold", "flask": "gold"},
        "ptolemaic_cataphracts": {
            "name": "Ptolemaic Cataphracts", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "boeotian", "helmet_color": "gold", "helmet_trim": "bronze", "torso": "bronze",
            "torso_hi": "gold", "torso_detail": "scale", "torso_trim": "gold", "kilt": "b15_pte_lapis",
            "sleeve": "bronze", "thigh": "bronze_dark", "shin": "bronze_dark", "boots": "leather_dark",
            "cape": "b15_pte_lapis", "clasp": "gold", "spear_len": 1.9, "vamplate": False, "spear_tip": "iron",
            "attack": "couch", "busy_L": True, "gear": ["b15_lance"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "build": b15.armoured_horse, "horse_armour": "bronze", "horse_armour2": "gold",
            "tack": {"saddle": None, "cloth": "b15_pte_turq", "cloth_trim": "gold", 
                     "plume": "b15_pte_lapis"}},
        "royal_barge_guard": {
            "name": "Royal Barge Guard", "role": "Naval infantry", "pose": "spear_ready", "helmet": "hood",
            "helmet_color": "b15_pte_turq", "hood_stripes": "linen_white", "torso": "b15_pte_lapis",
            "kilt": "b15_pte_lapis", "hem": "linen_white", "spear_len": 1.5, "rope": "linen",
            "shield_r": 0.13, "shield_field": "b15_pte_turq", "emblem": "rings", "emblem_color": "gold",
            "gear": ["b15_boathook", "shield"]},
        "cleopatra": {
            "name": "Cleopatra", "role": "Featured boss", "boss": True, "pose": "cast", "attack": "cast",
            "helmet": "b15_vulture_crown", "jewel": "b15_pte_lapis", "torso": "linen_white",
            "kilt": "linen_white", "long_robe": "linen_white", "hem": "gold", "collar": "gold",
            "robe_pattern": "gold", "robe_pattern2": "b15_pte_turq", "robe_band": "b15_pte_lapis",
            "sleeve": None, "bracers": "gold", "armbands": "gold", "cape": "b15_pte_lapis", "clasp": "gold",
            "belt": "gold", "buckle": "b15_pte_turq", "orb": "glow_gold", "busy_L": False,
            "boss_banner": "b15_pte_lapis", "boss_banner2": "gold", "boss_banner_style": "standard",
            "boss_emblem": "sun", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_teal", "glow2": "glow_lapis", "boss_ring": "dais", "boss_base": "b15_pte_lapis_dark",
            "gear": ["b15_ankh_sceptre", "robe_pattern"]},
    },
}
