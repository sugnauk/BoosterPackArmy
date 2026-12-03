"""L64 British Army: Wellington's Peninsular army in madder red with white crossbelts and grey
trousers. Redcoats in stovepipe shakos firing by volley, Highland infantry in feather bonnets,
kilts and plaid charging with the bayonet, 95th riflemen in dark green firing the Baker rifle,
a drummer with the regimental drum, light dragoons in Tarleton helmets, and hussars in fur
busbies with the pelisse slung over the shoulder."""
import kit

PALETTE_EXTRA = {"b49_br_red": "#b3262b", "b49_br_red_dark": "#6c1418", "b49_br_grey": "#8d8e94",
                 "b49_br_grey_dark": "#5c5d62", "b49_br_yellow": "#e0b83a"}
SHADE_EXTRA = {"b49_br_red": "b49_br_red_dark", "b49_br_red_dark": "black", "b49_br_grey": "b49_br_grey_dark",
               "b49_br_grey_dark": "black", "b49_br_yellow": "bronze"}

COAT = {"torso": "b49_br_red", "coat": "b49_br_red", "sleeve": "b49_br_red", "forearm": "b49_br_red",
        "facing": "b49_br_yellow", "cuff": "b49_br_yellow", "collar": "b49_br_yellow", "turnback": "white",
        "lace": "white", "trousers": True, "kilt": "b49_br_grey", "thigh": "b49_br_grey", "shin": "b49_br_grey",
        "feet": "black", "foot_skin": "black", "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass",
        "buttons": "white", "coat_len": 0.17}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass"}

FACTION = {
    "id": "british_army", "level": 64, "age": 6, "name": "British Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, **COAT},
    "units": {
        "british_redcoats": {
            "name": "British Redcoats", "role": "Firearms infantry", "pose": "b49_port", **MUSKET, "bayonet": True,
            "helmet": "b49_shako", "shako_style": "stovepipe", "helmet_color": "black", "plume": "white",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack"], "knapsack": "black"},
        "highland_infantry": {
            "name": "Highland Infantry", "role": "Firearms infantry", "pose": "b49_charge", "attack": "b49_bayonet",
            **MUSKET, "bayonet": True, "helmet": "b49_bonnet", "helmet_color": "black", "hackle": "white",
            "trousers": False, "kilt": "b49_green_dark", "skirt_bottom": 0.32, "sett": "b49_navy", "sett2": "black",
            "thigh": "skin", "shin": "red", "plaid_color": "b49_green_dark", "facing": "b49_br_yellow",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_tartan"]},
        "riflemen": {
            "name": "Riflemen", "role": "Firearms infantry", "pose": "b49_port", "gun_style": "rifle",
            "stock": "wood_dark", "furniture": "b49_brass", "helmet": "b49_shako", "shako_style": "stovepipe",
            "helmet_color": "black", "plume": "b49_green_dark", "cords": "b49_green_dark",
            "coat": "b49_rifle_green", "torso": "b49_rifle_green", "sleeve": "b49_rifle_green",
            "forearm": "b49_rifle_green", "facing": "black", "cuff": "black", "collar": "black",
            "turnback": "b49_rifle_green", "lace": "black", "buttons": "black", "belts": "black",
            "kilt": "b49_rifle_green", "thigh": "b49_rifle_green", "shin": "b49_rifle_green",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_powder_horn"]},
        "military_drummers": {
            "name": "Military Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_shako",
            "shako_style": "stovepipe", "helmet_color": "black", "pompom": "white", "coat": "b49_br_yellow",
            "torso": "b49_br_yellow", "sleeve": "b49_br_yellow", "forearm": "b49_br_yellow", "facing": "b49_br_red",
            "cuff": "b49_br_red", "collar": "b49_br_red", "wings": "b49_br_red", "lace": "white",
            "drum_style": "side", "drum_body": "b49_br_yellow", "drum_hoop": "b49_br_red", "drum_cord": "white",
            "drum_emblem": "b49_br_red", "gear": ["b49_drum", "b49_coat"]},
        "light_dragoons": {
            "name": "Light Dragoons", "role": "Light cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b49_tarleton", "helmet_color": "black", "turban": "b49_br_red", "crest": "b49_fur_black",
            "plume": "white", "coat": "b49_navy", "torso": "b49_navy", "sleeve": "b49_navy", "forearm": "b49_navy",
            "facing": "b49_br_red", "cuff": "b49_br_red", "collar": "b49_br_red", "lace": "white",
            "kilt": "white", "thigh": "white", "boots": "black", "blade_style": "sabre",
            "gear": ["b49_sword", "b49_coat"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"cloth": "b49_navy", "cloth_trim": "b49_br_red"}},
        "british_light_cavalry": {
            "name": "British Light Cavalry", "role": "Light cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b49_busby", "helmet_color": "b49_fur_brown", "busby_bag": "b49_br_red", "plume": "white",
            "cords": "b49_br_yellow", "coat": "b49_navy", "torso": "b49_navy", "sleeve": "b49_navy",
            "forearm": "b49_navy", "facing": "white", "lace": "b49_br_yellow", "coat_len": 0.1,
            "pelisse": "b49_navy", "pelisse_fur": "white", "kilt": "white", "thigh": "white", "boots": "black",
            "blade_style": "sabre", "moustache": "hair_brown", "sash_color": "b49_br_red",
            "gear": ["b49_sword", "b49_coat", "b49_pelisse", "b49_sash", "b49_moustache"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"cloth": "b49_br_red", "cloth_trim": "b49_br_yellow"}},
    },
}
