"""L13 Greek City-State Coalition: the allied poleis against Macedon. Aegean blue and
chalk white over bronze: Attic-helmeted hoplites in white linothorax behind blue aspides
(the Theban club and Sicyon's sigma), a pilos-capped citizen militia, Rhodian slingers in
petasos hats, an aulos piper setting the step, Thessalian-style heavy horse in Boeotian
helmets, and Thracian peltasts with crescent shields and javelins. No boss."""
import kit

PALETTE_EXTRA = {
    "greek_blue": "#2e62a8", "greek_blue_dark": "#1b3c6a",
    "greek_sky": "#7fb2e0",
    "greek_ochre": "#c88a3c",
    "thracian_red": "#a8442f", "thracian_red_dark": "#6c2a1c",
}
SHADE_EXTRA = {"greek_blue": "greek_blue_dark", "greek_blue_dark": "black", "greek_sky": "greek_blue",
               "greek_ochre": "bronze_dark", "thracian_red": "thracian_red_dark", "thracian_red_dark": "black"}

# militia: spear held upright at the side, shield resting forward
kit.POSES["greek_militia"] = {
    **kit.SHIELD_UP, "lean": 2, "twist": -6, "head": (0, 0, 4),
    "elbow_R": (-0.22, -0.01, 0.5), "wrist_R": (-0.22, -0.1, 0.43),
    "spear_dir": (0, -0.08, 1), "spear_grip": 0.38,
    "knee_R": (-0.1, 0.01, 0.22), "ankle_R": (-0.11, 0.03, 0.055),
}

FACTION = {
    "id": "greek_city_state_coalition", "level": 13, "age": 2, "name": "Greek City-State Coalition",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "linen_white", "torso_hi": "linen_white", "torso_detail": "tunic", "kilt": "greek_blue",
              "hem": "greek_blue_dark", "feet": "leather", "belt": "leather_dark",
              "crest": "greek_blue", "crest2": "linen_white", "shield_field": "greek_blue", "shield_rim": "bronze",
              "emblem_color": "linen_white", "flag": "greek_blue"},
    "units": {
        "hoplites": {
            "name": "Hoplites", "role": "Spear infantry", "pose": "phalanx", "helmet": "attic",
            "pteruges": "linen_white", "greaves": "bronze", "lino_trim": "greek_blue",
            "emblem": "theban_club", "crest_size": 0.14,
            "gear": ["spear", "shield", "linothorax"]},
        "spear_militia": {
            "name": "Spear Militia", "role": "Spear infantry", "pose": "greek_militia", "helmet": "pilos",
            "helmet_color": "bronze", "crest": None, "torso": "greek_ochre", "torso_hi": "greek_ochre",
            "kilt": "greek_ochre", "hem": "bronze_dark", "sleeve": None, "shield_field": "linen_white",
            "shield_rim": "greek_blue", "emblem": "sigma", "emblem_color": "greek_blue", "shield_r": 0.16,
            "spear_len": 1.1, "gear": ["spear", "shield"]},
        "slingers": {
            "name": "Slingers", "role": "Ranged infantry", "pose": "sling", "helmet": "petasos",
            "helmet_color": "linen", "helmet_trim": "greek_blue", "beard": None,
            "torso": "greek_sky", "torso_hi": "greek_sky", "kilt": "greek_sky", "hem": "greek_blue",
            "strap": "leather", "gear": ["sling"]},
        "flute_caller": {
            "name": "Flute Caller", "role": "Signal support", "pose": "aulos", "helmet": "wreath",
            "hair_under": True, "torso": "greek_blue", "torso_hi": "greek_blue", "kilt": "greek_blue",
            "long_robe": "linen_white", "hem": "greek_blue", "sash": "bronze_light",
            "gear": ["aulos"], "attack": "aulos"},
        "heavy_cavalry": {
            "name": "Heavy Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_spear",
            "helmet": "boeotian", "crest": None, "torso": "bronze", "torso_hi": "bronze_light",
            "torso_trim": "bronze_dark", "torso_detail": "muscle", "kilt": "greek_blue", "pteruges": "linen_white",
            "cape": "greek_blue", "boots": "leather", "spear_len": 1.35, "spear_tip": "iron",
            "gear": ["spear"], "busy_L": True,
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark", "socks": "horse_white"},
            "tack": {"saddle": None, "cloth": "greek_blue", "cloth_trim": "linen_white"}},
        "greek_peltast": {
            "name": "Greek Peltast", "role": "Skirmisher", "pose": "throw", "helmet": "phrygian",
            "helmet_color": "bronze", "crest": None, "torso": "thracian_red", "torso_hi": "thracian_red",
            "kilt": "thracian_red", "hem": "linen_white", "cape": "linen_white", "boots": "leather_light",
            "beard_style": "full", "pelte_color": "leather_light", "pelte_rim": "thracian_red_dark",
            "shield_normal": (0.4, -1, 0.0), "gear": ["javelin", "pelte"]},
    },
}
