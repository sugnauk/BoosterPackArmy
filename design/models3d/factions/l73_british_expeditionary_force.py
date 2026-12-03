"""L73 British Expeditionary Force (1939-40), continental hedgerows: battledress riflemen in
Brodie helmets and 37-pattern webbing with the SMLE; bayonet infantry going in with the steel;
a Bren gun team (gunner on the hip, No. 2 with the spare magazines); RAMC field medics; a
2-pounder anti-tank gun with its crew; and the Universal Carrier with its Bren gunner. No boss."""
import kit  # noqa: F401

BD = {"skin": "skin", "hair": "hair_brown", "torso": "b67_khaki", "torso_detail": "tunic", "kilt": "b67_khaki",
      "skirt_bottom": 0.44, "hem": "b67_khaki_dark", "thigh": "b67_khaki", "shin": "b67_khaki",
      "leg_wraps": "b67_webbing", "sleeve": "b67_khaki", "forearm": "b67_khaki", "feet": "black",
      "foot_skin": "black", "belt": "b67_webbing", "buckle": "b67_brass", "helmet": "b67_brodie",
      "helmet_color": "b67_brit_green", "gun_style": "bolt", "webbing": "b67_webbing", "pouch": "b67_webbing",
      "body": "b67_brit_green", "body2": "b67_brit_earth", "net": "b67_khaki_dark", "flag": "b67_khaki"}

FACTION = {
    "id": "british_expeditionary_force", "level": 73, "age": 7, "name": "British Expeditionary Force",
    "style": BD,
    "units": {
        "rifle_sections": {
            "name": "Rifle Sections", "role": "Firearms infantry", "pose": "b67_aim", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_pack", "b67_canteen", "b67_gasmask"],
            "pack": "b67_webbing", "gasmask": "b67_khaki_dark"},
        "bayonet_infantry": {
            "name": "Bayonet Infantry", "role": "Melee infantry", "pose": "b67_charge", "bayonet": True,
            "muzzle_flash": False, "attack": "b67_bayonet", "hair": "hair_red", "moustache": "hair_red",
            "gear": ["b67_rifle", "b67_webbing", "b67_moustache", "b67_canteen"]},
        "bren_gun_teams": {
            "name": "Bren Gun Teams", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "bren", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_webbing"]},
                        {"at": (0.3, 0.2), "heading": 10, "pose": "b67_loader", "attack": "b67_lanyard",
                         "box_color": "b67_khaki_dark", "hair": "hair_black",
                         "gear": ["b67_ammo_box", "b67_webbing", "b67_back_rifle"]}]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "red_cross": True,
            "medbag": "b67_webbing", "armband": "white", "helmet_color": "b67_khaki",
            "gear": ["b67_medbag", "b67_armband", "b67_canteen"]},
        "anti_tank_crews": {
            "name": "Anti-Tank Crews", "role": "Anti-tank team", "type": "b67_gun", "gun": "at",
            "gun_color": "b67_brit_green",
            "crew": [{"at": (0.34, 0.24), "heading": 15,
                      "spec": {"pose": "b67_gunner", "attack": "b67_lanyard", "gear": ["b67_webbing"]}},
                     {"at": (-0.34, 0.3), "heading": -15,
                      "spec": {"pose": "b67_shell", "attack": "b67_drop", "shell_color": "b67_brass",
                               "gear": ["b67_shell"]}}]},
        "universal_carrier": {
            "name": "Universal Carrier", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.15, "W": 0.7,
            "H": 0.2, "n_wheels": 3, "open_top": True, "marking": "number", "taper": (0.92, 0.9),
            "stowage": "b67_khaki_dark",
            "crew": [{"on": "hull", "at": (-0.12, -0.25), "depth": 0.48,
                      "spec": {"pose": "b67_mg_stand", "attack": "b67_grip", "gun_style": "bren",
                               "gear": ["b67_rifle"]}},
                     {"on": "hull", "at": (0.15, -0.2), "depth": 0.5,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_beret",
                               "helmet_color": "b67_beret_black", "gear": ["b67_binoculars"]}}]},
    },
}
