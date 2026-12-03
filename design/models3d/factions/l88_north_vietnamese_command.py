"""L88 North Vietnamese Command: the People's Army regulars of the jungle headquarters, in
green with pith helmets, chest rigs and AK-47s. Infantry squads, sapper units stripped
to the waist with satchel charges, rifle snipers with scoped SKS, a communications team
(radio operator and field telephone), a two-man rocket team with the B40 and spare
warheads, and a tunnel engineer with pick and lamp. Boss: Ho Chi Minh in his plain
khaki tunic and rubber sandals, white goatee, pointing the way; the red banner with the
gold star and a red-gold glow ring."""
from parts.band_85_100 import uniform

PALETTE_EXTRA = {"b85_nva_green": "#5a7044", "b85_nva_green_dark": "#3a4a2c", "b85_nva_khaki": "#b3a072",
                 "b85_nva_red": "#d1302a", "b85_nva_leaf": "#43802f"}
SHADE_EXTRA = {"b85_nva_green": "b85_nva_green_dark", "b85_nva_green_dark": "black",
               "b85_nva_khaki": "b85_khaki", "b85_nva_red": "red_dark", "b85_nva_leaf": "tunic_green"}
GR = "b85_nva_green"

FACTION = {
    "id": "north_vietnamese_command", "level": 88, "age": 8, "name": "North Vietnamese Command",
    "style": {"skin": "skin_tan", "hair": "hair_black", **uniform(GR), "boots": None, "feet": "b85_rubber",
              "badge": "b85_nva_red", "helmet_color": "b85_nva_green", "webbing": "b85_khaki",
              "flag": "b85_nva_red"},
    "units": {
        "infantry_squads": {
            "name": "Infantry Squads", "role": "Firearms infantry", "pose": "b85_rifle", "helmet": "b85_pith",
            "gun": "ak", "bayonet": True, "gear": ["b85_rifle", "b85_chest_rig", "b85_pack"]},
        "sapper_units": {
            "name": "Sapper Units", "role": "Engineer", "pose": "b85_lob", "helmet": "band", "band": "b85_nva_leaf",
            "torso": "skin_tan", "torso_hi": "skin_tan", "torso_detail": "muscle", "sleeve": None, "forearm": None,
            "thigh": "b85_nva_green_dark", "kilt": "b85_nva_green_dark", "shin": None, "warpaint": "b85_nva_leaf",
            "strap": "b85_khaki", "gear": ["b85_satchel"], "satchel_color": "b85_nva_green_dark"},
        "rifle_snipers": {
            "name": "Rifle Snipers", "role": "Firearms infantry", "pose": "b85_port", "helmet": "b85_boonie",
            "helmet_color": "b85_nva_green_dark", "helmet_leaves": "b85_nva_leaf", "gun": "sks", "scope": True,
            "gear": ["b85_rifle", "b85_webbing"]},
        "communications_teams": {
            "name": "Communications Teams", "role": "Signal support", "type": "b85_team",
            "crew": [{"at": (0.12, 0.0), "pose": "b85_radio", "helmet": "b85_pith", "pistol": "flare",
                      "gear": ["b85_pistol", "b85_handset", "b85_radio_pack"], "attack": "b85_flare"},
                     {"at": (-0.2, 0.12), "pose": "point", "helmet": "b85_pith", "torso": "b85_nva_khaki",
                      "torso_hi": "b85_nva_khaki", "sleeve": "b85_nva_khaki", "forearm": "b85_nva_khaki",
                      "gear": ["b85_handset", "b85_shoulder_boards"], "boards": "b85_nva_red", "attack": "command",
                      "anim_phase": 0.4}]},
        "rocket_teams": {
            "name": "Rocket Teams", "role": "Artillery", "type": "b85_team",
            "crew": [{"at": (0.08, 0.0), "pose": "b85_shoulder", "kneel": "R", "helmet": "b85_pith",
                      "launcher": "b40", "gear": ["b85_launcher"], "attack": "b85_rocket"},
                     {"at": (-0.22, 0.18), "pose": "b85_rifle", "helmet": "b85_boonie", "gun": "ak",
                      "gear": ["b85_rifle", "b85_stakes"], "anim_phase": 0.3}]},
        "tunnel_engineer": {
            "name": "Tunnel Engineer", "role": "Engineer", "pose": "b85_dig", "helmet": "b85_lamp_cap",
            "helmet_color": "b85_nva_green_dark", "rolled": True, "forearm": None, "tool": "pick",
            "gear": ["b85_shovel", "b85_webbing"], "attack": "chop"},
        "ho_chi_minh": {
            "name": "Ho Chi Minh", "role": "Featured boss", "boss": True, "pose": "point", "hair": "hair_grey",
            "goatee": "plume_white", "skin": "skin_tan", **uniform("b85_nva_khaki"), "boots": None, "feet": "b85_rubber",
            "shin": "b85_nva_khaki", "helmet": None, "gear": ["b85_goatee"], "attack": "command",
            "boss_banner": "b85_nva_red", "boss_banner2": "b85_nva_red", "boss_banner_style": "swallow",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_red", "glow2": "glow_gold", "boss_ring": "studded", "boss_base": "b85_nva_green_dark"},
    },
}
