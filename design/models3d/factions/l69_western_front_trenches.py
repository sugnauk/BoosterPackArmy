"""L69 Western Front Trenches (1915-18), No Man's Land: the French poilu in horizon-blue
greatcoat, Adrian helmet and puttees with the long Lebel rifle; bayonet assault troops with
grenades; a Hotchkiss machine gun (brass cooling rings) on its tripod with a kneeling gunner
and a spotter; brassarded field medics; a trench-mortar crew dropping bombs down the tube;
and the trench runner, message satchel on his hip, firing a Very flare into the sky. No boss."""
import kit  # noqa: F401

POILU = {"skin": "skin", "hair": "hair_brown", "torso": "b67_horizon", "torso_detail": "tunic",
         "kilt": "b67_horizon", "skirt_bottom": 0.27, "hem": "b67_horizon_dark", "thigh": "b67_horizon",
         "shin": "b67_horizon", "leg_wraps": "b67_horizon_dark", "sleeve": "b67_horizon",
         "forearm": "b67_horizon", "feet": "leather_dark", "foot_skin": "leather_dark", "belt": "leather",
         "buckle": "b67_steel", "helmet": "b67_adrian", "helmet_color": "b67_horizon_dark",
         "gun_style": "bolt", "gun_len": 1.1, "webbing": "leather", "pouch": "leather", "moustache": "hair_brown",
         "flag": "b67_horizon"}

FACTION = {
    "id": "western_front_trenches", "level": 69, "age": 7, "name": "Western Front Trenches",
    "style": POILU,
    "units": {
        "trench_infantry": {
            "name": "Trench Infantry", "role": "Firearms infantry", "pose": "b67_port", "bayonet": True,
            "bayonet_len": 0.2, "attack": "b67_fire", "pack": "b67_khaki", "pack_roll": "b67_horizon_dark",
            "gear": ["b67_rifle", "b67_webbing", "b67_pack", "b67_canteen", "b67_moustache", "b67_buttons"],
            "button_rows": 2, "button_color": "b67_steel"},
        "bayonet_assault_troops": {
            "name": "Bayonet Assault Troops", "role": "Shock infantry", "pose": "b67_charge", "bayonet": True,
            "bayonet_len": 0.22, "muzzle_flash": False, "attack": "b67_bayonet", "hair": "hair_black",
            "moustache": "hair_black", "grenade_color": "b67_steel_dark", "bandolier": "b67_khaki",
            "bandolier_studs": "b67_steel_dark", "moustache_style": "walrus",
            "gear": ["b67_rifle", "b67_bandolier", "b67_grenades", "b67_moustache", "b67_canteen"]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_gun", "gun": "tripod",
            "mg_style": "fins", "gun_color": "b67_steel_dark", "mg_height": 0.27,
            "crew": [{"at": (0.0, 0.34), "spec": {"pose": "b67_mg_kneel", "attack": "b67_grip",
                                                  "gear": ["b67_moustache"]}},
                     {"at": (0.34, 0.28), "heading": 20,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "hair": "hair_red",
                               "gear": ["b67_binoculars", "b67_moustache"], "moustache": "hair_red"}}]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "red_cross": True,
            "medbag": "b67_khaki_light", "armband": "white",
            "gear": ["b67_medbag", "b67_armband", "b67_canteen", "b67_moustache"]},
        "mortar_crew": {
            "name": "Mortar Crew", "role": "Artillery", "type": "b67_gun", "gun": "mortar",
            "gun_color": "b67_steel_dark", "tube_color": "b67_horizon_dark",
            "crew": [{"at": (0.05, 0.42), "spec": {"pose": "b67_shell", "attack": "b67_drop",
                                                   "shell_color": "b67_steel_dark",
                                                   "gear": ["b67_shell", "b67_moustache"]}}]},
        "trench_runner": {
            "name": "Trench Runner", "role": "Signal support", "pose": "b67_pistol", "pistol_style": "flare",
            "attack": "b67_flare", "map_case": "b67_khaki_light", "hair": "hair_black", "moustache": "hair_black",
            "gear": ["b67_pistol", "b67_map_case", "b67_canteen", "b67_moustache"]},
    },
}
