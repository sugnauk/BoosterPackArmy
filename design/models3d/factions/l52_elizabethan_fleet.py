"""L52 Elizabethan Fleet: the Tudor green-and-white and the red cross of St George on an English
shore. Sea soldiers in morions and buff jerkins with hangers and targets, billmen in white coats
with the red cross, longbowmen in green caps, a signal officer in a ruff with the St George flag,
ship's gunners at a bronze culverin on a red truck carriage, and sea-dog musketeers. Boss:
Elizabeth I in a pearl-sewn white-and-gold farthingale, ruff and crown, with the sceptre."""
import kit

PALETTE_EXTRA = {"b49_tudor_green": "#2f7a46", "b49_tudor_green_dark": "#1b4a2a", "b49_tudor_red": "#b52a25"}
SHADE_EXTRA = {"b49_tudor_green": "b49_tudor_green_dark", "b49_tudor_green_dark": "black",
               "b49_tudor_red": "red_dark"}

TUDOR = {"trousers": True, "kilt": "b49_tudor_green", "thigh": "b49_tudor_green", "shin": "white",
         "feet": "leather_dark", "foot_skin": "leather_dark"}

FACTION = {
    "id": "elizabethan_fleet", "level": 52, "age": 5, "name": "Elizabethan Fleet",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b49_tudor_green", "torso_detail": "tunic", "sleeve": "white", "forearm": "white",
              "belt": "leather_dark", "buckle": "b49_brass", **TUDOR, "helmet_color": "b49_steel",
              "helmet_trim": "b49_brass", "blade": "b49_steel", "spear_tip": "b49_steel",
              "shield_field": "b49_tudor_green", "shield_rim": "b49_brass"},
    "units": {
        "royal_marines": {
            "name": "Royal Marines", "role": "Naval infantry", "pose": "sword_ready", "busy_L": True,
            "helmet": "b49_morion", "plume": "white", "torso": "b49_buff", "torso_detail": "scale",
            "torso_hi": "b49_buff_dark", "sleeve": "b49_tudor_green", "forearm": "white", "blade_style": "cutlass",
            "shield_field": "b49_tudor_green", "shield_r": 0.14, "emblem": "cross", "emblem_color": "white",
            "gear": ["b49_sword", "b49_buckler"]},
        "billmen": {
            "name": "Billmen", "role": "Spear infantry", "pose": "b49_spear", "helmet": "b49_cabasset",
            "helmet_color": "iron_dark", "torso": "white", "sleeve": "white", "forearm": "b49_tudor_green",
            "kilt": "white", "thigh": "white", "shin": "b49_tudor_green", "pole_style": "bill", "spear_len": 1.35,
            "cross_color": "b49_tudor_red", "gear": ["b49_polearm", "b49_cross_badge"]},
        "english_longbowmen": {
            "name": "English Longbowmen", "role": "Ranged infantry", "pose": "bow", "helmet": "b49_flatcap",
            "helmet_color": "b49_tudor_green", "plume": "white", "torso": "b49_buff", "sleeve": "b49_buff",
            "forearm": "white", "bracers": "leather", "bow_size": 0.47, "bow": "wood", "bow_tips": "bone",
            "quiver_color": "linen", "fletch": "white", "arrow_tip": "b49_steel", "beard": None,
            "gear": ["bow", "quiver", "b49_quilted"]},
        "signal_officers": {
            "name": "Signal Officers", "role": "Signal support", "pose": "banner", "helmet": "b49_flatcap",
            "helmet_color": "black", "plume": "white", "torso": "b49_tudor_green", "torso_detail": "scale",
            "torso_hi": "b49_tudor_green_dark", "sleeve": "white", "ruff": "white", "ruff_r": 0.09,
            "flag_style": "cross", "flag": "white", "flag2": "b49_tudor_red", "flag_w": 0.4, "flag_h": 0.28,
            "cape": "b49_tudor_red", "clasp": "gold", "gear": ["b49_flag", "b49_ruff"]},
        "ship_gunners": {
            "name": "Ship Gunners", "role": "Artillery", "type": "b49_cannon", "cannon_style": "naval",
            "carriage": "b49_tudor_red", "barrel_color": "bronze", "carriage_trim": "iron_dark",
            "torso": "linen", "sleeve": "linen", "forearm": "linen", "kilt": "b49_tudor_green", "thigh": "linen",
            "shin": "skin", "feet": "skin", "foot_skin": "skin",
            "crew": [{"pose": "b49_gunner", "helmet": "b49_stocking", "helmet_color": "b49_tudor_red",
                      "gear": ["b49_linstock"], "at": (-0.32, 0.25)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_stocking", "helmet_color": "b49_tudor_green",
                      "beard": None, "gear": ["b49_rammer"], "at": (0.32, 0.25)}]},
        "sea_dog_musketeers": {
            "name": "Sea Dog Musketeers", "role": "Firearms infantry", "pose": "b49_port", "helmet": "b49_slouch",
            "helmet_color": "black", "plume": "white", "brim_up": True, "gun_style": "matchlock", "gun_len": 0.64,
            "torso": "b49_buff", "sleeve": "b49_tudor_green", "forearm": "white", "kilt": "white", "thigh": "white",
            "shin": "b49_tudor_green", "gear": ["b49_musket", "b49_bandolier"]},
        "elizabeth_i": {
            "name": "Elizabeth I", "role": "Featured boss", "boss": True, "pose": "b49_staff", "attack": "command",
            "skin": "b49_skin_pale", "hair": "hair_red", "hair_under": True, "beard": None,
            "helmet": "b49_crown_hair", "helmet_color": "gold", "jewel": "b49_tudor_red",
            "torso": "white", "torso_detail": "scale", "torso_hi": "gold", "sleeve": "white", "forearm": "white",
            "belt": "gold", "buckle": "b49_tudor_red", "trousers": False, "kilt": "white", "thigh": "white", "shin": "white",
            "gown": "white", "gown2": "gold", "pearls": "white", "gown_panel": "gold",
            "ruff": "white", "ruff_r": 0.15, "cape": "b49_tudor_red", "clasp": "gold",
            "mace_color": "gold", "mace_head": "gold", "mace_cord": "b49_tudor_red", "mace_dir": (0.05, -0.25, 1),
            "boss_banner": "white", "boss_banner2": "b49_tudor_red", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "b49_tudor_red", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_crimson", "boss_ring": "dais", "boss_base": "b49_tudor_green_dark",
            "walk_style": "robe",
            "gear": ["b49_mace", "b49_farthingale", "b49_ruff"]},
    },
}
