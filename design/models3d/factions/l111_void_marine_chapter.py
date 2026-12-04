"""L111 Void Marine Chapter (the far future, stage 92; an orbital landing zone): an enemy chapter of armoured void
marines in midnight blue and gold, on the band's marine kit. Assault marines with power fists, bulky void marines
with bolt rifles, heavy gunners, white-armoured apothecaries, a walking dreadnought and a black-armoured chaplain."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_vm_blue": "#2e3f7a", "b85_vm_blue_dark": "#141c38", "b85_vm_gold": "#d8b04a"}
SHADE_EXTRA = {"b85_vm_blue": "b85_vm_blue_dark", "b85_vm_blue_dark": "black", "b85_vm_gold": "bronze"}
B, BD, GO = "b85_vm_blue", "b85_vm_blue_dark", "b85_vm_gold"

FACTION = {
    "id": "void_marine_chapter", "level": 111, "age": 10, "name": "Void Marine Chapter",
    "style": {"glow": "glow_red", "visor": "glow_red", "flag": B, "closed_helmets": CLOSED},
    "units": {
        "assault_marines": {
            "name": "Assault Marines", "role": "Shock infantry", "pose": "b85_guard", "scale": 1.1,
            **armour_suit(B, GO, glow="glow_red"), "pauldrons": GO, "helmet": "b85_marine", "helmet_color": B,
            "helmet_trim": GO, "fist_color": GO, "gear": ["b85_power_fist", "b85_armour", "b85_pack"],
            "armour_bulk": 1.05},
        "void_marines": {
            "name": "Void Marines", "role": "Elite infantry", "pose": "b85_rifle", "scale": 1.12,
            **armour_suit(B, GO, glow="glow_red"), "pauldrons": B, "helmet": "b85_marine", "helmet_color": B,
            "helmet_trim": GO, "gun": "plasma", "gun_glow": "glow_red", "gun_body": BD,
            "gear": ["b85_rifle", "b85_armour"], "armour_bulk": 1.1},
        "heavy_gunners": {
            "name": "Heavy Gunners", "role": "Machine-gun team", "pose": "b85_rifle", "scale": 1.12,
            **armour_suit(BD, GO, glow="glow_red"), "pauldrons": BD, "helmet": "b85_marine", "helmet_color": BD,
            "helmet_trim": GO, "gun": "laser", "gun_glow": "glow_orange", "gun_body": "b85_gunmetal",
            "gear": ["b85_rifle", "b85_armour"], "armour_bulk": 1.15},
        "apothecaries": {
            "name": "Apothecaries", "role": "Healing support", "pose": "b85_rifle", "scale": 1.1,
            **armour_suit("b85_white", B, glow="glow_red"), "pauldrons": B, "helmet": "b85_marine",
            "helmet_color": "b85_white", "helmet_trim": B, "gun": "laser", "gun_glow": "glow_red", "gun_body": "b85_white",
            "gear": ["b85_rifle", "b85_armour", "b85_medbag"], "armour_bulk": 1.05},
        "dreadnought": {
            "name": "Dreadnought", "role": "Heavy combat robot", "type": "b85_mech", "mech_style": "titan",
            "body": B, "body2": GO, "glow": "glow_red", "scale": 1.1},
        "chaplain": {
            "name": "Chaplain", "role": "Command support", "pose": "b85_guard", "scale": 1.15,
            **armour_suit("b85_gunmetal_dark", GO, glow="glow_red"), "pauldrons": GO, "helmet": "b85_marine",
            "helmet_color": "black", "helmet_trim": GO, "visor": "glow_red", "fist_color": GO,
            "gear": ["b85_power_fist", "b85_armour"], "armour_bulk": 1.1},
    },
}
