"""L106 Orc Warhost (the Age of Myth, stage 37; a war camp): green-skinned orcs and small goblins in rust and black
iron. Orc grunts with cleavers and spiked shields, goblin spears, goblin archers, war drummers, hulking troll brutes
with clubs and goblins riding dire wolves."""
PALETTE_EXTRA = {"myth_ow_skin": "#6e8f45", "myth_ow_skin_dark": "#3c5124", "myth_ow_goblin": "#93a84f",
                 "myth_ow_troll": "#7d8a74", "myth_ow_rust": "#8a3e22"}
SHADE_EXTRA = {"myth_ow_skin": "myth_ow_skin_dark", "myth_ow_skin_dark": "black", "myth_ow_goblin": "myth_ow_skin",
               "myth_ow_troll": "myth_stone_dark", "myth_ow_rust": "red_dark"}
SK, RU = "myth_ow_skin", "myth_ow_rust"

FACTION = {
    "id": "orc_warhost", "level": 106, "age": 4, "name": "Orc Warhost",
    "style": {"skin": SK, "hair": "hair_black", "beard": None, "torso": "leather_dark", "torso_detail": "scale",
              "kilt": RU, "feet": "leather_dark", "belt": "leather_dark", "helmet_color": "iron_dark", "blade": "iron",
              "spear_tip": "iron", "shield_field": RU, "shield_rim": "iron_dark", "flag": RU, "warpaint": "red"},
    "units": {
        "orc_grunts": {
            "name": "Orc Grunts", "role": "Melee infantry", "pose": "sword_strike", "scale": 1.12,
            "helmet": "b15_spangen", "pauldrons": "iron_dark", "blade_shape": "falchion", "shield_studs": "iron",
            "gear": ["sword", "shield"]},
        "goblin_spears": {
            "name": "Goblin Spears", "role": "Spear infantry", "pose": "spear_ready", "scale": 0.8,
            "skin": "myth_ow_goblin", "helmet": "conical", "gear": ["spear", "shield"]},
        "goblin_archers": {
            "name": "Goblin Archers", "role": "Ranged infantry", "pose": "bow", "attack": "shoot", "scale": 0.8,
            "skin": "myth_ow_goblin", "helmet": "hood", "helmet_color": "leather_dark", "gear": ["bow", "quiver"]},
        "war_drummers": {
            "name": "War Drummers", "role": "Signal support", "pose": "drum", "attack": "drum", "helmet": None,
            "drum_body": RU, "gear": ["drum", "necklace"], "necklace": "bone"},
        "troll_brutes": {
            "name": "Troll Brutes", "role": "Shock infantry", "pose": "club_raise", "scale": 1.6, "skin": "myth_ow_troll",
            "torso": "myth_ow_troll", "torso_detail": "muscle", "kilt": "fur_dark", "hair": "hair_grey",
            "helmet": None, "club_spikes": "iron", "gear": ["club"]},
        "wolf_riders": {
            "name": "Wolf Riders", "role": "Light cavalry", "type": "myth_cavalry", "pose": "ride_spear",
            "skin": "myth_ow_goblin", "helmet": "conical", "gear": ["spear"],
            "horse": {"kind": "myth_wolf"}, "saddle": RU},
    },
}
