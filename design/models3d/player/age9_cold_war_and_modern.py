"""The player's Age IX troops (Cold War and Modern, design/roster/player_roster.py, docs/tactical_design_v2.md §6.6):
15 models in the house look (parts/player.py, parts/player_modern.py). Fatigues in slate with the house colour on
helmet bands, armbands and berets, the house plaque on helmets and chests; vehicles in slate and sand with
house-colour stripes, the plaque on hull and turret sides and the house pennant on an aerial. No national insignia.
"""
from parts.player import troop, dress
from parts.band_85_100 import uniform

ARM = ("armband", "hat_plate")
FATIGUES = {"skin": "skin", "hair": "hair_brown", **uniform("pb_slate", boots="black"), "helmet": "b67_m1",
            "helmet_color": "pb_slate_dark", "helmet_band": "player_pri", "badge": None, "gun": "ak",
            "webbing": "pb_slate_dark", "pack": "pb_slate_dark", "gun_metal": "b85_gunmetal", "body": "pb_slate",
            "hat_plate_at": (0, -0.135, 0.955), "hat_plate_size": 0.75, "buckle": "player_metal"}
BERET = {"helmet": "b85_beret", "helmet_color": "player_pri", "helmet_band": None, "badge": "player_metal",
         "hat_plate_at": (0.05, -0.125, 0.93), "hat_plate_size": 0.5}


def man(**spec):
    return dress(spec, house=spec.pop("house", ARM), tuft=False)


def side(x, y, z, bone="hull", s=0.06):
    return [((x, y, z), (1, 0, 0), s, bone), ((-x, y, z), (-1, 0, 0), s, bone)]


FACTION = {
    "id": "player_age9", "level": 0, "age": 9, "player": True, "name": "Your Army: Cold War and Modern",
    "style": FATIGUES,
    "units": {
        "mech_infantry": {  # infantry with assault rifles beside their carrier
            "name": "Mechanised Infantry", "role": "Heavy infantry", "type": "pb_house", "base": "b67_tracked",
            "L": 1.3, "W": 0.72, "H": 0.3, "wr": 0.065, "n_wheels": 6, "taper": (0.82, 0.9), "body": "pb_slate",
            "exhaust": True, "glacis": True, "sup_l": 0.95,
            "turret": {"size": (0.26, 0.3, 0.1), "y": -0.12, "shape": "box", "gun": 0.4, "gun_r": 0.012,
                       "cupola": False},
            "crew": [{"on": "hull", "at": (0.55, -0.05), "depth": 0.475,
                      "spec": man(pose="b85_rifle", gear=["b85_rifle", "b85_chest_rig"])},
                     {"on": "hull", "at": (0.6, 0.38), "depth": 0.475,
                      "spec": man(pose="b85_kneel_rifle", kneel="R", gear=["b85_rifle", "b85_pack"],
                                  anim_phase=0.3)}],
            "plaques": side(0.3, 0.15, 0.33),
            "stripes": [((0.302, -0.15, 0.4), (0.006, 0.6, 0.035), "hull"), ((-0.302, -0.15, 0.4), (0.006, 0.6, 0.035), "hull")],
            "flag": ((-0.22, 0.45, 0.47), 0.5, "hull", 0.6)},
        "riflemen": troop(  # modern helmet, plate carrier, assault rifle
            "Riflemen", "Firearms infantry", house=ARM, tuft=False, pose="b85_rifle", attack="b85_burst",
            gear=["b85_rifle", "b85_chest_rig", "b85_pack"], bedroll=False, plate=True),
        "rpg_team": {  # rocket launcher and a loader with spare rockets
            "name": "Rocket Team", "role": "Spearmen", "type": "pb_house", "base": "b85_team",
            "crew": [man(at=(0.08, 0.0), pose="b85_shoulder", kneel="R", launcher="rpg", attack="b85_rocket",
                         gear=["b85_launcher", "b85_chest_rig"]),
                     man(at=(-0.26, 0.2), pose="b85_rifle", gun="carbine", anim_phase=0.3,
                         gear=["b85_rifle", "b85_pack"], pack="pb_drab", bedroll=False)],
            "crates": [((-0.05, 0.38), 25)]},
        "sniper": troop(  # ghillie suit and a long scoped rifle
            "Sniper", "Skirmishers", house=("armband",), tuft=False, pose="b85_kneel_rifle", kneel="R",
            gun="sniper", helmet="b85_boonie", helmet_color="pb_ghillie", attack="b85_fire",
            gear=["b85_rifle", "pb_ghillie"], torso="pb_ghillie", sleeve="pb_ghillie2", thigh="pb_ghillie2"),
        "special_forces": troop(  # night camouflage, goggles, suppressed carbines
            "Special Forces", "Elite infantry", house=("armband",), tuft=False, pose="b85_rifle", gun="carbine",
            attack="b85_burst", **{**uniform("pb_night", boots="black"), "helmet_color": "pb_night_dark",
                                   "webbing": "black"},
            skin="pb_facepaint", gear=["b85_rifle", "b85_chest_rig", "pb_nvg"], helmet_band="player_pri"),
        "attack_helicopter": {  # gunship with stub wings and rocket pods
            "name": "Attack Helicopter", "role": "Light cavalry", "type": "pb_gunship", "body": "pb_slate"},
        "mlrs": {  # truck with a forty-tube launcher
            "name": "Rocket Launcher Truck", "role": "Artillery", "type": "pb_launcher_truck", "launcher": "pod",
            "body": "pb_slate"},
        "mbt": {  # low modern tank with a long gun and reactive armour
            "name": "Main Battle Tank", "role": "Heavy cavalry", "type": "pb_house", "base": "b85_tank",
            "tank_style": "t72", "body": "pb_sand", "body2": "pb_sand_dark", "gun_color": "pb_sand_dark",
            "tank": {"L": 1.12, "W": 0.64, "H": 0.14, "z": 0.24, "wheels": 7, "r": 0.06, "turret": "angular",
                     "tw": 0.54, "tl": 0.58, "th": 0.13, "gun": 0.98, "gr": 0.02, "drums": False, "skirt": True,
                     "cupola": True},
            # reactive-armour bricks along the skirts and on the turret cheeks
            "boxes": [((sx * 0.29, -0.45 + 0.13 * i, 0.255), (0.03, 0.11, 0.07), "pb_sand_dark", "hull")
                      for sx in (-1, 1) for i in range(7)]
            + [((sx * 0.17, -0.27, 0.385), (0.16, 0.06, 0.05), "pb_sand_dark", "turret") for sx in (-1, 1)],
            "plaques": side(0.262, 0.1, 0.385, "turret", 0.055),
            "stripes": [((0, 0.04, 0.45), (0.3, 0.3, 0.012), "turret"), ((0, -0.56, 0.3), (0.4, 0.03, 0.03), "hull")],
            "flag": ((0.16, 0.22, 0.44), 0.42, "turret", 0.6)},
        "guerrilla": troop(  # fighters in house berets and sandals with rifles (not the enemy's pith helmet)
            "Guerrillas", "Light infantry", house=("sash",), tuft=False, pose="b85_rifle", gun="sks",
            helmet="b85_beret", helmet_color="player_pri", helmet_band=None, badge="player_metal", torso="pb_drab", torso_hi="pb_drab",
            sleeve="pb_drab", forearm=None, kilt="pb_drab_dark", thigh="pb_drab_dark", shin="pb_drab_dark",
            boots=None, feet="b85_rubber", sash_color="player_pri", gear=["b85_rifle", "b85_scarf"],
            scarf="player_pri"),
        "shield_squad": troop(  # black ballistic shields and helmets
            "Shield Squad", "Shield infantry", house=("armband",), tuft=False, pose="b85_pistol", attack="b85_pistol",
            helmet="b85_visor", helmet_color="pb_shield_black", visor="b67_glass", closed_helmets=("b85_visor",),
            **{**uniform("pb_night", boots="black")}, pistol="pistol", busy_L=True,
            gear=["b85_pistol", "pb_riot_shield", "b85_chest_rig"], webbing="black"),
        "combat_medics": troop(  # medics with a stretcher and red-cross helmets
            "Combat Medics", "Support", house=("armband", "badge"), tuft=False, pose="b85_rifle", red_cross=True,
            gun="carbine", medbag="pb_drab", badge_at=(0.06, -0.1, 0.6), stretcher="pb_drab",
            gear=["b85_aidpack", "b85_medbag", "pb_stretcher_back"]),
        "mine_engineers": troop(  # engineers with mine detectors and a minelayer
            "Mine Engineers", "Engineers", house=ARM, tuft=False, pose="b67_hold", attack="b67_sweep",
            gear=["b67_detector", "b85_chest_rig", "b67_headset", "b85_pack"], bedroll=False,
            crates=[((0.35, 0.3), 20)]),
        "recon_jeeps": {  # light four-wheel drive with a mounted gun
            "name": "Recon Jeeps", "role": "Light cavalry", "type": "pb_house", "base": "b67_wheeled",
            "style": "jeep", "L": 1.0, "W": 0.56, "wr": 0.1, "body": "pb_sand", "burst": True,
            "crew": [{"at": (-0.12, -0.04), "depth": 0.0, "z": 0.0, "mounted": True, "spec": man(pose="b67_moto")},
                     {"at": (0.06, 0.28), "depth": 0.4,
                      "spec": man(pose="b67_mg_stand", attack="b67_grip", gun_style="m1919", gear=["b67_rifle"])}],
            "plaques": side(0.285, -0.3, 0.24, "hull", 0.05),
            "stripes": [((0, -0.45, 0.3), (0.5, 0.012, 0.03), "hull")],
            "flag": ((-0.22, 0.42, 0.3), 0.55, "hull", 0.55)},
        "republican_guard": {  # the house guard: red berets, an armoured car and a heavy machine gun
            "name": "House Guard", "role": "Royal guard", "type": "pb_house", "base": "b67_wheeled",
            "style": "car", "L": 1.3, "W": 0.66, "wr": 0.11, "axles": (-0.42, -0.14, 0.14, 0.42), "body": "pb_slate",
            "turret": {"size": (0.34, 0.36, 0.13), "shape": "box", "gun": 0.34, "gun_r": 0.016, "mg": True,
                       "cupola": False},
            "crew": [{"on": "turret", "at": (0.0, 0.14), "z": 0.0, "depth": 0.2,
                      "spec": man(pose="b67_mg_stand", attack="b67_grip", gun_style="m1919", gear=["b67_rifle"],
                                  **BERET)}],
            "plaques": side(0.335, 0.05, 0.3, "hull", 0.06),
            "stripes": [((0.336, 0.0, 0.37), (0.006, 1.0, 0.03), "hull"), ((-0.336, 0.0, 0.37), (0.006, 1.0, 0.03), "hull")],
            "flag": ((-0.22, 0.5, 0.42), 0.5, "hull", 0.6)},
        "cruise_missile": {  # truck-mounted launcher with two long missiles
            "name": "Cruise Missile Launcher", "role": "Artillery", "type": "pb_launcher_truck",
            "launcher": "missiles", "body": "pb_slate"},
    },
}
