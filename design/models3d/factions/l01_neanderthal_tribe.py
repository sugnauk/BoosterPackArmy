"""L1 Neanderthal Tribe: wild-haired, heavy-browed hunters in fur and hide.
Faction look: tan skin, black hair, red-ochre war paint, dark/red pelts, teal
sashes, bone trophies and stone weapons."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "neanderthal_pelt": "#8c3f2a",       # red-brown loin pelt
    "neanderthal_pelt_dk": "#5a2619",
    "neanderthal_fur": "#3e2c30",        # dark purple-brown fur (spear band)
    "neanderthal_fur_dk": "#261b1e",
    "neanderthal_hide": "#e7c28c",       # pale scraped hide (shaman, drum)
    "neanderthal_hide_dk": "#b8925e",
    "neanderthal_ochre": "#b8412a",      # war paint
    "neanderthal_bear": "#8a4a2c",
    "neanderthal_bear_dk": "#4e2a1a",
}
SHADE_EXTRA = {
    "neanderthal_pelt": "neanderthal_pelt_dk", "neanderthal_fur": "neanderthal_fur_dk",
    "neanderthal_hide": "neanderthal_hide_dk", "neanderthal_bear": "neanderthal_bear_dk",
    "neanderthal_pelt_dk": "black", "neanderthal_fur_dk": "black", "neanderthal_hide_dk": "leather",
}

# ---- poses --------------------------------------------------------------------
kit.POSES["neanderthal_spear"] = {
    "lean": 4, "twist": -8, "head": (2, 0, 6),
    "elbow_R": (-0.22, -0.02, 0.50), "wrist_R": (-0.21, -0.12, 0.44),
    "spear_dir": (0.0, -0.14, 1), "spear_grip": 0.42,
    "elbow_L": (0.22, -0.04, 0.51), "wrist_L": (0.17, -0.15, 0.45),
    "knee_R": (-0.11, 0.02, 0.215), "ankle_R": (-0.12, 0.06, 0.055),
    "knee_L": (0.11, -0.06, 0.22), "ankle_L": (0.12, -0.08, 0.055),
}
# crouched stalking hunter: use with u["crouch"] (kit solves the knees onto these ankles)
kit.POSES["neanderthal_stalk"] = {
    "lean": 20, "twist": -10, "head": (-16, 0, 8),
    "elbow_R": (-0.23, 0.03, 0.50), "wrist_R": (-0.18, -0.12, 0.46),
    "jav_dir": (0.04, -1, 0.12),
    "elbow_L": (0.21, -0.08, 0.53), "wrist_L": (0.15, -0.20, 0.52),
    "ankle_L": (0.12, -0.13, 0.055), "ankle_R": (-0.12, 0.14, 0.055),
}
kit.POSES["neanderthal_club"] = {
    "lean": 7, "twist": 10, "head": (2, 0, -8),
    "elbow_R": (-0.27, 0.06, 0.70), "wrist_R": (-0.22, 0.02, 0.85),
    "club_dir": (0.15, 0.35, 1),
    "elbow_L": (0.22, -0.08, 0.52), "wrist_L": (0.15, -0.20, 0.55),
    "knee_L": (0.12, -0.09, 0.215), "ankle_L": (0.14, -0.14, 0.055),
    "knee_R": (-0.12, 0.06, 0.21), "ankle_R": (-0.14, 0.13, 0.055),
}


# ---- helmets / headgear --------------------------------------------------------
@kit.helmet("neanderthal_wolf_hood")
def h_wolf_hood(k, u):
    f = u.get("helmet_color", "neanderthal_fur")
    d = kit.shade(f)
    k.chamfer((0, 0.012, 0.93), (0.25, 0.245, 0.15), f, "head", bevel=0.35)
    k.box((0, 0.11, 0.78), (0.23, 0.05, 0.2), f, "head", taper=(1.1, 1))
    for sx in (-1, 1):
        k.box((sx * 0.112, 0.03, 0.81), (0.04, 0.12, 0.13), f, "head")
        k.cyl((sx * 0.07, 0.03, 0.99), (sx * 0.085, 0.04, 1.08), 0.035, 0.0, 4, d, "head")
    # wolf muzzle over the brow
    k.chamfer((0, -0.115, 0.95), (0.12, 0.11, 0.07), f, "head", bevel=0.3)
    k.box((0, -0.175, 0.955), (0.04, 0.02, 0.03), "black", "head")
    for sx in (-1, 1):
        k.box((sx * 0.04, -0.165, 0.905), (0.014, 0.014, 0.03), "teeth", "head", taper=(0.3, 0.3), rot=(180, 0, 0))
        k.box((sx * 0.045, -0.12, 0.985), (0.02, 0.01, 0.014), "neanderthal_ochre", "head")


@kit.helmet("neanderthal_skull")
def h_skull(k, u):
    """Cave-bear skull headdress with antlers (shaman)."""
    b = "bone"
    k.chamfer((0, -0.01, 0.965), (0.17, 0.2, 0.09), b, "head", bevel=0.3)
    k.chamfer((0, -0.13, 0.95), (0.1, 0.1, 0.06), b, "head", bevel=0.3)
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.105, 0.975), (0.035, 0.01, 0.03), "black", "head")
        k.box((sx * 0.03, -0.17, 0.92), (0.012, 0.012, 0.03), "teeth", "head", taper=(0.3, 0.3), rot=(180, 0, 0))
        base = Vector((sx * 0.07, 0.02, 0.99))
        tip = Vector((sx * 0.2, 0.04, 1.2))
        k.cyl(base, tip, 0.016, 0.008, 5, b, "head")
        mid = base.lerp(tip, 0.5)
        k.cyl(mid, mid + Vector((sx * 0.01, -0.06, 0.08)), 0.01, 0.0, 4, b, "head")
        k.cyl(tip, tip + Vector((sx * 0.06, 0.0, 0.03)), 0.008, 0.0, 4, b, "head")
    k.box((0, -0.06, 1.0), (0.03, 0.012, 0.05), "neanderthal_ochre", "head")


# ---- gear -------------------------------------------------------------------------
@kit.gear("neanderthal_bone_charms", hands="")
def g_bone_charms(k, J, u):
    """Bone-tooth necklace plus a fur armband: tribal war trophies."""
    k.ring((0, -0.01, 0.675), (0, 0.25, 1), 0.09, 7, (0.02, 0.02, 0.04), "claw", "spine",
           color2="neanderthal_ochre", start=200, arc=140)
    k.ico((0, -0.098, 0.62), (0.022, 0.012, 0.03), "bone", "spine")
    sh, el = J["shoulder_R"], J["elbow_R"]
    m = (sh + el) / 2
    d = (el - sh).normalized()
    k.cyl(m - d * 0.02, m + d * 0.02, 0.05, 0.05, 8, u.get("pelt", "neanderthal_pelt"), "upperarm.R")


@kit.gear("neanderthal_great_club", hands="R")
def g_great_club(k, J, u):
    """Heavy knotted war club studded with bone shards."""
    w = J["wrist_R"]
    d = Vector(u.get("club_dir", (0.15, 0.35, 1))).normalized()
    c = u.get("club_color", "wood")
    k.cyl(w - d * 0.07, w + d * 0.05, 0.02, 0.022, 6, "leather_dark", "hand.R")
    k.cyl(w + d * 0.05, w + d * 0.36, 0.024, 0.06, 7, c, "hand.R")
    k.ico(w + d * 0.38, (0.07, 0.07, 0.08), c, "hand.R")
    k.ico(w + d * 0.25 + Vector((0.035, 0, 0)), 0.03, kit.shade(c), "hand.R")
    R = kit.frame(d)
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        p = w + d * (0.3 + 0.07 * (i % 2))
        k.cyl(p + o * 0.05, p + o * 0.11 + d * 0.02, 0.014, 0.0, 4, "bone", "hand.R")
    k.cyl(w + d * 0.42, w + d * 0.52, 0.016, 0.0, 4, "bone", "hand.R")


@kit.gear("neanderthal_javelin_bundle", hands="")
def g_jav_bundle(k, J, u):
    """Spare stone-tipped javelins slung across the back."""
    for i, dx in enumerate((-0.03, 0.0, 0.03)):
        a = Vector((0.13 + dx, 0.13, 0.3))
        b = Vector((-0.12 + dx, 0.15, 0.95))
        k.cyl(a, b, 0.009, 0.009, 5, "wood", "spine")
        d = (b - a).normalized()
        k.leaf(b, d, 0.075, 0.02, 0.008, "stone", "spine", mid=0.35)
    k.box((0.0, 0.12, 0.6), (0.05, 0.03, 0.05), "leather_dark", "spine", rot=(0, 30, 0))


@kit.gear("neanderthal_fur_mantle", hands="")
def g_fur_mantle(k, J, u):
    f = u.get("pelt", "neanderthal_fur")
    k.chamfer((0, 0.02, 0.68), (0.33, 0.2, 0.08), f, "spine", bevel=0.35)
    k.box((0, 0.1, 0.52), (0.27, 0.04, 0.3), f, "spine", taper=(0.85, 1), rot=(-6, 0, 0))
    for x in (-0.09, -0.03, 0.03, 0.09):
        k.box((x, 0.116, 0.35), (0.06, 0.03, 0.07), kit.shade(f), "spine", taper=(0.2, 1), rot=(180, 0, 0))


@kit.gear("neanderthal_stone_axe_belt", hands="")
def g_belt_axe(k, J, u):
    """Spare flint hand-axe tucked in the belt."""
    k.cyl((0.12, -0.02, 0.36), (0.12, -0.04, 0.55), 0.011, 0.011, 5, "wood", "spine")
    k.leaf((0.12, -0.04, 0.53), (0, -1, 0.3), 0.08, 0.03, 0.012, "stone", "spine", mid=0.4)


# ---- war bear ------------------------------------------------------------------------
def neanderthal_war_bear(u):
    k = kit.beast(u)
    paint, bone, hide = "neanderthal_ochre", "bone", "neanderthal_fur"
    # hide war-blanket strapped over the back, with a ridge of bone spikes
    k.chamfer((0, 0.12, 0.69), (0.39, 0.34, 0.05), hide, "body", bevel=0.3)
    for sx in (-1, 1):
        k.box((sx * 0.192, 0.12, 0.6), (0.02, 0.32, 0.15), hide, "body")
        for y in (0.0, 0.12, 0.24):
            k.box((sx * 0.2, y, 0.52), (0.022, 0.05, 0.06), kit.shade(hide), "body", taper=(1, 0.2), rot=(180, 0, 0))
        # ochre war stripes on the flanks / shoulders
        for i, y in enumerate((-0.27, -0.18, -0.09)):
            k.box((sx * 0.186, y, 0.5), (0.012, 0.032, 0.14), paint, "body", rot=(18, 0, 0))
        # bone-bead girth strap
        k.box((sx * 0.185, -0.03, 0.45), (0.014, 0.035, 0.2), "leather_dark", "body")
    k.box((0, -0.03, 0.32), (0.3, 0.035, 0.02), "leather_dark", "body")
    for i, y in enumerate((0.0, 0.1, 0.2, 0.3)):
        k.cyl((0, y, 0.71), (0, y + 0.02, 0.8 + 0.02 * (i % 2)), 0.024, 0.0, 4, bone, "body")
    for i, y in enumerate((-0.26, -0.17, -0.08)):
        k.cyl((0, y, 0.76), (0, y + 0.02, 0.85), 0.022, 0.0, 4, bone, "body")
    # hanging skull trophy on the blanket side
    k.chamfer((0.21, 0.2, 0.6), (0.03, 0.07, 0.07), bone, "body", bevel=0.3)
    k.box((0.226, 0.185, 0.61), (0.006, 0.02, 0.015), "black", "body")
    # face: horned skull mask + ochre stripes
    k.chamfer((0, -0.555, 0.725), (0.17, 0.12, 0.05), bone, "head", bevel=0.3)
    for sx in (-1, 1):
        k.cyl((sx * 0.07, -0.55, 0.74), (sx * 0.17, -0.5, 0.84), 0.028, 0.0, 5, bone, "head")
        k.box((sx * 0.136, -0.56, 0.62), (0.008, 0.08, 0.025), paint, "head", rot=(-15, 0, 0))
    k.box((0, -0.62, 0.71), (0.035, 0.012, 0.06), paint, "head")
    return k


FACTION = {
    "id": "neanderthal_tribe", "level": 1, "age": 1, "name": "Neanderthal Tribe",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "full",
              "hair_style": "wild", "long_hair": True, "brow_ridge": True,
              "torso": "skin", "torso_hi": "skin", "torso_detail": "muscle",
              "kilt": "neanderthal_pelt", "pteruges": "neanderthal_pelt", "skirt_bottom": 0.31,
              "belt": "leather_dark", "buckle": None, "feet": "fur", "warpaint": "neanderthal_ochre",
              "pelt": "neanderthal_pelt", "spear_tip": "stone", "shaft": "wood"},
    "units": {
        "club_warriors": {
            "role": "Melee infantry", "pose": "neanderthal_club", "strap": "leather_light",
            "gear": ["neanderthal_great_club", "neanderthal_bone_charms"], "busy_R": True, "attack": "swing"},
        "neanderthal_spear_band": {
            "role": "Spear infantry", "pose": "neanderthal_spear", "torso": "neanderthal_fur",
            "torso_detail": "fur", "pelt": "neanderthal_fur", "kilt": "neanderthal_fur",
            "pteruges": "neanderthal_fur", "belt": "teal", "sleeve": "neanderthal_fur",
            "spear_len": 1.25, "gear": ["stone_spear", "neanderthal_fur_mantle", "necklace"]},
        "hunters": {
            "role": "Skirmisher", "pose": "neanderthal_stalk", "crouch": 0.08,
            "helmet": "neanderthal_wolf_hood", "helmet_color": "neanderthal_fur", "long_hair": False,
            "beard_style": "full", "torso_detail": "fur", "pelt": "neanderthal_fur",
            "kilt": "neanderthal_pelt", "pteruges": None, "skirt_bottom": 0.33,
            "spare_javelins": False,
            "gear": ["javelin", "neanderthal_stone_axe_belt", "neanderthal_javelin_bundle"]},
        "neanderthal_shaman": {
            "role": "Healing support", "pose": "cast", "attack": "cast",
            "helmet": "neanderthal_skull", "hair_under": True, "hair": "hair_grey", "beard": "hair_grey",
            "torso": "neanderthal_hide", "torso_hi": "neanderthal_hide", "torso_detail": "fur",
            "pelt": "neanderthal_hide", "kilt": "neanderthal_pelt", "pteruges": "neanderthal_hide",
            "sash": "teal", "warpaint": "teal", "staff_top": "antler",
            "gear": ["staff", "necklace", "neanderthal_fur_mantle"], "necklace": "claw"},
        "neanderthal_cave_bear": {
            "role": "War beast", "type": "beast", "scale": 1.35, "build": neanderthal_war_bear,
            "beast": {"kind": "bear", "coat": "neanderthal_bear", "mane": "neanderthal_bear_dk"},
            "tack": {"collar": "leather_dark", "collar_spikes": "bone"}},
        "tribal_drummer": {
            "role": "Signal support", "pose": "drum", "hair_style": "wild", "strap": "leather",
            "belt": "teal", "drum_body": "neanderthal_pelt", "drum_r": 0.12,
            "gear": ["drum", "neanderthal_bone_charms"]},
    },
}
