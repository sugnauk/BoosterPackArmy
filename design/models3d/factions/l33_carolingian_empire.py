"""L33 Carolingian Empire: Charlemagne's imperial host. Carolingian red and imperial blue with
gold: scale-coated (brunia) infantry with spangenhelms and swords, mail spearmen in nasal
helms and coifs, archers in felt caps, a mitred imperial chaplain with a jewelled cross, the
scara heavy cavalry with pennoned lances and a herald with a long trumpet and the imperial
cross. Boss: Charlemagne on a white charger: octagonal imperial crown, white beard, blue
mantle over a red tunic, Joyeuse raised; a red-and-gold cross banner and a gold double ring."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_caro_red": "#a3302a", "b32_caro_red_dark": "#621a16",
    "b32_caro_blue": "#2f4f9a", "b32_caro_blue_dark": "#1a2d5c",
    "b32_caro_wool": "#c2b08a",
}
SHADE_EXTRA = {"b32_caro_red": "b32_caro_red_dark", "b32_caro_red_dark": "black",
               "b32_caro_blue": "b32_caro_blue_dark", "b32_caro_blue_dark": "black", "b32_caro_wool": "linen_dark"}

FACTION = {
    "id": "carolingian_empire", "level": 33, "age": 3, "name": "Carolingian Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_caro_red", "torso_detail": "tunic", "sleeve": "b32_caro_red", "kilt": "b32_caro_red",
              "hem": "gold", "skirt_bottom": 0.28, "belt": "leather_dark", "buckle": "gold",
              "thigh": "b32_caro_wool", "shin": "b32_caro_wool", "leg_wraps": "b32_caro_red_dark",
              "feet": "leather", "foot_skin": "leather", "closed_helmets": CLOSED,
              "shield_field": "b32_caro_red", "shield_rim": "leather_dark", "emblem_color": "gold",
              "flag": "b32_caro_red", "spear_tip": "iron", "blade": "iron", "hilt": "gold"},
    "units": {
        "frankish_infantry": {
            "name": "Frankish Infantry", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_spangen",
            "helmet_trim": "gold", "plume": "b32_caro_red", "torso": "iron", "torso_hi": "iron_dark",
            "torso_detail": "scale", "torso_trim": "gold", "blade_shape": "straight", "blade_len": 0.36,
            "emblem": "b32_cross", "gear": ["sword", "b32_round"]},
        "mail_spearmen": {
            "name": "Mail Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "b32_nasal",
            "coif": "b32_mail", "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail",
            "kilt": "b32_mail", "hem": "b32_mail_dark", "beard": None, "spear_len": 1.35,
            "shield_field": "b32_caro_blue", "emblem": "b32_pinwheel", "emblem_color": "gold",
            "gear": ["spear", "b32_round", "b32_mail"]},
        "frankish_archers": {
            "name": "Frankish Archers", "role": "Ranged infantry", "pose": "bow", "helmet": "cap",
            "helmet_color": "b32_caro_red", "helmet_trim": "b32_caro_red_dark", "torso": "b32_caro_blue",
            "sleeve": "b32_caro_blue", "kilt": "b32_caro_blue", "hem": "b32_caro_wool", "beard": None,
            "hair": "hair_brown", "bow": "wood", "arrow_tip": "iron", "fletch": "b32_white",
            "gear": ["bow", "quiver"]},
        "imperial_chaplain": {
            "name": "Imperial Chaplain", "role": "Healing support", "pose": "b32_heal", "helmet": "b32_mitre",
            "helmet_color": "b32_white", "beard": "hair_grey", "hair": "hair_grey", "torso": "b32_white",
            "sleeve": "b32_white", "kilt": "b32_white", "long_robe": "b32_white", "hem": "gold",
            "cape": "b32_caro_red", "clasp": "gold", "sash": "gold", "buckle": None, "jewel": "b32_caro_blue",
            "staff_cloth": "b32_caro_red", "gear": ["b32_cross_staff", "robe_pattern"], "robe_pattern": "gold",
            "robe_band": "b32_caro_red"},
        "frankish_heavy_cavalry": {
            "name": "Frankish Heavy Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_spangen", "helmet_trim": "gold", "plume": "b32_caro_red", "torso": "iron",
            "torso_hi": "iron_dark", "torso_detail": "scale", "sleeve": "b32_mail", "kilt": "b32_caro_red",
            "cape": "b32_caro_blue", "clasp": "gold", "boots": "leather_dark", "spear_len": 1.8,
            "pennon": "b32_caro_red", "pennon2": "gold", "shield_r": 0.16, "shield_field": "b32_caro_blue",
            "emblem": "b32_cross", "gear": ["b32_lance", "b32_round"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": None, "cloth": "b32_caro_red", "cloth_trim": "gold"}},
        "imperial_herald": {
            "name": "Imperial Herald", "role": "Signal support", "pose": "b32_trumpet", "helmet": None,
            "beard": None, "torso": "b32_caro_blue", "sleeve": "b32_caro_blue", "kilt": "b32_caro_red",
            "surcoat": "b32_caro_red", "surcoat_emblem": "b32_cross", "surcoat_emblem_color": "gold",
            "trumpet": "gold", "flag": "b32_caro_red", "flag2": "gold", "flag_emblem": "b32_cross",
            "flag_emblem_color": "gold", "gear": ["b32_trumpet", "b32_surcoat"]},
        "charlemagne": {
            "name": "Charlemagne", "role": "Featured boss", "boss": True, "type": "cavalry", "pose": "ride_sword",
            "helmet": "b32_imperial_crown", "jewel": "b32_caro_red", "jewel2": "b32_caro_blue",
            "crown_inner": "b32_caro_red", "hair": "hair_grey", "beard": "b32_white", "beard_style": "full",
            "torso": "b32_caro_red", "torso_detail": "tunic", "torso_trim": "gold", "sleeve": "b32_caro_red",
            "bracers": "gold", "kilt": "b32_caro_red", "hem": "gold", "cape": "b32_caro_blue", "clasp": "gold",
            "boots": "b32_caro_blue_dark", "blade": "b32_white", "hilt": "gold", "blade_shape": "straight",
            "blade_len": 0.42, "shield_r": 0.17, "shield_field": "b32_caro_red", "shield_rim": "gold",
            "emblem": "b32_cross", "emblem_color": "gold", "gear": ["sword", "b32_round"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": None, "cloth": "b32_caro_blue", "cloth_trim": "gold", "plume": "b32_caro_red",
                     "bit": "gold"},
            "boss_banner": "b32_caro_red", "boss_banner2": "gold", "boss_banner_style": "swallow",
            "boss_emblem": "cross", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_crimson", "boss_ring": "double", "boss_base": "b32_caro_blue_dark"},
    },
}
