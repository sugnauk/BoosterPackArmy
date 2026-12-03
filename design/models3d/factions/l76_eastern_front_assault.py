"""L76 Eastern Front Assault (German army, winter 1941-43), a ruined city: rifle squads in
white snow parkas over field grey; sappers with the man-pack flamethrower; snipers in
splinter smocks kneeling with scoped Kar98ks; medics in white smocks with red-cross
armbands; a Panzer III in hasty whitewash over grey; and a Nebelwerfer rocket launcher with
its firing crewman. No boss."""
import kit  # noqa: F401

WINTER = {"skin": "skin", "hair": "hair_brown", "torso": "b67_winter_white", "torso_detail": "tunic",
          "kilt": "b67_winter_white", "skirt_bottom": 0.3, "hem": "b67_winter_white_dark",
          "thigh": "b67_feldgrau", "shin": "black", "boots": "black", "sleeve": "b67_winter_white",
          "forearm": "b67_winter_white", "belt": "black", "buckle": "b67_steel", "helmet": "b67_stahl",
          "helmet_color": "b67_winter_white", "gun_style": "bolt", "webbing": "black", "pouch": "black",
          "body": "b67_winter_white", "body2": "b67_panzer_grey", "gasmask": "b67_feldgrau_dark",
          "grenade_color": "b67_feldgrau_dark", "flag": "b67_winter_white"}

FACTION = {
    "id": "eastern_front_assault", "level": 76, "age": 7, "name": "Eastern Front Assault",
    "style": WINTER,
    "units": {
        "rifle_squads": {
            "name": "Rifle Squads", "role": "Firearms infantry", "pose": "b67_low", "attack": "b67_fire",
            "scarf": "b67_feldgrau_dark", "gear": ["b67_rifle", "b67_webbing", "b67_grenades", "b67_scarf"]},
        "sappers": {
            "name": "Sappers", "role": "Engineer", "pose": "b67_hip", "attack": "b67_flame",
            "torso": "b67_feldgrau", "sleeve": "b67_feldgrau", "forearm": "b67_feldgrau", "kilt": "b67_feldgrau",
            "helmet_color": "b67_feldgrau_dark", "gear": ["b67_flamer", "b67_gasmask"]},
        "snipers": {
            "name": "Snipers", "role": "Firearms infantry", "pose": "b67_kneel_aim", "gun_style": "scope",
            "attack": "b67_fire", "torso": "b67_splinter", "kilt": "b67_splinter", "sleeve": "b67_splinter",
            "forearm": "b67_splinter", "helmet_color": "b67_splinter", "net": "b67_feldgrau_dark",
            "gear": ["b67_rifle", "b67_webbing"]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "red_cross": True,
            "medbag": "b67_feldgrau_dark", "armband": "white", "gear": ["b67_medbag", "b67_armband", "b67_canteen"]},
        "medium_tanks": {
            "name": "Medium Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.35, "W": 0.78,
            "H": 0.22, "n_wheels": 6, "marking": "cross", "exhaust": True, "stowage": "b67_feldgrau_dark",
            "turret": {"size": (0.46, 0.46, 0.18), "y": 0.0, "gun": 0.34, "gun_r": 0.026, "marking": "number"},
            "crew": [{"on": "turret", "at": (0.08, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_side",
                               "helmet_color": "black", "torso": "b67_winter_white", "badge": "eagle",
                               "gear": ["b67_binoculars", "b67_headset", "b67_scarf"], "scarf": "b67_feldgrau"}}]},
        "rocket_artillery": {
            "name": "Rocket Artillery", "role": "Artillery", "type": "b67_gun", "gun": "nebel",
            "gun_color": "b67_panzer_grey", "tube_color": "b67_panzer_grey_dark",
            "crew": [{"at": (0.4, 0.26), "heading": 25,
                      "spec": {"pose": "b67_gunner", "attack": "b67_lanyard", "gear": ["b67_scarf"],
                               "scarf": "b67_feldgrau"}}]},
    },
}
