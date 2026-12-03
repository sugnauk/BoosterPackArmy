"""L53 Oda Clan: Oda Nobunaga's army on a castle plain, black lacquer and the clan's green with
the yellow of his war banners and the five-lobed mokkō crest. Headband brawlers, ashigaru
with the clan's famously long three-ken spears, matchlock ashigaru firing in rotation, a taiko
drummer, samurai in crescent-crested kabuto with the katana, and levy archers with the yumi."""
import kit

PALETTE_EXTRA = {
    "b49_oda_green": "#3f8a3a", "b49_oda_green_dark": "#24521f",
    "b49_oda_yellow": "#e7c33a", "b49_oda_yellow_dark": "#a88a1f",
}
SHADE_EXTRA = {"b49_oda_green": "b49_oda_green_dark", "b49_oda_green_dark": "black",
               "b49_oda_yellow": "b49_oda_yellow_dark", "b49_oda_yellow_dark": "bronze_dark"}

ASHIGARU = {"helmet": "b49_jingasa", "helmet_color": "b49_lacquer", "emblem": "b49_mokko", "mon_color": "gold",
            "do_color": "b49_lacquer", "do_mon": "b49_mokko", "sashimono": "b49_oda_yellow",
            "sashimono_mon": "b49_mokko", "sleeve": "b49_oda_green", "forearm": "b49_oda_green",
            "kilt": "b49_oda_green", "skirt_bottom": 0.26, "shin": "b49_oda_green", "leg_wraps": "linen"}

FACTION = {
    "id": "oda_clan", "level": 53, "age": 5, "name": "Oda Clan",
    "style": {"skin": "skin", "hair": "hair_black", "hair_style": "topknot", "beard": None,
              "torso": "b49_oda_green", "kilt": "b49_oda_green", "torso_detail": "tunic", "belt": "b49_lacquer",
              "buckle": None, "feet": "linen", "foot_skin": "linen", "spear_tip": "b49_steel", "blade": "b49_steel"},
    "units": {
        "oda_brawlers": {
            "name": "Oda Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": "b49_hachimaki",
            "band": "white", "hachimaki_disc": "red", "torso": "skin", "torso_hi": "skin", "torso_detail": "muscle",
            "kilt": "b49_oda_green", "skirt_bottom": 0.22, "belt": "white", "feet": "skin", "foot_skin": "skin",
            "armbands": "b49_oda_yellow", "gear": ["wraps"]},
        "oda_spearmen": {
            "name": "Oda Spearmen", "role": "Spear infantry", "pose": "b49_pike_up", "attack": "pike", **ASHIGARU,
            "pole_style": "yari", "spear_len": 2.35, "spear_grip": 0.18, "pole_tassel": "b49_oda_yellow",
            "gear": ["b49_polearm", "b49_do", "b49_sashimono"]},
        "matchlock_ashigaru": {
            "name": "Matchlock Ashigaru", "role": "Firearms infantry", "pose": "b49_port", **ASHIGARU,
            "gun_style": "matchlock", "gun_len": 0.6, "stock": "b49_lacquer_red", "barrel": "iron_dark",
            "furniture": "b49_brass", "match": "red",
            "gear": ["b49_musket", "b49_do", "b49_sashimono"]},
        "oda_war_drummers": {
            "name": "Oda War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_hachimaki",
            "band": "b49_oda_yellow", "torso": "b49_oda_green", "sleeve": "b49_oda_green", "skirt_bottom": 0.22,
            "drum_style": "taiko", "drum_body": "b49_lacquer_red", "drum_mon": "b49_mokko", "drum_mon_color": "gold",
            "drum_sling": "b49_oda_yellow", "gear": ["b49_drum"]},
        "samurai": {
            "name": "Samurai", "role": "Elite infantry", "pose": "b49_katana", "attack": "chop", "scale": 1.12,
            "helmet": "b49_kabuto", "helmet_color": "b49_lacquer", "helmet_trim": "gold", "maedate": "crescent",
            "lacing": "b49_oda_green", "menpo": "b49_lacquer_red", "armor_color": "b49_lacquer",
            "torso": "b49_lacquer", "torso_detail": "scale", "torso_hi": "b49_oda_green", "sleeve": "b49_oda_green",
            "forearm": "b49_lacquer", "bracers": "b49_lacquer", "kilt": "b49_oda_green", "skirt_bottom": 0.22,
            "shin": "b49_lacquer", "greaves": "b49_lacquer", "blade_style": "katana", "do_mon": "b49_mokko",
            "scabbard_style": "katana", "scabbard": "b49_lacquer",
            "gear": ["b49_sword", "b49_samurai", "b49_scabbard"]},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "b49_hachimaki",
            "band": "b49_oda_yellow", "torso": "b49_oda_green", "sleeve": "b49_oda_green", "forearm": "linen",
            "kilt": "linen_dark", "skirt_bottom": 0.24, "leg_wraps": "b49_oda_green", "bow_size": 0.46,
            "bow": "b49_lacquer", "bow_tips": "b49_lacquer_red", "bow_grip": "b49_oda_yellow", "quiver_color": "b49_lacquer",
            "fletch": "white", "arrow_tip": "b49_steel",
            "gear": ["bow", "quiver"]},
    },
}
