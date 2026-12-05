"""L18 Carthaginian Army: Hannibal's host in an Italian valley. Carthage green and Tyrian
purple over white linen: Libyan spearmen in linothorax with Tanit-blazoned round shields,
bareback Numidian javelin riders (no saddle, no bridle), drummers, a small African forest
elephant with a purple cloth, its mahout armed with javelins, and the veterans who took
Roman mail and helmets after Cannae. Boss: Hannibal Barca on a black charger, purple
cloak, crested Attic helmet and the eye patch from the Arno marshes; Tanit crescent
standard, green glow."""
import kit

PALETTE_EXTRA = {
    "b15_carth_green": "#59c67b", "b15_carth_green_dark": "#235934", "b15_carth_green_light": "#b9f7cc",
    "b15_carth_purple": "#6a2350", "b15_carth_purple_dark": "#3d1230",
}
SHADE_EXTRA = {"b15_carth_green": "b15_carth_green_dark", "b15_carth_green_dark": "black",
               "b15_carth_green_light": "b15_carth_green", "b15_carth_purple": "b15_carth_purple_dark",
               "b15_carth_purple_dark": "black"}


@kit.gear("b15_eyepatch", hands="")
def g_eyepatch(k, J, u):
    k.box((-0.045, -0.118, 0.842), (0.06, 0.02, 0.055), "black", "head")
    k.box((0, -0.03, 0.875), (0.25, 0.2, 0.012), "black", "head", rot=(0, -20, 0))


FACTION = {
    "id": "carthaginian_army", "level": 18, "age": 2, "name": "Carthaginian Army",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "linen_white", "torso_detail": "tunic", "kilt": "b15_carth_green", "hem": "b15_carth_purple",
              "feet": "leather", "belt": "leather_dark", "crest": "b15_carth_purple", "crest2": "linen_white",
              "lino_trim": "b15_carth_green", "shield_field": "b15_carth_green", "shield_rim": "bronze",
              "emblem": "b15_tanit", "emblem_color": "linen_white", "flag": "b15_carth_purple",
              "spear_tip": "iron", "blade": "iron"},
    "units": {
        "carthaginian_brawlers": {
            "name": "Carthaginian Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "skin_tan",
            "torso_detail": "muscle", "kilt": "b15_carth_purple", "hem": "b15_carth_green", "skirt_bottom": 0.33,
            "armbands": "gold", "gear": ["wraps", "b15_torc"], "torc": "bronze_light"},
        "carthaginian_spearmen": {
            "name": "Carthaginian Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "attic",
            "crest_size": 0.12, "pteruges": "linen_white", "greaves": "bronze", "gear": ["spear", "shield",
                                                                                          "linothorax"]},
        "numidian_cavalry": {
            "name": "Numidian Cavalry", "role": "Light cavalry", "type": "cavalry", "pose": "ride_javelin",
            "torso": "linen", "kilt": "linen", "hem": "b15_carth_green", "beard": None, "hair_style": "wild",
            "skin": "skin_deep", "skin_shade": "eye", "gear": ["javelin"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "body": (0.23, 0.6, 0.27)},
            "tack": {"saddle": None, "bridle": False, "cloth": None}},
        "carthaginian_war_drummers": {
            "name": "Carthaginian War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_turban",
            "helmet_color": "b15_carth_purple", "turban_knot": "b15_carth_green", "torso": "b15_carth_green",
            "kilt": "linen_white", "hem": "b15_carth_purple", "strap": "leather", "drum_body": "b15_carth_purple",
            "gear": ["drum"]},
        "war_elephants": {
            "name": "War Elephants", "role": "War beast", "type": "elephant", "scale": 0.86,
            "beast": {"coat": "elephant_grey", "trunk_len": 0.58},
            "tack": {"cloth": "b15_carth_purple", "cloth_trim": "gold", "collar": "b15_carth_green",
                     "plume": "b15_carth_green_light"},
            "crew": [{"pose": "ride_javelin", "torso": "b15_carth_green", "kilt": "b15_carth_green",
                      "helmet": "attic", "crest": None, "gear": ["javelin"], "spare_javelins": None}]},
        "carthaginian_veteran": {
            "name": "Carthaginian Veteran", "role": "Elite infantry", "pose": "sword_strike", "scale": 1.12,
            "helmet": "b15_montefortino", "helmet_color": "bronze", "crest_transverse": False, "crest_size": 0.12,
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "bronze",
            "kilt": "b15_carth_purple", "hem": "gold", "sleeve": "linen_white", "pteruges": "linen_white",
            "greaves": "bronze", "cape": "b15_carth_purple", "clasp": "gold", "shield_shape": "oval",
            "shield_r": 0.15, "add_boss": True, "boss_color": "bronze_light", "emblem_color": "gold",
            "blade_shape": "straight", "gear": ["sword", "shield"]},
        "hannibal_barca": {
            "name": "Hannibal Barca", "role": "Featured boss", "boss": True, "type": "cavalry", "pose": "ride_sword",
            "helmet": "attic", "helmet_color": "gold", "helmet_trim": "bronze", "crest": "b15_carth_purple",
            "crest2": "gold", "crest_size": 0.14, "linothorax": "gold", "lino_trim": "b15_carth_purple",
            "gorgon": "b15_carth_green", "torso": "gold", "pteruges": "linen_white", "kilt": "b15_carth_purple",
            "hem": "gold", "cape": "b15_carth_purple", "clasp": "gold", "boots": "leather_dark", "bracers": "gold",
            "sword_style": "kopis", "blade_shape": "straight", "blade": "iron", "busy_L": True,
            "gear": ["sword", "linothorax", "b15_eyepatch"],
            "horse": {"coat": "horse_black", "mane": "horse_black", "socks": "horse_white"},
            "tack": {"saddle": None, "cloth": "b15_carth_purple", "cloth_trim": "gold", "plume": "b15_carth_green",
                     "bit": "gold"},
            "boss_banner": "b15_carth_purple", "boss_banner2": "b15_carth_green", "boss_banner_style": "square",
            "boss_emblem": "crescent", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_green", "glow2": "glow_olive", "boss_ring": "studded", "boss_base": "b15_carth_green_dark"},
    },
}
