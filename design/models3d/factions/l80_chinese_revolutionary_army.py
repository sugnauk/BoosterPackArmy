"""L80 Chinese Revolutionary Army (1930s-40s), the countryside: Red Army regulars in grey
cotton uniform, soft cap with the red star and puttees; a light machine-gun team with a
ZB-style gun and a grenadier; rifle scouts in straw hats dressed with foliage; field
organisers with megaphones and red armbands; a mountain howitzer with its loader; a
political commissar waving the red flag. Boss: Mao Zedong in a grey tunic suit and soft
cap, arm outstretched, on a flame ring under a red banner with the gold star."""
import kit  # noqa: F401

PLA = {"skin": "skin_tan", "hair": "hair_black", "torso": "b67_pla_grey", "torso_detail": "tunic",
       "kilt": "b67_pla_grey", "skirt_bottom": 0.42, "hem": "b67_pla_grey_dark", "thigh": "b67_pla_grey",
       "shin": "b67_pla_grey", "leg_wraps": "b67_pla_grey_dark", "sleeve": "b67_pla_grey",
       "forearm": "b67_pla_grey", "feet": "black", "foot_skin": "black", "belt": "leather", "buckle": "b67_steel",
       "helmet": "b67_softcap", "helmet_color": "b67_pla_grey", "badge": "star", "badge_color": "b67_star_red",
       "gun_style": "bolt", "webbing": "b67_khaki_light", "pouch": "b67_khaki_light", "flag": "b67_star_red"}

FACTION = {
    "id": "chinese_revolutionary_army", "level": 80, "age": 8, "name": "Chinese Revolutionary Army",
    "style": PLA,
    "units": {
        "revolutionary_infantry": {
            "name": "Revolutionary Infantry", "role": "Firearms infantry", "pose": "b67_port", "attack": "b67_fire",
            "bayonet": True, "bandolier": "b67_khaki_light", "bandolier_studs": "b67_khaki",
            "gear": ["b67_rifle", "b67_bandolier", "b67_canteen", "b67_grenades"], "grenade_color": "wood"},
        "light_machine_gunners": {
            "name": "Light Machine Gunners", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "bren", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_bandolier"], "bandolier": "b67_khaki_light"},
                        {"at": (0.3, 0.2), "heading": 10, "pose": "b67_throw", "attack": "throw",
                         "grenade_style": "stick", "gear": ["b67_grenade", "b67_grenades"], "grenade_color": "wood"}]},
        "rifle_scouts": {
            "name": "Rifle Scouts", "role": "Scout", "pose": "b67_observer", "attack": "b67_spot",
            "helmet": "b67_straw", "helmet_color": "b67_straw", "hat_style": "brim", "foliage": "green",
            "gear": ["b67_binoculars", "b67_back_rifle", "b67_canteen"]},
        "field_organisers": {
            "name": "Field Organisers", "role": "Command support", "pose": "b67_orator", "attack": "horn",
            "armband": "b67_star_red", "armband_cross": False, "torso": "b67_khaki_light", "kilt": "b67_pla_grey",
            "sleeve": "b67_khaki_light", "forearm": "b67_khaki_light", "helmet": None, "hair": "hair_black",
            "gear": ["b67_megaphone", "b67_armband", "b67_map_case"], "map_case": "b67_khaki_light"},
        "mobile_artillery": {
            "name": "Mobile Artillery", "role": "Artillery", "type": "b67_gun", "gun": "howitzer",
            "gun_color": "b67_pla_grey_dark", "tube_color": "b67_gunmetal",
            "crew": [{"at": (0.38, 0.26), "heading": 20,
                      "spec": {"pose": "b67_shell", "attack": "b67_drop", "shell_color": "b67_brass",
                               "gear": ["b67_shell"]}}]},
        "political_commissar": {
            "name": "Political Commissar", "role": "Command support", "pose": "banner", "attack": "wave",
            "gear": ["banner", "b67_holster", "b67_map_case"], "map_case": "leather",
            "banner": "b67_star_red", "banner_trim": "gold", "flag": "b67_star_red"},
        "mao_zedong": {
            "name": "Mao Zedong", "role": "Featured boss", "boss": True, "pose": "b67_orator", "attack": "command",
            "torso": "b67_pla_grey_dark", "kilt": "b67_pla_grey_dark", "skirt_bottom": 0.42,
            "sleeve": "b67_pla_grey_dark", "forearm": "b67_pla_grey_dark", "thigh": "b67_pla_grey_dark",
            "shin": "b67_pla_grey_dark", "leg_wraps": None, "helmet_color": "b67_pla_grey_dark",
            "gear": ["b67_buttons"], "button_color": "b67_pla_grey",
            "boss_banner": "b67_star_red", "boss_banner2": "red_dark", "boss_banner_style": "standard",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_red", "glow2": "glow_gold", "boss_ring": "flames", "boss_base": "red_dark"},
    },
}
