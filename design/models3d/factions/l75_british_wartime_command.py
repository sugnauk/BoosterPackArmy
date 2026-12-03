"""L75 British Wartime Command (1940-45), a coastal command centre: Home Guard in field caps
with rifles at the slope; Royal Marine commandos in green berets with Thompson guns; a Bren
team firing from the kneel with a spotter; radar technicians raising a direction-finding
aerial; Hurricanes of the RAF fighter squadron; Royal Engineers sweeping for mines. Boss:
Winston Churchill in homburg and black overcoat, cigar clamped, cane raised, on a studded
ring under a navy banner."""
import kit  # noqa: F401

BD = {"skin": "skin", "hair": "hair_brown", "torso": "b67_khaki", "torso_detail": "tunic", "kilt": "b67_khaki",
      "skirt_bottom": 0.44, "hem": "b67_khaki_dark", "thigh": "b67_khaki", "shin": "b67_khaki",
      "leg_wraps": "b67_webbing", "sleeve": "b67_khaki", "forearm": "b67_khaki", "feet": "black",
      "foot_skin": "black", "belt": "b67_webbing", "buckle": "b67_brass", "helmet": "b67_brodie",
      "helmet_color": "b67_brit_green", "gun_style": "bolt", "webbing": "b67_webbing", "pouch": "b67_webbing",
      "body": "b67_brit_green", "flag": "b67_khaki"}

FACTION = {
    "id": "british_wartime_command", "level": 75, "age": 7, "name": "British Wartime Command",
    "style": BD,
    "units": {
        "home_guard": {
            "name": "Home Guard", "role": "Firearms infantry", "pose": "b67_slope", "attack": "b67_fire",
            "helmet": "b67_side", "helmet_color": "b67_khaki", "badge": "b67_brass", "hair": "hair_grey",
            "moustache": "hair_grey", "armband": "b67_khaki_light", "armband_cross": False,
            "gear": ["b67_rifle1", "b67_armband", "b67_moustache", "b67_bandolier"], "bandolier": "b67_webbing",
            "bandolier_studs": "b67_khaki_dark"},
        "royal_marines": {
            "name": "Royal Marines", "role": "Naval infantry", "pose": "b67_hip", "gun_style": "thompson",
            "attack": "b67_hipfire", "helmet": "b67_beret", "helmet_color": "b67_commando_green",
            "badge": "b67_brass", "torso": "b67_splinter", "kilt": "b67_splinter", "sleeve": "b67_splinter",
            "forearm": "b67_splinter", "gear": ["b67_rifle", "b67_webbing", "b67_grenades"],
            "grenade_color": "b67_od_dark"},
        "bren_gun_teams": {
            "name": "Bren Gun Teams", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_kneel_aim", "gun_style": "bren", "attack": "b67_burst",
                         "gear": ["b67_rifle", "b67_webbing"]},
                        {"at": (0.3, 0.22), "heading": 10, "pose": "b67_observer", "attack": "b67_spot",
                         "hair": "hair_black", "gear": ["b67_binoculars", "b67_webbing", "b67_back_rifle"]}]},
        "radar_technicians": {
            "name": "Radar Technicians", "role": "Signal support", "pose": "b67_yagi", "attack": "b67_call",
            "helmet": "b67_side", "helmet_color": "b67_raf_blue", "hair_under": True, "torso": "b67_raf_blue",
            "kilt": "b67_raf_blue", "sleeve": "b67_raf_blue", "forearm": "b67_raf_blue", "thigh": "b67_raf_blue",
            "shin": "b67_raf_blue", "leg_wraps": None, "gear": ["b67_yagi", "b67_headset", "b67_radio_pack"],
            "radio": "b67_raf_blue_dark"},
        "raf_fighter_squadron": {
            "name": "RAF Fighter Squadron", "role": "Aircraft", "type": "b67_plane", "plane": "hurricane",
            "body": "b67_brit_earth", "wing": "b67_brit_green", "body2": "b67_sky_duck", "accent": "b67_brit_green",
            "wingtip": "b67_brit_earth", "rudder": "b67_brit_earth", "marking": "roundel", "tail_mark": "roundel",
            "spinner": "black", "pilot": {"scarf": "b67_sky_duck"}},
        "royal_engineers": {
            "name": "Royal Engineers", "role": "Engineer", "pose": "b67_hold", "attack": "b67_sweep",
            "gear": ["b67_detector", "b67_webbing", "b67_headset", "b67_back_rifle"]},
        "winston_churchill": {
            "name": "Winston Churchill", "role": "Featured boss", "boss": True, "pose": "b67_hold",
            "attack": "command", "helmet": "b67_homburg", "helmet_color": "black", "hair": "hair_grey",
            "skin": "b67_flesh_pale", "torso": "b67_frock_black", "kilt": "b67_frock_black", "skirt_bottom": 0.26,
            "hem": "black", "sleeve": "b67_frock_black", "forearm": "b67_frock_black", "thigh": "b67_frock_black",
            "shin": "b67_frock_black", "leg_wraps": None, "tie": "b67_navy_blue", "gun_dir": (0, -0.25, 1),
            "gear": ["b67_cane", "b67_cigar", "b67_bow_tie", "b67_buttons"], "button_color": "black",
            "boss_banner": "b67_navy_blue", "boss_banner2": "red", "boss_banner_style": "swallow",
            "boss_emblem": "cross", "boss_emblem_color": "white", "boss_trim": "red",
            "glow": "glow_blue", "glow2": "glow_red", "boss_ring": "studded", "boss_base": "b67_navy"},
    },
}
