"""L84 Cuban Revolutionary Front (26th of July Movement, Sierra Maestra 1956-58): bearded
guerrillas in olive fatigues and patrol caps with red-and-black armbands and Garands; rifle
militia in straw hats and white guayabera-style shirts with bolt rifles; a BAR light
machine-gun team; field medics in black berets; mobile rifle teams in a captured jeep with a
pedestal machine gun; and the rebel scout cutting through cane with a machete, rifle slung.
No boss."""
import kit  # noqa: F401

M26 = {"skin": "skin_tan", "hair": "hair_black", "torso": "b67_cuba_olive", "torso_detail": "tunic",
       "kilt": "b67_cuba_olive", "skirt_bottom": 0.44, "hem": "b67_cuba_olive_dark", "thigh": "b67_cuba_olive",
       "shin": "b67_cuba_olive", "boots": "leather_dark", "sleeve": "b67_cuba_olive", "forearm": "b67_cuba_olive",
       "feet": "leather_dark", "belt": "leather", "buckle": "b67_brass", "helmet": "b67_patrol",
       "helmet_color": "b67_cuba_olive", "beard": "hair_black", "beard_style": "full", "gun_style": "garand",
       "webbing": "leather", "pouch": "leather", "armband": "b67_m26_red", "armband_cross": False,
       "body": "b67_cuba_olive", "flag": "b67_m26_red"}

FACTION = {
    "id": "cuban_revolutionary_front", "level": 84, "age": 8, "name": "Cuban Revolutionary Front",
    "style": M26,
    "units": {
        "guerrilla_infantry": {
            "name": "Guerrilla Infantry", "role": "Firearms infantry", "pose": "b67_aim", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_armband", "b67_bandolier", "b67_canteen"], "bandolier": "leather",
            "bandolier_studs": "b67_brass"},
        "rifle_militia": {
            "name": "Rifle Militia", "role": "Firearms infantry", "pose": "b67_port", "attack": "b67_fire",
            "gun_style": "bolt", "helmet": "b67_straw", "helmet_color": "b67_straw", "hat_style": "brim",
            "torso": "b67_shirt", "sleeve": "b67_shirt", "forearm": "skin_tan", "kilt": "b67_shirt",
            "skirt_bottom": 0.4, "thigh": "b67_khaki", "shin": "b67_khaki", "beard": None, "moustache": "hair_black",
            "gear": ["b67_rifle", "b67_armband", "b67_moustache", "b67_canteen"]},
        "light_machine_gunners": {
            "name": "Light Machine Gunners", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "bar", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_armband", "b67_bandolier"], "bandolier": "leather"},
                        {"at": (0.3, 0.2), "heading": 10, "pose": "b67_loader", "attack": "b67_lanyard",
                         "box_color": "b67_cuba_olive_dark", "helmet": "b67_beret", "helmet_color": "black",
                         "beard": "hair_brown", "gear": ["b67_ammo_box", "b67_armband", "b67_holster"]}]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "helmet": "b67_beret",
            "helmet_color": "b67_beret_black", "badge": "b67_m26_red", "armband": "white", "armband_cross": True,
            "beard": None, "moustache": "hair_black", "medbag": "leather",
            "gear": ["b67_medbag", "b67_armband", "b67_moustache", "b67_glasses"]},
        "mobile_rifle_teams": {
            "name": "Mobile Rifle Teams", "role": "Firearms infantry", "type": "b67_wheeled", "style": "jeep",
            "L": 1.0, "W": 0.56, "wr": 0.1, "body": "b67_cuba_olive", "marking": None, "burst": True,
            "crew": [{"at": (-0.12, -0.04), "depth": 0.0, "z": 0.0, "mounted": True,
                      "spec": {"pose": "b67_moto"}},
                     {"at": (0.06, 0.28), "depth": 0.4,
                      "spec": {"pose": "b67_mg_stand", "attack": "b67_grip", "gun_style": "m1919",
                               "gear": ["b67_rifle", "b67_armband"]}}]},
        "rebel_scout": {
            "name": "Rebel Scout", "role": "Scout", "pose": "b67_hold", "attack": "swing", "helmet": "b67_straw",
            "helmet_color": "b67_straw", "hat_style": "brim", "foliage": "green", "gun_dir": (0.3, -0.3, 0.9),
            "gear": ["b67_machete", "b67_back_rifle", "b67_armband", "b67_canteen"], "back_gun": "garand"},
    },
}
