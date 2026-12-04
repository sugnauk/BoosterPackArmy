"""L107 Giants of the Peaks (the Age of Myth, stage 38; a mountain pass): frost-grey giants in furs and iron. Mountain
trolls, mountain folk riding great horned goats, boulder slingers, rune chanters, hill giants with tree-trunk clubs
and a frost giant chieftain. Boss: Hrungnir, the Jotun King, crowned in iron with a great white beard."""
PALETTE_EXTRA = {"myth_gp_frost": "#a9bccb", "myth_gp_frost_dark": "#5e6f7c", "myth_gp_fur": "#d9d4c8"}
SHADE_EXTRA = {"myth_gp_frost": "myth_gp_frost_dark", "myth_gp_frost_dark": "black", "myth_gp_fur": "fur"}
FR, FRD, FW = "myth_gp_frost", "myth_gp_frost_dark", "myth_gp_fur"

GIANT = {"skin": FR, "torso": "fur", "torso_detail": "fur", "kilt": "fur_dark", "pelt": FW, "hair": "white",
         "beard": "white", "beard_style": "full", "feet": "fur_dark", "boots": "fur_dark"}

FACTION = {
    "id": "giants_of_the_peaks", "level": 107, "age": 4, "name": "Giants of the Peaks",
    "style": {"skin": "skin", "hair": "hair_red", "beard": "hair_red", "torso": "fur", "torso_detail": "fur",
              "kilt": "fur_dark", "feet": "fur_dark", "belt": "leather_dark", "helmet_color": "iron",
              "spear_tip": "iron", "flag": FRD},
    "units": {
        "mountain_trolls": {
            **GIANT, "name": "Mountain Trolls", "role": "Melee infantry", "pose": "club_raise", "scale": 1.4,
            "skin": "myth_stone", "hair": "hair_grey", "beard": None, "helmet": None, "gear": ["club"]},
        "goat_riders": {
            "name": "Goat Riders", "role": "Light cavalry", "type": "myth_cavalry", "pose": "ride_javelin",
            "helmet": "conical", "gear": ["javelin", "shield"], "horse": {"kind": "myth_goat"}},
        "boulder_slingers": {
            **GIANT, "name": "Boulder Slingers", "role": "Artillery", "pose": "sling", "attack": "sling",
            "scale": 1.35, "helmet": None, "gear": ["sling"]},
        "rune_chanters": {
            "name": "Rune Chanters", "role": "Signal support", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": FRD, "hair": "hair_grey", "beard": "hair_grey", "long_robe": FRD, "staff_top": "orb",
            "orb": "glow_cyan", "gear": ["staff"]},
        "hill_giants": {
            **GIANT, "name": "Hill Giants", "role": "Shock infantry", "pose": "club_raise", "scale": 1.75,
            "skin": "skin_tan", "hair": "hair_brown", "beard": "hair_brown", "helmet": None, "club_r": 0.08,
            "gear": ["club"]},
        "frost_giant_chieftain": {
            **GIANT, "name": "Frost Giant Chieftain", "role": "Elite infantry", "pose": "club_raise", "attack": "chop",
            "scale": 1.8,
            "helmet": "b15_spangen", "helmet_color": "iron", "pauldrons": "iron", "gear": ["axe"],
            "axe_size": 1.4},
        "hrungnir_the_jotun_king": {
            **GIANT, "name": "Hrungnir, the Jotun King", "role": "Featured boss", "boss": True, "pose": "club_raise",
            "scale": 2.0, "helmet": "crown", "helmet_color": "iron", "jewel": "glow_cyan", "cape": FW,
            "club_color": "myth_stone", "club_r": 0.1, "gear": ["club", "necklace"], "necklace": "bone",
            "glow": "glow_cyan", "glow2": "glow_white", "boss_banner": FRD, "boss_banner2": FW, "boss_ring": "runes",
            "boss_base": FRD},
    },
}
