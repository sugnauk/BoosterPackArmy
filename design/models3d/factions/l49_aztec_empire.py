"""L49 Aztec Empire: the Mexica host on a temple causeway in jade, turquoise and quetzal green
with red and white cotton. Eagle warriors in feathered suits looking out of the eagle's beak,
spearmen in quilted ichcahuipilli with obsidian-bladed tepoztopilli and feather-fringed
chimalli shields, atlatl dart skirmishers, a drummer at the standing huehuetl, jaguar warriors
in spotted pelts with the obsidian-edged macuahuitl raised, and cotton-armoured slingers."""
import kit

PALETTE_EXTRA = {"b49_azt_red": "#c0392b", "b49_azt_turq": "#2fb8a8", "b49_azt_turq_dark": "#1c7a70"}
SHADE_EXTRA = {"b49_azt_red": "red_dark", "b49_azt_turq": "b49_azt_turq_dark", "b49_azt_turq_dark": "black"}

FACTION = {
    "id": "aztec_empire", "level": 49, "age": 5, "name": "Aztec Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": "white", "kilt": "white",
              "torso_detail": "tunic", "belt": "b49_azt_red", "buckle": None, "feet": "leather_light",
              "hem": "b49_azt_red", "shield_field": "b49_azt_turq", "shield_rim": "b49_feather_white",
              "emblem_color": "gold", "emblem_color2": "white", "fringe": "b49_quetzal", "fringe2": "b49_azt_red",
              "spear_tip": "b49_obsidian", "blade": "b49_obsidian"},
    "units": {
        "eagle_warriors": {
            "name": "Eagle Warriors", "role": "Elite infantry", "pose": "sword_ready", "scale": 1.1, "busy_L": True,
            "helmet": "b49_eagle", "helmet_color": "b49_feather_white", "beak": "gold", "crest": "b49_quetzal",
            "torso": "leather", "torso_detail": "scale", "torso_hi": "b49_feather_white", "sleeve": "leather",
            "forearm": "leather", "thigh": "leather", "kilt": "leather", "hem": "b49_feather_white",
            "skirt_bottom": 0.3, "feather": "b49_feather_white", "feather2": "leather_light",
            "shield_field": "b49_azt_turq", "shield_r": 0.15, "club_color": "wood",
            "gear": ["b49_macuahuitl", "b49_chimalli", "b49_feather_suit"]},
        "aztec_spearmen": {
            "name": "Aztec Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b49_quetzal",
            "band": "b49_azt_red", "feather_n": 3, "skirt_bottom": 0.3, "torso": "white", "sleeve": "white",
            "spear_head_style": "broad", "spear_head": 0.2, "spear_len": 1.3, "sauroter": False, "binding": "b49_azt_red",
            "shield_field": "b49_azt_red", "shield_r": 0.15, "emblem_color": "b49_feather_white",
            "gear": ["spear", "b49_chimalli", "b49_quilted"]},
        "aztec_skirmishers": {
            "name": "Aztec Skirmishers", "role": "Skirmisher", "pose": "throw", "helmet": "band",
            "band": "b49_azt_turq", "feathers": ["b49_quetzal", "b49_azt_red", "b49_quetzal"],
            "torso": "skin_tan", "torso_detail": "muscle", "kilt": "b49_azt_red", "skirt_bottom": 0.33,
            "hem": "white", "warpaint": "black", "necklace": "b49_jade", "spear_tip": "b49_obsidian",
            "gear": ["javelin", "necklace"]},
        "aztec_war_drummers": {
            "name": "Aztec War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_quetzal",
            "band": "gold", "crest": "b49_quetzal", "crest2": "b49_azt_turq", "torso": "skin_tan",
            "torso_detail": "muscle", "kilt": "white", "skirt_bottom": 0.32, "collar": "b49_jade",
            "drum_style": "huehuetl", "drum_body": "wood", "drumhead": "b49_jaguar", "drum_band": "b49_azt_turq",
            "drum_band2": "b49_azt_red", "gear": ["b49_drum"]},
        "jaguar_warriors": {
            "name": "Jaguar Warriors", "role": "Elite infantry", "pose": "club_raise", "scale": 1.1,
            "helmet": "b49_jaguar", "helmet_color": "b49_jaguar", "plume": "b49_quetzal",
            "torso": "b49_jaguar", "torso_detail": "scale", "torso_hi": "b49_spot", "sleeve": "b49_jaguar",
            "forearm": "b49_jaguar", "thigh": "b49_jaguar", "shin": "b49_jaguar", "kilt": "b49_jaguar",
            "hem": "b49_spot", "skirt_bottom": 0.3, "club_color": "wood_dark",
            "shield_field": "b49_azt_red", "shield_r": 0.15, "emblem_color": "b49_jaguar", "fringe": "b49_jaguar",
            "fringe2": "b49_feather_white", "club_dir": None, "sword_dir": (0.1, 0.4, 1),
            "gear": ["b49_macuahuitl", "b49_chimalli"]},
        "aztec_slingers": {
            "name": "Aztec Slingers", "role": "Ranged infantry", "pose": "sling", "helmet": "band", "band": "white",
            "hair_style": "topknot", "torso": "white", "sleeve": None, "kilt": "white", "skirt_bottom": 0.32,
            "hem": "b49_azt_turq", "belt": "b49_azt_turq", "gear": ["sling", "b49_quilted"]},
    },
}
