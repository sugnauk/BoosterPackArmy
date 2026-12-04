"""L102 Wyvern Riders (the Age of Myth, stage 33; a crag aerie): mountain folk in teal and slate. Nest guards behind
round shields, crag spearmen, harpoon crossbowmen, horn-blowers of the aerie, riders on green wyverns with lances,
and the great wyvern matriarch herself."""
PALETTE_EXTRA = {"myth_wr_teal": "#3f8c8a", "myth_wr_teal_dark": "#1d4241", "myth_wr_slate": "#5d6470",
                 "myth_wr_slate_dark": "#2c3038"}
SHADE_EXTRA = {"myth_wr_teal": "myth_wr_teal_dark", "myth_wr_teal_dark": "black", "myth_wr_slate": "myth_wr_slate_dark",
               "myth_wr_slate_dark": "black"}
TL, TD, SL = "myth_wr_teal", "myth_wr_teal_dark", "myth_wr_slate"

FACTION = {
    "id": "wyvern_riders", "level": 102, "age": 4, "name": "Wyvern Riders",
    "style": {"skin": "skin", "hair": "hair_red", "torso": TL, "torso_detail": "tunic", "kilt": TD, "hem": SL,
              "feet": "leather_dark", "boots": "leather_dark", "belt": "leather_dark", "helmet_color": SL,
              "spear_tip": "iron", "shield_field": TL, "shield_rim": SL, "flag": TL},
    "units": {
        "nest_guard": {
            "name": "Nest Guard", "role": "Shield infantry", "pose": "sword_ready", "helmet": "b15_spangen",
            "torso": SL, "torso_detail": "scale", "gear": ["sword", "b32_round"], "busy_L": True},
        "crag_spearmen": {
            "name": "Crag Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "conical",
            "pelt": "fur", "gear": ["spear", "shield"], "spear_len": 1.4},
        "harpoon_crossbows": {
            "name": "Harpoon Crossbows", "role": "Ranged infantry", "pose": "b15_xbow", "helmet": "hood",
            "helmet_color": TD, "xbow": "wood", "prod": "iron", "arrow_tip": "iron", "fletch": TL,
            "gear": ["b15_crossbow"]},
        "aerie_horns": {
            "name": "Aerie Horns", "role": "Signal support", "pose": "horn", "attack": "horn", "helmet": None,
            "hair": "hair_red", "beard": "hair_red", "pelt": "fur", "horn_color": "ivory", "gear": ["horn"]},
        "wyvern_riders": {
            "name": "Wyvern Riders", "role": "Heavy cavalry", "type": "myth_cavalry", "pose": "ride_lance",
            "helmet": "b15_spangen", "torso_detail": "scale", "gear": ["b15_lance", "shield"],
            "horse": {"kind": "myth_wyvern"}, "saddle": TD},
        "wyvern_matriarch": {
            "name": "Wyvern Matriarch", "role": "War beast", "type": "myth_beast", "scale": 1.5,
            "beast": {"kind": "myth_wyvern", "coat": "myth_scale_green", "mane": TD}, "wing_color": TL,
            "glow": "glow_green"},
    },
}
