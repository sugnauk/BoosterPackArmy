"""L72 Nazi German Army (Wehrmacht, 1939-43), a command bunker: field-grey riflemen in the
M35 Stahlhelm with the Kar98k, gas-mask canister and stick grenades; panzergrenadiers in
splinter-pattern smocks firing MP40s from the hip; an MG 42 team (gunner and ammunition
bearer); radio operators with backpack sets; a Panzer IV in panzer grey with its commander
in the cupola; and an Sd.Kfz. 251 halftrack with a shielded MG 42. Boss: the dictator in
peaked cap and field-grey tunic, haranguing from a dais under a dark banner with the
Balkenkreuz. (Deliberately no party insignia: national cross and army eagle only.)"""
import kit  # noqa: F401

FELDGRAU = {"skin": "skin", "hair": "hair_brown", "torso": "b67_feldgrau", "torso_detail": "tunic",
            "kilt": "b67_feldgrau", "skirt_bottom": 0.36, "hem": "b67_feldgrau_dark", "thigh": "b67_feldgrau",
            "shin": "black", "boots": "black", "sleeve": "b67_feldgrau", "forearm": "b67_feldgrau", "belt": "black",
            "buckle": "b67_steel", "helmet": "b67_stahl", "helmet_color": "b67_feldgrau_dark", "gun_style": "bolt",
            "webbing": "black", "pouch": "black", "body": "b67_panzer_grey", "body2": "b67_panzer_grey_dark",
            "gasmask": "b67_feldgrau_dark", "grenade_color": "b67_feldgrau_dark", "flag": "b67_feldgrau"}

FACTION = {
    "id": "nazi_german_army", "level": 72, "age": 7, "name": "Nazi German Army",
    "style": FELDGRAU,
    "units": {
        "regular_infantry": {
            "name": "Regular Infantry", "role": "Firearms infantry", "pose": "b67_low", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_gasmask", "b67_grenades", "b67_canteen"]},
        "panzergrenadiers": {
            "name": "Panzergrenadiers", "role": "Mechanised infantry", "pose": "b67_hip", "gun_style": "mp40",
            "attack": "b67_hipfire", "torso": "b67_splinter", "kilt": "b67_splinter", "sleeve": "b67_splinter",
            "forearm": "b67_splinter", "helmet_color": "b67_splinter", "net": "b67_feldgrau_dark",
            "hair": "b67_straw", "gear": ["b67_rifle", "b67_webbing", "b67_grenades", "b67_gasmask"]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "mg42", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_webbing"]},
                        {"at": (0.28, 0.22), "heading": 10, "pose": "b67_loader", "attack": "b67_lanyard",
                         "box_color": "b67_feldgrau_dark", "helmet": "b67_side", "helmet_color": "b67_feldgrau",
                         "badge": "eagle", "gear": ["b67_ammo_box", "b67_gasmask", "b67_holster"]}]},
        "radio_operators": {
            "name": "Radio Operators", "role": "Signal support", "pose": "b67_signal", "helmet": "b67_side",
            "helmet_color": "b67_feldgrau", "badge": "eagle", "hair_under": True, "attack": "b67_call",
            "radio": "b67_feldgrau_dark", "gear": ["b67_handset", "b67_radio_pack", "b67_headset"]},
        "medium_tanks": {
            "name": "Medium Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.4, "W": 0.78,
            "H": 0.22, "n_wheels": 6, "marking": "cross", "skirts": True, "exhaust": True,
            "stowage": "b67_feldgrau_dark",
            "turret": {"size": (0.46, 0.5, 0.18), "y": 0.0, "bustle": True, "gun": 0.42, "gun_r": 0.026,
                       "marking": "number", "skirt": True},
            "crew": [{"on": "turret", "at": (0.08, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_side",
                               "helmet_color": "black", "torso": "black", "sleeve": "black", "forearm": "black",
                               "badge": "eagle", "gear": ["b67_binoculars", "b67_headset"]}}]},
        "armoured_halftrack": {
            "name": "Armoured Halftrack", "role": "Armoured vehicle", "type": "b67_tracked", "halftrack": True,
            "L": 1.45, "W": 0.66, "H": 0.26, "n_wheels": 4, "open_top": True, "marking": "cross",
            "taper": (0.85, 0.85), "front_wr": 0.11,
            "extra_boxes": [((0, -0.36, 0.62), (0.22, 0.02, 0.12), (0, 0, 0), "b67_panzer_grey_dark")],
            "crew": [{"on": "hull", "at": (0.0, -0.22), "depth": 0.5,
                      "spec": {"pose": "b67_mg_stand", "attack": "b67_grip", "gun_style": "mg42",
                               "gear": ["b67_rifle"], "net": "b67_feldgrau_dark"}},
                     {"on": "hull", "at": (0.12, 0.3), "depth": 0.5,
                      "spec": {"pose": "b67_port", "attack": "b67_fire", "gear": ["b67_rifle"]}}]},
        "adolf_hitler": {
            "name": "Adolf Hitler", "role": "Featured boss", "boss": True, "pose": "b67_orator", "attack": "command",
            "helmet": "b67_peaked", "helmet_color": "b67_feldgrau", "cap_band": "b67_feldgrau_dark",
            "badge": "eagle", "badge_color": "b67_brass", "hair": "hair_black", "moustache": "hair_black",
            "moustache_style": "toothbrush", "torso": "b67_feldgrau", "kilt": "b67_feldgrau", "skirt_bottom": 0.34,
            "belt": "leather_dark", "cross_belt": "leather_dark", "medal_colors": ("black",), "medal_cross": "black",
            "thigh": "black", "shin": "black",
            "gear": ["b67_moustache", "b67_medals", "b67_cross_belt", "b67_buttons"], "button_color": "b67_brass",
            "boss_banner": "black", "boss_banner2": "b67_feldgrau_dark", "boss_banner_style": "standard",
            "boss_emblem": "cross", "boss_emblem_color": "white", "boss_trim": "b67_steel",
            "glow": "glow_red", "glow2": "glow_crimson", "boss_ring": "dais", "boss_base": "stone"},
    },
}
