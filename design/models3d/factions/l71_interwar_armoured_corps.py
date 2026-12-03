"""L71 Interwar Armoured Corps (British Army, 1920s-30s), the Salisbury Plain proving ground:
khaki-serge infantry in Brodie helmets and puttees with the Lee-Enfield; Boys anti-tank
riflemen kneeling behind the long bipod rifle; a motorcycle-and-sidecar machine-gun team with
a Lewis gun; a wireless crew calling in on the handset; a Vickers light tank in bronze green
with its black-bereted commander up in the hatch; and a turreted scout car. No boss."""
import kit  # noqa: F401

KHAKI = {"skin": "skin", "hair": "hair_brown", "torso": "b67_khaki", "torso_detail": "tunic", "kilt": "b67_khaki",
         "skirt_bottom": 0.36, "hem": "b67_khaki_dark", "thigh": "b67_khaki", "shin": "b67_khaki",
         "leg_wraps": "b67_khaki_dark", "sleeve": "b67_khaki", "forearm": "b67_khaki", "feet": "black",
         "foot_skin": "black", "belt": "b67_webbing", "buckle": "b67_brass", "helmet": "b67_brodie",
         "helmet_color": "b67_brit_green", "gun_style": "bolt", "webbing": "b67_webbing", "pouch": "b67_webbing",
         "body": "b67_brit_green", "body2": "b67_brit_earth", "flag": "b67_khaki"}

FACTION = {
    "id": "interwar_armoured_corps", "level": 71, "age": 7, "name": "Interwar Armoured Corps",
    "style": KHAKI,
    "units": {
        "armoured_infantry": {
            "name": "Armoured Infantry", "role": "Firearms infantry", "pose": "b67_port", "attack": "b67_fire",
            "bayonet": True, "gear": ["b67_rifle", "b67_webbing", "b67_pack", "b67_canteen", "b67_moustache"],
            "pack": "b67_webbing", "moustache_style": "toothbrush"},
        "anti_tank_riflemen": {
            "name": "Anti-Tank Riflemen", "role": "Anti-armour infantry", "pose": "b67_kneel_aim",
            "gun_style": "boys", "attack": "b67_fire", "hair": "hair_black",
            "gear": ["b67_rifle", "b67_webbing", "b67_canteen"]},
        "mobile_machine_gunners": {
            "name": "Mobile Machine Gunners", "role": "Fast skirmishers", "type": "b67_wheeled", "style": "moto",
            "body": "b67_brit_green", "wr": 0.1, "burst": True,
            "crew": [{"at": (0.0, 0.08), "z": 0.0, "depth": 0.0, "mounted": True,
                      "spec": {"pose": "b67_moto", "helmet": "b67_flying", "helmet_color": "leather",
                               "goggles": "b67_steel"}},
                     {"at": (0.34, 0.1), "z": 0.1, "depth": 0.0,
                      "spec": {"pose": "b67_hip", "gun_style": "lewis", "attack": "b67_hipfire",
                               "gear": ["b67_rifle"]}}]},
        "radio_crew": {
            "name": "Radio Crew", "role": "Signal support", "pose": "b67_signal", "helmet": "b67_side",
            "helmet_color": "b67_khaki", "hair_under": True, "attack": "b67_call", "radio": "b67_brit_green",
            "gear": ["b67_handset", "b67_radio_pack", "b67_headset", "b67_webbing"]},
        "early_light_tanks": {
            "name": "Early Light Tanks", "role": "Armour", "type": "b67_tracked", "L": 1.15, "W": 0.62, "H": 0.2,
            "n_wheels": 4, "taper": (0.92, 0.88), "exhaust": True, "stowage": "b67_khaki_dark", "marking": "number",
            "turret": {"size": (0.38, 0.4, 0.17), "y": 0.04, "shape": "box", "gun": 0.3, "gun_r": 0.016,
                       "cupola": False, "mg": True},
            "crew": [{"on": "turret", "at": (0.04, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_beret",
                               "helmet_color": "b67_beret_black", "gear": ["b67_binoculars", "b67_headset"],
                               "torso": "b67_khaki_dark", "sleeve": "b67_khaki_dark", "forearm": "b67_khaki_dark"}}]},
        "scout_car": {
            "name": "Scout Car", "role": "Scout vehicle", "type": "b67_wheeled", "style": "car", "L": 1.15, "W": 0.6,
            "wr": 0.13, "marking": "number",
            "turret": {"size": (0.32, 0.32, 0.14), "shape": "round", "gun": 0.26, "gun_r": 0.014, "mg": True},
            "crew": [{"on": "turret", "at": (0.0, 0.16), "z": 0.0, "depth": 0.18,
                      "spec": {"pose": "b67_signal", "attack": "b67_call", "helmet": "b67_beret",
                               "helmet_color": "b67_beret_black", "gear": ["b67_handset", "b67_headset"]}}]},
    },
}
