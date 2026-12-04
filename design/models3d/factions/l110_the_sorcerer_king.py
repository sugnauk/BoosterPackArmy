"""L110 The Sorcerer King (the Age of Myth's climax, stage 41; an obsidian citadel): obsidian black and violet.
Obsidian guards in closed helms behind tower shields, spell-pikes with glowing heads, hex archers, warlocks, a winged
chimera and shadow knights on black horses. Boss: the Sorcerer King Malakar, in a black crown with a sceptre."""
PALETTE_EXTRA = {"myth_sk_obsidian": "#2a2733", "myth_sk_obsidian_hi": "#4a4558", "myth_sk_violet": "#8a4fc4",
                 "myth_sk_skin": "#b3a9be"}
SHADE_EXTRA = {"myth_sk_obsidian": "black", "myth_sk_obsidian_hi": "myth_sk_obsidian", "myth_sk_violet": "purple",
               "myth_sk_skin": "skin_dark"}
OB, OH, VI = "myth_sk_obsidian", "myth_sk_obsidian_hi", "myth_sk_violet"

FACTION = {
    "id": "the_sorcerer_king", "level": 110, "age": 4, "name": "The Sorcerer King",
    "style": {"skin": "myth_sk_skin", "hair": "hair_black", "torso": OB, "torso_hi": OH, "torso_detail": "scale",
              "kilt": OB, "hem": VI, "feet": "black", "boots": "black", "belt": VI, "helmet_color": OH, "blade": OH,
              "spear_tip": "glow_violet", "shield_field": OB, "shield_rim": VI, "flag": VI, "glow": "glow_violet"},
    "units": {
        "obsidian_guard": {
            "name": "Obsidian Guard", "role": "Shield infantry", "pose": "sword_ready", "scale": 1.08,
            "helmet": "b32_close_helm", "pauldrons": OH, "gear": ["sword", "b32_pavise"], "busy_L": True},
        "spell_pikes": {
            "name": "Spell-Pikes", "role": "Spear infantry", "pose": "phalanx", "helmet": "b32_kettle",
            "spear_len": 1.6, "gear": ["spear"]},
        "hex_archers": {
            "name": "Hex Archers", "role": "Ranged infantry", "pose": "bow", "attack": "shoot", "helmet": "hood",
            "helmet_color": OB, "fletch": VI, "gear": ["bow", "quiver"]},
        "warlocks": {
            "name": "Warlocks", "role": "Signal support", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": VI, "long_robe": OB, "staff_top": "orb", "orb": "glow_violet", "gear": ["staff"]},
        "chimera": {
            "name": "Chimera", "role": "War beast", "type": "myth_beast", "default_scale": 1.35,
            "beast": {"kind": "myth_chimera"}, "wing_color": OH},
        "shadow_knights": {
            "name": "Shadow Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b15_great_helm", "gear": ["b15_lance", "b15_heater"],
            "horse": {"coat": "horse_black", "mane": "black"},
            "tack": {"saddle": None, "cloth": OB, "cloth_trim": VI, "barding": None}},
        "the_sorcerer_king_malakar": {
            "name": "The Sorcerer King Malakar", "role": "Age climax boss", "boss": True, "pose": "cast",
            "attack": "cast", "helmet": "crown", "helmet_color": "black", "jewel": "glow_violet", "hair": "hair_black",
            "long_hair": True, "long_robe": OB, "torso": OB, "cape": "black", "staff_top": "orb", "orb": "glow_violet",
            "staff_color": "black", "gear": ["staff"], "glow": "glow_violet", "glow2": "glow_purple",
            "boss_banner": OB, "boss_banner2": VI, "boss_ring": "runes", "boss_base": OB},
    },
}
