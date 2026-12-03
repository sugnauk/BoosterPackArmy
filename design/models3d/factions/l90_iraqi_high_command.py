"""L90 Iraqi High Command (the desert bunker, 1991): Republican Guard elites in red berets
and flak vests with folding-stock AKs, a two-man anti-tank team dug in behind sandbags,
machine gunners with the PK, bunker signalmen with field telephones and flares, olive
T-55 tanks with their searchlights, and a Strela missile crew aiming at the sky.
Boss: Saddam Hussein in olive uniform and black beret, moustache, gold shoulder boards,
pistol raised; the Iraqi tricolour and a red-gold glow dais (the age climax boss)."""
from parts.band_85_100 import uniform

PALETTE_EXTRA = {"b85_ihc_olive": "#5e6640", "b85_ihc_olive_dark": "#3e442a", "b85_ihc_red": "#c42326",
                 "b85_ihc_green": "#1f7a3a", "b85_ihc_sand": "#bda473", "b85_ihc_sand_dark": "#857148"}
SHADE_EXTRA = {"b85_ihc_olive": "b85_ihc_olive_dark", "b85_ihc_olive_dark": "black", "b85_ihc_red": "red_dark",
               "b85_ihc_green": "tunic_green", "b85_ihc_sand": "b85_ihc_sand_dark", "b85_ihc_sand_dark": "leather_dark"}
OL = "b85_ihc_olive"

FACTION = {
    "id": "iraqi_high_command", "level": 90, "age": 8, "name": "Iraqi High Command",
    "style": {"skin": "skin_tan", "hair": "hair_black", **uniform(OL), "helmet_color": OL, "badge": "gold",
              "webbing": "b85_ihc_olive_dark", "gun_wood": "wood_dark", "flag": "b85_ihc_red"},
    "units": {
        "republican_guard_infantry": {
            "name": "Republican Guard Infantry", "role": "Elite infantry", "pose": "b85_rifle",
            "helmet": "b85_beret", "helmet_color": "b85_ihc_red", "gun": "ak", "gun_wood": "black",
            "gear": ["b85_rifle", "b85_chest_rig", "b85_moustache", "b85_pack"], "bedroll": False,
            "pack": "b85_ihc_olive_dark", "torso": "b85_ihc_olive_dark", "torso_hi": "b85_ihc_olive_dark"},
        "anti_tank_teams": {
            "name": "Anti-Tank Teams", "role": "Anti-tank team", "type": "b85_team",
            "crew": [{"at": (0.08, 0.0), "pose": "b85_shoulder", "kneel": "R", "helmet": "b85_steel",
                      "launcher": "rpg", "gear": ["b85_launcher", "b85_sandbags"], "sandbag": "b85_ihc_sand",
                      "attack": "b85_rocket"},
                     {"at": (-0.26, 0.2), "pose": "b85_lob", "helmet": "b85_steel", "gear": ["b85_grenade",
                                                                                          "b85_moustache"],
                      "anim_phase": 0.3}]},
        "heavy_machine_gunners": {
            "name": "Heavy Machine Gunners", "role": "Machine-gun team", "pose": "b85_rifle", "helmet": "b85_steel",
            "helmet_net": "b85_ihc_olive_dark", "gun": "lmg", "attack": "b85_burst",
            "gear": ["b85_rifle", "b85_webbing", "b85_moustache"]},
        "bunker_signalmen": {
            "name": "Bunker Signalmen", "role": "Signal support", "pose": "b85_radio", "helmet": "b85_steel",
            "pistol": "flare", "radio": "b85_ihc_olive_dark",
            "gear": ["b85_pistol", "b85_handset", "b85_radio_pack", "b85_sandbags"], "sandbag": "b85_ihc_sand",
            "attack": "b85_flare"},
        "armoured_tanks": {
            "name": "Armoured Tanks", "role": "Armoured vehicle", "type": "b85_tank", "tank_style": "t55",
            "body": "b85_ihc_olive", "body2": "b85_ihc_olive_dark"},
        "air_defence_missile_crew": {
            "name": "Air Defence Missile Crew", "role": "Air defence", "pose": "b85_shoulder_up",
            "helmet": "b85_steel", "launcher": "strela", "gear": ["b85_launcher", "b85_moustache", "b85_webbing"],
            "attack": "b85_rocket_up"},
        "saddam_hussein": {
            "name": "Saddam Hussein", "role": "Age climax boss", "boss": True, "pose": "b85_flare",
            "helmet": "b85_beret", "helmet_color": "black", "badge": "gold", "hair": "hair_black",
            "boards": "gold", "gear": ["b85_pistol", "b85_moustache", "b85_shoulder_boards", "b85_webbing"],
            "webbing": "leather_dark", "attack": "b85_flare", "pistol": "pistol", "holster": True,
            "boss_banner": "b85_ihc_red", "boss_banner2": "black", "boss_banner_style": "square",
            "boss_emblem": "star", "boss_emblem_color": "b85_ihc_green", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_red", "boss_ring": "dais", "boss_base": "b85_ihc_olive_dark"},
    },
}
