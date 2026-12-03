"""L63 Royal Navy: Nelson's fleet at Trafalgar. Royal Marines in red coats with white facings
and round hats charging with the bayonet, boarding pikemen in striped shirts and tarred hats,
ship riflemen in green firing from the fighting tops, a signal midshipman with a numeral flag,
a gun crew at a 32-pounder on its truck carriage, and a marine gunner at a squat carronade.
Boss: Horatio Nelson in his gold-laced undress coat with the stars of his orders, bicorne
worn fore-and-aft, empty right sleeve pinned, telescope in his left hand."""
import kit

PALETTE_EXTRA = {"b49_rn_navy": "#18224a", "b49_rn_navy_dark": "#0c1228", "b49_rn_red": "#b3262c",
                 "b49_rn_ochre": "#c9a03c"}
SHADE_EXTRA = {"b49_rn_navy": "b49_rn_navy_dark", "b49_rn_navy_dark": "black", "b49_rn_red": "red_dark",
               "b49_rn_ochre": "bronze"}

MARINE = {"torso": "b49_rn_red", "coat": "b49_rn_red", "sleeve": "b49_rn_red", "forearm": "b49_rn_red",
          "facing": "white", "turnback": "white", "cuff": "white", "waistcoat": "white", "trousers": True,
          "kilt": "white", "thigh": "white", "shin": "black", "feet": "black", "foot_skin": "black",
          "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass", "buttons": "b49_brass", "coat_len": 0.2}
SAILOR = {"torso": "white", "stripe": "b49_rn_navy", "sleeve": "white", "forearm": "skin", "trousers": True,
          "kilt": "white", "thigh": "white", "shin": "skin", "feet": "skin", "foot_skin": "skin",
          "belt": "black", "buckle": "b49_brass", "beard": None}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass"}

FACTION = {
    "id": "royal_navy", "level": 63, "age": 6, "name": "Royal Navy",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, **MARINE},
    "units": {
        "royal_marines": {
            "name": "Royal Marines", "role": "Naval infantry", "pose": "b49_charge", "attack": "b49_bayonet",
            **MUSKET, "bayonet": True, "helmet": "b49_roundhat", "helmet_color": "black", "helmet_trim": "white",
            "roundhat_h": 0.12, "plume": "white", "cockade": "black",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "boarding_pikemen": {
            "name": "Boarding Pikemen", "role": "Spear infantry", "pose": "b49_spear", **SAILOR,
            "helmet": "b49_roundhat", "helmet_color": "black", "helmet_trim": "b49_rn_navy", "roundhat_h": 0.06,
            "pole_style": "pike", "spear_len": 1.45, "moustache": "hair_brown", "hair_style": None,
            "gear": ["b49_polearm", "b49_stripes", "b49_moustache"]},
        "ship_riflemen": {
            "name": "Ship Riflemen", "role": "Firearms infantry", "pose": "b49_port", "gun_style": "rifle",
            "stock": "wood_dark", "furniture": "b49_brass", "helmet": "b49_roundhat", "helmet_color": "black",
            "helmet_trim": "b49_rifle_green", "roundhat_h": 0.1, "plume": "b49_green_dark",
            "torso": "b49_rifle_green", "coat": "b49_rifle_green", "sleeve": "b49_rifle_green",
            "forearm": "b49_rifle_green", "facing": "black", "turnback": "black", "cuff": "black",
            "waistcoat": "b49_rifle_green", "kilt": "b49_rifle_green", "thigh": "b49_rifle_green", "buttons": "black",
            "belts": "black", "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "signal_midshipman": {
            "name": "Signal Midshipman", "role": "Signal support", "pose": "banner", "helmet": "b49_bicorne",
            "helmet_color": "black", "helmet_trim": "gold", "bicorne_w": 0.17, "cockade": "black",
            "torso": "b49_rn_navy", "coat": "b49_rn_navy", "sleeve": "b49_rn_navy", "forearm": "b49_rn_navy",
            "facing": "white", "collar": "white", "turnback": "white", "cuff": "b49_rn_navy", "buttons": "gold",
            "shin": "white", "flag_style": "diagonal", "flag": "b49_rn_ochre", "flag2": "b49_rn_red",
            "flag_w": 0.36, "flag_h": 0.26, "scabbard": "black", "hilt": "gold",
            "gear": ["b49_flag", "b49_coat", "b49_scabbard"]},
        "royal_navy_gun_crew": {
            "name": "Royal Navy Gun Crew", "role": "Artillery", "type": "b49_cannon", "cannon_style": "naval",
            "carriage": "b49_rn_ochre", "barrel_color": "black", "barrel_trim": "iron", "carriage_trim": "iron_dark",
            **SAILOR,
            "crew": [{"pose": "b49_gunner", "helmet": "b49_bandana", "helmet_color": "b49_rn_red",
                      "gear": ["b49_linstock", "b49_stripes"], "at": (-0.32, 0.25)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_roundhat", "helmet_color": "black",
                      "roundhat_h": 0.06, "gear": ["b49_rammer", "b49_stripes"], "at": (0.32, 0.25)}]},
        "royal_marine_gunner": {
            "name": "Royal Marine Gunner", "role": "Artillery", "type": "b49_cannon", "cannon_style": "carriage",
            "carriage": "b49_rn_ochre", "barrel_color": "black", "barrel_trim": "iron", "gun_scale": 0.8,
            "crew": [{"pose": "b49_gunner", "helmet": "b49_roundhat", "helmet_color": "black", "helmet_trim": "white",
                      "roundhat_h": 0.12, "gear": ["b49_linstock", "b49_coat", "b49_crossbelts"], "at": (-0.3, 0.22)}]},
        "horatio_nelson": {
            "name": "Horatio Nelson", "role": "Featured boss", "boss": True, "pose": "b49_staff", "attack": "command",
            "hair": "hair_grey", "helmet": "b49_bicorne", "helmet_color": "black", "helmet_trim": "gold",
            "bicorne_fore_aft": True, "bicorne_w": 0.24, "cockade": "black",
            "torso": "b49_rn_navy", "coat": "b49_rn_navy", "sleeve": "b49_rn_navy", "forearm": "b49_rn_navy",
            "facing": "white", "lapels": True, "lace": "gold", "turnback": "white", "cuff": "white",
            "epaulettes": "gold", "buttons": "gold", "coat_len": 0.33, "shin": "white", "orders": "b49_steel",
            "scope_dir": (0.1, -0.4, 0.9), "scabbard": "black", "hilt": "gold",
            "boss_banner": "white", "boss_banner2": "b49_rn_red", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "b49_rn_red", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_blue", "boss_ring": "double", "boss_base": "b49_rn_navy_dark",
            "gear": ["b49_telescope", "b49_coat", "b49_orders", "b49_scabbard"]},
    },
}
