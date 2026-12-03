"""L92 Autonomous Republic (a robot assembly floor): a nation of machines in hazard
yellow and black. Android shock troops with power gauntlets, walking combat robots with a
claw and an arm cannon, ducted-fan gun drones, a mast relay drone, a sensor-eyed
autonomous battle tank with missile pods, and a little tracked patrol bot."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_ar_yellow": "#c6bd59", "b85_ar_yellow_dark": "#595423", "b85_ar_yellow_light": "#f7f2b9",
                 "b85_ar_black": "#2b2a26"}
SHADE_EXTRA = {"b85_ar_yellow": "b85_ar_yellow_dark", "b85_ar_yellow_dark": "black",
               "b85_ar_yellow_light": "b85_ar_yellow", "b85_ar_black": "black"}
Y, YD, BK = "b85_ar_yellow", "b85_ar_yellow_dark", "b85_ar_black"

FACTION = {
    "id": "autonomous_republic", "level": 92, "age": 9, "name": "Autonomous Republic",
    "style": {"glow": "glow_amber", "visor": "glow_amber", "flag": Y, "closed_helmets": CLOSED},
    "units": {
        "autonomous_shock_troops": {
            "name": "Autonomous Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(Y, BK, under="b85_gunmetal", glow="glow_amber"), "helmet": "b85_android",
            "helmet_color": Y, "helmet_trim": BK, "fist_color": BK, "gear": ["b85_power_fist", "b85_armour"],
            "armour_pack": False},
        "combat_robots": {
            "name": "Combat Robots", "role": "Combat robot", "type": "b85_mech", "mech_style": "combat",
            "body": Y, "body2": BK, "glow": "glow_amber"},
        "drones": {
            "name": "Drones", "role": "Combat drone", "type": "b85_drone", "drone_style": "gun",
            "body": Y, "body2": BK, "glow": "glow_amber", "sci_flash": False},
        "autonomous_relay_drone": {
            "name": "Autonomous Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay_mast", "body": BK, "body2": Y, "glow": "glow_amber"},
        "autonomous_battle_tank": {
            "name": "Autonomous Battle Tank", "role": "Armoured vehicle", "type": "b85_tank",
            "tank_style": "autonomous", "body": Y, "body2": BK, "glow": "glow_amber"},
        "patrol_bot": {
            "name": "Patrol Bot", "role": "Combat robot", "type": "b85_tank", "tank_style": "patrol",
            "body": BK, "body2": Y, "glow": "glow_red", "scale": 1.15},
    },
}
