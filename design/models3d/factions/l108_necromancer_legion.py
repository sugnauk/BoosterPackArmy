"""L108 Necromancer Legion (the Age of Myth, stage 39; a barrow field): the risen dead in bone, rust and grave green.
Hunched ghouls, skeleton warriors with rusted swords and round shields, bone archers, robed necromancers with skull
staves, death knights on black horses and floating wraiths."""
PALETTE_EXTRA = {"myth_nl_grave": "#5f7a5a", "myth_nl_ghoul": "#8f9c86", "myth_nl_robe": "#2c2a33"}
SHADE_EXTRA = {"myth_nl_grave": "black", "myth_nl_ghoul": "myth_nl_grave", "myth_nl_robe": "black"}
BONE = {"skin": "bone", "torso": "bone", "torso_hi": "ivory", "torso_detail": "muscle", "sleeve": "bone",
        "forearm": "bone", "thigh": "bone", "shin": "bone", "feet": "bone", "boots": None, "hair": None, "beard": None,
        "kilt": "iron_dark", "warpaint": "glow_green"}

FACTION = {
    "id": "necromancer_legion", "level": 108, "age": 4, "name": "Necromancer Legion",
    "style": {"skin": "bone", "torso": "iron_dark", "kilt": "iron_dark", "feet": "black", "belt": "leather_dark",
              "helmet_color": "iron_dark", "blade": "iron", "spear_tip": "iron", "shield_field": "myth_nl_grave",
              "shield_rim": "iron_dark", "flag": "myth_nl_grave", "glow": "glow_green"},
    "units": {
        "ghouls": {
            "name": "Ghouls", "role": "Melee infantry", "pose": "brawler", "crouch": 0.08, "skin": "myth_nl_ghoul",
            "torso": "myth_nl_ghoul", "torso_detail": "muscle", "kilt": "linen_dark", "hair": "hair_grey",
            "beard": None, "helmet": None, "warpaint": "glow_green", "gear": ["wraps"]},
        "skeleton_warriors": {
            **BONE, "name": "Skeleton Warriors", "role": "Shield infantry", "pose": "sword_ready",
            "helmet": "b15_nasal", "gear": ["sword", "b32_round"], "busy_L": True},
        "bone_archers": {
            **BONE, "name": "Bone Archers", "role": "Ranged infantry", "pose": "bow", "attack": "shoot",
            "helmet": None, "bow": "bone", "gear": ["bow", "quiver"]},
        "necromancers": {
            "name": "Necromancers", "role": "Healing support", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": "myth_nl_robe", "long_robe": "myth_nl_robe", "torso": "myth_nl_robe", "skin": "myth_nl_ghoul",
            "staff_top": "skull", "orb": "glow_green", "gear": ["staff"]},
        "death_knights": {
            **BONE, "name": "Death Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b15_great_helm", "torso": "iron_dark", "torso_detail": "scale", "gear": ["sword", "b15_heater"],
            "horse": {"coat": "horse_black", "mane": "black"},
            "tack": {"saddle": None, "cloth": "myth_nl_robe", "cloth_trim": "glow_green", "barding": None}},
        "wraiths": {
            "name": "Wraiths", "role": "Skirmisher", "type": "myth_spirit", "spirit": "wisp", "glow": "glow_green",
            "hover_z": 0.75},
    },
}
