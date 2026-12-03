"""L61 Russian Empire: Suvorov's and Kutuzov's army in dark green with red facings. Bare-fisted
peasant brawlers in red kosovorotka shirts, opolchenie militia spearmen in grey kaftans with the
cross on their caps, grenadiers in the tall brass Pavlovsky mitre charging with the bayonet, a
drummer with the brass drum and red-and-white lace, Don Cossacks in tall papakhas with long
lances on shaggy ponies, and a Bashkir archer with the composite bow and fur-trimmed cap."""
import kit

PALETTE_EXTRA = {"b49_ru_green": "#1f4a32", "b49_ru_green_dark": "#122d1e", "b49_ru_grey": "#7d7b72",
                 "b49_ru_grey_dark": "#53524b", "b49_ru_red": "#b8282b"}
SHADE_EXTRA = {"b49_ru_green": "b49_ru_green_dark", "b49_ru_green_dark": "black", "b49_ru_grey": "b49_ru_grey_dark",
               "b49_ru_grey_dark": "black", "b49_ru_red": "red_dark"}

COAT = {"torso": "b49_ru_green", "coat": "b49_ru_green", "sleeve": "b49_ru_green", "forearm": "b49_ru_green",
        "facing": "b49_ru_red", "turnback": "b49_ru_red", "cuff": "b49_ru_red", "trousers": True, "kilt": "white",
        "thigh": "white", "shin": "black", "feet": "black", "foot_skin": "black", "torso_detail": "tunic",
        "belt": "b49_belt", "buckle": "b49_brass"}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass", "bayonet": True}

FACTION = {
    "id": "russian_empire", "level": 61, "age": 6, "name": "Russian Empire",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full", **COAT},
    "units": {
        "russian_brawlers": {
            "name": "Russian Brawlers", "role": "Melee infantry", "pose": "brawler", "torso": "b49_ru_red",
            "torso_detail": "tunic", "sleeve": "b49_ru_red", "forearm": "skin", "kilt": "b49_ru_grey",
            "thigh": "b49_ru_grey", "shin": "linen", "leg_wraps": "linen_dark", "feet": "leather_light",
            "foot_skin": "leather_light", "belt": "white", "buckle": None, "hair": "hair_red", "beard": "hair_red",
            "helmet": "b49_flatcap", "helmet_color": "b49_ru_grey_dark", "plume": None},
        "russian_spearmen": {
            "name": "Russian Spearmen", "role": "Spear infantry", "pose": "b49_pike_up", "attack": "pike",
            "helmet": "b49_fur_hat", "helmet_color": "b49_ru_grey", "helmet_trim": "b49_fur_black",
            "torso": "b49_ru_grey", "sleeve": "b49_ru_grey", "forearm": "b49_ru_grey", "kilt": "b49_ru_grey",
            "skirt_bottom": 0.18, "thigh": "b49_ru_grey_dark", "boots": "black", "belt": "b49_ru_red", "buckle": None,
            "cross_color": "b49_brass", "pole_style": "pike", "spear_len": 2.0, "spear_grip": 0.25,
            "gear": ["b49_polearm", "b49_cross_badge"]},
        "grenadiers": {
            "name": "Grenadiers", "role": "Shock infantry", "pose": "b49_charge", "attack": "b49_bayonet",
            "scale": 1.08, **MUSKET, "helmet": "b49_mitre", "mitre_h": 0.3, "helmet_color": "b49_brass",
            "helmet_cloth": "b49_ru_red", "pompom": "white", "mitre_badge": "black", "beard": None,
            "moustache": "hair_brown", "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_moustache"]},
        "russian_war_drummers": {
            "name": "Russian War Drummers", "role": "Signal support", "pose": "drum", "beard": None,
            "helmet": "b49_shako", "helmet_color": "black", "pompom": "white", "wings": "b49_ru_red",
            "lace": "white", "drum_style": "side", "drum_body": "b49_brass", "drum_hoop": "b49_ru_green",
            "drum_cord": "white", "drum_emblem": "black", "gear": ["b49_drum", "b49_coat"]},
        "cossacks": {
            "name": "Cossacks", "role": "Light cavalry", "type": "cavalry", "pose": "ride_lance", "attack": "couch",
            "helmet": "b49_papakha", "helmet_color": "b49_fur_black", "helmet_top": "b49_ru_red",
            "helmet_trim": "white", "torso": "b49_navy", "sleeve": "b49_navy", "forearm": "b49_navy",
            "kilt": "b49_navy", "thigh": "b49_navy", "boots": "black", "spear_len": 2.0, "spear_tip": "b49_steel",
            "moustache": "hair_black", "beard": "hair_black", "sash_color": "b49_ru_red",
            "gear": ["spear", "b49_sash", "b49_moustache"],
            "horse": {"coat": "horse_bay_dark", "mane": "horse_black"},
            "tack": {"cloth": "b49_ru_red", "cloth_trim": "black"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "b49_fur_hat",
            "helmet_color": "white", "helmet_trim": "b49_fur_brown", "skin": "skin_tan", "hair": "hair_black",
            "beard": "hair_black", "torso": "b49_ru_red", "sleeve": "b49_ru_red", "forearm": "b49_ru_red",
            "kilt": "b49_ru_red", "skirt_bottom": 0.18, "thigh": "white", "boots": "leather_dark", "belt": "leather",
            "buckle": None, "bow_size": 0.3, "bow_recurve": 0.07, "bow": "leather_dark", "bow_tips": "bone",
            "quiver_color": "leather", "fletch": "white", "gear": ["bow", "quiver"]},
    },
}
