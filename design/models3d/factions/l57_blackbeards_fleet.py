"""L57 Blackbeard's Fleet: the Queen Anne's Revenge crew in black, blood red and bone under the
horned-skeleton flag. Buccaneers with cutlasses and red sashes, pike boarders, flintlock
pistoleers with a pistol in hand and more on a sash, the boatswain with his rattan cane and
whistle, elite corsairs in turbans with kilij sabres, and a cannon gunner at a black-painted
gun. Boss: Blackbeard, huge in a black tricorn and long coat, his braided beard smoking with
lit slow-match, a brace of pistols across his chest."""
import kit

PALETTE_EXTRA = {"b49_bb_red": "#9e1d1d", "b49_bb_red_dark": "#5a0f0f", "b49_bb_bone": "#e8e0c8",
                 "b49_bb_coat": "#2a2a30", "b49_bb_coat_dark": "#151518"}
SHADE_EXTRA = {"b49_bb_red": "b49_bb_red_dark", "b49_bb_red_dark": "black", "b49_bb_bone": "linen_dark",
               "b49_bb_coat": "b49_bb_coat_dark", "b49_bb_coat_dark": "black"}

FACTION = {
    "id": "blackbeards_fleet", "level": 57, "age": 5, "name": "Blackbeard's Fleet",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "torso": "b49_bb_bone", "torso_detail": "tunic", "sleeve": "b49_bb_bone", "forearm": "skin_tan",
              "belt": "black", "buckle": "b49_brass", "trousers": True, "kilt": "black", "thigh": "black",
              "shin": "skin_tan", "feet": "black", "foot_skin": "black", "sash_color": "b49_bb_red",
              "blade": "b49_steel", "spear_tip": "b49_steel"},
    "units": {
        "buccaneers": {
            "name": "Buccaneers", "role": "Naval infantry", "pose": "sword_strike", "helmet": "b49_bandana",
            "helmet_color": "b49_bb_red", "blade_style": "cutlass", "sleeve": None,
            "gear": ["b49_sword", "b49_sash"]},
        "pike_boarders": {
            "name": "Pike Boarders", "role": "Spear infantry", "pose": "b49_spear", "helmet": "b49_stocking",
            "helmet_color": "b49_bb_red", "torso": "white", "stripe": "black", "sleeve": "white",
            "pole_style": "pike", "spear_len": 1.45, "beard": None, "gear": ["b49_polearm", "b49_stripes"]},
        "flintlock_pistoleers": {
            "name": "Flintlock Pistoleers", "role": "Firearms infantry", "pose": "b49_pistol",
            "helmet": "b49_slouch", "helmet_color": "black", "brim_up": True, "torso": "b49_bb_red",
            "sleeve": "b49_bb_red", "forearm": "b49_bb_red", "boots": "black", "shin": "black",
            "brace_color": "black", "brace_n": 2,
            "gear": ["b49_pistol", "b49_pistol_brace", "b49_sash"]},
        "boatswain": {
            "name": "Boatswain", "role": "Command support", "pose": "b49_akimbo", "attack": "command",
            "helmet": "b49_roundhat", "helmet_color": "black", "helmet_trim": "b49_bb_red", "roundhat_h": 0.06,
            "torso": "b49_bb_coat", "coat": "b49_bb_coat", "sleeve": "b49_bb_coat", "forearm": "b49_bb_coat",
            "facing": "b49_bb_red", "coat_len": 0.25, "buttons": "b49_brass", "kilt": "linen", "thigh": "linen",
            "mace_color": "wood", "mace_head": "b49_brass", "mace_cord": "b49_bb_red", "scale": 1.08,
            "gear": ["b49_mace", "b49_coat"]},
        "elite_corsairs": {
            "name": "Elite Corsairs", "role": "Elite infantry", "pose": "sword_ready", "scale": 1.1,
            "helmet": "b49_turban", "helmet_color": "b49_bb_red", "kavuk": None, "skin": "skin_tan",
            "torso": "black", "sleeve": "white", "forearm": "white", "kilt": "white", "thigh": "white",
            "sash_color": "gold", "blade_style": "kilij", "hilt": "gold", "boots": "b49_bb_red", "shin": "b49_bb_red",
            "beard_style": "full", "brace_color": "b49_bb_red", "brace_n": 2,
            "gear": ["b49_sword", "b49_sash", "b49_pistol_brace", "b49_moustache"]},
        "cannon_gunner": {
            "name": "Cannon Gunner", "role": "Artillery", "type": "b49_cannon", "cannon_style": "naval",
            "carriage": "b49_bb_coat", "barrel_color": "iron_dark", "barrel_trim": "b49_bb_red", "carriage_trim": "b49_bb_red",
            "crew": [{"pose": "b49_gunner", "helmet": "b49_bandana", "helmet_color": "black", "sleeve": None,
                      "gear": ["b49_linstock", "b49_sash"], "at": (-0.32, 0.25)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_stocking", "helmet_color": "b49_bb_red",
                      "beard": None, "gear": ["b49_rammer"], "at": (0.32, 0.25)}]},
        "blackbeard": {
            "name": "Blackbeard", "role": "Age climax boss", "boss": True, "pose": "b49_pistol", "scale": 1.55,
            "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "b49_bb_red",
            "coat": "b49_bb_coat", "torso": "b49_bb_coat", "sleeve": "b49_bb_coat", "forearm": "b49_bb_coat",
            "facing": "b49_bb_red", "cuff": "b49_bb_red", "turnback": "b49_bb_red", "coat_len": 0.36,
            "waistcoat": "b49_bb_red", "buttons": "gold", "boots": "black", "shin": "black",
            "brace_color": "b49_bb_red", "brace_n": 4, "pistol_metal": "b49_steel", "beard": "hair_black",
            "beard_style": "long", "cape": "black", "clasp": "gold",
            "boss_banner": "black", "boss_banner2": "black", "boss_banner_style": "swallow",
            "boss_emblem": None, "boss_trim": "b49_bb_bone", "jolly": "b49_bb_bone", "jolly2": "b49_bb_red",
            "glow": "glow_orange", "glow2": "glow_red", "boss_ring": "flames", "boss_base": "black",
            "gear": ["b49_pistol", "b49_coat", "b49_pistol_brace", "b49_sash", "b49_beard_fuses", "b49_jolly_roger"]},
    },
}
