"""L0 Kit tests: not a game faction. One of each body type the kit animates that no Age I
faction uses yet (cavalry, horse archer, camel rider, war elephant), plus the placeholder
test bodies of parts/anim_vehicles.py (wheeled gun, tank, helicopter, drone, mech), so
the Walk / Attack clips of every body type can be reviewed (python3 review.py kit_tests)."""
import kit

FACTION = {
    "id": "kit_tests", "level": 0, "age": 0, "name": "Kit Tests",
    "style": {"skin": "skin", "hair": "hair_brown", "torso": "tunic_blue", "kilt": "tunic_blue",
              "belt": "leather_dark", "feet": "leather"},
    "units": {
        "test_lancer": {
            "role": "Cavalry (couched lance)", "type": "cavalry", "pose": "ride_lance", "helmet": "conical",
            "helmet_color": "iron", "gear": ["spear", "shield"], "shield_color": "red", "attack": "couch",
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"}, "saddle": "red"},
        "test_horse_archer": {
            "role": "Cavalry (bow)", "type": "cavalry", "pose": "ride_bow", "helmet": "cap",
            "gear": ["bow", "quiver"], "horse": {"coat": "horse_bay"}, "saddle": "teal"},
        "test_camel_rider": {
            "role": "Camel (sword)", "type": "cavalry", "pose": "ride_sword", "torso": "linen", "kilt": "linen",
            "gear": ["sword", "shield"], "horse": {"kind": "camel"}, "saddle": "red"},
        "test_war_elephant": {
            "role": "War elephant", "type": "elephant",
            "tack": {"howdah": "red", "howdah_trim": "gold", "cloth": "red", "cloth_trim": "gold",
                     "tusk_blades": "iron"},
            "crew": [{"pose": "ride", "torso": "linen"},
                     {"pose": "spear_ready", "gear": ["spear", "shield"], "helmet": "conical"},
                     {"pose": "bow", "gear": ["bow"]}]},
    },
}

# the anim_vehicles placeholder bodies (registered by parts/anim_vehicles.py)
for _uid, _spec in getattr(kit, "VEHICLE_TESTS", {}).items():
    FACTION["units"][_uid] = _spec
