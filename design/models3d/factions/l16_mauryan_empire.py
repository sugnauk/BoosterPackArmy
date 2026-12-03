"""L16 Mauryan Empire: Chandragupta's host on the river floodplain. Terracotta red and
saffron over white cotton dhotis, wrapped turbans with front knots, gold armlets.
Topknotted malla wrestlers, spearmen behind tall hide shields, archers with the great
bamboo longbow, drummers, armoured war elephants with a red howdah, iron-bladed tusks and
an archer and spearman aboard, and turbaned levy spearmen. No boss."""
import kit

PALETTE_EXTRA = {
    "b15_maur": "#c66e59", "b15_maur_dark": "#592d23", "b15_maur_light": "#f7c5b9",
    "b15_maur_saffron": "#e0952e", "b15_maur_cotton": "#efe8d8",
    "b15_maur_bamboo": "#c9a55a",
}
SHADE_EXTRA = {"b15_maur": "b15_maur_dark", "b15_maur_dark": "black", "b15_maur_light": "b15_maur",
               "b15_maur_saffron": "b15_maur", "b15_maur_cotton": "linen", "b15_maur_bamboo": "wood"}

FACTION = {
    "id": "mauryan_empire", "level": 16, "age": 2, "name": "Mauryan Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "skin_tan", "torso_detail": "muscle", "kilt": "b15_maur_cotton", "hem": "b15_maur",
              "skirt_bottom": 0.25, "feet": "skin_tan", "belt": "b15_maur", "buckle": "gold",
              "helmet": "b15_turban", "helmet_color": "b15_maur_cotton", "turban_knot": "b15_maur",
              "armbands": "gold", "spear_tip": "iron", "shaft": "b15_maur_bamboo", "flag": "b15_maur",
              "shield_field": "b15_maur", "shield_rim": "b15_maur_dark", "emblem": None},
    "units": {
        "mauryan_brawlers": {
            "name": "Mauryan Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "hair_style": "topknot", "kilt": "b15_maur", "hem": "b15_maur_dark", "skirt_bottom": 0.32,
            "belt": "b15_maur_saffron", "necklace": "gold", "gear": ["wraps", "necklace"]},
        "mauryan_spearmen": {
            "name": "Mauryan Spearmen", "role": "Spear infantry", "pose": "spear_ready", "torso": "b15_maur",
            "torso_detail": "tunic", "sash": "b15_maur_saffron", "sleeve": None, "spear_len": 1.45,
            "shield_shape": "tall", "shield_r": 0.2, "hide_spots": None, "shield_field": "b15_maur", "emblem": "sun", "emblem_color": "gold",
            "shield_rim": "b15_maur_dark", "helmet_color": "b15_maur_saffron", "jewel": "red",
            "gear": ["spear", "shield"]},
        "mauryan_archers": {
            "name": "Mauryan Archers", "role": "Ranged infantry", "pose": "bow", "bow_size": 0.5,
            "bow": "b15_maur_bamboo", "bow_tips": "b15_maur", "quiver_color": "b15_maur", "fletch": "b15_maur_saffron",
            "strap": "b15_maur_dark", "helmet_color": "b15_maur_cotton", "kilt": "b15_maur_saffron",
            "hem": "b15_maur", "gear": ["bow", "quiver"]},
        "mauryan_war_drummers": {
            "name": "Mauryan War Drummers", "role": "Signal support", "pose": "drum", "torso": "b15_maur_saffron",
            "torso_detail": "tunic", "helmet_color": "b15_maur", "turban_knot": "b15_maur_saffron",
            "strap": "b15_maur_dark", "drum_body": "b15_maur", "drum_r": 0.12, "gear": ["drum"]},
        "armoured_war_elephants": {
            "name": "Armoured War Elephants", "role": "War beast", "type": "elephant",
            "beast": {"coat": "elephant_grey"},
            "tack": {"howdah": "b15_maur", "howdah_trim": "gold", "cloth": "b15_maur_saffron", "cloth_trim": "gold",
                     "barding": "b15_maur_dark", "tusk_blades": "iron", "plume": "b15_maur", "collar": "gold"},
            "crew": [{"pose": "ride", "helmet_color": "b15_maur_saffron", "gear": []},
                     {"pose": "bow", "bow_size": 0.42, "bow": "b15_maur_bamboo", "gear": ["bow", "quiver"],
                      "quiver_color": "b15_maur", "helmet_color": "b15_maur_cotton"},
                     {"pose": "spear_ready", "spear_len": 1.5, "torso": "b15_maur", "torso_detail": "tunic",
                      "gear": ["spear"], "helmet_color": "b15_maur"}]},
        "levy_spearman": {
            "name": "Levy Spearman", "role": "Spear infantry", "pose": "spear_ready", "beard": None,
            "helmet": "b15_headscarf", "helmet_color": "b15_maur_cotton", "kilt": "b15_maur_cotton",
            "hem": "b15_maur_light", "torso": "b15_maur_cotton", "torso_detail": "tunic", "armbands": None,
            "spear_len": 1.2, "busy_L": False, "gear": ["spear"]},
    },
}
