"""L22 Numidian Kingdom: Massinissa's horsemen on the North African plain. Desert sand and
madder crimson, ochre hide shields, braided hair: tribal spearmen, bareback javelin riders
on small horses with no bridle (steered by a neck rope and the knees), headscarved desert
slingers, a horn caller with a great curved horn, the royal horse guard in bronze helmets
and mail on saddled greys, and light horse archers. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_numid_sand": "#d8b97f", "b15_numid_sand_dark": "#a3854f",
    "b15_numid_red": "#a8322a", "b15_numid_red_dark": "#64180f",
    "b15_numid_ochre": "#c27a35",
}
SHADE_EXTRA = {"b15_numid_sand": "b15_numid_sand_dark", "b15_numid_sand_dark": "leather",
               "b15_numid_red": "b15_numid_red_dark", "b15_numid_red_dark": "black", "b15_numid_ochre": "leather_light"}


@kit.gear("b15_neck_rope", hands="")
def g_neck_rope(k, J, u):
    """Numidian riders: braided hair beads and a white cloak pin (no armour)."""
    for sx in (-1, 1):
        k.ico((sx * 0.1, 0.06, 0.82), 0.02, u.get("beads", "b15_numid_red"), "head")


BARE = {"saddle": None, "bridle": False, "collar": "b15_numid_sand_dark"}

FACTION = {
    "id": "numidian_kingdom", "level": 22, "age": 2, "name": "Numidian Kingdom",
    "style": {"skin": "skin_deep", "skin_shade": "eye", "hair": "hair_black", "hair_style": "wild",
              "beard": "hair_black", "beard_style": "full", "torso": "b15_numid_sand", "torso_detail": "tunic",
              "kilt": "b15_numid_sand", "hem": "b15_numid_red", "feet": "leather", "belt": "b15_numid_red",
              "buckle": "bronze_light", "shield_field": "b15_numid_ochre", "shield_rim": "leather_dark",
              "hide_spots": "leather", "emblem": None, "shield_r": 0.13, "spear_tip": "iron", "blade": "iron",
              "flag": "b15_numid_red"},
    "units": {
        "tribal_spearmen": {
            "name": "Tribal Spearmen", "role": "Spear infantry", "pose": "spear_ready", "spear_len": 1.3,
            "cape": "linen_white", "clasp": "bronze", "emblem": "boss", "emblem_color": "bronze",
            "gear": ["spear", "shield", "b15_neck_rope"]},
        "javelin_cavalry": {
            "name": "Javelin Cavalry", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_javelin",
            "torso": "linen_white", "kilt": "linen_white", "hem": "b15_numid_red", "beard": None,
            "gear": ["javelin", "b15_neck_rope"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "body": (0.22, 0.58, 0.27)}, "tack": BARE},
        "desert_slingers": {
            "name": "Desert Slingers", "role": "Ranged infantry", "pose": "sling", "helmet": "b15_headscarf",
            "helmet_color": "b15_numid_sand", "torso": "b15_numid_ochre", "kilt": "b15_numid_ochre",
            "hem": "b15_numid_sand_dark", "beard": None, "strap": "leather", "gear": ["sling"]},
        "horn_caller": {
            "name": "Horn Caller", "role": "Signal support", "pose": "horn", "torso": "b15_numid_red",
            "kilt": "b15_numid_red", "long_robe": "b15_numid_sand", "hem": "b15_numid_red_dark",
            "helmet": "b15_turban", "helmet_color": "linen_white", "turban_knot": "b15_numid_red",
            "horn_color": "ivory", "horn_band": "b15_numid_red", "gear": ["horn"]},
        "royal_horse_guard": {
            "name": "Royal Horse Guard", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "attic", "helmet_color": "bronze", "crest": "b15_numid_red", "crest2": "linen_white",
            "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale", "torso_trim": "bronze",
            "kilt": "b15_numid_red", "cape": "linen_white", "clasp": "gold", "boots": "leather",
            "spear_len": 1.45, "busy_L": True, "emblem": "sun", "emblem_color": "bronze_light",
            "shield_field": "b15_numid_red", "shield_rim": "bronze", "hide_spots": None,
            "gear": ["spear", "shield"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark", "socks": "horse_white"},
            "tack": {"saddle": None, "cloth": "b15_numid_red", "cloth_trim": "gold", "plume": "linen_white"}},
        "light_horse_archer": {
            "name": "Light Horse Archer", "role": "Ranged cavalry", "type": "cavalry", "pose": "ride_bow",
            "helmet": "b15_headscarf", "helmet_color": "b15_numid_red", "torso": "b15_numid_sand",
            "beard": None, "skin": "skin_tan", "skin_shade": "skin_dark", "bow_recurve": 0.04,
            "quiver_color": "b15_numid_ochre", "gear": ["bow", "quiver"],
            "horse": {"coat": "horse_black", "mane": "horse_black", "blaze": "horse_white",
                      "body": (0.22, 0.58, 0.27)}, "tack": BARE},
    },
}
