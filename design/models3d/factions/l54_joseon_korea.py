"""L54 Joseon Korea: Admiral Yi's coast in Joseon blue and red with black felt jeonrip hats and
jade beads. White-clad taekkyeon brawlers, naval marines with the dangpa trident, archers with
the short horn bow, a drummer at the red buk with the taegeuk, champions in studded armour coats
and tasselled helmets with the hwando and a taegeuk shield, and a bronze cheonja cannon crew."""
import kit

PALETTE_EXTRA = {"b49_jos_blue": "#2f5fb0", "b49_jos_blue_dark": "#1c3a70", "b49_jos_red": "#c23a2c",
                 "b49_jos_horn": "#3b2a20"}
SHADE_EXTRA = {"b49_jos_blue": "b49_jos_blue_dark", "b49_jos_blue_dark": "black", "b49_jos_red": "red_dark",
               "b49_jos_horn": "black"}

FACTION = {
    "id": "joseon_korea", "level": 54, "age": 5, "name": "Joseon Korea",
    "style": {"skin": "skin", "hair": "hair_black", "beard": None, "torso": "b49_jos_blue",
              "kilt": "b49_jos_blue", "torso_detail": "tunic", "sleeve": "b49_jos_blue", "forearm": "b49_jos_blue",
              "skirt_bottom": 0.22, "hem": "b49_jos_red", "belt": "b49_jos_red", "buckle": None,
              "thigh": "white", "shin": "white", "feet": "black", "helmet": "b49_jeonrip",
              "helmet_color": "black", "tassel": "b49_jos_red", "beads": "b49_jade", "spear_tip": "b49_steel",
              "blade": "b49_steel", "moustache": "hair_black"},
    "units": {
        "joseon_korea_brawlers": {
            "name": "Joseon Korea Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": "b49_hachimaki",
            "band": "black", "hair_style": "topknot", "torso": "white", "sleeve": "white", "forearm": "white",
            "kilt": "white", "trousers": True, "thigh": "white", "shin": "white", "belt": "b49_jos_blue",
            "feet": "white", "leg_wraps": "b49_jos_blue", "gear": ["b49_moustache"]},
        "naval_marines": {
            "name": "Naval Marines", "role": "Naval infantry", "pose": "b49_spear", "pole_style": "trident",
            "spear_len": 1.35, "sash_color": "b49_jos_red", "gear": ["b49_polearm", "b49_sash", "b49_moustache"]},
        "archers": {
            "name": "Archers", "role": "Ranged infantry", "pose": "bow", "plume": "b49_feather_white",
            "torso": "b49_jos_red", "kilt": "b49_jos_red", "sleeve": "b49_jos_red", "forearm": "b49_jos_red",
            "hem": "b49_jos_blue", "bow_size": 0.27, "bow_recurve": 0.07, "bow": "b49_jos_horn", "bow_tips": "bone",
            "bow_grip": "b49_jos_red", "quiver_color": "b49_jos_blue", "bracers": "leather",
            "gear": ["bow", "quiver"]},
        "joseon_korea_war_drummers": {
            "name": "Joseon Korea War Drummers", "role": "Signal support", "pose": "drum",
            "torso": "b49_jos_red", "kilt": "b49_jos_red", "sleeve": "b49_jos_red", "forearm": "b49_jos_red",
            "drum_style": "buk", "drum_body": "b49_jos_red", "tacks": "gold", "drum_sling": "b49_jos_blue",
            "gear": ["b49_drum"]},
        "joseon_korea_champions": {
            "name": "Joseon Korea Champions", "role": "Elite infantry", "pose": "sword_ready", "busy_L": True,
            "scale": 1.12, "helmet": "b49_korean_helm", "helmet_color": "b49_lacquer", "helmet_trim": "gold",
            "flap": "b49_jos_red", "torso": "b49_jos_red", "torso_detail": "scale", "torso_hi": "b49_jos_red",
            "kilt": "b49_jos_red", "skirt_bottom": 0.2, "hem": "gold", "sleeve": "b49_jos_blue",
            "forearm": "b49_jos_blue", "pauldrons": "b49_jos_red", "boots": "black", "studs_b49": True,
            "blade_style": "sabre", "hilt": "gold", "shield_field": "white", "shield_rim": "b49_jos_blue",
            "shield_r": 0.15, "emblem": "b49_taegeuk", "beard": "hair_black", "beard_style": "full",
            "gear": ["b49_sword", "shield"]},
        "joseon_cannon_crew": {
            "name": "Joseon Cannon Crew", "role": "Artillery", "type": "b49_cannon", "cannon_style": "korean",
            "carriage": "wood", "barrel_color": "bronze",
            "crew": [{"pose": "b49_gunner", "gear": ["b49_linstock", "b49_moustache"], "at": (-0.28, 0.2)}]},
    },
}
