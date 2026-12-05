"""L23 Ptolemaic Royal Guard: the Agema of the Alexandrian palace. Royal madder red,
chalk white and gold over bronze: shieldguards with great bronze-rimmed aspides bearing the
Ptolemaic eagle and kopis blades, the sarissa guard in white-crested Thracian helmets,
red-tunicked Cretan archers, a court standard bearer with the golden eagle, Royal
Companions on white horses, and a gilded royal chariot drawn by plumed white horses with
an archer aboard. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_ptg_red": "#a3303f", "b15_ptg_red_dark": "#5e1622", "b15_ptg_red_light": "#e7a0a8",
}
SHADE_EXTRA = {"b15_ptg_red": "b15_ptg_red_dark", "b15_ptg_red_dark": "black", "b15_ptg_red_light": "b15_ptg_red"}


@kit.emblem("b15_ptolemy_eagle")  # eagle standing on a thunderbolt
def e_ptolemy_eagle(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.prism([(-0.035 * s, -0.05 * s), (0.035 * s, -0.05 * s), (0.04 * s, 0.04 * s), (0.0, 0.07 * s),
             (-0.04 * s, 0.04 * s)], U, V, N, F + N * 0.004, 0.008, ec, bone)
    k.cyl(F + V * 0.09 * s, F + V * 0.09 * s + N * 0.01, 0.025 * s, 0.025 * s, 8, ec, bone)
    for sx in (-1, 1):
        k.strip(F, U, V, N, (sx * 0.035 * s, 0.03 * s), (sx * 0.1 * s, 0.1 * s), 0.04 * s, 0.008, ec, bone,
                lift=0.004)
        k.strip(F, U, V, N, (sx * 0.035 * s, 0.0), (sx * 0.11 * s, 0.03 * s), 0.03 * s, 0.008, ec, bone,
                lift=0.004)
    k.strip(F, U, V, N, (-0.1 * s, -0.08 * s), (0.1 * s, -0.08 * s), 0.025 * s, 0.008, ec, bone, lift=0.004)


FACTION = {
    "id": "ptolemaic_royal_guard", "level": 23, "age": 2, "name": "Ptolemaic Royal Guard",
    "style": {"skin": "skin_tan", "hair": "hair_brown", "beard": None, "torso": "linen_white",
              "torso_detail": "tunic", "kilt": "b15_ptg_red", "hem": "gold", "feet": "leather",
              "belt": "leather_dark", "buckle": "gold", "crest": "b15_ptg_red", "crest2": "linen_white",
              "lino_trim": "b15_ptg_red", "shield_field": "b15_ptg_red", "shield_rim": "bronze_light",
              "emblem": "b15_ptolemy_eagle", "emblem_color": "gold", "flag": "b15_ptg_red", "spear_tip": "iron",
              "blade": "iron"},
    "units": {
        "palace_shieldguard": {
            "name": "Palace Shieldguard", "role": "Shield infantry", "pose": "sword_ready", "helmet": "attic",
            "helmet_color": "bronze_light", "helmet_trim": "gold", "crest_size": 0.13, "linothorax": "linen_white",
            "gorgon": "gold", "pteruges": "linen_white", "greaves": "bronze_light", "cape": "b15_ptg_red",
            "clasp": "gold", "shield_r": 0.21, "blade_shape": "straight", "busy_L": True,
            "gear": ["sword", "shield", "linothorax"]},
        "sarissa_guard": {
            "name": "Sarissa Guard", "role": "Spear infantry", "pose": "b15_sarissa", "helmet": "phrygian",
            "helmet_color": "bronze", "crest": "plume_white", "crest_size": 0.11, "pteruges": "linen_white",
            "greaves": "bronze", "shield_r": 0.14, "spear_len": 2.2, "spear_grip": 0.2, "pennon": "b15_ptg_red",
            "gear": ["sarissa", "shield", "linothorax"]},
        "cretan_archer": {
            "name": "Cretan Archer", "role": "Ranged infantry", "pose": "bow", "torso": "b15_ptg_red",
            "kilt": "b15_ptg_red", "hem": "linen_white", "hair": "hair_black", "beard": "hair_black",
            "beard_style": "full", "boots": "leather_light", "bow_recurve": 0.06, "bow": "wood_dark",
            "bow_tips": "bronze", "quiver_color": "leather", "gear": ["bow", "quiver"]},
        "court_standard_bearer": {
            "name": "Court Standard Bearer", "role": "Signal support", "pose": "banner", "helmet": "boeotian",
            "helmet_color": "gold", "crest": None, "linothorax": "linen_white", "torso": "linen_white",
            "pteruges": "b15_ptg_red", "cape": "b15_ptg_red", "clasp": "gold", "wreath": "gold",
            "gear": ["b15_aquila", "linothorax"]},
        "royal_companion": {
            "name": "Royal Companion", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "boeotian", "helmet_color": "bronze_light", "helmet_trim": "gold", "linothorax": "linen_white",
            "torso": "linen_white", "pteruges": "linen_white", "cape": "b15_ptg_red", "clasp": "gold",
            "boots": "leather", "spear_len": 1.75, "attack": "couch", "busy_L": True,
            "gear": ["spear", "linothorax"],
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"saddle": None, "cloth": "b15_ptg_red", "cloth_trim": "gold", "plume": "linen_white",
                     "bit": "gold"}},
        "royal_chariot": {
            "name": "Royal Chariot", "role": "Chariot", "type": "chariot", "chariot_color": "gold",
            "chariot_trim": "b15_ptg_red", "chariot_emblem": "b15_ptg_red", "spokes": 8, "plume": "b15_ptg_red",
            "horse": {"coat": "horse_white", "mane": "horse_grey"}, "horse_cloth": "b15_ptg_red",
            "horse_cloth_trim": "gold",
            "crew": [{"pose": "drive", "helmet": "attic", "crest": None, "at": (-0.13, 0.2)},
                     {"pose": "bow", "helmet": "attic", "helmet_color": "gold", "crest": "plume_white",
                      "at": (0.13, 0.24), "gear": ["bow", "quiver"], "bow_recurve": 0.05}]},
    },
}
