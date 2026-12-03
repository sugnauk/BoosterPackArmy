"""L98 Extraterrestrial Hive (an alien hive): chitin-armoured aliens, ice blue and violet.
Swarms of six-legged bugs with mandibles, hive enforcers with blade-claws, hive riflemen
with organic bio-guns, a living relay orb, towering brood warriors, and a captured patrol
bot overgrown with chitin."""

PALETTE_EXTRA = {"b85_eh_blue": "#59acc6", "b85_eh_blue_dark": "#234c59", "b85_eh_blue_light": "#b9e8f7"}
SHADE_EXTRA = {"b85_eh_blue": "b85_eh_blue_dark", "b85_eh_blue_dark": "black", "b85_eh_blue_light": "b85_eh_blue"}
B, BD, CH = "b85_eh_blue", "b85_eh_blue_dark", "b85_chitin"
ALIEN = {"skin": B, "skin_shade": BD, "torso": CH, "torso_hi": "b85_chitin_light", "torso_detail": "scale",
         "trousers": True, "kilt": CH, "thigh": B, "shin": CH, "boots": "b85_chitin_dark", "sleeve": CH,
         "forearm": B, "hands": BD, "belt": "b85_chitin_dark", "buckle": "glow_cyan", "hair": None,
         "helmet": "b85_xeno", "helmet_color": B, "closed_helmets": ("b85_xeno",), "pauldrons": "b85_chitin_light"}

FACTION = {
    "id": "extraterrestrial_hive", "level": 98, "age": 9, "name": "Extraterrestrial Hive",
    "style": {"glow": "glow_cyan", "visor": "glow_green", "flag": B},
    "units": {
        "alien_swarm": {
            "name": "Alien Swarm", "role": "Swarm infantry", "type": "b85_beast", "default_scale": 0.95,
            "beast": {"kind": "b85_bug", "coat": CH, "mane": B}, "glow": "glow_cyan"},
        "extraterrestrial_hive_enforcers": {
            "name": "Extraterrestrial Hive Enforcers", "role": "Elite infantry", "pose": "b85_claws", **ALIEN,
            "claw_color": "b85_eh_blue_light", "gear": ["b85_claws"]},
        "extraterrestrial_hive_riflemen": {
            "name": "Extraterrestrial Hive Riflemen", "role": "Firearms infantry", "pose": "b85_rifle", **ALIEN,
            "helmet_color": "b85_chitin_light", "gun": "bio", "gun_glow": "glow_green", "gun_body": B,
            "gear": ["b85_rifle"]},
        "extraterrestrial_hive_relay_drone": {
            "name": "Extraterrestrial Hive Relay Drone", "role": "Relay drone", "type": "b85_drone",
            "drone_style": "relay_orb", "body": CH, "body2": B, "glow": "glow_green"},
        "brood_warriors": {
            "name": "Brood Warriors", "role": "Shock infantry", "pose": "b85_claws", "scale": 1.3, **ALIEN,
            "torso": B, "helmet_color": CH, "claw_color": "bone", "gear": ["b85_claws"], "attack": "chop"},
        "patrol_bot": {
            "name": "Patrol Bot", "role": "Combat robot", "type": "b85_tank", "tank_style": "patrol", "body": CH,
            "body2": B, "glow": "glow_green", "scale": 1.15},
    },
}
