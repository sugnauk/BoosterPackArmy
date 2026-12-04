"""L105 Wizard Conclave (the Age of Myth, stage 36; an arcane tower): star-blue robes and silver. Rune wardens with
tower shields, warded spearmen, battle mages with orb staves, hooded apprentices, a lumbering arcane golem and
familiar beasts. Boss: Archmage Morvane, white-bearded under a deep blue hood."""
PALETTE_EXTRA = {"myth_wc_blue": "#3a4ea8", "myth_wc_blue_dark": "#1a2250", "myth_wc_violet": "#7a55b8"}
SHADE_EXTRA = {"myth_wc_blue": "myth_wc_blue_dark", "myth_wc_blue_dark": "black", "myth_wc_violet": "purple"}
B, BD, VI = "myth_wc_blue", "myth_wc_blue_dark", "myth_wc_violet"

FACTION = {
    "id": "wizard_conclave", "level": 105, "age": 4, "name": "Wizard Conclave",
    "style": {"skin": "skin", "hair": "hair_brown", "torso": B, "torso_detail": "tunic", "kilt": BD, "hem": "gold",
              "feet": "leather_dark", "boots": "leather_dark", "belt": "gold", "helmet_color": "iron",
              "spear_tip": "glow_cyan", "shield_field": B, "shield_rim": "gold", "flag": B, "glow": "glow_cyan"},
    "units": {
        "rune_wardens": {
            "name": "Rune Wardens", "role": "Shield infantry", "pose": "sword_ready", "helmet": "b32_bascinet",
            "torso_detail": "scale", "emblem": "boss", "emblem_color": "glow_cyan", "gear": ["sword", "b32_pavise"],
            "busy_L": True},
        "warded_spearmen": {
            "name": "Warded Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b32_kettle",
            "gear": ["spear", "shield"], "spear_len": 1.4},
        "battle_mages": {
            "name": "Battle Mages", "role": "Artillery", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": VI, "long_robe": VI, "torso": VI, "staff_top": "orb", "orb": "glow_cyan",
            "gear": ["staff"]},
        "apprentices": {
            "name": "Apprentices", "role": "Ranged infantry", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": B, "long_robe": B, "staff_top": "orb", "orb": "glow_violet", "scale": 0.92,
            "gear": ["staff"]},
        "arcane_golem": {
            "name": "Arcane Golem", "role": "Elite infantry", "pose": "brawler", "scale": 1.6, "skin": "myth_stone",
            "torso": "myth_stone", "torso_hi": "myth_stone_dark", "torso_detail": "muscle", "kilt": "myth_stone_dark",
            "sleeve": "myth_stone", "forearm": "myth_stone", "thigh": "myth_stone_dark", "shin": "myth_stone",
            "feet": "myth_stone_dark", "boots": None, "hair": None, "beard": None, "helmet": None,
            "warpaint": "glow_cyan", "bracers": "myth_stone_dark", "gear": ["wraps"]},
        "familiars": {
            "name": "Familiars", "role": "Scout", "type": "myth_beast", "default_scale": 0.85,
            "beast": {"kind": "myth_cat", "coat": "black", "mane": "myth_wc_blue_dark"}, "eyes": "glow_violet"},
        "archmage_morvane": {
            "name": "Archmage Morvane", "role": "Featured boss", "boss": True, "pose": "cast", "attack": "cast",
            "helmet": "hood", "helmet_color": B, "hood_band": "gold", "hair": "white", "beard": "white",
            "beard_style": "full", "long_robe": B, "torso": B, "cape": BD, "staff_top": "orb", "orb": "glow_cyan",
            "staff_color": "wood_dark", "gear": ["staff"], "glow": "glow_cyan", "glow2": "glow_blue",
            "boss_banner": B, "boss_banner2": "gold", "boss_ring": "runes", "boss_base": BD},
    },
}
