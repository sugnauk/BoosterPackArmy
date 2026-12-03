"""L93 Genetic Supremacy (a bio-lab perimeter): engineered humans in magenta and white.
Hulking gene-boosted shock troops with glowing vats in their backs, tall super-soldiers in
sleek visored bodysuits with plasma rifles, white-armoured riflemen with laser rifles, a
floating relay orb, gene hounds (pink-skinned, spined, glowing), and a gun drone."""
from parts.band_85_100 import armour_suit, CLOSED

PALETTE_EXTRA = {"b85_gs_magenta": "#c659b7", "b85_gs_magenta_dark": "#592351", "b85_gs_magenta_light": "#f7b9ee",
                 "b85_gs_skin": "#d9a08e"}
SHADE_EXTRA = {"b85_gs_magenta": "b85_gs_magenta_dark", "b85_gs_magenta_dark": "black",
               "b85_gs_magenta_light": "b85_gs_magenta", "b85_gs_skin": "skin"}
M, MD, W = "b85_gs_magenta", "b85_gs_magenta_dark", "b85_white"

FACTION = {
    "id": "genetic_supremacy", "level": 93, "age": 9, "name": "Genetic Supremacy",
    "style": {"glow": "glow_purple", "visor": "glow_purple", "flag": M, "closed_helmets": CLOSED},
    "units": {
        "genetic_supremacy_shock_troops": {
            "name": "Genetic Supremacy Shock Troops", "role": "Shock infantry", "pose": "brawler", "scale": 1.15,
            "skin": "b85_gs_skin", "torso": "b85_gs_skin", "torso_hi": "b85_gs_skin", "torso_detail": "muscle",
            "trousers": True, "kilt": MD, "thigh": MD, "shin": MD, "boots": "b85_gunmetal", "hair": None,
            "belt": "b85_gunmetal", "buckle": "glow_purple", "armour": W, "armour_trim": MD, "armour_pack": True,
            "pauldrons": W, "bracers": M, "warpaint": "glow_purple", "gear": ["b85_power_fist", "b85_cyber"],
            "fist_color": W, "cyber_metal": W, "cyber_eye": "glow_purple"},
        "engineered_super_soldiers": {
            "name": "Engineered Super-Soldiers", "role": "Elite infantry", "pose": "b85_rifle", "scale": 1.12,
            **armour_suit(MD, M, under="b85_gunmetal_dark", glow="glow_purple"), "helmet": "b85_visor",
            "helmet_color": MD, "helmet_trim": M, "helmet_fin": M, "gun": "plasma", "gun_glow": "glow_purple",
            "gun_body": W, "pauldrons": None, "gear": ["b85_rifle", "b85_armour"], "armour_bulk": 0.9},
        "genetic_supremacy_riflemen": {
            "name": "Genetic Supremacy Riflemen", "role": "Firearms infantry", "pose": "b85_rifle",
            **armour_suit(W, M, glow="glow_purple"), "pauldrons": None, "helmet": "b85_visor",
            "helmet_color": W, "helmet_trim": M, "gun": "laser", "gun_glow": "glow_purple", "gun_body": M,
            "gear": ["b85_rifle", "b85_webbing"], "webbing": M},
        "genetic_supremacy_relay_drone": {
            "name": "Genetic Supremacy Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay_orb", "body": W, "body2": M, "glow": "glow_purple"},
        "gene_hounds": {
            "name": "Gene Hounds", "role": "War beast", "type": "b85_beast", "default_scale": 1.15,
            "beast": {"kind": "b85_hound", "coat": "b85_gs_skin", "mane": MD}, "glow": "glow_purple",
            "collar": M},
        "gun_drone": {
            "name": "Gun Drone", "role": "Combat drone", "type": "b85_drone", "drone_style": "gun",
            "body": W, "body2": M, "glow": "glow_purple"},
    },
}
