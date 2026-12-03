"""L94 Martian Dominion (the red desert): colonial power-armoured troops in rose-red and
rust. Armoured shock troops with power fists, Martian infantry with energy halberds,
riflemen with rail rifles, a dish relay drone and a small relay orb, and hover tanks
that glide over the rocks on glowing thrusters."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_md_rose": "#c65975", "b85_md_rose_dark": "#592331", "b85_md_rose_light": "#f7b9c9",
                 "b85_md_rust": "#8a4a32"}
SHADE_EXTRA = {"b85_md_rose": "b85_md_rose_dark", "b85_md_rose_dark": "black", "b85_md_rose_light": "b85_md_rose",
               "b85_md_rust": "leather_dark"}
R, RD, RU = "b85_md_rose", "b85_md_rose_dark", "b85_md_rust"

FACTION = {
    "id": "martian_dominion", "level": 94, "age": 9, "name": "Martian Dominion",
    "style": {"glow": "glow_orange", "visor": "glow_orange", "flag": R, "closed_helmets": CLOSED},
    "units": {
        "martian_dominion_shock_troops": {
            "name": "Martian Dominion Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(R, RD, glow="glow_orange"), "helmet": "b85_marine", "helmet_color": R,
            "helmet_trim": RD, "visor": "glow_orange", "fist_color": RU, "gear": ["b85_power_fist", "b85_armour"]},
        "martian_infantry": {
            "name": "Martian Infantry", "role": "Melee infantry", "pose": "spear_ready",
            **armour_suit(RU, RD, glow="glow_orange"), "pauldrons": R, "helmet": "b85_visor",
            "helmet_color": R, "helmet_trim": RD, "helmet_fin": RU, "shaft": "b85_gunmetal",
            "shaft_trim": R, "blade_glow": "glow_orange", "spear_len": 1.3,
            "gear": ["b85_glaive", "b85_armour"], "armour_pack": False},
        "martian_dominion_riflemen": {
            "name": "Martian Dominion Riflemen", "role": "Firearms infantry", "pose": "b85_rifle",
            **armour_suit(RD, R, glow="glow_orange"), "pauldrons": None, "helmet": "b85_visor",
            "helmet_color": RD, "helmet_trim": R, "gun": "rail", "gun_glow": "glow_orange", "gun_body": RU,
            "cape": RU, "gear": ["b85_rifle"]},
        "martian_dominion_relay_drone": {
            "name": "Martian Dominion Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay", "body": R, "body2": RD, "glow": "glow_orange", "dish": "b85_md_rose_light"},
        "hover_tanks": {
            "name": "Hover Tanks", "role": "Armoured vehicle", "type": "b85_hovertank", "body": R, "body2": RU,
            "glow": "glow_orange"},
        "relay_drone": {
            "name": "Relay Drone", "role": "Relay drone", "type": "b85_drone", "drone_style": "relay_orb",
            "body": RU, "body2": R, "glow": "glow_orange", "scale": 0.85},
    },
}
