"""L27 Camelot: the court of the Round Table in its courtyard. Camelot sky blue, white and
gold over grey mail: mailed men-at-arms in nasal helmets behind kite shields with the gold
cross, quilted squires with flanged maces and bucklers, kettle-hatted crossbowmen, the
Grail standard bearer in white, Legendary Knights in winged great helms on caparisoned
white horses, and a royal herald with a long trumpet and quartered tabard. Boss: King
Arthur, crowned, in a blue surcoat with the golden dragon, red cloak, Excalibur raised over
a red-dragon shield; blue swallow-tail banner and a blue rune ring."""
import kit

PALETTE_EXTRA = {
    "b15_cam_blue": "#59a2c6", "b15_cam_blue_dark": "#234759", "b15_cam_blue_light": "#b9e2f7",
    "b15_cam_red": "#b3262e",
}
SHADE_EXTRA = {"b15_cam_blue": "b15_cam_blue_dark", "b15_cam_blue_dark": "black",
               "b15_cam_blue_light": "b15_cam_blue", "b15_cam_red": "red_dark"}

MAIL = {"torso": "b15_mail", "torso_hi": "b15_mail_dark", "torso_detail": "scale", "sleeve": "b15_mail",
        "forearm": "b15_mail", "kilt": "b15_mail", "hem": "b15_mail_dark", "skirt_bottom": 0.23,
        "thigh": "b15_mail_dark", "shin": "b15_mail"}
SURCOAT = {"torso": "b15_cam_blue", "torso_detail": "tunic", "kilt": "b15_cam_blue", "hem": "gold",
           "skirt_bottom": 0.2, "sleeve": "b15_mail", "forearm": "b15_mail", "thigh": "b15_mail_dark",
           "shin": "b15_mail", "charge": "cross", "charge_color": "gold"}

FACTION = {
    "id": "camelot", "level": 27, "age": 3, "name": "Camelot",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b15_cam_blue", "torso_detail": "tunic",
              "kilt": "b15_cam_blue", "hem": "gold", "feet": "leather_dark", "boots": "leather_dark",
              "belt": "leather_dark", "buckle": "gold", "helmet_color": "b15_steel", "blade": "b15_steel",
              "blade_shape": "straight", "blade_len": 0.4, "hilt": "gold", "spear_tip": "b15_steel",
              "shield_field": "b15_cam_blue", "shield_rim": "b15_steel", "charge": "cross", "charge_color": "gold",
              "flag": "b15_cam_blue"},
    "units": {
        "camelot_men_at_arms": {
            **MAIL, "name": "Camelot Men-at-Arms", "role": "Elite infantry", "pose": "sword_strike", "scale": 1.1,
            "helmet": "b15_nasal", "cape": "b15_cam_blue", "clasp": "gold", "beard": "hair_brown",
            "gear": ["sword", "b15_kite"]},
        "round_table_squires": {
            "name": "Round Table Squires", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b15_coif",
            "helmet_color": "b15_padded", "torso": "b15_padded", "kilt": "b15_padded", "hem": "b15_cam_blue",
            "sleeve": "b15_padded", "thigh": "b15_cam_blue", "shin": "b15_cam_blue", "mace_head": "b15_steel",
            "mace_style": "flanged", "shield_r": 0.11, "emblem": "boss", "emblem_color": "b15_steel",
            "shield_field": "b15_cam_blue", "busy_L": True, "gear": ["mace", "shield", "b15_quilted"]},
        "crossbowmen": {
            "name": "Crossbowmen", "role": "Ranged infantry", "pose": "b15_xbow", "helmet": "b15_kettle",
            "torso": "b15_cam_blue", "kilt": "b15_cam_blue", "sleeve": "b15_padded", "hem": "b15_cam_blue_dark",
            "thigh": "b15_cam_blue_light", "shin": "b15_cam_blue_light", "xbow": "wood", "prod": "b15_steel",
            "lock": "b15_mail_dark", "prod_tips": "b15_mail_dark", "arrow_tip": "b15_steel",
            "quiver_color": "leather", "fletch": "b15_cam_blue", "gear": ["b15_crossbow", "b15_quilted"]},
        "grail_standard_bearer": {
            **SURCOAT, "name": "Grail Standard Bearer", "role": "Signal support", "pose": "banner",
            "helmet": "b15_nasal", "torso": "white", "kilt": "white", "hem": "b15_cam_blue", "charge": "b15_grail",
            "charge_color": "gold", "flag": "white", "flag2": "b15_cam_blue", "gear": ["b15_grail_banner",
                                                                                     "b15_surcoat"]},
        "legendary_knights": {
            **SURCOAT, "name": "Legendary Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b15_great_helm", "knight_crest": "wings", "crest_color": "gold", "busy_L": True,
            "gear": ["sword", "b15_heater", "b15_surcoat"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": None, "cloth": "b15_cam_blue", "cloth_trim": "gold", "plume": "gold", "bit": "gold",
                     "barding": None}},
        "royal_herald": {
            "name": "Royal Herald", "role": "Signal support", "pose": "b15_trumpet", "attack": "horn",
            "helmet": "b15_cap_feather", "helmet_color": "b15_cam_blue", "torso": "white", "kilt": "white",
            "sleeve": "white", "tabard": "b15_cam_blue", "tabard2": "gold", "trumpet_flag": "b15_cam_blue",
            "trumpet_flag2": "gold", "trumpet_charge": "gold", "thigh": "b15_cam_blue", "shin": "gold",
            "boots": None, "feet": "leather_dark", "gear": ["b15_trumpet", "b15_tabard"]},
        "king_arthur": {
            **SURCOAT, "name": "King Arthur", "role": "Featured boss", "boss": True, "pose": "sword_strike",
            "helmet": "crown", "helmet_color": "gold", "jewel": "b15_cam_red", "hair": "hair_brown",
            "beard": "hair_brown", "beard_style": "full", "long_hair": True, "charge": "b15_dragon",
            "charge_color": "gold", "cape": "b15_cam_red", "clasp": "gold", "torso_trim": "gold",
            "pauldrons": "b15_steel", "bracers": "gold", "blade": "b15_steel", "blade_len": 0.5, "hilt": "gold",
            "shield_field": "gold", "shield_rim": "b15_cam_red", "shield_charge": "b15_dragon", "shield_charge_color": "b15_cam_red",
            "boss_banner": "b15_cam_blue", "boss_banner2": "gold", "boss_banner_style": "swallow",
            "boss_emblem": "cross", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_blue", "glow2": "glow_cyan", "boss_ring": "runes", "boss_base": "b15_cam_blue_dark",
            "gear": ["sword", "b15_heater", "b15_surcoat"] },
    },
}

