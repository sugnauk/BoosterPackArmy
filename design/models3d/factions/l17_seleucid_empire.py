"""L17 Seleucid Empire: Antiochus' Hellenistic host on the steppe highway. Seleucid green
and white linen with silver: the Silver Shield phalanx with sarissas and anchor-blazoned
shields, thureophoroi skirmishers with oval shields and javelins, drummers, cataphracts in
iron scale on scale-barded horses with masked helmets and long lances, and Iranian levy
archers in hoods and trousers. No boss."""
import math
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_sel_green": "#59c68e", "b15_sel_green_dark": "#23593d", "b15_sel_green_light": "#b9f7d7",
    "b15_sel_silver": "#d3d8dc",
}
SHADE_EXTRA = {"b15_sel_green": "b15_sel_green_dark", "b15_sel_green_dark": "black",
               "b15_sel_green_light": "b15_sel_green", "b15_sel_silver": "b15_steel"}


@kit.emblem("b15_anchor")  # the Seleucid anchor
def e_anchor(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.strip(F, U, V, N, (0, -0.1 * s), (0, 0.1 * s), 0.024 * s, 0.01, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (-0.06 * s, 0.06 * s), (0.06 * s, 0.06 * s), 0.022 * s, 0.01, ec, bone, lift=0.004)
    for sx in (-1, 1):
        k.strip(F, U, V, N, (0, -0.1 * s), (sx * 0.08 * s, -0.05 * s), 0.022 * s, 0.01, ec, bone, lift=0.004)
        k.strip(F, U, V, N, (sx * 0.08 * s, -0.05 * s), (sx * 0.09 * s, -0.01 * s), 0.02 * s, 0.01, ec, bone,
                lift=0.004)
    k.cyl(F + V * 0.12 * s, F + V * 0.12 * s + N * 0.012, 0.025 * s, 0.025 * s, 8, ec, bone)


FACTION = {
    "id": "seleucid_empire", "level": 17, "age": 2, "name": "Seleucid Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "linen_white", "torso_detail": "tunic", "kilt": "b15_sel_green", "hem": "b15_sel_green_dark",
              "feet": "leather", "belt": "leather_dark", "crest": "b15_sel_green", "crest2": "linen_white",
              "lino_trim": "b15_sel_green", "shield_field": "b15_sel_green", "shield_rim": "b15_sel_silver",
              "emblem": "b15_anchor", "emblem_color": "b15_sel_silver", "flag": "b15_sel_green",
              "spear_tip": "iron", "blade": "iron"},
    "units": {
        "seleucid_brawlers": {
            "name": "Seleucid Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "skin",
            "torso_detail": "muscle", "kilt": "b15_sel_green", "skirt_bottom": 0.33, "belt": "b15_sel_green_dark",
            "armbands": "b15_sel_silver", "gear": ["wraps"]},
        "phalangites": {
            "name": "Phalangites", "role": "Spear infantry", "pose": "b15_sarissa", "helmet": "phrygian",
            "helmet_color": "b15_sel_silver", "helmet_trim": "b15_sel_green_dark", "crest_size": 0.11,
            "linothorax": "linen_white", "pteruges": "linen_white", "greaves": "b15_sel_silver", "shield_r": 0.14,
            "spear_len": 2.2, "spear_grip": 0.2, "gear": ["sarissa", "shield", "linothorax"]},
        "seleucid_skirmishers": {
            "name": "Seleucid Skirmishers", "role": "Skirmisher", "pose": "throw", "helmet": "boeotian",
            "helmet_color": "bronze", "crest": None, "torso": "b15_sel_green", "kilt": "b15_sel_green",
            "hem": "linen_white", "boots": "leather_light", "shield_shape": "oval", "shield_r": 0.12,
            "shield_field": "linen_white", "shield_rim": "b15_sel_green_dark", "emblem": None, "add_boss": True,
            "boss_color": "iron", "busy_L": True, "spare_javelins": None, "shield_normal": (0.6, -1, 0.1),
            "gear": ["javelin", "shield"]},
        "seleucid_war_drummers": {
            "name": "Seleucid War Drummers", "role": "Signal support", "pose": "drum", "helmet": "attic",
            "helmet_color": "bronze", "crest": "b15_sel_green_light", "torso": "b15_sel_green",
            "kilt": "linen_white", "hem": "b15_sel_green", "strap": "leather", "drum_body": "b15_sel_green",
            "gear": ["drum"]},
        "cataphracts": {
            "name": "Cataphracts", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b15_masked", "helmet_color": "iron", "helmet_trim": "bronze", "plume": "b15_sel_green_light",
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "bronze",
            "kilt": "iron", "hem": "iron_dark", "sleeve": "iron", "forearm": "iron_dark", "thigh": "iron_dark",
            "shin": "iron", "boots": "iron_dark", "cape": "b15_sel_green", "clasp": "bronze",
            "spear_len": 2.0, "spear_grip": 0.32, "vamplate": False, "shaft": "wood_dark", "spear_tip": "iron",
            "attack": "couch", "busy_L": True, "gear": ["b15_lance"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "build": b15.armoured_horse, "horse_armour": "iron", "horse_armour2": "iron_dark",
            "tack": {"saddle": None, "cloth": "b15_sel_green", "cloth_trim": "b15_sel_silver", 
                     "plume": "b15_sel_green_light"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "hood",
            "helmet_color": "b15_sel_green_light", "torso": "tunic_brown", "kilt": "tunic_brown",
            "sleeve": "tunic_brown", "thigh": "b15_sel_green_dark", "shin": "b15_sel_green_dark", "boots": "leather",
            "beard": "hair_black", "hair": "hair_black", "bow_recurve": 0.05, "quiver_color": "leather",
            "gear": ["bow", "quiver"]},
    },
}
