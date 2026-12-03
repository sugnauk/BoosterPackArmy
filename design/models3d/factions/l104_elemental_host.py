"""L104 Elemental Host (the Age of Myth, stage 35; a volcanic rift): bound spirits of the four elements. Hulking stone
elementals, flowing water elementals, little fire sprites, rune-carved binding obelisks, a towering magma giant and
whirling wind wisps."""
PALETTE_EXTRA = {"myth_eh_water": "#4d9ad1", "myth_eh_water_dark": "#1f4a6e", "myth_eh_magma": "#3a2a26",
                 "myth_eh_fire": "#f08a2a"}
SHADE_EXTRA = {"myth_eh_water": "myth_eh_water_dark", "myth_eh_water_dark": "black", "myth_eh_magma": "black",
               "myth_eh_fire": "glow_orange"}
ST, SD = "myth_stone", "myth_stone_dark"

ROCK = {"skin": ST, "torso": ST, "torso_hi": SD, "torso_detail": "muscle", "sleeve": ST, "forearm": ST,
        "thigh": SD, "shin": ST, "feet": SD, "boots": None, "hair": None, "beard": None, "belt": None, "helmet": None,
        "kilt": SD}

FACTION = {
    "id": "elemental_host", "level": 104, "age": 4, "name": "Elemental Host",
    "style": {"glow": "glow_orange", "flag": "myth_eh_fire"},
    "units": {
        "stone_elementals": {
            **ROCK, "name": "Stone Elementals", "role": "Shock infantry", "pose": "brawler", "scale": 1.3,
            "warpaint": "glow_orange", "bracers": SD, "gear": ["wraps"]},
        "water_elementals": {
            **ROCK, "name": "Water Elementals", "role": "Healing support", "pose": "cast", "attack": "cast",
            "skin": "myth_eh_water", "torso": "myth_eh_water", "torso_hi": "myth_eh_water_dark",
            "sleeve": "myth_eh_water", "forearm": "myth_eh_water", "thigh": "myth_eh_water_dark",
            "shin": "myth_eh_water", "feet": "myth_eh_water_dark", "long_robe": "myth_eh_water",
            "staff_top": "orb", "orb": "glow_blue", "staff_color": "myth_eh_water_dark", "gear": ["staff"]},
        "fire_sprites": {
            **ROCK, "name": "Fire Sprites", "role": "Skirmisher", "pose": "throw", "attack": "throw", "scale": 0.8,
            "skin": "myth_eh_fire", "torso": "myth_eh_fire", "torso_hi": "glow_orange", "sleeve": "myth_eh_fire",
            "forearm": "myth_eh_fire", "thigh": "glow_orange", "shin": "myth_eh_fire", "feet": "glow_red",
            "spear_tip": "glow_gold", "gear": ["javelin"]},
        "binding_obelisks": {
            "name": "Binding Obelisks", "role": "Signal support", "type": "myth_spirit", "spirit": "obelisk",
            "glow": "glow_orange", "hover_z": 0.5},
        "magma_giant": {
            **ROCK, "name": "Magma Giant", "role": "War beast", "pose": "club_raise", "scale": 1.75,
            "skin": "myth_eh_magma", "torso": "myth_eh_magma", "torso_hi": "black", "sleeve": "myth_eh_magma",
            "forearm": "myth_eh_magma", "thigh": "black", "shin": "myth_eh_magma", "warpaint": "glow_orange",
            "club_color": "myth_eh_magma", "club_spikes": "glow_orange", "gear": ["club"]},
        "wind_wisps": {
            "name": "Wind Wisps", "role": "Light cavalry", "type": "myth_spirit", "spirit": "wisp",
            "glow": "glow_white", "hover_z": 0.8},
    },
}
