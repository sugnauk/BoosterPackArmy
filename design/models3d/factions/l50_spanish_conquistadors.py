"""L50 Spanish Conquistadors: Cortés's company on the Tenochtitlan causeway in Castilian crimson
and gold over bright steel. Sword-and-buckler men (rodeleros) in comb morions and breastplates,
pikemen in cabassets, arquebusiers with the bandolier of "apostles", a Franciscan field chaplain
with the processional cross, mounted conquistadors with couched lances on caparisoned horses,
and Tlaxcalan allies under the white heron with their own spears and feather shields. Boss:
Hernán Cortés in gilded morion and blackened armour, rapier raised, under a black banner with
the red cross."""
import kit

PALETTE_EXTRA = {"b49_sp_red": "#a81f2b", "b49_sp_red_dark": "#64111a", "b49_sp_yellow": "#e3b53b",
                 "b49_friar": "#6d5f50", "b49_friar_dark": "#4a4036"}
SHADE_EXTRA = {"b49_sp_red": "b49_sp_red_dark", "b49_sp_red_dark": "black", "b49_sp_yellow": "bronze",
               "b49_friar": "b49_friar_dark", "b49_friar_dark": "black"}

SPAIN = {"trousers": True, "kilt": "b49_sp_red", "thigh": "b49_sp_red", "shin": "b49_sp_yellow",
         "boots": None, "feet": "leather_dark"}

FACTION = {
    "id": "spanish_conquistadors", "level": 50, "age": 5, "name": "Spanish Conquistadors",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b49_sp_yellow", "torso_detail": "tunic", "sleeve": "b49_sp_red", "forearm": "b49_sp_yellow",
              "belt": "leather_dark", "buckle": "b49_brass", **SPAIN, "helmet_color": "b49_steel",
              "helmet_trim": "b49_brass", "cuirass": "b49_steel", "cuirass_trim": "b49_brass",
              "blade": "b49_steel", "spear_tip": "b49_steel", "shield_field": "b49_steel", "shield_rim": "b49_brass"},
    "units": {
        "sword_and_buckler_men": {
            "name": "Sword-and-Buckler Men", "role": "Shield infantry", "pose": "sword_ready", "busy_L": True,
            "helmet": "b49_morion", "plume": "b49_sp_red", "blade_style": "broadsword", "shield_r": 0.13,
            "gear": ["b49_sword", "b49_buckler", "b49_cuirass"]},
        "spanish_pikemen": {
            "name": "Spanish Pikemen", "role": "Spear infantry", "pose": "b49_pike_up", "attack": "pike",
            "helmet": "b49_cabasset", "pole_style": "pike", "spear_len": 2.25, "spear_grip": 0.2, "tassets": True,
            "sleeve": "b49_sp_yellow", "forearm": "b49_sp_red", "pole_tassel": "b49_sp_red",
            "gear": ["b49_polearm", "b49_cuirass"]},
        "arquebusiers": {
            "name": "Arquebusiers", "role": "Firearms infantry", "pose": "b49_port", "helmet": "b49_morion",
            "gun_style": "arquebus", "stock": "wood", "barrel": "iron", "match": "linen", "torso": "b49_sp_red",
            "sleeve": "b49_sp_yellow", "forearm": "b49_sp_yellow", "kilt": "b49_sp_yellow", "thigh": "b49_sp_yellow",
            "shin": "b49_sp_red", "torso_detail": "scale", "torso_hi": "b49_sp_red_dark",
            "gear": ["b49_musket", "b49_bandolier"]},
        "field_chaplain": {
            "name": "Field Chaplain", "role": "Healing support", "pose": "b49_staff", "helmet": "b49_tonsure",
            "helmet_color": "b49_friar", "torso": "b49_friar", "kilt": "b49_friar", "long_robe": "b49_friar",
            "sleeve": "b49_friar", "forearm": "b49_friar", "hem": "b49_friar_dark", "belt": "white", "buckle": None,
            "beard": None, "feet": "leather", "trousers": False, "thigh": "b49_friar", "shin": "b49_friar",
            "cross_color": "gold", "necklace": "wood", "gear": ["b49_cross_staff", "necklace"]},
        "mounted_conquistadors": {
            "name": "Mounted Conquistadors", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "attack": "couch", "helmet": "b49_morion", "plume": "b49_sp_yellow", "busy_L": True,
            "spear_len": 1.8, "spear_tip": "b49_steel", "boots": "leather_dark", "cape": "b49_sp_red",
            "clasp": "gold", "gear": ["spear", "b49_cuirass"],
            "horse": {"coat": "horse_grey", "mane": "horse_white"},
            "tack": {"saddle": None, "cloth": "b49_sp_red", "cloth_trim": "b49_sp_yellow", "plume": "b49_sp_yellow"}},
        "tlaxcalan_allied_spearmen": {
            "name": "Tlaxcalan Allied Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "band",
            "band": "red", "feathers": ["b49_feather_white", "b49_feather_white", "b49_feather_white"],
            "skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": "white", "sleeve": None,
            "forearm": None, "trousers": False, "kilt": "red", "hem": "white", "skirt_bottom": 0.3,
            "thigh": None, "shin": None, "feet": "leather_light", "belt": "white", "buckle": None,
            "spear_head_style": "broad", "spear_head": 0.2, "spear_tip": "b49_obsidian", "spear_len": 1.3,
            "sauroter": False, "shield_field": "red", "shield_rim": "b49_feather_white", "shield_r": 0.15,
            "emblem": "b49_heron", "emblem_color": "b49_feather_white", "fringe": "b49_feather_white", "fringe2": "red",
            "gear": ["spear", "b49_chimalli", "b49_quilted"]},
        "hernan_cortes": {
            "name": "Hernán Cortés", "role": "Featured boss", "boss": True, "pose": "sword_strike", "busy_L": True,
            "helmet": "b49_morion", "helmet_color": "b49_steel_dark", "helmet_trim": "gold", "plume": "white",
            "cuirass": "b49_steel_dark", "cuirass_trim": "gold", "tassets": True, "pauldrons": "b49_steel_dark",
            "torso": "b49_sp_red", "sleeve": "b49_sp_red", "forearm": "b49_steel_dark", "bracers": "gold",
            "cape": "b49_sp_red_dark", "clasp": "gold", "boots": "leather_dark", "thigh": "black", "kilt": "black",
            "blade_style": "rapier", "hilt": "gold", "shield_field": "b49_steel_dark", "shield_rim": "gold",
            "shield_r": 0.13, "sash_color": "b49_sp_red",
            "boss_banner": "black", "boss_banner2": "b49_sp_red", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "b49_sp_red", "boss_trim": "gold",
            "glow": "glow_orange", "glow2": "glow_red", "boss_ring": "flames", "boss_base": "b49_sp_red_dark",
            "gear": ["b49_sword", "b49_buckler", "b49_cuirass", "b49_sash"]},
    },
}
