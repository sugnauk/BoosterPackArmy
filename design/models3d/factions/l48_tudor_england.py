"""L48 Tudor England: Henry VIII's army out of the royal arsenal. Tudor green and white
livery with the red rose: billmen in kettle hats, pikemen in comb morions and breastplates,
longbowmen in green caps, an armoury sergeant with a partisan, demi-lancers in close
helmets and half armour, and a bombardier with his bronze culverin. Boss: Henry VIII in a
plumed flat bonnet, red-and-gold doublet, gold chain and black gown, sword raised; a
green-and-white war-flag and a studded ring."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_tud_green": "#2f6b3a", "b32_tud_green_dark": "#193d20",
    "b32_tud_red": "#b0262e", "b32_tud_red_dark": "#65141a",
}
SHADE_EXTRA = {"b32_tud_green": "b32_tud_green_dark", "b32_tud_green_dark": "black",
               "b32_tud_red": "b32_tud_red_dark", "b32_tud_red_dark": "black"}

kit.POSES["b32_pike"] = {**kit.SHIELD_UP, "lean": 2, "twist": -6, "head": (0, 0, 4),  # pike upright on the march
                         "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.12, 0.45),
                         "elbow_L": (0.2, -0.02, 0.5), "wrist_L": (0.19, -0.06, 0.38),
                         "spear_dir": (0, -0.05, 1), "spear_grip": 0.2,
                         "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}

FACTION = {
    "id": "tudor_england", "level": 48, "age": 5, "name": "Tudor England",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_tud_green", "torso_detail": "tunic", "sleeve": "b32_white", "kilt": "b32_tud_green",
              "hem": "b32_white", "skirt_bottom": 0.31, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_white", "shin": "b32_tud_green", "boots": "leather_dark", "closed_helmets": CLOSED,
              "surcoat_emblem": "b32_rose", "surcoat_emblem_color": "b32_tud_red", "surcoat_emblem_size": 0.6,
              "spear_tip": "iron", "blade": "b32_steel", "hilt": "iron_dark", "flag": "b32_tud_green",
              "plate_legs": False},
    "units": {
        "billmen": {
            "name": "Billmen", "role": "Spear infantry", "pose": "b32_pole", "helmet": "b32_kettle",
            "helmet_color": "b32_steel", "torso": "b32_quilt", "surcoat": "b32_tud_green",
            "pole_head": "bill", "pole_len": 1.5, "pole_below": 0.25, "gear": ["b32_pole", "b32_surcoat"]},
        "tudor_pikemen": {
            "name": "Tudor Pikemen", "role": "Spear infantry", "pose": "b32_pike", "helmet": "b32_morion",
            "torso": "b32_white", "sleeve": "b32_tud_green", "kilt": "b32_white", "hem": "b32_tud_green",
            "beard": None, "spear_len": 2.4, "spear_grip": 0.2, "gear": ["sarissa", "b32_plate"]},
        "longbowmen": {
            "name": "Longbowmen", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_cap",
            "helmet_color": "b32_tud_green", "torso": "b32_white", "sleeve": "b32_tud_green",
            "kilt": "b32_white", "hem": "b32_tud_green", "bow": "wood", "bow_size": 0.45, "arrow_tip": "iron",
            "fletch": "b32_white", "gear": ["bow", "quiver"]},
        "armoury_sergeant": {
            "name": "Armoury Sergeant", "role": "Command support", "pose": "command", "helmet": "b32_morion",
            "plume": "b32_tud_red", "torso": "b32_tud_green", "kilt": "b32_tud_green", "sash": "b32_tud_red",
            "spear_head_style": "broad", "spear_head": 0.2, "spear_len": 1.5, "attack": "command",
            "gear": ["spear", "b32_plate"]},
        "demi_lancers": {
            "name": "Demi-Lancers", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_close_helm", "plume": "b32_white", "torso": "b32_steel", "sleeve": "b32_steel",
            "forearm": "b32_steel", "pauldrons": "b32_steel", "kilt": "b32_tud_green", "hem": "b32_white",
            "boots": "leather_dark", "beard": None, "spear_len": 1.9, "pennon": "b32_tud_green",
            "pennon2": "b32_white", "gear": ["b32_lance", "b32_plate"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "blaze": "horse_white"},
            "tack": {"saddle": None, "cloth": "b32_tud_green", "cloth_trim": "b32_white"}},
        "tudor_bombardier": {
            "name": "Tudor Bombardier", "role": "Artillery", "type": "b32_cannon", "barrel_color": "bronze",
            "carriage_color": "wood", "carriage_paint": "b32_tud_red", "barrel_emblem": "b32_rose",
            "barrel_emblem_color": "b32_tud_red",
            "crew": [{"pose": "spear_ready", "gear": ["b32_linstock"], "attack": "thrust_low", "helmet": "b32_cap",
                      "helmet_color": "b32_black", "torso": "leather", "kilt": "leather", "sleeve": "b32_white",
                      "at": (0.42, 0.28), "face": -30}]},
        "henry_viii": {
            "name": "Henry VIII", "role": "Featured boss", "boss": True, "scale": 1.52, "pose": "command",
            "helmet": "b32_tudor_bonnet", "helmet_color": "b32_black", "plume": "b32_white", "jewel": "b32_tud_red",
            "hair": "hair_red", "beard": "hair_red", "beard_style": "full", "torso": "b32_tud_red",
            "torso_trim": "gold", "sleeve": "gold", "forearm": "b32_tud_red", "armbands": "b32_tud_red",
            "kilt": "b32_tud_red", "hem": "gold", "skirt_bottom": 0.3, "thigh": "b32_white", "shin": "b32_white",
            "boots": "b32_black", "collar": "gold", "cape": "b32_black", "clasp": "gold", "belt": "gold",
            "buckle": "b32_tud_red", "hilt": "gold", "blade_shape": "straight", "blade_len": 0.4,
            "attack": "command", "gear": ["sword"],
            "boss_banner": "b32_tud_green", "boss_banner2": "b32_white", "boss_banner_style": "square",
            "boss_emblem": "disc", "boss_emblem_color": "b32_tud_red", "boss_trim": "gold",
            "glow": "glow_crimson", "glow2": "glow_gold", "boss_ring": "studded", "boss_base": "b32_tud_green_dark"},
    },
}
