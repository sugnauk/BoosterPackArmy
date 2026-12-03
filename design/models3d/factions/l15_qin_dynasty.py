"""L15 Qin Dynasty: the terracotta army in life. Qin blue robes and trousers under brown
lacquered plate armour studded with bronze rivets, bare heads with the Qin side topknot
(officers in cloth caps), ji halberds, crossbows with bronze locks, a big studded war drum,
a parasol command chariot, and banner guards with lacquered shields. Boss: Qin Shi Huang
in black imperial robes and the mianguan crown with its bead curtains, a long bronze jian
raised; black-and-gold standard, gold glow."""
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_qin_blue": "#5973c6", "b15_qin_blue_dark": "#233059", "b15_qin_blue_light": "#b9c8f7",
    "b15_qin_lacquer": "#6b4630", "b15_qin_lacquer_dark": "#43291b",
    "b15_qin_black": "#1f1d22",
}
SHADE_EXTRA = {"b15_qin_blue": "b15_qin_blue_dark", "b15_qin_blue_dark": "black", "b15_qin_blue_light": "b15_qin_blue",
               "b15_qin_lacquer": "b15_qin_lacquer_dark", "b15_qin_lacquer_dark": "black",
               "b15_qin_black": "black"}

ARMOUR = {"lam": "b15_qin_lacquer", "lam2": "b15_qin_lacquer_dark", "lam_studs": "bronze_light", "lam_apron": True}

kit.POSES["b15_qin_ji"] = {  # ji held two-handed, point lowered toward the enemy
    "lean": 7, "twist": -14, "head": (0, 0, 10),
    "elbow_R": (-0.25, 0.07, 0.70), "wrist_R": (-0.21, -0.02, 0.80),
    "elbow_L": (0.21, -0.09, 0.53), "wrist_L": (0.17, -0.21, 0.59),
    "spear_dir": (0.06, -1, -0.04), "spear_grip": 0.5, **kit.LUNGE}

FACTION = {
    "id": "qin_dynasty", "level": 15, "age": 2, "name": "Qin Dynasty",
    "style": {"skin": "skin", "hair": "hair_black", "beard": None, "helmet": "b15_qin_topknot", "band": "red",
              "torso": "b15_qin_blue", "torso_detail": "tunic", "kilt": "b15_qin_blue", "hem": "b15_qin_blue_dark",
              "skirt_bottom": 0.3, "sleeve": "b15_qin_blue", "thigh": "b15_qin_blue_light",
              "shin": "b15_qin_blue_light", "leg_wraps": "b15_qin_blue_dark", "feet": "leather_dark",
              "belt": "leather_dark", "buckle": "bronze_light", "flag": "b15_qin_black",
              "spear_tip": "bronze_light", "shaft": "b15_qin_lacquer_dark", "blade": "bronze_light",
              "shield_field": "b15_qin_lacquer", "shield_rim": "red", "emblem": None},
    "units": {
        "qin_brawlers": {
            "name": "Qin Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "skin",
            "torso_detail": "muscle", "sleeve": None, "kilt": "b15_qin_blue", "skirt_bottom": 0.33,
            "belt": "red", "armbands": "red", "beard": "hair_black", "beard_style": "full", "gear": ["wraps"]},
        "qin_spearmen": {
            **ARMOUR, "name": "Qin Spearmen", "role": "Spear infantry", "pose": "b15_qin_ji", "spear_len": 1.55,
            "lam_rows": (0.5, 0.56, 0.62), "attack": "thrust", "beard": "hair_black", "beard_style": "full",
            "gear": ["zhou_ji", "b15_lamellar"]},
        "crossbowmen": {
            **ARMOUR, "name": "Crossbowmen", "role": "Ranged infantry", "pose": "b15_xbow", "torso": "b15_qin_blue_light",
            "lam_rows": (0.56, 0.62), "lam_apron": False, "lam_shoulders": False, "xbow": "b15_qin_lacquer",
            "prod": "b15_qin_lacquer_dark", "lock": "bronze", "quiver_color": "b15_qin_lacquer", "fletch": "red",
            "gear": ["b15_crossbow", "b15_lamellar"]},
        "qin_war_drummers": {
            "name": "Qin War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_qin_cap",
            "helmet_color": "b15_qin_blue_dark", "torso": "red", "kilt": "red", "sleeve": "red", "hem": "b15_qin_blue",
            "drum_body": "red", "drum_studs": "bronze_light", "drum_band": "b15_qin_black", "drum_r": 0.14,
            "gear": ["b15_war_drum"]},
        "qin_chariots": {
            "name": "Qin Chariots", "role": "Chariot", "type": "chariot", "build": b15.qin_chariot,
            "chariot_color": "b15_qin_black", "chariot_trim": "bronze_light", "chariot_emblem": "red", "spokes": 12,
            "plume": "red", "parasol": "b15_qin_blue_light", "parasol_trim": "red",
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "horse_cloth": "b15_qin_blue", "horse_cloth_trim": "red",
            "crew": [{"pose": "drive", "helmet": "b15_qin_cap", "helmet_color": "b15_qin_black", **ARMOUR,
                      "lam_rows": (0.52, 0.6), "lam_apron": False, "gear": ["b15_lamellar"], "at": (-0.13, 0.2)},
                     {"pose": "zhou_ge_ready", "ge_len": 1.3, "ge_grip": 0.35, "attack": "thrust", **ARMOUR,
                      "lam_rows": (0.52, 0.6), "lam_apron": False, "at": (0.13, 0.25),
                      "gear": ["zhou_ge", "b15_lamellar"]}]},
        "qin_banner_guard": {
            **ARMOUR, "name": "Qin Banner Guard", "role": "Shield infantry", "pose": "sword_ready",
            "helmet": "b15_qin_cap", "helmet_color": "b15_qin_lacquer_dark", "lam_skirt": True, "lam_apron": False,
            "lam_rows": (0.5, 0.56, 0.62), "shield_shape": "rect", "shield_r": 0.2, "busy_L": True,
            "flag": "b15_qin_black", "flag_mark": "red", "blade": "bronze_light", "sword_tassel": "red",
            "gear": ["b15_dao", "zhou_shield", "b15_lamellar", "b15_back_flag"]},
        "qin_shi_huang": {
            "name": "Qin Shi Huang", "role": "Featured boss", "boss": True, "pose": "command", "attack": "command",
            "helmet": "b15_mian", "beard": "hair_black", "beard_style": "full", "torso": "b15_qin_black",
            "torso_detail": "tunic", "kilt": "b15_qin_black", "long_robe": "b15_qin_black", "hem": "gold",
            "sleeve": "b15_qin_black", "forearm": "b15_qin_black", "cuff": "gold", "collar": "red",
            "robe_pattern": "gold", "robe_pattern2": "red", "robe_band": "red", "belt": "gold", "buckle": "red",
            "cape": "red", "clasp": "gold", "thigh": "b15_qin_black", "shin": "b15_qin_black", "leg_wraps": None,
            "boots": "b15_qin_black", "blade": "bronze_light", "blade_len": 0.5, "blade_shape": "straight",
            "hilt": "gold", "busy_L": False,
            "boss_banner": "b15_qin_black", "boss_banner2": "red", "boss_banner_style": "streamer",
            "boss_emblem": "sun", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_amber", "boss_ring": "dais", "boss_base": "b15_qin_black",
            "gear": ["sword", "flared_sleeves", "robe_pattern"]},
    },
}
