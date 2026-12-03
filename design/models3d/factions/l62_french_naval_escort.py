"""L62 French Naval Escort: the marines and seamen of a French frigate squadron in navy blue,
red and white under the tricolour. French marines in tall round hats with cutlasses, pike
marines in striped shirts and red stocking caps, deck musketeers in bicornes worn fore-and-aft,
a naval signalman with the tricolour, boarding grenadiers throwing lit grenades in short
bearskins, and a marine sharpshooter kneeling in the tops with a bandana."""
import kit

PALETTE_EXTRA = {"b49_fn_navy": "#1d2c5e", "b49_fn_navy_dark": "#0f1838", "b49_fn_red": "#c42b32"}
SHADE_EXTRA = {"b49_fn_navy": "b49_fn_navy_dark", "b49_fn_navy_dark": "black", "b49_fn_red": "red_dark"}

COAT = {"torso": "b49_fn_navy", "coat": "b49_fn_navy", "sleeve": "b49_fn_navy", "forearm": "b49_fn_navy",
        "facing": "b49_fn_red", "turnback": "b49_fn_red", "cuff": "b49_fn_red", "waistcoat": "white",
        "trousers": True, "kilt": "white", "thigh": "white", "shin": "white", "feet": "black", "foot_skin": "black",
        "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass", "buttons": "b49_brass", "coat_len": 0.22}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass"}

FACTION = {
    "id": "french_naval_escort", "level": 62, "age": 6, "name": "French Naval Escort",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, **COAT},
    "units": {
        "french_marines": {
            "name": "French Marines", "role": "Naval infantry", "pose": "sword_ready", "helmet": "b49_roundhat",
            "helmet_color": "black", "helmet_trim": "b49_fn_red", "roundhat_h": 0.13, "cockade": "b49_fn_red",
            "blade_style": "cutlass", "torso": "b49_fn_navy", "sleeve": "b49_fn_navy", "kilt": "white",
            "gear": ["b49_sword", "b49_coat", "b49_crossbelts"]},
        "pike_marines": {
            "name": "Pike Marines", "role": "Spear infantry", "pose": "b49_spear", "helmet": "b49_stocking",
            "helmet_color": "b49_fn_red", "torso": "white", "stripe": "b49_fn_navy", "sleeve": "white",
            "forearm": "white", "kilt": "white", "thigh": "white", "shin": "skin", "feet": "skin", "foot_skin": "skin",
            "sash_color": "b49_fn_red", "pole_style": "pike", "spear_len": 1.45, "moustache": "hair_brown",
            "gear": ["b49_polearm", "b49_stripes", "b49_sash", "b49_moustache"]},
        "deck_musketeers": {
            "name": "Deck Musketeers", "role": "Firearms infantry", "pose": "b49_port", **MUSKET, "bayonet": True,
            "helmet": "b49_bicorne", "helmet_color": "black", "helmet_trim": "white", "bicorne_fore_aft": True,
            "cockade": "b49_fn_navy", "cockade2": "b49_fn_red",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "naval_signalman": {
            "name": "Naval Signalman", "role": "Signal support", "pose": "banner", "helmet": "b49_roundhat",
            "helmet_color": "black", "helmet_trim": "b49_fn_navy", "roundhat_h": 0.06, "torso": "b49_fn_navy",
            "sleeve": "b49_fn_navy", "forearm": "b49_fn_navy", "collar": "white",
            "flag_style": "tricolour", "flag": "b49_fn_navy", "flag2": "white", "flag3": "b49_fn_red",
            "flag_w": 0.4, "flag_h": 0.28, "gear": ["b49_flag", "b49_coat"]},
        "boarding_grenadiers": {
            "name": "Boarding Grenadiers", "role": "Shock infantry", "pose": "throw", "attack": "throw",
            "scale": 1.08, "helmet": "b49_bearskin", "bearskin_h": 0.2, "plume": "b49_fn_red", "cords": "b49_fn_red",
            "epaulettes": "b49_fn_red", "moustache": "hair_black", "jav_dir": (0.02, -0.7, 0.6),
            "gear": ["b49_grenade", "b49_coat", "b49_crossbelts", "b49_moustache"]},
        "marine_sharpshooter": {
            "name": "Marine Sharpshooter", "role": "Firearms infantry", "pose": "b49_port", "kneel": "R", **MUSKET,
            "gun_len": 0.64, "helmet": "b49_bandana", "helmet_color": "b49_fn_red", "torso": "white",
            "stripe": "b49_fn_navy", "sleeve": "white", "forearm": "white", "shin": "skin", "feet": "skin",
            "foot_skin": "skin", "gear": ["b49_musket", "b49_stripes", "b49_powder_horn"]},
    },
}
