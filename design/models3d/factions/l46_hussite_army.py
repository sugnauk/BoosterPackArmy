"""L46 Hussite Army: Zizka's wagon-fort. Hussite teal and black with the red chalice:
peasant brawlers, flail infantry in kettle hats, handgunners with the pistala, a drummer,
the war wagon (plank walls with the chalice, a gun at the front port and a flailman aboard)
and levy archers. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_hus_teal": "#3f9a9a", "b32_hus_teal_dark": "#21585a",
    "b32_hus_grey": "#8a8274", "b32_hus_red": "#b8302a",
}
SHADE_EXTRA = {"b32_hus_teal": "b32_hus_teal_dark", "b32_hus_teal_dark": "black",
               "b32_hus_grey": "tunic_brown_dark", "b32_hus_red": "red_dark"}

FACTION = {
    "id": "hussite_army", "level": 46, "age": 4, "name": "Hussite Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_hus_teal", "torso_detail": "tunic", "sleeve": "b32_hus_teal", "kilt": "b32_hus_teal",
              "hem": "b32_black", "skirt_bottom": 0.28, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_hus_grey", "shin": "b32_hus_grey", "boots": "leather_dark", "closed_helmets": CLOSED,
              "shield_field": "b32_black", "emblem": "b32_chalice", "emblem_color": "b32_hus_red",
              "spear_tip": "iron", "blade": "iron", "flag": "b32_black"},
    "units": {
        "hussite_brawlers": {
            "name": "Hussite Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "torso": "b32_hus_grey", "sleeve": None, "kilt": "b32_hus_grey", "hem": "tunic_brown_dark",
            "thigh": "tunic_brown", "shin": "tunic_brown", "gear": ["wraps"]},
        "flail_infantry": {
            "name": "Flail Infantry", "role": "Melee infantry", "pose": "b32_pole", "helmet": "b32_kettle",
            "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_hus_teal", "pole_head": "flail",
            "pole_len": 1.25, "pole_below": 0.25, "gear": ["b32_pole", "b32_gambeson"]},
        "hussite_skirmishers": {
            "name": "Hussite Skirmishers", "role": "Skirmisher", "pose": "b32_xbow", "helmet": "cap",
            "helmet_color": "iron", "torso": "b32_black", "sleeve": "b32_hus_teal", "kilt": "b32_black",
            "hem": "b32_hus_red", "beard": None, "gear": ["b32_handgonne"]},
        "hussite_war_drummers": {
            "name": "Hussite War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b32_hood",
            "helmet_color": "b32_black", "torso": "b32_hus_teal", "kilt": "b32_hus_teal", "strap": "leather",
            "drum_body": "b32_hus_red", "drum_r": 0.11, "gear": ["drum"]},
        "war_wagons": {
            "name": "War Wagons", "role": "Armoured vehicle", "type": "b32_war_wagon", "wagon_paint": "b32_black",
            "wagon_emblem": "b32_chalice", "wagon_emblem_color": "b32_hus_red",
            "crew": [{"pose": "b32_pole", "gear": ["b32_pole"], "pole_head": "flail", "pole_len": 1.2,
                      "helmet": "b32_kettle", "torso": "b32_hus_teal"}]},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_hood",
            "helmet_color": "b32_hus_teal", "torso": "b32_hus_grey", "sleeve": "b32_hus_grey",
            "kilt": "b32_hus_grey", "bow": "wood", "arrow_tip": "iron", "gear": ["bow", "quiver"]},
    },
}
