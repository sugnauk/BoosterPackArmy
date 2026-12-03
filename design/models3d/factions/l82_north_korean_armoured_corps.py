"""L82 North Korean Armoured Corps (Korean People's Army, 1950), a valley road: infantry in
mustard-brown tunics and side caps with PPSh drum-magazine guns; anti-tank teams (a kneeling
PTRD gunner and a satchel-charge thrower); DP-28 light machine-gun teams; radio operators;
T-34-85 tanks with the red star on a white disc; and a 120 mm heavy mortar with its loader.
No boss."""
import kit  # noqa: F401

KPA = {"skin": "skin_tan", "hair": "hair_black", "torso": "b67_kpa_tan", "torso_detail": "tunic",
       "kilt": "b67_kpa_tan", "skirt_bottom": 0.42, "hem": "b67_kpa_tan_dark", "thigh": "b67_kpa_tan",
       "shin": "b67_kpa_tan", "leg_wraps": "b67_kpa_tan_dark", "sleeve": "b67_kpa_tan", "forearm": "b67_kpa_tan",
       "feet": "black", "foot_skin": "black", "belt": "leather", "buckle": "b67_brass", "helmet": "b67_side",
       "helmet_color": "b67_kpa_tan", "badge": "star", "badge_color": "b67_star_red", "hair_under": True,
       "gun_style": "ppsh", "webbing": "leather", "pouch": "leather", "body": "b67_sov_green",
       "body2": "b67_sov_green_dark", "flag": "b67_star_red"}

FACTION = {
    "id": "north_korean_armoured_corps", "level": 82, "age": 8, "name": "North Korean Armoured Corps",
    "style": KPA,
    "units": {
        "korean_infantry": {
            "name": "Korean Infantry", "role": "Firearms infantry", "pose": "b67_hip", "attack": "b67_hipfire",
            "gear": ["b67_rifle", "b67_webbing", "b67_canteen", "b67_grenades"], "grenade_color": "b67_sov_green"},
        "anti_tank_teams": {
            "name": "Anti-Tank Teams", "role": "Anti-tank team", "type": "b67_crew",
            "members": [{"at": (-0.16, 0.0), "pose": "b67_kneel_aim", "gun_style": "ptrd", "attack": "b67_fire",
                         "gear": ["b67_rifle"]},
                        {"at": (0.3, 0.18), "heading": 10, "pose": "b67_throw", "attack": "throw",
                         "satchel": "b67_kpa_tan_dark", "gear": ["b67_satchel", "b67_canteen"]}]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "dp", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_webbing"]},
                        {"at": (0.3, 0.22), "heading": 10, "pose": "b67_loader", "attack": "b67_lanyard",
                         "box_color": "b67_sov_green_dark", "gear": ["b67_ammo_box", "b67_back_rifle"],
                         "back_gun": "bolt"}]},
        "radio_operators": {
            "name": "Radio Operators", "role": "Signal support", "pose": "b67_signal", "attack": "b67_call",
            "radio": "b67_sov_green_dark", "gear": ["b67_handset", "b67_radio_pack", "b67_headset"]},
        "t_34_tanks": {
            "name": "T-34 Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.45, "W": 0.82,
            "H": 0.22, "n_wheels": 5, "wr": 0.085, "marking": "kpa", "exhaust": True, "taper": (0.8, 0.72),
            "stowage": "b67_kpa_tan_dark",
            "turret": {"size": (0.5, 0.52, 0.18), "y": -0.08, "shape": "cast", "bustle": True, "gun": 0.62,
                       "gun_r": 0.024, "marking": "kpa"},
            "crew": [{"on": "turret", "at": (0.1, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_signal", "attack": "b67_call", "helmet": "b67_flying",
                               "helmet_color": "black", "goggles": None, "gear": ["b67_handset"]}}]},
        "heavy_mortar": {
            "name": "Heavy Mortar", "role": "Artillery", "type": "b67_gun", "gun": "heavy_mortar",
            "gun_color": "b67_sov_green", "tube_color": "b67_sov_green_dark",
            "crew": [{"at": (0.38, 0.3), "heading": 20,
                      "spec": {"pose": "b67_shell", "attack": "b67_drop", "shell_color": "b67_sov_green_dark",
                               "gear": ["b67_shell"]}}]},
    },
}
