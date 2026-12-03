"""L40 Crusader Army: the Third Crusade host before a desert fortress. Crusader white with
the red cross, and the king's red and gold: kettle-hatted footmen with kite shields,
sergeant spearmen in red surcoats, crossbowmen, a tonsured chaplain with a processional
cross, knights in sugarloaf helms with pennoned lances, and a crossbowman with a pavise.
Boss: Richard the Lionheart on foot, crowned great helm, three gold lions on red surcoat and
shield, sword raised; a red war-flag and a ring of flames."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {"b32_cru_red": "#b8282c", "b32_cru_red_dark": "#6c1518"}
SHADE_EXTRA = {"b32_cru_red": "b32_cru_red_dark", "b32_cru_red_dark": "black"}

FACTION = {
    "id": "crusader_army", "level": 40, "age": 4, "name": "Crusader Army",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_white", "torso_detail": "tunic", "sleeve": "b32_white", "kilt": "b32_white",
              "hem": "b32_cru_red", "skirt_bottom": 0.27, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_mail", "shin": "b32_mail", "feet": "leather_dark", "foot_skin": "leather_dark",
              "closed_helmets": CLOSED, "surcoat": "b32_white", "surcoat_emblem": "b32_cross",
              "surcoat_emblem_color": "b32_cru_red", "shield_field": "b32_white", "shield_rim": "leather_dark",
              "emblem": "b32_cross", "emblem_color": "b32_cru_red", "spear_tip": "iron", "blade": "iron",
              "hilt": "iron_dark", "flag": "b32_cru_red"},
    "units": {
        "crusader_footmen": {
            "name": "Crusader Footmen", "role": "Melee infantry", "pose": "sword_ready", "helmet": "b32_kettle",
            "coif": "b32_mail", "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_white",
            "blade_shape": "straight", "blade_len": 0.38, "gear": ["sword", "b32_kite", "b32_surcoat"]},
        "sergeant_spearmen": {
            "name": "Sergeant Spearmen", "role": "Spear infantry", "pose": "phalanx", "helmet": "b32_nasal",
            "coif": "b32_mail", "torso": "b32_mail", "sleeve": "b32_mail", "kilt": "b32_cru_red",
            "surcoat": "b32_cru_red", "surcoat_emblem_color": "b32_white", "beard": None,
            "shield_field": "b32_cru_red", "emblem_color": "b32_white", "spear_len": 1.35,
            "gear": ["spear", "b32_heater", "b32_surcoat"]},
        "crossbowmen": {
            "name": "Crossbowmen", "role": "Ranged infantry", "pose": "b32_xbow", "helmet": "b32_kettle",
            "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_quilt", "hem": "b32_quilt_dark",
            "thigh": "tunic_brown", "shin": "tunic_brown", "gear": ["b32_crossbow", "b32_gambeson"]},
        "crusader_chaplain": {
            "name": "Crusader Chaplain", "role": "Healing support", "pose": "b32_heal", "helmet": "b32_tonsure",
            "hair_under": True, "hair": "hair_grey", "beard": "hair_grey", "torso": "b32_white",
            "kilt": "b32_white", "long_robe": "b32_white", "hem": "b32_white", "cape": "b32_black",
            "clasp": "b32_cru_red", "staff_metal": "gold", "staff_cloth": "b32_cru_red", "buckle": None,
            "belt": "linen", "gear": ["b32_cross_staff", "b32_surcoat"]},
        "crusader_knights": {
            "name": "Crusader Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_great_helm", "helm_top": "sugar", "helm_cross": "gold", "beard": None,
            "torso": "b32_mail", "sleeve": "b32_mail", "kilt": "b32_white", "boots": "b32_mail",
            "spear_len": 1.9, "pennon": "b32_cru_red", "pennon2": "b32_white", "shield_r": 0.13,
            "shield_normal": (0.6, -0.5, 0.05), "gear": ["b32_lance", "b32_heater", "b32_surcoat"],
            "horse": {"coat": "horse_bay", "mane": "horse_black", "blaze": "horse_white"},
            "tack": {"saddle": None, "cloth": "b32_white", "cloth_trim": "b32_cru_red"}},
        "crusader_crossbowman": {
            "name": "Crusader Crossbowman", "role": "Ranged infantry", "pose": "b32_xbow", "helmet": "b32_coif",
            "torso": "b32_cru_red", "sleeve": "b32_mail", "kilt": "b32_cru_red", "hem": "b32_white",
            "pavise": "b32_white", "pavise_emblem": "b32_cross", "pavise_emblem_color": "b32_cru_red",
            "gear": ["b32_crossbow", "b32_pavise"]},
        "richard_the_lionheart": {
            "name": "Richard the Lionheart", "role": "Featured boss", "boss": True, "pose": "sword_strike",
            "helmet": "b32_great_helm", "helm_crown": "gold", "helm_cross": "gold", "helmet_trim": "gold",
            "beard": None, "torso": "b32_mail", "sleeve": "b32_mail", "kilt": "b32_cru_red", "hem": "gold",
            "bracers": "gold", "surcoat": "b32_cru_red", "surcoat_emblem": "b32_lions",
            "surcoat_emblem_color": "gold", "surcoat_emblem_size": 0.85, "cape": "b32_cru_red", "clasp": "gold",
            "blade": "b32_white", "hilt": "gold", "blade_shape": "straight", "blade_len": 0.44,
            "shield_r": 0.15, "shield_field": "b32_cru_red", "shield_rim": "gold", "emblem": "b32_lions",
            "emblem_color": "gold", "gear": ["sword", "b32_heater", "b32_surcoat"],
            "boss_banner": "b32_cru_red", "boss_banner2": "gold", "boss_banner_style": "square",
            "boss_emblem": "cross", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_crimson", "glow2": "glow_gold", "boss_ring": "flames", "boss_base": "b32_cru_red_dark"},
    },
}
