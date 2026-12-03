"""L51 Ottoman Empire: the sultan's army before a fortress, in the empire's ochre and crimson
with green and brass. Oiled pehlivan wrestlers in black leather kispet, azap spearmen in
turban-wrapped helmets behind round brass-bossed kalkan shields, janissaries in the white
börk with the brass spoon-holder and long matchlock tüfeks, a mehter drummer with the big
davul, a great bronze bombard with its topçu gunners, and a plain levy spearman."""
import kit

PALETTE_EXTRA = {
    "b49_ott_ochre": "#c6975a", "b49_ott_ochre_dark": "#8a6334",
    "b49_ott_crimson": "#a8202a", "b49_ott_green": "#2f6e3e",
    "b49_jan_blue": "#2d4f8f", "b49_jan_blue_dark": "#1b3060",
}
SHADE_EXTRA = {"b49_ott_ochre": "b49_ott_ochre_dark", "b49_ott_ochre_dark": "leather_dark",
               "b49_ott_crimson": "red_dark", "b49_ott_green": "b49_green_dark",
               "b49_jan_blue": "b49_jan_blue_dark", "b49_jan_blue_dark": "black"}

FACTION = {
    "id": "ottoman_empire", "level": 51, "age": 5, "name": "Ottoman Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": "b49_ott_crimson",
              "kilt": "b49_ott_crimson", "torso_detail": "tunic", "sleeve": "b49_ott_crimson",
              "belt": "b49_ott_ochre", "buckle": "b49_brass", "feet": "b49_ott_ochre_dark", "moustache": "hair_black",
              "shield_field": "b49_ott_ochre", "shield_rim": "b49_brass", "emblem_color": "b49_brass",
              "spear_tip": "b49_steel", "blade": "b49_steel"},
    "units": {
        "ottoman_brawlers": {
            "name": "Ottoman Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "skin_tan",
            "torso_hi": "skin_tan", "torso_detail": "muscle", "sleeve": None, "hair": None, "trousers": True,
            "kilt": "leather_dark", "thigh": "leather_dark", "belt": "leather_dark", "buckle": None,
            "feet": "skin_tan", "armbands": "b49_brass", "leg_wraps": "leather_dark",
            "gear": ["b49_moustache"]},
        "ottoman_spearmen": {
            "name": "Ottoman Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b49_turban_helm",
            "helmet_color": "b49_steel", "turban": "white", "torso": "b49_ott_green", "kilt": "b49_ott_green",
            "sleeve": "b49_ott_green", "hem": "b49_ott_ochre", "skirt_bottom": 0.24, "boots": "b49_ott_crimson",
            "shield_r": 0.15, "emblem": "rings", "add_boss": True, "boss_color": "b49_brass", "spear_len": 1.35,
            "sash_color": "b49_ott_ochre", "gear": ["spear", "shield", "b49_sash", "b49_moustache"]},
        "janissaries": {
            "name": "Janissaries", "role": "Firearms infantry", "pose": "b49_port", "helmet": "b49_bork",
            "helmet_color": "b49_feather_white", "helmet_trim": "b49_brass", "torso": "b49_jan_blue",
            "kilt": "b49_jan_blue", "sleeve": "b49_jan_blue", "forearm": "b49_jan_blue", "hem": "b49_ott_crimson",
            "skirt_bottom": 0.2, "thigh": "b49_ott_crimson", "boots": "b49_ott_crimson", "sash_color": "b49_ott_crimson",
            "gun_style": "matchlock", "gun_len": 0.64, "stock": "wood_dark", "barrel": "iron", "furniture": "b49_brass",
            "scabbard": "b49_ott_crimson", "hilt": "b49_brass",
            "gear": ["b49_musket", "b49_sash", "b49_scabbard", "b49_moustache"]},
        "ottoman_war_drummers": {
            "name": "Ottoman War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_mehter",
            "helmet_color": "b49_ott_crimson", "helmet_trim": "white", "torso": "b49_ott_ochre",
            "kilt": "b49_ott_crimson", "sleeve": "b49_ott_ochre", "skirt_bottom": 0.2, "boots": "b49_ott_ochre_dark",
            "drum_style": "davul", "drum_body": "b49_ott_green", "tacks": "b49_brass", "drum_sling": "b49_ott_crimson",
            "gear": ["b49_drum", "b49_sash", "b49_moustache"], "sash_color": "b49_ott_green"},
        "siege_artillery": {
            "name": "Siege Artillery", "role": "Artillery", "type": "b49_cannon", "cannon_style": "bombard",
            "carriage": "wood_dark", "barrel_color": "bronze", "barrel_trim": "b49_brass", "gun_scale": 1.0,
            "torso": "b49_ott_ochre", "kilt": "b49_ott_ochre", "sleeve": "b49_ott_ochre", "skirt_bottom": 0.24,
            "boots": "leather_dark",
            "crew": [{"pose": "b49_gunner", "helmet": "b49_turban", "helmet_color": "white", "kavuk": "b49_ott_crimson",
                      "gear": ["b49_linstock", "b49_moustache"], "at": (-0.36, 0.3)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_mehter", "helmet_color": "b49_ott_crimson",
                      "torso": "b49_ott_crimson", "kilt": "b49_ott_crimson", "sleeve": "b49_ott_crimson",
                      "gear": ["b49_rammer", "b49_moustache"], "at": (0.36, 0.3)}]},
        "levy_spearman": {
            "name": "Levy Spearman", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b49_turban",
            "helmet_color": "linen", "torso": "linen", "kilt": "tunic_brown", "sleeve": "linen", "forearm": None,
            "belt": "leather", "buckle": None, "skirt_bottom": 0.27, "feet": "leather", "leg_wraps": "linen_dark",
            "spear_len": 1.45, "spear_tip": "iron", "beard": "hair_black", "beard_style": "full",
            "gear": ["spear"]},
    },
}
