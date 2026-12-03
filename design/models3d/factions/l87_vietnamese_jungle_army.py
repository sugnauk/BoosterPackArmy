"""L87 Vietnamese Jungle Army (the Vietnam war in the highlands): green-uniformed regulars
and black-clad guerrillas with chequered kramas, pith helmets under foliage nets, AK-47s.
Infantry squads, bamboo trap teams with bundles of sharpened stakes, kneeling snipers with
scoped Mosins, signal scouts with radio packs and flare pistols, a two-man mortar team, and
the tunnel runner in black with a pistol and a conical hat."""
from parts.band_85_100 import uniform

PALETTE_EXTRA = {"b85_vj_green": "#55693c", "b85_vj_green_dark": "#38462a", "b85_vj_black": "#2a2a2e",
                 "b85_vj_leaf": "#3f7a2c", "b85_vj_red": "#c62e2a"}
SHADE_EXTRA = {"b85_vj_green": "b85_vj_green_dark", "b85_vj_green_dark": "black", "b85_vj_black": "black",
               "b85_vj_leaf": "tunic_green", "b85_vj_red": "red_dark"}
GR, BK = "b85_vj_green", "b85_vj_black"
SANDALS = {"boots": None, "feet": "b85_rubber", "shin": None}

FACTION = {
    "id": "vietnamese_jungle_army", "level": 87, "age": 8, "name": "Vietnamese Jungle Army",
    "style": {"skin": "skin_tan", "hair": "hair_black", **uniform(GR), "boots": None, "feet": "b85_rubber",
              "badge": "b85_vj_red", "helmet_color": GR, "webbing": "b85_canvas", "flag": "b85_vj_red",
              "gun_wood": "wood"},
    "units": {
        "infantry_squads": {
            "name": "Infantry Squads", "role": "Firearms infantry", "pose": "b85_rifle", "helmet": "b85_pith",
            "helmet_net": "b85_vj_leaf", "gun": "ak", "gear": ["b85_rifle", "b85_chest_rig", "b85_pack"],
            "pack_leaves": "b85_vj_leaf"},
        "bamboo_trap_teams": {
            "name": "Bamboo Trap Teams", "role": "Trap specialist", "pose": "spear_ready", **uniform(BK, rolled=True),
            "boots": None, "feet": "b85_rubber", "helmet": "b85_nonla", "scarf": "white", "scarf2": "b85_vj_red",
            "spear_len": 1.2, "shaft": "b85_bamboo", "spear_tip": "b85_bamboo_dark", "spear_head_style": "long",
            "sauroter": None, "gear": ["spear", "b85_stakes", "b85_scarf"], "attack": "thrust_low"},
        "snipers": {
            "name": "Snipers", "role": "Firearms infantry", "pose": "b85_kneel_rifle", "kneel": "R",
            "helmet": "b85_boonie", "helmet_color": "b85_vj_green_dark", "helmet_leaves": "b85_vj_leaf",
            "gun": "sniper", "gear": ["b85_rifle", "b85_webbing"]},
        "signal_scouts": {
            "name": "Signal Scouts", "role": "Signal support", "pose": "b85_radio", "helmet": "b85_pith",
            "helmet_net": "b85_vj_leaf", "pistol": "flare", "gear": ["b85_pistol", "b85_handset", "b85_radio_pack"],
            "attack": "b85_flare"},
        "mortar_teams": {
            "name": "Mortar Teams", "role": "Artillery", "type": "b85_team",
            "crew": [{"at": (0.1, 0.0), "pose": "b85_mortar", "kneel": "R", "helmet": "b85_pith",
                      "helmet_net": "b85_vj_leaf", "gear": ["b85_mortar"], "tube_color": "b85_gunmetal"},
                     {"at": (-0.24, 0.14), "pose": "b85_lob", "helmet": "band", "band": "b85_vj_red",
                      **uniform(BK, rolled=True), "boots": None, "feet": "b85_rubber",
                      "gear": ["b85_grenade", "b85_scarf"], "scarf": "white", "scarf2": BK}]},
        "tunnel_runner": {
            "name": "Tunnel Runner", "role": "Signal support", "pose": "b85_pistol", "crouch": 0.08,
            **uniform(BK, rolled=True), "boots": None, "feet": "b85_rubber", "helmet": "b85_nonla",
            "scarf": "white", "scarf2": BK, "gear": ["b85_pistol", "b85_scarf"]},
    },
}
