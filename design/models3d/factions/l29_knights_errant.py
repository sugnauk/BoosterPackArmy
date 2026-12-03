"""L29 Knights Errant: wandering champions at a tournament field, in the forest green and
tawny gold of the errant's livery with black. Mailed foot sergeants in kettle hats with
axes and chevroned heater shields, quilted squires with arming swords and bucklers, hooded
crossbowmen, a page healer with a satchel and glowing staff, errant knights in horned
great helms on black-caparisoned horses with striped lances, and a knight herald winding an
ivory horn in a quartered tabard. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_err_green": "#3f7a4a", "b15_err_green_dark": "#22452a", "b15_err_gold": "#d9a93a",
    "b15_err_black": "#262224",
}
SHADE_EXTRA = {"b15_err_green": "b15_err_green_dark", "b15_err_green_dark": "black", "b15_err_gold": "bronze",
               "b15_err_black": "black"}

MAIL = {"torso": "b15_mail", "torso_hi": "b15_mail_dark", "torso_detail": "scale", "sleeve": "b15_mail",
        "forearm": "b15_mail", "kilt": "b15_mail", "hem": "b15_mail_dark", "skirt_bottom": 0.23,
        "thigh": "b15_mail_dark", "shin": "b15_mail"}

FACTION = {
    "id": "knights_errant", "level": 29, "age": 3, "name": "Knights Errant",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b15_err_green", "torso_detail": "tunic",
              "kilt": "b15_err_green", "hem": "b15_err_gold", "feet": "leather_dark", "boots": "leather_dark",
              "belt": "leather_dark", "buckle": "b15_err_gold", "helmet_color": "b15_steel", "blade": "b15_steel",
              "blade_shape": "straight", "blade_len": 0.38, "hilt": "iron_dark", "spear_tip": "b15_steel",
              "shield_field": "b15_err_green", "shield_rim": "b15_mail_dark", "charge": "chevron",
              "charge_color": "b15_err_gold", "flag": "b15_err_green"},
    "units": {
        "foot_sergeants": {
            **MAIL, "name": "Foot Sergeants", "role": "Melee infantry", "pose": "sword_ready",
            "helmet": "b15_kettle", "beard": "hair_black", "beard_style": "full", "axe_len": 0.5,
            "axe_size": 1.1, "axe_side": "forward", "blade": "iron", "torso_trim": "b15_err_green", "busy_L": True,
            "gear": ["axe", "b15_heater"]},
        "squires": {
            "name": "Squires", "role": "Melee infantry", "pose": "sword_strike", "torso": "b15_padded",
            "kilt": "b15_padded", "hem": "b15_err_green", "sleeve": "b15_err_green", "thigh": "b15_err_gold",
            "shin": "b15_err_green", "hair": "hair_red", "shield_r": 0.1, "emblem": "boss",
            "emblem_color": "b15_steel", "shield_field": "b15_err_gold", "shield_rim": "b15_steel",
            "gear": ["sword", "shield", "b15_quilted"]},
        "crossbowmen": {
            "name": "Crossbowmen", "role": "Ranged infantry", "pose": "b15_xbow", "helmet": "hood",
            "helmet_color": "b15_err_green", "hood_band": "b15_err_gold", "torso": "b15_err_gold",
            "kilt": "b15_err_gold", "hem": "b15_err_green", "sleeve": "b15_err_green", "thigh": "b15_err_green",
            "shin": "b15_err_black", "beard": "hair_brown", "xbow": "wood_dark", "prod": "b15_steel",
            "lock": "iron_dark", "prod_tips": "iron_dark", "arrow_tip": "b15_steel", "quiver_color": "b15_err_black",
            "fletch": "b15_err_gold", "gear": ["b15_crossbow"]},
        "page_healer": {
            "name": "Page Healer", "role": "Healing support", "pose": "cast", "attack": "cast",
            "helmet": "b15_cap_feather", "helmet_color": "b15_err_green", "hair": "hair_red",
            "torso": "linen_white", "kilt": "linen_white", "hem": "b15_err_green", "sleeve": "b15_err_green",
            "thigh": "b15_err_gold", "shin": "b15_err_green", "boots": None, "staff_top": "orb", "orb": "glow_green",
            "satchel": "leather_light", "satchel_mark": "red", "flask": "bronze",
            "gear": ["staff", "b15_satchel"]},
        "errant_knights": {
            **MAIL, "name": "Errant Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b15_great_helm", "knight_crest": "horns", "crest_color": "b15_err_gold",
            "helmet_trim": "b15_err_gold", "torso": "b15_err_black", "torso_detail": "tunic",
            "kilt": "b15_err_black", "hem": "b15_err_gold", "skirt_bottom": 0.2, "charge": "pale",
            "charge_color": "b15_err_gold", "shield_field": "b15_err_black", "shield_charge": "pale",
            "spear_len": 1.75, "lance_stripes": "b15_err_gold", "shaft": "b15_err_black",
            "pennon": "b15_err_gold", "pennon2": "b15_err_black", "attack": "couch", "busy_L": True,
            "gear": ["b15_lance", "b15_heater", "b15_surcoat"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "b15_err_black", "cloth_trim": "b15_err_gold",
                     "plume": "b15_err_gold"}},
        "knight_herald": {
            "name": "Knight Herald", "role": "Signal support", "pose": "horn", "attack": "horn",
            "helmet": "b15_cap_feather", "helmet_color": "b15_err_black", "plume": "b15_err_gold",
            "torso": "linen_white", "kilt": "linen_white", "sleeve": "b15_err_black", "tabard": "b15_err_green",
            "tabard2": "b15_err_gold", "thigh": "b15_err_green", "shin": "b15_err_gold", "boots": None,
            "horn_color": "ivory", "horn_band": "b15_err_gold", "gear": ["horn", "b15_tabard"]},
    },
}
