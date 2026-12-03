"""L44 Mongol Empire: Genghis Khan's host on the open steppe. Steppe green and gold with
fur: bokh wrestlers in open zodog jackets, lamellar spearmen with wicker shields, horse
archers, naqara kettle-drummers, the Kheshig guard with spears and shields, and javelin
scouts. Boss: Genghis Khan on a white horse: white felt fur-brimmed hat, gilded lamellar
over a green deel, sabre raised, the white nine-tailed tug on his back and a gold ring."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_mon_green": "#4f9a4a", "b32_mon_green_dark": "#2b5a28",
    "b32_mon_ochre": "#c99a3a",
    "b32_mon_russet": "#8a5a32", "b32_mon_russet_dark": "#56361c",
    "b32_mon_wicker": "#b89a5c", "b32_mon_dun": "#b08a58",
}
SHADE_EXTRA = {"b32_mon_green": "b32_mon_green_dark", "b32_mon_green_dark": "black", "b32_mon_ochre": "bronze",
               "b32_mon_russet": "b32_mon_russet_dark", "b32_mon_russet_dark": "black",
               "b32_mon_wicker": "leather_light", "b32_mon_dun": "leather_light"}

PONY = {"body": (0.23, 0.56, 0.27), "neck": ((0, -0.25, 0.62), (0, -0.4, 0.9), 0.09, 0.07)}

FACTION = {
    "id": "mongol_empire", "level": 44, "age": 4, "name": "Mongol Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b32_mon_green", "torso_detail": "tunic", "sleeve": "b32_mon_green", "kilt": "b32_mon_green",
              "hem": "b32_mon_ochre", "skirt_bottom": 0.24, "deel_trim": "b32_mon_ochre", "sash": "b32_mon_ochre",
              "belt": "leather_dark", "buckle": "gold", "thigh": "leather", "shin": "leather",
              "boots": "leather_dark", "closed_helmets": CLOSED, "shield_field": "b32_mon_wicker",
              "shield_rim": "leather_dark", "emblem": "rings", "emblem_color": "b32_mon_green",
              "emblem_color2": "b32_mon_ochre", "spear_tip": "iron", "blade": "iron", "hilt": "gold",
              "bow": "leather_dark", "bow_recurve": 0.07, "bow_tips": "bone", "arrow_tip": "iron",
              "quiver_color": "leather", "fur": "fur", "flag": "b32_mon_green"},
    "units": {
        "mongol_brawlers": {
            "name": "Mongol Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "hair_style": "topknot", "torso": "skin_tan", "torso_detail": "muscle", "sleeve": "b32_mon_green",
            "vest": "b32_mon_green", "kilt": "b32_mon_ochre", "skirt_bottom": 0.38, "thigh": "skin_tan",
            "shin": "skin_tan", "boots": "leather", "belt": "b32_mon_ochre", "gear": ["wraps", "b32_vest"]},
        "mongol_spearmen": {
            "name": "Mongol Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "b32_mongol",
            "helmet_color": "iron", "flaps": "leather", "torso": "leather", "torso_hi": "leather_dark",
            "torso_detail": "scale", "spear_len": 1.4, "shield_r": 0.17, "shield_studs": False,
            "gear": ["spear", "b32_round"]},
        "horse_archers": {
            "name": "Horse Archers", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_bow",
            "helmet": "b32_mongol", "helmet_color": "leather", "helmet_trim": "leather_dark", "flaps": "fur",
            "gear": ["bow", "quiver", "b32_deel"],
            "horse": {**PONY, "coat": "b32_mon_dun", "mane": "horse_black"},
            "tack": {"saddle": "b32_mon_green", "saddle_trim": "b32_mon_ochre"}},
        "mongol_war_drummers": {
            "name": "Mongol War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b32_fur_hat",
            "helmet_color": "b32_mon_green", "drum_body": "bronze", "drum_r": 0.14, "drum_pos": (0, -0.2, 0.45),
            "strap": "b32_mon_ochre", "gear": ["drum", "b32_deel"]},
        "kheshig": {
            "name": "Kheshig", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "b32_mongol", "helmet_color": "iron", "helmet_trim": "gold", "plume": "red",
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "gold",
            "sleeve": "b32_mon_green", "kilt": "iron", "hem": "gold", "spear_len": 1.6, "shield_r": 0.15,
            "shield_field": "b32_mon_green", "emblem_color": "gold", "gear": ["spear", "b32_round"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "b32_mon_green", "cloth_trim": "gold", "plume": "red"}},
        "mongol_scout": {
            "name": "Mongol Scout", "role": "Scout cavalry", "type": "cavalry", "pose": "ride_javelin",
            "helmet": "b32_fur_hat", "helmet_color": "b32_mon_ochre", "torso": "b32_mon_russet",
            "sleeve": "b32_mon_russet", "kilt": "b32_mon_russet", "beard": None, "gear": ["javelin", "b32_deel"],
            "horse": {**PONY, "coat": "horse_bay", "mane": "horse_black", "socks": "horse_white"},
            "tack": {"saddle": "b32_mon_green", "saddle_trim": "b32_mon_ochre"}},
        "genghis_khan": {
            "name": "Genghis Khan", "role": "Featured boss", "boss": True, "type": "cavalry", "pose": "ride_sword",
            "helmet": "b32_fur_hat", "helmet_color": "b32_white", "fur": "b32_fur_grey", "helmet_trim": "gold",
            "hair": "hair_grey", "beard": "hair_grey", "torso": "gold", "torso_hi": "bronze",
            "torso_detail": "scale", "torso_trim": "b32_mon_green", "sleeve": "b32_mon_green",
            "kilt": "b32_mon_green", "hem": "gold", "bracers": "gold", "cape": "b32_mon_green_dark", "clasp": "gold",
            "blade": "b32_white", "hilt": "gold", "blade_len": 0.38, "tug_hair": "b32_white", "tug_metal": "gold",
            "back_banner": "tug", "gear": ["sword", "b32_back_banner"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": None, "cloth": "b32_mon_green", "cloth_trim": "gold", "plume": "b32_white",
                     "bit": "gold"},
            "boss_banner": False, "boss_trim": "gold", "glow": "glow_gold", "glow2": "glow_green",
            "boss_ring": "double", "boss_base": "b32_mon_green_dark"},
    },
}
