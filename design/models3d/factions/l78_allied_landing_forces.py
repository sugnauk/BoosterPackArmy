"""L78 Allied Landing Forces (Normandy, June 1944), a beach: US landing infantry in netted M1
helmets with inflatable life belts and the Garand; combat engineers dragging Bangalore
torpedoes; an M1919 machine-gun team (kneeling gunner and ammo bearer); combat medics with
red-cross helmets; deep-wading Shermans with the white star; and a Churchill AVRE armoured
engineer vehicle carrying its fascine and spigot mortar. No boss."""
import kit  # noqa: F401

US = {"skin": "skin", "hair": "hair_brown", "torso": "b67_od_light", "torso_detail": "tunic",
      "kilt": "b67_od_light", "skirt_bottom": 0.42, "hem": "b67_od", "thigh": "b67_od", "shin": "b67_khaki_light",
      "leg_wraps": "b67_khaki_light", "sleeve": "b67_od_light", "forearm": "b67_od_light", "feet": "leather_dark",
      "foot_skin": "leather_dark", "belt": "b67_khaki_light", "buckle": "b67_steel", "helmet": "b67_m1",
      "helmet_color": "b67_od", "net": "b67_od_dark", "gun_style": "garand", "webbing": "b67_khaki_light",
      "pouch": "b67_khaki_light", "body": "b67_od", "marking": "star", "flag": "b67_od"}

FACTION = {
    "id": "allied_landing_forces", "level": 78, "age": 7, "name": "Allied Landing Forces",
    "style": US,
    "units": {
        "landing_infantry": {
            "name": "Landing Infantry", "role": "Naval infantry", "pose": "b67_low", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_lifebelt", "b67_pack", "b67_gasmask"],
            "pack": "b67_khaki_light", "gasmask": "b67_od_dark"},
        "combat_engineers": {
            "name": "Combat Engineers", "role": "Engineer", "pose": "b67_pole", "attack": "b67_bayonet",
            "helmet_band": "white", "gear": ["b67_bangalore", "b67_webbing", "b67_lifebelt", "b67_back_rifle"]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_gun", "gun": "tripod",
            "mg_style": "perf", "gun_color": "b67_gunmetal", "mg_height": 0.22,
            "crew": [{"at": (0.0, 0.34), "spec": {"pose": "b67_mg_kneel", "attack": "b67_grip",
                                                  "gear": ["b67_lifebelt"]}},
                     {"at": (0.34, 0.24), "heading": 15,
                      "spec": {"pose": "b67_loader", "attack": "b67_lanyard", "box_color": "b67_od_dark",
                               "gear": ["b67_ammo_box", "b67_lifebelt", "b67_holster"]}}]},
        "combat_medics": {
            "name": "Combat Medics", "role": "Healing support", "pose": "b67_medic", "red_cross": True, "net": None,
            "medbag": "b67_khaki_light", "armband": "white", "gear": ["b67_medbag", "b67_armband", "b67_lifebelt"]},
        "sherman_tanks": {
            "name": "Sherman Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.36, "W": 0.8,
            "H": 0.3, "n_wheels": 6, "wading": True, "taper": (0.85, 0.82), "marking_size": 0.12,
            "turret": {"size": (0.44, 0.48, 0.17), "y": -0.02, "shape": "cast", "gun": 0.4, "gun_r": 0.024,
                       "marking": None},
            "crew": [{"on": "turret", "at": (0.08, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_flying",
                               "helmet_color": "leather", "torso": "b67_tan_jacket", "goggles": "b67_steel",
                               "gear": ["b67_binoculars"]}}]},
        "armoured_engineer": {
            "name": "Armoured Engineer", "role": "Engineer", "type": "b67_tracked", "L": 1.5, "W": 0.8, "H": 0.3,
            "n_wheels": 7, "wr": 0.06, "body": "b67_brit_green", "fascine": True, "marking": "number",
            "taper": (0.95, 0.95),
            "turret": {"size": (0.46, 0.44, 0.18), "y": 0.08, "gun": 0.18, "gun_r": 0.06, "cupola": True},
            "crew": [{"on": "turret", "at": (0.1, 0.14), "depth": 0.68,
                      "spec": {"pose": "b67_signal", "attack": "b67_call", "helmet": "b67_beret",
                               "helmet_color": "b67_beret_black", "torso": "b67_khaki", "sleeve": "b67_khaki",
                               "forearm": "b67_khaki", "gear": ["b67_handset", "b67_headset"]}}]},
    },
}
