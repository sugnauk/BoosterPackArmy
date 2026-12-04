"""The player's Age X troops (The Far Future, design/roster/player_roster.py, docs/tactical_design_v2.md §6.6): 15
models in the house look (parts/player.py, parts/player_modern.py). Armour, machines and drones are painted in the
house colours (player_sec plates, player_pri panels and trim) with the house plaque on chests, hulls and drones;
the mystics wear house robes; walkers and skimmers fly the house pennant.
"""
from parts.player import troop, dress
from parts.band_85_100 import armour_suit

SUIT = armour_suit("player_sec", trim="player_pri", glow="glow_cyan", buckle="player_metal")
WHITE = armour_suit("pb_white_armour", trim="player_pri", glow="glow_cyan")
BRASS = armour_suit("pb_brass_bot", trim="player_sec", under="b85_gunmetal", glow="glow_cyan")


def side(x, y, z, bone, s=0.06):
    return [((x, y, z), (1, 0, 0), s, bone), ((-x, y, z), (-1, 0, 0), s, bone)]


def trooper(**spec):
    return dress({**WHITE, "helmet": "b85_visor", "helmet_color": "pb_white_armour", "helmet_trim": "player_pri",
                  "gun": "laser", "gun_glow": "glow_cyan", "gun_body": "pb_white_armour", **spec},
                 house=("badge",), tuft=False)


FACTION = {
    "id": "player_age10", "level": 0, "age": 10, "player": True, "name": "Your Army: The Far Future",
    "style": {"skin": "skin", "hair": "hair_brown", "badge_at": (0.06, -0.115, 0.6)},
    "units": {
        "shield_automata": troop(  # brass-and-steel automaton with a hexagonal energy shield
            "Shield Automata", "Shield infantry", house="tabard", tuft=False, pose="b85_guard", scale=1.08, **BRASS,
            helmet="b85_bot", helmet_color="pb_brass_bot", helmet_trim="b85_gunmetal", shield_r=0.24,
            shield_field="glow_cyan", shield_rim="player_pri", fist_color="pb_brass_bot",
            gear=["b85_energy_shield", "b85_power_fist", "b85_armour"], busy_L=True),
        "railspear": {  # four-legged walker with a long rail lance
            "name": "Railspear Walker", "role": "Spearmen", "type": "pb_quadwalker", "body": "player_sec",
            "accent": "player_pri", "rail_len": 1.15, "flag": ((-0.1, 0.25, 0.64), 0.5, "hull", 0.6)},
        "exo_trooper": troop(  # power-assisted exosuit with a visor and plasma rifle
            "Exo Trooper", "Heavy infantry", house=("badge",), tuft=False, pose="b85_rifle", scale=1.15, **SUIT,
            helmet="b85_visor", helmet_color="player_sec", helmet_trim="player_pri", gun="plasma",
            gun_glow="glow_cyan", gun_body="b85_gunmetal", armour_bulk=1.15, gear=["b85_rifle", "b85_armour",
                                                                                   "b85_pack"],
            pack="player_sec", bedroll=False),
        "hover_skimmer": {  # sleek two-seat skimmer with side guns
            "name": "Hover Skimmer", "role": "Light cavalry", "type": "pb_skimmer", "body": "player_sec",
            "pilot": {**SUIT, "helmet": "b85_visor", "helmet_color": "player_sec", "helmet_trim": "player_pri",
                      "gear": ["house_badge"]},
            "gunner": {**SUIT, "helmet": "b85_visor", "helmet_color": "player_pri", "helmet_trim": "player_sec",
                       "gear": ["house_badge"], "anim_phase": 0.3}},
        "repair_drones": {  # a cloud of small quad drones with welding arms
            "name": "Repair Drones", "role": "Support", "type": "pb_swarm", "arm": "weld",
            "drones": [(0.0, 0.0, 0.62, 1.2), (0.32, 0.2, 0.48, 0.95), (-0.3, 0.15, 0.78, 1.0),
                       (0.2, -0.28, 0.9, 0.9), (-0.22, -0.25, 0.45, 0.85)]},
        "jump_troopers": troop(  # jump-pack troopers with energy blades
            "Jump Troopers", "Elite infantry", house=("badge",), tuft=False, pose="sword_strike", **SUIT,
            helmet="b85_visor", helmet_color="player_pri", helmet_trim="player_sec", blade_glow="glow_cyan",
            blade_core="glow_white", hilt="player_metal", gear=["b85_plasma_sword", "pb_jump_pack", "b85_armour"],
            attack="chop"),
        "railgun": {  # long twin-rail gun on a tracked base
            "name": "Railgun", "role": "Artillery", "type": "pb_house", "base": "b85_tank", "tank_style": "wedge",
            "body": "player_sec", "body2": "player_pri", "glow": "glow_cyan", "gun_color": "b85_gunmetal",
            "tank": {"L": 1.05, "W": 0.66, "H": 0.16, "z": 0.26, "wheels": 6, "r": 0.07, "turret": "angular",
                     "tw": 0.42, "tl": 0.5, "th": 0.14, "gun": 1.3, "gr": 0.018, "twin": True, "coils": True,
                     "glow_strips": True, "skirt": True},
            "boxes": [((sx * 0.085, -0.85, 0.405), (0.03, 1.2, 0.06), "player_pri", "gun") for sx in (-1, 1)]
            + [((0, -0.3 - 0.3 * i, 0.405), (0.2, 0.025, 0.08), "b85_gunmetal", "gun") for i in range(4)],
            "plaques": side(0.21, 0.04, 0.405, "turret", 0.05),
            "flag": ((-0.15, 0.28, 0.48), 0.45, "turret", 0.6)},
        "strider_mech": {  # tall two-legged combat mech with arm cannons
            "name": "Strider Mech", "role": "Heavy cavalry", "type": "pb_house", "base": "b85_mech",
            "mech_style": "combat", "body": "player_sec", "body2": "player_pri", "glow": "glow_cyan",
            "mech": {"hip": 0.8, "lw": 0.075, "tw": 0.42, "td": 0.28, "th": 0.3, "head": "visor", "arm_l": "cannon",
                     "arm_r": "cannon"},
            "plaques": [((0, -0.145, 1.05), (0, -1, 0), 0.07, "torso")],
            "flag": ((-0.14, 0.12, 1.18), 0.5, "torso", 0.6)},
        "strike_drones": {  # a cloud of small armed quadcopters
            "name": "Strike Drones", "role": "Skirmishers", "type": "pb_swarm", "arm": "gun",
            "drones": [(0.0, -0.05, 0.7, 1.15), (0.34, 0.15, 0.55, 1.0), (-0.34, 0.12, 0.6, 1.0),
                       (0.15, 0.32, 0.92, 0.9)]},
        "plasma_riflemen": troop(  # soldiers in sealed armour with glowing plasma rifles
            "Plasma Riflemen", "Firearms infantry", house=("badge", "armband"), tuft=False, pose="b85_rifle",
            **armour_suit("pb_slate", trim="player_pri", glow="glow_cyan"), helmet="b85_visor",
            helmet_color="pb_slate", helmet_trim="player_pri", gun="plasma", gun_glow="glow_cyan",
            gun_body="b85_gunmetal", gear=["b85_rifle", "b85_armour"], attack="b85_burst"),
        "clone_infantry": {  # identical white-armoured clone troopers
            "name": "Clone Infantry", "role": "Light infantry", "type": "pb_house", "base": "b85_team",
            "crew": [trooper(at=(0.26, -0.1), pose="b85_rifle", gear=["b85_rifle", "b85_armour"]),
                     trooper(at=(-0.26, 0.22), pose="b85_rifle", gear=["b85_rifle", "b85_armour"], anim_phase=0.3)]},
        "nanite_engineers": troop(  # engineers with silver nanite clouds round their gauntlets
            "Nanite Engineers", "Engineers", house=("badge", "armband"), tuft=False, pose="cast", attack="cast",
            **armour_suit("pb_white_armour_dark", trim="player_sec", glow="glow_white"), helmet="b85_visor",
            helmet_color="player_sec", helmet_trim="player_pri", gauntlet="player_pri",
            gear=["pb_nanite_cloud", "b85_pack", "b85_armour"], pack="player_sec", bedroll=False),
        "phase_knights": troop(  # shimmering armour that flickers between positions
            "Phase Knights", "Royal guard", house="tabard", tuft=False, pose="sword_ready", scale=1.12,
            **armour_suit("player_sec", trim="player_metal", glow="glow_violet"), helmet="b85_knight",
            helmet_color="player_sec", helmet_trim="player_metal", visor="glow_violet", cape="player_pri",
            clasp="player_metal", blade_glow="glow_violet", blade_core="glow_white", phase_glow="glow_violet",
            gear=["b85_plasma_sword", "b85_armour", "pb_phase_echo"]),
        "titan_walker": {  # a tower-tall walker with a city-crushing cannon
            "name": "Titan Walker", "role": "Siege units", "type": "pb_house", "base": "b85_mech",
            "mech_style": "titan", "scale": 1.45, "stride": 0.8, "body": "player_sec", "body2": "player_pri",
            "glow": "glow_cyan",
            # its own silhouette (not the enemy titan's twin missile pods): a domed head, a gatling arm, a
            # house tabard plate hanging between the legs and a reactor on the back
            "mech": {"hip": 0.75, "lw": 0.11, "tw": 0.62, "td": 0.4, "th": 0.42, "head": "dome",
                     "arm_l": "gatling", "arm_r": "cannon", "pods": False},
            "boxes": [((0, -0.17, 0.6), (0.26, 0.03, 0.32), "player_pri", "pelvis"),
                      ((0, -0.19, 0.52), (0.2, 0.01, 0.04), "player_sec", "pelvis"),
                      ((0, 0.27, 1.08), (0.32, 0.14, 0.36), "b85_gunmetal", "torso"),
                      ((0, 0.345, 1.08), (0.2, 0.02, 0.26), "glow_cyan", "torso")],
            "plaques": [((0, -0.205, 1.05), (0, -1, 0), 0.09, "torso")],
            "flag": ((-0.22, 0.15, 1.25), 0.55, "torso", 0.7)},
        "psi_templar": troop(  # robed warrior-mystics with psionic blades
            "Psi Templar", "Elite infantry", house=None, tuft=False, pose="sword_strike",
            **armour_suit("pb_slate_dark", trim="player_pri", glow="glow_violet", under="skin"),
            hair="hair_black", helmet="b32_hood", helmet_color="player_sec", robe="player_sec",
            robe_trim="player_pri", blade_glow="glow_violet", blade_core="glow_white", hilt="player_metal",
            psi_glow="glow_violet", gear=["b85_plasma_sword", "pb_robe", "pb_psi_halo"], attack="chop"),
    },
}
