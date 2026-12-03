"""L99 Chronological Order (a time-fractured arena): white and rose armour with clock-dial
helms and violet time-glow. Shock troops with power gauntlets, caped temporal warriors with
energy blades, hourglass paradox drones inside spinning rings, a mast relay drone, a battle
tank with a halo-ringed turret and a coil cannon, and a rose security bot."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_co_rose": "#c6598e", "b85_co_rose_dark": "#59233d", "b85_co_rose_light": "#f7b9d7"}
SHADE_EXTRA = {"b85_co_rose": "b85_co_rose_dark", "b85_co_rose_dark": "black", "b85_co_rose_light": "b85_co_rose"}
R, RD, W = "b85_co_rose", "b85_co_rose_dark", "b85_white"

FACTION = {
    "id": "chronological_order", "level": 99, "age": 9, "name": "Chronological Order",
    "style": {"glow": "glow_violet", "visor": "glow_violet", "flag": R, "closed_helmets": CLOSED},
    "units": {
        "chronological_shock_troops": {
            "name": "Chronological Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(R, RD, under="b85_white_dark", glow="glow_violet"), "helmet": "b85_chrono",
            "helmet_color": W, "fist_color": W, "gear": ["b85_power_fist", "b85_armour"]},
        "temporal_warriors": {
            "name": "Temporal Warriors", "role": "Elite infantry", "pose": "sword_ready",
            **armour_suit(W, R, under=RD, glow="glow_violet"), "helmet": "b85_chrono", "helmet_color": W,
            "cape": R, "clasp": "gold", "blade_glow": "glow_violet", "blade_core": "glow_white", "guard": "gold",
            "gear": ["b85_plasma_sword", "b85_armour"], "armour_pack": False},
        "paradox_drones": {
            "name": "Paradox Drones", "role": "Combat drone", "type": "b85_drone", "drone_style": "paradox",
            "body": W, "body2": R, "glow": "glow_violet", "trim": "gold"},
        "chronological_relay_drone": {
            "name": "Chronological Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay_mast", "body": R, "body2": W, "glow": "glow_violet"},
        "chronological_battle_tank": {
            "name": "Chronological Battle Tank", "role": "Armoured vehicle", "type": "b85_tank",
            "tank_style": "chrono", "body": W, "body2": R, "glow": "glow_violet", "trim": "gold"},
        "security_bot": {
            "name": "Security Bot", "role": "Combat robot", "type": "b85_mech", "mech_style": "security",
            "body": R, "body2": W, "glow": "glow_violet"},
    },
}
