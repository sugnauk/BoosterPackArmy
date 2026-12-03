"""L39 Knights Templar: the Order in a crusader redoubt. White and black with the red cross
pattee: coifed sergeant brawlers, black-robed sergeants with spears and the beauseant
shield, turcopole slingers, a drummer, white-mantled knights in great helms with lances, and
levy archers. No boss."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {"b32_tem_red": "#b3242c", "b32_tem_red_dark": "#691419", "b32_tem_sand": "#b89a6a"}
SHADE_EXTRA = {"b32_tem_red": "b32_tem_red_dark", "b32_tem_red_dark": "black", "b32_tem_sand": "leather_light"}

FACTION = {
    "id": "knights_templar", "level": 39, "age": 4, "name": "Knights Templar",
    "style": {"skin": "skin_tan", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b32_black", "torso_detail": "tunic", "sleeve": "b32_black", "kilt": "b32_black",
              "hem": "b32_black", "skirt_bottom": 0.26, "belt": "leather_dark", "buckle": "iron",
              "thigh": "b32_mail", "shin": "b32_mail", "feet": "leather_dark", "foot_skin": "leather_dark",
              "closed_helmets": CLOSED, "surcoat_emblem": "b32_pattee", "surcoat_emblem_color": "b32_tem_red",
              "shield_field": "b32_white", "shield_rim": "b32_black", "emblem": "b32_chief", "emblem_color": "b32_black",
              "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark", "flag": "b32_white"},
    "units": {
        "knights_templar_brawlers": {
            "name": "Knights Templar Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": "b32_coif",
            "torso": "b32_black", "kilt": "b32_black", "sleeve": "b32_mail", "surcoat": "b32_black",
            "thigh": "b32_black", "shin": "b32_black", "gear": ["wraps", "b32_surcoat"]},
        "sergeants": {
            "name": "Sergeants", "role": "Melee infantry", "pose": "spear_ready", "helmet": "b32_kettle",
            "coif": "b32_mail", "torso": "b32_mail", "sleeve": "b32_mail", "kilt": "b32_black", "surcoat": "b32_black",
            "spear_len": 1.35, "gear": ["spear", "b32_heater", "b32_surcoat"]},
        "knights_templar_skirmishers": {
            "name": "Knights Templar Skirmishers", "role": "Skirmisher", "pose": "sling", "helmet": "b32_turban",
            "helmet_color": "b32_white", "skin": "skin_dark", "hair": "hair_black", "beard": "hair_black",
            "torso": "b32_tem_sand", "sleeve": None, "kilt": "b32_tem_sand", "hem": "b32_tem_red",
            "thigh": "skin_dark", "shin": "skin_dark", "feet": "leather", "strap": "leather", "gear": ["sling"]},
        "knights_templar_war_drummers": {
            "name": "Knights Templar War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b32_coif",
            "torso": "b32_black", "kilt": "b32_black", "surcoat": "b32_black", "strap": "leather",
            "drum_body": "b32_white", "drum_r": 0.11, "gear": ["drum", "b32_surcoat"]},
        "templar_knights": {
            "name": "Templar Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_great_helm", "helm_cross": "b32_tem_red", "beard": None, "torso": "b32_mail",
            "sleeve": "b32_mail", "kilt": "b32_white", "hem": "b32_white", "boots": "b32_mail",
            "surcoat": "b32_white", "cape": "b32_white", "clasp": "b32_tem_red", "spear_len": 1.9,
            "pennon": "b32_white", "pennon2": "b32_black", "shield_r": 0.13, "shield_normal": (0.6, -0.5, 0.05),
            "emblem": "b32_pattee", "emblem_color": "b32_tem_red", "gear": ["b32_lance", "b32_heater", "b32_surcoat"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": None, "cloth": "b32_white", "cloth_trim": "b32_tem_red"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "b32_hood",
            "helmet_color": "tunic_brown", "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_quilt",
            "hem": "b32_quilt_dark", "thigh": "tunic_brown", "shin": "tunic_brown", "bow": "wood",
            "arrow_tip": "iron", "gear": ["bow", "quiver", "b32_gambeson"]},
    },
}
