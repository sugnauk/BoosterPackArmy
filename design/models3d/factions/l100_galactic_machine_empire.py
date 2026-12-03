"""L100 Galactic Machine Empire (a galactic foundry), the last army: bronze-and-black
machines. Android shock troops with power gauntlets, autonomous legions of android
legionaries with energy glaives and hex shields, android riflemen with rail rifles, a dish
relay drone and a relay orb, and towering titan robots with missile pods and twin cannons.
Boss: Omega, a colossal crowned machine with a glowing core, blade arm and cannon; machine
standard and a double glow ring (the final boss)."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_gm_bronze": "#c68d59", "b85_gm_bronze_dark": "#593d23", "b85_gm_bronze_light": "#f7d7b9",
                 "b85_gm_black": "#26211d"}
SHADE_EXTRA = {"b85_gm_bronze": "b85_gm_bronze_dark", "b85_gm_bronze_dark": "black",
               "b85_gm_bronze_light": "b85_gm_bronze", "b85_gm_black": "black"}
B, BD, K = "b85_gm_bronze", "b85_gm_bronze_dark", "b85_gm_black"

FACTION = {
    "id": "galactic_machine_empire", "level": 100, "age": 9, "name": "Galactic Machine Empire",
    "style": {"glow": "glow_orange", "visor": "glow_orange", "flag": B, "closed_helmets": CLOSED},
    "units": {
        "galactic_machine_shock_troops": {
            "name": "Galactic Machine Shock Troops", "role": "Shock infantry", "pose": "b85_guard",
            **armour_suit(K, B, under=BD, glow="glow_orange"), "helmet": "b85_bot", "helmet_color": K,
            "helmet_trim": B, "visor": "glow_orange", "fist_color": B, "gear": ["b85_power_fist", "b85_armour"],
            "armour_pack": False},
        "autonomous_legions": {
            "name": "Autonomous Legions", "role": "Combat robot", "pose": "spear_ready",
            **armour_suit(B, K, under=K, glow="glow_orange"), "helmet": "b85_android", "helmet_color": B,
            "helmet_trim": K, "shaft": K, "shaft_trim": B, "blade_glow": "glow_orange", "spear_len": 1.25,
            "shield_field": "glow_orange", "shield_rim": K,
            "gear": ["b85_glaive", "b85_energy_shield", "b85_armour"], "armour_pack": False},
        "galactic_machine_riflemen": {
            "name": "Galactic Machine Riflemen", "role": "Firearms infantry", "pose": "b85_rifle",
            **armour_suit(K, B, under=BD, glow="glow_orange"), "pauldrons": B, "helmet": "b85_bot",
            "helmet_color": B, "helmet_trim": K, "gun": "rail", "gun_glow": "glow_orange", "gun_body": B,
            "gear": ["b85_rifle"]},
        "galactic_machine_relay_drone": {
            "name": "Galactic Machine Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay", "body": B, "body2": K, "glow": "glow_orange", "dish": "b85_gm_bronze_light"},
        "titan_robots": {
            "name": "Titan Robots", "role": "Heavy combat robot", "type": "b85_mech", "mech_style": "titan",
            "body": B, "body2": K, "glow": "glow_orange", "scale": 1.3, "stride": 0.9},
        "relay_drone": {
            "name": "Relay Drone", "role": "Relay drone", "type": "b85_drone", "drone_style": "relay_orb",
            "body": K, "body2": B, "glow": "glow_orange", "scale": 0.85},
        "omega": {
            "name": "Omega", "role": "Age climax boss", "boss": True, "type": "b85_mech", "mech_style": "omega",
            "body": K, "body2": B, "glow": "glow_orange", "trim": "gold", "blade_glow": "glow_orange",
            "scale": 1.55, "stride": 0.85, "boss_banner": B, "boss_banner2": K, "boss_banner_style": "twin",
            "boss_emblem": "diamond", "boss_emblem_color": "glow_orange", "boss_trim": "gold",
            "glow2": "glow_gold", "boss_ring": "double", "boss_base": K, "boss_ring_scale": 1.3},
    },
}
