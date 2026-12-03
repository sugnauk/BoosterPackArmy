"""L55 Tokugawa Clan: Ieyasu's army at Sekigahara in deep indigo, black lacquer and gold with
the three-leaf hollyhock (aoi) crest. Bare-chested brawlers, ashigaru spearmen with the yari,
matchlock infantry kneeling to fire, a jindaiko drummer, samurai with antlered kabuto and the
naginata, and banner guards behind wooden tate shields under tall aoi sashimono. Boss:
Tokugawa Ieyasu in black-and-gold armour with his fern-leaf crest, a jinbaori surcoat and
the gunbai war fan."""
import kit

PALETTE_EXTRA = {
    "b49_toku_blue": "#3a4ea8", "b49_toku_blue_dark": "#222e66", "b49_toku_indigo": "#1e2652",
}
SHADE_EXTRA = {"b49_toku_blue": "b49_toku_blue_dark", "b49_toku_blue_dark": "black", "b49_toku_indigo": "black"}

ASHIGARU = {"helmet": "b49_jingasa", "helmet_color": "b49_lacquer", "emblem": "b49_aoi", "mon_color": "gold",
            "do_color": "b49_toku_indigo", "do_mon": "b49_aoi", "sashimono": "white", "sashimono_mon": "b49_aoi",
            "sashimono_band": "b49_toku_blue", "sleeve": "b49_toku_blue", "forearm": "b49_toku_blue",
            "kilt": "b49_toku_indigo", "skirt_bottom": 0.26, "shin": "b49_toku_blue", "leg_wraps": "linen"}

FACTION = {
    "id": "tokugawa_clan", "level": 55, "age": 5, "name": "Tokugawa Clan",
    "style": {"skin": "skin", "hair": "hair_black", "hair_style": "topknot", "beard": None,
              "torso": "b49_toku_blue", "kilt": "b49_toku_indigo", "torso_detail": "tunic", "belt": "b49_lacquer",
              "buckle": None, "feet": "linen", "foot_skin": "linen", "spear_tip": "b49_steel", "blade": "b49_steel"},
    "units": {
        "tokugawa_brawlers": {
            "name": "Tokugawa Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": "b49_hachimaki",
            "band": "b49_toku_blue", "torso": "skin", "torso_hi": "skin", "torso_detail": "muscle", "sleeve": None,
            "kilt": "white", "skirt_bottom": 0.32, "belt": "b49_toku_blue", "feet": "skin", "foot_skin": "skin",
            "beard": "hair_black", "beard_style": "full", "armbands": "white"},
        "tokugawa_spearmen": {
            "name": "Tokugawa Spearmen", "role": "Spear infantry", "pose": "b49_spear", **ASHIGARU,
            "pole_style": "yari", "spear_len": 1.55, "spear_grip": 0.35,
            "gear": ["b49_polearm", "b49_do", "b49_sashimono"]},
        "matchlock_infantry": {
            "name": "Matchlock Infantry", "role": "Firearms infantry", "pose": "b49_port", "kneel": "R", **ASHIGARU,
            "gun_style": "matchlock", "gun_len": 0.6, "stock": "wood_dark", "barrel": "iron_dark", "furniture": "gold",
            "match": "white",
            "gear": ["b49_musket", "b49_do", "b49_sashimono"]},
        "tokugawa_war_drummers": {
            "name": "Tokugawa War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_jingasa",
            "helmet_color": "b49_lacquer", "emblem": "b49_aoi", "mon_color": "gold", "torso": "b49_toku_blue",
            "sleeve": "b49_toku_blue", "kilt": "b49_toku_indigo", "skirt_bottom": 0.24,
            "drum_style": "taiko", "drum_body": "b49_lacquer", "drum_r": 0.16, "drum_mon": "b49_aoi",
            "drum_mon_color": "gold", "tacks": "gold", "drum_sling": "white", "gear": ["b49_drum"]},
        "samurai": {
            "name": "Samurai", "role": "Elite infantry", "pose": "b49_polearm2", "attack": "chop", "scale": 1.12,
            "helmet": "b49_kabuto", "helmet_color": "b49_toku_indigo", "helmet_trim": "gold", "maedate": "kuwagata",
            "lacing": "b49_toku_blue", "menpo": "b49_lacquer", "armor_color": "b49_toku_indigo",
            "torso": "b49_toku_indigo", "torso_detail": "scale", "torso_hi": "b49_toku_blue",
            "sleeve": "b49_toku_blue", "forearm": "b49_lacquer", "bracers": "b49_lacquer", "kilt": "b49_toku_indigo",
            "skirt_bottom": 0.22, "shin": "b49_lacquer", "greaves": "b49_lacquer", "do_mon": "b49_aoi",
            "pole_style": "naginata", "spear_len": 1.2, "pole_side": (0.3, -1, 0.2),
            "gear": ["b49_polearm", "b49_samurai"]},
        "tokugawa_banner_guard": {
            "name": "Tokugawa Banner Guard", "role": "Shield infantry", "pose": "sword_ready", "busy_L": True,
            "helmet": "b49_kabuto", "helmet_color": "b49_lacquer", "helmet_trim": "gold", "maedate": None,
            "lacing": "white", "armor_color": "b49_lacquer", "torso": "b49_lacquer", "torso_detail": "scale",
            "torso_hi": "b49_toku_indigo", "sleeve": "b49_toku_indigo", "kilt": "b49_toku_indigo", "skirt_bottom": 0.24,
            "shin": "b49_toku_blue", "blade_style": "katana", "shield_field": "wood",
            "emblem": "b49_aoi", "emblem_color": "gold", "emblem_color2": "black", "shield_r": 0.16,
            "tate_w": 0.27, "tate_h": 0.52, "shield_offset": (0.02, -0.05, 0.02), "sashimono": "b49_toku_indigo",
            "sashimono_mon": "b49_aoi", "mon_color": "gold",
            "gear": ["b49_sword", "b49_tate", "b49_samurai", "b49_sashimono"]},
        "tokugawa_ieyasu": {
            "name": "Tokugawa Ieyasu", "role": "Featured boss", "boss": True, "pose": "b49_staff", "attack": "command",
            "helmet": "b49_kabuto", "helmet_color": "b49_lacquer", "helmet_trim": "gold", "maedate": "fern",
            "lacing": "gold", "armor_color": "b49_lacquer", "torso": "b49_lacquer", "torso_detail": "scale",
            "torso_hi": "gold", "sleeve": "b49_toku_indigo", "forearm": "b49_lacquer", "bracers": "gold",
            "kilt": "b49_lacquer", "skirt_bottom": 0.22, "shin": "b49_lacquer", "greaves": "gold",
            "beard": "hair_grey", "beard_style": "full", "do_mon": "b49_aoi",
            "jinbaori": "b49_toku_indigo", "jinbaori_mon": "b49_aoi", "mon_color": "gold",
            "fan_color": "b49_lacquer", "fan_disc": "gold", "fan_dot": "red", "fan_dir": (0.0, -0.3, 1),
            "scabbard_style": "katana", "scabbard": "b49_lacquer",
            "boss_banner": "white", "boss_banner2": "b49_toku_blue", "boss_banner_style": "streamer",
            "boss_emblem": "disc", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_lapis", "boss_ring": "runes", "boss_base": "b49_toku_indigo",
            "gear": ["b49_fan", "b49_samurai", "b49_kanmuri", "b49_scabbard"]},
    },
}
