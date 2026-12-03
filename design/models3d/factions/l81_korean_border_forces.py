"""L81 Korean Border Forces (Republic of Korea Army, 1950-53), the mountains: ROK infantry in
netted M1 helmets and US-pattern fatigues with the M1 carbine; mountain riflemen in pile caps
and parkas carrying A-frame loads and Garands; a mortar team dropping bombs down the tube;
field medics; a light howitzer with its loader; and a three-axle supply truck with a ring-
mounted machine gun. No boss."""
import kit  # noqa: F401

ROK = {"skin": "skin_tan", "hair": "hair_black", "torso": "b67_od", "torso_detail": "tunic", "kilt": "b67_od",
       "skirt_bottom": 0.44, "hem": "b67_od_dark", "thigh": "b67_od", "shin": "b67_od", "boots": "leather_dark",
       "sleeve": "b67_od", "forearm": "b67_od", "feet": "leather_dark", "belt": "b67_khaki_light",
       "buckle": "b67_steel", "helmet": "b67_m1", "helmet_color": "b67_od_dark", "net": "b67_khaki_dark",
       "gun_style": "carbine", "webbing": "b67_khaki_light", "pouch": "b67_khaki_light", "body": "b67_od",
       "marking": "star", "marking_ring": False, "flag": "b67_od"}

FACTION = {
    "id": "korean_border_forces", "level": 81, "age": 8, "name": "Korean Border Forces",
    "style": ROK,
    "units": {
        "border_infantry": {
            "name": "Border Infantry", "role": "Firearms infantry", "pose": "b67_low", "attack": "b67_burst",
            "gear": ["b67_rifle", "b67_webbing", "b67_canteen", "b67_grenades"], "grenade_color": "b67_od_dark"},
        "mountain_rifles": {
            "name": "Mountain Rifles", "role": "Firearms infantry", "pose": "b67_slope", "attack": "b67_fire",
            "gun_style": "garand", "helmet": "b67_ushanka", "helmet_color": "b67_od", "fur": "b67_fur_light", "badge": None,
            "torso": "b67_od_light", "kilt": "b67_od_light", "sleeve": "b67_od_light", "forearm": "b67_od_light",
            "skirt_bottom": 0.36, "aframe_load": "b67_khaki_light",
            "gear": ["b67_rifle1", "b67_aframe", "b67_scarf"], "scarf": "b67_khaki_light"},
        "mortar_teams": {
            "name": "Mortar Teams", "role": "Artillery", "type": "b67_gun", "gun": "mortar",
            "gun_color": "b67_od_dark", "tube_color": "b67_od",
            "crew": [{"at": (0.05, 0.42), "spec": {"pose": "b67_shell", "attack": "b67_drop",
                                                   "shell_color": "b67_od_dark", "gear": ["b67_shell"]}}]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "red_cross": True, "net": None,
            "medbag": "b67_khaki_light", "armband": "white", "gear": ["b67_medbag", "b67_armband", "b67_canteen"]},
        "light_artillery": {
            "name": "Light Artillery", "role": "Artillery", "type": "b67_gun", "gun": "howitzer",
            "gun_color": "b67_od", "tube_color": "b67_od_dark", "shield": True,
            "crew": [{"at": (0.38, 0.26), "heading": 20,
                      "spec": {"pose": "b67_shell", "attack": "b67_drop", "shell_color": "b67_brass",
                               "gear": ["b67_shell"]}},
                     {"at": (-0.36, 0.3), "heading": -20,
                      "spec": {"pose": "b67_gunner", "attack": "b67_lanyard"}}]},
        "supply_truck": {
            "name": "Supply Truck", "role": "Support vehicle", "type": "b67_wheeled", "style": "truck",
            "L": 1.5, "W": 0.66, "wr": 0.12, "axles": (-0.48, 0.25, 0.5), "tilt_color": "b67_od_light",
            "bonnet_star": True, "burst": True,
            "crew": [{"at": (0.14, -0.22), "depth": 0.42,
                      "spec": {"pose": "b67_mg_stand", "attack": "b67_grip", "gun_style": "m1919",
                               "gear": ["b67_rifle"]}}]},
    },
}
