"""L85 Cuban Revolutionary Army: the barbudos of the Sierra Maestra, in olive fatigues and
patrol caps with the red-and-black armband of the 26th of July Movement. Bearded
guerrillas with M1 Garands, blue-shirted militia with carbines, kneeling marksmen with
scoped rifles under foliage, radio organisers with a flare pistol, mobile assault teams
with a light machine gun, a crouching ambush rifleman. Boss: Fidel Castro, cap, beard and
cigar, his scoped rifle at the ready; the 26th of July flag and a red-black glow ring."""
import kit
from parts.band_85_100 import uniform

PALETTE_EXTRA = {
    "b85_cuba_olive": "#61693f", "b85_cuba_olive_dark": "#3e4428", "b85_cuba_shirt": "#4f78a8",
    "b85_cuba_jeans": "#2f4a72", "b85_cuba_red": "#c42a24", "b85_cuba_leaf": "#4d7a2e",
}
SHADE_EXTRA = {"b85_cuba_olive": "b85_cuba_olive_dark", "b85_cuba_olive_dark": "black",
               "b85_cuba_shirt": "b85_cuba_jeans", "b85_cuba_jeans": "black", "b85_cuba_red": "red_dark",
               "b85_cuba_leaf": "tunic_green"}

OL = "b85_cuba_olive"
ARM = {"armband": "b85_cuba_red", "armband2": "black"}

FACTION = {
    "id": "cuban_revolutionary_army", "level": 85, "age": 8, "name": "Cuban Revolutionary Army",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, **uniform(OL), **ARM,
              "gun_wood": "wood", "webbing": "b85_canvas", "flag": "b85_cuba_red"},
    "units": {
        "guerrilla_fighters": {
            "name": "Guerrilla Fighters", "role": "Firearms infantry", "pose": "b85_rifle",
            "helmet": "b85_patrol_cap", "helmet_color": OL, "beard": "hair_black", "beard_style": "full",
            "gun": "garand", "gear": ["b85_rifle", "b85_webbing", "b85_armband", "b85_pack"]},
        "rifle_militia": {
            "name": "Rifle Militia", "role": "Firearms infantry", "pose": "b85_port",
            **uniform("b85_cuba_jeans", shirt="b85_cuba_shirt", rolled=True), "skin": "skin",
            "helmet": "b85_beret", "helmet_color": OL, "badge": "b85_cuba_red", "hair": "hair_brown",
            "gun": "carbine", "gear": ["b85_rifle", "b85_armband"]},
        "marksmen": {
            "name": "Marksmen", "role": "Firearms infantry", "pose": "b85_kneel_rifle", "kneel": "R",
            "helmet": "b85_boonie", "helmet_color": OL, "helmet_leaves": "b85_cuba_leaf", "beard": "hair_brown",
            "gun": "sniper", "gear": ["b85_rifle", "b85_webbing"]},
        "radio_organisers": {
            "name": "Radio Organisers", "role": "Signal support", "pose": "b85_radio",
            "helmet": "b85_patrol_cap", "helmet_color": OL, "pistol": "flare", "skin": "skin",
            "gear": ["b85_pistol", "b85_handset", "b85_radio_pack", "b85_armband"], "attack": "b85_flare"},
        "mobile_assault_teams": {
            "name": "Mobile Assault Teams", "role": "Shock infantry", "pose": "b85_rifle",
            "helmet": "band", "band": "b85_cuba_red", "hair": "hair_black", "beard": "hair_black",
            "rolled": True, "forearm": None, "torso": "b85_cuba_olive_dark", "torso_hi": "b85_cuba_olive_dark",
            "gun": "lmg", "attack": "b85_burst", "gear": ["b85_rifle", "b85_chest_rig", "b85_armband"],
            "webbing": "b85_cuba_olive_dark"},
        "ambush_rifleman": {
            "name": "Ambush Rifleman", "role": "Skirmisher", "pose": "b85_rifle", "crouch": 0.07,
            "helmet": "b85_boonie", "helmet_color": "b85_cuba_leaf", "helmet_leaves": "b85_cuba_leaf",
            "pack_leaves": "b85_cuba_leaf", "bedroll": False, "gun": "fal", "gun_wood": "black",
            "gear": ["b85_rifle", "b85_pack", "b85_webbing"]},
        "fidel_castro": {
            "name": "Fidel Castro", "role": "Featured boss", "boss": True, "pose": "b85_port",
            "helmet": "b85_patrol_cap", "helmet_color": OL, "beard": "hair_black", "beard_style": "full",
            "skin": "skin", "gun": "sniper", "gun_wood": "wood_dark",
            "gear": ["b85_rifle", "b85_cigar", "b85_webbing", "b85_armband"],
            "boss_banner": "b85_cuba_red", "boss_banner2": "black", "boss_banner_style": "square",
            "boss_emblem": "star", "boss_emblem_color": "white", "boss_trim": "gold",
            "glow": "glow_crimson", "glow2": "glow_red", "boss_ring": "double", "boss_base": "b85_cuba_olive_dark"},
    },
}
