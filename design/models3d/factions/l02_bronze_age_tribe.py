"""L2 Bronze Age Tribe: early metal-workers in rust-red and olive wool, hide
shields, bronze torcs, armbands and the first bronze weapons.
Faction look: rust/olive cloth, red & brown hair, bronze accents, chalk paint."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "bronze_age_olive": "#5f5a32", "bronze_age_olive_dk": "#3c3920",
    "bronze_age_rust": "#9a4626", "bronze_age_rust_dk": "#62291a",
    "bronze_age_hide": "#7a4c2c", "bronze_age_hide_dk": "#4f301c",
    "bronze_age_chalk": "#e6cfa6",
    "bronze_age_bear": "#6b4634", "bronze_age_bear_dk": "#432a1f",
}
SHADE_EXTRA = {
    "bronze_age_olive": "bronze_age_olive_dk", "bronze_age_rust": "bronze_age_rust_dk",
    "bronze_age_hide": "bronze_age_hide_dk", "bronze_age_bear": "bronze_age_bear_dk",
    "bronze_age_chalk": "linen_dark", "bronze_age_olive_dk": "black", "bronze_age_rust_dk": "black",
    "bronze_age_hide_dk": "black",
}

# ---- poses ----------------------------------------------------------------------
kit.POSES["bronze_age_bruiser"] = {
    "lean": 9, "twist": -14, "head": (4, 0, 12),
    "elbow_R": (-0.23, 0.0, 0.50), "wrist_R": (-0.21, -0.13, 0.45),
    "club_dir": (0.05, -0.55, 0.8),
    "elbow_L": (0.21, -0.08, 0.55), "wrist_L": (0.12, -0.23, 0.68),
    "knee_R": (-0.12, 0.03, 0.21), "ankle_R": (-0.14, 0.08, 0.055),
    "knee_L": (0.11, -0.07, 0.215), "ankle_L": (0.12, -0.10, 0.055),
}
kit.POSES["bronze_age_axe_ready"] = {
    "lean": 6, "twist": -12, "head": (0, 0, 10),
    "elbow_R": (-0.27, 0.02, 0.60), "wrist_R": (-0.25, -0.10, 0.70),
    "sword_dir": (0.0, -0.25, 1),
    "elbow_L": (0.21, -0.08, 0.53), "wrist_L": (0.14, -0.20, 0.56),
    "knee_L": (0.11, -0.09, 0.215), "ankle_L": (0.12, -0.14, 0.055),
    "knee_R": (-0.11, 0.06, 0.21), "ankle_R": (-0.12, 0.13, 0.055),
}
kit.POSES["bronze_age_spear"] = {
    **kit.SHIELD_UP, "lean": 4, "twist": -8, "head": (0, 0, 6),
    "elbow_R": (-0.25, 0.04, 0.60), "wrist_R": (-0.22, -0.06, 0.68),
    "spear_dir": (0.02, -0.55, 0.85), "spear_grip": 0.45,
    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055),
}


# ---- helmets ----------------------------------------------------------------------
@kit.helmet("bronze_age_leather_cap")
def h_leather_cap(k, u):
    """Pointed leather cap with ear flaps and a bronze brow band."""
    c = u.get("helmet_color", "bronze_age_hide")
    k.cyl((0, 0.01, 0.87), (0, 0.01, 0.95), 0.128, 0.118, 8, c, "head")
    k.cyl((0, 0.01, 0.95), (0, 0.04, 1.1), 0.118, 0.0, 8, c, "head")
    k.cyl((0, 0.01, 0.865), (0, 0.01, 0.895), 0.133, 0.133, 8, u.get("helmet_trim", "bronze"), "head")
    for sx in (-1, 1):
        k.box((sx * 0.113, 0.005, 0.8), (0.025, 0.08, 0.12), c, "head", taper=(1, 0.7))
    k.ico((0, 0.045, 1.1), 0.02, "bronze", "head")


# ---- gear -------------------------------------------------------------------------
@kit.gear("bronze_age_torc", hands="")
def g_torc(k, J, u):
    """Twisted bronze neck torc with knob ends + bronze armbands."""
    k.ring((0, -0.005, 0.69), (0, 0.15, 1), 0.075, 9, (0.03, 0.02, 0.02), "bronze", "spine",
           color2="bronze_light", start=210, arc=300)
    for sx in (-1, 1):
        k.ico((sx * 0.03, -0.075, 0.68), 0.016, "bronze_light", "spine")


@kit.gear("bronze_age_mace", hands="R")
def g_bronze_mace(k, J, u):
    """Heavy flanged bronze mace."""
    w = J["wrist_R"]
    d = Vector(u.get("club_dir", (0, -0.3, 1))).normalized()
    k.cyl(w - d * 0.07, w + d * 0.3, 0.015, 0.017, 6, "wood", "hand.R")
    k.cyl(w - d * 0.05, w + d * 0.05, 0.02, 0.02, 6, "leather_dark", "hand.R")
    h = w + d * 0.33
    k.ico(h, 0.06, "bronze", "hand.R")
    R = kit.frame(d)
    for i in range(4):
        a = 2 * math.pi * i / 4
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        k.box(None, (0.016, 0.05, 0.1), "bronze_light", "hand.R",
              mat=kit.basis_mat(d.cross(o).normalized(), o, d, h + o * 0.055))
    k.cyl(h + d * 0.05, h + d * 0.1, 0.02, 0.0, 5, "bronze_dark", "hand.R")
    k.cyl(w + d * 0.26, w + d * 0.28, 0.024, 0.024, 6, "bronze_dark", "hand.R")


@kit.gear("bronze_age_axe", hands="R")
def g_bronze_axe(k, J, u):
    """Long-hafted axe with a flared cast-bronze blade."""
    w = J["wrist_R"]
    d = Vector(u.get("sword_dir", (0, -0.3, 1))).normalized()
    a, b = w - d * 0.09, w + d * 0.42
    k.cyl(a, b, 0.015, 0.015, 6, "wood", "hand.R")
    k.cyl(w - d * 0.05, w + d * 0.05, 0.019, 0.019, 6, "leather_dark", "hand.R")
    side = d.cross(Vector((1, 0, 0))).normalized()
    if side.length < 0.1:
        side = Vector((0, -1, 0))
    head = b - d * 0.07
    k.cyl(head - d * 0.04, head + d * 0.04, 0.024, 0.024, 6, "bronze_dark", "hand.R")
    k.beam(head, head - side * 0.15, 0.014, 0.07, "bronze", "hand.R", taper=(1, 2.2), up=d)
    k.beam(head - side * 0.145, head - side * 0.16, 0.016, 0.155, "bronze_light", "hand.R", up=d)
    k.cyl(head, head + side * 0.05, 0.016, 0.0, 4, "bronze_dark", "hand.R")


@kit.gear("bronze_age_sling", hands="R")
def g_big_sling(k, J, u):
    """Leather sling whirling overhead (motion arc) + stone pouch."""
    w = J["wrist_R"]
    c = w + Vector((0.16, 0.05, 0.05))
    r = 0.17
    pts = []
    for i in range(8):
        a = math.radians(185 - i * 24)
        pts.append(c + Vector((r * math.cos(a), 0.02 * math.sin(a), r * math.sin(a))))
    k.cyl(w, pts[0], 0.009, 0.009, 4, "leather_dark", "hand.R")
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.cyl(a, b, 0.008 + i * 0.0015, 0.0095 + i * 0.0015, 4, "leather_dark" if i < 4 else "leather", "hand.R")
    k.ico(pts[-1], (0.035, 0.03, 0.035), "leather", "hand.R")
    k.ico(pts[-1] + Vector((0.01, -0.01, 0.0)), 0.024, "stone", "hand.R")
    k.box((0.13, -0.02, 0.42), (0.065, 0.085, 0.08), "bronze_age_hide", "spine")  # stone pouch
    k.ico((0.13, -0.065, 0.44), 0.02, "stone", "spine")


@kit.gear("bronze_age_sun_staff", hands="R")
def g_sun_staff(k, J, u):
    """Tall shaman staff crowned with a bronze sun disc."""
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y - 0.02, 0.0)), Vector((w.x, w.y - 0.04, 1.12))
    k.cyl(a, b, 0.016, 0.014, 6, "wood_dark", "hand.R")
    c = b + Vector((0, 0, 0.085))
    k.cyl(c + Vector((0, -0.012, 0)), c + Vector((0, 0.012, 0)), 0.07, 0.07, 10, "bronze", "hand.R")
    k.cyl(c + Vector((0, -0.02, 0)), c + Vector((0, 0.02, 0)), 0.035, 0.035, 8, "bronze_light", "hand.R")
    for i in range(8):
        ang = 2 * math.pi * (i + 0.5) / 8
        o = Vector((math.cos(ang), 0, math.sin(ang)))
        k.cyl(c + o * 0.065, c + o * 0.11, 0.014, 0.0, 4, "bronze", "hand.R")
    for dx, col in ((-0.03, "bronze_age_olive"), (0.03, "bronze_age_rust")):
        k.box(b + Vector((dx, 0, -0.08)), (0.016, 0.016, 0.1), col, "hand.R")
    k.cyl(b + Vector((0, 0, -0.03)), b + Vector((0, 0, 0.0)), 0.022, 0.022, 6, "bronze_dark", "hand.R")


# ---- war bear ------------------------------------------------------------------------
def bronze_age_war_bear(u):
    k = kit.beast(u)
    br, chalk, lea = "bronze", "bronze_age_chalk", "leather_dark"
    # chalk war-stripe over the shoulders
    k.box((0, -0.13, 0.768), (0.2, 0.1, 0.012), chalk, "body")
    for sx in (-1, 1):
        k.box((sx * 0.13, -0.13, 0.73), (0.012, 0.1, 0.09), chalk, "body", rot=(0, -sx * 50, 0))
        k.box((sx * 0.183, -0.13, 0.56), (0.012, 0.1, 0.2), chalk, "body")
        k.box((sx * 0.183, -0.2, 0.45), (0.012, 0.05, 0.08), chalk, "body", rot=(30, 0, 0))
    # leather harness with bronze studs + bronze phalerae
    k.box((0, -0.365, 0.5), (0.3, 0.03, 0.05), lea, "body")
    for sx in (-1, 1):
        k.box((sx * 0.184, -0.05, 0.47), (0.012, 0.6, 0.045), lea, "body")
        for y in (-0.25, -0.05, 0.15):
            k.ico((sx * 0.19, y, 0.47), (0.008, 0.018, 0.018), br, "body")
        k.cyl((sx * 0.185, 0.08, 0.6), (sx * 0.2, 0.08, 0.6), 0.05, 0.05, 10, br, "body")
        k.cyl((sx * 0.2, 0.08, 0.6), (sx * 0.207, 0.08, 0.6), 0.025, 0.025, 8, "bronze_light", "body")
    for x in (-0.08, 0.0, 0.08):
        k.ico((x, -0.38, 0.5), (0.018, 0.008, 0.018), br, "body")
    # back pad
    k.chamfer((0, 0.12, 0.685), (0.3, 0.26, 0.04), "bronze_age_rust", "body", bevel=0.3)
    k.box((0, 0.12, 0.705), (0.31, 0.03, 0.012), "bronze_age_olive", "body")
    for y in (0.02, 0.22):
        k.cyl((0, y, 0.7), (0, y, 0.78), 0.022, 0.0, 4, br, "body")
    # bronze brow plate with a horn spike
    k.chamfer((0, -0.56, 0.725), (0.16, 0.12, 0.04), br, "head", bevel=0.3)
    k.cyl((0, -0.6, 0.74), (0, -0.7, 0.84), 0.03, 0.0, 5, "bronze_light", "head")
    for sx in (-1, 1):
        k.box((sx * 0.137, -0.55, 0.6), (0.008, 0.09, 0.025), chalk, "head", rot=(-12, 0, 0))
    return k


FACTION = {
    "id": "bronze_age_tribe", "level": 2, "age": 1, "name": "Bronze Age Tribe",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "long_hair": True,
              "torso": "bronze_age_rust", "torso_detail": "tunic", "kilt": "bronze_age_rust",
              "belt": "bronze_age_olive", "buckle": "bronze", "feet": "leather",
              "leg_wraps": "linen_dark", "spear_tip": "bronze_light", "blade": "bronze_light",
              "mace_head": "bronze", "shield_field": "bronze_age_hide", "shield_rim": "wood_dark",
              "emblem_color": "bronze", "armbands": "bronze"},
    "units": {
        "bronze_age_bruisers": {
            "role": "Melee infantry", "pose": "bronze_age_bruiser", "hair": "hair_red", "beard": "hair_red",
            "helmet": "bronze_age_leather_cap", "torso": "skin", "torso_hi": "skin", "torso_detail": "muscle",
            "strap": "leather", "bracers": "bronze", "skirt_bottom": 0.31, "leg_wraps": None,
            "gear": ["bronze_age_mace", "bronze_age_torc"]},
        "primitive_spearmen": {
            "role": "Spear infantry", "pose": "bronze_age_spear", "torso": "bronze_age_olive",
            "kilt": "bronze_age_olive", "belt": "leather_dark", "armbands": None, "long_hair": False,
            "shield_shape": "rect", "shield_r": 0.21, "emblem": "boss", "hide_spots": "bronze_age_hide_dk",
            "shield_normal": (0.35, -1, 0.0), "gear": ["spear", "shield"]},
        "slingers": {
            "role": "Ranged infantry", "pose": "sling", "hair": None, "beard": None,
            "torso": "skin", "torso_hi": "skin", "torso_detail": "muscle", "kilt": "bronze_age_olive",
            "belt": "leather", "buckle": None, "armbands": None, "leg_wraps": None,
            "warpaint": "bronze_age_chalk", "gear": ["bronze_age_sling"], "attack": "throw"},
        "bronze_age_shaman": {
            "role": "Healing support", "pose": "cast", "attack": "cast", "helmet": "hood",
            "helmet_color": "bronze_age_olive", "hood_stripes": "bronze", "hair": "hair_grey",
            "beard": "hair_grey", "long_robe": "bronze_age_rust", "torso": "bronze_age_rust",
            "sash": "bronze_age_olive", "sleeve": "bronze_age_rust", "leg_wraps": None, "armbands": None,
            "gear": ["bronze_age_sun_staff", "necklace"], "necklace": "bronze_light"},
        "bronze_age_cave_bear": {
            "role": "War beast", "type": "beast", "scale": 1.35, "build": bronze_age_war_bear,
            "beast": {"kind": "bear", "coat": "bronze_age_bear", "mane": "bronze_age_bear_dk"},
            "tack": {"collar": "bronze", "collar_spikes": "bronze_light"}},
        "tribesman": {
            "role": "Melee infantry", "pose": "bronze_age_axe_ready", "hair": "hair_red", "beard": "hair_red",
            "long_hair": True, "hair_style": "wild", "gear": ["bronze_age_axe", "bronze_age_torc"]},
    },
}
