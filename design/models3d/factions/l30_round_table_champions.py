"""L30 Round Table Champions: the champions on the stone causeway, in Lancelot's silver
and gules with azure. Champion knights in plumed great helms with the red cross, a lance
guard in nasal helmets with bend-sinister kite shields and pennoned lances, quilted
crossbow squires, a herald with a long trumpet and quartered tabard, azure knights errant
with flanged maces and fan-crested helms, and a champion squire with arming sword and
buckler. Boss: Sir Lancelot du Lac, silver with three red bends, plumed great helm,
couched pennoned lance on a white charger; crimson glow."""
import kit

PALETTE_EXTRA = {
    "b15_rtc_red": "#a51f2b", "b15_rtc_red_dark": "#5e1017", "b15_rtc_azure": "#2c4f9a",
    "b15_rtc_silver": "#e4e6e8",
}
SHADE_EXTRA = {"b15_rtc_red": "b15_rtc_red_dark", "b15_rtc_red_dark": "black", "b15_rtc_azure": "tunic_blue",
               "b15_rtc_silver": "b15_steel"}

SURCOAT = {"torso": "b15_rtc_silver", "torso_detail": "tunic", "kilt": "b15_rtc_silver", "hem": "b15_rtc_red",
           "skirt_bottom": 0.2, "sleeve": "b15_mail", "forearm": "b15_mail", "thigh": "b15_mail_dark",
           "shin": "b15_mail", "charge": "cross", "charge_color": "b15_rtc_red"}

FACTION = {
    "id": "round_table_champions", "level": 30, "age": 3, "name": "Round Table Champions",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b15_rtc_silver",
              "torso_detail": "tunic", "kilt": "b15_rtc_silver", "hem": "b15_rtc_red", "feet": "leather_dark",
              "boots": "leather_dark", "belt": "leather_dark", "buckle": "gold", "helmet_color": "b15_steel",
              "blade": "b15_steel", "blade_shape": "straight", "blade_len": 0.4, "hilt": "gold",
              "spear_tip": "b15_steel", "shield_field": "b15_rtc_silver", "shield_rim": "b15_mail_dark",
              "charge": "cross", "charge_color": "b15_rtc_red", "flag": "b15_rtc_red"},
    "units": {
        "champion_knights": {
            **SURCOAT, "name": "Champion Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b15_great_helm", "knight_crest": "plume", "crest_color": "b15_rtc_red", "busy_L": True,
            "gear": ["sword", "b15_heater", "b15_surcoat"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": None, "cloth": "b15_rtc_silver", "cloth_trim": "b15_rtc_red", "plume": "b15_rtc_red"}},
        "lance_guard": {
            **SURCOAT, "name": "Lance Guard", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b15_nasal", "torso": "b15_rtc_red", "kilt": "b15_rtc_red", "hem": "b15_rtc_silver",
            "charge": "bend", "charge_color": "b15_rtc_silver", "shield_field": "b15_rtc_red",
            "spear_len": 1.75, "pennon": "b15_rtc_red", "pennon2": "b15_rtc_silver", "attack": "couch",
            "busy_L": True, "gear": ["b15_lance", "b15_kite", "b15_surcoat"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "socks": "horse_white"},
            "tack": {"saddle": None, "cloth": "b15_rtc_red", "cloth_trim": "b15_rtc_silver",
                     "plume": "b15_rtc_silver"}},
        "crossbow_squires": {
            "name": "Crossbow Squires", "role": "Ranged infantry", "pose": "b15_xbow", "helmet": "b15_coif",
            "helmet_color": "b15_mail", "torso": "b15_padded", "kilt": "b15_padded", "hem": "b15_rtc_red",
            "sleeve": "b15_rtc_red", "thigh": "b15_rtc_red", "shin": "b15_rtc_silver", "xbow": "wood",
            "prod": "b15_steel", "lock": "iron_dark", "prod_tips": "iron_dark", "arrow_tip": "b15_steel",
            "quiver_color": "b15_rtc_red", "fletch": "white", "gear": ["b15_crossbow", "b15_quilted"]},
        "herald": {
            "name": "Herald", "role": "Signal support", "pose": "b15_trumpet", "attack": "horn",
            "helmet": "b15_cap_feather", "helmet_color": "b15_rtc_red", "torso": "white", "kilt": "white",
            "sleeve": "b15_rtc_red", "tabard": "b15_rtc_silver", "tabard2": "b15_rtc_red",
            "tabard_charge": "b15_bends", "tabard_charge_color": "b15_rtc_red", "trumpet_flag": "b15_rtc_silver",
            "trumpet_flag2": "b15_rtc_red", "trumpet_charge": "b15_rtc_red", "thigh": "b15_rtc_red",
            "shin": "b15_rtc_silver", "boots": None, "gear": ["b15_trumpet", "b15_tabard"]},
        "knight_errants": {
            **SURCOAT, "name": "Knight Errants", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b15_great_helm", "knight_crest": "fan", "crest_color": "b15_rtc_azure",
            "helmet_trim": "b15_rtc_silver", "torso": "b15_rtc_azure", "kilt": "b15_rtc_azure",
            "hem": "b15_rtc_silver", "charge": "saltire", "charge_color": "b15_rtc_silver",
            "shield_field": "b15_rtc_azure", "mace_head": "b15_steel", "mace_style": "flanged", "mace_len": 0.32,
            "busy_L": True, "gear": ["mace", "b15_heater", "b15_surcoat"],
            "horse": {"coat": "horse_black", "mane": "horse_black", "blaze": "horse_white"},
            "tack": {"saddle": None, "cloth": "b15_rtc_azure", "cloth_trim": "b15_rtc_silver",
                     "plume": "b15_rtc_azure"}},
        "champion_squire": {
            "name": "Champion Squire", "role": "Melee infantry", "pose": "sword_strike", "helmet": "b15_coif",
            "helmet_color": "b15_mail", "torso": "b15_rtc_red", "kilt": "b15_rtc_red", "hem": "b15_rtc_silver",
            "sleeve": "b15_padded", "thigh": "b15_rtc_silver", "shin": "b15_rtc_red", "shield_r": 0.11,
            "emblem": "boss", "emblem_color": "gold", "shield_field": "b15_rtc_silver", "shield_rim": "b15_rtc_red",
            "gear": ["sword", "shield", "b15_quilted"]},
        "lancelot": {
            **SURCOAT, "name": "Lancelot", "role": "Featured boss", "boss": True, "type": "cavalry",
            "pose": "ride_lance", "helmet": "b15_great_helm", "knight_crest": "plume", "crest_color": "plume_white",
            "helmet_trim": "gold", "charge": "bends3", "charge_color": "b15_rtc_red", "shield_charge": "bends3",
            "cape": "b15_rtc_red", "clasp": "gold", "bracers": "gold", "spear_len": 1.9,
            "pennon": "b15_rtc_silver", "pennon2": "b15_rtc_red", "lance_stripes": "b15_rtc_red",
            "attack": "couch", "busy_L": True, "gear": ["b15_lance", "b15_heater", "b15_surcoat"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": None, "cloth": "b15_rtc_silver", "cloth_trim": "b15_rtc_red", "plume": "b15_rtc_red",
                     "bit": "gold", "collar": "gold"},
            "boss_banner": "b15_rtc_silver", "boss_banner2": "b15_rtc_red", "boss_banner_style": "pennant",
            "boss_emblem": "chevron", "boss_emblem_color": "b15_rtc_red", "boss_trim": "gold",
            "glow": "glow_crimson", "glow2": "glow_red", "boss_ring": "double", "boss_base": "b15_rtc_red_dark"},
    },
}
