"""L77 Soviet Red Army (1941-45), an Eastern Front command post: riflemen in the SSh-40 helmet
and gymnastyorka with the Mosin and its spike bayonet, greatcoat roll over the shoulder;
anti-tank riflemen carrying the long PTRD; a Maxim gun on its wheeled Sokolov mount with a
kneeling gunner; signals officers in peaked caps with field telephones; T-34/76 tanks with
cast turrets; and a Katyusha rocket truck. Boss: Joseph Stalin in marshal's tunic, peaked cap
and moustache, pipe in hand, under a red banner with the gold star."""
import kit  # noqa: F401

SOV = {"skin": "skin", "hair": "hair_brown", "torso": "b67_sov_khaki", "torso_detail": "tunic",
       "kilt": "b67_sov_khaki", "skirt_bottom": 0.4, "hem": "b67_sov_khaki_dark", "thigh": "b67_sov_khaki",
       "shin": "black", "boots": "black", "sleeve": "b67_sov_khaki", "forearm": "b67_sov_khaki",
       "belt": "leather", "buckle": "b67_brass", "helmet": "b67_ssh40", "helmet_color": "b67_sov_green",
       "badge": "star", "badge_color": "b67_star_red", "gun_style": "bolt", "webbing": "leather",
       "pouch": "leather", "body": "b67_sov_green", "body2": "b67_sov_green_dark", "flag": "b67_star_red"}

FACTION = {
    "id": "soviet_red_army", "level": 77, "age": 7, "name": "Soviet Red Army",
    "style": SOV,
    "units": {
        "red_army_infantry": {
            "name": "Red Army Infantry", "role": "Firearms infantry", "pose": "b67_port", "attack": "b67_fire",
            "bayonet": True, "bayonet_len": 0.2, "bedroll": "b67_sov_khaki_dark",
            "gear": ["b67_rifle", "b67_bedroll", "b67_canteen", "b67_grenades"], "grenade_color": "b67_sov_green"},
        "anti_tank_riflemen": {
            "name": "Anti-Tank Riflemen", "role": "Anti-tank team", "pose": "b67_kneel_aim", "gun_style": "ptrd",
            "attack": "b67_fire", "helmet": "b67_side", "helmet_color": "b67_sov_khaki", "hair_under": True,
            "gear": ["b67_rifle", "b67_canteen"]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_gun", "gun": "maxim",
            "gun_color": "b67_sov_green", "jacket": "b67_sov_green_dark",
            "crew": [{"at": (0.0, 0.36), "spec": {"pose": "b67_mg_kneel", "attack": "b67_grip"}},
                     {"at": (0.34, 0.24), "heading": 15,
                      "spec": {"pose": "b67_loader", "attack": "b67_lanyard", "box_color": "b67_sov_green_dark",
                               "helmet": "b67_side", "helmet_color": "b67_sov_khaki", "gear": ["b67_ammo_box"]}}]},
        "signals_officers": {
            "name": "Signals Officers", "role": "Signal support", "pose": "b67_signal", "attack": "b67_call",
            "helmet": "b67_peaked", "helmet_color": "b67_sov_khaki", "cap_band": "b67_star_red",
            "badge": "star", "cross_belt": "leather", "wire_color": "b67_sov_green_dark",
            "gear": ["b67_handset", "b67_wire_reel", "b67_cross_belt", "b67_map_case"], "map_case": "leather"},
        "t_34_tanks": {
            "name": "T-34 Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.4, "W": 0.82, "H": 0.22,
            "n_wheels": 5, "wr": 0.085, "marking": "number", "marking_color": "white", "exhaust": True,
            "taper": (0.8, 0.72), "glacis": True, "stowage": "b67_sov_green_dark",
            "turret": {"size": (0.46, 0.44, 0.17), "y": -0.12, "shape": "cast", "gun": 0.48, "gun_r": 0.024,
                       "cupola": False, "marking": "number"},
            "crew": [{"on": "turret", "at": (0.08, 0.06), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_flying",
                               "helmet_color": "black", "goggles": None, "torso": "b67_od_dark",
                               "gear": ["b67_binoculars"]}}]},
        "katyusha_rocket_team": {
            "name": "Katyusha Rocket Team", "role": "Artillery", "type": "b67_wheeled", "style": "rocket",
            "L": 1.4, "W": 0.62, "wr": 0.12, "axles": (-0.45, 0.25, 0.5), "body": "b67_sov_green",
            "rocket_color": "b67_sov_green_dark"},
        "joseph_stalin": {
            "name": "Joseph Stalin", "role": "Featured boss", "boss": True, "pose": "b67_leader", "attack": "command",
            "helmet": "b67_peaked", "helmet_color": "b67_sov_khaki", "cap_band": "b67_star_red", "badge": "star",
            "hair": "hair_grey", "moustache": "hair_grey", "moustache_style": "walrus",
            "torso": "b67_sov_khaki_dark", "kilt": "b67_sov_khaki_dark", "skirt_bottom": 0.34,
            "sleeve": "b67_sov_khaki_dark", "forearm": "b67_sov_khaki_dark", "thigh": "b67_sov_khaki_dark",
            "shin": "black", "torso_trim": "b67_star_red", "boards": "gold",
            "gear": ["b67_moustache", "b67_pipe", "b67_hero_star", "b67_shoulder_boards", "b67_buttons"],
            "button_color": "gold",
            "boss_banner": "b67_star_red", "boss_banner2": "red_dark", "boss_banner_style": "standard",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_red", "glow2": "glow_gold", "boss_ring": "double", "boss_base": "red_dark"},
    },
}
