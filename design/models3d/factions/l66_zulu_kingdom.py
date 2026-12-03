"""L66 Zulu Kingdom: Shaka's amabutho regiments in regimental shield colours. Young unmarried
regiments with black cowhide war shields and iwisa knobkerries, impi warriors stabbing with the
short iklwa from behind the tall isihlangu, skirmishers with throwing spears and small shields,
a drummer, married champions with white shields, the isicoco head-ring and feather capes, and a
scout with a light shield and iklwa. Cow-tail fringes on arms and legs, leopard headbands."""
import kit

PALETTE_EXTRA = {"b49_zu_tan": "#c49a62"}
SHADE_EXTRA = {"b49_zu_tan": "leather"}

FACTION = {
    "id": "zulu_kingdom", "level": 66, "age": 6, "name": "Zulu Kingdom",
    "style": {"skin": "b49_skin_dark", "hair": "hair_black", "beard": None, "torso": "b49_skin_dark",
              "torso_hi": "b49_skin_dark", "torso_detail": "muscle", "sleeve": None, "forearm": None,
              "kilt": "b49_fur_brown", "skirt_bottom": 0.3, "hem": None, "belt": "b49_fur_brown", "buckle": None,
              "thigh": None, "shin": None, "feet": "b49_skin_dark", "foot_skin": "b49_skin_dark",
              "helmet": "b49_zulu_band", "band": "b49_jaguar", "spear_tip": "b49_steel",
              "shield_field": "b49_cowhide", "shield_rim": "b49_cowhide_brown"},
    "units": {
        "young_regiments": {
            "name": "Young Regiments", "role": "Melee infantry", "pose": "club_raise", "busy_L": True,
            "shield_field": "b49_fur_black", "lacing": "white", "shield_r": 0.15, "club_color": "wood_dark",
            "ear_flaps": "b49_jaguar", "feathers_b49": [(0.0, 0.12, "black")],
            "gear": ["club", "b49_isihlangu", "b49_zulu_regalia"]},
        "impi_warriors": {
            "name": "Impi Warriors", "role": "Spear infantry", "pose": "b49_spear", "attack": "thrust",
            "busy_L": True, "pole_style": "iklwa", "spear_len": 0.95, "shield_field": "b49_cowhide_brown",
            "lacing": "white", "shield_r": 0.18, "feathers_b49": [(-0.05, 0.1, "black"), (0.05, 0.1, "black")],
            "gear": ["b49_polearm", "b49_isihlangu", "b49_zulu_regalia"]},
        "zulu_skirmishers": {
            "name": "Zulu Skirmishers", "role": "Skirmisher", "pose": "throw", "busy_L": True,
            "shield_field": "b49_cowhide", "shield_r": 0.11, "spear_tip": "b49_steel",
            "gear": ["javelin", "b49_isihlangu", "b49_zulu_regalia"]},
        "zulu_war_drummers": {
            "name": "Zulu War Drummers", "role": "Signal support", "pose": "drum", "drum_style": "zulu",
            "drum_body": "wood_dark", "drumhead": "b49_cowhide", "feathers_b49": [(0.0, 0.14, "b49_feather_white")],
            "gear": ["b49_drum", "b49_zulu_regalia"]},
        "zulu_champions": {
            "name": "Zulu Champions", "role": "Elite infantry", "pose": "b49_spear", "attack": "thrust",
            "scale": 1.12, "busy_L": True, "isicoco": "black", "ear_flaps": "b49_jaguar",
            "feathers_b49": [(-0.06, 0.16, "b49_feather_white"), (0.06, 0.16, "b49_feather_white"),
                             (0.0, 0.2, "black")],
            "cape_feathers": "b49_feather_white", "shield_field": "white", "lacing": "black", "shield_r": 0.2,
            "pole_style": "iklwa", "spear_len": 1.0, "beard": "hair_black", "beard_style": "full",
            "gear": ["b49_polearm", "b49_isihlangu", "b49_zulu_regalia"]},
        "zulu_scout": {
            "name": "Zulu Scout", "role": "Scout", "pose": "sword_ready", "attack": "thrust", "busy_L": True,
            "pole_style": "iklwa", "spear_len": 0.9, "shield_field": "b49_cowhide_brown", "shield_r": 0.1,
            "kilt": "b49_jaguar", "band": "b49_fur_brown", "cowtails": "b49_zu_tan",
            "gear": ["b49_polearm", "b49_isihlangu", "b49_zulu_regalia"]},
    },
}
