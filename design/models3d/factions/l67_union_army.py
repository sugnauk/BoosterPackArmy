"""L67 Union Army (1861-65), American farmland: the Federal volunteer in his dark-blue sack
coat, sky-blue trousers and forage cap, Springfield rifle-musket at shoulder arms with the
blanket roll over his shoulder; a bayonet line levelling the steel; Berdan's green-coated
sharpshooters kneeling with telescope rifles; a field surgeon in frock coat and green sash;
a bronze 12-pounder Napoleon with its red-trimmed gunner; sabre-swinging cavalry in slouch
hats with yellow trim. No boss."""
import kit  # noqa: F401  (parts/band_67_84 registers the gear)

UNION = {"skin": "skin", "hair": "hair_brown", "torso": "b67_union_blue", "torso_detail": "tunic",
         "kilt": "b67_union_blue", "skirt_bottom": 0.36, "hem": "b67_union_dark", "thigh": "b67_sky_blue",
         "shin": "b67_sky_blue", "sleeve": "b67_union_blue", "forearm": "b67_union_blue", "feet": "black",
         "foot_skin": "black", "belt": "black", "buckle": "b67_brass", "helmet": "b67_kepi",
         "helmet_color": "b67_union_blue", "gun_style": "musket", "flag": "b67_union_blue"}

FACTION = {
    "id": "union_army", "level": 67, "age": 6, "name": "Union Army",
    "style": UNION,
    "units": {
        "union_infantry": {
            "name": "Union Infantry", "role": "Firearms infantry", "pose": "b67_shoulder", "beard": "hair_brown",
            "beard_style": "full", "attack": "b67_fire",
            "gear": ["b67_rifle1", "b67_bedroll", "b67_canteen", "b67_buttons"], "canteen": "b67_sky_blue"},
        "union_bayonet_line": {
            "name": "Union Bayonet Line", "role": "Melee infantry", "pose": "b67_charge", "hair": "hair_black",
            "bayonet": True, "muzzle_flash": False, "attack": "b67_bayonet", "pack": "black",
            "gear": ["b67_rifle", "b67_pack", "b67_canteen", "b67_moustache"], "moustache_style": "walrus"},
        "union_sharpshooters": {
            "name": "Union Sharpshooters", "role": "Firearms infantry", "pose": "b67_kneel_aim",
            "torso": "b67_berdan", "kilt": "b67_berdan", "hem": "black", "sleeve": "b67_berdan",
            "forearm": "b67_berdan", "thigh": "b67_berdan", "shin": "leather", "helmet_color": "b67_berdan",
            "gun_style": "scope", "gun_wood": "wood_dark", "beard": "hair_red", "hair": "hair_red",
            "gear": ["b67_rifle", "b67_pack"], "pack": "leather", "badge": None},
        "field_surgeons": {
            "name": "Field Surgeons", "role": "Healing support", "pose": "b67_medic", "helmet": "b67_slouch",
            "helmet_color": "b67_frock_black", "helmet_trim": "black", "kilt": "b67_union_dark",
            "skirt_bottom": 0.24, "torso": "b67_union_dark", "sleeve": "b67_union_dark", "forearm": "b67_union_dark",
            "sash": "green", "beard": "hair_grey", "hair": "hair_grey", "shoulder_boards": True, "boards": "green",
            "medbag": "leather", "gear": ["b67_medbag", "b67_glasses", "b67_buttons", "b67_shoulder_boards"],
            "button_rows": 2},
        "union_artillery": {
            "name": "Union Artillery", "role": "Artillery", "type": "b67_gun", "gun": "field",
            "gun_color": "b67_od", "tube_color": "bronze", "wheel_wood": "b67_od",
            "crew": [{"at": (0.4, 0.16), "heading": 10,
                      "spec": {"pose": "b67_gunner", "torso_trim": "b67_art_red", "cap_band": "b67_art_red",
                               "helmet_trim": "b67_art_red", "beard": "hair_black", "attack": "b67_lanyard",
                               "kilt": "b67_union_blue", "skirt_bottom": 0.41, "gear": ["b67_buttons"]}}]},
        "union_cavalry": {
            "name": "Union Cavalry", "role": "Light cavalry", "type": "cavalry", "pose": "ride_sword",
            "helmet": "b67_slouch", "helmet_color": "b67_frock_black", "helmet_trim": "b67_cav_yellow",
            "hat_pinned": True, "torso_trim": "b67_cav_yellow", "kilt": "b67_union_blue", "boots": "black",
            "beard": "hair_brown", "sword_style": "straight", "blade_shape": "straight", "blade": "b67_steel",
            "hilt": "b67_brass", "blade_len": 0.4, "gear": ["sword", "b67_buttons"], "busy_L": True,
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "tack": {"saddle": "b67_union_blue", "saddle_trim": "b67_cav_yellow"}},
    },
}
