"""L83 Korean People's Army (1950-53), the battlefront in winter: riflemen in quilted jackets
and fur caps with carbines; assault infantry hurling grenades; a heavy machine gun on its
wheeled mount with a kneeling gunner; forward observers with binoculars and telephone wire;
SU-76 self-propelled guns with open rear fighting compartments; and a recon squad with PPS
sub-machine guns and a spotter. Boss: Kim Il-sung in marshal's uniform and peaked cap with
the red band, medals on his chest, on a dais under a navy-and-red starred banner."""
import kit  # noqa: F401

KPA = {"skin": "skin_tan", "hair": "hair_black", "torso": "b67_quilt", "torso_detail": "tunic", "kilt": "b67_quilt",
       "skirt_bottom": 0.38, "hem": "b67_sov_khaki_dark", "thigh": "b67_quilt", "shin": "b67_quilt",
       "leg_wraps": "b67_kpa_tan_dark", "sleeve": "b67_quilt", "forearm": "b67_quilt", "feet": "black",
       "foot_skin": "black", "belt": "leather", "buckle": "b67_brass", "helmet": "b67_ushanka",
       "helmet_color": "b67_quilt", "fur": "b67_fur", "badge": "star", "badge_color": "b67_star_red",
       "gun_style": "carbine", "webbing": "leather", "pouch": "leather", "body": "b67_sov_green",
       "body2": "b67_sov_green_dark", "flag": "b67_star_red"}

FACTION = {
    "id": "korean_peoples_army", "level": 83, "age": 8, "name": "Korean People's Army",
    "style": KPA,
    "units": {
        "korean_riflemen": {
            "name": "Korean Riflemen", "role": "Firearms infantry", "pose": "b67_aim", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_canteen"]},
        "assault_infantry": {
            "name": "Assault Infantry", "role": "Shock infantry", "pose": "b67_throw", "attack": "throw",
            "grenade_style": "stick", "helmet": "b67_ssh40", "helmet_color": "b67_sov_green",
            "gear": ["b67_grenade", "b67_grenades", "b67_back_rifle"], "grenade_color": "wood", "back_gun": "ppsh"},
        "heavy_machine_gunners": {
            "name": "Heavy Machine Gunners", "role": "Machine-gun team", "type": "b67_gun", "gun": "maxim",
            "gun_color": "b67_sov_green", "jacket": "b67_gunmetal", "shield": False,
            "crew": [{"at": (0.0, 0.36), "spec": {"pose": "b67_mg_kneel", "attack": "b67_grip"}}]},
        "forward_observers": {
            "name": "Forward Observers", "role": "Scout", "pose": "b67_observer", "attack": "b67_spot",
            "helmet": "b67_side", "helmet_color": "b67_kpa_tan", "hair_under": True,
            "wire_color": "b67_sov_green_dark",
            "gear": ["b67_binoculars", "b67_wire_reel", "b67_map_case"], "map_case": "leather"},
        "armoured_tanks": {
            "name": "Armoured Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.3, "W": 0.7,
            "H": 0.2, "n_wheels": 6, "wr": 0.07, "marking": "kpa", "taper": (0.86, 0.8), "exhaust": True,
            "casemate": {"y": 0.22, "size": (0.6, 0.62, 0.22), "open": True, "gun": 0.62, "gun_r": 0.02,
                         "brake": True},
            "crew": [{"on": "hull", "at": (0.12, 0.34), "depth": 0.48,
                      "spec": {"pose": "b67_gunner", "attack": "b67_lanyard", "helmet": "b67_flying",
                               "helmet_color": "black", "goggles": None}}]},
        "recon_squad": {
            "name": "Recon Squad", "role": "Scout", "type": "b67_crew",
            "members": [{"at": (-0.16, 0.0), "pose": "b67_hip", "gun_style": "pps", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_webbing"], "torso": "b67_winter_white",
                         "sleeve": "b67_winter_white", "forearm": "b67_winter_white", "kilt": "b67_winter_white"},
                        {"at": (0.28, 0.2), "heading": 10, "pose": "b67_observer", "attack": "b67_spot",
                         "torso": "b67_winter_white", "sleeve": "b67_winter_white", "forearm": "b67_winter_white",
                         "kilt": "b67_winter_white", "gear": ["b67_binoculars", "b67_back_rifle"],
                         "back_gun": "pps"}]},
        "kim_il_sung": {
            "name": "Kim Il-sung", "role": "Featured boss", "boss": True, "pose": "b67_orator", "attack": "command",
            "helmet": "b67_peaked", "helmet_color": "b67_kpa_tan", "cap_band": "b67_star_red", "badge": "star",
            "badge_color": "gold", "torso": "b67_kpa_tan", "kilt": "b67_kpa_tan", "skirt_bottom": 0.4,
            "sleeve": "b67_kpa_tan", "forearm": "b67_kpa_tan", "thigh": "b67_kpa_tan", "shin": "black",
            "leg_wraps": None, "boots": "black", "boards": "gold", "torso_trim": "b67_star_red",
            "medal_colors": ("gold", "red", "gold", "b67_star_red"),
            "gear": ["b67_medals", "b67_shoulder_boards", "b67_hero_star", "b67_buttons"], "button_color": "gold",
            "boss_banner": "b67_navy_blue", "boss_banner2": "b67_star_red", "boss_banner_style": "square",
            "boss_emblem": "star", "boss_emblem_color": "b67_star_red", "boss_trim": "white",
            "glow": "glow_red", "glow2": "glow_blue", "boss_ring": "dais", "boss_base": "b67_navy"},
    },
}
