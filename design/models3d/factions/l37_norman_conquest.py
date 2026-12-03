"""L37 Norman Conquest: Duke William's army on the slopes below the Hastings ridge (1066).
Norman red and gold over mail: kite-shielded swordsmen, spearmen in coifs, archers in felt
caps, Bishop Odo's papal banner, heavy knights with pennoned lances and a gonfanon standard
bearer. Boss: William the Conqueror on his black charger, gilt-trimmed nasal helm, red cloak,
mace raised over a kite shield with the two lions of Normandy; the papal banner on his back."""
import kit
from parts.band_32_48 import CLOSED

PALETTE_EXTRA = {
    "b32_wil_red": "#a8282a", "b32_wil_red_dark": "#621617",
}
SHADE_EXTRA = {"b32_wil_red": "b32_wil_red_dark", "b32_wil_red_dark": "black"}

FACTION = {
    "id": "norman_conquest", "level": 37, "age": 4, "name": "Norman Conquest",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "b32_wil_red", "torso_detail": "tunic",
              "sleeve": "b32_wil_red", "kilt": "b32_wil_red", "hem": "gold", "skirt_bottom": 0.27,
              "belt": "leather_dark", "buckle": "gold", "thigh": "b32_wil_red_dark", "shin": "b32_wil_red_dark",
              "leg_wraps": "leather_dark", "feet": "leather", "foot_skin": "leather", "closed_helmets": CLOSED,
              "shield_field": "b32_wil_red", "shield_rim": "leather_dark", "emblem_color": "gold",
              "spear_tip": "iron", "blade": "iron", "hilt": "iron_dark", "flag": "b32_wil_red"},
    "units": {
        "norman_swordsmen": {
            "name": "Norman Swordsmen", "role": "Melee infantry", "pose": "sword_strike", "helmet": "b32_nasal",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "skirt_bottom": 0.24, "blade_shape": "straight", "blade_len": 0.4,
            "emblem": "b32_bend", "gear": ["sword", "b32_kite", "b32_mail"]},
        "norman_spearmen": {
            "name": "Norman Spearmen", "role": "Spear infantry", "pose": "spear_ready", "helmet": "b32_nasal",
            "coif": "b32_mail", "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_wil_red",
            "kilt": "b32_mail", "hem": "b32_mail_dark", "shield_field": "b32_white", "emblem": "b32_cross",
            "emblem_color": "b32_wil_red", "spear_len": 1.4, "gear": ["spear", "b32_kite", "b32_mail"]},
        "norman_archers": {
            "name": "Norman Archers", "role": "Ranged infantry", "pose": "bow", "helmet": "cap",
            "helmet_color": "b32_wil_red", "torso": "b32_quilt", "sleeve": "b32_quilt", "kilt": "b32_quilt",
            "hem": "b32_wil_red", "bow": "wood", "arrow_tip": "iron", "fletch": "b32_wil_red",
            "gear": ["bow", "quiver", "b32_gambeson"]},
        "bishops_banner": {
            "name": "Bishop's Banner", "role": "Signal support", "pose": "banner", "helmet": "b32_mitre",
            "hair": "hair_grey", "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail",
            "kilt": "b32_white", "long_robe": "b32_white", "hem": "gold", "cape": "b32_wil_red", "clasp": "gold",
            "banner_style": "vexillum", "flag": "b32_white", "flag2": "gold", "banner_emblem": "b32_cross",
            "banner_emblem_color": "gold", "gear": ["b32_banner", "b32_mail"]},
        "norman_heavy_knights": {
            "name": "Norman Heavy Knights", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "helmet": "b32_nasal", "helmet_trim": "gold", "coif": "b32_mail", "torso": "b32_mail",
            "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail", "hem": "b32_mail_dark",
            "boots": "b32_mail", "cape": "b32_wil_red", "clasp": "gold", "spear_len": 1.85, "pennon": "b32_wil_red",
            "pennon2": "gold", "shield_r": 0.13, "shield_normal": (0.6, -0.5, 0.05), "emblem": "b32_bayeux",
            "gear": ["b32_lance", "b32_kite", "b32_mail"],
            "horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
            "tack": {"saddle": None, "cloth": "b32_wil_red", "cloth_trim": "gold"}},
        "norman_standard_bearer": {
            "name": "Norman Standard Bearer", "role": "Signal support", "pose": "banner", "helmet": "b32_nasal",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail",
            "hem": "b32_mail_dark", "banner_style": "tails", "banner_tip": "spear", "flag": "gold",
            "flag2": "b32_wil_red", "banner_emblem": "b32_cross", "banner_emblem_color": "b32_wil_red",
            "spear_tip": "iron", "gear": ["b32_banner", "b32_mail"]},
        "william_the_conqueror": {
            "name": "William the Conqueror", "role": "Featured boss", "boss": True, "type": "cavalry",
            "pose": "ride_sword", "helmet": "b32_nasal", "helmet_trim": "gold", "coif": "b32_mail",
            "torso": "b32_mail", "torso_detail": None, "sleeve": "b32_mail", "kilt": "b32_mail", "hem": "gold",
            "boots": "b32_mail", "bracers": "gold", "cape": "b32_wil_red", "clasp": "gold",
            "mace_head": "gold", "mace_style": "flanged", "mace_len": 0.32, "shield_r": 0.14,
            "shield_normal": (0.6, -0.5, 0.05), "shield_field": "b32_wil_red", "shield_rim": "gold",
            "emblem": "b32_lions", "lions": 2, "shield_boss": None, "gear": ["mace", "b32_kite", "b32_mail"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"saddle": None, "cloth": "b32_wil_red", "cloth_trim": "gold", "bit": "gold"},
            "boss_banner": "b32_white", "boss_banner2": "gold", "boss_banner_style": "swallow",
            "boss_emblem": "cross", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_red", "boss_ring": "spiked", "boss_base": "b32_wil_red_dark"},
    },
}
