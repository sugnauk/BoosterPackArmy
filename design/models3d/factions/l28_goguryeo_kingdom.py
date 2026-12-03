"""L28 Goguryeo Kingdom: the host of the mountain passes, as in the Anak tomb murals.
Goguryeo indigo and red over iron lamellar: spearmen in tall strip helmets with feather
crests behind round shields, archers in feathered jougwan caps with the short recurved
maekgung, drummers with a big studded drum, the armoured cavalry - riders and horses
both in lamellar - with pennoned lances, and headscarved levy archers. No boss."""
import kit
from parts import band_15_31 as b15

PALETTE_EXTRA = {
    "b15_gog_indigo": "#6059c6", "b15_gog_indigo_dark": "#272359", "b15_gog_indigo_light": "#bdb9f7",
    "b15_gog_red": "#b23a2c", "b15_gog_ochre": "#d2a24c",
}
SHADE_EXTRA = {"b15_gog_indigo": "b15_gog_indigo_dark", "b15_gog_indigo_dark": "black",
               "b15_gog_indigo_light": "b15_gog_indigo", "b15_gog_red": "red_dark", "b15_gog_ochre": "bronze"}

LAM = {"lam": "iron", "lam2": "b15_gog_indigo_dark", "lam_studs": None, "torso_trim": "b15_gog_red"}


@kit.gear("b15_dots", hands="")
def g_dots(k, J, u):
    """Polka-dotted robe of the tomb murals."""
    c = u.get("dots", "b15_gog_red")
    for (x, z) in ((-0.06, 0.62), (0.05, 0.6), (-0.02, 0.54), (0.07, 0.52), (-0.07, 0.5)):
        k.stud((x, -0.088, z), 0.014, c, "spine", n=(0, -1, 0))
    for (x, z) in ((-0.08, 0.38), (0.0, 0.34), (0.08, 0.37)):
        k.stud((x, -0.15, z), 0.014, c, "hips", n=(0, -1, 0.1))


FACTION = {
    "id": "goguryeo_kingdom", "level": 28, "age": 3, "name": "Goguryeo Kingdom",
    "style": {"skin": "skin", "hair": "hair_black", "beard": None, "hair_style": "topknot",
              "torso": "b15_gog_indigo", "torso_detail": "tunic", "kilt": "b15_gog_indigo",
              "hem": "b15_gog_red", "sleeve": "b15_gog_indigo", "thigh": "b15_gog_indigo_light",
              "shin": "b15_gog_indigo_light", "boots": "black", "belt": "b15_gog_red", "buckle": "gold",
              "helmet": "b15_goguryeo_helm", "helmet_trim": "gold", "plume": "b15_feather",
              "flag": "b15_gog_red", "spear_tip": "iron", "blade": "iron", "shaft": "wood_dark",
              "shield_field": "b15_gog_red", "shield_rim": "iron_dark", "emblem": "sun", "emblem_color": "gold"},
    "units": {
        "goguryeo_brawlers": {
            "name": "Goguryeo Brawlers", "role": "Melee infantry", "pose": "brawler", "helmet": None,
            "torso": "skin", "torso_detail": "muscle", "sleeve": None, "kilt": "b15_gog_ochre",
            "hem": "b15_gog_red", "skirt_bottom": 0.33, "boots": None, "feet": "leather", "armbands": "b15_gog_red",
            "gear": ["wraps"]},
        "goguryeo_spearmen": {
            **LAM, "name": "Goguryeo Spearmen", "role": "Spear infantry", "pose": "b15_shieldwall",
            "lam_skirt": True, "spear_len": 1.45, "shield_r": 0.16, "gear": ["spear", "shield", "b15_lamellar"]},
        "archers": {
            "name": "Archers", "role": "Ranged infantry", "pose": "bow", "helmet": "b15_feather_hat",
            "helmet_color": "b15_gog_red", "torso": "b15_gog_ochre", "kilt": "b15_gog_ochre",
            "sleeve": "b15_gog_ochre", "hem": "b15_gog_indigo", "dots": "b15_gog_indigo_dark",
            "bow_recurve": 0.08, "bow_size": 0.26, "bow": "black", "bow_tips": "ivory",
            "quiver_color": "b15_gog_indigo", "gear": ["bow", "quiver", "b15_dots"]},
        "goguryeo_war_drummers": {
            "name": "Goguryeo War Drummers", "role": "Signal support", "pose": "drum", "helmet": "b15_feather_hat",
            "helmet_color": "b15_gog_indigo_dark", "torso": "b15_gog_red", "kilt": "b15_gog_red",
            "sleeve": "b15_gog_red", "hem": "b15_gog_indigo", "dots": "linen_white", "drum_body": "b15_gog_indigo",
            "drum_studs": "gold", "drum_band": "b15_gog_red", "gear": ["b15_war_drum", "b15_dots"]},
        "armoured_cavalry": {
            **LAM, "name": "Armoured Cavalry", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_lance",
            "lam_skirt": True, "spear_len": 1.9, "pennon": "b15_gog_red", "pennon2": "gold", "vamplate": False,
            "attack": "couch", "busy_L": True, "cape": "b15_gog_red", "clasp": "gold",
            "gear": ["b15_lance", "b15_lamellar"],
            "horse": {"coat": "horse_bay", "mane": "horse_black"},
            "build": b15.armoured_horse, "horse_armour": "iron", "horse_armour2": "b15_gog_indigo",
            "tack": {"saddle": None, "cloth": "b15_gog_red", "cloth_trim": "gold",
                     "plume": "b15_gog_red"}},
        "levy_archer": {
            "name": "Levy Archer", "role": "Ranged infantry", "pose": "bow", "helmet": "b15_headscarf",
            "helmet_color": "linen", "torso": "linen", "kilt": "linen", "sleeve": "linen", "hem": "b15_gog_indigo",
            "boots": None, "feet": "leather", "leg_wraps": "b15_gog_indigo_dark", "bow": "wood",
            "quiver_color": "leather", "gear": ["bow", "quiver"]},
    },
}
