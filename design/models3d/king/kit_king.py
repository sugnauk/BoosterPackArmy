"""The general's (the player's king's) modular low-poly kit: every option of every category is a separate piece on
one shared skeleton (the kit humanoid in the bind stance "king_stance"), so the game can mix them at runtime.

Colours: a part uses ordinary palette colours plus the recolour channels below (palette entries prefixed king_);
the game swaps each channel for the player's choice (skin, hair, primary, secondary, metal, the arms' field,
second field and charge).

Each library entry is (id, name, era tags, builder, extra info). A builder is fn(k, J, u) drawing into a kit.Kit set
up in the bind stance (see build_king.setup). Weapons are built inside a full kit.humanoid so their animation (the
Attack clip that fits them) comes from the kit's own animation system.
"""
import math
from mathutils import Vector, Matrix
import kit
from kit import T, euler, basis_mat, shade

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ---------------------------------------------------------------------------------------------- recolour channels
# preview colours only (Blender renders); the game replaces every king_ channel with the player's colours
CHANNELS = {
    "king_skin": "#c98b5c", "king_skin_dark": "#9a6440",
    "king_hair": "#5b3920", "king_hair_dark": "#3a2414",
    "king_pri": "#2f5aa8", "king_pri_dark": "#1d3a72", "king_pri_light": "#6a90d8",
    "king_sec": "#b0281f", "king_sec_dark": "#6f1712",
    "king_metal": "#f0c64a", "king_metal_dark": "#a8842a", "king_metal_light": "#ffe28e",
    "king_field": "#2f5aa8", "king_field2": "#ece2c8", "king_charge": "#f0c64a",
}
EXTRA = {
    "king_steel": "#b9c0c8", "king_steel_dark": "#6c737b", "king_ermine": "#f1ede2", "king_feather": "#f3efe6",
    "king_feather_dark": "#c9c1b0", "king_hawk": "#8a5a32", "king_hawk_dark": "#4e3220", "king_beak": "#e0b23a",
    "king_raven": "#22232b", "king_owl": "#a98a62", "king_parrot": "#2fa84a", "king_parrot2": "#d8352a",
    "king_cat": "#d08a3a", "king_glass": "#bfe3f0", "king_bat": "#3a2a2e",
}
SHADES = {"king_skin": "king_skin_dark", "king_skin_dark": "eye", "king_hair": "king_hair_dark",
          "king_hair_dark": "black", "king_pri": "king_pri_dark", "king_pri_dark": "black",
          "king_pri_light": "king_pri", "king_sec": "king_sec_dark", "king_sec_dark": "black",
          "king_metal": "king_metal_dark", "king_metal_dark": "black", "king_metal_light": "king_metal",
          "king_field": "king_pri_dark", "king_field2": "linen_dark", "king_charge": "king_metal_dark",
          "king_steel": "king_steel_dark", "king_steel_dark": "iron_dark", "king_feather": "king_feather_dark",
          "king_hawk": "king_hawk_dark", "king_bat": "black"}
kit.PALETTE.update(CHANNELS)
kit.PALETTE.update(EXTRA)
kit.SHADE.update(SHADES)

# the bind stance every part is built in: weapon hand held forward at the ready, shield arm relaxed at the side,
# feet a little apart. Every clip animates from here.
STANCE = {"elbow_R": (-0.225, -0.03, 0.515), "wrist_R": (-0.21, -0.12, 0.465),
          "elbow_L": (0.222, 0.0, 0.505), "wrist_L": (0.226, -0.05, 0.39),
          "knee_R": (-0.1, -0.015, 0.22), "ankle_R": (-0.112, 0.0, 0.055),
          "knee_L": (0.1, -0.015, 0.22), "ankle_L": (0.112, 0.0, 0.055),
          "shield_normal": (1, -0.6, 0.05), "shield_offset": (0.05, 0.0, -0.02)}
kit.POSES["king_stance"] = STANCE

# the base look every part sees (style keys of the kit); outfits and items override
BASE_U = {"pose": "king_stance", "skin": "king_skin", "skin_shade": "king_skin_dark", "hands": "king_skin",
          "torso": "king_pri", "kilt": "king_pri", "sleeve": "king_pri", "hem": "king_sec",
          "torso_detail": "tunic", "belt": "leather_dark", "buckle": "king_metal", "feet": "leather",
          "foot_skin": "leather", "blade": "king_steel", "hilt": "king_metal", "spear_tip": "king_steel",
          "helmet_color": "king_metal", "helmet_trim": "king_metal_dark", "shaft": "wood",
          "grip": "leather_dark", "flag": "king_field", "clasp": "king_metal", "beard": None, "hair": None,
          "helmet": None, "cape": None}

ERAS = ["ancient", "medieval", "gunpowder", "modern", "future"]


# ---------------------------------------------------------------------------------------------- tiny helpers
def H(k, c, size, col, **kw):
    k.box(c, size, col, "head", **kw)


def HC(k, c, size, col, bevel=0.3, **kw):
    k.chamfer(c, size, col, "head", bevel=bevel, **kw)


def strand(k, top, bot, w, d, col, bone="head", taper=(0.7, 0.8)):
    """A hanging lock / braid segment from top to bottom."""
    k.beam(top, bot, w, d, col, bone, taper=taper)


def braid(k, top, bot, r, col, n=4, bone="head", tip=None):
    """A plaited braid: n squashed beads from top to bottom, and a tie at the end."""
    top, bot = Vector(top), Vector(bot)
    for i in range(n):
        p = top.lerp(bot, (i + 0.5) / n)
        k.ico(p, (r * (1 - 0.12 * i / n), r * 0.9, (bot - top).length / n * 0.62), col if i % 2 == 0 else shade(col), bone)
    if tip:
        k.cyl(bot + Vector((0, 0, 0.012)), bot - Vector((0, 0, 0.008)), r * 0.7, r * 0.7, 6, tip, bone)


# ---------------------------------------------------------------------------------------------- body / outfits
def body(k, J, u):
    """The figure (legs, torso, arms, neck) in the outfit's colours; the head is separate."""
    kit.build_legs(k, J, u)
    kit.build_torso(k, J, u)
    kit.build_arms(k, J, u)


def head_base(k, J, u):
    """Skull, jaw and ears (skin): the face, hair and beard are their own parts."""
    HC(k, (0, 0, 0.84), (0.215, 0.205, 0.215), "king_skin", bevel=0.2)
    HC(k, (0, -0.018, 0.762), (0.17, 0.16, 0.07), "king_skin")
    for sx in (-1, 1):
        HC(k, (sx * 0.11, 0.01, 0.83), (0.03, 0.055, 0.065), "king_skin")


def _eyes(k, size=1.0, z=0.842, white=True, skip=()):
    for sx in (-1, 1):
        if sx in skip:
            continue
        if white:
            H(k, (sx * 0.047, -0.103, z), (0.042 * size, 0.01, 0.034 * size), "eye_white")
        H(k, (sx * 0.041, -0.108, z), (0.02 * size, 0.01, 0.034 * size), "eye")


def _brows(k, ang=-12, z=0.876, w=0.058, h=0.018, col="king_hair", lift=0.0, skip=()):
    for sx in (-1, 1):
        if sx in skip:
            continue
        H(k, (sx * 0.048, -0.108, z + lift * sx * 0), (w, 0.018, h), col, rot=(0, sx * ang, 0))


def _nose(k, size=1.0, col="king_skin_dark"):
    H(k, (0, -0.112 - 0.004 * (size - 1), 0.812), (0.036 * size, 0.03 * size, 0.055 * size), col, taper=(0.55, 0.4))


def _mouth(k, kind="line"):
    if kind == "line":
        H(k, (0, -0.1, 0.772), (0.055, 0.01, 0.012), "red_dark")
    elif kind == "smile":
        H(k, (0, -0.1, 0.77), (0.046, 0.01, 0.012), "red_dark")
        for sx in (-1, 1):
            H(k, (sx * 0.028, -0.1, 0.776), (0.016, 0.01, 0.012), "red_dark", rot=(0, sx * 30, 0))
    elif kind == "frown":
        H(k, (0, -0.1, 0.774), (0.046, 0.01, 0.012), "red_dark")
        for sx in (-1, 1):
            H(k, (sx * 0.028, -0.1, 0.768), (0.016, 0.01, 0.012), "red_dark", rot=(0, sx * -30, 0))
    elif kind == "roar":
        H(k, (0, -0.099, 0.77), (0.06, 0.012, 0.03), "black")
        H(k, (0, -0.101, 0.781), (0.05, 0.01, 0.008), "teeth")


def face(kind):
    def fn(k, J, u):
        if kind == "plain":
            _eyes(k); _brows(k); _nose(k); _mouth(k)
        elif kind == "stern":
            _eyes(k, z=0.84); _brows(k, ang=-24, z=0.872, h=0.022); _nose(k); _mouth(k, "frown")
        elif kind == "kind":
            _eyes(k); _brows(k, ang=8, z=0.88); _nose(k); _mouth(k, "smile")
        elif kind == "fierce":
            H(k, (0, -0.105, 0.874), (0.2, 0.03, 0.03), "king_skin_dark")
            _eyes(k, z=0.842); _brows(k, ang=-30, z=0.872, h=0.024, w=0.064); _nose(k, 1.1); _mouth(k, "roar")
        elif kind == "scarred":
            _eyes(k); _brows(k, skip=(1,)); _nose(k); _mouth(k)
            H(k, (0.05, -0.106, 0.855), (0.012, 0.008, 0.09), "red_dark", rot=(0, 28, 0))
            H(k, (0.05, -0.108, 0.857), (0.006, 0.008, 0.08), "king_skin_dark", rot=(0, 28, 0))
        elif kind == "eyepatch":
            _eyes(k, skip=(-1,)); _brows(k); _nose(k); _mouth(k, "frown")
            H(k, (-0.047, -0.108, 0.84), (0.052, 0.012, 0.048), "black", taper=(0.85, 1))
            k.beam((-0.075, -0.104, 0.86), (-0.11, 0.0, 0.9), 0.012, 0.01, "black", "head")
            k.beam((0.0, -0.106, 0.86), (0.11, 0.0, 0.9), 0.012, 0.01, "black", "head")
            k.cyl((0, 0.0, 0.894), (0, 0.0, 0.906), 0.112, 0.112, 10, "black", "head")
        elif kind == "warpaint":
            H(k, (0, -0.104, 0.842), (0.17, 0.008, 0.05), "king_pri")
            _eyes(k); _brows(k); _nose(k); _mouth(k)
            for sx in (-1, 1):
                H(k, (sx * 0.06, -0.103, 0.79), (0.012, 0.008, 0.045), "king_pri")
        elif kind == "tattoo":
            _eyes(k); _brows(k); _nose(k); _mouth(k)
            for i, (x, z, a) in enumerate(((0.07, 0.8, 30), (0.08, 0.83, -20), (0.06, 0.905, 0), (0.035, 0.92, 50))):
                H(k, (x, -0.1035, z), (0.034, 0.008, 0.009), "king_sec", rot=(0, a, 0))
        elif kind == "old":
            _eyes(k, size=0.85); _brows(k, ang=6, h=0.026, w=0.066, col="hair_grey"); _nose(k, 1.15)
            _mouth(k, "frown")
            for z in (0.905, 0.92):
                H(k, (0, -0.1035, z), (0.1, 0.008, 0.006), "king_skin_dark")
            for sx in (-1, 1):
                H(k, (sx * 0.083, -0.1, 0.84), (0.006, 0.008, 0.02), "king_skin_dark", rot=(0, sx * 25, 0))
        elif kind == "squint":
            for sx in (-1, 1):
                H(k, (sx * 0.047, -0.103, 0.842), (0.042, 0.01, 0.014), "eye")
            _brows(k, ang=-18, z=0.866); _nose(k); _mouth(k)
            H(k, (0.035, -0.1, 0.776), (0.03, 0.01, 0.012), "red_dark", rot=(0, -18, 0))
        elif kind == "young":
            _eyes(k, size=1.25, z=0.838); _brows(k, ang=4, z=0.882, h=0.014); _nose(k, 0.8); _mouth(k, "smile")
        elif kind == "masked":
            _nose(k); _mouth(k)
            H(k, (0, -0.106, 0.846), (0.2, 0.012, 0.05), "king_sec", taper=(0.9, 1))
            for sx in (-1, 1):
                H(k, (sx * 0.047, -0.112, 0.846), (0.036, 0.006, 0.022), "black")
            k.cyl((0, 0.0, 0.84), (0, 0.0, 0.852), 0.111, 0.111, 10, "king_sec", "head")
        elif kind == "cyborg":
            _eyes(k, skip=(-1,)); _brows(k, skip=(-1,)); _nose(k); _mouth(k)
            H(k, (-0.05, -0.104, 0.85), (0.075, 0.014, 0.07), "king_steel")
            H(k, (-0.047, -0.112, 0.842), (0.03, 0.01, 0.026), "glow_red")
            H(k, (-0.09, -0.04, 0.85), (0.03, 0.09, 0.03), "king_steel_dark")
        elif kind == "bigbrow":
            _eyes(k, size=0.9); _brows(k, ang=-8, h=0.03, w=0.07); _nose(k, 1.3); _mouth(k)
    return fn


# ---------------------------------------------------------------------------------------------- hair
# Each style draws its cap (on top of the head: hidden under hats and helmets) and its tail (what hangs below the
# brim: long locks, braids, ponytails; still shown under a hat). part = "cap" | "tail".
HC_ = "king_hair"
HD_ = "king_hair_dark"


def _cap(k, z=0.945, h=0.07, w=0.235, d=0.228, fringe=True, sides=True, back=True):
    HC(k, (0, 0.012, z), (w, d, h), HC_)
    if back:
        H(k, (0, 0.065, 0.87), (w, 0.11, 0.17), HC_)
    if fringe:
        for i, x in enumerate((-0.075, -0.025, 0.025, 0.075)):
            H(k, (x, -0.098, 0.915 - (i % 2) * 0.01), (0.052, 0.035, 0.05), HC_, taper=(0.6, 1), rot=(180, 0, 0))
    if sides:
        for sx in (-1, 1):
            H(k, (sx * 0.112, -0.03, 0.875), (0.03, 0.05, 0.08), HC_)


def hair(style):
    def fn(k, J, u):
        part = u.get("_hair_part", "cap")
        cap, tail = part == "cap", part == "tail"
        if style == "buzz" and cap:
            HC(k, (0, 0.008, 0.9), (0.222, 0.212, 0.1), HD_, bevel=0.3)
            H(k, (0, 0.055, 0.84), (0.218, 0.1, 0.1), HD_)
        elif style == "short" and cap:
            _cap(k)
        elif style == "side_part" and cap:
            _cap(k, fringe=False)
            H(k, (0.03, -0.09, 0.93), (0.16, 0.05, 0.045), HC_, rot=(0, -10, 0))
            H(k, (-0.07, -0.088, 0.945), (0.06, 0.05, 0.03), HD_)
        elif style == "curly":
            if cap:
                _cap(k, fringe=False, h=0.06)
                for i in range(14):
                    a = 2 * math.pi * i / 14
                    for zz, rr in ((0.96, 0.1), (0.9, 0.118)):
                        k.ico((rr * math.cos(a), 0.01 + rr * math.sin(a), zz + 0.01 * (i % 2)), 0.032, HC_ if i % 2 else HD_, "head")
                k.ico((0, 0.01, 0.99), (0.08, 0.08, 0.035), HC_, "head")
        elif style == "afro":
            if cap:
                k.ico((0, 0.02, 0.95), (0.17, 0.165, 0.14), HC_, "head", sub=2)
                H(k, (0, 0.07, 0.84), (0.25, 0.12, 0.14), HC_)
        elif style == "long":
            if cap:
                _cap(k)
            if tail:
                for i, x in enumerate((-0.08, -0.04, 0.0, 0.04, 0.08)):
                    H(k, (x, 0.108, 0.7 - (i % 2) * 0.015), (0.038, 0.035, 0.24), HC_, taper=(0.7, 0.8), rot=(188, 0, 0))
                for sx in (-1, 1):
                    H(k, (sx * 0.118, 0.03, 0.76), (0.03, 0.08, 0.2), HC_, taper=(0.8, 0.8), rot=(180, 0, 0))
        elif style == "shoulder":
            if cap:
                _cap(k, fringe=False)
                H(k, (0, -0.096, 0.93), (0.2, 0.04, 0.04), HC_)
            if tail:
                H(k, (0, 0.1, 0.77), (0.24, 0.05, 0.16), HC_, taper=(1.05, 1))
                for sx in (-1, 1):
                    H(k, (sx * 0.118, 0.01, 0.8), (0.035, 0.11, 0.16), HC_, taper=(1, 0.8), rot=(180, 0, 0))
        elif style == "ponytail":
            if cap:
                _cap(k, fringe=False, sides=False)
                H(k, (0, -0.094, 0.932), (0.2, 0.03, 0.035), HC_)
            if tail:
                k.cyl((0, 0.115, 0.86), (0, 0.13, 0.84), 0.028, 0.028, 6, "king_sec", "head")
                strand(k, (0, 0.135, 0.85), (0, 0.17, 0.62), 0.05, 0.045, HC_, taper=(0.5, 0.6))
        elif style == "topknot":
            if cap:
                _cap(k, fringe=False)
                k.ico((0, 0.03, 1.0), (0.05, 0.05, 0.045), HC_, "head")
                k.cyl((0, 0.03, 0.975), (0, 0.03, 0.985), 0.035, 0.035, 6, "king_sec", "head")
        elif style == "chonmage" and cap:
            HC(k, (0, 0.03, 0.93), (0.225, 0.17, 0.09), HC_)
            H(k, (0, -0.02, 0.955), (0.19, 0.12, 0.012), "king_skin")
            k.beam((0, 0.06, 0.99), (0, -0.07, 0.99), 0.03, 0.03, HC_, "head")
        elif style == "mohawk" and cap:
            HC(k, (0, 0.01, 0.9), (0.222, 0.21, 0.09), HD_, bevel=0.3)
            for i in range(6):
                y = -0.08 + i * 0.035
                H(k, (0, y, 1.0 - abs(i - 2.5) * 0.008), (0.035, 0.04, 0.12), HC_, taper=(0.6, 0.8))
        elif style == "braids":
            if cap:
                _cap(k)
            if tail:
                for sx in (-1, 1):
                    braid(k, (sx * 0.115, -0.04, 0.83), (sx * 0.12, -0.07, 0.6), 0.024, HC_, n=5, tip="king_metal")
        elif style == "viking":
            if cap:
                HC(k, (0, 0.012, 0.9), (0.222, 0.212, 0.09), HD_, bevel=0.3)  # shaved sides
                HC(k, (0, 0.03, 0.965), (0.12, 0.2, 0.06), HC_)
                H(k, (0, 0.1, 0.9), (0.12, 0.05, 0.1), HC_)
            if tail:
                braid(k, (0, 0.12, 0.88), (0, 0.15, 0.6), 0.03, HC_, n=6, tip="king_metal")
        elif style == "dreadlocks":
            if cap:
                _cap(k, fringe=False, sides=False)
            if tail:
                for i in range(9):
                    a = math.radians(-120 + i * 30)
                    x, y = 0.115 * math.sin(a), 0.11 * -math.cos(a) * -1
                    top = Vector((x, max(y, -0.02) + 0.01, 0.9))
                    strand(k, top, top + Vector((x * 0.3, 0.02 + abs(x) * 0.1, -0.2 - 0.03 * (i % 3))), 0.026, 0.026,
                           HC_ if i % 2 else HD_, taper=(0.8, 0.8))
        elif style == "mullet":
            if cap:
                _cap(k)
            if tail:
                H(k, (0, 0.1, 0.72), (0.2, 0.05, 0.18), HC_, taper=(0.8, 0.9), rot=(186, 0, 0))
        elif style == "wild":
            if cap:
                _cap(k)
                for i in range(7):
                    a = i * 360 / 7
                    k.box((0.09 * math.cos(math.radians(a)), 0.03 + 0.08 * math.sin(math.radians(a)), 0.96),
                          (0.06, 0.06, 0.075), HC_, "head", rot=(22, 0, a))
            if tail:
                for i, x in enumerate((-0.09, -0.03, 0.03, 0.09)):
                    H(k, (x, 0.11, 0.76), (0.05, 0.04, 0.16), HC_, taper=(0.4, 0.6), rot=(190, 0, 0))
        elif style == "bun":
            if cap:
                _cap(k, fringe=False, sides=False)
                H(k, (0, -0.094, 0.93), (0.21, 0.03, 0.04), HC_)
            if tail:
                k.ico((0, 0.12, 0.93), (0.055, 0.05, 0.05), HC_, "head")
        elif style == "slicked" and cap:
            HC(k, (0, 0.02, 0.935), (0.232, 0.225, 0.08), HC_)
            H(k, (0, 0.07, 0.87), (0.232, 0.1, 0.15), HC_)
            for x in (-0.05, 0.0, 0.05):
                H(k, (x, -0.02, 0.976), (0.008, 0.18, 0.006), HD_)
        elif style == "pompadour" and cap:
            _cap(k, fringe=False)
            HC(k, (0, -0.06, 0.985), (0.17, 0.1, 0.07), HC_, bevel=0.35)
        elif style == "tonsure" and cap:
            k.cyl((0, 0.01, 0.88), (0, 0.01, 0.93), 0.118, 0.115, 12, HC_, "head")
            H(k, (0, 0.06, 0.84), (0.226, 0.09, 0.08), HC_)
        elif style == "long_braid":
            if cap:
                _cap(k, fringe=False, sides=False)
                H(k, (0, -0.094, 0.934), (0.2, 0.03, 0.03), HC_)
            if tail:
                braid(k, (0, 0.12, 0.86), (0, 0.14, 0.5), 0.032, HC_, n=7, tip="king_sec")
        elif style == "sidelocks":
            if cap:
                HC(k, (0, 0.012, 0.9), (0.222, 0.212, 0.09), HD_, bevel=0.3)
            if tail:
                for sx in (-1, 1):
                    braid(k, (sx * 0.112, -0.03, 0.86), (sx * 0.115, -0.05, 0.66), 0.02, HC_, n=4)
        elif style == "widow" and cap:  # receding: bare temples, hair at the back and sides
            HC(k, (0, 0.05, 0.93), (0.225, 0.14, 0.08), HC_)
            H(k, (0, 0.07, 0.86), (0.232, 0.1, 0.16), HC_)
            for sx in (-1, 1):
                H(k, (sx * 0.112, 0.0, 0.86), (0.03, 0.06, 0.08), HC_)
    return fn


HAIR_TAILS = {"long", "shoulder", "ponytail", "braids", "viking", "dreadlocks", "mullet", "wild", "bun",
              "long_braid", "sidelocks"}


# ---------------------------------------------------------------------------------------------- beards
def _jaw_cover(k, col, depth=0.1, z=0.758, h=0.075, w=0.2):
    HC(k, (0, -0.06, z), (w, depth, h), col)


def beard(style):
    def fn(k, J, u):
        c, d = HC_, HD_
        if style == "stubble":
            HC(k, (0, -0.022, 0.762), (0.176, 0.168, 0.076), d)
            for sx in (-1, 1):
                H(k, (sx * 0.086, -0.04, 0.8), (0.012, 0.05, 0.05), d)
        elif style == "short":
            _jaw_cover(k, c)
            for sx in (-1, 1):
                H(k, (sx * 0.06, -0.106, 0.775), (0.03, 0.024, 0.04), c, rot=(0, sx * 25, 0))
        elif style == "full":
            _jaw_cover(k, c)
            H(k, (0, -0.085, 0.705), (0.12, 0.07, 0.07), c, taper=(1.35, 1.1))
            H(k, (0, -0.095, 0.69), (0.05, 0.04, 0.04), c)
            for sx in (-1, 1):
                H(k, (sx * 0.06, -0.106, 0.775), (0.03, 0.024, 0.04), c, rot=(0, sx * 25, 0))
        elif style == "long":
            _jaw_cover(k, c)
            H(k, (0, -0.09, 0.67), (0.14, 0.07, 0.12), c, taper=(1.4, 1.1))
            H(k, (0, -0.1, 0.6), (0.06, 0.05, 0.06), c, taper=(2, 1.2))
        elif style == "wizard":
            _jaw_cover(k, c)
            H(k, (0, -0.095, 0.64), (0.13, 0.07, 0.16), c, taper=(1.5, 1.1))
            k.cyl((0, -0.1, 0.57), (0, -0.115, 0.42), 0.04, 0.0, 6, c, "head")
        elif style == "forked":
            _jaw_cover(k, c)
            H(k, (0, -0.088, 0.7), (0.12, 0.065, 0.06), c, taper=(1.3, 1))
            for sx in (-1, 1):
                k.cyl((sx * 0.03, -0.095, 0.68), (sx * 0.05, -0.105, 0.57), 0.025, 0.006, 6, c, "head")
        elif style == "braided":
            _jaw_cover(k, c)
            braid(k, (0, -0.1, 0.72), (0, -0.11, 0.56), 0.026, c, n=4, tip="king_metal")
        elif style == "twin_braids":
            _jaw_cover(k, c)
            for sx in (-1, 1):
                braid(k, (sx * 0.035, -0.1, 0.72), (sx * 0.04, -0.11, 0.58), 0.02, c, n=4, tip="king_metal")
        elif style == "goatee":
            H(k, (0, -0.1, 0.735), (0.05, 0.03, 0.05), c, taper=(0.8, 1))
            H(k, (0, -0.105, 0.705), (0.03, 0.025, 0.03), c)
        elif style == "chinstrap":
            for sx in (-1, 1):
                H(k, (sx * 0.083, -0.04, 0.78), (0.022, 0.06, 0.09), c, rot=(0, 0, sx * 10))
            H(k, (0, -0.088, 0.73), (0.16, 0.03, 0.022), c)
        elif style == "muttonchops":
            for sx in (-1, 1):
                H(k, (sx * 0.085, -0.05, 0.775), (0.035, 0.085, 0.08), c, taper=(1.2, 1))
        elif style == "square":
            H(k, (0, -0.07, 0.72), (0.19, 0.08, 0.16), c, taper=(1.05, 1))
            for z in (0.67, 0.71, 0.75):
                H(k, (0, -0.112, z), (0.19, 0.008, 0.01), d)
        elif style == "spade":
            _jaw_cover(k, c)
            H(k, (0, -0.086, 0.69), (0.16, 0.06, 0.09), c, taper=(1.25, 1))
        elif style == "soulpatch":
            H(k, (0, -0.103, 0.757), (0.022, 0.012, 0.022), c)
        elif style == "bushy":
            _jaw_cover(k, c, depth=0.12, w=0.23)
            k.ico((0, -0.09, 0.69), (0.11, 0.06, 0.07), c, "head")
            for sx in (-1, 1):
                k.ico((sx * 0.085, -0.06, 0.74), (0.04, 0.06, 0.05), c, "head")
        elif style == "ducktail":
            _jaw_cover(k, c)
            k.cyl((0, -0.09, 0.71), (0, -0.115, 0.62), 0.05, 0.0, 6, c, "head")
    return fn


def moustache(style):
    def fn(k, J, u):
        c = HC_
        if style == "plain":
            H(k, (0, -0.112, 0.788), (0.1, 0.022, 0.02), c)
        elif style == "handlebar":
            H(k, (0, -0.112, 0.788), (0.08, 0.022, 0.02), c)
            for sx in (-1, 1):
                k.cyl((sx * 0.04, -0.112, 0.788), (sx * 0.075, -0.11, 0.8), 0.011, 0.007, 5, c, "head")
                k.cyl((sx * 0.075, -0.11, 0.8), (sx * 0.08, -0.108, 0.825), 0.007, 0.002, 5, c, "head")
        elif style == "walrus":
            H(k, (0, -0.114, 0.775), (0.12, 0.03, 0.05), c, taper=(1.1, 1))
        elif style == "imperial":
            H(k, (0, -0.112, 0.79), (0.07, 0.022, 0.018), c)
            for sx in (-1, 1):
                k.cyl((sx * 0.032, -0.112, 0.79), (sx * 0.09, -0.11, 0.835), 0.009, 0.002, 5, c, "head")
        elif style == "fu_manchu":
            H(k, (0, -0.112, 0.788), (0.08, 0.02, 0.018), c)
            for sx in (-1, 1):
                k.cyl((sx * 0.04, -0.11, 0.785), (sx * 0.045, -0.11, 0.67), 0.008, 0.003, 5, c, "head")
        elif style == "pencil":
            H(k, (0, -0.108, 0.788), (0.07, 0.012, 0.008), c)
        elif style == "horseshoe":
            H(k, (0, -0.112, 0.788), (0.09, 0.02, 0.018), c)
            for sx in (-1, 1):
                H(k, (sx * 0.042, -0.106, 0.745), (0.014, 0.016, 0.08), c)
        elif style == "chevron":
            H(k, (0, -0.112, 0.786), (0.1, 0.024, 0.028), c, taper=(1.15, 1))
        elif style == "english":
            H(k, (0, -0.112, 0.788), (0.08, 0.02, 0.016), c)
            for sx in (-1, 1):
                k.cyl((sx * 0.035, -0.112, 0.788), (sx * 0.11, -0.1, 0.792), 0.009, 0.002, 5, c, "head")
    return fn


# ---------------------------------------------------------------------------------------------- headgear (custom)
def circlet(k, J, u):
    kit.helm_band(k, 0.9, 0.124, "king_metal", h=0.018, sides=12)
    k.box((0, -0.126, 0.905), (0.026, 0.01, 0.026), "king_sec", "head", rot=(0, 45, 0))
    for sx in (-1, 1):
        k.stud((sx * 0.06, -0.11, 0.905), 0.008, "king_metal_light", "head", n=(sx * 0.4, -1, 0))


def diadem(k, J, u):
    kit.helm_band(k, 0.9, 0.124, "king_metal", h=0.016, sides=12, arc=200, start=170)
    k.prism([(-0.06, 0), (0.06, 0), (0.02, 0.04), (0, 0.075), (-0.02, 0.04)], X, Z, -Y, (0, -0.122, 0.9), 0.008,
            "king_metal", "head")
    k.ico((0, -0.128, 0.928), 0.013, "king_sec", "head")


def spiked_crown(k, J, u):
    kit.helm_band(k, 0.9, 0.13, "king_metal_dark", h=0.03, sides=10, rivets=10, rivet_color="king_metal")
    for i in range(10):
        a = 2 * math.pi * i / 10
        p = Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.915))
        k.cyl(p, p + Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0.085 if i % 2 == 0 else 0.055)), 0.016, 0.0, 4,
              "king_metal", "head")


def horned_helm(k, J, u):
    kit.HELMETS["dome"](k, {**u, "crest": None, "plume": None})
    for sx in (-1, 1):
        pts = [Vector((sx * 0.12, 0.0, 0.93)), Vector((sx * 0.19, -0.01, 0.97)), Vector((sx * 0.22, -0.03, 1.05)),
               Vector((sx * 0.21, -0.05, 1.12))]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            k.cyl(a, b, 0.032 - i * 0.009, 0.023 - i * 0.009 if i < 2 else 0.0, 6, "bone", "head")


def winged_helm(k, J, u):
    kit.HELMETS["dome"](k, {**u, "crest": None, "plume": None})
    for sx in (-1, 1):
        for i in range(4):
            k.box((sx * (0.14 + i * 0.012), 0.02 + i * 0.02, 0.97 + i * 0.03), (0.012, 0.05, 0.11 - i * 0.015),
                  "king_feather" if i % 2 == 0 else "king_feather_dark", "head", rot=(-30 - i * 8, 0, sx * -10))


def laurel(k, J, u):
    for i in range(14):
        a = math.radians(-160 + i * (320 / 13))
        p = Vector((0.125 * math.sin(a), -0.125 * math.cos(a) * -1 * -1, 0.9))
        p = Vector((0.124 * math.sin(a), 0.124 * math.cos(a), 0.905))
        k.leaf(p - Vector((0, 0, 0.005)), Vector((math.cos(a) * (1 if a < 0 else -1) * 0.3, 0, 1)), 0.045, 0.016, 0.006,
               "green" if i % 2 else "tunic_green", "head")
    kit.helm_band(k, 0.895, 0.122, "king_metal", h=0.008, sides=12, arc=300, start=120)


def war_bonnet(k, J, u):
    kit.helm_band(k, 0.9, 0.124, "king_pri", h=0.03, sides=12)
    for i in range(13):
        a = math.radians(-150 + i * 25)
        b = Vector((0.12 * math.sin(a), 0.12 * math.cos(a), 0.91))
        out = Vector((math.sin(a) * 0.35, math.cos(a) * 0.35 + 0.35, 1)).normalized()
        k.leaf(b, out, 0.2, 0.024, 0.006, "king_feather", "head")
        k.leaf(b + out * 0.16, out, 0.05, 0.02, 0.008, "black", "head")
    for sx in (-1, 1):
        k.cyl((sx * 0.12, -0.03, 0.88), (sx * 0.13, -0.03, 0.68), 0.012, 0.012, 5, "king_sec", "head")


def royal_hood(k, J, u):
    kit.HELMETS["hood"](k, {**u, "helmet_color": "king_sec", "hood_band": "king_metal"})


def jester(k, J, u):
    k.chamfer((0, 0.01, 0.92), (0.24, 0.235, 0.1), "king_pri", "head", bevel=0.35)
    for sx, col in ((-1, "king_pri"), (1, "king_sec")):
        k.cyl((sx * 0.06, 0.0, 0.95), (sx * 0.2, 0.04, 1.04), 0.04, 0.012, 6, col, "head")
        k.ico((sx * 0.2, 0.04, 1.04), 0.022, "king_metal", "head")


def wizard_hat(k, J, u):
    k.cyl((0, 0.0, 0.89), (0, 0.0, 0.91), 0.2, 0.2, 14, "king_pri", "head")
    k.cyl((0, 0.0, 0.91), (0, 0.04, 1.08), 0.12, 0.06, 10, "king_pri", "head")
    k.cyl((0, 0.04, 1.08), (0, 0.12, 1.2), 0.06, 0.0, 8, "king_pri", "head")
    kit.helm_band(k, 0.925, 0.118, "king_metal", h=0.02, sides=10)


def sci_helm(k, J, u):
    k.chamfer((0, 0.0, 0.88), (0.26, 0.26, 0.24), "king_metal", "head", bevel=0.35)
    k.box((0, -0.125, 0.85), (0.2, 0.02, 0.05), "glow_cyan", "head", taper=(0.85, 1))
    k.box((0, 0.0, 1.0), (0.04, 0.24, 0.03), "king_pri", "head")
    for sx in (-1, 1):
        k.cyl((sx * 0.13, 0.0, 0.85), (sx * 0.15, 0.0, 0.85), 0.04, 0.04, 8, "king_metal_dark", "head")


def visor_cap(k, J, u):  # officer's peaked cap in the player's colours
    k.cyl((0, 0.01, 0.9), (0, 0.01, 0.945), 0.122, 0.142, 12, "king_pri", "head")
    k.cyl((0, 0.01, 0.945), (0, 0.01, 0.97), 0.142, 0.14, 12, "king_pri", "head")
    kit.helm_band(k, 0.912, 0.124, "king_sec", h=0.022, sides=12)
    k.box((0, -0.14, 0.9), (0.2, 0.08, 0.012), "black", "head", rot=(-14, 0, 0))
    k.ico((0, -0.13, 0.93), (0.022, 0.008, 0.022), "king_metal", "head")


# ---------------------------------------------------------------------------------------------- capes
def _cape_panels(k, col, length=0.5, z=0.43, ragged=False, n=4):
    xs = [(-0.1 + 0.2 * i / (n - 1)) for i in range(n)]
    for i, x in enumerate(xs):
        L = length * (0.85 + 0.15 * ((i * 7) % 3) / 2) if ragged else length
        zc = 0.68 - L / 2
        k.box((x * 1.15, 0.108 + (0.014 if i % 2 else 0), zc), (0.074 * 4 / n * 1.0, 0.022, L),
              col if i % 2 == 0 else shade(col), "spine", taper=(0.8, 1), rot=(-7, -x * 90, 0))
        if ragged:
            k.box((x * 1.15, 0.114, zc - L / 2 - 0.02), (0.03, 0.02, 0.05), shade(col), "spine", taper=(0.2, 1),
                  rot=(180 - 7, 0, 0))


def cape(kind):
    def fn(k, J, u):
        c = "king_sec"
        if kind == "short":
            _cape_panels(k, c, 0.34)
        elif kind == "long":
            _cape_panels(k, c, 0.6)
        elif kind == "royal":
            _cape_panels(k, c, 0.62)
            k.box((0, 0.128, 0.075), (0.3, 0.03, 0.05), "king_ermine", "spine", rot=(-7, 0, 0))
            for x in (-0.09, -0.03, 0.03, 0.09):
                k.box((x, 0.146, 0.075), (0.012, 0.01, 0.02), "black", "spine")
            k.chamfer((0, 0.02, 0.7), (0.34, 0.2, 0.06), "king_ermine", "spine", bevel=0.35)
            for x in (-0.1, -0.03, 0.04, 0.11):
                k.box((x, -0.083, 0.7), (0.012, 0.01, 0.022), "black", "spine")
        elif kind == "fur":
            _cape_panels(k, c, 0.55)
            k.chamfer((0, 0.02, 0.7), (0.34, 0.2, 0.07), "fur", "spine", bevel=0.35)
            for x in (-0.12, -0.04, 0.04, 0.12):
                k.box((x, -0.08, 0.68), (0.06, 0.03, 0.05), "fur_dark", "spine", taper=(0.3, 1), rot=(180, 0, 0))
        elif kind == "tattered":
            _cape_panels(k, "tunic_brown", 0.52, ragged=True, n=5)
        elif kind == "mantle":
            k.chamfer((0, 0.015, 0.66), (0.33, 0.2, 0.1), c, "spine", bevel=0.35, taper=(1.1, 1.0))
            k.box((0, 0.06, 0.6), (0.3, 0.1, 0.06), c, "spine")
        elif kind == "pelt":
            kit.GEAR["pelt_cloak"](k, J, {**u, "pelt": "fur"})
        elif kind == "hooded":
            _cape_panels(k, c, 0.58)
            k.chamfer((0, 0.11, 0.72), (0.2, 0.08, 0.12), c, "spine", bevel=0.4)
        if kind not in ("tattered", "pelt", "mantle"):
            if kind not in ("royal", "fur"):
                k.chamfer((0, 0.03, 0.692), (0.31, 0.17, 0.04), c, "spine", bevel=0.3)
            for sx in (-1, 1):
                k.ico((sx * 0.12, -0.07, 0.69), 0.022, "king_metal", "spine")
    return fn


# ---------------------------------------------------------------------------------------------- shields
SHIELD_SHAPES = {}


def _outline(shape):
    """The shield's outline (u, v points in its face plane, metres) and the emblem scale."""
    P = []
    if shape in ("round", "targe"):
        r = 0.17
        P = [(r * math.cos(2 * math.pi * i / 20), r * math.sin(2 * math.pi * i / 20)) for i in range(20)]
        return P, 0.95, 0.0
    if shape == "buckler":
        r = 0.105
        P = [(r * math.cos(2 * math.pi * i / 16), r * math.sin(2 * math.pi * i / 16)) for i in range(16)]
        return P, 0.55, 0.0
    if shape == "oval":
        P = [(0.14 * math.cos(2 * math.pi * i / 20), 0.24 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
        return P, 0.9, 0.0
    if shape == "kite":
        top = [(0.15 * math.cos(a), 0.12 + 0.07 * math.sin(a)) for a in [math.pi * i / 8 for i in range(9)]]
        P = top + [(-0.14, 0.04), (-0.1, -0.12), (-0.04, -0.25), (0, -0.3), (0.04, -0.25), (0.1, -0.12), (0.14, 0.04)]
        return P[::-1], 0.82, 0.04
    if shape == "heater":
        P = [(0.15, 0.15), (-0.15, 0.15), (-0.148, 0.02), (-0.13, -0.08), (-0.09, -0.16), (0, -0.22), (0.09, -0.16),
             (0.13, -0.08), (0.148, 0.02)]
        return P[::-1], 0.88, 0.0
    if shape == "tower":
        P = [(0.15, 0.27), (-0.15, 0.27), (-0.15, -0.27), (0.15, -0.27)]
        return P[::-1], 1.05, 0.0
    if shape == "pavise":
        P = [(0.13, 0.25), (0.05, 0.28), (-0.05, 0.28), (-0.13, 0.25), (-0.15, -0.25), (0.15, -0.25)]
        return P, 1.0, 0.0
    raise KeyError(shape)


def shield_frame():
    J = {n: Vector(v) for n, v in kit.BASE_JOINTS.items()}
    J.update({n: Vector(v) for n, v in STANCE.items() if n in J})
    return kit.shield_frame(J, {"shield_normal": STANCE["shield_normal"], "shield_offset": STANCE["shield_offset"]})


def shield(shape):
    """A heraldic shield: metal rim, the arms' field, a division (its own part) and the charge (an emblem part)."""
    def fn(k, J, u):
        C, U, V, N = kit.shield_frame(J, u)
        pts, s, cy = _outline(shape)
        rim = [(x * 1.07 + (0.006 if x > 0 else -0.006), y * 1.06) for x, y in pts]
        k.prism(rim, U, V, N, C - N * 0.012, 0.024, "king_metal", "forearm.L")
        k.prism(pts, U, V, N, C + N * 0.004, 0.014, "king_field", "forearm.L")
        # the arm strap behind
        k.box(None, (0.03, 0.12, 0.02), "leather_dark", "forearm.L", mat=basis_mat(U, V, N, C - N * 0.03))
        if shape in ("round", "buckler", "targe"):
            pass
        if shape == "targe":
            for i in range(8):
                a = 2 * math.pi * (i + 0.5) / 8
                k.stud(C + N * 0.012 + (U * math.cos(a) + V * math.sin(a)) * 0.13, 0.011, "king_metal", "forearm.L", n=N)
        if shape in ("kite", "heater", "tower", "pavise"):
            for x, y in pts[:: max(1, len(pts) // 6)]:
                k.stud(C + N * 0.012 + U * x * 0.92 + V * y * 0.92, 0.008, "king_metal_dark", "forearm.L", n=N)
    return fn


def shield_anchor(shape):
    """Where a shield's division and charge go: (face centre, U, V, N, emblem scale)."""
    C, U, V, N = shield_frame()
    pts, s, cy = _outline(shape)
    F = C + N * 0.0115 + V * cy
    return F, U, V, N, s


def clip_poly(P, a, b, c):
    """Keep the part of polygon P where a*x + b*y + c >= 0 (Sutherland-Hodgman)."""
    out = []
    n = len(P)
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def division_polys(div, pts):
    """The second field's polygons of a division over outline pts (heraldic left = the shield's right = +u here)."""
    P = [(x * 0.985, y * 0.985) for x, y in pts]
    w = 0.045
    r2 = math.sqrt(0.5)
    if div == "pale":
        return [clip_poly(P, -1, 0, 0)]
    if div == "fess":
        return [clip_poly(P, 0, -1, 0)]
    if div == "quarterly":
        return [clip_poly(clip_poly(P, -1, 0, 0), 0, 1, 0), clip_poly(clip_poly(P, 1, 0, 0), 0, -1, 0)]
    if div == "bend":
        return [clip_poly(clip_poly(P, r2, r2, w), -r2, -r2, w)]
    if div == "saltire":
        return [clip_poly(clip_poly(P, r2, r2, w), -r2, -r2, w), clip_poly(clip_poly(P, r2, -r2, w), -r2, r2, w)]
    if div == "chevron":
        out = []
        for sx in (-1, 1):
            nx, ny = sx * 0.6, 0.8  # the arm runs down-outward from the apex (0, 0.06)
            c0 = -(nx * 0.0 + ny * 0.06)
            band = clip_poly(clip_poly(P, nx, ny, c0 + w), -nx, -ny, -c0 + w)
            out.append(clip_poly(band, sx, 0, 0.02))
        return out
    return []


def division(shape, div):
    """Flat plates in the second field colour over the shield face (canonical emblem space: u, v, out)."""
    def fn(k, J, u):
        pts, s, cy = _outline(shape)
        pts = [(x, y - cy) for x, y in pts]
        for poly in division_polys(div, pts):
            if len(poly) >= 3:
                k.prism(poly, X, Y, Z, (0, 0, 0.0035), 0.003, "king_field2", "forearm.L")
    return fn


# ---- heraldic charges (canonical emblem space: centre 0, u = X, v = Y, out = Z; sized for a 0.175 round shield)
def _flat(k, pts, z=0.006, th=0.006, col="king_charge", bone="forearm.L"):
    k.prism(pts, X, Y, Z, (0, 0, z), th, col, bone)


def ch_crown(k, J, u):
    _flat(k, [(-0.08, -0.04), (0.08, -0.04), (0.08, 0.0), (0.09, 0.06), (0.045, 0.02), (0.0, 0.08), (-0.045, 0.02),
              (-0.09, 0.06), (-0.08, 0.0)])
    for x in (-0.09, 0.0, 0.09):
        k.ico((x, 0.075 if x else 0.09, 0.008), 0.012, "king_charge", "forearm.L")


def ch_tower(k, J, u):
    _flat(k, [(-0.055, -0.09), (0.055, -0.09), (0.055, 0.05), (0.075, 0.05), (0.075, 0.09), (0.045, 0.09), (0.045, 0.07),
              (0.015, 0.07), (0.015, 0.09), (-0.015, 0.09), (-0.015, 0.07), (-0.045, 0.07), (-0.045, 0.09),
              (-0.075, 0.09), (-0.075, 0.05), (-0.055, 0.05)])
    _flat(k, [(-0.02, -0.09), (0.02, -0.09), (0.02, -0.04), (0.0, -0.025), (-0.02, -0.04)], z=0.01, th=0.004, col="black")


def ch_sword(k, J, u):
    _flat(k, [(-0.014, -0.06), (0.014, -0.06), (0.012, 0.1), (0.0, 0.125), (-0.012, 0.1)])
    _flat(k, [(-0.055, -0.06), (0.055, -0.06), (0.055, -0.045), (-0.055, -0.045)], z=0.009)
    _flat(k, [(-0.009, -0.11), (0.009, -0.11), (0.009, -0.06), (-0.009, -0.06)])
    k.ico((0, -0.115, 0.007), 0.016, "king_charge", "forearm.L")


def ch_wolf(k, J, u):
    _flat(k, [(-0.07, -0.1), (0.05, -0.1), (0.06, -0.02), (0.1, 0.0), (0.1, 0.03), (0.06, 0.05), (0.045, 0.1), (0.02, 0.06),
              (-0.01, 0.1), (-0.02, 0.05), (-0.06, 0.02), (-0.08, -0.04)])
    k.box((0.045, 0.03, 0.013), (0.016, 0.012, 0.006), "black", "forearm.L")


def ch_tree(k, J, u):
    _flat(k, [(-0.014, -0.11), (0.014, -0.11), (0.014, -0.02), (-0.014, -0.02)], col="king_charge")
    for (x, y, r) in ((0, 0.04, 0.06), (-0.05, 0.0, 0.04), (0.05, 0.0, 0.04), (0, 0.09, 0.035)):
        k.cyl((x, y, 0.004), (x, y, 0.011), r, r, 10, "king_charge", "forearm.L")


CHARGES = {"crown": ch_crown, "lion": "b32_lions", "eagle": "b32_eagle", "tower": ch_tower, "sword": ch_sword,
           "star": "vergina_star", "wolf": ch_wolf, "dragon": "b15_dragon", "cross": "b32_cross", "tree": ch_tree,
           "sun": "sun"}


def charge(name):
    v = CHARGES[name]

    def fn(k, J, u):
        if callable(v):
            v(k, J, u)
        else:
            uu = {"shield_r": 0.175, "lions": 1}
            kit.EMBLEMS[v](k, Vector((0, 0, 0)), X.copy(), Y.copy(), Z.copy(), uu, "king_charge", "forearm.L")
    return fn


# ---------------------------------------------------------------------------------------------- weapons (custom)
@kit.gear("king_bow", hands="LR")
def g_king_bow(k, J, u):
    """A war bow held upright in the left hand; an arrow (the proj bone) ready in the right."""
    w = J["wrist_L"]
    Hh = 0.32
    pts = []
    for i in range(9):
        t = -1 + 2 * i / 8
        y = -0.075 * (1 - t * t) - 0.01
        if abs(t) > 0.62:
            y += 0.05 * ((abs(t) - 0.62) / 0.38) ** 2 * 1.6
        pts.append(w + Vector((0.0, y, t * Hh)))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        mid = abs(i - 3.5) / 4
        k.cyl(a, b, 0.017 - 0.006 * mid, 0.017 - 0.006 * mid, 5, "wood_dark", "hand.L")
    k.cyl(w + Vector((0, 0, -0.045)), w + Vector((0, 0, 0.045)), 0.02, 0.02, 6, "king_pri", "hand.L")
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        k.cyl(p, p + (p - q).normalized() * 0.03, 0.011, 0.004, 5, "king_metal", "hand.L")
    k.cyl(pts[0] + Vector((0, 0.006, 0)), pts[-1] + Vector((0, 0.006, 0)), 0.004, 0.004, 3, "linen", "hand.L")
    wr = J["wrist_R"]
    d = Vector((0.0, -1, 0.04)).normalized()
    kit.add_proj(u, wr, d)
    k.cyl(wr - d * 0.06, wr + d * 0.34, 0.006, 0.006, 4, "wood", "proj")
    k.leaf(wr + d * 0.34, d, 0.05, 0.015, 0.005, "king_steel", "proj")
    side = Vector((1, 0, 0))
    for sg in (-1, 1):
        k.box(None, (0.004, 0.022, 0.05), "king_feather", "proj",
              mat=basis_mat(side, d.cross(side), d, wr - d * 0.04 + Vector((0, 0, sg * 0.012))))


@kit.attack("king_shoot")
def a_king_shoot(c):
    """The general's bow: raise it and draw to the cheek, hold, loose (the arrow flies), the string hand snaps back."""
    P0, P1, P2 = kit.Pose(c), kit.Pose(c), kit.Pose(c)
    P0.arm("L", wrist=(-0.11, -0.25, 0.01), pole=(1, 0.3, -0.5))
    P0.arm("R", wrist=(-0.165, -0.03, 0.04), pole=(1, 0.6, -0.1))
    P1.arm("L", wrist=(-0.11, -0.26, 0.02), pole=(1, 0.3, -0.5))
    P1.arm("R", wrist=(-0.13, 0.03, 0.05), pole=(1, 0.6, -0.1))
    P2.arm("L", wrist=(-0.1, -0.25, 0.0), pole=(1, 0.3, -0.5))
    P2.arm("R", wrist=(-0.12, 0.04, 0.02), pole=(1, 0.6, -0.1))
    P0.R("spine", x=-4, z=-4); P0.R("head", x=3, z=4)
    P1.R("spine", x=4, z=2); P1.R("head", x=-3)
    P2.R("spine", x=2, z=1)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.012, -0.012)); P0.R("thigh.R", x=8); P0.R("shin.R", x=14)
        P1.R("hips", tr=(0, -0.01, -0.006))
    keys = kit.std_keys(c, P0, P1, P2, hold=0.08)
    return kit._proj_keys(c, keys, kit.ANTIC + 0.08 + 0.01, 2.8, dur=0.18, arc=0.05)


@kit.gear("king_sceptre", hands="R")
def g_king_sceptre(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("sword_dir", (0.05, -0.45, 0.9))).normalized()
    k.cyl(w - d * 0.08, w + d * 0.36, 0.014, 0.014, 6, "king_metal", "hand.R")
    for t in (0.0, 0.14, 0.26):
        k.cyl(w + d * (t - 0.008), w + d * (t + 0.008), 0.019, 0.019, 6, "king_metal_dark", "hand.R")
    top = w + d * 0.4
    k.ico(top, 0.045, "king_metal", "hand.R")
    k.ico(top, (0.048, 0.048, 0.012), "king_sec", "hand.R")
    k.box(top + d * 0.065, (0.012, 0.012, 0.07), "king_metal", "hand.R", rot=(-25, 0, 0))
    k.box(top + d * 0.07, (0.045, 0.012, 0.012), "king_metal", "hand.R", rot=(-25, 0, 0))
    k.ico(w - d * 0.09, 0.02, "king_metal", "hand.R")


@kit.gear("king_hammer", hands="R")
def g_king_hammer(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("sword_dir", (0.05, -0.45, 0.9))).normalized()
    L = 0.62
    k.cyl(w - d * 0.12, w + d * L, 0.016, 0.015, 6, "wood_dark", "hand.R")
    kit.grip_wrap(k, w, d, "leather_dark", "hand.R", r=0.019)
    h = w + d * L
    side = Vector((0, -1, 0)) - d * d.y
    side.normalize()
    k.box(None, (0.075, 0.18, 0.075), "king_steel", "hand.R", mat=basis_mat(d.cross(side).normalized(), side, d, h))
    for sg in (-1, 1):
        k.box(None, (0.085, 0.02, 0.085), "king_metal", "hand.R",
              mat=basis_mat(d.cross(side).normalized(), side, d, h + side * sg * 0.07))
    k.cyl(h + d * 0.035, h + d * 0.11, 0.02, 0.0, 4, "king_steel", "hand.R")


@kit.gear("king_flag", hands="R")
def g_king_flag(k, J, u):
    """The general's own war banner in his arms' colours (an emblem is anchored on both faces)."""
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y, 0.02)), Vector((w.x, w.y, 1.5))
    k.cyl(a, b, 0.014, 0.014, 6, "wood", "hand.R")
    k.cyl(b, b + Vector((0, 0, 0.09)), 0.03, 0.0, 4, "king_metal", "hand.R")
    k.cyl(b - Vector((0, 0, 0.01)), b + Vector((0, 0, 0.01)), 0.024, 0.024, 6, "king_metal_dark", "hand.R")
    k.box((w.x, w.y + 0.14, 1.43), (0.026, 0.3, 0.026), "wood_dark", "hand.R")
    k.box((w.x, w.y + 0.14, 1.215), (0.012, 0.28, 0.4), "king_field", "hand.R")
    for i in range(4):
        k.box((w.x, w.y + 0.035 + i * 0.07, 0.995), (0.013, 0.05, 0.05), "king_field", "hand.R", taper=(1, 0.3),
              rot=(180, 0, 0))


def flag_anchor():
    J = {n: Vector(v) for n, v in kit.BASE_JOINTS.items()}
    J.update({n: Vector(v) for n, v in STANCE.items() if n in J})
    w = J["wrist_R"]
    out = []
    for sx in (-1, 1):
        n = X * sx
        out.append((Vector((w.x, w.y + 0.14, 1.215)) + n * 0.0065, -Y * sx * -1 if sx > 0 else Y * -1, Z, n, 0.85))
    return out


@kit.gear("king_greatsword", hands="R")
def g_king_greatsword(k, J, u):
    uu = {**u, "blade_shape": "straight", "blade_len": 0.62}
    kit.GEAR["sword"](k, J, uu)


# ---------------------------------------------------------------------------------------------- items
def pauldrons(kind):
    def fn(k, J, u):
        for s in "RL":
            sh = J["shoulder_" + s]
            side = -1 if s == "R" else 1
            if kind == "plate":
                k.chamfer(sh + Vector((side * 0.012, 0, 0.012)), (0.09, 0.11, 0.055), "king_metal", "spine", bevel=0.35,
                          rot=(0, side * 22, 0))
                k.box(sh + Vector((side * 0.038, 0, -0.024)), (0.032, 0.1, 0.032), "king_metal_dark", "spine",
                      rot=(0, side * 22, 0))
            elif kind == "layered":
                for i in range(3):
                    k.chamfer(sh + Vector((side * (0.015 + i * 0.012), 0, 0.016 - i * 0.03)),
                              (0.095 - i * 0.008, 0.11, 0.035), "king_metal" if i % 2 == 0 else "king_metal_dark",
                              "spine", bevel=0.3, rot=(0, side * (22 + i * 8), 0))
            elif kind == "spiked":
                k.chamfer(sh + Vector((side * 0.012, 0, 0.012)), (0.09, 0.11, 0.055), "king_steel_dark", "spine",
                          bevel=0.35, rot=(0, side * 22, 0))
                for dy in (-0.035, 0.0, 0.035):
                    p = sh + Vector((side * 0.025, dy, 0.04))
                    k.cyl(p, p + Vector((side * 0.02, 0, 0.07)), 0.014, 0.0, 4, "king_metal", "spine")
            elif kind == "fur":
                k.ico(sh + Vector((side * 0.01, 0, 0.02)), (0.075, 0.08, 0.05), "fur", "spine")
                k.ico(sh + Vector((side * 0.03, -0.02, 0.0)), (0.05, 0.06, 0.04), "fur_dark", "spine")
            elif kind == "epaulettes":
                k.box(sh + Vector((side * 0.0, 0, 0.022)), (0.07, 0.07, 0.016), "king_metal", "spine")
                for i in range(5):
                    k.box(sh + Vector((side * 0.035, -0.03 + i * 0.015, -0.0)), (0.006, 0.006, 0.04), "king_metal_light",
                          "spine")
            elif kind == "skull":
                k.chamfer(sh + Vector((side * 0.012, 0, 0.012)), (0.08, 0.1, 0.05), "king_steel_dark", "spine",
                          bevel=0.35, rot=(0, side * 22, 0))
                k.chamfer(sh + Vector((side * 0.035, -0.0, 0.035)), (0.05, 0.055, 0.05), "bone", "spine", bevel=0.35)
                for sy in (-1, 1):
                    k.box(sh + Vector((side * 0.06, sy * 0.012 - 0.0, 0.04)), (0.004, 0.014, 0.014), "black", "spine")
            elif kind == "lion":
                k.chamfer(sh + Vector((side * 0.012, 0, 0.012)), (0.09, 0.11, 0.055), "king_metal", "spine", bevel=0.35,
                          rot=(0, side * 22, 0))
                k.ico(sh + Vector((side * 0.05, 0, 0.02)), (0.02, 0.045, 0.04), "king_metal_dark", "spine")
                k.box(sh + Vector((side * 0.062, -0.02, 0.025)), (0.008, 0.012, 0.012), "king_sec", "spine")
    return fn


def gloves(kind):
    def fn(k, J, u):
        for s in "RL":
            w, e = J["wrist_" + s], J["elbow_" + s]
            d = (w - e).normalized()
            R = kit.frame(d)
            col = {"gloves": "leather_dark", "gauntlets": "king_metal", "white": "white", "bracers": "king_metal",
                   "claws": "king_steel_dark"}[kind]
            if kind in ("gloves", "gauntlets", "white", "claws"):
                k.chamfer(None, (0.068, 0.073, 0.078), col, "hand." + s, bevel=0.25, mat=T(w + d * 0.02) @ R)
                k.cyl(w - d * 0.055, w + d * 0.0, 0.042 if kind != "gauntlets" else 0.046, 0.04, 8,
                      col if kind != "gauntlets" else "king_metal_dark", "hand." + s)
            if kind == "bracers":
                k.cyl(w - d * 0.09, w - d * 0.015, 0.04, 0.037, 8, col, "forearm." + s)
                k.cyl(w - d * 0.06, w - d * 0.045, 0.042, 0.042, 8, "king_metal_dark", "forearm." + s)
            if kind == "claws":
                for i in range(3):
                    o = (R @ Vector(((i - 1) * 0.02, -0.03, 0, 0))).to_3d()
                    k.cyl(w + d * 0.05 + o, w + d * 0.12 + o, 0.007, 0.0, 4, "king_steel", "hand." + s)
    return fn


def boots(kind):
    def fn(k, J, u):
        for s in "RL":
            knee, ank = J["knee_" + s], J["ankle_" + s]
            dd = (ank - knee)
            if kind == "tall":
                c = "leather_dark"
                k.cyl(knee + dd * 0.25, ank + Vector((0, 0, -0.01)), 0.047, 0.042, 8, c, "shin." + s)
            elif kind == "riding":
                c = "black"
                k.cyl(knee + dd * 0.05, ank + Vector((0, 0, -0.01)), 0.048, 0.042, 8, c, "shin." + s)
                k.cyl(knee + dd * 0.02, knee + dd * 0.12, 0.052, 0.05, 8, "leather_light", "shin." + s)
            elif kind == "sabatons":
                c = "king_metal"
                k.cyl(knee + dd * 0.1, ank + Vector((0, 0, -0.01)), 0.048, 0.043, 8, c, "shin." + s)
                k.ico(knee + Vector((0, -0.022, 0.0)), (0.045, 0.036, 0.047), "king_metal_dark", "shin." + s)
            elif kind == "fur":
                c = "fur"
                k.cyl(knee + dd * 0.45, ank + Vector((0, 0, -0.01)), 0.05, 0.047, 8, c, "shin." + s)
                k.cyl(knee + dd * 0.4, knee + dd * 0.52, 0.056, 0.056, 8, "fur_light", "shin." + s)
            elif kind == "sandals":
                c = "leather"
                for t in (0.3, 0.55, 0.8):
                    p = knee + dd * t
                    k.cyl(p - dd.normalized() * 0.006, p + dd.normalized() * 0.006, 0.041 - t * 0.008, 0.041 - t * 0.008,
                          8, c, "shin." + s)
                k.box((ank.x, ank.y - 0.03, 0.009), (0.084, 0.142, 0.018), "leather_dark", "shin." + s)
                continue
            elif kind == "greaves":
                c = "king_metal"
                k.cyl(knee + dd * 0.08, ank - dd.normalized() * 0.02, 0.05, 0.041, 8, c, "shin." + s)
                k.ico(knee + Vector((0, -0.02, 0.005)), (0.042, 0.035, 0.045), c, "shin." + s)
                continue
            k.box((ank.x, ank.y - 0.03, 0.037), (0.084, 0.144, 0.074), c, "shin." + s, taper=(0.9, 0.8))
            k.box((ank.x, ank.y - 0.03, 0.009), (0.088, 0.148, 0.018), shade(c) if c != "black" else "leather_dark",
                  "shin." + s)
    return fn


def amulet(k, J, u):
    k.ring((0, -0.01, 0.675), (0, 0.25, 1), 0.085, 9, (0.014, 0.014, 0.022), "king_metal", "spine", start=200, arc=140)
    k.cyl((0, -0.098, 0.6), (0, -0.104, 0.6), 0.03, 0.03, 8, "king_metal", "spine")
    k.ico((0, -0.106, 0.6), (0.017, 0.008, 0.017), "king_sec", "spine")
    k.beam((0, -0.09, 0.64), (0, -0.1, 0.625), 0.008, 0.008, "king_metal", "spine")


def chain_of_office(k, J, u):
    k.ring((0, -0.005, 0.655), (0, 0.35, 1), 0.105, 13, (0.022, 0.016, 0.022), "king_metal", "spine", start=195, arc=150,
           color2="king_metal_dark")
    k.chamfer((0, -0.104, 0.57), (0.05, 0.012, 0.05), "king_metal", "spine", bevel=0.3)
    k.ico((0, -0.112, 0.57), (0.014, 0.006, 0.014), "king_sec", "spine")


def pouches(k, J, u):
    for x in (0.07, 0.12):
        k.chamfer((x, -0.07, 0.43), (0.045, 0.035, 0.055), "leather", "spine", bevel=0.25)
        k.box((x, -0.089, 0.448), (0.046, 0.006, 0.02), "leather_dark", "spine")


def dagger(k, J, u):
    p = Vector((0.1, -0.075, 0.44))
    d = Vector((0.15, -0.2, -1)).normalized()
    k.cyl(p, p + d * 0.13, 0.016, 0.012, 6, "leather_dark", "spine")
    k.cyl(p - d * 0.01, p - d * 0.05, 0.01, 0.01, 6, "leather_dark", "spine")
    k.box(None, (0.06, 0.016, 0.014), "king_metal", "spine", mat=basis_mat(Vector((1, 0, 0)), Vector((0, 1, 0)), Z, p - d * 0.008))
    k.ico(p - d * 0.06, 0.013, "king_metal", "spine")


def potions(k, J, u):
    for x, col in ((0.06, "glow_red"), (0.1, "glow_blue"), (0.14, "glow_green")):
        k.cyl((x, -0.07, 0.41), (x, -0.07, 0.45), 0.017, 0.017, 6, col, "spine")
        k.cyl((x, -0.07, 0.45), (x, -0.07, 0.465), 0.007, 0.007, 5, "king_glass", "spine")
        k.cyl((x, -0.07, 0.465), (x, -0.07, 0.474), 0.009, 0.009, 5, "wood", "spine")


def sash(k, J, u):
    k.box((0, -0.078, 0.56), (0.05, 0.016, 0.33), "king_sec", "spine", rot=(0, 36, 0))
    k.box((0, 0.078, 0.56), (0.05, 0.016, 0.33), "king_sec", "spine", rot=(0, -36, 0))
    k.box((0.1, -0.075, 0.41), (0.05, 0.03, 0.05), "king_sec_dark", "spine")
    k.box((0.105, -0.082, 0.36), (0.03, 0.01, 0.08), "king_sec", "spine", rot=(0, 10, 0))


def scabbard(k, J, u):
    a = Vector((0.12, -0.03, 0.46))
    d = Vector((0.12, 0.45, -1)).normalized()
    k.cyl(a, a + d * 0.36, 0.022, 0.018, 6, "leather_dark", "hips")
    k.cyl(a + d * 0.35, a + d * 0.38, 0.02, 0.0, 6, "king_metal", "hips")
    k.box(None, (0.09, 0.018, 0.016), "king_metal", "hips", mat=basis_mat(X, Y, Z, a - d * 0.01))
    k.cyl(a - d * 0.01, a - d * 0.08, 0.013, 0.013, 6, "leather", "hips")
    k.ico(a - d * 0.09, 0.016, "king_metal", "hips")


def wings(kind):
    def fn(k, J, u):
        for sx in (-1, 1):
            if kind == "angel":
                for i in range(6):
                    base = Vector((sx * 0.05, 0.11, 0.62))
                    dd = Vector((sx * (0.9 - i * 0.08), 0.3, 0.5 - i * 0.22)).normalized()
                    k.leaf(base, dd, 0.42 - i * 0.04, 0.05, 0.012, "king_feather" if i % 2 == 0 else "king_feather_dark",
                           "spine", side=Vector((0, 1, 0)).cross(dd))
            elif kind == "bat":
                tip = Vector((sx * 0.5, 0.22, 0.85))
                base = Vector((sx * 0.05, 0.11, 0.64))
                k.beam(base, tip, 0.018, 0.018, "king_bat", "spine")
                for i, end in enumerate((Vector((sx * 0.46, 0.24, 0.45)), Vector((sx * 0.3, 0.2, 0.36)),
                                         Vector((sx * 0.15, 0.15, 0.4)))):
                    k.beam(tip, end, 0.01, 0.01, "king_bat", "spine")
                    nxt = [tip, Vector((sx * 0.46, 0.24, 0.45)), Vector((sx * 0.3, 0.2, 0.36)), Vector((sx * 0.15, 0.15, 0.4)),
                           base]
                for a, b in zip(nxt[:-1], nxt[1:]):
                    k.prism([(0, 0), ((b - tip).x, (b - tip).z), ((a - tip).x, (a - tip).z)], X, Z, Y, tip + Vector((0, 0.0, 0)),
                            0.006, "king_sec_dark", "spine")
            elif kind == "hussar":
                base = Vector((sx * 0.07, 0.11, 0.45))
                top = Vector((sx * 0.1, 0.16, 1.05))
                k.cyl(base, top, 0.012, 0.012, 5, "wood_dark", "spine")
                for i in range(9):
                    p = base.lerp(top, i / 8)
                    k.leaf(p, Vector((sx * 0.15, 0.9, 0.35)).normalized(), 0.12, 0.022, 0.008,
                           "king_feather" if i % 2 == 0 else "king_feather_dark", "spine")
    return fn


def jetpack(k, J, u):
    k.chamfer((0, 0.13, 0.57), (0.2, 0.08, 0.22), "king_steel", "spine", bevel=0.3)
    for sx in (-1, 1):
        k.cyl((sx * 0.065, 0.17, 0.66), (sx * 0.065, 0.17, 0.44), 0.04, 0.04, 8, "king_metal", "spine")
        k.cyl((sx * 0.065, 0.17, 0.44), (sx * 0.065, 0.17, 0.41), 0.04, 0.03, 8, "king_steel_dark", "spine")
        k.cyl((sx * 0.065, 0.17, 0.41), (sx * 0.065, 0.17, 0.33), 0.026, 0.0, 6, "glow_orange", "spine")
    k.box((0, 0.12, 0.62), (0.16, 0.02, 0.03), "king_pri", "spine")


def back_sword(k, J, u):
    a = Vector((0.12, 0.12, 0.3))
    d = Vector((-0.45, 0.05, 1)).normalized()
    k.cyl(a, a + d * 0.5, 0.025, 0.022, 6, "leather_dark", "spine")
    k.box(None, (0.13, 0.02, 0.022), "king_metal", "spine", mat=basis_mat(Vector((1, 0, 0.45)).normalized(), Y, d, a + d * 0.51))
    k.cyl(a + d * 0.52, a + d * 0.64, 0.016, 0.016, 6, "leather", "spine")
    k.ico(a + d * 0.66, 0.022, "king_metal", "spine")
    k.box((0, 0.03, 0.58), (0.03, 0.17, 0.02), "leather_dark", "spine", rot=(0, 45, 0))


def cape_shield(k, J, u):  # (unused placeholder for future back shields)
    pass


def _bird(k, base, body, dark, beak, size=1.0, bone="spine", owl=False, parrot2=None):
    s = size
    k.ico(base + Vector((0, 0, 0.05 * s)), (0.032 * s, 0.045 * s, 0.05 * s), body, bone, rot=(-15, 0, 0))
    k.ico(base + Vector((0, -0.02 * s, 0.11 * s)), (0.028 * s, 0.028 * s, 0.028 * s) if not owl else
          (0.036 * s, 0.03 * s, 0.032 * s), body, bone)
    k.cyl(base + Vector((0, -0.045 * s, 0.11 * s)), base + Vector((0, -0.07 * s, 0.1 * s)), 0.01 * s, 0.0, 4, beak, bone)
    for sx in (-1, 1):
        k.box(base + Vector((sx * 0.012 * s, -0.044 * s, 0.12 * s)), (0.01 * s, 0.004, 0.01 * s),
              "black" if not owl else "bronze_light", bone)
        k.box(base + Vector((sx * 0.03 * s, 0.01 * s, 0.05 * s)), (0.012 * s, 0.06 * s, 0.06 * s), parrot2 or dark, bone,
              rot=(-20, 0, 0))
    k.box(base + Vector((0, 0.045 * s, 0.01 * s)), (0.03 * s, 0.05 * s, 0.01 * s), dark, bone, rot=(-30, 0, 0))
    if owl:
        for sx in (-1, 1):
            k.cyl(base + Vector((sx * 0.018 * s, -0.01 * s, 0.135 * s)), base + Vector((sx * 0.026 * s, -0.0, 0.16 * s)),
                  0.009 * s, 0.0, 4, body, bone)


def pet(kind):
    def fn(k, J, u):
        base = Vector((0.155, 0.0, 0.69))  # the left shoulder
        if kind == "hawk":
            _bird(k, base, "king_hawk", "king_hawk_dark", "king_beak")
        elif kind == "raven":
            _bird(k, base, "king_raven", "black", "black")
        elif kind == "owl":
            _bird(k, base, "king_owl", "leather", "bone", owl=True)
        elif kind == "parrot":
            _bird(k, base, "king_parrot", "king_parrot2", "bone", parrot2="blue")
        elif kind == "dove":
            _bird(k, base, "white", "linen", "bronze_light", size=0.85)
        elif kind == "cat":
            b = base + Vector((0.0, 0.03, 0.0))
            k.ico(b + Vector((0, 0, 0.035)), (0.035, 0.07, 0.035), "king_cat", "spine")
            k.ico(b + Vector((0, -0.07, 0.06)), (0.032, 0.03, 0.03), "king_cat", "spine")
            for sx in (-1, 1):
                k.cyl(b + Vector((sx * 0.016, -0.075, 0.08)), b + Vector((sx * 0.02, -0.075, 0.105)), 0.012, 0.0, 4,
                      "king_cat", "spine")
                k.box(b + Vector((sx * 0.013, -0.1, 0.066)), (0.008, 0.004, 0.008), "glow_green", "spine")
            k.cyl(b + Vector((0, 0.06, 0.03)), b + Vector((0.04, 0.09, -0.08)), 0.01, 0.006, 5, "king_cat", "spine")
        elif kind == "dragonling":
            b = base + Vector((0.0, 0.01, 0.0))
            k.ico(b + Vector((0, 0, 0.05)), (0.03, 0.05, 0.045), "green", "spine", rot=(-20, 0, 0))
            k.ico(b + Vector((0, -0.04, 0.11)), (0.024, 0.035, 0.022), "green", "spine")
            k.box(b + Vector((0, -0.065, 0.12)), (0.008, 0.004, 0.006), "glow_orange", "spine")
            for sx in (-1, 1):
                k.prism([(0, 0), (sx * 0.08, 0.05), (sx * 0.06, -0.02)], X, Z, Y, b + Vector((0, 0.01, 0.07)), 0.005,
                        "tunic_green", "spine")
            k.cyl(b + Vector((0, 0.04, 0.03)), b + Vector((0, 0.1, -0.06)), 0.012, 0.0, 5, "green", "spine")
    return fn


def face_item(kind):
    def fn(k, J, u):
        if kind == "monocle":
            k.cyl((-0.047, -0.112, 0.842), (-0.047, -0.116, 0.842), 0.026, 0.026, 10, "king_metal", "head")
            k.cyl((-0.047, -0.117, 0.842), (-0.047, -0.118, 0.842), 0.021, 0.021, 10, "king_glass", "head")
            k.beam((-0.07, -0.115, 0.83), (-0.09, -0.11, 0.7), 0.003, 0.003, "king_metal", "head")
        elif kind == "goggles":
            k.cyl((0, 0, 0.9), (0, 0, 0.92), 0.113, 0.113, 10, "leather_dark", "head")
            for sx in (-1, 1):
                k.cyl((sx * 0.045, -0.105, 0.93), (sx * 0.045, -0.13, 0.93), 0.03, 0.028, 8, "king_metal", "head")
                k.cyl((sx * 0.045, -0.13, 0.93), (sx * 0.045, -0.132, 0.93), 0.022, 0.022, 8, "king_glass", "head")
        elif kind == "earring":
            k.cyl((-0.115, 0.0, 0.79), (-0.115, 0.0, 0.775), 0.015, 0.015, 8, "king_metal", "head")
        elif kind == "nose_ring":
            k.cyl((0, -0.126, 0.79), (0, -0.126, 0.78), 0.012, 0.012, 8, "king_metal", "head")
        elif kind == "headband":
            k.cyl((0, 0.0, 0.89), (0, 0.0, 0.92), 0.114, 0.114, 10, "king_sec", "head")
            k.box((0, 0.13, 0.86), (0.03, 0.02, 0.1), "king_sec", "head", rot=(15, 0, 0))
        else:
            kit.GEAR[kind](k, J, u)
    return fn
