"""L6 Egyptian New Kingdom: white linen kilts with pleated aprons, blue/white
striped nemes headcloths, gold and lapis collars, tall hide shields, khopesh."""
import kit
from kit import Vector

PALETTE_EXTRA = {
    "egy_linen": "#f1ead8", "egy_blue": "#2d5f8c", "egy_blue_dark": "#1b3b5a",
    "egy_horse": "#b27b47", "egy_horse_dark": "#7a4e2a",
}
SHADE_EXTRA = {"egy_linen": "linen", "egy_blue": "egy_blue_dark", "egy_blue_dark": "black",
               "egy_horse": "egy_horse_dark"}

# levy: two-handed low spear thrust, no shield
kit.POSES["egy_levy_thrust"] = {
    "lean": 6, "twist": -14, "head": (0, 0, 10),
    "elbow_R": (-0.25, 0.07, 0.70), "wrist_R": (-0.21, -0.02, 0.80),
    "elbow_L": (0.21, -0.09, 0.53), "wrist_L": (0.17, -0.21, 0.59),
    "spear_dir": (0.08, -1, -0.05), "spear_grip": 0.5,
    **kit.LUNGE,
}


@kit.helmet("egy_nemes")
def egy_h_nemes(k, u):
    """Striped royal-style headcloth: crown band, flared side flaps, lappets in front, queue behind."""
    c, s = u.get("helmet_color", "egy_linen"), u.get("hood_stripes", "egy_blue")
    k.chamfer((0, 0.014, 0.925), (0.245, 0.24, 0.13), c, "head", bevel=0.35)
    k.box((0, 0.004, 0.872), (0.252, 0.246, 0.022), s, "head")       # brow band
    for z in (0.91, 0.95):  # stripes on the sides and back of the crown
        for sx in (-1, 1):
            k.box((sx * 0.1235, 0.02, z), (0.006, 0.19, 0.016), s, "head")
        k.box((0, 0.1355, z), (0.2, 0.006, 0.016), s, "head")
    for sx in (-1, 1):
        k.box((sx * 0.128, 0.03, 0.80), (0.03, 0.18, 0.16), c, "head", taper=(1, 0.75))
        k.stud((sx * 0.124, -0.06, 0.872), 0.012, u.get("jewel_color", "gold"), "head")  # band clasps
        for z in (0.76, 0.81):
            k.box((sx * 0.144, 0.03, z), (0.006, 0.16, 0.016), s, "head")
        # lappets falling over the chest
        k.box((sx * 0.092, -0.088, 0.69), (0.05, 0.026, 0.13), c, "head", taper=(0.85, 1))
        for z in (0.65, 0.69, 0.73):
            k.box((sx * 0.092, -0.102, z), (0.052, 0.006, 0.014), s, "head")
    k.box((0, 0.112, 0.78), (0.13, 0.04, 0.2), c, "head", taper=(1.6, 1))   # queue
    k.box((0, -0.122, 0.872), (0.03, 0.012, 0.04), u.get("jewel_color", "gold"), "head")


@kit.gear("egy_apron", hands="")
def egy_g_apron(k, J, u):
    """Starched triangular front apron of the shendyt kilt."""
    c = u.get("apron", "egy_linen")
    k.box((0, -0.143, 0.36), (0.11, 0.018, 0.17), c, "hips", taper=(0.45, 1), rot=(-12, 0, 0))
    k.box((0, -0.155, 0.285), (0.115, 0.012, 0.02), u.get("apron_trim", "egy_blue"), "hips")


@kit.gear("egy_khopesh_belt", hands="")
def egy_g_khopesh_belt(k, J, u):
    """Bronze khopesh hanging at the left hip."""
    h = Vector((0.172, -0.03, 0.48))
    d = Vector((0.04, 0.05, -1)).normalized()
    k.cyl(h + Vector((0, 0, 0.065)), h, 0.013, 0.013, 6, "leather_dark", "hips")
    k.ico(h + Vector((0, 0, 0.07)), 0.017, "gold", "hips")
    k.box(h, (0.026, 0.05, 0.016), "gold", "hips")
    k.beam(h, h + d * 0.12, 0.01, 0.028, "bronze_light", "hips")
    bd = Vector((0.02, -0.75, -0.66)).normalized()
    side = Vector((1, 0, 0)).cross(bd).normalized()
    k.leaf(h + d * 0.11, bd, 0.15, 0.036, 0.008, "bronze_light", "hips", mid=0.5, side=side)


FACTION = {
    "id": "egyptian_new_kingdom", "level": 6, "age": 1, "name": "Egyptian New Kingdom",
    "style": {"skin": "skin_tan", "skin_shade": "skin_dark", "hair": "hair_black", "torso": "skin_tan",
              "torso_hi": "skin_tan", "torso_detail": "muscle", "kilt": "egy_linen", "hem": "linen",
              "belt": "egy_linen", "buckle": "gold", "feet": "linen", "collar": "egy_blue",
              "shield_shape": "tall", "shield_field": "egy_linen", "shield_rim": "egy_blue",
              "hide_spots": "leather", "emblem": None, "flag": "egy_blue",
              "blade_shape": "sickle", "blade": "bronze_light", "hilt": "gold"},
    "units": {
        "egyptian_brawlers": {"role": "Melee infantry", "pose": "club_raise", "armbands": "egy_blue",
                              "gear": ["mace", "egy_apron", "egy_khopesh_belt"], "mace_head": "stone",
                              "collar": None, "skirt_bottom": 0.31},
        "egyptian_spearmen": {"role": "Spear infantry", "pose": "spear_ready", "helmet": "egy_nemes",
                              "armbands": "gold", "shield_r": 0.19, "shield_offset": (0.03, -0.04, 0.0),
                              "gear": ["spear", "shield", "egy_apron", "egy_khopesh_belt"]},
        "archers": {"role": "Ranged infantry", "pose": "bow", "helmet": "band", "band": "egy_blue",
                    "bracers": "leather", "quiver_color": "egy_blue", "fletch": "egy_linen",
                    "bow": "wood_dark", "bow_tips": "gold", "strap": "egy_linen",
                    "gear": ["bow", "quiver", "egy_apron"]},
        "egyptian_war_drummers": {"role": "Signal support", "pose": "drum", "helmet": "band", "band": "egy_blue",
                                  "drum_body": "egy_blue", "strap": "egy_linen",
                                  "gear": ["drum", "egy_apron"]},
        "chariots": {"role": "Chariot", "type": "chariot", "chariot_color": "egy_blue", "chariot_trim": "gold",
                     "chariot_emblem": "gold", "spokes": 6, "plume": "red",
                     "horse": {"coat": "egy_horse", "mane": "black"}, "horse_cloth": "egy_blue",
                     "horse_cloth_trim": "gold",
                     "crew": [{"pose": "drive", "helmet": "egy_nemes", "gear": ["egy_apron"]},
                              {"pose": "bow", "torso": "bronze", "torso_hi": "egy_blue", "torso_detail": "scale",
                               "collar": "gold", "bracers": "gold", "helmet": "band", "band": "egy_blue",
                               "bow_tips": "gold", "quiver_color": "egy_blue", "gear": ["bow", "quiver"]}]},
        "levy_spearman": {"role": "Spear infantry", "pose": "egy_levy_thrust", "kilt": "linen", "hem": "linen_dark",
                          "collar": None, "belt": "leather", "buckle": None, "feet": "skin_tan",
                          "sauroter": False, "spear_tip": "bronze", "gear": ["spear", "egy_apron"],
                          "apron": "linen", "apron_trim": "linen_dark"},
    },
}
