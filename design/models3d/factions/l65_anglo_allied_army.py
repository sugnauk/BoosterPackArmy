"""L65 Anglo-Allied Army: Wellington's army at Waterloo. Redcoats in the 1812 Belgic shako
charging with the bayonet, Highland pikemen (sergeants' halberd-pikes) in blue bonnets with
targes, kneeling 95th riflemen, artillery officers in blue with telescopes, Scots Greys
dragoons in tall bearskins on grey horses, and Gordon Highlanders firing in the feather bonnet
and dark tartan. Boss: the Duke of Wellington on his chestnut Copenhagen in plain blue frock
coat and cloak, bicorne fore-and-aft with four cockades, telescope raised."""
import kit

PALETTE_EXTRA = {"b49_aa_red": "#b3262b", "b49_aa_red_dark": "#6c1418", "b49_aa_grey": "#8d8e94",
                 "b49_aa_grey_dark": "#5c5d62", "b49_aa_blue": "#232f5c", "b49_aa_blue_dark": "#131a36"}
SHADE_EXTRA = {"b49_aa_red": "b49_aa_red_dark", "b49_aa_red_dark": "black", "b49_aa_grey": "b49_aa_grey_dark",
               "b49_aa_grey_dark": "black", "b49_aa_blue": "b49_aa_blue_dark", "b49_aa_blue_dark": "black"}

COAT = {"torso": "b49_aa_red", "coat": "b49_aa_red", "sleeve": "b49_aa_red", "forearm": "b49_aa_red",
        "facing": "b49_aa_blue", "cuff": "b49_aa_blue", "collar": "b49_aa_blue", "turnback": "white",
        "lace": "white", "trousers": True, "kilt": "b49_aa_grey", "thigh": "b49_aa_grey", "shin": "b49_aa_grey",
        "feet": "black", "foot_skin": "black", "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass",
        "buttons": "white", "coat_len": 0.17}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass"}
GORDON = {"trousers": False, "kilt": "b49_aa_blue", "skirt_bottom": 0.32, "sett": "b49_green_dark",
          "sett2": "b49_scarlet", "plaid_color": "b49_aa_blue", "thigh": "skin", "shin": "white",
          "facing": "b49_scarlet"}

FACTION = {
    "id": "anglo_allied_army", "level": 65, "age": 6, "name": "Anglo-Allied Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, **COAT},
    "units": {
        "british_redcoats": {
            "name": "British Redcoats", "role": "Firearms infantry", "pose": "b49_charge", "attack": "b49_bayonet",
            **MUSKET, "bayonet": True, "helmet": "b49_shako", "shako_style": "belgic", "helmet_color": "black",
            "plume": "white", "cords": "white",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack"], "knapsack": "black"},
        "highland_pikemen": {
            "name": "Highland Pikemen", "role": "Spear infantry", "pose": "b49_spear", **GORDON,
            "helmet": "b49_tam", "helmet_color": "b49_aa_blue", "toorie": "red", "dicing": "red",
            "pole_style": "pike", "spear_len": 1.6, "busy_L": True, "shield_field": "leather_dark",
            "shield_rim": "b49_brass", "shield_r": 0.14, "emblem": "rings", "add_boss": True,
            "boss_color": "b49_brass", "beard": "hair_red", "hair": "hair_red",
            "gear": ["b49_polearm", "shield", "b49_coat", "b49_tartan"]},
        "riflemen": {
            "name": "Riflemen", "role": "Firearms infantry", "pose": "b49_port", "kneel": "R", "gun_style": "rifle",
            "stock": "wood_dark", "furniture": "b49_brass", "helmet": "b49_shako", "shako_style": "stovepipe",
            "helmet_color": "black", "plume": "b49_green_dark", "coat": "b49_rifle_green", "torso": "b49_rifle_green",
            "sleeve": "b49_rifle_green", "forearm": "b49_rifle_green", "facing": "black", "cuff": "black",
            "collar": "black", "turnback": "b49_rifle_green", "lace": "black", "buttons": "black", "belts": "black",
            "kilt": "b49_rifle_green", "thigh": "b49_rifle_green", "shin": "b49_rifle_green",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "artillery_officers": {
            "name": "Artillery Officers", "role": "Command support", "pose": "b49_staff", "attack": "command",
            "helmet": "b49_bicorne", "helmet_color": "black", "helmet_trim": "gold", "plume": "white",
            "cockade": "black", "coat": "b49_aa_blue", "torso": "b49_aa_blue", "sleeve": "b49_aa_blue",
            "forearm": "b49_aa_blue", "facing": "red", "cuff": "red", "collar": "red", "lace": "gold",
            "turnback": "red", "epaulettes": "gold", "buttons": "gold", "kilt": "white", "thigh": "white",
            "boots": "black", "sash_color": "b49_scarlet", "scabbard": "black", "hilt": "gold",
            "scope_dir": (0.1, -0.4, 0.9),
            "gear": ["b49_telescope", "b49_coat", "b49_sash", "b49_scabbard"]},
        "british_dragoons": {
            "name": "British Dragoons", "role": "Light cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b49_bearskin", "bearskin_h": 0.24, "plume": "white", "cords": "white",
            "bearskin_plate": None, "coat": "b49_aa_red", "facing": "b49_aa_blue", "lace": "b49_brass",
            "kilt": "b49_aa_grey", "thigh": "b49_aa_grey", "boots": "black", "blade_style": "broadsword",
            "gear": ["b49_sword", "b49_coat", "b49_crossbelts"],
            "horse": {"coat": "horse_grey", "mane": "horse_white"},
            "tack": {"cloth": "b49_aa_blue", "cloth_trim": "b49_aa_red"}},
        "highland_infantry": {
            "name": "Highland Infantry", "role": "Firearms infantry", "pose": "b49_port", **MUSKET, **GORDON,
            "bayonet": True, "helmet": "b49_bonnet", "helmet_color": "black", "hackle": "white",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_tartan"]},
        "duke_of_wellington": {
            "name": "Duke of Wellington", "role": "Featured boss", "boss": True, "type": "cavalry",
            "pose": "ride_sword", "attack": "command", "hair": "hair_brown",
            "helmet": "b49_bicorne", "helmet_color": "black", "helmet_trim": "black", "bicorne_fore_aft": True,
            "bicorne_w": 0.24, "cockade": "black", "cockade2": "red",
            "coat": "b49_aa_blue", "torso": "b49_aa_blue", "sleeve": "b49_aa_blue", "forearm": "b49_aa_blue",
            "facing": "b49_aa_blue_dark", "cuff": "b49_aa_blue_dark", "collar": "b49_aa_blue_dark", "lace": None,
            "turnback": "b49_aa_blue_dark", "coat_len": 0.3, "buttons": "gold", "kilt": "white", "thigh": "white",
            "boots": "black", "cloak": "b49_aa_blue_dark", "cloak_collar": "white", "scope_dir": (0.2, -0.6, 0.6),
            "horse": {"coat": "b49_chestnut", "mane": "b49_chestnut_dark"},
            "tack": {"cloth": "b49_aa_blue", "cloth_trim": "gold"},
            "boss_banner": "b49_aa_blue", "boss_banner2": "white", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "b49_aa_red", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_crimson", "boss_ring": "double", "boss_base": "b49_aa_blue_dark",
            "gear": ["b49_telescope", "b49_coat", "b49_cloak"]},
    },
}
