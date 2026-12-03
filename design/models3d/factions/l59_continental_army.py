"""L59 Continental Army: Washington's army of the Revolution in the 1779 blue-and-buff
regulation with white smallclothes. Militia in civilian brown coats and slouch hats with
hunting muskets and powder horns, Continental regulars in blue coats with red facings and
tricorns, kneeling riflemen in fringed linen hunting shirts with long rifles, a drum major
with his tall mace, light dragoons in crested leather helmets, and an artillerist crew at a
6-pounder field gun. Boss: George Washington in buff-and-blue general's uniform, cloak and
cocked hat, sword raised to direct the line."""
import kit

PALETTE_EXTRA = {"b49_ca_blue": "#2a3d78", "b49_ca_blue_dark": "#18244a", "b49_ca_brown": "#7a5a3a",
                 "b49_ca_brown_dark": "#4d3822"}
SHADE_EXTRA = {"b49_ca_blue": "b49_ca_blue_dark", "b49_ca_blue_dark": "black", "b49_ca_brown": "b49_ca_brown_dark",
               "b49_ca_brown_dark": "leather_dark"}

COAT = {"torso": "b49_ca_blue", "coat": "b49_ca_blue", "sleeve": "b49_ca_blue", "forearm": "b49_ca_blue",
        "facing": "red", "turnback": "white", "waistcoat": "white", "trousers": True, "kilt": "white",
        "thigh": "white", "shin": "black", "feet": "black", "foot_skin": "black", "torso_detail": "tunic",
        "belt": "b49_belt", "buckle": "b49_brass", "buttons": "white"}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass"}

FACTION = {
    "id": "continental_army", "level": 59, "age": 6, "name": "Continental Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "helmet_trim": "white", **COAT},
    "units": {
        "continental_militia": {
            "name": "Continental Militia", "role": "Firearms infantry", "pose": "b49_port", **MUSKET,
            "helmet": "b49_slouch", "helmet_color": "b49_ca_brown_dark", "brim_up": True, "cockade": None,
            "coat": "b49_ca_brown", "torso": "b49_ca_brown", "sleeve": "b49_ca_brown", "forearm": "b49_ca_brown",
            "facing": "b49_ca_brown_dark", "turnback": "b49_ca_brown_dark", "waistcoat": "linen",
            "kilt": "b49_ca_brown_dark", "thigh": "b49_ca_brown_dark", "shin": "linen", "buttons": "b49_brass",
            "coat_len": 0.26, "feet": "leather_dark", "beard": "hair_brown", "beard_style": "full",
            "gear": ["b49_musket", "b49_coat", "b49_powder_horn"]},
        "continental_regulars": {
            "name": "Continental Regulars", "role": "Firearms infantry", "pose": "b49_port", **MUSKET,
            "bayonet": True, "helmet": "b49_tricorn", "helmet_color": "black", "plume": None, "cockade": "black",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack"]},
        "riflemen": {
            "name": "Riflemen", "role": "Firearms infantry", "pose": "b49_port", "kneel": "R",
            "gun_style": "rifle", "gun_len": 0.62, "stock": "wood_dark", "furniture": "b49_brass",
            "helmet": "b49_roundhat", "helmet_color": "black", "helmet_trim": "black", "roundhat_h": 0.1,
            "plume": "b49_feather_white", "torso": "linen", "sleeve": "linen", "forearm": "linen",
            "shirt_fringe": "linen_dark", "kilt": "linen", "thigh": "linen", "shin": "leather", "feet": "leather",
            "foot_skin": "leather", "belt": "leather_dark",
            "gear": ["b49_musket", "b49_hunting_shirt", "b49_powder_horn"]},
        "drum_major": {
            "name": "Drum Major", "role": "Signal support", "pose": "b49_staff", "attack": "command", "scale": 1.08,
            "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "white", "plume": "red",
            "coat": "red", "torso": "red", "sleeve": "red", "forearm": "red", "facing": "b49_ca_blue",
            "turnback": "b49_ca_blue", "lace": "white", "wings": "b49_ca_blue", "sash_color": "b49_ca_blue",
            "mace_color": "black", "mace_head": "b49_steel", "mace_cord": "white", "mace_dir": (0.05, -0.3, 1),
            "gear": ["b49_mace", "b49_coat", "b49_sash"]},
        "light_dragoons": {
            "name": "Light Dragoons", "role": "Light cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b49_tarleton", "helmet_color": "black", "turban": "white", "crest": "b49_fur_black",
            "plume": None, "coat": "white", "torso": "white", "sleeve": "white", "forearm": "white",
            "facing": "b49_ca_blue", "coat_len": 0.2, "boots": "black", "blade_style": "sabre",
            "gear": ["b49_sword", "b49_coat"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"cloth": "b49_ca_blue", "cloth_trim": "white"}},
        "continental_artillerist": {
            "name": "Continental Artillerist", "role": "Artillery", "type": "b49_cannon", "cannon_style": "field",
            "carriage": "b49_ca_blue_dark", "barrel_color": "bronze", "carriage_trim": "iron_dark",
            "crew": [{"pose": "b49_gunner", "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "b49_brass",
                      "facing": "red", "gear": ["b49_linstock", "b49_coat"], "at": (-0.33, 0.28)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_tricorn", "helmet_color": "black",
                      "facing": "red", "gear": ["b49_rammer", "b49_coat"], "at": (0.33, 0.25)}]},
        "george_washington": {
            "name": "George Washington", "role": "Featured boss", "boss": True, "pose": "sword_strike",
            "attack": "command", "hair": "hair_grey", "helmet": "b49_tricorn", "helmet_color": "black",
            "helmet_trim": "gold", "cockade": "black", "coat": "b49_ca_blue", "facing": "b49_buff",
            "turnback": "b49_buff", "lapels": True, "waistcoat": "b49_buff", "kilt": "b49_buff", "thigh": "b49_buff",
            "buttons": "gold", "epaulettes": "gold", "boots": "black", "sash_color": "b49_ca_blue",
            "blade_style": "sabre", "hilt": "gold", "cloak": "b49_ca_blue_dark", "cloak_collar": "b49_buff",
            "boss_banner": "b49_ca_blue", "boss_banner2": "white", "boss_banner_style": "square",
            "boss_emblem": "star", "boss_emblem_color": "white", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_lapis", "boss_ring": "double", "boss_base": "b49_ca_blue_dark",
            "gear": ["b49_sword", "b49_coat", "b49_sash", "b49_cloak"]},
    },
}
