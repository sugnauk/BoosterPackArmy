"""L43 Mongol Vanguard: the tumen's forward screen on the open steppe. Deep blue deels,
russet and fur: spearmen in leather-flapped helmets with wicker shields, horse archers in
fur hats on steppe ponies, light lancers, a standard bearer with the horse-tail tug,
lamellar Kheshig riders with plumed helmets and lances, and sabre-armed scouts. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_mon_blue": "#2f5f8f", "b32_mon_blue_dark": "#1a3655",
    "b32_mon_russet": "#8a5a32", "b32_mon_russet_dark": "#56361c",
    "b32_mon_wicker": "#b89a5c", "b32_mon_dun": "#b08a58",
}
SHADE_EXTRA = {"b32_mon_blue": "b32_mon_blue_dark", "b32_mon_blue_dark": "black",
               "b32_mon_russet": "b32_mon_russet_dark", "b32_mon_russet_dark": "black",
               "b32_mon_wicker": "leather_light", "b32_mon_dun": "leather_light"}

PONY = {"body": (0.23, 0.56, 0.27), "neck": ((0, -0.25, 0.62), (0, -0.4, 0.9), 0.09, 0.07)}

FACTION = {
    "id": "mongol_vanguard", "level": 43, "age": 4, "name": "Mongol Vanguard",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b32_mon_blue", "torso_detail": "tunic", "sleeve": "b32_mon_blue", "kilt": "b32_mon_blue",
              "hem": "b32_mon_russet", "skirt_bottom": 0.24, "deel_trim": "b32_mon_russet", "sash": "gold",
              "belt": "leather_dark", "buckle": "gold", "thigh": "b32_mon_russet", "shin": "b32_mon_russet",
              "boots": "leather_dark", "closed_helmets": CLOSED, "shield_field": "b32_mon_wicker",
              "shield_rim": "leather_dark", "emblem": "rings", "emblem_color": "b32_mon_blue",
              "emblem_color2": "red", "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark",
              "bow": "leather_dark", "bow_recurve": 0.07, "bow_tips": "bone", "arrow_tip": "iron",
              "quiver_color": "b32_mon_russet", "fur": "fur", "flag": "b32_mon_blue"},
    "units": {
        "steppe_spearmen": {
            "name": "Steppe Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b32_mongol",
            "helmet_color": "leather", "helmet_trim": "leather_dark", "flaps": "leather_light",
            "spear_len": 1.4, "shield_r": 0.17, "shield_studs": False, "gear": ["spear", "b32_round", "b32_deel"]},
        "horse_archers": {
            "name": "Horse Archers", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_bow",
            "helmet": "b32_fur_hat", "helmet_color": "red", "gear": ["bow", "quiver", "b32_deel"],
            "horse": {**PONY, "coat": "horse_bay", "mane": "horse_black"},
            "tack": {"saddle": "red", "saddle_trim": "b32_mon_blue"}},
        "light_lancers": {
            "name": "Light Lancers", "role": "Light cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "b32_mongol", "helmet_color": "iron", "plume": "red", "torso": "b32_mon_russet",
            "sleeve": "b32_mon_russet", "kilt": "b32_mon_russet", "deel_trim": "b32_mon_blue",
            "spear_len": 1.6, "pennon": "red", "pennon2": "b32_mon_blue", "attack": "thrust",
            "gear": ["b32_lance", "b32_deel"],
            "horse": {**PONY, "coat": "b32_mon_dun", "mane": "horse_black"},
            "tack": {"saddle": "b32_mon_blue", "saddle_trim": "red"}},
        "war_standard_bearer": {
            "name": "War Standard Bearer", "role": "Signal support", "pose": "banner", "helmet": "b32_mongol",
            "helmet_color": "iron", "plume": "red", "torso": "leather", "torso_hi": "leather_dark",
            "torso_detail": "scale", "tug_hair": "horse_black", "gear": ["b32_tug"]},
        "kheshig_riders": {
            "name": "Kheshig Riders", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_mongol", "helmet_color": "iron", "helmet_trim": "gold", "plume": "red",
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "gold",
            "sleeve": "b32_mon_blue", "kilt": "iron", "hem": "gold", "spear_len": 1.8, "pennon": "b32_mon_blue",
            "pennon2": "red", "gear": ["b32_lance"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "b32_mon_blue", "cloth_trim": "red", "plume": "red"}},
        "mongol_scout": {
            "name": "Mongol Scout", "role": "Scout cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b32_fur_hat", "helmet_color": "b32_mon_russet", "torso": "b32_mon_russet",
            "sleeve": "b32_mon_russet", "kilt": "b32_mon_russet", "deel_trim": "fur", "beard": None,
            "blade_len": 0.34, "sword_dir": (0.25, 0.3, 1), "gear": ["sword", "b32_deel"],
            "horse": {**PONY, "coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": "b32_mon_russet", "saddle_trim": "b32_mon_blue"}},
    },
}
