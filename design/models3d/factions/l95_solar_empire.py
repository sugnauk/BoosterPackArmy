"""L95 Solar Empire (the solar citadel): a sun cult in gold and rose. Golden shock troops
with power fists, plasma knights with great-helms, energy blades and hex shields, robed
sun priests hurling plasma orbs from sun-disc staves, a golden relay orb, a domed battle
tank with solar wings and a coil plasma cannon, and a gilded security bot. Boss: Emperor
Sol in gold power armour with a radiant halo crown, rose cape, plasma glaive; a sun
standard and a golden flame ring."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_se_rose": "#c659a4", "b85_se_rose_dark": "#592348", "b85_se_rose_light": "#f7b9e3"}
SHADE_EXTRA = {"b85_se_rose": "b85_se_rose_dark", "b85_se_rose_dark": "black", "b85_se_rose_light": "b85_se_rose"}
R, RD, G = "b85_se_rose", "b85_se_rose_dark", "gold"

FACTION = {
    "id": "solar_empire", "level": 95, "age": 9, "name": "Solar Empire",
    "style": {"glow": "glow_gold", "visor": "glow_orange", "flag": R, "closed_helmets": CLOSED},
    "units": {
        "solar_shock_troops": {
            "name": "Solar Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(G, "bronze", under=RD, glow="glow_gold"), "helmet": "b85_visor", "helmet_color": G,
            "helmet_trim": RD, "visor": "glow_orange", "fist_color": R, "gear": ["b85_power_fist", "b85_armour"]},
        "plasma_knights": {
            "name": "Plasma Knights", "role": "Elite infantry", "pose": "sword_ready",
            **armour_suit(G, "bronze", under=RD, glow="glow_orange"), "helmet": "b85_knight", "helmet_fin": R,
            "cape": R, "clasp": G, "blade_glow": "glow_orange", "blade_core": "glow_gold", "hilt": RD,
            "shield_field": "glow_gold", "shield_rim": RD, "gear": ["b85_plasma_sword", "b85_energy_shield",
                                                                     "b85_armour"], "armour_pack": False},
        "sun_priests": {
            "name": "Sun Priests", "role": "Ranged support", "pose": "cast", "skin": "skin", "helmet": "hood",
            "hood": R, "helmet_color": R, "torso": R, "torso_hi": R, "kilt": R, "long_robe": R, "hem": G,
            "sleeve": R, "collar": G, "staff_color": G, "orb": "glow_gold", "gear": ["b85_sun_staff"],
            "attack": "b85_bolt"},
        "solar_relay_drone": {
            "name": "Solar Relay Drone", "role": "Relay drone", "type": "b85_drone", "drone_style": "relay_orb",
            "body": G, "body2": R, "glow": "glow_gold"},
        "solar_battle_tank": {
            "name": "Solar Battle Tank", "role": "Armoured vehicle", "type": "b85_tank", "tank_style": "solar",
            "body": R, "body2": RD, "glow": "glow_gold", "panel": G},
        "security_bot": {
            "name": "Security Bot", "role": "Combat robot", "type": "b85_mech", "mech_style": "security",
            "body": G, "body2": RD, "glow": "glow_gold", "flash_glow": "glow_orange"},
        "emperor_sol": {
            "name": "Emperor Sol", "role": "Featured boss", "boss": True, "pose": "spear_ready",
            **armour_suit(G, "bronze", under=RD, glow="glow_gold"), "helmet": "b85_sun_crown", "cape": R,
            "clasp": "glow_gold", "shaft": G, "shaft_trim": R, "blade_glow": "glow_gold", "spear_len": 1.45,
            "gear": ["b85_glaive", "b85_armour"], "armour_pack": False,
            "boss_banner": R, "boss_banner2": G, "boss_banner_style": "standard", "boss_emblem": "sun",
            "boss_emblem_color": G, "boss_trim": G, "glow2": "glow_orange", "boss_ring": "flames",
            "boss_base": RD},
    },
}
