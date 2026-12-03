"""L79 Allied Supreme Headquarters (1944-45), the forward HQ: US riflemen in M1 helmets and
field jackets with the Garand; combat engineers lobbing satchel charges; M10 tank destroyers
with open-topped turrets and long 3-inch guns; signal officers with backpack radios; late
76 mm Shermans with muzzle brakes; and an artillery forward observer at his binoculars.
Age climax boss: Dwight D. Eisenhower in the short 'Ike' jacket and peaked cap, five stars on
a blue banner, on a gold flame ring."""
import kit  # noqa: F401

US = {"skin": "skin", "hair": "hair_brown", "torso": "b67_tan_jacket", "torso_detail": "tunic",
      "kilt": "b67_tan_jacket", "skirt_bottom": 0.44, "hem": "b67_khaki", "thigh": "b67_od", "shin": "b67_od",
      "boots": "leather_dark", "sleeve": "b67_tan_jacket", "forearm": "b67_tan_jacket", "feet": "leather_dark",
      "belt": "b67_khaki_light", "buckle": "b67_steel", "helmet": "b67_m1", "helmet_color": "b67_od",
      "gun_style": "garand", "webbing": "b67_khaki_light", "pouch": "b67_khaki_light", "body": "b67_od",
      "marking": "star", "flag": "b67_od"}

FACTION = {
    "id": "allied_supreme_headquarters", "level": 79, "age": 7, "name": "Allied Supreme Headquarters",
    "style": US,
    "units": {
        "allied_riflemen": {
            "name": "Allied Riflemen", "role": "Firearms infantry", "pose": "b67_aim", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_pack", "b67_canteen"], "pack": "b67_khaki_light",
            "pack_roll": "b67_od", "shovel": True},
        "combat_engineers": {
            "name": "Combat Engineers", "role": "Engineer", "pose": "b67_throw", "attack": "throw",
            "helmet_band": "white", "satchel": "b67_khaki_light",
            "gear": ["b67_satchel", "b67_webbing", "b67_back_rifle"], "back_gun": "garand"},
        "tank_destroyers": {
            "name": "Tank Destroyers", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.4, "W": 0.8,
            "H": 0.26, "n_wheels": 6, "taper": (0.78, 0.7), "marking_size": 0.12,
            "turret": {"size": (0.5, 0.48, 0.15), "y": 0.0, "shape": "box", "taper": (0.7, 0.7), "gun": 0.6,
                       "gun_r": 0.024, "cupola": False, "open": True, "bustle": True, "marking": None},
            "crew": [{"on": "turret", "at": (0.1, 0.08), "depth": 0.48,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "gear": ["b67_binoculars"]}}]},
        "signal_officers": {
            "name": "Signal Officers", "role": "Signal support", "pose": "b67_signal", "attack": "b67_call",
            "helmet_band": "white", "radio": "b67_od_dark",
            "gear": ["b67_handset", "b67_radio_pack", "b67_holster", "b67_map_case"], "map_case": "leather"},
        "sherman_tanks": {
            "name": "Sherman Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.4, "W": 0.8,
            "H": 0.3, "n_wheels": 6, "taper": (0.85, 0.82), "marking_size": 0.12, "stowage": "b67_khaki_light",
            "turret": {"size": (0.46, 0.5, 0.18), "y": -0.02, "shape": "cast", "gun": 0.55, "gun_r": 0.022,
                       "brake": True, "bustle": True, "marking": None},
            "crew": [{"on": "turret", "at": (0.08, 0.12), "depth": 0.68,
                      "spec": {"pose": "b67_leader", "attack": "command", "helmet": "b67_flying",
                               "helmet_color": "leather", "goggles": "b67_steel"}}]},
        "artillery_forward_observer": {
            "name": "Artillery Forward Observer", "role": "Scout", "pose": "b67_observer", "attack": "b67_spot",
            "net": "b67_od_dark", "gear": ["b67_binoculars", "b67_map_case", "b67_holster", "b67_wire_reel"],
            "map_case": "leather"},
        "dwight_d_eisenhower": {
            "name": "Dwight D. Eisenhower", "role": "Age climax boss", "boss": True, "pose": "b67_leader",
            "attack": "command", "helmet": "b67_peaked", "helmet_color": "b67_od", "cap_band": "b67_od_dark",
            "badge": "eagle", "badge_color": "gold", "hair": "hair_grey", "skin": "b67_flesh_pale",
            "torso": "b67_od", "kilt": "b67_od", "skirt_bottom": 0.48, "sleeve": "b67_od", "forearm": "b67_od",
            "thigh": "b67_tan_jacket", "shin": "b67_tan_jacket", "boots": "leather_dark", "boards": "gold",
            "medal_colors": ("red", "b67_navy_blue", "green", "gold", "white", "red"),
            "gear": ["b67_shoulder_boards", "b67_medals", "b67_buttons"], "button_color": "gold",
            "boss_banner": "b67_navy_blue", "boss_banner2": "white", "boss_banner_style": "twin",
            "boss_emblem": "star", "boss_emblem_color": "white", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_blue", "boss_ring": "flames", "boss_base": "b67_navy"},
    },
}
