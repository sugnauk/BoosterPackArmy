"""L68 Union High Command, a railway supply depot: Federal infantry in the sky-blue caped
greatcoat with rifles at right-shoulder shift; the Iron Brigade-style Union Guards in black
Hardee hats, frock coats, white gloves and leggings; sharpshooters aiming telescope-sighted
rifles; ambulance-corps medics with green bands; carbine cavalry on grey horses; a Military
Telegraph operator in shirtsleeves and waistcoat tapping a field key, wire reel on his back.
Boss: Abraham Lincoln in stovepipe hat, black frock coat and chin beard, cane raised; a
blue starred banner and a blue double ring."""
import kit

UNION = {"skin": "skin", "hair": "hair_brown", "torso": "b67_union_blue", "torso_detail": "tunic",
         "kilt": "b67_union_blue", "skirt_bottom": 0.36, "hem": "b67_union_dark", "thigh": "b67_sky_blue",
         "shin": "b67_sky_blue", "sleeve": "b67_union_blue", "forearm": "b67_union_blue", "feet": "black",
         "foot_skin": "black", "belt": "black", "buckle": "b67_brass", "helmet": "b67_kepi",
         "helmet_color": "b67_union_blue", "gun_style": "musket", "flag": "b67_union_blue"}

FACTION = {
    "id": "union_high_command", "level": 68, "age": 6, "name": "Union High Command",
    "style": UNION,
    "units": {
        "union_infantry": {
            "name": "Union Infantry", "role": "Firearms infantry", "pose": "b67_slope", "attack": "b67_fire",
            "torso": "b67_sky_blue", "kilt": "b67_sky_blue", "skirt_bottom": 0.24, "hem": "b67_union_blue",
            "sleeve": "b67_sky_blue", "forearm": "b67_sky_blue", "coat_cape": "b67_sky_blue",
            "beard": "hair_brown", "beard_style": "full",
            "gear": ["b67_rifle1", "b67_coat_cape", "b67_canteen", "b67_buttons"], "button_rows": 2},
        "union_guards": {
            "name": "Union Guards", "role": "Elite infantry", "pose": "b67_port", "scale": 1.08,
            "helmet": "b67_slouch", "helmet_color": "black", "helmet_trim": "b67_union_blue", "hat_pinned": True,
            "plume": "black", "badge": "disc", "badge_color": "b67_brass", "kilt": "b67_union_dark",
            "skirt_bottom": 0.28, "torso": "b67_union_dark", "sleeve": "b67_union_dark", "forearm": "b67_union_dark",
            "hands": "white", "leg_wraps": "white", "bayonet": True, "attack": "b67_fire",
            "moustache": "hair_brown", "cross_belt": "black",
            "gear": ["b67_rifle", "b67_cross_belt", "b67_buttons", "b67_moustache", "b67_pack"], "pack": "black",
            "pack_roll": "b67_sky_blue"},
        "sharpshooters": {
            "name": "Sharpshooters", "role": "Firearms infantry", "pose": "b67_aim", "helmet": "b67_slouch",
            "helmet_color": "leather_dark", "helmet_trim": "leather", "scope": True, "gun_wood": "wood_dark",
            "beard": "hair_black", "hair": "hair_black", "torso_trim": None, "shin": "leather_dark",
            "gear": ["b67_rifle", "b67_canteen", "b67_bedroll"], "bedroll": "b67_berdan"},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b67_medic", "helmet_trim": "green",
            "armband": "green", "armband_cross": False, "medbag": "leather", "hair": "hair_red",
            "gear": ["b67_medbag", "b67_armband", "b67_canteen"]},
        "union_cavalry": {
            "name": "Union Cavalry", "role": "Light cavalry", "type": "cavalry", "pose": "b67_ride_port",
            "gun_style": "carbine", "torso_trim": "b67_cav_yellow", "boots": "black", "helmet_trim": "b67_cav_yellow",
            "beard": "hair_brown", "beard_style": "full", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_buttons"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": "b67_union_blue", "saddle_trim": "b67_cav_yellow"}},
        "telegraph_operator": {
            "name": "Telegraph Operator", "role": "Signal support", "pose": "b67_signal", "helmet": "b67_homburg",
            "helmet_color": "b67_frock_black", "torso": "b67_waistcoat", "torso_detail": "tunic",
            "sleeve": "b67_shirt", "forearm": "b67_shirt", "armbands": "red", "kilt": "b67_frock_black",
            "skirt_bottom": 0.4, "thigh": "b67_frock_black", "shin": "b67_frock_black", "hair": "hair_red",
            "moustache": "hair_red", "gear": ["b67_key", "b67_wire_reel", "b67_moustache", "b67_bow_tie"],
            "tie": "black"},
        "abraham_lincoln": {
            "name": "Abraham Lincoln", "role": "Featured boss", "boss": True, "pose": "b67_hold",
            "helmet": "b67_tophat", "helmet_color": "black", "skin": "skin_tan", "hair": "hair_black",
            "torso": "b67_frock_black", "kilt": "b67_frock_black", "skirt_bottom": 0.2, "hem": "black",
            "sleeve": "b67_frock_black", "forearm": "b67_frock_black", "thigh": "black", "shin": "black",
            "beard_color": "hair_black", "tie": "black", "gun_dir": (0, -0.25, 1), "attack": "command",
            "gear": ["b67_cane", "b67_chin_beard", "b67_bow_tie"],
            "boss_banner": "b67_navy_blue", "boss_banner2": "red", "boss_banner_style": "square",
            "boss_emblem": "star", "boss_emblem_color": "white", "boss_trim": "gold",
            "glow": "glow_blue", "glow2": "glow_white", "boss_ring": "double", "boss_base": "b67_union_dark"},
    },
}
