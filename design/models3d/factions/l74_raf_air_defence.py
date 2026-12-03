"""L74 RAF Air Defence (Battle of Britain, 1940), an airfield radar station: Home Guard
volunteers in battledress, armbands and Brodie helmets; RAF airfield defenders in blue-grey
with rifles; a 40 mm Bofors gun with its loader feeding clips; WAAF-style radar operators
plotting raids with a rod and headset; Spitfires in green-and-earth camouflage with roundels;
and the ground crew in overalls with spanners. No boss."""
import kit  # noqa: F401

RAF = {"skin": "skin", "hair": "hair_brown", "torso": "b67_raf_blue", "torso_detail": "tunic",
       "kilt": "b67_raf_blue", "skirt_bottom": 0.4, "hem": "b67_raf_blue_dark", "thigh": "b67_raf_blue",
       "shin": "b67_raf_blue", "sleeve": "b67_raf_blue", "forearm": "b67_raf_blue", "feet": "black",
       "foot_skin": "black", "belt": "b67_raf_blue_dark", "buckle": "b67_brass", "helmet": "b67_brodie",
       "helmet_color": "b67_raf_blue_dark", "gun_style": "bolt", "webbing": "b67_webbing",
       "pouch": "b67_webbing", "body": "b67_brit_green", "flag": "b67_raf_blue"}

FACTION = {
    "id": "raf_air_defence", "level": 74, "age": 7, "name": "RAF Air Defence",
    "style": RAF,
    "units": {
        "home_guard": {
            "name": "Home Guard", "role": "Firearms infantry", "pose": "b67_shoulder", "attack": "b67_fire",
            "torso": "b67_khaki", "kilt": "b67_khaki", "hem": "b67_khaki_dark", "thigh": "b67_khaki",
            "shin": "b67_khaki", "sleeve": "b67_khaki", "forearm": "b67_khaki", "leg_wraps": "b67_webbing",
            "helmet_color": "b67_brit_green", "hair": "hair_grey", "moustache": "hair_grey",
            "armband": "b67_khaki_light", "armband_cross": False,
            "gear": ["b67_rifle1", "b67_armband", "b67_moustache", "b67_bandolier"], "bandolier": "b67_webbing",
            "bandolier_studs": "b67_khaki_dark"},
        "airfield_defenders": {
            "name": "Airfield Defenders", "role": "Firearms infantry", "pose": "b67_port", "attack": "b67_fire",
            "bayonet": True, "gear": ["b67_rifle", "b67_webbing", "b67_canteen"]},
        "anti_aircraft_guns": {
            "name": "Anti-Aircraft Guns", "role": "Air defence", "type": "b67_gun", "gun": "aa",
            "gun_color": "b67_brit_green",
            "crew": [{"at": (0.36, 0.24), "heading": 20,
                      "spec": {"pose": "b67_shell", "attack": "b67_drop", "shell_color": "b67_brass",
                               "helmet_color": "b67_brit_green", "torso": "b67_khaki", "sleeve": "b67_khaki",
                               "forearm": "b67_khaki", "kilt": "b67_khaki", "thigh": "b67_khaki",
                               "shin": "b67_khaki", "gear": ["b67_shell"]}}]},
        "radar_operators": {
            "name": "Radar Operators", "role": "Signal support", "pose": "b67_pistol", "attack": "thrust",
            "helmet": "b67_side", "helmet_color": "b67_raf_blue", "hair_under": True, "hair": "hair_red",
            "rod_color": "wood", "gear": ["b67_rod", "b67_headset", "b67_buttons", "b67_map_case"], "map_case": "b67_raf_blue_dark"},
        "fighter_squadrons": {
            "name": "Fighter Squadrons", "role": "Aircraft", "type": "b67_plane", "plane": "spitfire",
            "body": "b67_brit_green", "wing": "b67_brit_green", "body2": "b67_sky_duck", "accent": "b67_brit_earth",
            "wingtip": "b67_brit_earth", "rudder": "b67_brit_green", "marking": "roundel", "tail_mark": "roundel",
            "spinner": "b67_sky_duck", "pilot": {"scarf": "white"}},
        "raf_ground_crew": {
            "name": "RAF Ground Crew", "role": "Engineer", "pose": "b67_hold", "attack": "swing",
            "helmet": "b67_side", "helmet_color": "b67_raf_blue", "hair_under": True, "torso": "b67_navy",
            "kilt": "b67_navy", "sleeve": "b67_navy", "forearm": "b67_navy", "thigh": "b67_navy",
            "shin": "b67_navy", "torso_trim": None, "gun_dir": (0.3, -0.4, 0.8),
            "gear": ["b67_wrench", "b67_ammo_box", "b67_buttons", "b67_canteen"], "box_color": "red"},
    },
}
