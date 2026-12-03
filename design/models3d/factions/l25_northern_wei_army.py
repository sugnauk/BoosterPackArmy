"""L25 Northern Wei Army: the Xianbei frontier host on the windy grassland. Wei red and
black over iron lamellar, flared lamellar helmet flaps with spike and tassel: swordsmen with
ring-pommel dao and round shields, border spearmen with levelled spears, horse archers,
a field drummer, the armoured horse guard on fully barded horses with pennoned lances,
and fur-hooded mounted scouts. Boss: Mulan, in gilded lamellar and a red cloak on a white
horse, dao raised; red swallow-tail banner and a red-orange glow."""
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_wei_red": "#b5372d", "b15_wei_red_dark": "#5e1a14", "b15_wei_tan": "#c8a56e",
    "b15_wei_black": "#24201f",
}
SHADE_EXTRA = {"b15_wei_red": "b15_wei_red_dark", "b15_wei_red_dark": "black", "b15_wei_tan": "leather_light",
               "b15_wei_black": "black"}

LAM = {"lam": "iron", "lam2": "b15_wei_black", "lam_studs": None, "torso_trim": "b15_wei_red"}

FACTION = {
    "id": "northern_wei_army", "level": 25, "age": 3, "name": "Northern Wei Army",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b15_wei_red", "torso_detail": "tunic", "kilt": "b15_wei_red", "hem": "b15_wei_black",
              "sleeve": "b15_wei_red", "thigh": "b15_wei_tan", "shin": "b15_wei_tan", "boots": "b15_wei_black",
              "belt": "b15_wei_black", "buckle": "gold", "helmet": "b15_wei_helm", "helmet_trim": "b15_wei_red",
              "flap": "iron", "tassel": "b15_wei_red", "flag": "b15_wei_red", "spear_tip": "iron", "blade": "iron",
              "shaft": "b15_wei_black", "shield_field": "b15_wei_red", "shield_rim": "b15_wei_black",
              "emblem_color": "gold"},
    "units": {
        "northern_wei_swordsmen": {
            **LAM, "name": "Northern Wei Swordsmen", "role": "Melee infantry", "pose": "sword_ready",
            "lam_skirt": True, "emblem": "sun", "shield_r": 0.17, "sword_tassel": "b15_wei_red",
            "gear": ["b15_dao", "shield", "b15_lamellar"]},
        "border_spearmen": {
            **LAM, "name": "Border Spearmen", "role": "Spear infantry", "pose": "b15_levelled", "attack": "thrust",
            "flap": "b15_wei_red", "spear_len": 1.7, "spear_grip": 0.3, "gear": ["spear", "b15_lamellar"]},
        "mounted_bowmen": {
            **LAM, "name": "Mounted Bowmen", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_bow",
            "helmet_color": "leather", "flap": "leather_dark", "lam": "leather", "lam2": "leather_dark",
            "lam_rows": (0.54, 0.62), "lam_shoulders": False, "bow_recurve": 0.06, "bow": "b15_wei_black",
            "quiver_color": "b15_wei_red", "gear": ["bow", "quiver", "b15_lamellar"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"saddle": "b15_wei_black", "saddle_trim": "b15_wei_red"}},
        "field_drummer": {
            "name": "Field Drummer", "role": "Signal support", "pose": "drum", "helmet": "b15_headscarf",
            "helmet_color": "b15_wei_black", "torso": "b15_wei_tan", "kilt": "b15_wei_tan", "sleeve": "b15_wei_tan",
            "hem": "b15_wei_red", "drum_body": "b15_wei_red", "drum_studs": "gold", "drum_band": "b15_wei_black",
            "drum_r": 0.13, "gear": ["b15_war_drum"]},
        "armoured_horse_guard": {
            **LAM, "name": "Armoured Horse Guard", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "lam_skirt": True, "spear_len": 1.9, "pennon": "b15_wei_red", "pennon2": "b15_wei_black",
            "vamplate": False, "spear_tip": "iron", "attack": "couch", "busy_L": True,
            "gear": ["b15_lance", "b15_lamellar"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "build": b15.armoured_horse, "horse_armour": "iron", "horse_armour2": "b15_wei_black",
            "tack": {"saddle": None, "cloth": "b15_wei_red", "cloth_trim": "b15_wei_black",
                     "plume": "b15_wei_red"}},
        "mounted_scout": {
            "name": "Mounted Scout", "role": "Scout cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "hood", "helmet_color": "fur", "hood_band": "b15_wei_red", "torso": "b15_wei_tan",
            "kilt": "b15_wei_tan", "sleeve": "b15_wei_tan", "cape": "fur_light", "clasp": "bronze",
            "beard": None, "busy_L": False, "gear": ["b15_dao"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark", "body": (0.23, 0.6, 0.27)},
            "tack": {"saddle": "b15_wei_red", "saddle_trim": "b15_wei_black"}},
        "mulan": {
            **LAM, "name": "Mulan", "role": "Featured boss", "boss": True, "type": "cavalry", "pose": "ride_sword",
            "beard": None, "lam": "gold", "lam2": "bronze", "lam_skirt": True, "helmet_color": "b15_steel",
            "helmet_trim": "gold", "flap": "gold", "tassel": "b15_wei_red", "torso": "b15_wei_red",
            "cape": "b15_wei_red", "clasp": "gold", "bracers": "gold", "blade": "b15_steel", "hilt": "gold",
            "sword_tassel": "b15_wei_red", "busy_L": False, "gear": ["b15_dao", "b15_lamellar"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": "b15_wei_red", "saddle_trim": "gold", "plume": "b15_wei_red", "bit": "gold"},
            "boss_banner": "b15_wei_red", "boss_banner2": "b15_wei_black", "boss_banner_style": "swallow",
            "boss_emblem": "diamond", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_red", "glow2": "glow_orange", "boss_ring": "flames", "boss_base": "b15_wei_black"},
    },
}
