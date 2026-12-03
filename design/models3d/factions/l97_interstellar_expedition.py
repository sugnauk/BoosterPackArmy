"""L97 Interstellar Expedition (an orbital landing pad): white-and-red spacefarers.
Shock troops in pressure suits with power gauntlets, bulky power-armoured space marines
with plasma rifles, saucer orbital drones, a dish relay drone, a six-wheeled expedition
rover tank with twin cannons and missile pods, and a white security bot."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_ie_red": "#c65972", "b85_ie_red_dark": "#592330", "b85_ie_red_light": "#f7b9c7"}
SHADE_EXTRA = {"b85_ie_red": "b85_ie_red_dark", "b85_ie_red_dark": "black", "b85_ie_red_light": "b85_ie_red"}
R, RD, W = "b85_ie_red", "b85_ie_red_dark", "b85_white"

FACTION = {
    "id": "interstellar_expedition", "level": 97, "age": 9, "name": "Interstellar Expedition",
    "style": {"glow": "glow_cyan", "visor": "glow_cyan", "flag": R, "closed_helmets": CLOSED},
    "units": {
        "interstellar_expedition_shock_troops": {
            "name": "Interstellar Expedition Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(W, R, under="b85_white_dark", glow="glow_cyan"), "pauldrons": None,
            "helmet": "b85_visor", "helmet_color": W, "helmet_trim": R, "visor": "glow_amber", "fist_color": R,
            "gear": ["b85_power_fist", "b85_armour"], "armour_bulk": 0.95},
        "space_marines": {
            "name": "Space Marines", "role": "Elite infantry", "pose": "b85_rifle", "scale": 1.12,
            **armour_suit(R, RD, glow="glow_cyan"), "pauldrons": W, "helmet": "b85_marine", "helmet_color": R,
            "helmet_trim": W, "visor": "glow_cyan", "gun": "plasma", "gun_glow": "glow_cyan", "gun_body": W,
            "gear": ["b85_rifle", "b85_armour"], "armour_bulk": 1.1},
        "orbital_drones": {
            "name": "Orbital Drones", "role": "Combat drone", "type": "b85_drone", "drone_style": "orbital",
            "body": W, "body2": R, "glow": "glow_cyan"},
        "interstellar_expedition_relay_drone": {
            "name": "Interstellar Expedition Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay", "body": W, "body2": R, "glow": "glow_cyan", "dish": W},
        "interstellar_expedition_battle_tank": {
            "name": "Interstellar Expedition Battle Tank", "role": "Armoured vehicle", "type": "b85_tank",
            "tank_style": "expedition", "body": W, "body2": R, "glow": "glow_cyan"},
        "security_bot": {
            "name": "Security Bot", "role": "Combat robot", "type": "b85_mech", "mech_style": "security",
            "body": W, "body2": R, "glow": "glow_cyan"},
    },
}
