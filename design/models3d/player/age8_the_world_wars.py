"""The player's Age VIII troops (The World Wars, design/roster/player_roster.py, docs/tactical_design_v2.md §6.6): 15
models in the house look (parts/player.py, parts/player_modern.py). The house field uniform is slate grey with the
house colour on the helmet band, the collar and an armband, the house plaque on the helmet front; tank crews wear
house berets. Vehicles, guns and aircraft are slate with house-colour stripes and wingtips, the plaque where a
nation's cross, star or roundel would be, and the house pennant on an aerial. No national insignia anywhere.
"""
from parts.player import troop, dress

ARM = ("armband", "hat_plate")
UNIFORM = {"skin": "skin", "hair": "hair_brown", "torso": "pb_slate", "torso_detail": "tunic", "kilt": "pb_slate",
           "skirt_bottom": 0.36, "hem": "pb_slate_dark", "thigh": "pb_slate", "shin": "leather_dark",
           "boots": "black", "sleeve": "pb_slate", "forearm": "pb_slate", "belt": "leather_dark",
           "buckle": "player_metal", "helmet": "b67_adrian", "helmet_color": "pb_slate_dark",
           "helmet_band": "player_pri", "badge": None, "gun_style": "bolt", "webbing": "leather",
           "pouch": "leather", "collar": "player_pri", "gasmask": "pb_slate_dark", "body": "pb_slate",
           "hat_plate_at": (0, -0.135, 0.955), "hat_plate_size": 0.8}
BERET = {"helmet": "b67_beret", "helmet_color": "player_pri", "helmet_band": None, "hat_plate_at": (0.04, -0.12, 0.95),
         "hat_plate_size": 0.6}


def man(**spec):
    """A crewman or team member in the house look (armband and helmet plate, no plume)."""
    return dress(spec, house=spec.pop("house", ARM), tuft=False)


def plq(x, y, z, sx, bone="hull", s=0.06):
    return ((sx * x, y, z), (sx, 0, 0), s, bone)


FACTION = {
    "id": "player_age8", "level": 0, "age": 8, "player": True, "name": "Your Army: The World Wars",
    "style": UNIFORM,
    "units": {
        "rifle_squad": troop(  # steel helmet, bolt-action rifle, webbing
            "Rifle Squad", "Light infantry", house=ARM, tuft=False, pose="b67_port", attack="b67_fire",
            gear=["b67_rifle", "b67_webbing", "b67_canteen", "b67_pack"]),
        "field_medic": troop(  # the house armband and a medical satchel with the red cross
            "Field Medic", "Support", house=("armband", "badge"), tuft=False, pose="b67_medic", red_cross=True,
            medbag="pb_drab", strap="leather", badge_at=(0.06, -0.1, 0.6),
            gear=["b67_medbag", "b67_canteen", "pb_stretcher_back"]),
        "mg_team": {  # water-cooled machine gun on a tripod, two-man crew, ammunition crates and the pennant
            "name": "Machine-Gun Team", "role": "Firearms infantry", "type": "pb_house", "base": "b67_gun",
            "gun": "tripod", "mg_style": "jacket", "gun_color": "pb_slate_dark", "jacket": "pb_slate",
            "mg_height": 0.27,
            "crew": [{"at": (0.0, 0.34), "spec": man(pose="b67_mg_kneel", attack="b67_grip")},
                     {"at": (-0.34, 0.26), "heading": -15,
                      "spec": man(pose="b67_loader", attack="b67_lanyard", box_color="pb_drab",
                                  gear=["b67_ammo_box"])}],
            "crates": [((0.34, 0.3), 20), ((0.38, 0.45), -10)], "flag": ((0.3, 0.55, 0.0), 0.75, "root", 0.65)},
        "at_team": {  # anti-tank rifle crew in helmet netting
            "name": "Anti-Tank Team", "role": "Spearmen", "type": "pb_house", "base": "b67_crew",
            "members": [man(at=(-0.16, 0.0), pose="b67_kneel_aim", gun_style="boys", attack="b67_fire",
                            net="pb_drab", gear=["b67_rifle"]),
                        man(at=(0.28, 0.2), heading=10, pose="b67_observer", attack="b67_spot", net="pb_drab",
                            gear=["b67_binoculars", "b67_back_rifle"])]},
        "combat_engineers": troop(  # wire cutters, shovel and satchel charges
            "Combat Engineers", "Engineers", house=ARM, tuft=False, pose="b67_throw", attack="throw",
            satchel="pb_drab", gear=["b67_satchel", "b67_wire_reel", "b67_webbing", "pb_stretcher_back"],
            stretcher="pb_drab"),
        "stormtroopers": troop(  # steel helmet, carbine and stick grenades
            "Stormtroopers", "Elite infantry", house=ARM, tuft=False, pose="b67_throw", attack="throw",
            grenade_style="stick", grenade_color="wood", helmet="b67_stahl", net=None,
            gear=["b67_grenade", "b67_grenades", "b67_back_rifle", "b67_gasmask"], back_gun="carbine"),
        "howitzer": {  # heavy howitzer in a sandbag ring
            "name": "Heavy Howitzer", "role": "Artillery", "type": "pb_house", "base": "b67_gun",
            "gun": "howitzer", "gun_color": "pb_slate", "tube_color": "pb_slate_dark", "shield": True,
            "crew": [{"at": (0.38, 0.26), "heading": 20, "spec": man(pose="b67_shell", attack="b67_drop",
                                                                    shell_color="b67_brass", gear=["b67_shell"])},
                     {"at": (-0.36, 0.3), "heading": -20, "spec": man(pose="b67_gunner", attack="b67_lanyard")}],
            "sandbags": ((0, 0.12), 0.62, 11, 80), "flag": ((-0.5, 0.45, 0.0), 0.8, "root", 0.65),
            "plaques": [((0.0, -0.08, 0.32), (0, -1, 0), 0.06, "carriage")]},
        "medium_tank": {  # riveted medium tank with a short turret gun
            "name": "Medium Tank", "role": "Heavy cavalry", "type": "pb_house", "base": "b67_tracked",
            "L": 1.3, "W": 0.76, "H": 0.24, "wr": 0.075, "n_wheels": 6, "taper": (0.9, 0.86), "hull_front": True,
            "exhaust": True, "stowage": "pb_drab",
            "turret": {"size": (0.42, 0.42, 0.17), "y": 0.06, "shape": "round", "gun": 0.26, "gun_r": 0.03,
                       "cupola": True},
            # the riveted hull's sponson with its own short gun on the right
            "extra_boxes": [((-0.4, -0.2, 0.3), (0.12, 0.36, 0.16), (0, 0, 0), None),
                            ((-0.4, -0.2, 0.385), (0.13, 0.37, 0.02), (0, 0, 0), "pb_slate_dark")],
            "extra_cyls": [((-0.44, -0.36, 0.31), (-0.44, -0.55, 0.31), 0.022, "b67_gunmetal")],
            "crew": [{"on": "turret", "at": (0.08, 0.1), "depth": 0.68,
                      "spec": man(pose="b67_observer", attack="b67_spot", **BERET, gear=["b67_binoculars"])}],
            "plaques": [plq(0.345, 0.1, 0.305, 1), plq(0.345, 0.1, 0.305, -1),
                        plq(0.2, 0.06, 0.505, 1, "turret", 0.05), plq(0.2, 0.06, 0.505, -1, "turret", 0.05)],
            "stripes": [((0, 0.06, 0.445), (0.43, 0.43, 0.03), "turret"), ((0, -0.5, 0.33), (0.6, 0.03, 0.03), "hull")],
            "flag": ((-0.14, 0.18, 0.6), 0.42, "turret", 0.6)},
        "bren_gun": {  # two-man team with a light machine gun and spare magazines
            "name": "Light Machine-Gun Team", "role": "Skirmishers", "type": "pb_house", "base": "b67_crew",
            "members": [man(at=(-0.14, 0.0), pose="b67_hip", gun_style="bren", attack="b67_hipfire",
                            gear=["b67_rifle", "b67_webbing"]),
                        man(at=(0.3, 0.2), heading=10, pose="b67_loader", attack="b67_lanyard", box_color="pb_drab",
                            gear=["b67_ammo_box", "b67_webbing", "b67_back_rifle"])],
            "flag": ((0.42, 0.42, 0.0), 0.7, "root", 0.55)},
        "mortar_team": {  # crew with a tube mortar and bomb crates
            "name": "Mortar Team", "role": "Artillery", "type": "pb_house", "base": "b67_gun", "gun": "mortar",
            "gun_color": "pb_slate_dark", "tube_color": "pb_slate",
            "crew": [{"at": (0.05, 0.42), "spec": man(pose="b67_shell", attack="b67_drop",
                                                     shell_color="pb_slate_dark", gear=["b67_shell"])}],
            "crates": [((0.32, 0.3), 15), ((-0.3, 0.32), -20), ((-0.33, 0.47), 5)],
            "flag": ((-0.42, 0.15, 0.0), 0.7, "root", 0.55)},
        "motorcycle_scouts": {  # sidecar motorcycle with a machine gun
            "name": "Motorcycle Scouts", "role": "Light cavalry", "type": "pb_house", "base": "b67_wheeled",
            "style": "moto", "body": "pb_slate", "wr": 0.1, "burst": True,
            "crew": [{"at": (0.0, 0.08), "z": 0.0, "depth": 0.0, "mounted": True,
                      "spec": man(pose="b67_moto", helmet="b67_flying", helmet_color="leather",
                                  goggles="b67_steel", house="armband")},
                     {"at": (0.34, 0.1), "z": 0.1, "depth": 0.0,
                      "spec": man(pose="b67_hip", gun_style="m1919", attack="b67_hipfire", gear=["b67_rifle"])}],
            "plaques": [((0.4, 0.1, 0.22), (1, 0, 0), 0.05, "hull")],
            "stripes": [((0, -0.08, 0.37), (0.105, 0.2, 0.02), "hull")],
            "flag": ((0.45, 0.3, 0.2), 0.55, "hull", 0.5)},
        "flamethrower": troop(  # tank on the back, nozzle and protective hood
            "Flamethrower", "Heavy infantry", house=("armband",), tuft=False, pose="b67_hip", attack="b67_flame",
            helmet="b67_stahl", helmet_color="pb_slate_dark", net=None, hood="pb_drab", tanks="pb_slate_dark",
            gear=["b67_flamer", "b67_flame_tanks", "b67_gasmask"], scale=1.05),
        "dive_bombers": {  # gull-winged dive bomber with a siren
            "name": "Dive Bomber", "role": "Light cavalry", "type": "pb_divebomber", "body": "pb_slate",
            "body2": "pb_sand"},
        "commandos": troop(  # berets, blackened faces, submachine guns
            "Commandos", "Elite infantry", house=("armband",), tuft=False, pose="b67_hip", attack="b67_hipfire",
            skin="pb_facepaint", helmet="b67_beret", helmet_color="pb_commando", helmet_band=None,
            badge="player_metal", torso="pb_drab", sleeve="pb_drab", forearm="pb_drab", kilt="pb_drab",
            thigh="pb_drab", gun_style="mp40", gear=["b67_rifle", "b67_webbing", "b67_grenades", "b67_scarf"],
            scarf="player_pri"),
        "heavy_tank": {  # massive tank with a long gun
            "name": "Heavy Tank", "role": "Heavy cavalry", "type": "pb_house", "base": "b67_tracked", "scale": 1.08,
            "L": 1.6, "W": 0.92, "H": 0.28, "wr": 0.08, "n_wheels": 8, "taper": (0.95, 0.94), "skirts": True,
            "exhaust": True, "stowage": "pb_drab", "hull_front": True,
            "turret": {"size": (0.62, 0.64, 0.22), "y": 0.08, "shape": "box", "taper": (0.92, 0.9), "gun": 0.88,
                       "gun_r": 0.028, "brake": True, "bustle": True, "cupola": True},
            "crew": [{"on": "turret", "at": (0.1, 0.16), "depth": 0.68,
                      "spec": man(pose="b67_leader", attack="command", **BERET)}],
            "plaques": [plq(0.44, 0.15, 0.335, 1), plq(0.44, 0.15, 0.335, -1),
                        plq(0.288, 0.1, 0.585, 1, "turret", 0.07), plq(0.288, 0.1, 0.585, -1, "turret", 0.07)],
            "stripes": [((0, 0.08, 0.5), (0.63, 0.65, 0.035), "turret"), ((0, -0.66, 0.38), (0.75, 0.03, 0.035), "hull")],
            "flag": ((-0.2, 0.3, 0.7), 0.45, "turret", 0.65)},
    },
}
