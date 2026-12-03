"""L89 Iraqi Republican Guard (the Gulf war, desert highway): olive fatigues, Soviet-pattern
steel helmets, the Guard's red triangle, AKMs. Infantry sections, anti-tank teams with the
RPG-7, a two-man heavy machine-gun team with a DShK on its tripod, radio crews, T-72
'Asad Babil' main battle tanks in desert sand, and a ZU-23-2 air-defence truck."""
from parts.band_85_100 import uniform

PALETTE_EXTRA = {"b85_rg_olive": "#66683f", "b85_rg_olive_dark": "#43452a", "b85_rg_red": "#c8282a",
                 "b85_rg_sand": "#c9ae78", "b85_rg_sand_dark": "#8f7a50"}
SHADE_EXTRA = {"b85_rg_olive": "b85_rg_olive_dark", "b85_rg_olive_dark": "black", "b85_rg_red": "red_dark",
               "b85_rg_sand": "b85_rg_sand_dark", "b85_rg_sand_dark": "leather_dark"}
OL = "b85_rg_olive"

FACTION = {
    "id": "iraqi_republican_guard", "level": 89, "age": 8, "name": "Iraqi Republican Guard",
    "style": {"skin": "skin_tan", "hair": "hair_black", **uniform(OL), "helmet_color": OL, "badge": "b85_rg_red",
              "armband": "b85_rg_red", "armband2": "b85_rg_red", "webbing": "b85_rg_sand_dark",
              "gun_wood": "wood_dark", "flag": "b85_rg_red"},
    "units": {
        "infantry_sections": {
            "name": "Infantry Sections", "role": "Firearms infantry", "pose": "b85_rifle", "helmet": "b85_steel",
            "gun": "ak", "gear": ["b85_rifle", "b85_chest_rig", "b85_armband", "b85_moustache"],
            "webbing": "b85_rg_olive_dark"},
        "anti_tank_teams": {
            "name": "Anti-Tank Teams", "role": "Anti-tank team", "pose": "b85_shoulder", "helmet": "b85_steel",
            "helmet_net": "b85_rg_olive_dark", "launcher": "rpg", "gear": ["b85_launcher", "b85_moustache", "b85_pack"],
            "bedroll": False, "pack": "b85_rg_olive_dark", "attack": "b85_rocket"},
        "heavy_machine_gunners": {
            "name": "Heavy Machine Gunners", "role": "Machine-gun team", "type": "b85_team",
            "crew": [{"at": (0.0, 0.08), "pose": "b85_hmg", "kneel": "R", "helmet": "b85_steel",
                      "gear": ["b85_hmg", "b85_sandbags"], "sandbag": "b85_rg_sand"},
                     {"at": (-0.3, 0.22), "pose": "b85_rifle", "helmet": "b85_beret", "helmet_color": "b85_rg_red",
                      "gun": "ak", "gear": ["b85_rifle", "b85_moustache", "b85_webbing"], "anim_phase": 0.35}]},
        "radio_crews": {
            "name": "Radio Crews", "role": "Signal support", "pose": "b85_radio", "helmet": "b85_beret",
            "helmet_color": OL, "pistol": "flare", "radio": "b85_rg_olive_dark",
            "gear": ["b85_pistol", "b85_handset", "b85_radio_pack", "b85_moustache", "b85_armband"],
            "attack": "b85_flare"},
        "main_battle_tanks": {
            "name": "Main Battle Tanks", "role": "Armoured vehicle", "type": "b85_tank", "tank_style": "t72",
            "body": "b85_rg_sand", "body2": "b85_rg_sand_dark"},
        "air_defence_truck": {
            "name": "Air Defence Truck", "role": "Air defence", "type": "b85_truck", "body": "b85_rg_sand",
            "body2": "b85_rg_sand_dark", "gun_body": OL},
    },
}
