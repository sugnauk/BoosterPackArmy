"""L91 Cybernetic Legion (a neon ruin): teal-lit cyborgs. Shock troops with implants and
power gauntlets, augmented infantry in visored armour with energy blades, recon
quadcopters that mark targets, a relay drone with its dish, a wedge-hulled twin-railgun
battle tank, and a squat security bot with twin gatlings."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_cl_teal": "#59c6b9", "b85_cl_teal_dark": "#235952", "b85_cl_teal_light": "#b9f7ef",
                 "b85_cl_dark": "#2a3437"}
SHADE_EXTRA = {"b85_cl_teal": "b85_cl_teal_dark", "b85_cl_teal_dark": "black", "b85_cl_teal_light": "b85_cl_teal",
               "b85_cl_dark": "black"}
T, TD, DK = "b85_cl_teal", "b85_cl_teal_dark", "b85_cl_dark"

FACTION = {
    "id": "cybernetic_legion", "level": 91, "age": 9, "name": "Cybernetic Legion",
    "style": {"glow": "glow_teal", "visor": "glow_teal", "flag": T, "closed_helmets": CLOSED},
    "units": {
        "cybernetic_legion_shock_troops": {
            "name": "Cybernetic Legion Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            "skin": "skin", "hair": "hair_black", "hair_style": "bald_front", "torso": DK, "torso_hi": DK,
            "torso_detail": "muscle", "trousers": True, "kilt": DK, "thigh": DK, "shin": DK, "boots": "b85_gunmetal",
            "sleeve": None, "forearm": None, "fist_color": T, "cyber_metal": "b85_steel", "cyber_eye": "glow_red",
            "belt": T, "buckle": "glow_teal", "gear": ["b85_power_fist", "b85_cyber"]},
        "augmented_infantry": {
            "name": "Augmented Infantry", "role": "Melee infantry", "pose": "sword_ready",
            **armour_suit(T, TD, glow="glow_teal"), "pauldrons": TD, "helmet": "b85_visor", "helmet_color": TD,
            "helmet_trim": DK, "blade_glow": "glow_teal", "blade_core": "glow_white", "hilt": DK,
            "gear": ["b85_plasma_sword", "b85_armour", "b85_cyber"]},
        "recon_drones": {
            "name": "Recon Drones", "role": "Recon drone", "type": "b85_drone", "drone_style": "quad",
            "body": DK, "body2": T, "glow": "glow_teal"},
        "cybernetic_legion_relay_drone": {
            "name": "Cybernetic Legion Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay", "body": T, "body2": DK, "glow": "glow_teal", "dish": "b85_cl_teal_light"},
        "cybernetic_legion_battle_tank": {
            "name": "Cybernetic Legion Battle Tank", "role": "Armoured vehicle", "type": "b85_tank",
            "tank_style": "wedge", "body": T, "body2": DK, "glow": "glow_teal"},
        "security_bot": {
            "name": "Security Bot", "role": "Combat robot", "type": "b85_mech", "mech_style": "security",
            "body": "b85_steel", "body2": TD, "glow": "glow_teal"},
    },
}
