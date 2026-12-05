"""
Shared low-poly kit for the booster-pack army game (Blender 5.x, headless).

Faction files in factions/ describe units as data (plus optional custom gear,
helmets or whole builders); build.py turns them into rigged, animated GLBs.

Conventions
-----------
* Units face -Y in Blender (= +Z forward in glTF). A unit's right side is -X.
* A 1.0-scale infantryman is ~1.0 units tall (helmet crest excluded).
* Every face gets one palette colour; all units share one palette texture.
  Colours named "glow_*" go on a second, emissive material (boss rings etc.).
* Every part is rigidly bound to one bone. Bone names are prefixed per
  sub-assembly (rider_, h1_, c1_ ...) so units can combine several rigs.
* Clips baked into every GLB (24 fps): Idle and Walk (seamless loops) and Attack
  (one strike, starts and ends in the rest pose). See the Animation section.

Pose / animation axes (armature space, before the unit is turned):
  rotation about X: +deg tips an upright bone forward (-Y) and swings a
  hanging bone (leg, arm) backward. Rotation about Z: +deg turns to the
  unit's left. Quadruped body about X: -deg rears up.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("KIT_OUT") or os.path.join(HERE, "out")
I4 = Matrix.Identity(4)

# --------------------------------------------------------------------------
# Palette. Base colours here; faction files may add PALETTE_EXTRA entries.
# --------------------------------------------------------------------------
PALETTE = {
    "skin": "#c98b5c", "skin_dark": "#9a6440", "skin_tan": "#b97a4b", "skin_deep": "#7a4a2c",
    "hair_black": "#2b1d14", "hair_brown": "#5b3920", "hair_red": "#8a3b1c", "hair_grey": "#8d8378",
    "eye": "#1b1310",
    "bronze": "#c9922f", "bronze_dark": "#8c5f1c", "bronze_light": "#e8bf62", "gold": "#f0c64a",
    "iron": "#9aa1a8", "iron_dark": "#5c6268",
    "red": "#b0281f", "red_dark": "#6f1712", "crimson": "#8e1d26",
    "white": "#ece2c8", "linen": "#d8c7a0", "linen_dark": "#b09a72",
    "leather": "#6e4526", "leather_dark": "#47301c", "leather_light": "#94643a",
    "wood": "#7c5332", "wood_dark": "#523621",
    "tunic_brown": "#8a6a45", "tunic_green": "#4f6b3a", "tunic_blue": "#2f4f8f",
    "fur": "#6b4a2e", "fur_dark": "#43301e", "fur_light": "#a07a52",
    "plume_white": "#f3ecdc", "black": "#1e1a18", "drumhead": "#e3d0a4",
    "teal": "#2c7a78", "purple": "#5a2f7a", "green": "#3f7a3a", "blue": "#2f5aa8",
    "stone": "#8d8a82", "bone": "#e6dcc2",
    "red_light": "#d04a3a", "plume_cream": "#d6c8a8", "tunic_brown_dark": "#6a4f31",
    "eye_white": "#f2ece0",
    "horse_bay": "#7a4527", "horse_bay_dark": "#4a2a18", "horse_grey": "#b8b2a6", "horse_grey_dark": "#7d776e",
    "horse_black": "#2e2622", "horse_white": "#e4ddcf", "hoof": "#2a221d",
    "bear_brown": "#7b4a2b", "bear_dark": "#4a2c19", "bear_muzzle": "#b48a5e",
    "teeth": "#efe6cf", "claw": "#d8cdb4",
    "glow_gold": "#ffd34d", "glow_red": "#ff4433", "glow_blue": "#4fa8ff", "glow_green": "#59ff7a",
    "glow_purple": "#c45cff", "glow_white": "#fff6e0",
    "glow_orange": "#ff8a1f", "glow_teal": "#22e0c4", "glow_crimson": "#ff1f3d", "glow_cyan": "#3fe8ff",
    "glow_amber": "#ffb627", "glow_lapis": "#2f6bff", "glow_olive": "#b8e04a", "glow_violet": "#9d4dff",
    "elephant_grey": "#8a8580", "elephant_grey_dark": "#5e5a56", "ivory": "#efe5c8",
    "camel_tan": "#c49a62", "camel_tan_dark": "#94703f",
}
SHADE = {"red": "red_dark", "crimson": "red_dark", "bronze": "bronze_dark", "gold": "bronze",
         "tunic_brown": "tunic_brown_dark", "plume_white": "plume_cream", "linen": "linen_dark",
         "skin": "skin_dark", "leather": "leather_dark", "iron": "iron_dark", "wood": "wood_dark",
         "red_dark": "black", "bronze_light": "bronze", "horse_bay": "horse_bay_dark",
         "horse_grey": "horse_grey_dark", "bear_brown": "bear_dark", "fur": "fur_dark",
         "skin_tan": "skin_dark", "skin_deep": "eye", "white": "linen", "blue": "tunic_blue",
         "tunic_blue": "black", "green": "tunic_green", "tunic_green": "black", "purple": "black",
         "teal": "black", "elephant_grey": "elephant_grey_dark", "elephant_grey_dark": "black",
         "camel_tan": "camel_tan_dark", "camel_tan_dark": "leather_dark", "ivory": "bone"}
PAL_COLS = 16
CELL = 4


def shade(c):
    return SHADE.get(c, c)


def pal_names():
    return list(PALETTE.keys())


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def pal_uv(name):
    names = pal_names()
    i = names.index(name)
    rows = math.ceil(len(names) / PAL_COLS)
    c, r = i % PAL_COLS, i // PAL_COLS
    return ((c + 0.5) / PAL_COLS, 1 - (r + 0.5) / rows)


def make_palette_image():
    names = pal_names()
    rows = math.ceil(len(names) / PAL_COLS)
    W, H = PAL_COLS * CELL, rows * CELL
    img = bpy.data.images.new("palette", W, H, alpha=False)
    px = [0.0] * (W * H * 4)
    for i, n in enumerate(names):
        c, r = i % PAL_COLS, i // PAL_COLS
        rgb = hex_rgb(PALETTE[n])
        for y in range(CELL):
            for x in range(CELL):
                py = H - 1 - (r * CELL + y)
                k = (py * W + c * CELL + x) * 4
                px[k:k + 4] = [*rgb, 1.0]
    img.pixels = px
    os.makedirs(OUT, exist_ok=True)
    img.filepath_raw = os.path.join(OUT, "palette.png")
    img.file_format = "PNG"
    img.save()
    return img


# --------------------------------------------------------------------------
# Maths helpers
# --------------------------------------------------------------------------
def euler(rot):
    return Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def T(v):
    return Matrix.Translation(Vector(v))


def frame(z):
    """Rotation whose local Z points along z."""
    return Vector(z).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()


def plane_basis(n):
    n = Vector(n).normalized()
    v = (Vector((0, 0, 1)) - n * n.z).normalized()
    return v.cross(n).normalized(), v, n


def basis_mat(x, y, z, origin):
    M = Matrix.Identity(4)
    M.col[0][:3], M.col[1][:3], M.col[2][:3] = x, y, z
    M.col[3][:3] = origin
    return M


# --------------------------------------------------------------------------
# Kit: mesh accumulator + skeleton + animation parts
# --------------------------------------------------------------------------
class Kit:
    def __init__(self, scale=1.0):
        self.v, self.f, self.fc, self.vb = [], [], [], []
        self.s = scale
        self.xf = {}       # full bone name -> body-space-to-unit transform
        self.prefix = ""   # applied to bone names in add()/bone()
        self.bones = []    # (name, head, tail, parent)
        self.parts = []    # animation components: dicts with "kind" and "prefix"
        self.scaled = set()  # bones whose scale is animated (pop-in / muzzle flash); proj bones are added
        self.reins = []    # reins waiting for their rider / driver (drawn by finish_reins)

    def full(self, bone):
        return bone[1:] if bone.startswith("@") else self.prefix + bone

    def add(self, verts, faces, color, bone):
        assert color in PALETTE, f"unknown palette colour {color!r}"
        bone = self.full(bone)
        M = self.xf.get(bone)
        o = len(self.v)
        for p in verts:
            p = Vector(p)
            if M is not None:
                p = M @ p
            self.v.append(p * self.s)
        self.f += [[i + o for i in fa] for fa in faces]
        self.fc += [color] * len(faces)
        self.vb += [bone] * len(verts)

    def bone(self, name, head, tail, parent=None):
        name = self.full(name)
        par = self.full(parent) if parent else None
        M = self.xf.get(name, I4)
        self.bones.append((name, (M @ Vector(head)) * self.s, (M @ Vector(tail)) * self.s, par))

    def set_xf(self, names, M):
        for n in names:
            self.xf[self.full(n)] = M

    # ---- primitives ------------------------------------------------------
    def box(self, c, size, color, bone, taper=(1, 1), rot=(0, 0, 0), mat=None):
        sx, sy, sz = (s / 2 for s in size)
        tx, ty = taper
        loc = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
               (-sx * tx, -sy * ty, sz), (sx * tx, -sy * ty, sz), (sx * tx, sy * ty, sz), (-sx * tx, sy * ty, sz)]
        faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        M = mat if mat is not None else T(c) @ euler(rot)
        self.add([M @ Vector(p) for p in loc], faces, color, bone)

    def beam(self, p0, p1, w, h, color, bone, taper=(1, 1), up=(0, 0, 1)):
        """Box spanning p0->p1 (local Z), width w (X) and depth h (Y)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        z = d.normalized()
        x = Vector(up).cross(z)
        if x.length < 1e-4:
            x = Vector((1, 0, 0))
        x.normalize()
        y = z.cross(x).normalized()
        self.box(None, (w, h, d.length), color, bone, taper=taper, mat=basis_mat(x, y, z, (p0 + p1) / 2))

    def cyl(self, p0, p1, r0, r1=None, sides=6, color="wood", bone="root", twist=0.0):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        r1 = r0 if r1 is None else r1
        M = T(p0) @ frame(d)
        ring = lambda z, r: [M @ Vector((r * math.cos(2 * math.pi * i / sides + twist),
                                         r * math.sin(2 * math.pi * i / sides + twist), z)) for i in range(sides)]
        verts = ring(0, r0)
        faces = [list(range(sides))[::-1]]
        if r1 <= 0:
            verts.append(M @ Vector((0, 0, L)))
            faces += [[i, (i + 1) % sides, sides] for i in range(sides)]
        else:
            verts += ring(L, r1)
            faces += [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in range(sides)]
            faces.append([sides + i for i in range(sides)])
        self.add(verts, faces, color, bone)

    def leaf(self, p0, d, length, width, thick, color, bone, mid=0.4, side=None):
        p0, d = Vector(p0), Vector(d).normalized()
        if side is None:
            side = d.cross(Vector((0, 0, 1))) if abs(d.z) < 0.95 else d.cross(Vector((1, 0, 0)))
        s = Vector(side).normalized()
        n = d.cross(s).normalized()
        m = p0 + d * length * mid
        verts = [p0, m + s * width, m + n * thick, m - s * width, m - n * thick, p0 + d * length]
        faces = [[0, 2, 1], [0, 3, 2], [0, 4, 3], [0, 1, 4], [5, 1, 2], [5, 2, 3], [5, 3, 4], [5, 4, 1]]
        self.add(verts, faces, color, bone)

    def _from_bm(self, bm, M, color, bone):
        bm.verts.ensure_lookup_table()
        idx = {v: i for i, v in enumerate(bm.verts)}
        self.add([M @ v.co for v in bm.verts], [[idx[v] for v in f.verts] for f in bm.faces], color, bone)
        bm.free()

    def ico(self, c, r, color, bone, sub=1, rot=(0, 0, 0)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        rx, ry, rz = r if isinstance(r, (tuple, list)) else (r, r, r)
        self._from_bm(bm, T(c) @ euler(rot) @ Matrix.Diagonal((rx, ry, rz, 1)), color, bone)

    def chamfer(self, c, size, color, bone, bevel=0.25, taper=(1, 1), rot=(0, 0, 0), mat=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
            if v.co.z > 0:
                v.co.x *= taper[0]; v.co.y *= taper[1]
        try:
            bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=bevel * min(size),
                            offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES")
        except Exception as e:
            print("bevel failed:", e)
        self._from_bm(bm, mat if mat is not None else T(c) @ euler(rot), color, bone)

    def strip(self, C, u, v, n, a, b, width, depth, color, bone, lift=0.0):
        a, b = Vector(a), Vector(b)
        mid, d = (a + b) / 2, b - a
        x = (u * d.x + v * d.y).normalized()
        y = n.cross(x).normalized()
        M = basis_mat(x, y, n, C + u * mid.x + v * mid.y + n * lift)
        self.box(None, (d.length + width * 0.5, width, depth), color, bone, mat=M)

    def ring(self, c, axis, r, n, size, color, bone, color2=None, start=0.0, arc=360.0):
        c, axis = Vector(c), Vector(axis).normalized()
        R = frame(axis)
        for i in range(n):
            a = math.radians(start + arc * (i + 0.5) / n)
            radial = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d().normalized()
            tang = axis.cross(radial).normalized()
            self.box(None, size, color2 if (color2 and i % 2) else color, bone,
                     mat=basis_mat(tang, radial, axis, c + radial * r))

    def stud(self, c, r, color, bone, n=None):
        """Cheap rivet / stud: an 8-tri octahedron (squashed along normal n if given)."""
        c = Vector(c)
        if n is None:
            ax = [Vector((r, 0, 0)), Vector((0, r, 0)), Vector((0, 0, r))]
        else:
            z = Vector(n).normalized()
            x = z.cross(Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))).normalized()
            y = z.cross(x)
            ax = [x * r, y * r, z * r * 0.6]
        verts = [c + ax[0], c - ax[0], c + ax[1], c - ax[1], c + ax[2], c - ax[2]]
        faces = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
        self.add(verts, faces, color, bone)

    def studs(self, c, axis, r, n, size, color, bone, start=0.0, arc=360.0):
        """Ring of n studs of radius `size` around centre c (axis = ring normal)."""
        c, axis = Vector(c), Vector(axis).normalized()
        R = frame(axis)
        for i in range(n):
            a = math.radians(start + arc * (i + 0.5) / n)
            radial = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d().normalized()
            self.stud(c + radial * r, size, color, bone, n=radial)

    def prism(self, pts, U, V, N, origin, thick, color, bone):
        """Extrude a 2D outline (list of (u, v) in the U/V plane) by `thick` along N."""
        o, U, V, N = Vector(origin), Vector(U), Vector(V), Vector(N)
        n = len(pts)
        base = [o + U * a + V * b for a, b in pts]
        verts = [p - N * thick / 2 for p in base] + [p + N * thick / 2 for p in base]
        faces = [list(range(n))[::-1], [n + i for i in range(n)]]
        faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        self.add(verts, faces, color, bone)

    def plate(self, C, U, V, N, rx, ry, z0, z1, color, bone, pinch=0.0, n=20, waist=0.3, top=1.0):
        """Flat outline plate between N-offsets z0..z1 in the U/V plane. pinch>0 waists it
        (figure-8 / violin), top<1 flattens the upper half."""
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, y = math.cos(a), math.sin(a)
            x *= 1 - pinch * math.exp(-(y / waist) ** 2)
            pts.append(U * x * rx + V * y * ry * (top if y > 0 else 1))
        C, N = Vector(C), Vector(N)
        verts = [C + p + N * z0 for p in pts] + [C + p + N * z1 for p in pts] + [C + N * z0, C + N * z1]
        faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        faces += [[2 * n, (i + 1) % n, i] for i in range(n)] + [[2 * n + 1, n + i, n + (i + 1) % n] for i in range(n)]
        self.add(verts, faces, color, bone)


# --------------------------------------------------------------------------
# Humanoid skeleton + poses (1.0-scale figure, faces -Y, right side is -X)
# --------------------------------------------------------------------------
BASE_JOINTS = {
    "hips": (0, 0, 0.42), "chest": (0, 0, 0.70), "neck": (0, 0, 0.71),
    "shoulder_R": (-0.155, 0, 0.64), "elbow_R": (-0.20, 0.01, 0.50), "wrist_R": (-0.19, -0.04, 0.37),
    "shoulder_L": (0.155, 0, 0.64), "elbow_L": (0.20, 0.01, 0.50), "wrist_L": (0.19, -0.04, 0.37),
    "hip_R": (-0.075, 0, 0.40), "knee_R": (-0.09, -0.015, 0.22), "ankle_R": (-0.095, 0, 0.055),
    "hip_L": (0.075, 0, 0.40), "knee_L": (0.09, -0.015, 0.22), "ankle_L": (0.095, 0, 0.055),
}
HIP_PIVOT = Vector((0, 0, 0.46))
NECK_PIVOT = Vector((0, 0, 0.72))

LUNGE = {"knee_L": (0.11, -0.09, 0.215), "ankle_L": (0.12, -0.14, 0.055),
         "knee_R": (-0.11, 0.06, 0.21), "ankle_R": (-0.12, 0.13, 0.055)}
SHIELD_UP = {"elbow_L": (0.21, -0.05, 0.53), "wrist_L": (0.13, -0.19, 0.53)}
RIDE_LEGS = {"knee_R": (-0.17, -0.11, 0.30), "ankle_R": (-0.175, -0.03, 0.13),
             "knee_L": (0.17, -0.11, 0.30), "ankle_L": (0.175, -0.03, 0.13)}
# Poses: joint overrides (body space) + meta keys (lean, twist, head, gear directions).
# Faction files may add poses with kit.POSES["name"] = {...}.
POSES = {
    "stand": {},
    "phalanx": {**LUNGE, **SHIELD_UP, "lean": 7, "twist": -16, "head": (0, 0, 12),
                "elbow_R": (-0.25, 0.07, 0.70), "wrist_R": (-0.21, -0.02, 0.80),
                "spear_dir": (0.06, -1, -0.18), "spear_grip": 0.55},
    "spear_ready": {**SHIELD_UP, "lean": 3, "twist": -8, "head": (0, 0, 6),
                    "elbow_R": (-0.22, -0.02, 0.50), "wrist_R": (-0.21, -0.12, 0.44),
                    "spear_dir": (0, -0.12, 1), "spear_grip": 0.4,
                    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.08, 0.055)},
    "command": {"lean": 0, "twist": -6, "head": (-4, 0, -18),
                "elbow_R": (-0.235, -0.03, 0.52), "wrist_R": (-0.22, -0.12, 0.47),
                "elbow_L": (0.225, 0.01, 0.51), "wrist_L": (0.235, -0.05, 0.40),
                "shield_normal": (1, -0.55, 0.05), "shield_offset": (0.05, 0.0, -0.02),
                "spear_dir": (0.0, -0.06, 1), "spear_grip": 0.42,
                "knee_R": (-0.11, -0.01, 0.22), "ankle_R": (-0.125, 0.0, 0.055),
                "knee_L": (0.11, -0.01, 0.22), "ankle_L": (0.125, 0.0, 0.055)},
    "heroic": {**SHIELD_UP, "lean": 9, "twist": -22, "head": (-4, 0, 18),
               "elbow_R": (-0.27, 0.09, 0.74), "wrist_R": (-0.23, 0.02, 0.87),
               "spear_dir": (0.08, -1, -0.32), "spear_grip": 0.6,
               "knee_L": (0.13, -0.12, 0.21), "ankle_L": (0.15, -0.18, 0.055),
               "knee_R": (-0.13, 0.08, 0.20), "ankle_R": (-0.15, 0.16, 0.055)},
    "sword_strike": {**LUNGE, **SHIELD_UP, "lean": 8, "twist": -14, "head": (0, 0, 10),
                     "elbow_R": (-0.27, 0.07, 0.72), "wrist_R": (-0.22, 0.03, 0.86),
                     "sword_dir": (0.12, 0.45, 1)},
    "sword_ready": {**SHIELD_UP, "lean": 4, "twist": -10, "head": (0, 0, 8),
                    "elbow_R": (-0.23, 0.0, 0.50), "wrist_R": (-0.17, -0.14, 0.48),
                    "sword_dir": (0.05, -0.7, 0.75),
                    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.08, 0.055)},
    "club_raise": {"lean": 6, "twist": 8, "head": (0, 0, -6),
                   "elbow_R": (-0.26, 0.05, 0.70), "wrist_R": (-0.21, 0.0, 0.84),
                   "elbow_L": (0.21, -0.07, 0.54), "wrist_L": (0.14, -0.20, 0.60),
                   **LUNGE},
    "brawler": {"lean": 10, "twist": -16, "head": (4, 0, 12),
                "elbow_R": (-0.21, -0.05, 0.52), "wrist_R": (-0.11, -0.17, 0.63),
                "elbow_L": (0.21, -0.08, 0.55), "wrist_L": (0.12, -0.23, 0.68),
                "knee_R": (-0.12, 0.03, 0.21), "ankle_R": (-0.14, 0.08, 0.055),
                "knee_L": (0.11, -0.07, 0.215), "ankle_L": (0.12, -0.10, 0.055)},
    "throw": {"lean": -5, "twist": -24, "head": (0, 0, 22),
              "elbow_R": (-0.25, 0.09, 0.68), "wrist_R": (-0.23, 0.08, 0.83),
              "elbow_L": (0.21, -0.10, 0.58), "wrist_L": (0.16, -0.25, 0.62),
              "jav_dir": (0.02, -0.85, 0.42),
              "knee_R": (-0.11, 0.05, 0.21), "ankle_R": (-0.13, 0.10, 0.055),
              "knee_L": (0.11, -0.08, 0.215), "ankle_L": (0.12, -0.12, 0.055)},
    "sling": {"lean": -2, "twist": -20, "head": (0, 0, 18),
              "elbow_R": (-0.26, 0.06, 0.72), "wrist_R": (-0.20, 0.02, 0.88),
              "elbow_L": (0.21, -0.10, 0.56), "wrist_L": (0.15, -0.24, 0.60), **LUNGE},
    "bow": {"twist": -32, "head": (0, 0, 28),  # torso turned so the arrow points dead ahead
            "elbow_L": (0.13, -0.17, 0.63), "wrist_L": (0.07, -0.31, 0.63),
            "elbow_R": (-0.21, 0.04, 0.62), "wrist_R": (-0.05, -0.12, 0.64),
            "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    "drum": {"lean": 4, "head": (8, 0, -6),
             "elbow_R": (-0.20, -0.04, 0.53), "wrist_R": (-0.09, -0.17, 0.60),
             "elbow_L": (0.20, -0.05, 0.49), "wrist_L": (0.09, -0.19, 0.51)},
    "horn": {"lean": -6, "head": (-14, 0, 0),
             "elbow_R": (-0.19, -0.10, 0.62), "wrist_R": (-0.07, -0.16, 0.76),
             "elbow_L": (0.20, -0.02, 0.50), "wrist_L": (0.21, -0.06, 0.38)},
    "banner": {"lean": -3, "head": (-6, 0, 0),
               "elbow_R": (-0.22, -0.04, 0.58), "wrist_R": (-0.19, -0.10, 0.66),
               "elbow_L": (0.20, -0.04, 0.50), "wrist_L": (0.12, -0.12, 0.52)},
    "cast": {"lean": -4, "head": (-8, 0, 0),
             "elbow_R": (-0.22, -0.06, 0.54), "wrist_R": (-0.19, -0.12, 0.62),
             "elbow_L": (0.23, -0.08, 0.62), "wrist_L": (0.20, -0.22, 0.70)},
    "point": {"lean": 2, "twist": 10, "head": (0, 0, -10),   # commander pointing the way
              "elbow_R": (-0.21, -0.02, 0.50), "wrist_R": (-0.19, -0.08, 0.40),
              "elbow_L": (0.21, -0.14, 0.64), "wrist_L": (0.20, -0.30, 0.72),
              "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    "drive": {"lean": 10, "head": (-6, 0, 0),
              "elbow_R": (-0.19, -0.10, 0.52), "wrist_R": (-0.08, -0.24, 0.56),
              "elbow_L": (0.19, -0.10, 0.52), "wrist_L": (0.08, -0.24, 0.56)},
    "ride": {**RIDE_LEGS},
    "ride_spear": {**RIDE_LEGS, "lean": 6, "twist": -10, "elbow_R": (-0.25, 0.07, 0.70),
                   "wrist_R": (-0.21, -0.02, 0.80), "spear_dir": (0.04, -1, -0.12), "spear_grip": 0.45,
                   **SHIELD_UP},
    "ride_lance": {**RIDE_LEGS, "lean": 8, "elbow_R": (-0.22, 0.04, 0.52), "wrist_R": (-0.17, -0.10, 0.56),
                   "spear_dir": (0.08, -1, 0.05), "spear_grip": 0.35, "spear_len": 1.6, **SHIELD_UP},
    "ride_sword": {**RIDE_LEGS, "lean": 6, "twist": -10, "elbow_R": (-0.27, 0.07, 0.72),
                   "wrist_R": (-0.22, 0.03, 0.86), "sword_dir": (0.12, 0.45, 1), **SHIELD_UP},
    "ride_bow": {**RIDE_LEGS, "twist": -30, "head": (0, 0, 26),
                 "elbow_L": (0.13, -0.17, 0.63), "wrist_L": (0.07, -0.31, 0.63),
                 "elbow_R": (-0.21, 0.04, 0.62), "wrist_R": (-0.05, -0.12, 0.64)},
    "ride_javelin": {**RIDE_LEGS, "lean": -3, "twist": -20, "head": (0, 0, 18),
                     "elbow_R": (-0.25, 0.09, 0.68), "wrist_R": (-0.23, 0.08, 0.83),
                     "elbow_L": (0.21, -0.10, 0.56), "wrist_L": (0.16, -0.22, 0.58),
                     "jav_dir": (0.02, -0.85, 0.42)},
}

BONES = [  # name, head joint, tail joint/offset, parent ("^" = the sub-rig's parent)
    ("root", (0, 0, 0), (0, 0, 0.1), "^"),
    ("hips", "hips", (0, 0, 0.49), "root"),
    ("spine", (0, 0, 0.49), "chest", "hips"),
    ("head", "neck", (0, 0, 0.96), "spine"),
    ("upperarm.R", "shoulder_R", "elbow_R", "spine"), ("forearm.R", "elbow_R", "wrist_R", "upperarm.R"),
    ("hand.R", "wrist_R", None, "forearm.R"),
    ("upperarm.L", "shoulder_L", "elbow_L", "spine"), ("forearm.L", "elbow_L", "wrist_L", "upperarm.L"),
    ("hand.L", "wrist_L", None, "forearm.L"),
    ("thigh.R", "hip_R", "knee_R", "hips"), ("shin.R", "knee_R", "ankle_R", "thigh.R"),
    ("thigh.L", "hip_L", "knee_L", "hips"), ("shin.L", "knee_L", "ankle_L", "thigh.L"),
]

DEFAULT_STYLE = {"skin": "skin", "torso": "linen", "kilt": "linen", "torso_detail": "tunic"}
GEAR = {}      # name -> fn(k, J, u)
HELMETS = {}   # name -> fn(k, u)   (head space)
GEAR_HANDS = {}  # name -> "" (worn), "R", "L" or "LR": which hands the item occupies
EMBLEMS = {}   # name -> fn(k, F, U, V, N, u, color, bone)  shield-face emblems
ATTACKS = {}   # name -> fn(c) -> attack keys  (see "Animation" below)
# Style keys where None means "off" rather than "use the default". For every other key
# a unit setting None gets the default (e.g. "sleeve": None -> bare arms).
NONE_MEANS_OFF = {"buckle", "emblem", "boss_banner", "boss_emblem", "spare_javelins", "sauroter"}


def gear(name, hands=None):
    """Register gear. hands: "" worn, "R"/"L"/"LR" held. None = guess ("shield" -> L, else R)."""
    def deco(fn):
        GEAR[name] = fn
        if hands is not None:
            GEAR_HANDS[name] = hands
        return fn
    return deco


def gear_hands(name):
    if name in GEAR_HANDS:
        return GEAR_HANDS[name]
    return "L" if "shield" in name else "R"


def emblem(name):
    def deco(fn):
        EMBLEMS[name] = fn
        return fn
    return deco


def attack(name):
    """Register an attack style: fn(c) -> keys [(t, Pose[, easing]), ...], normally
    body_keys(c, cock, strike, follow) or std_keys(...); see the Animation section.
    c is the biped part dict (prefix, mode, arms, grip, weapon_dir, proj_dir, busy_R/L...)."""
    def deco(fn):
        ATTACKS[name] = fn
        return fn
    return deco


def helmet(name):
    def deco(fn):
        HELMETS[name] = fn
        return fn
    return deco


# attack style picked from the first matching gear item unless u["attack"] is set
ATTACK_FROM_GEAR = [("spear", "thrust"), ("lance", "thrust"), ("pike", "thrust"), ("sword", "swing"),
                    ("club", "swing"), ("axe", "swing"), ("mace", "swing"), ("javelin", "throw"),
                    ("sling", "sling"), ("bow", "shoot"), ("crossbow", "shoot"), ("drum", "drum"),
                    ("horn", "horn"), ("banner", "wave"), ("staff", "cast"), ("wraps", "punch")]


def attack_style(u):
    if u.get("attack"):
        return u["attack"]
    if u.get("pose") == "drive":
        return "drive"
    for g in u.get("gear", []):
        for key, style in ATTACK_FROM_GEAR:
            if key in g:
                return style
    return "punch"


THIGH_LEN = (Vector(BASE_JOINTS["knee_R"]) - Vector(BASE_JOINTS["hip_R"])).length
SHIN_LEN = (Vector(BASE_JOINTS["ankle_R"]) - Vector(BASE_JOINTS["knee_R"])).length


def leg_ik(hip, ankle, l1=THIGH_LEN, l2=SHIN_LEN, bend=(0, -1, 0)):
    """Knee position for a two-bone leg, bending toward `bend` (forward by default)."""
    hip, ankle = Vector(hip), Vector(ankle)
    v = ankle - hip
    d = v.length
    if d >= l1 + l2 - 1e-4:
        return hip + v * (l1 / (l1 + l2))
    dr = v.normalized()
    b = Vector(bend)
    perp = b - dr * dr.dot(b)
    if perp.length < 1e-4:
        perp = Vector((0, -1, 0))
    perp.normalize()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    return hip + dr * a + perp * h


def clean_style(u):
    """Drop None-valued keys (= use the default) except those where None means 'off'."""
    return {n: v for n, v in u.items() if v is not None or n in NONE_MEANS_OFF}


def humanoid(u, k=None, M0=None, prefix="", parent=None, mounted=False):
    """Build a figure into kit k (new kit if None). Returns the kit.

    Lower-body options: u["crouch"] = hip drop (0.04 light crouch .. 0.14 deep squat); knees
    are solved by IK onto the pose's ankles. u["kneel"] = "R"/"L" puts that knee on the
    ground (default drop 0.17). u["foot_pitch_R"/"_L"] tilts a foot (deg about X)."""
    P = POSES[u.get("pose") or "stand"]
    J = {n: Vector(v) for n, v in BASE_JOINTS.items()}
    J.update({n: Vector(v) for n, v in P.items() if n in BASE_JOINTS})
    for n, v in (u.get("joints") or {}).items():
        J[n] = Vector(v)
    u = clean_style({**DEFAULT_STYLE, **{n: v for n, v in P.items() if n not in BASE_JOINTS}, **u})
    if k is None:
        k = Kit(u.get("scale", 1.45 if u.get("boss") else 1.0))
    old_prefix = k.prefix
    k.prefix = prefix
    M0 = M0 if M0 is not None else I4
    # ---- crouch / kneel: drop the hips, re-solve the knees -------------------
    kneel = u.get("kneel")
    drop = u.get("crouch", 0.17 if kneel else 0.0)
    explicit = set((u.get("joints") or {}).keys())
    if drop:
        for s in "RL":
            J["hip_" + s] = J["hip_" + s] - Vector((0, 0, drop))
            if kneel == s:
                hip = J["hip_" + s]
                if "knee_" + s not in explicit:
                    J["knee_" + s] = Vector((hip.x * 1.15, hip.y + 0.03, 0.05))
                if "ankle_" + s not in explicit:
                    J["ankle_" + s] = J["knee_" + s] + Vector((0, 0.165, 0.005))
                u.setdefault("foot_pitch_" + s, 175)
            elif "knee_" + s not in explicit:
                J["knee_" + s] = leg_ik(J["hip_" + s], J["ankle_" + s],
                                        bend=(0.25 if s == "L" else -0.25, -1, 0))
    Md = M0 @ T((0, 0, -drop)) if drop else M0
    Ms = Md @ T(HIP_PIVOT) @ euler((u.get("lean", 0), 0, u.get("twist", 0))) @ T(-HIP_PIVOT)
    Mh = Ms @ T(NECK_PIVOT) @ euler(u.get("head", (0, 0, 0))) @ T(-NECK_PIVOT)
    k.set_xf(["root", "thigh.R", "shin.R", "thigh.L", "shin.L"], M0)
    k.set_xf(["hips"], Md)
    k.set_xf(["spine", "upperarm.R", "forearm.R", "hand.R", "upperarm.L", "forearm.L", "hand.L", "proj"], Ms)
    k.set_xf(["head"], Mh)
    u["_extra_bones"] = []

    build_legs(k, J, u)
    build_torso(k, J, u)
    build_arms(k, J, u)
    build_head(k, u)
    h = u.get("helmet")
    if h and h != "band":
        HELMETS[h](k, u)
    build_crest(k, u)
    for g in u.get("gear", []):
        GEAR[g](k, J, u)
    if u.get("boss"):
        boss_extras(k, u)

    for name, hj, tj, par in BONES:
        hv = J[hj] if isinstance(hj, str) else Vector(hj)
        if tj is None:
            tv = hv + (hv - J["elbow_" + name[-1]]).normalized() * 0.07
        else:
            tv = J[tj] if isinstance(tj, str) else Vector(tj)
        k.bone(name, hv, tv, ("@" + parent if parent else None) if par == "^" else par)
    for name, hv, tv, par in u["_extra_bones"]:
        k.bone(name, hv, tv, par)
    gear_list = u.get("gear", [])
    hands = "".join(gear_hands(g) for g in gear_list)
    st = attack_style(u)
    R3 = Ms.to_3x3()
    wd = None
    for key in ("spear_dir", "ge_dir", "jav_dir"):
        if u.get(key) is not None:
            wd = Vector(u[key])
            break
    if wd is None and any(s in g for g in gear_list for s in ("spear", "lance", "pike", "ji")):
        wd = Vector((0, -0.12, 1))
    proj = u.get("_proj")
    # rest arm joints (unit space, before scale) for the attack IK, and the rest direction
    # of what each hand holds (the weapon's line, else roughly along the forearm)
    arms = {sd: tuple(tuple(Ms @ J[n + "_" + sd]) for n in ("shoulder", "elbow", "wrist")) for sd in "RL"}
    gd = wd
    if gd is None:
        for key in ("sword_dir", "club_dir", "maul_dir", "sceptre_dir", "axe_dir", "mace_dir"):
            if u.get(key) is not None:
                gd = Vector(u[key])
                break
    if gd is None:
        gd = (J["wrist_R"] - J["elbow_R"]).normalized() + Vector((0, -0.4, 0.6))
    grip = {"R": tuple((R3 @ Vector(gd)).normalized()),
            "L": tuple((R3 @ (J["wrist_L"] - J["elbow_L"])).normalized())}
    mode = "ride" if mounted else ("aboard" if u.get("_aboard") else "foot")
    k.parts.append({"kind": "biped", "prefix": prefix, "attack": st, "mode": mode, "arms": arms, "grip": grip,
                    "leg_len": THIGH_LEN + SHIN_LEN + 0.055,
                    "mounted": mounted or bool(u.get("_aboard")),
                    "busy_R": "R" in hands or u.get("busy_R", False),
                    "busy_L": "L" in hands or u.get("busy_L", False) or st in ("shoot", "drum"),
                    "phase": u.get("anim_phase", 0.0),
                    "weapon_dir": tuple((R3 @ wd).normalized()) if wd is not None else None,
                    "proj_dir": tuple((R3 @ Vector(proj)).normalized()) if proj is not None else None,
                    "robe": bool(u.get("walk_style") == "robe" or (u.get("long_robe") and u.get("walk_style") != "normal")),
                    "kneel": bool(kneel), "crouch": drop})
    k.prefix = old_prefix
    return k


def build_legs(k, J, u):
    skin = u["skin"]
    for s in "RL":
        hip, knee, ank = J["hip_" + s], J["knee_" + s], J["ankle_" + s]
        k.cyl(hip, knee, 0.05, 0.042, 8, u.get("thigh", skin), "thigh." + s)
        k.cyl(knee, ank, 0.042, 0.032, 8, u.get("shin", skin), "shin." + s)
        k.ico(knee, 0.044, u.get("thigh", skin), "shin." + s)
        if u.get("greaves"):
            g = u["greaves"]
            d = (ank - knee).normalized()
            k.cyl(knee + d * 0.02, ank - d * 0.025, 0.05, 0.04, 8, g, "shin." + s)
            k.ico(knee + Vector((0, -0.02, 0.005)), (0.042, 0.035, 0.045), g, "shin." + s)
        # feet are modelled relative to the ankle (rest ankle height 0.055) so crouching,
        # kneeling and riding keep them attached; foot_pitch_<s> tilts the foot about X.
        Fm = T(ank) @ euler((u.get("foot_pitch_" + s, 0), 0, 0)) @ T(-ank) @ T((0, 0, ank.z - 0.055))

        def fbox(c, size, col, taper=(1, 1)):
            k.box(None, size, col, "shin." + s, taper=taper, mat=Fm @ T(c))

        if u.get("boots"):  # tall boots replace sandals
            b = u["boots"]
            d = (ank - knee).normalized()
            k.cyl(knee + d * 0.35 * (ank - knee).length, ank + Vector((0, 0, -0.01)), 0.045, 0.04, 8, b, "shin." + s)
            fbox((ank.x, ank.y - 0.03, 0.035), (0.08, 0.14, 0.07), b, taper=(0.9, 0.8))
            fbox((ank.x, ank.y - 0.03, 0.008), (0.084, 0.144, 0.016), shade(b))
            continue
        f = u.get("feet", "leather")
        fs = u.get("foot_skin", skin)
        fbox((ank.x, ank.y - 0.03, 0.01), (0.08, 0.135, 0.02), shade(f))
        fbox((ank.x, ank.y - 0.025, 0.04), (0.068, 0.12, 0.045), fs, taper=(0.85, 0.75))
        fbox((ank.x, ank.y - 0.08, 0.03), (0.07, 0.03, 0.03), fs, taper=(0.9, 0.7))
        if f != fs:
            if not u.get("greaves"):
                for z in (0.06, 0.085):
                    k.cyl(Fm @ Vector((ank.x, ank.y, z)), Fm @ Vector((ank.x, ank.y, z + 0.012)), 0.036, 0.036, 8,
                          f, "shin." + s)
            fbox((ank.x, ank.y - 0.055, 0.058), (0.072, 0.014, 0.012), f)
        if u.get("leg_wraps"):
            d = (ank - knee).normalized()
            L = (ank - knee).length
            for t in (0.25, 0.5, 0.75):
                p = knee + d * L * t
                k.cyl(p - d * 0.012, p + d * 0.012, 0.042 - t * 0.008, 0.041 - t * 0.008, 8, u["leg_wraps"], "shin." + s)


def build_torso(k, J, u):
    skin, torso, kilt = u["skin"], u["torso"], u["kilt"]
    hb = u.get("skirt_bottom", 0.29)
    if u.get("trousers"):  # trousers: thighs coloured, short seat block instead of skirt
        k.box((0, 0, 0.42), (0.22, 0.15, 0.10), kilt, "hips")
    else:
        k.cyl((0, 0, 0.47), (0, 0, hb), 0.112, 0.152, 10, kilt, "hips", twist=0.31)
        k.cyl((0, 0, hb + 0.015), (0, 0, hb - 0.004), 0.153, 0.156, 10, u.get("hem", shade(kilt)), "hips", twist=0.31)
    if u.get("pteruges"):
        k.ring((0, 0, 0.315), (0, 0, 1), 0.158, 14, (0.036, 0.014, 0.12), u["pteruges"], "hips",
               color2=shade(u["pteruges"]))
    if u.get("long_robe"):  # robe to the ankles over the legs
        k.cyl((0, 0, 0.47), (0, 0, 0.07), 0.115, 0.17, 10, u["long_robe"], "hips", twist=0.31)
        k.cyl((0, 0, 0.09), (0, 0, 0.06), 0.172, 0.175, 10, u.get("hem", shade(u["long_robe"])), "hips", twist=0.31)
    k.box((0, 0, 0.575), (0.21, 0.15, 0.25), torso, "spine", taper=(1.35, 1.1))
    detail = u.get("torso_detail", "muscle")
    if detail == "muscle":
        hi = u.get("torso_hi", torso)
        for sx in (-1, 1):
            k.chamfer((sx * 0.052, -0.079, 0.615), (0.098, 0.03, 0.072), hi, "spine", bevel=0.3)
            for z in (0.505, 0.545):
                k.chamfer((sx * 0.026, -0.078, z), (0.043, 0.02, 0.033), torso, "spine", bevel=0.3)
        k.box((0, -0.079, 0.525), (0.012, 0.014, 0.1),
              shade(torso) if torso != skin else u.get("skin_shade", "skin_dark"), "spine")
    elif detail == "tunic":
        k.box((0, -0.06, 0.69), (0.12, 0.05, 0.02), shade(torso), "spine")
        k.box((0.035, -0.078, 0.58), (0.012, 0.012, 0.18), shade(torso), "spine", rot=(0, 12, 0))
    elif detail == "scale":  # scale / lamellar armour: staggered rows of plates
        c1, c2 = torso, u.get("torso_hi", shade(torso))
        for row, z in enumerate((0.49, 0.535, 0.58, 0.625)):
            w = 0.21 + (z - 0.45) / 0.25 * 0.07
            n = 5
            for i in range(n):
                x = -w / 2 + w * (i + 0.5 + (0.5 if row % 2 else 0)) / n
                if abs(x) > w / 2:
                    continue
                k.box((x, -0.079 - 0.002 * row, z), (w / n * 0.92, 0.012, 0.05), c1 if (i + row) % 2 else c2,
                      "spine", taper=(1, 1))
    elif detail == "fur":  # ragged pelt over one shoulder
        f = u.get("pelt", "fur")
        k.box((0.02, -0.004, 0.56), (0.24, 0.17, 0.2), f, "spine", taper=(1.2, 1.05), rot=(0, -14, 0))
        for i, x in enumerate((-0.09, -0.04, 0.01, 0.06, 0.1)):
            k.box((x, -0.083, 0.45 - (i % 2) * 0.012), (0.045, 0.01, 0.05), shade(f), "spine", taper=(0.3, 1),
                  rot=(180, 0, 0))
    k.box((0, 0, 0.465), (0.226, 0.162, 0.04), u.get("belt", "leather_dark"), "spine")
    if u.get("buckle", "bronze_light"):
        k.box((0, -0.082, 0.465), (0.04, 0.008, 0.03), u.get("buckle", "bronze_light"), "spine")
    if u.get("sash"):
        k.box((0.03, -0.082, 0.42), (0.05, 0.01, 0.12), u["sash"], "spine")
    if u.get("torso_trim"):
        k.box((0, -0.004, 0.687), (0.275, 0.16, 0.026), u["torso_trim"], "spine")
        if detail in ("muscle", "scale") and torso != skin:
            for sx in (-1, 1):
                k.box((sx * 0.1, 0.0, 0.705), (0.07, 0.17, 0.02), u["torso_trim"], "spine")
    if u.get("strap"):
        k.box((0, -0.08, 0.575), (0.045, 0.014, 0.31), u["strap"], "spine", rot=(0, 38, 0))
    if u.get("collar"):  # broad collar / pectoral (Egypt, Kush, Persia)
        k.cyl((0, -0.005, 0.66), (0, -0.005, 0.70), 0.12, 0.085, 10, u["collar"], "spine")
        k.ring((0, -0.005, 0.665), (0, 0, 1), 0.118, 10, (0.034, 0.02, 0.02), shade(u["collar"]), "spine",
               start=200, arc=140)
    k.cyl((0, 0, 0.67), (0, 0, 0.75), 0.05, 0.048, 8, skin, "head")
    cape = u.get("cape")
    if cape:
        for i, x in enumerate((-0.1, -0.034, 0.034, 0.1)):
            k.box((x * 1.15, 0.108 + (0.014 if i % 2 else 0), 0.43), (0.074, 0.022, 0.5),
                  cape if i % 2 == 0 else shade(cape), "spine", taper=(0.8, 1), rot=(-7, -x * 90, 0))
        k.chamfer((0, 0.03, 0.692), (0.31, 0.17, 0.04), cape, "spine", bevel=0.3)
        for sx in (-1, 1):
            k.ico((sx * 0.12, -0.07, 0.69), 0.022, u.get("clasp", "gold"), "spine")


def build_arms(k, J, u):
    skin = u["skin"]
    for s in "RL":
        sh, el, wr = J["shoulder_" + s], J["elbow_" + s], J["wrist_" + s]
        k.cyl(sh, el, 0.044, 0.038, 8, u.get("sleeve", skin), "upperarm." + s)
        k.cyl(el, wr, 0.038, 0.03, 8, u.get("forearm", skin), "forearm." + s)
        k.ico(el, 0.038, u.get("forearm", skin), "forearm." + s)
        d = (wr - el).normalized()
        if u.get("bracers"):
            k.cyl(wr - d * 0.08, wr - d * 0.015, 0.036, 0.034, 8, u["bracers"], "forearm." + s)
        if u.get("armbands"):
            m = (sh + el) / 2
            k.cyl(m - (el - sh).normalized() * 0.01, m + (el - sh).normalized() * 0.012, 0.046, 0.045, 8,
                  u["armbands"], "upperarm." + s)
        R = frame(d)
        side = -1 if s == "R" else 1
        k.chamfer(None, (0.06, 0.065, 0.07), u.get("hands", skin), "hand." + s, bevel=0.25, mat=T(wr + d * 0.02) @ R)
        k.box(None, (0.022, 0.03, 0.04), u.get("hands", skin), "hand." + s,
              mat=T(wr + d * 0.02 + (R @ Vector((side * 0.025, -0.02, 0, 0))).to_3d()) @ R)
        if u.get("pauldrons"):
            k.chamfer(sh + Vector((side * 0.012, 0, 0.012)), (0.085, 0.1, 0.05), u["pauldrons"], "spine",
                      bevel=0.35, rot=(0, side * 22, 0))
            k.box(sh + Vector((side * 0.035, 0, -0.022)), (0.03, 0.09, 0.03), shade(u["pauldrons"]), "spine",
                  rot=(0, side * 22, 0))
        else:
            k.ico(sh, 0.05 if u.get("sleeve") else 0.047, u.get("sleeve", skin), "upperarm." + s)


def build_head(k, u):
    skin = u["skin"]
    sk2 = u.get("skin_shade", shade(skin))
    closed = u.get("helmet") in u.get("closed_helmets", ("corinthian",))
    k.chamfer((0, 0, 0.84), (0.215, 0.205, 0.215), skin, "head", bevel=0.2)
    k.chamfer((0, -0.018, 0.762), (0.17, 0.16, 0.07), skin, "head", bevel=0.3)
    if u.get("brow_ridge"):  # heavy Neanderthal brow
        k.box((0, -0.105, 0.872), (0.2, 0.03, 0.03), sk2, "head")
    if not closed:
        for sx in (-1, 1):
            k.chamfer((sx * 0.11, 0.01, 0.83), (0.03, 0.055, 0.065), skin, "head", bevel=0.3)
            k.box((sx * 0.047, -0.103, 0.842), (0.042, 0.01, 0.034), "eye_white", "head")
            k.box((sx * 0.041, -0.108, 0.842), (0.02, 0.01, 0.034), "eye", "head")
            k.box((sx * 0.048, -0.108, 0.876), (0.058, 0.018, 0.018), u.get("hair") or sk2, "head",
                  rot=(0, sx * -12, 0))
            if u.get("warpaint"):
                k.box((sx * 0.05, -0.104, 0.815), (0.05, 0.008, 0.012), u["warpaint"], "head", rot=(0, sx * 10, 0))
        k.box((0, -0.112, 0.812), (0.036, 0.03, 0.055), sk2, "head", taper=(0.55, 0.4))
        if not u.get("beard"):
            k.box((0, -0.1, 0.772), (0.055, 0.01, 0.012), "red_dark", "head")
    beard = u.get("beard")
    if beard:
        style = u.get("beard_style", "full")
        if style == "square":  # long squared, ringleted (Assyria, Babylon, Persia)
            k.box((0, -0.07, 0.72), (0.19, 0.08, 0.16), beard, "head", taper=(1.05, 1))
            for z in (0.67, 0.71, 0.75):
                k.box((0, -0.112, z), (0.19, 0.008, 0.01), shade(beard) if beard != "hair_black" else "hair_brown",
                      "head")
        else:
            k.chamfer((0, -0.06, 0.758), (0.2, 0.1, 0.075), beard, "head", bevel=0.3)
            k.box((0, -0.085, 0.705), (0.12, 0.07, 0.07), beard, "head", taper=(1.35, 1.1))
            k.box((0, -0.095, 0.69), (0.05, 0.04, 0.04), beard, "head")
        if not closed:
            k.box((0, -0.11, 0.788), (0.11, 0.025, 0.022), beard, "head")
            for sx in (-1, 1):
                k.box((sx * 0.06, -0.106, 0.775), (0.03, 0.024, 0.04), beard, "head", rot=(0, sx * 25, 0))
    hair = u.get("hair")
    h = u.get("helmet")
    if hair and (h in (None, "band") or u.get("hair_under")):
        k.chamfer((0, 0.012, 0.945), (0.235, 0.228, 0.07), hair, "head", bevel=0.3)
        k.box((0, 0.065, 0.87), (0.235, 0.11, 0.17), hair, "head")
        if u.get("hair_style") != "bald_front":
            for i, x in enumerate((-0.075, -0.025, 0.025, 0.075)):
                k.box((x, -0.098, 0.915 - (i % 2) * 0.01), (0.052, 0.035, 0.05), hair, "head",
                      taper=(0.6, 1), rot=(180, 0, 0))
        for sx in (-1, 1):
            k.box((sx * 0.112, -0.03, 0.875), (0.03, 0.05, 0.08), hair, "head")
        if u.get("hair_style") == "topknot":
            k.ico((0, 0.03, 1.0), (0.05, 0.05, 0.045), hair, "head")
        if u.get("hair_style") == "wild":
            for i in range(6):
                a = i * 60
                k.box((0.09 * math.cos(math.radians(a)), 0.06 + 0.07 * math.sin(math.radians(a)), 0.96),
                      (0.06, 0.06, 0.07), hair, "head", rot=(20, 0, a))
    if hair and u.get("long_hair"):
        for i, x in enumerate((-0.08, -0.04, 0.0, 0.04, 0.08)):
            k.box((x, 0.108, 0.745 - (i % 2) * 0.015), (0.038, 0.035, 0.16), hair, "head",
                  taper=(0.7, 0.8), rot=(188, 0, 0))
    if h == "band":
        k.box((0, 0, 0.92), (0.24, 0.23, 0.03), u.get("band", "red"), "head")
        if u.get("feathers"):
            for i, c in enumerate(u["feathers"]):
                k.box((0.03 * (i - 1), 0.1, 1.0), (0.025, 0.008, 0.16), c, "head", taper=(0.4, 1), rot=(-15, (i - 1) * 15, 0))


def crest_fan(k, top, r, c1, c2, transverse=False):
    n, thick = 9, 0.05
    axis = Vector((0, 1, 0)) if transverse else Vector((1, 0, 0))
    k.cyl(top - axis * thick * 0.42, top + axis * thick * 0.42, r * 0.82, r * 0.82, 14, c2, "head")
    for i in range(n):
        a = math.radians(6 + i * (168 / (n - 1)))
        dv = Vector((-math.cos(a), 0, math.sin(a))) if transverse else Vector((0, -math.cos(a), math.sin(a)))
        L = r * (1.0 if i % 2 == 0 else 0.9)
        k.box(None, (thick, r * 0.42, L), c1, "head", taper=(0.85, 0.7),
              mat=basis_mat(axis, dv.cross(axis).normalized(), dv, top + dv * L * 0.5))
    if not transverse:
        k.box(top + Vector((0, r * 0.98, -0.07)), (thick * 0.8, 0.045, 0.17), c1, "head", taper=(1, 1.4), rot=(-22, 0, 0))


def build_crest(k, u):
    crest = u.get("crest")
    top = u.get("_crest_top")
    if crest and top is not None:
        r = u.get("crest_size", 0.13)
        tr = u.get("helmet_trim", "bronze_dark")
        tv = bool(u.get("crest_transverse"))
        # crest holder: stalk + saddle with pins
        k.cyl(top + Vector((0, 0, -0.03)), top + Vector((0, 0, 0.0)), 0.018, 0.016, 6, tr, "head")
        k.box(top + Vector((0, 0, -0.002)), (0.05 if not tv else 0.16, 0.16 if not tv else 0.05, 0.022), tr, "head")
        for sgn in (-1, 1):
            k.stud(top + (Vector((sgn * 0.075, 0, 0.0)) if tv else Vector((0, sgn * 0.075, 0.0))), 0.011, tr, "head")
        crest_fan(k, top + Vector((0, 0, 0.01)), r, crest, u.get("crest2", shade(crest)), tv)


# ---- helmet detail helpers (head space) --------------------------------------
def helm_band(k, z, r, color, h=0.018, sides=12, rivets=0, rivet_color=None, arc=360.0, start=0.0):
    """Horizontal band (rim / engraved band) around the head, optional rivet row."""
    k.cyl((0, 0, z - h / 2), (0, 0, z + h / 2), r, r, sides, color, "head")
    if rivets:
        k.studs((0, 0, z), (0, 0, 1), r + 0.002, rivets, 0.009, rivet_color or shade(color), "head",
                start=start, arc=arc)


def cheek_guards(k, color, trim, x=0.118, y=-0.04, z=0.79, w=0.026, d=0.095, h=0.14, rivet=True, flare=6):
    for sx in (-1, 1):
        k.box((sx * x, y, z), (w, d, h), color, "head", taper=(1, 0.72), rot=(0, sx * -flare, 0))
        k.box((sx * (x + 0.012), y - d * 0.32, z - 0.005), (0.006, 0.012, h * 0.85), trim, "head",
              rot=(0, sx * -flare, 0))
        if rivet:
            k.stud((sx * (x + 0.014), y + 0.01, z + h * 0.3), 0.01, trim, "head", n=(sx, 0, 0))


def nose_guard(k, color, z=0.835, y=-0.128, h=0.09):
    k.box((0, y, z), (0.022, 0.016, h), color, "head", taper=(0.75, 1))
    k.stud((0, y - 0.009, z + h * 0.42), 0.009, color, "head", n=(0, -1, 0))


def plume_socket(k, top, color):
    k.cyl(top + Vector((0, 0, -0.02)), top + Vector((0, 0, 0.03)), 0.022, 0.016, 6, color, "head")
    k.cyl(top + Vector((0, 0, 0.03)), top + Vector((0, 0, 0.04)), 0.024, 0.024, 6, shade(color), "head")


# ---- helmets (head space; set u["_crest_top"] to allow a crest) -------------
# Common helmet options: helmet_color, helmet_trim, helmet_rivets (default True),
# cheek_guards (True/False where it applies), nose_guard, plume (colour: adds a plume
# in the socket of helmets without a crest), jewel.
@helmet("corinthian")
def h_corinthian(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.005, 0.94), (0.255, 0.25, 0.15), M, "head", bevel=0.3)
    k.box((0, -0.12, 0.862), (0.252, 0.03, 0.026), trim, "head")
    k.box((0, -0.106, 0.842), (0.2, 0.012, 0.03), "black", "head")
    for sx in (-1, 1):
        k.box((sx * 0.072, -0.112, 0.76), (0.075, 0.032, 0.13), M, "head", taper=(1.15, 1), rot=(0, 0, sx * 14))
        k.box((sx * 0.105, -0.126, 0.705), (0.03, 0.006, 0.02), trim, "head", rot=(0, 0, sx * 14))
        k.box((sx * 0.124, 0.005, 0.80), (0.03, 0.222, 0.15), M, "head")
        k.box((sx * 0.13, -0.02, 0.82), (0.008, 0.05, 0.07), trim, "head")
        # embossed eyebrows + cheek-guard edge
        k.box((sx * 0.058, -0.139, 0.872), (0.09, 0.014, 0.016), trim, "head", rot=(0, sx * -12, 0))  # brows
        k.stud((sx * 0.085, -0.13, 0.735), 0.009, trim, "head", n=(0, -1, 0))  # cheek-guard rivets
        k.stud((sx * 0.1, -0.128, 0.79), 0.009, trim, "head", n=(0, -1, 0))
    k.box((0, -0.127, 0.81), (0.03, 0.025, 0.085), M, "head", taper=(1.35, 1))
    k.box((0, -0.141, 0.815), (0.01, 0.008, 0.07), trim, "head")  # nose ridge
    k.box((0, 0.118, 0.84), (0.252, 0.03, 0.12), M, "head")
    k.box((0, 0.132, 0.757), (0.24, 0.03, 0.08), M, "head", rot=(25, 0, 0))
    k.box((0, 0.0, 0.868), (0.262, 0.256, 0.014), trim, "head")
    if u.get("helmet_rivets", True):  # rivet row along the lower rim of the bowl
        k.studs((0, 0.005, 0.868), (0, 0, 1), 0.134, 10, 0.008, trim, "head", start=30, arc=300)
        k.box((0, 0.0, 1.012), (0.03, 0.2, 0.014), trim, "head")  # crest-holder ridge
    u["_crest_top"] = Vector((0, 0.01, 1.005))


@helmet("pilos")
def h_pilos(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.cyl((0, 0, 0.88), (0, 0, 1.07), 0.128, 0.0, 10, M, "head")
    k.cyl((0, 0, 0.875), (0, 0, 0.9), 0.136, 0.136, 10, trim, "head")
    k.cyl((0, 0, 0.95), (0, 0, 0.962), 0.1, 0.092, 10, trim, "head")  # engraved band
    k.cyl((0, 0, 0.862), (0, 0, 0.876), 0.146, 0.146, 10, M, "head")  # flared brim
    k.ico((0, 0, 1.07), 0.018, trim, "head")
    u["_crest_top"] = Vector((0, 0, 1.06))


@helmet("cap")
def h_cap(k, u):
    M = u.get("helmet_color", "bronze")
    k.chamfer((0, 0.01, 0.93), (0.235, 0.225, 0.08), M, "head", bevel=0.3)
    k.cyl((0, 0.01, 0.89), (0, 0.01, 0.905), 0.122, 0.122, 10, u.get("helmet_trim", shade(M)), "head")
    k.box((0, 0.01, 0.97), (0.02, 0.2, 0.012), u.get("helmet_trim", shade(M)), "head")  # seam
    k.stud((0, 0.01, 0.975), 0.014, u.get("helmet_trim", shade(M)), "head")


@helmet("conical")  # pointed bronze/iron helmet (Assyria, Hittite, Babylon)
def h_conical(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.cyl((0, 0, 0.865), (0, 0, 0.93), 0.126, 0.122, 10, M, "head")
    k.cyl((0, 0, 0.93), (0, 0, 1.12), 0.122, 0.0, 10, M, "head")
    helm_band(k, 0.872, 0.13, trim, h=0.026, sides=10,
              rivets=10 if u.get("helmet_rivets", True) else 0, rivet_color=shade(trim) if trim != M else trim)
    k.cyl((0, 0, 0.955), (0, 0, 0.968), 0.112, 0.108, 10, trim, "head")  # engraved band
    for i in range(4):  # raised ribs up to the point
        a = math.radians(45 + 90 * i)
        k.beam((0.118 * math.cos(a), 0.118 * math.sin(a), 0.9), (0.012 * math.cos(a), 0.012 * math.sin(a), 1.105),
               0.012, 0.012, trim, "head")
    k.cyl((0, 0, 1.1), (0, 0, 1.15), 0.014, 0.0, 5, trim, "head")  # finial
    if u.get("cheek_guards", True):
        cheek_guards(k, M, trim, x=0.114, y=-0.02, z=0.795, d=0.08, h=0.12)
    if u.get("nose_guard", True):
        nose_guard(k, trim)
    u["_crest_top"] = Vector((0, 0, 1.1))


@helmet("dome")  # rounded skull cap with cheek pieces and nose bar
def h_dome(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.005, 0.925), (0.25, 0.245, 0.15), M, "head", bevel=0.42)
    k.box((0, 0.0, 0.862), (0.256, 0.25, 0.02), trim, "head")
    if u.get("helmet_rivets", True):
        k.studs((0, 0.003, 0.862), (0, 0, 1), 0.13, 10, 0.008, shade(trim) if trim != M else trim, "head")
    k.box((0, 0.0, 0.99), (0.03, 0.24, 0.018), trim, "head")  # comb ridge
    cheek_guards(k, M, trim, x=0.114, y=-0.05, z=0.79, d=0.08, h=0.12)
    nose_guard(k, trim, z=0.835, y=-0.124, h=0.075)
    k.box((0, 0.115, 0.82), (0.24, 0.03, 0.09), M, "head")
    k.box((0, 0.128, 0.778), (0.24, 0.012, 0.012), trim, "head")
    top = Vector((0, 0.01, 1.0))
    if not u.get("crest"):
        plume_socket(k, top, trim)
        if u.get("plume"):
            k.cyl(top + Vector((0, 0, 0.04)), top + Vector((0, 0.06, 0.16)), 0.035, 0.012, 6, u["plume"], "head")
    u["_crest_top"] = top


@helmet("boar_tusk")  # Mycenaean boar's tusk helmet
def h_boar(k, u):
    a, b = u.get("tusk_a", "bone"), u.get("tusk_b", "leather")
    trim = u.get("helmet_trim", "bronze")
    for i, z in enumerate((0.875, 0.92, 0.965)):
        r = 0.128 - i * 0.022
        k.cyl((0, 0, z - 0.02), (0, 0, z + 0.025), r + 0.004, r - 0.014, 12, b, "head")
        # rows of tusk plates (alternating direction)
        n = 12 - i * 2
        k.ring((0, 0, z + 0.002), (0, 0, 1), r - 0.002, n, (2 * math.pi * r / n * 0.78, 0.012, 0.03), a, "head",
               start=i * 9)
    k.cyl((0, 0, 0.99), (0, 0, 1.04), 0.06, 0.02, 8, b, "head")
    k.cyl((0, 0, 1.03), (0, 0, 1.06), 0.02, 0.026, 6, trim, "head")
    cheek_guards(k, b, trim, x=0.115, y=-0.03, z=0.8, w=0.022, d=0.08, h=0.12)
    u["_crest_top"] = Vector((0, 0, 1.04))


@helmet("crown")
def h_crown(k, u):
    g = u.get("helmet_color", "gold")
    j = u.get("jewel", "red")
    k.cyl((0, 0, 0.88), (0, 0, 0.95), 0.132, 0.106, 10, u.get("crown_inner", "red_dark"), "head")  # velvet cap
    k.cyl((0, 0, 0.885), (0, 0, 0.945), 0.126, 0.132, 10, g, "head")
    helm_band(k, 0.89, 0.13, shade(g), h=0.01, sides=10)
    helm_band(k, 0.94, 0.134, shade(g), h=0.01, sides=10)
    for i in range(10):
        a = 2 * math.pi * i / 10
        tall = i % 2 == 0
        p0 = Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.94))
        p1 = Vector((0.137 * math.cos(a), 0.137 * math.sin(a), 1.03 if tall else 0.985))
        k.cyl(p0, p1, 0.022 if tall else 0.016, 0.0, 4, g, "head")
        if tall:
            k.stud(p1 + Vector((0, 0, 0.008)), 0.012, g, "head")
        k.stud(Vector((0.133 * math.cos(a + 0.31), 0.133 * math.sin(a + 0.31), 0.915)), 0.011,
               j if i % 2 else u.get("jewel2", "white"), "head", n=(math.cos(a + 0.31), math.sin(a + 0.31), 0))
    k.box((0, -0.134, 0.915), (0.03, 0.012, 0.03), j, "head", rot=(0, 45, 0))


@helmet("tall_crown")  # tall cylindrical / tiara crown (Persia, Assyria, Egypt-style kings)
def h_tall_crown(k, u):
    g = u.get("helmet_color", "gold")
    j = u.get("jewel", "blue")
    k.cyl((0, 0, 0.88), (0, 0, 1.08), 0.12, 0.135, 12, g, "head")
    helm_band(k, 0.89, 0.127, shade(g), h=0.02, sides=12)
    k.cyl((0, 0, 1.06), (0, 0, 1.09), 0.14, 0.14, 12, shade(g), "head")
    k.ring((0, 0, 1.0), (0, 0, 1), 0.13, 12, (0.03, 0.012, 0.05), j, "head", color2=g)
    k.studs((0, 0, 0.935), (0, 0, 1), 0.126, 12, 0.009, u.get("jewel2", "white"), "head")
    for i in range(8):  # small crenellations
        a = 2 * math.pi * (i + 0.5) / 8
        k.box((0.132 * math.cos(a), 0.132 * math.sin(a), 1.105), (0.045, 0.022, 0.035), g, "head",
              rot=(0, 0, math.degrees(a) + 90))
    k.cyl((0, 0, 1.09), (0, 0, 1.16), 0.035, 0.0, 6, g, "head")


@helmet("hood")  # cloth hood / headdress falling to the shoulders
def h_hood(k, u):
    c = u.get("helmet_color", "linen")
    k.chamfer((0, 0.01, 0.9), (0.245, 0.24, 0.17), c, "head", bevel=0.35)
    for sx in (-1, 1):
        k.box((sx * 0.105, 0.01, 0.74), (0.05, 0.16, 0.2), c, "head", taper=(1, 1.1))
    k.box((0, 0.1, 0.74), (0.22, 0.05, 0.2), c, "head")
    st = u.get("hood_stripes")
    if st:  # stripes run all the way round: sides, back panel and over the crown
        for z in (0.68, 0.74, 0.8):
            for sx in (-1, 1):
                k.box((sx * 0.131, 0.01, z), (0.006, 0.16, 0.018), st, "head")
            k.box((0, 0.126, z), (0.225, 0.006, 0.018), st, "head")
        for z in (0.88, 0.94):
            k.cyl((0, 0.01, z - 0.008), (0, 0.01, z + 0.008), 0.124, 0.124, 10, st, "head")
    if u.get("hood_band"):
        k.box((0, -0.005, 0.875), (0.252, 0.25, 0.022), u["hood_band"], "head")


# ---- gear ---------------------------------------------------------------------
# Hand use: declare with @gear(name, hands="R" | "L" | "LR" | "") so walk cycles know
# which arms are busy. Undeclared gear: "...shield..." -> L, anything else -> R.
def add_proj(u, head, d, parent="hand.R"):
    """Register a projectile bone ("proj", child of the throwing hand). Geometry bound to
    "proj" flies off along d during shoot / throw attacks."""
    d = Vector(d).normalized()
    u["_extra_bones"].append(("proj", Vector(head), Vector(head) + d * 0.1, parent))
    u["_proj"] = tuple(d)


def grip_wrap(k, w, d, color, bone, n=3, r=0.017, step=0.03):
    for i in range(n):
        t = (i - (n - 1) / 2) * step
        k.cyl(w + d * (t - step * 0.33), w + d * (t + step * 0.33), r, r, 6,
              color if i % 2 == 0 else shade(color), bone)


def spearhead(k, b, d, u, bone="hand.R", tip=None):
    """Socketed spearhead at shaft end b, pointing d: binding, socket, leaf blade + midrib.
    u: spear_head (length), spear_head_style leaf|broad|long|barbed, binding colour."""
    tip = tip or u.get("spear_tip", "bronze_light")
    hl = u.get("spear_head", 0.15)
    style = u.get("spear_head_style", "leaf")
    k.cyl(b - d * 0.06, b - d * 0.035, 0.0145, 0.0145, 6, u.get("binding", "leather_dark"), bone)
    k.cyl(b - d * 0.035, b + d * 0.035, 0.016, 0.011, 6, shade(tip), bone)           # socket
    k.cyl(b - d * 0.035, b - d * 0.025, 0.018, 0.018, 6, tip, bone)                   # socket ring
    wdt = {"broad": 0.046, "long": 0.024}.get(style, 0.034)
    k.leaf(b + d * 0.03, d, hl, wdt, 0.009, tip, bone, mid=0.38 if style != "long" else 0.3)
    k.leaf(b + d * 0.035, d, hl * 0.9, 0.005, 0.014, shade(tip), bone, mid=0.4)       # midrib
    if style == "barbed":
        side = d.cross(Vector((0, 0, 1))) if abs(d.z) < 0.95 else d.cross(Vector((1, 0, 0)))
        side.normalize()
        for sg in (-1, 1):
            k.leaf(b + d * (0.03 + hl * 0.2), (-d + side * sg * 0.9).normalized(), 0.05, 0.012, 0.006, tip, bone)


@gear("spear", hands="R")
def g_spear(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.15), u.get("spear_grip", 0.4)
    a, b = w - d * L * g, w + d * L * (1 - g)
    tip = u.get("spear_tip", "bronze_light")
    k.cyl(a, b, 0.012, 0.011, 6, u.get("shaft", "wood"), "hand.R")
    grip_wrap(k, w, d, u.get("grip", "leather_dark"), "hand.R", r=0.0155, step=0.035)
    spearhead(k, b, d, u)
    if u.get("sauroter", True):
        k.cyl(a + d * 0.01, a - d * 0.03, 0.016, 0.016, 6, shade(tip), "hand.R")
        k.cyl(a - d * 0.03, a - d * 0.11, 0.015, 0.0, 4, tip, "hand.R")


@gear("stone_spear", hands="R")
def g_stone_spear(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.05), u.get("spear_grip", 0.4)
    a, b = w - d * L * g, w + d * L * (1 - g)
    k.cyl(a, b, 0.014, 0.012, 6, "wood", "hand.R")
    grip_wrap(k, w, d, "leather", "hand.R", n=2, r=0.0175)
    for t in (0.055, 0.03):  # sinew lashing
        k.cyl(b - d * (t + 0.01), b - d * (t - 0.01), 0.019, 0.019, 6, "leather" if t > 0.04 else "linen_dark", "hand.R")
    k.leaf(b - d * 0.01, d, 0.13, 0.036, 0.016, "stone", "hand.R", mid=0.35)
    k.leaf(b, d, 0.1, 0.012, 0.022, "iron_dark", "hand.R", mid=0.4)


@gear("javelin", hands="R")
def g_javelin(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0, -0.6, 0.35))).normalized()
    a, b = w - d * 0.32, w + d * 0.40
    add_proj(u, w, d)
    k.cyl(a, b, 0.010, 0.010, 6, "wood", "proj")
    k.cyl(w - d * 0.04, w + d * 0.04, 0.014, 0.014, 6, "leather", "proj")
    k.cyl(b - d * 0.02, b + d * 0.01, 0.013, 0.011, 6, shade(u.get("spear_tip", "iron")), "proj")
    k.leaf(b, d, 0.09, 0.022, 0.008, u.get("spear_tip", "iron"), "proj", mid=0.35)
    if u.get("spare_javelins", True):
        wl = J["wrist_L"]
        for off in (-0.022, 0.0, 0.022):
            d2 = Vector((off * 2, -0.12, 1)).normalized()
            p = wl + Vector((off, 0.0, 0))
            k.cyl(p - d2 * 0.24, p + d2 * 0.42, 0.009, 0.009, 5, "wood", "hand.L")
            k.leaf(p + d2 * 0.42, d2, 0.075, 0.018, 0.007, u.get("spear_tip", "iron"), "hand.L", mid=0.35)


@gear("sword", hands="R")
def g_sword(k, J, u):
    """Sword: wrapped grip, pommel, flared crossguard, blade with midrib/fuller.
    blade_shape: leaf (default) | straight | sickle; blade_len, blade_mid, hilt, grip."""
    w = J["wrist_R"]
    fd = (J["wrist_R"] - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.4, 0.6))))).normalized()
    side = d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    side.normalize()
    blade = u.get("blade", "bronze_light")
    hilt = u.get("hilt", "bronze_dark")
    L = u.get("blade_len", 0.32)
    gm = basis_mat(side, d.cross(side).normalized(), d, w + d * 0.045)
    k.box(None, (0.1, 0.022, 0.02), hilt, "hand.R", taper=(1.25, 1.1), mat=gm)            # crossguard
    for sg in (-1, 1):
        k.stud(w + d * 0.045 + side * sg * 0.058, 0.013, hilt, "hand.R")
    k.cyl(w - d * 0.045, w + d * 0.035, 0.0135, 0.0135, 6, u.get("grip", "leather_dark"), "hand.R")
    for t in (-0.025, 0.0, 0.025):
        k.cyl(w + d * (t - 0.004), w + d * (t + 0.004), 0.0155, 0.0155, 6, u.get("grip_wrap", "leather"), "hand.R")
    k.cyl(w - d * 0.045, w - d * 0.06, 0.016, 0.02, 6, hilt, "hand.R")                     # pommel
    k.stud(w - d * 0.07, 0.02, hilt, "hand.R")
    base = w + d * 0.05
    shape = u.get("blade_shape", "leaf")
    if shape == "sickle":  # khopesh / sickle-sword: curved by design, the hook in the plane of the blade's width
        flat = d.cross(side).normalized()  # the blade's thin axis
        k.beam(base, base + d * L * 0.5, 0.03, 0.01, blade, "hand.R", up=flat)
        k.beam(base + d * 0.01, base + d * L * 0.48, 0.008, 0.013, shade(blade), "hand.R", up=flat)
        tipd = (d + side * 0.9).normalized()
        k.leaf(base + d * L * 0.48, tipd, L * 0.55, 0.04, 0.009, blade, "hand.R", mid=0.5,
               side=(side - tipd * side.dot(tipd)).normalized())
    elif shape == "straight":
        k.beam(base, base + d * L * 0.8, 0.032, 0.009, blade, "hand.R", taper=(0.85, 1), up=d.cross(side))
        k.beam(base + d * 0.02, base + d * L * 0.74, 0.008, 0.012, shade(blade), "hand.R", up=d.cross(side))
        k.leaf(base + d * L * 0.79, d, L * 0.22, 0.0136, 0.0045, blade, "hand.R", mid=0.05, side=side)
    else:
        k.leaf(base, d, L, 0.033, 0.009, blade, "hand.R", mid=u.get("blade_mid", 0.62), side=side)
        k.leaf(base, d, L * 0.94, 0.004, 0.012, shade(blade), "hand.R", mid=0.5, side=side)


def blade_dir(d, spec, default):
    """Unit vector perpendicular to d for an axe/blade edge. spec: None (default),
    "forward", "back", "out" (unit's right, -X), "in" (+X) or a vector (body space)."""
    look = {"forward": (0, -1, 0), "back": (0, 1, 0), "out": (-1, 0, 0), "in": (1, 0, 0)}
    v = Vector(look[spec]) if isinstance(spec, str) else (Vector(spec) if spec is not None else Vector(default))
    v = v - d * v.dot(d)
    if v.length < 1e-3:
        v = Vector((0, -1, 0)) if abs(d.y) < 0.9 else Vector((0, 0, 1))
        v = v - d * v.dot(d)
    return v.normalized()


def axe_head(k, head, d, bd, u, bone="hand.R", size=1.0, beard=True, color=None, back=None):
    """Bearded axe head at `head` on haft direction d, edge toward bd."""
    c = color or u.get("blade", "bronze_light")
    N = bd.cross(d).normalized()
    s = size
    pts = [(-0.015, -0.03), (0.04, -0.022), (0.085, -0.06), (0.125, -0.085), (0.135, -0.04),
           (0.14, 0.04), (0.105, 0.05), (0.045, 0.026), (-0.015, 0.03)] if beard else \
          [(-0.015, -0.025), (0.06, -0.03), (0.125, -0.05), (0.135, 0.0), (0.125, 0.05), (0.06, 0.03), (-0.015, 0.025)]
    k.prism([(x * s, y * s) for x, y in pts], bd, d, N, head, 0.014 * s, c, bone)
    e0 = head + bd * (0.128 if beard else 0.127) * s + d * (-0.082 if beard else -0.048) * s
    e1 = head + bd * 0.138 * s + d * (0.045 if beard else 0.048) * s
    k.beam(e0, e1, 0.012 * s, 0.018 * s, shade(c) if u.get("edge") is None else u["edge"], bone, up=N)  # bevelled edge
    k.cyl(head - d * 0.045 * s, head + d * 0.045 * s, 0.024 * s, 0.024 * s, 6, shade(c), bone)            # socket
    k.stud(head + N * 0.01 * s + bd * 0.03 * s, 0.009 * s, shade(c), bone, n=N)
    if back == "spike":
        k.cyl(head - bd * 0.02 * s, head - bd * 0.1 * s, 0.018 * s, 0.0, 4, shade(c), bone)
    elif back == "hammer":
        k.beam(head - bd * 0.02 * s, head - bd * 0.07 * s, 0.035 * s, 0.035 * s, shade(c), bone, up=d)


@gear("axe", hands="R")
def g_axe(k, J, u):
    """Hafted axe. axe_len, axe_size, axe_side (forward|back|out|in|vector), axe_beard,
    axe_back (None|spike|hammer), shaft, blade."""
    w = J["wrist_R"]
    fd = (J["wrist_R"] - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.3, 0.7))))).normalized()
    L = u.get("axe_len", 0.36)
    a, b = w - d * 0.08, w + d * L
    k.cyl(a, b, 0.014, 0.013, 6, u.get("shaft", "wood"), "hand.R")
    grip_wrap(k, w, d, u.get("grip", "leather_dark"), "hand.R", r=0.017)
    k.cyl(a, a - d * 0.02, 0.017, 0.012, 6, "leather_dark", "hand.R")
    default = -(d.cross(Vector((1, 0, 0))))  # old kit behaviour: edge toward -side
    bd = blade_dir(d, u.get("axe_side"), default if default.length > 0.1 else (0, -1, 0))
    axe_head(k, b - d * 0.06, d, bd, u, size=u.get("axe_size", 1.0), beard=u.get("axe_beard", True),
             back=u.get("axe_back"))


@gear("club", hands="R")
def g_club(k, J, u):
    """Knobbed club. club_len (0.30), club_r (0.05), club_color, club_spikes."""
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("club_dir", tuple(fd + Vector((0, -0.2, 1.2))))).normalized()
    L, r = u.get("club_len", 0.30), u.get("club_r", 0.05)
    c = u.get("club_color", "wood")
    k.cyl(w - d * 0.05, w + d * L, 0.02, r, 7, c, "hand.R")
    k.ico(w + d * (L + 0.01), r * 1.1, c, "hand.R")
    grip_wrap(k, w, d, "leather_dark", "hand.R", n=2, r=0.022)
    R = frame(d)
    for i, t in enumerate((0.55, 0.78)):  # knots
        o = (R @ Vector((math.cos(i * 2.3), math.sin(i * 2.3), 0, 0))).to_3d()
        k.stud(w + d * L * t + o * (0.02 + (r - 0.02) * t), 0.016 + r * 0.15, shade(c), "hand.R", n=o)
    if u.get("club_spikes"):
        for i in range(6):
            a = 2 * math.pi * i / 6
            o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
            z = L * (0.9 if i % 2 else 1.0)
            k.cyl(w + d * z + o * r * 0.9, w + d * z + o * (r + 0.045), 0.012, 0.0, 4, u["club_spikes"], "hand.R")


@gear("mace", hands="R")
def g_mace(k, J, u):
    """Mace. mace_len (0.26), mace_r (0.05), mace_head colour, mace_style:
    pear (default for stone/wood) | flanged (default for metal) | ball | spiked."""
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("club_dir", tuple(fd + Vector((0, -0.2, 1.2))))).normalized()
    L, r = u.get("mace_len", 0.26), u.get("mace_r", 0.05)
    hc = u.get("mace_head", "stone")
    style = u.get("mace_style") or ("pear" if hc in ("stone", "wood", "wood_dark", "bone") else "flanged")
    k.cyl(w - d * 0.07, w + d * L, 0.013, 0.013, 6, u.get("shaft", "wood"), "hand.R")
    grip_wrap(k, w, d, "leather_dark", "hand.R", r=0.016)
    k.stud(w - d * 0.08, 0.018, shade(hc) if hc not in ("stone",) else "bronze_dark", "hand.R")
    h = w + d * (L + r * 0.6)
    k.cyl(w + d * (L - 0.02), w + d * (L + 0.005), 0.02, 0.022, 6, "bronze_dark" if hc == "stone" else shade(hc), "hand.R")
    R = frame(d)
    if style == "pear":
        k.ico(h, (r, r, r * 1.25), hc, "hand.R", rot=tuple(math.degrees(a) for a in R.to_euler()))
        k.cyl(h - d * r * 0.2, h + d * r * 0.05, r * 1.02, r * 1.02, 8, shade(hc), "hand.R")
    elif style == "flanged":
        k.cyl(h - d * r * 1.1, h + d * r * 1.1, r * 0.5, r * 0.5, 6, shade(hc), "hand.R")
        n = u.get("mace_flanges", 6)
        for i in range(n):
            a = 2 * math.pi * i / n
            o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
            k.box(None, (0.012, r * 0.9, r * 2.0), hc, "hand.R", taper=(1, 0.55),
                  mat=basis_mat(d.cross(o).normalized(), o, d, h + o * r * 0.62 - d * r * 0.1))
        k.cyl(h + d * r * 1.1, h + d * r * 1.6, r * 0.35, 0.0, 6, hc, "hand.R")
    else:
        k.ico(h, r, hc, "hand.R")
        if style == "spiked":
            for i in range(6):
                a = 2 * math.pi * i / 6
                o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
                k.cyl(h + o * r * 0.8, h + o * (r + 0.04), 0.012, 0.0, 4, u.get("spikes", "iron"), "hand.R")
            k.cyl(h + d * r * 0.8, h + d * (r + 0.05), 0.012, 0.0, 4, u.get("spikes", "iron"), "hand.R")


# ---- shields -------------------------------------------------------------------
def shield_frame(J, u):
    """(C, U, V, N) of the shield face: centre, in-plane right/up, outward normal."""
    n = Vector(u.get("shield_normal", (0.3, -1, 0.05))).normalized()
    C = J["wrist_L"] + Vector(u.get("shield_offset", (0.02, -0.035, -0.02)))
    U, V, N = plane_basis(n)
    return C, U, V, N


def shield_emblem(k, J, u, F=None, default=None, bone="forearm.L"):
    """Draw u["emblem"] (registered in EMBLEMS) on the shield face. Faction gear can call
    this, or register its own emblem with @kit.emblem("name") and set u["emblem"]."""
    C, U, V, N = shield_frame(J, u)
    em = u.get("emblem", default)
    if em and em in EMBLEMS:
        EMBLEMS[em](k, F if F is not None else C + N * 0.016, U, V, N, u, u.get("emblem_color", "bronze_light"), bone)


@gear("shield", hands="L")
def g_shield(k, J, u):
    """shield_shape: round | tall | rect | wicker | figure8 (true waisted) | oval.
    shield_r, shield_rim, shield_field, shield_studs (rim rivets, default True), hide_spots,
    emblem (any EMBLEMS name; round defaults to lambda), emblem_color, add_boss (bool: boss on top of another emblem)."""
    C, U, V, N = shield_frame(J, u)
    r = u.get("shield_r", 0.175)
    rim, field = u.get("shield_rim", "bronze"), u.get("shield_field", "red")
    shape = u.get("shield_shape", "round")
    studs = u.get("shield_studs", True)
    M = basis_mat(U, V, N, C)
    face = 0.016
    if shape == "round":
        k.cyl(C - N * 0.045, C - N * 0.005, r * 0.72, r, 16, shade(rim), "forearm.L")
        k.cyl(C - N * 0.005, C + N * 0.01, r, r, 16, rim, "forearm.L")
        k.cyl(C + N * 0.01, C + N * 0.016, r * 0.84, r * 0.84, 16, field, "forearm.L")
        k.ring(C + N * 0.014, N, r * 0.92, 16, (2 * math.pi * r * 0.92 / 16 * 1.08, 0.03, 0.02), rim, "forearm.L")
        if studs:
            for i in range(8):
                a = 2 * math.pi * (i + 0.5) / 8
                k.stud(C + N * 0.024 + (U * math.cos(a) + V * math.sin(a)) * r * 0.92, 0.009, shade(rim),
                       "forearm.L", n=N)
    elif shape in ("figure8", "oval"):
        pinch = u.get("shield_pinch", 0.32 if shape == "figure8" else 0.0)
        rx, ry = r * 1.05, r * (1.75 if shape == "figure8" else 1.5)
        k.plate(C, U, V, N, rx * 1.07, ry * 1.04, -0.035, 0.0, rim, "forearm.L", pinch=pinch, n=24, waist=0.28)
        k.plate(C, U, V, N, rx, ry, 0.0, 0.014, field, "forearm.L", pinch=pinch, n=24, waist=0.28)
        k.beam(C + V * ry * 0.95 + N * 0.016, C - V * ry * 0.95 + N * 0.016, 0.026, 0.016, rim, "forearm.L", up=N)
        if studs:
            for sv in (-1, 1):
                for i in range(5):
                    a = math.radians(90 * sv + (i - 2) * 36)
                    x, y = math.cos(a), math.sin(a)
                    x *= 1 - pinch * math.exp(-(y / 0.28) ** 2)
                    k.stud(C + N * 0.016 + U * x * rx * 0.9 + V * y * ry * 0.92, 0.009, shade(rim), "forearm.L", n=N)
        face = 0.03
    else:  # "tall" (Egyptian/Hittite round-top), "rect", "wicker"
        w = r * (1.05 if shape == "rect" else 0.95)
        h = r * (1.7 if shape in ("tall", "wicker") else 1.45)
        k.box(None, (w * 1.1, h * 1.08, 0.03), rim, "forearm.L", mat=M @ T((0, 0, -0.012)))
        k.box(None, (w, h, 0.02), field, "forearm.L", mat=M @ T((0, 0, 0.008)))
        if shape in ("tall", "wicker"):
            k.cyl(C + V * h * 0.5 - N * 0.012, C + V * h * 0.5 + N * 0.018, w * 0.55, w * 0.55, 12, field, "forearm.L")
            k.cyl(C + V * h * 0.5 - N * 0.02, C + V * h * 0.5 - N * 0.012, w * 0.6, w * 0.6, 12, rim, "forearm.L")
        if shape == "wicker":
            for i in range(6):
                k.box(None, (w * 0.98, 0.012, 0.004), shade(field), "forearm.L",
                      mat=M @ T((0, -h * 0.4 + i * h * 0.16, 0.02)))
        if studs:  # corner and edge rivets
            for x, y in ((-0.45, -0.46), (0.45, -0.46), (-0.45, 0.4), (0.45, 0.4), (-0.45, 0), (0.45, 0)):
                k.stud(M @ Vector((x * w, y * h, 0.02)), 0.009, shade(rim), "forearm.L", n=N)
        if u.get("hide_spots"):
            for (x, y) in ((-0.3, 0.2), (0.25, -0.1), (-0.1, -0.35), (0.2, 0.35)):
                k.box(None, (w * 0.3, h * 0.18, 0.004), u["hide_spots"], "forearm.L",
                      mat=M @ T((x * w, y * h, 0.02)))
    if shape in ("figure8", "oval") and u.get("hide_spots"):
        rx, ry = r * 1.05, r * 1.6
        for (x, y, w2, h2) in ((-0.5, 0.5, 0.3, 0.16), (0.45, 0.3, 0.22, 0.12), (-0.35, -0.45, 0.24, 0.14),
                               (0.5, -0.6, 0.2, 0.12)):
            k.box(None, (w2 * rx, h2 * ry, 0.004), u["hide_spots"], "forearm.L",
                  mat=M @ T((x * rx, y * ry, 0.016)))
    shield_emblem(k, J, u, F=C + N * face, default="lambda" if shape == "round" else None)
    if u.get("add_boss") and u.get("emblem") != "boss":
        EMBLEMS["boss"](k, C + N * face, U, V, N, u, u.get("boss_color", u.get("emblem_color", "bronze_light")),
                        "forearm.L")


# ---- shield emblems: fn(k, F, U, V, N, u, color, bone); F = face centre ---------
def _es(u):
    return u.get("shield_r", 0.175) / 0.175


@emblem("lambda")
def e_lambda(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    k.strip(F, U, V, N, (-0.078 * s, -0.078 * s), (0, 0.082 * s), 0.034 * s, 0.012, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (0.078 * s, -0.078 * s), (0, 0.082 * s), 0.034 * s, 0.012, ec, bone, lift=0.004)


@emblem("boss")  # domed boss on a flange, optional spike (u["boss_spike"])
def e_boss(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    k.cyl(F, F + N * 0.008, 0.058 * s, 0.058 * s, 10, shade(ec), bone)
    k.cyl(F + N * 0.008, F + N * 0.032, 0.045 * s, 0.022 * s, 8, ec, bone)
    k.studs(F + N * 0.008, N, 0.05 * s, 6, 0.007, ec, bone)
    if u.get("boss_spike"):
        k.cyl(F + N * 0.03, F + N * 0.08, 0.016, 0.0, 5, u.get("boss_spike") if isinstance(u.get("boss_spike"), str)
              else ec, bone)


@emblem("sun")
def e_sun(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    k.cyl(F, F + N * 0.012, 0.05 * s, 0.05 * s, 10, ec, bone)
    for i in range(8):
        a = 2 * math.pi * i / 8
        k.strip(F, U, V, N, (math.cos(a) * 0.065 * s, math.sin(a) * 0.065 * s),
                (math.cos(a) * 0.12 * s, math.sin(a) * 0.12 * s), 0.02 * s, 0.01, ec, bone, lift=0.004)


@emblem("cross")
def e_cross(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    k.strip(F, U, V, N, (-0.1 * s, 0), (0.1 * s, 0), 0.03 * s, 0.01, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (0, -0.12 * s), (0, 0.12 * s), 0.03 * s, 0.01, ec, bone, lift=0.004)


@emblem("stripes")
def e_stripes(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    for x in (-0.07, 0, 0.07):
        k.strip(F, U, V, N, (x * s, -0.11 * s), (x * s, 0.11 * s), 0.025 * s, 0.01, ec, bone, lift=0.004)


@emblem("rings")
def e_rings(k, F, U, V, N, u, ec, bone):
    s = _es(u)
    for i, f in enumerate((0.11, 0.07)):
        k.cyl(F + N * (0.002 + i * 0.003), F + N * (0.006 + i * 0.003), f * s, f * s, 14,
              ec if i % 2 == 0 else u.get("emblem_color2", shade(ec)), bone)
    k.cyl(F + N * 0.008, F + N * 0.03, 0.025 * s, 0.01 * s, 8, ec, bone)


# ---- worn / held gear ------------------------------------------------------------
@gear("wraps", hands="")
def g_wraps(k, J, u):
    for s in "RL":
        w, e = J["wrist_" + s], J["elbow_" + s]
        d = (w - e).normalized()
        for t in (0.075, 0.045):
            k.cyl(w - d * t, w - d * (t - 0.022), 0.037, 0.036, 8, "linen", "forearm." + s)
        k.chamfer(None, (0.066, 0.071, 0.06), "linen", "hand." + s, bevel=0.25, mat=T(w + d * 0.012) @ frame(d))


@gear("drum", hands="LR")
def g_drum(k, J, u):
    c = Vector(u.get("drum_pos", (0, -0.2, 0.40)))
    body = u.get("drum_body", "red")
    r = u.get("drum_r", 0.11)
    k.cyl(c + Vector((0, 0, -0.07)), c + Vector((0, 0, 0.07)), r, r, 12, body, "spine")
    for z in (0.07, -0.085):
        k.cyl(c + Vector((0, 0, z)), c + Vector((0, 0, z + 0.015)), r + 0.007, r + 0.007, 12, "wood_dark", "spine")
    k.cyl(c + Vector((0, 0, 0.085)), c + Vector((0, 0, 0.088)), r - 0.005, r - 0.005, 12, "drumhead", "spine")
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 0.5) / 12
        p0 = c + Vector((math.cos(a0) * (r + 0.003), math.sin(a0) * (r + 0.003), 0.065))
        p1 = c + Vector((math.cos(a1) * (r + 0.003), math.sin(a1) * (r + 0.003), -0.065))
        k.cyl(p0, p1, 0.004, 0.004, 3, "linen", "spine")
    for s in "RL":
        w = J["wrist_" + s]
        d = Vector((0.15 if s == "R" else -0.15, -0.55, 0.8 if s == "L" else 0.6)).normalized()
        k.cyl(w - d * 0.02, w + d * 0.16, 0.01, 0.01, 6, "wood_dark", "hand." + s)
        k.ico(w + d * 0.17, 0.02, "drumhead", "hand." + s)


@gear("horn", hands="R")
def g_horn(k, J, u):
    w = J["wrist_R"]
    pts = [w + Vector((0.0, -0.03, 0.02)), w + Vector((0.05, -0.08, 0.08)), w + Vector((0.08, -0.16, 0.12)),
           w + Vector((0.06, -0.24, 0.12))]
    c = u.get("horn_color", "bone")
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.cyl(a, b, 0.012 + i * 0.008, 0.02 + i * 0.01, 8, c, "hand.R")
    for p in pts[1:3]:
        k.cyl(p - Vector((0, 0, 0.008)), p + Vector((0, 0, 0.008)), 0.03, 0.03, 8, u.get("horn_band", "bronze"), "hand.R")


@gear("bow", hands="LR")
def g_bow(k, J, u):
    """Bow + nocked arrow (arrow on the "proj" bone, flies on release).
    bow_size (half-height, 0.30), bow_recurve (0 = simple, ~0.06 = recurved tips),
    bow, bow_tips, bow_grip colours."""
    w = J["wrist_L"]
    H = u.get("bow_size", 0.30)
    rec = u.get("bow_recurve", 0.0)
    n = 8 if rec else 6
    pts = []
    for i in range(n + 1):
        t = -1 + 2 * i / n
        y = -0.07 * (H / 0.3) * (1 - t * t) + 0.02
        if rec and abs(t) > 0.62:
            y -= rec * ((abs(t) - 0.62) / 0.38) ** 2 * 1.6
        pts.append(w + Vector((0, y, t * H)))
    bc = u.get("bow", "wood_dark")
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        mid = abs(i - n / 2 + 0.5) / (n / 2)
        k.cyl(a, b, 0.016 - 0.005 * mid, 0.016 - 0.005 * mid, 5, bc, "hand.L")
    tips = u.get("bow_tips", "bone")
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        k.cyl(p, p + (p - q).normalized() * 0.03, 0.011, 0.004, 5, tips, "hand.L")
    k.cyl(w + Vector((0, 0.0, -0.045)), w + Vector((0, 0.0, 0.045)), 0.02, 0.02, 6, u.get("bow_grip", "leather"), "hand.L")
    for z in (-0.045, 0.045):
        k.cyl(w + Vector((0, 0, z - 0.005)), w + Vector((0, 0, z + 0.005)), 0.022, 0.022, 6, tips, "hand.L")
    s0, s1 = pts[0] + Vector((0, 0.008, 0)), pts[-1] + Vector((0, 0.008, 0))
    # bowstring: the tip ends ride the bow hand, the nock end the string hand, so it
    # stretches when the archer draws
    k.cyl(s0, J["wrist_R"], 0.004, 0.004, 3, "linen", "hand.R")
    k.vb[-6:-3] = [k.full("hand.L")] * 3
    k.cyl(J["wrist_R"], s1, 0.004, 0.004, 3, "linen", "hand.R")
    k.vb[-3:] = [k.full("hand.L")] * 3
    d = (J["wrist_L"] - J["wrist_R"]).normalized()
    wr = J["wrist_R"]
    add_proj(u, wr, d)
    k.cyl(wr - d * 0.02, wr + d * 0.38, 0.006, 0.006, 4, "wood", "proj")
    k.leaf(wr + d * 0.38, d, 0.05, 0.014, 0.005, u.get("arrow_tip", u.get("spear_tip", "bronze_light")), "proj")
    side = d.cross(Vector((0, 0, 1))).normalized()
    for sg in (-1, 1):
        k.box(None, (0.004, 0.022, 0.05), u.get("fletch", "white"), "proj",
              mat=basis_mat(side, d.cross(side), d, wr + d * 0.02 + Vector((0, 0, sg * 0.012))))


@gear("quiver", hands="")
def g_quiver(k, J, u):
    qc = u.get("quiver_color", "leather")
    k.cyl((0.07, 0.11, 0.42), (-0.06, 0.12, 0.76), 0.04, 0.045, 6, qc, "spine")
    for t in (0.15, 0.85):
        p = Vector((0.07, 0.11, 0.42)).lerp(Vector((-0.06, 0.12, 0.76)), t)
        k.cyl(p - Vector((-0.013, 0, 0.034)) * 0.3, p + Vector((-0.013, 0, 0.034)) * 0.3, 0.047, 0.047, 6, shade(qc), "spine")
    k.box((0, 0.03, 0.59), (0.03, 0.17, 0.02), "leather_dark", "spine", rot=(0, 45, 0))  # strap
    for dx in (-0.015, 0.0, 0.015):
        k.cyl((-0.06 + dx, 0.12, 0.76), (-0.075 + dx, 0.125, 0.82), 0.007, 0.007, 3, "wood", "spine")
        k.box((-0.077 + dx, 0.125, 0.83), (0.02, 0.006, 0.04), u.get("fletch", "white"), "spine")


@gear("sling", hands="R")
def g_sling(k, J, u):
    w = J["wrist_R"]
    k.cyl(w, w + Vector((0.02, 0.06, 0.14)), 0.005, 0.005, 3, "linen", "hand.R")
    k.cyl(w, w + Vector((-0.02, 0.07, 0.13)), 0.005, 0.005, 3, "linen", "hand.R")
    k.ico(w + Vector((0, 0.07, 0.15)), 0.025, "leather", "hand.R")
    add_proj(u, w + Vector((0, 0.07, 0.15)), (0, -1, 0.25))
    k.stud(w + Vector((0, 0.07, 0.15)), 0.02, "stone", "proj")
    k.box((0.13, -0.02, 0.42), (0.06, 0.08, 0.07), "leather", "spine")  # stone pouch


@gear("banner", hands="R")
def g_banner(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y, 0.0)), Vector((w.x, w.y, 1.45))
    k.cyl(a, b, 0.014, 0.014, 6, "wood", "hand.R")
    k.cyl(b, b + Vector((0, 0, 0.08)), 0.028, 0.0, 4, u.get("spear_tip", "bronze_light"), "hand.R")
    k.cyl(b - Vector((0, 0, 0.01)), b + Vector((0, 0, 0.01)), 0.022, 0.022, 6, "bronze_dark", "hand.R")
    k.box((w.x, w.y, 1.38), (0.26, 0.016, 0.03), "wood_dark", "hand.R", rot=(0, 0, 90))
    fl = u.get("flag", "red")
    k.box((w.x, w.y, 1.17), (0.014, 0.24, 0.38), fl, "hand.R")
    k.box((w.x, w.y, 0.97), (0.016, 0.24, 0.04), shade(fl), "hand.R")
    if u.get("flag_emblem"):
        k.box((w.x, w.y, 1.19), (0.018, 0.1, 0.1), u["flag_emblem"], "hand.R", rot=(45, 0, 0))


@gear("standard", hands="R")  # rigid top emblem on a pole (eagle, disc, sun...)
def g_standard(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y, 0.0)), Vector((w.x, w.y, 1.4))
    k.cyl(a, b, 0.014, 0.014, 6, "wood", "hand.R")
    c = u.get("standard_color", "gold")
    k.cyl(b + Vector((-0.012, 0, 0.1)), b + Vector((0.012, 0, 0.1)), 0.1, 0.1, 12, c, "hand.R")
    k.cyl(b + Vector((-0.016, 0, 0.1)), b + Vector((0.016, 0, 0.1)), 0.05, 0.05, 10, u.get("standard_inner", "red"), "hand.R")
    for z in (0.9, 1.1, 1.3):
        k.cyl(Vector((w.x, w.y, z)), Vector((w.x, w.y, z + 0.03)), 0.03, 0.03, 8, c, "hand.R")


@gear("staff", hands="R")
def g_staff(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y - 0.02, 0.0)), Vector((w.x, w.y - 0.04, 1.12))
    k.cyl(a, b, 0.016, 0.014, 6, u.get("staff_color", "wood"), "hand.R")
    top = u.get("staff_top", "antler")
    if top == "antler":
        for dx, dz in ((-0.06, 0.12), (0.05, 0.14), (0.0, 0.18)):
            k.cyl(b, b + Vector((dx, 0, dz)), 0.012, 0.004, 5, "bone", "hand.R")
        for dy, c in ((0.0, "red"), (0.03, "teal")):
            k.box(b + Vector((0.03, dy, -0.1)), (0.015, 0.015, 0.08), c, "hand.R")
    elif top == "orb":
        k.ico(b + Vector((0, 0, 0.05)), 0.05, u.get("orb", "glow_gold"), "hand.R")
    elif top == "ankh":
        g = u.get("staff_metal", "gold")
        k.box(b + Vector((0, 0, 0.02)), (0.12, 0.02, 0.02), g, "hand.R")
        k.cyl(b + Vector((0, -0.01, 0.07)), b + Vector((0, 0.01, 0.07)), 0.045, 0.045, 8, g, "hand.R")


@gear("pelt_cloak", hands="")
def g_pelt_cloak(k, J, u):
    f = u.get("pelt", "fur")
    k.box((0, 0.105, 0.47), (0.28, 0.04, 0.42), f, "spine", taper=(0.85, 1), rot=(-6, 0, 0))
    k.chamfer((0, 0.02, 0.69), (0.32, 0.19, 0.06), f, "spine", bevel=0.35)
    for x in (-0.1, -0.03, 0.04, 0.11):
        k.box((x, 0.118, 0.25), (0.06, 0.03, 0.07), shade(f), "spine", taper=(0.2, 1), rot=(180, 0, 0))


@gear("necklace", hands="")
def g_necklace(k, J, u):
    k.ring((0, -0.01, 0.675), (0, 0.25, 1), 0.085, 9, (0.02, 0.02, 0.03), u.get("necklace", "claw"), "spine",
           start=200, arc=140)


# ---- clothing (generic, from the Age I factions) --------------------------------
def robe_r(z):
    """Radius of the kit long_robe at height z (body space)."""
    return 0.115 + (0.47 - z) / 0.40 * 0.055


@gear("flared_sleeves", hands="")  # wide hanging court sleeves with cuffs (sleeve, cuff)
def g_flared_sleeves(k, J, u):
    c, cuff = u.get("sleeve", "linen"), u.get("cuff", "gold")
    for s in "RL":
        el, wr = J["elbow_" + s], J["wrist_" + s]
        d = (wr - el)
        e = el + d * 0.78
        k.cyl(el - d.normalized() * 0.01, e, 0.046, 0.068, 8, c, "forearm." + s)
        k.cyl(e - d.normalized() * 0.012, e + d.normalized() * 0.006, 0.07, 0.07, 8, cuff, "forearm." + s)


@gear("robe_pattern", hands="")  # embroidered rosette rows + front panel on a long_robe
def g_robe_pattern(k, J, u):
    c1 = u.get("robe_pattern", "gold")
    c2 = u.get("robe_pattern2", c1)
    for i, z in enumerate((0.16, 0.27, 0.38)):
        r = robe_r(z) + 0.004
        k.ring((0, 0, z), (0, 0, 1), r, 9, (0.03, 0.012, 0.03), c1, "hips", color2=c2, start=165 + i * 6, arc=210)
    band = u.get("robe_band", c1)
    k.beam((0, -robe_r(0.45) - 0.004, 0.45), (0, -robe_r(0.09) - 0.004, 0.09), 0.05, 0.01, band, "hips")


@gear("fringe", hands="")  # tasselled kilt hem (fringe colour)
def g_fringe(k, J, u):
    hb = u.get("skirt_bottom", 0.29)
    k.ring((0, 0, hb - 0.012), (0, 0, 1), 0.155, 18, (0.024, 0.012, 0.045), u.get("fringe", "red"),
           "hips", color2=shade(u.get("fringe", "red")))


# --------------------------------------------------------------------------
# Boss extras: glowing base ring + back banner (plus trim & 1.45x scale set in
# the unit spec). Everything is configurable so bosses read differently:
#   glow                colour of the ring glow (glow_* palette name), faction colour
#   glow2               secondary glow (double / flames / runes / dais), default = glow
#   boss_base           base disc colour (default black)
#   boss_trim           metal accents on ring + banner (default gold)
#   boss_ring           spiked | studded | double | flames | runes | dais
#   boss_banner         False (none) | colour | True (= u["flag"])
#   boss_banner2        second cloth colour (stripes, twin banner, pennant band)
#   boss_banner_style   swallow | square | pennant | twin | streamer | standard
#   boss_banner_offset  (x, y, z) shift of the banner pole
#   boss_emblem         diamond | disc | sun | cross | balkenkreuz | chevron | bars | crescent | star | lambda | None
#   boss_emblem_color   emblem colour (default boss_trim)
# --------------------------------------------------------------------------
BOSS_RINGS = ("spiked", "studded", "double", "flames", "runes", "dais")
BOSS_BANNERS = ("swallow", "square", "pennant", "twin", "streamer", "standard")


def boss_ring(k, u):
    """Glowing base ring (see options above). boss_ring_scale enlarges it (big beasts)."""
    n0 = len(k.v)
    _boss_ring(k, u)
    sc = u.get("boss_ring_scale", 1.0)
    if sc != 1.0:
        for i in range(n0, len(k.v)):
            k.v[i] = Vector((k.v[i].x * sc, k.v[i].y * sc, k.v[i].z))


def _boss_ring(k, u):
    glow = u.get("glow", "glow_gold")
    glow2 = u.get("glow2", glow)
    base = u.get("boss_base", "black")
    trim = u.get("boss_trim", "gold")
    style = u.get("boss_ring", "spiked")
    Z = (0, 0, 1)
    if style == "dais":  # stepped dais: two discs, glowing step edges, studs
        k.cyl((0, 0, -0.004), (0, 0, 0.012), 0.43, 0.42, 28, shade(base) if base != "black" else "iron_dark", "root")
        k.ring((0, 0, 0.012), Z, 0.405, 28, (0.085, 0.03, 0.012), glow2, "root")
        k.cyl((0, 0, 0.012), (0, 0, 0.026), 0.36, 0.35, 24, base, "root")
        k.ring((0, 0, 0.026), Z, 0.335, 24, (0.085, 0.022, 0.01), glow, "root", color2=trim)
        k.studs((0, 0, 0.012), Z, 0.42, 12, 0.012, trim, "root")
        return
    k.cyl((0, 0, -0.004), (0, 0, 0.01), 0.36, 0.36, 24, base, "root")
    if style == "spiked":
        k.ring((0, 0, 0.012), Z, 0.345, 24, (0.1, 0.035, 0.016), glow, "root")
        k.ring((0, 0, 0.012), Z, 0.27, 16, (0.07, 0.016, 0.012), glow, "root")
        for i in range(8):  # compass spikes, long cardinal / short diagonal
            a = math.radians(45 * i)
            p = Vector((math.cos(a), math.sin(a), 0))
            L = 0.44 if i % 2 == 0 else 0.4
            k.beam(p * 0.3 + Vector((0, 0, 0.012)), p * L + Vector((0, 0, 0.012)), 0.04, 0.016,
                   glow if i % 2 == 0 else trim, "root", taper=(0.05, 1), up=(0, 0, 1))
    elif style == "studded":
        k.ring((0, 0, 0.012), Z, 0.335, 24, (0.095, 0.05, 0.016), glow, "root")       # solid band
        k.studs((0, 0, 0.016), Z, 0.335, 16, 0.016, trim, "root")
        k.ring((0, 0, 0.012), Z, 0.25, 12, (0.08, 0.016, 0.012), glow2, "root")
    elif style == "double":
        k.ring((0, 0, 0.012), Z, 0.345, 28, (0.085, 0.022, 0.016), glow, "root")
        k.ring((0, 0, 0.012), Z, 0.305, 24, (0.085, 0.022, 0.016), glow2, "root")
        k.ring((0, 0, 0.012), Z, 0.325, 28, (0.02, 0.012, 0.02), trim, "root")
        k.ring((0, 0, 0.012), Z, 0.2, 12, (0.05, 0.012, 0.012), glow, "root")
    elif style == "flames":
        k.ring((0, 0, 0.012), Z, 0.33, 24, (0.095, 0.04, 0.016), glow, "root")
        for i in range(12):  # flame tongues licking up round the rim
            a = math.radians(30 * i + 15)
            p = Vector((math.cos(a), math.sin(a), 0)) * 0.345
            hgt = 0.12 if i % 2 == 0 else 0.075
            lean = Vector((-math.sin(a), math.cos(a), 0)) * 0.03
            k.cyl(p + Vector((0, 0, 0.01)), p + lean + Vector((0, 0, 0.01 + hgt)), 0.032, 0.0, 4,
                  glow if i % 2 == 0 else glow2, "root")
    elif style == "runes":  # segmented ring with glyph bars
        for i in range(10):
            a0 = 36 * i
            k.ring((0, 0, 0.012), Z, 0.335, 3, (0.07, 0.04, 0.016), glow, "root", start=a0 + 4, arc=28)
            a = math.radians(a0 + 18)
            p = Vector((math.cos(a), math.sin(a), 0)) * 0.26
            k.box((p.x, p.y, 0.014), (0.05 if i % 2 else 0.018, 0.018 if i % 2 else 0.05, 0.012), glow2, "root",
                  rot=(0, 0, math.degrees(a)))
        k.ring((0, 0, 0.012), Z, 0.3, 20, (0.02, 0.008, 0.014), trim, "root")
    else:
        raise KeyError(f"unknown boss_ring {style!r}")


def banner_emblem(k, c, s, style, col, bone, both=True):
    """Emblem on a flag hanging in the X/Z plane centred at c (both faces)."""
    if not style:
        return
    X, Zv, Y = Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    for sy in ((-1, 1) if both else (-1,)):
        f = c + Y * sy * 0.0105
        if style == "diamond":
            k.box(f, (0.09 * s, 0.006, 0.09 * s), col, bone, rot=(0, 45, 0))
        elif style == "disc":
            k.cyl(f - Y * 0.003, f + Y * 0.003, 0.055 * s, 0.055 * s, 10, col, bone)
        elif style == "sun":
            k.cyl(f - Y * 0.003, f + Y * 0.003, 0.035 * s, 0.035 * s, 8, col, bone)
            for i in range(8):
                k.box(f, (0.13 * s, 0.005, 0.014 * s), col, bone, rot=(0, 22.5 * i, 0))
        elif style == "cross":
            k.box(f, (0.12 * s, 0.006, 0.03 * s), col, bone)
            k.box(f, (0.03 * s, 0.006, 0.14 * s), col, bone)
        elif style == "balkenkreuz":  # the national cross: straight equal arms in col, edged in white
            for L, w, c2, lift in ((0.17, 0.06, "white", 0.0), (0.15, 0.032, col, 0.0025)):
                g = f + Y * sy * lift
                k.box(g, (L * s, 0.006, w * s), c2, bone)
                k.box(g, (w * s, 0.006, L * s), c2, bone)
        elif style == "chevron":
            for sx in (-1, 1):
                k.box(f + X * sx * 0.032 * s, (0.09 * s, 0.006, 0.025 * s), col, bone, rot=(0, sx * 35, 0))
                k.box(f + X * sx * 0.032 * s - Zv * 0.06 * s, (0.09 * s, 0.006, 0.025 * s), col, bone,
                      rot=(0, sx * 35, 0))
        elif style == "lambda":
            for sx in (-1, 1):
                k.box(f + X * sx * 0.032 * s, (0.026 * s, 0.006, 0.15 * s), col, bone, rot=(0, sx * -22, 0))
        elif style == "bars":
            for dz in (-0.05, 0, 0.05):
                k.box(f + Zv * dz * s, (0.15 * s, 0.006, 0.022 * s), col, bone)
        elif style == "crescent":
            k.prism([(math.cos(math.radians(a)) * 0.06 * s * r, math.sin(math.radians(a)) * 0.06 * s * r)
                     for r, rng in ((1.0, range(200, 341, 20)), (0.68, range(320, 219, -20))) for a in rng],
                    X, Zv, Y, f, 0.006, col, bone)
        elif style == "star":
            pts = []
            for i in range(10):
                a = math.radians(90 + 36 * i)
                r = 0.065 * s if i % 2 == 0 else 0.028 * s
                pts.append((math.cos(a) * r, math.sin(a) * r))
            k.prism(pts, X, Zv, Y, f, 0.006, col, bone)


def boss_banner(k, u, bone="spine"):
    """Back banner for a boss (works for foot, riders and chariot crew via k.prefix)."""
    if u.get("boss_banner", True) is False:
        return
    fl = u.get("boss_banner") if isinstance(u.get("boss_banner"), str) else u.get("flag", "red")
    fl2 = u.get("boss_banner2", shade(fl))
    trim = u.get("boss_trim", "gold")
    style = u.get("boss_banner_style", "swallow")
    em = u.get("boss_emblem", "diamond")
    ec = u.get("boss_emblem_color", trim)
    off = Vector(u.get("boss_banner_offset", (0, 0, 0)))
    pole0, pole1 = Vector((0.0, 0.135, 0.42)) + off, Vector((0.0, 0.16, 1.42)) + off
    Y = Vector((0, 1, 0))

    def pole(p0, p1, tip=True):
        k.cyl(p0, p1, 0.013, 0.013, 6, "wood_dark", bone)
        k.cyl(p0 + (p1 - p0) * 0.45, p0 + (p1 - p0) * 0.47, 0.02, 0.02, 6, trim, bone)
        if tip:
            k.cyl(p1, p1 + Vector((0, 0, 0.012)), 0.022, 0.022, 6, trim, bone)
            k.leaf(p1 + Vector((0, 0, 0.012)), Vector((0, 0, 1)), 0.09, 0.028, 0.008, trim, bone)

    if style == "swallow":
        pole(pole0, pole1)
        k.box(pole1 + Vector((0, 0.0, -0.05)), (0.3, 0.02, 0.025), trim, bone)
        for sx in (-1, 1):
            k.stud(pole1 + Vector((sx * 0.155, 0, -0.05)), 0.018, trim, bone)
        k.box(pole1 + Vector((0, 0.01, -0.24)), (0.26, 0.014, 0.36), fl, bone)
        for sx in (-1, 1):  # swallow-tail points
            k.box(pole1 + Vector((sx * 0.07, 0.01, -0.45)), (0.12, 0.014, 0.08), fl, bone, taper=(0.1, 1),
                  rot=(180, 0, 0))
        k.box(pole1 + Vector((0, 0.01, -0.07)), (0.262, 0.016, 0.02), trim, bone)
        k.box(pole1 + Vector((0, 0.01, -0.405)), (0.262, 0.016, 0.014), fl2, bone)
        banner_emblem(k, pole1 + Vector((0, 0.01, -0.22)), 1.0, em, ec, bone)
    elif style == "square":  # war-flag flying out to the side from a tall pole
        p1 = pole1 + Vector((0, 0, 0.06))
        pole(pole0, p1)
        c = p1 + Vector((0.16, 0.01, -0.17))
        k.box(c, (0.3, 0.014, 0.26), fl, bone)
        for dz in (-0.12, 0.12):
            k.box(c + Vector((0, 0, dz)), (0.302, 0.017, 0.024), fl2, bone)
        k.box(c + Vector((0.15, 0, 0)), (0.02, 0.017, 0.262), fl2, bone)
        banner_emblem(k, c, 0.95, em, ec, bone)
    elif style == "pennant":  # long tapering triangle streaming sideways
        p1 = pole1 + Vector((0, 0, 0.08))
        pole(pole0, p1)
        X, Zv = Vector((1, 0, 0)), Vector((0, 0, 1))
        top = p1 + Vector((0, 0.01, -0.04))
        k.prism([(0, 0), (0.5, -0.07), (0.5, -0.1), (0, -0.24)], X, Zv, Y, top, 0.014, fl, bone)
        k.prism([(0, -0.09), (0.3, -0.1), (0.3, -0.13), (0, -0.15)], X, Zv, Y, top, 0.018, fl2, bone)
        banner_emblem(k, top + Vector((0.09, 0, -0.12)), 0.6, em, ec, bone)
    elif style == "twin":  # two banners on a V of poles
        for sx in (-1, 1):
            p0 = pole0 + Vector((sx * 0.05, 0, 0))
            p1 = pole1 + Vector((sx * 0.17, 0, -0.06))
            pole(p0, p1)
            k.box(p1 + Vector((0, 0, -0.04)), (0.17, 0.02, 0.02), trim, bone)
            k.box(p1 + Vector((0, 0.01, -0.2)), (0.15, 0.014, 0.3), fl if sx < 0 else fl2, bone)
            k.box(p1 + Vector((0, 0.01, -0.38)), (0.15, 0.014, 0.08), fl if sx < 0 else fl2, bone, taper=(0.05, 1),
                  rot=(180, 0, 0))
            banner_emblem(k, p1 + Vector((0, 0.01, -0.18)), 0.65, em, ec, bone)
    elif style == "streamer":  # tall pole, long narrow vertical streamer with tassel
        p1 = pole1 + Vector((0, 0.01, 0.22))
        pole(pole0, p1)
        k.box(p1 + Vector((0, 0, -0.04)), (0.16, 0.02, 0.02), trim, bone)
        for i in range(4):
            z = -0.1 - i * 0.16
            k.box(p1 + Vector((0, 0.01, z)), (0.13 - i * 0.012, 0.014, 0.16), fl if i % 2 == 0 else fl2, bone)
        k.box(p1 + Vector((0, 0.01, -0.76)), (0.09, 0.014, 0.08), fl2, bone, taper=(0.05, 1), rot=(180, 0, 0))
        banner_emblem(k, p1 + Vector((0, 0.01, -0.2)), 0.75, em, ec, bone)
    elif style == "standard":  # rigid standard-top: emblem disc + crossbar + short drape
        pole(pole0, pole1, tip=False)
        c = pole1 + Vector((0, 0, 0.12))
        k.cyl(c - Y * 0.012, c + Y * 0.012, 0.11, 0.11, 14, trim, bone)
        k.ring(c, Y, 0.112, 14, (0.03, 0.03, 0.02), shade(trim), bone)
        k.cyl(c - Y * 0.016, c + Y * 0.016, 0.075, 0.075, 12, fl, bone)
        banner_emblem(k, c - Y * 0.007, 0.75, em or "sun", ec, bone)
        k.cyl(c + Vector((0, 0, 0.11)), c + Vector((0, 0, 0.2)), 0.02, 0.0, 5, trim, bone)
        k.box(pole1 + Vector((0, 0, -0.04)), (0.26, 0.02, 0.022), trim, bone)
        for sx in (-1, 0, 1):
            k.box(pole1 + Vector((sx * 0.09, 0.01, -0.13)), (0.07, 0.014, 0.16), fl if sx else fl2, bone)
            k.box(pole1 + Vector((sx * 0.09, 0.01, -0.235)), (0.07, 0.014, 0.05), fl if sx else fl2, bone,
                  taper=(0.05, 1), rot=(180, 0, 0))
    else:
        raise KeyError(f"unknown boss_banner_style {style!r}")


def boss_extras(k, u):
    boss_ring(k, u)
    boss_banner(k, u)


def boss_banner_only(k, u):
    """Back banner without the base ring (for riders / chariot crew)."""
    boss_banner(k, u)


# --------------------------------------------------------------------------
# Quadrupeds (horse, bear, ...). Bone names prefixed; body bone pivots at the
# hind hips so rearing looks right.
# --------------------------------------------------------------------------
QUADS = {
    "horse": dict(body_c=(0, 0, 0.53), body=(0.25, 0.64, 0.29), chest=((0, -0.27, 0.57), (0.24, 0.19, 0.29)),
                  rump=((0, 0.24, 0.56), (0.26, 0.22, 0.28)), leg_x=0.08, leg_yf=-0.23, leg_yb=0.23, hip_z=0.46,
                  knee_z=0.22, leg_r=0.056, foot="hoof", neck=((0, -0.27, 0.64), (0, -0.43, 0.96), 0.095, 0.07),
                  head_dir=(0, -0.9, -0.43), head_len=0.28, head_w=0.125, tail=((0, 0.34, 0.62), (0, 0.45, 0.32)),
                  coat="horse_bay", mane="horse_black", ears=True, mane_strip=True),
    "bear": dict(body_c=(0, 0, 0.5), body=(0.36, 0.72, 0.36), chest=((0, -0.24, 0.53), (0.34, 0.24, 0.36)),
                 rump=((0, 0.27, 0.5), (0.34, 0.24, 0.34)), hump=((0, -0.16, 0.7), (0.3, 0.26, 0.14)),
                 leg_x=0.12, leg_yf=-0.25, leg_yb=0.27, hip_z=0.44, knee_z=0.22, leg_r=0.085, foot="paw",
                 neck=((0, -0.33, 0.58), (0, -0.44, 0.62), 0.13, 0.12), head_dir=(0, -1, -0.15), head_len=0.2,
                 head_w=0.24, tail=((0, 0.38, 0.55), (0, 0.42, 0.5)), coat="bear_brown", mane="bear_dark",
                 muzzle="bear_muzzle", round_ears=True, teeth=True),
    # war elephant: ~1.45 tall at the shoulder (a 1.0 man reaches its belly)
    "elephant": dict(body_c=(0, 0.02, 0.98), body=(0.6, 1.0, 0.6), chest=((0, -0.34, 1.0), (0.58, 0.4, 0.66)),
                     rump=((0, 0.36, 0.95), (0.56, 0.36, 0.58)), leg_x=0.19, leg_yf=-0.34, leg_yb=0.36, hip_z=0.8,
                     knee_z=0.42, leg_r=0.105, foot="pad", neck=((0, -0.5, 1.02), (0, -0.64, 1.1), 0.25, 0.23),
                     head_dir=(0, -0.55, -0.83), head_len=0.4, head_w=0.4, tail=((0, 0.53, 1.02), (0, 0.6, 0.66)),
                     coat="elephant_grey", mane="elephant_grey_dark", tusk="ivory", trunk_len=0.62,
                     neck_seat=((0, -0.5, 1.36)), back_z=1.28),
    "camel": dict(body_c=(0, 0, 0.74), body=(0.24, 0.6, 0.26), chest=((0, -0.24, 0.74), (0.24, 0.2, 0.28)),
                  rump=((0, 0.22, 0.75), (0.23, 0.2, 0.25)), hump=((0, 0.02, 0.9), (0.2, 0.3, 0.17)),
                  leg_x=0.075, leg_yf=-0.22, leg_yb=0.22, hip_z=0.66, knee_z=0.33, leg_r=0.042, foot="pad",
                  neck=((0, -0.3, 0.76), (0, -0.5, 1.05), 0.075, 0.055), head_dir=(0, -1, -0.15), head_len=0.24,
                  head_w=0.1, tail=((0, 0.31, 0.8), (0, 0.36, 0.58)), coat="camel_tan", mane="camel_tan_dark",
                  ears=True, seat_z=1.0),
}


def quadruped(k, spec, prefix="", M0=None, parent="root", tack=None):
    """Build a beast into kit k. spec: {"kind": horse|bear|elephant|camel, + QUADS overrides,
    coat, mane, socks, blaze, phase}. tack (body space):
      saddle, saddle_trim       saddle blanket colour (horse/camel)
      cloth, cloth_trim         draped cloth over the back hanging down the flanks
      bridle (default True), reins (colour), rein_to [(x,y,z) unit space, ...]
      barding                   armour plates over body + head plate
      collar, collar_spikes, plume
      howdah, howdah_trim       elephant war tower (crew stand in it; see elephant())
      tusk_blades               iron blades on elephant tusks"""
    s = {**QUADS[spec["kind"]], **spec}
    old = k.prefix
    k.prefix = prefix
    M0 = M0 if M0 is not None else I4
    names = ["body", "neck", "head", "tail"] + [f"leg.{n}{lo}" for n in ("FL", "FR", "BL", "BR") for lo in ("", ".low")]
    names += [f"trunk.{i}" for i in range(1, 5)]
    k.set_xf(names, M0)
    kind = s["kind"]
    coat, dark = s["coat"], s.get("mane", shade(s["coat"]))
    bc = Vector(s["body_c"])
    k.bone("body", Vector((0, s["leg_yb"], s["hip_z"])), Vector((0, s["leg_yf"], s["hip_z"])), parent)
    k.chamfer(bc, s["body"], coat, "body", bevel=0.3)
    for key in ("chest", "rump", "hump"):
        if s.get(key):
            c, sz = s[key]
            k.chamfer(c, sz, coat, "body", bevel=0.35)
    if s.get("belly"):
        k.chamfer(bc + Vector((0, 0, -s["body"][2] * 0.4)), (s["body"][0] * 0.9, s["body"][1] * 0.7, 0.06),
                  s["belly"], "body", bevel=0.3)
    # legs
    for n, sx, sy in (("FL", 1, s["leg_yf"]), ("FR", -1, s["leg_yf"]), ("BL", 1, s["leg_yb"]), ("BR", -1, s["leg_yb"])):
        hip = Vector((sx * s["leg_x"], sy, s["hip_z"]))
        knee = Vector((sx * s["leg_x"], sy + (0.02 if n[0] == "B" else -0.01), s["knee_z"]))
        foot = Vector((sx * s["leg_x"], sy, 0.04))
        r = s["leg_r"] * (1.1 if n[0] == "B" else 1.0)
        k.cyl(hip + Vector((0, 0, 0.06)), knee, r * 1.25, r * 0.85, 8, coat, "leg." + n)
        k.cyl(knee, foot, r * 0.8, r * 0.7, 8, s.get("lower_leg", coat), "leg." + n + ".low")
        k.ico(knee, r * 0.85, coat, "leg." + n + ".low")
        if s["foot"] == "hoof":
            k.box(foot + Vector((0, -0.005, -0.015)), (r * 1.7, r * 2.0, 0.05), "hoof", "leg." + n + ".low", taper=(0.9, 0.85))
            if s.get("socks"):
                k.cyl(foot + Vector((0, 0, 0.01)), foot + Vector((0, 0, 0.09)), r * 0.78, r * 0.75, 8, s["socks"], "leg." + n + ".low")
        elif s["foot"] == "pad":  # elephant / camel: broad round foot
            k.cyl(foot + Vector((0, 0, -0.04)), foot + Vector((0, 0, 0.05)), r * 0.95, r * 0.78, 8, coat,
                  "leg." + n + ".low")
            if kind == "elephant":
                for a in (-35, 0, 35):
                    o = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
                    k.stud(foot + o * r * 0.92 + Vector((0, 0, -0.025)), 0.022, "ivory", "leg." + n + ".low", n=o)
        else:
            k.chamfer(foot + Vector((0, -0.03, -0.01)), (r * 1.7, r * 2.2, 0.07), coat, "leg." + n + ".low", bevel=0.3)
            for cx in (-0.035, 0, 0.035):
                k.box(foot + Vector((cx * r / 0.085, -0.03 - r * 1.1, -0.025)), (0.018, 0.04, 0.02), "claw",
                      "leg." + n + ".low", taper=(0.5, 0.3))
        k.bone("leg." + n, hip, knee, "body")
        k.bone("leg." + n + ".low", knee, foot, "leg." + n)
    # neck + head
    n0, n1, r0, r1 = s["neck"]
    n0, n1 = Vector(n0), Vector(n1)
    k.cyl(n0, n1, r0, r1, 8, coat, "neck")
    hd = Vector(s["head_dir"]).normalized()
    hc = n1 + hd * s["head_len"] * 0.45 + Vector((0, 0, 0.02))
    H = T(hc) @ frame(hd)
    if kind == "bear":
        k.chamfer(n1 + Vector((0, -0.08, 0.0)), (0.27, 0.24, 0.23), coat, "head", bevel=0.3)
        k.chamfer(n1 + Vector((0, -0.24, -0.04)), (0.13, 0.15, 0.11), s["muzzle"], "head", bevel=0.3)
        k.box(n1 + Vector((0, -0.315, -0.005)), (0.06, 0.03, 0.04), "black", "head")
        for sx in (-1, 1):
            k.ico(n1 + Vector((sx * 0.1, -0.03, 0.12)), (0.045, 0.03, 0.045), coat, "head")
            k.box(n1 + Vector((sx * 0.065, -0.2, 0.05)), (0.03, 0.012, 0.025), "black", "head")
        if s.get("teeth"):
            k.box(n1 + Vector((0, -0.27, -0.1)), (0.1, 0.06, 0.03), "red_dark", "head")
            for sx in (-1, 1):
                k.box(n1 + Vector((sx * 0.04, -0.3, -0.08)), (0.015, 0.015, 0.04), "teeth", "head", taper=(0.3, 0.3),
                      rot=(180, 0, 0))
        head_tail = n1 + Vector((0, -0.3, 0))
    elif kind == "elephant":
        hc = n1 + Vector((0, -0.17, 0.02))
        k.chamfer(hc, (0.42, 0.36, 0.46), coat, "head", bevel=0.35)
        k.chamfer(hc + Vector((0, -0.05, 0.2)), (0.36, 0.26, 0.14), coat, "head", bevel=0.4)       # domed brow
        k.chamfer(hc + Vector((0, -0.17, -0.14)), (0.22, 0.14, 0.2), coat, "head", bevel=0.35)    # trunk root
        for sx in (-1, 1):
            k.box(hc + Vector((sx * 0.14, -0.17, 0.06)), (0.04, 0.014, 0.03), "black", "head")      # eyes
            ear = hc + Vector((sx * 0.26, 0.06, 0.02))
            k.chamfer(ear, (0.04, 0.3, 0.42), coat, "head", bevel=0.3, rot=(0, sx * -14, sx * -22))
            k.chamfer(ear + Vector((sx * 0.012, 0.0, 0.0)), (0.03, 0.24, 0.34), shade(coat), "head", bevel=0.3,
                      rot=(0, sx * -14, sx * -22))
            # tusks: two curved ivory segments
            t0 = hc + Vector((sx * 0.08, -0.17, -0.16))
            t1 = t0 + Vector((sx * 0.025, -0.13, -0.1))
            t2 = t1 + Vector((sx * 0.01, -0.11, 0.05))
            k.cyl(t0, t1, 0.032, 0.026, 6, s.get("tusk", "ivory"), "head")
            k.cyl(t1, t2, 0.026, 0.0, 6, s.get("tusk", "ivory"), "head")
            if (tack or {}).get("tusk_blades"):
                tb = tack["tusk_blades"]
                k.cyl(t1 - (t1 - t0) * 0.2, t1, 0.03, 0.03, 6, tb, "head")
                k.leaf(t1, (t2 - t1).normalized(), 0.2, 0.035, 0.01, tb, "head", mid=0.3)
        # trunk: chain of 4 bones hanging from the face, curling forward at the tip
        L = s.get("trunk_len", 0.62)
        pts = [hc + Vector((0, -0.21, -0.12))]
        dirs = [(0, -0.25, -1), (0, -0.05, -1), (0, 0.1, -1), (0, -0.6, -0.8)]
        for i, dv in enumerate(dirs):
            pts.append(pts[-1] + Vector(dv).normalized() * L / 4)
        for i in range(4):
            r_a, r_b = 0.085 - i * 0.015, 0.07 - i * 0.015
            k.cyl(pts[i], pts[i + 1], r_a, r_b, 8, coat, f"trunk.{i + 1}")
            k.cyl(pts[i] + (pts[i + 1] - pts[i]) * 0.5 - Vector((0, 0, 0.006)),
                  pts[i] + (pts[i + 1] - pts[i]) * 0.5 + Vector((0, 0, 0.006)), r_a * 0.95 + 0.004,
                  r_a * 0.95 + 0.004, 8, shade(coat), f"trunk.{i + 1}")  # skin wrinkle
            k.bone(f"trunk.{i + 1}", pts[i], pts[i + 1], "head" if i == 0 else f"trunk.{i}")
        k.ico(pts[4], 0.032, shade(coat), "trunk.4")
        head_tail = hc + Vector((0, -0.2, 0.1))
    else:
        L, w = s["head_len"], s["head_w"]
        k.chamfer(None, (w, w * 1.15, L), coat, "head", bevel=0.25, taper=(0.75, 0.8), mat=H)
        k.chamfer(None, (w * 0.82, w * 0.9, 0.07), s.get("muzzle", shade(coat)), "head", bevel=0.3,
                  mat=H @ T((0, 0, L * 0.47)))
        for sx in (-1, 1):
            k.box(None, (0.012, 0.025, 0.025), "black", "head", mat=H @ T((sx * w * 0.5, -0.01, -L * 0.15)))
            if s.get("ears"):
                k.box(n1 + Vector((sx * 0.035, -0.02, 0.1)), (0.025, 0.02, 0.07), coat, "head", taper=(0.3, 0.5))
        if s.get("blaze"):
            k.box(None, (w * 0.3, 0.01, L * 0.7), s["blaze"], "head", mat=H @ T((0, -w * 0.58, 0.02)))
        head_tail = hc + hd * L * 0.5
    if s.get("mane_strip"):
        for i in range(6):
            t = i / 5
            p = n0.lerp(n1, t) + Vector((0, 0.045, 0.06))
            k.box(p, (0.03, 0.05, 0.07), dark, "neck", rot=(-35, 0, 0))
    k.bone("neck", n0, n1, "body")
    k.bone("head", n1, head_tail, "neck")
    t0, t1 = Vector(s["tail"][0]), Vector(s["tail"][1])
    k.cyl(t0, t1, 0.035, 0.05 if kind == "horse" else 0.03, 6, dark, "tail")
    if kind == "elephant":
        k.cyl(t1, t1 + Vector((0, 0.01, -0.08)), 0.03, 0.0, 5, "black", "tail")
    k.bone("tail", t0, t1, "body")
    # tack / war gear (body space)
    tack = tack or {}
    top = bc.z + s["body"][2] / 2
    bw = s["body"][0]
    if tack.get("cloth"):  # draped cloth over the back, hanging down both flanks
        cl, ct = tack["cloth"], tack.get("cloth_trim", "gold")
        ylen = s["body"][1] * (0.62 if kind != "elephant" else 0.7)
        cy = bc.y + (0.02 if kind != "elephant" else 0.04)
        drop = s["body"][2] * 0.78
        k.box((0, cy, top + 0.006), (bw * 0.8, ylen, 0.025), cl, "body")
        for sx in (-1, 1):
            k.box((sx * (bw / 2 + 0.014), cy, top - drop / 2), (0.016, ylen, drop), cl, "body", taper=(1, 1.12),
                  rot=(0, sx * -4, 0))
            k.box((sx * (bw / 2 + 0.02), cy, top - drop + 0.012), (0.02, ylen * 1.1, 0.028), ct, "body",
                  rot=(0, sx * -4, 0))
            for i in range(5):  # tassels along the hem
                y = cy - ylen * 0.5 + ylen * (i + 0.5) / 5
                k.box((sx * (bw / 2 + 0.026), y, top - drop - 0.018), (0.012, 0.02, 0.04), ct, "body",
                      taper=(0.3, 0.3), rot=(180, 0, 0))
            k.stud((sx * (bw / 2 + 0.024), cy, top - drop * 0.4), 0.025, ct, "body", n=(sx, 0, 0))
    if tack.get("saddle"):
        cl = tack["saddle"]
        sz = s.get("seat_z", top)
        k.box((0, 0.02, sz - 0.07), (bw + 0.035, 0.26, 0.16), cl, "body")
        k.box((0, 0.02, sz - 0.15), (bw + 0.04, 0.27, 0.02), tack.get("saddle_trim", shade(cl)), "body")
        k.box((0, 0.02, sz + 0.012), (0.17, 0.2, 0.035), "leather", "body")
        k.box((0, -0.07, sz + 0.035), (0.14, 0.03, 0.04), "leather_dark", "body")
    if tack.get("bridle", True) and kind in ("horse", "camel"):
        L = s["head_len"]
        k.box(None, (s["head_w"] * 1.06, s["head_w"] * 1.2, 0.02), "leather_dark", "head",
              mat=H @ T((0, 0, L * 0.25)))
        k.box(None, (s["head_w"] * 1.04, s["head_w"] * 1.18, 0.018), "leather_dark", "head",
              mat=H @ T((0, 0, -L * 0.2)))
        bits = [H @ Vector((sx * s["head_w"] * 0.52, -0.01, L * 0.3)) for sx in (-1, 1)]
        for b_ in bits:
            k.stud(b_, 0.016, tack.get("bit", "bronze"), "head")
        rc = tack.get("reins", "leather_dark")
        rt = tack.get("rein_to")
        if rc and isinstance(rt, dict):  # reins to a rider's / driver's hand: drawn by finish_reins once he exists
            sz = s.get("seat_z", top) if tack.get("saddle") else top
            py = -0.085 if tack.get("saddle") else min(-0.1, s["neck"][0][1] + 0.12)
            k.reins.append({**rt, "color": rc, "bits": [M0 @ b_ for b_ in bits], "head": k.full("head"),
                            "body": k.full("body"),  # the fallback: the pommel (or the withers, bareback)
                            "pommel": [M0 @ Vector((sx * 0.03, py, sz + 0.045)) for sx in (-1, 1)]})
        elif rc and rt:  # reins to fixed points (unit space), bound to the neck
            Mi = M0.inverted()
            for b_, p in zip(bits, rt):
                k.cyl(b_, Mi @ Vector(p), 0.006, 0.006, 4, rc, "neck")
        elif rc:  # loose reins looped over the neck
            wz = Vector((0, s["neck"][0][1] + 0.02, top + 0.08))
            for b_ in bits:
                k.cyl(b_, wz + Vector((0.4 * b_.x, 0, 0)), 0.006, 0.006, 4, rc, "neck")
    if tack.get("barding"):  # armoured beast: plates over body + head plate
        b = tack["barding"]
        n_pl = 5 if kind != "elephant" else 4
        span = s["body"][1] * 0.82
        for i in range(n_pl):
            y = bc.y - span / 2 + span * i / (n_pl - 1)
            if kind == "elephant":  # hanging lamellar side panels, not a crate
                h = s["body"][2] * 0.62
                for sx in (-1, 1):
                    x = sx * (bw / 2 + 0.03)
                    k.box((x, y, bc.z + s["body"][2] * 0.12), (0.035, span / (n_pl - 1) * 0.9, h),
                          b if i % 2 == 0 else shade(b), "body", taper=(1, 0.9))
                    k.stud(Vector((x + sx * 0.02, y, bc.z + s["body"][2] * 0.12)), 0.022, shade(b), "body")
            else:
                k.box((0, y, bc.z + 0.02), (bw + 0.05, span / (n_pl - 1) * 0.95, s["body"][2] + 0.04),
                      b if i % 2 == 0 else shade(b), "body")
        if kind == "elephant":
            k.chamfer(hc + Vector((0, -0.16, 0.08)), (0.34, 0.08, 0.36), b, "head", bevel=0.25)
            k.cyl(hc + Vector((0, -0.2, 0.18)), hc + Vector((0, -0.3, 0.26)), 0.03, 0.0, 5, shade(b), "head")
            k.studs(hc + Vector((0, -0.2, 0.08)), (0, -1, 0), 0.13, 8, 0.016, shade(b), "head")
        else:
            k.chamfer(None, (s["head_w"] * 1.1, s["head_w"] * 0.6, s["head_len"] * 0.8), b, "head", bevel=0.2,
                      mat=H @ T((0, -s["head_w"] * 0.35, 0.0)))
            k.cyl(n0 + Vector((0, 0, 0.01)), n1, s["neck"][2] * 1.12, s["neck"][3] * 1.1, 8, b, "neck")
    if tack.get("collar"):
        k.cyl(n0 + (n1 - n0) * 0.2, n0 + (n1 - n0) * 0.42, s["neck"][2] * 1.15, s["neck"][2] * 1.12, 10,
              tack["collar"], "neck")
        if tack.get("collar_spikes"):
            k.ring(n0 + (n1 - n0) * 0.31, (n1 - n0), s["neck"][2] * 1.2, 8, (0.02, 0.05, 0.02),
                   tack["collar_spikes"], "neck")
    if tack.get("plume"):
        if kind == "elephant":
            k.cyl(hc + Vector((0, 0, 0.26)), hc + Vector((0, 0.05, 0.45)), 0.05, 0.015, 6, tack["plume"], "head")
        else:
            k.box(n1 + Vector((0, 0.0, 0.13)), (0.03, 0.06, 0.12), tack["plume"], "head", taper=(0.5, 1.6))
    if tack.get("howdah") and kind == "elephant":
        hcol, htr = tack["howdah"], tack.get("howdah_trim", "gold")
        z0 = s.get("back_z", top)
        k.box((0, 0.1, z0 - 0.02), (0.64, 0.66, 0.05), "wood_dark", "body")                 # platform
        k.box((0, 0.1, z0 + 0.025), (0.6, 0.62, 0.04), "wood", "body")
        for sx in (-1, 1):  # side walls
            k.box((sx * 0.29, 0.1, z0 + 0.14), (0.035, 0.6, 0.22), hcol, "body")
            k.box((sx * 0.305, 0.1, z0 + 0.16), (0.01, 0.4, 0.07), htr, "body")
        for sy in (-1, 1):
            k.box((0, 0.1 + sy * 0.29, z0 + 0.14), (0.6, 0.035, 0.22), hcol, "body")
        for x in (-0.29, 0.29):  # corner posts + crenellations
            for y in (-0.19, 0.39):
                k.box((x, y, z0 + 0.17), (0.05, 0.05, 0.3), shade(hcol), "body")
                k.cyl((x, y, z0 + 0.32), (x, y, z0 + 0.4), 0.028, 0.0, 4, htr, "body")
        for i in range(4):
            for sy in (-1, 1):
                k.box((-0.21 + i * 0.14, 0.1 + sy * 0.29, z0 + 0.28), (0.07, 0.04, 0.06), hcol, "body")
            for sx in (-1, 1):
                k.box((sx * 0.29, -0.11 + i * 0.14, z0 + 0.28), (0.04, 0.07, 0.06), hcol, "body")
        for sx in (-1, 1):  # girth straps
            k.box((sx * (bw / 2 + 0.01), 0.1, top - 0.2), (0.02, 0.08, 0.42), "leather_dark", "body")
        k.box((0, 0.1, bc.z - s["body"][2] / 2 + 0.01), (bw * 0.9, 0.08, 0.02), "leather_dark", "body")
    k.parts.append({"kind": "quad", "prefix": prefix, "beast": kind, "phase": spec.get("phase", 0.0)})
    k.prefix = old


def beast(u):
    """A war beast on its own (bear, etc). u["beast"] = quadruped spec dict."""
    k = Kit(u.get("scale", 1.35))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    quadruped(k, u["beast"], prefix="", parent="root", tack=u.get("tack"))
    if u.get("boss"):
        boss_extras(k, {**u, "boss_banner": False})
    return k


def _driver_hands(c, M):
    """Unit-space wrist positions of a crew/rider spec placed with matrix M."""
    P = POSES[c.get("pose") or "stand"]
    jj = {n: Vector(P.get(n, BASE_JOINTS[n])) for n in ("wrist_R", "wrist_L")}
    jj.update({n: Vector(v) for n, v in (c.get("joints") or {}).items() if n in jj})
    Ms = M @ T(HIP_PIVOT) @ euler((P.get("lean", 0), 0, P.get("twist", 0))) @ T(-HIP_PIVOT)
    return [Ms @ jj["wrist_R"], Ms @ jj["wrist_L"]]


def rope(k, p0, b0, p1, b1, r, color, sides=4):
    """A cord from p0 (bound to full bone b0) to p1 (bound to b1), both in unit space before scale: each end
    follows its own bone, so the cord stretches between them (reins from the bit to the hand)."""
    p0, p1 = Vector(p0), Vector(p1)
    M = T(p0) @ frame(p1 - p0)
    L = (p1 - p0).length
    ring = [M @ Vector((r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides), z))
            for z in (0.0, L) for i in range(sides)]
    o = len(k.v)
    k.v += [p * k.s for p in ring]
    k.vb += [b0] * sides + [b1] * sides
    faces = [list(range(sides))[::-1], [sides + i for i in range(sides)]]
    faces += [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in range(sides)]
    k.f += [[i + o for i in fa] for fa in faces]
    k.fc += [color] * len(faces)


REIN_STEADY = 0.16  # how far (unit space) a rein hand may wander from its rest place on the mount in any clip


def _rest_worlds(k):
    heads = {n: h for n, h, t, p in k.bones}
    tails = {n: t for n, h, t, p in k.bones}
    parent = {n: p for n, h, t, p in k.bones}
    order, seen = [], set()

    def visit(n):
        if n in seen:
            return
        if parent.get(n) in heads:
            visit(parent[n])
        seen.add(n)
        order.append(n)
    for n in heads:
        visit(n)
    return heads, tails, parent, order


def pose_worlds(k, clip, t, rig=None):
    """Bone world matrices of a frame, solved like bake_animations (scaled unit space, no Blender)."""
    heads, tails, parent, order = rig or _rest_worlds(k)
    d = unit_frame(k, clip, t)
    W = {}
    for n in order:
        q, tr, s_ = d.get(n, (Quaternion(), Vector(), 1.0))
        h = heads[n]
        L = T(tr * k.s) @ T(h) @ q.to_matrix().to_4x4() @ Matrix.Scale(s_, 4) @ T(-h)
        W[n] = W[parent[n]] @ L if parent.get(n) in W else L
    return W


def _wander(k, bone, p, anchor, rig):
    """The farthest point p (scaled unit space, on `bone`) strays from its rest place relative to `anchor`
    over every frame of every clip."""
    far = 0.0
    for clip, n in CLIPS.items():
        for f in range(n + 1):
            W = pose_worlds(k, clip, f / n, rig)
            q = W[anchor].inverted() @ (W[bone] @ p)
            far = max(far, (q - p).length)
    return far / k.s


def finish_reins(k):
    """Draw the reins of the mounts built with tack["rein_to"] = {"rider": prefix} or {"driver": prefix, "side":
    "R"|"L", "rail": [p, p], "rail_bone": full bone}. Each rein runs from the bit (bound to the head) to:
    - a rider: both reins in his left (rein) hand when it is free and stays near the mount in every clip, else
      to the pommel (the withers bareback). The right hand, which holds the weapon, never takes a rein, so no
      rein can stretch up into the air after a raised sword or lance.
    - a chariot driver: his hand on that side (reins and hand move together as he gathers and snaps them),
      or the car's front rail when that hand holds something."""
    pending, k.reins = k.reins, []
    if not pending:
        return
    rig = _rest_worlds(k)
    heads, tails = rig[0], rig[1]
    bipeds = {c["prefix"]: c for c in k.parts if c["kind"] == "biped"}

    def grip(hb):  # the fist, a little past the wrist along the hand (unit space)
        h, t = heads[hb], tails[hb]
        return (h + (t - h).normalized() * 0.03 * k.s) / k.s

    for R in pending:
        ends = None
        if "rider" in R:
            pre = R["rider"]
            c, hb = bipeds.get(pre), pre + "hand.L"
            if c is not None and hb in heads and not c["busy_L"]:
                c["rein_L"] = True  # the rein hand: kept low and steady by the walk and the attacks
                g = grip(hb)
                if _wander(k, hb, g * k.s, R["body"], rig) <= REIN_STEADY:
                    ends = [(g + Vector((sx * 0.006, 0, 0)), hb) for sx in (-1, 1)]
                else:
                    c.pop("rein_L")
            if ends is None:
                ends = [(p, R["body"]) for p in R["pommel"]]
        else:
            pre, sd = R["driver"], R.get("side", "L")
            c, hb = bipeds.get(pre), R["driver"] + "hand." + sd
            if c is not None and hb in heads and not c["busy_" + sd]:
                g = grip(hb)
                ends = [(g + Vector((sx * 0.006, 0, 0)), hb) for sx in (-1, 1)]
            else:
                ends = [(Vector(p), R["rail_bone"]) for p in R["rail"]]
        for b_, (p, bone) in zip(R["bits"], ends):
            rope(k, b_, R["head"], p, bone, 0.006, R["color"])


def cavalry(u):
    """Rider on a horse or camel. u["horse"] = quadruped spec (kind defaults to horse),
    u["rider"] = humanoid overrides, u["tack"] (default saddle in u["saddle"] + reins)."""
    k = Kit(u.get("scale", 1.45 if u.get("boss") else 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    hs = {"kind": "horse", **u.get("horse", {})}
    q = {**QUADS[hs["kind"]], **hs}
    seat = q.get("seat_z", q["body_c"][2] + q["body"][2] / 2) + 0.035
    rider = {k2: v for k2, v in u.items() if k2 not in ("horse", "tack", "scale", "boss")}
    rider.update(u.get("rider", {}))
    rider.setdefault("pose", "ride")
    rider["skirt_bottom"] = rider.get("skirt_bottom", 0.33)
    Mr = T((0, 0.03, seat - 0.37))
    tack = dict(u.get("tack", {"saddle": u.get("saddle", "red")}))
    tack.setdefault("rein_to", {"rider": "rider_"})
    quadruped(k, hs, prefix="horse_", parent="@root", tack=tack)
    humanoid(rider, k, M0=Mr, prefix="rider_", parent="horse_body", mounted=True)
    if u.get("boss"):
        boss_ring(k, {**rider, **u})
        k.prefix = "rider_"
        boss_banner(k, {**rider, **u})
        k.prefix = ""
    return k


def chariot(u):
    """Two-horse chariot with crew. u["crew"] = list of humanoid override dicts
    (each may set "at": (x, y)). u["chariot_color"], u["horse"] (shared spec),
    u["horses"] = [spec, spec] per-horse overrides (coat, mane, socks, tack...),
    u["tack"], u["horse_cloth"] (draped cloth colour), u["reins"] (colour or False)."""
    boss = u.get("boss") or any(c.get("boss") for c in u.get("crew", []))
    k = Kit(u.get("scale", 1.25 if boss else 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    col = u.get("chariot_color", "red")
    trim = u.get("chariot_trim", "bronze")
    floor_z, cy = 0.30, 0.2
    k.bone("car", (0, cy, floor_z), (0, cy - 0.2, floor_z), "root")
    k.box((0, cy, floor_z), (0.6, 0.36, 0.035), "wood", "car")
    k.box((0, cy - 0.16, floor_z + 0.13), (0.6, 0.03, 0.24), col, "car", taper=(0.88, 1))
    k.box((0, cy - 0.16, floor_z + 0.255), (0.56, 0.04, 0.025), trim, "car")
    for sx in (-1, 1):
        k.box((sx * 0.295, cy - 0.02, floor_z + 0.1), (0.03, 0.3, 0.18), col, "car", taper=(1, 0.8))
        k.box((sx * 0.295, cy - 0.02, floor_z + 0.195), (0.04, 0.26, 0.02), trim, "car")
        k.stud((sx * 0.21, cy - 0.178, floor_z + 0.2), 0.016, trim, "car")
    if u.get("chariot_emblem"):
        k.box((0, cy - 0.178, floor_z + 0.14), (0.1, 0.01, 0.1), u["chariot_emblem"], "car", rot=(0, 45, 0))
    k.cyl((-0.42, cy, 0.24), (0.42, cy, 0.24), 0.018, 0.018, 6, "wood_dark", "car")  # axle
    k.cyl((0, cy - 0.15, floor_z), (0, -0.8, 0.68), 0.02, 0.018, 6, "wood_dark", "car")  # pole
    k.box((0, -0.79, 0.68), (0.5, 0.035, 0.035), "wood_dark", "car")  # yoke
    for sx in (-1, 1):
        k.stud((sx * 0.25, -0.79, 0.68), 0.022, trim, "car")
    # wheels
    spokes = u.get("spokes", 6)
    for sx, nm in ((1, "wheel.L"), (-1, "wheel.R")):
        c = Vector((sx * 0.37, cy, 0.24))
        ax = Vector((1, 0, 0))
        k.bone(nm, c, c + ax * sx * 0.08, "car")
        k.cyl(c - ax * 0.04, c + ax * 0.04, 0.035, 0.035, 8, trim, nm)
        k.ring(c, ax, 0.215, 16, (2 * math.pi * 0.215 / 16 * 1.12, 0.035, 0.04), "wood_dark", nm)
        k.ring(c, ax, 0.236, 16, (2 * math.pi * 0.236 / 16 * 1.12, 0.012, 0.042), trim, nm)
        R = frame(ax)
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
            k.cyl(c + o * 0.03, c + o * 0.2, 0.012, 0.01, 5, "wood", nm)
        if u.get("scythes"):
            k.cyl(c + ax * 0.04, c + ax * 0.16, 0.012, 0.0, 4, "iron", nm)
    # crew placement first (reins need the driver's hands)
    crew = u.get("crew", [{"pose": "drive"}])
    spots = [(-0.13, cy + 0.0), (0.13, cy + 0.04), (0.0, cy + 0.12)]
    placed = []
    for i, c in enumerate(crew):
        x, y = c.get("at", spots[i])
        placed.append((c, T((x, y, floor_z + 0.017))))
    drivers = [i for i, (c, M) in enumerate(placed) if c.get("pose") == "drive"]
    # horses
    hs = {"kind": "horse", "body": (0.23, 0.6, 0.28), **u.get("horse", {})}
    tack = dict(u.get("tack", {"saddle": None, "plume": u.get("plume")}))
    if u.get("horse_cloth"):
        tack.setdefault("cloth", u["horse_cloth"])
        tack.setdefault("cloth_trim", u.get("horse_cloth_trim", trim))
    if "reins" in u:
        tack["reins"] = u["reins"]
    per = u.get("horses") or [{}, {}]
    for i, sx in enumerate((-1, 1)):
        hspec = {**hs, "phase": 0.12 * i, **{k2: v for k2, v in per[i].items() if k2 != "tack"}}
        htack = {**tack, **per[i].get("tack", {})}
        Mh = T((sx * 0.16, -0.6, 0))
        if drivers and htack.get("reins", "leather_dark"):
            htack.setdefault("rein_to", {"driver": f"c{drivers[0] + 1}_", "side": "R" if sx < 0 else "L",
                                         "rail": [(sx * 0.16 + dx, cy - 0.17, floor_z + 0.255) for dx in (-0.02, 0.02)],
                                         "rail_bone": "car"})
        quadruped(k, hspec, prefix=f"h{i + 1}_", M0=Mh, parent="@root", tack=htack)
    # crew
    for i, (c, M) in enumerate(placed):
        cu = {k2: v for k2, v in u.items() if k2 not in ("crew", "horse", "horses", "tack", "scale", "boss")}
        cu.update(c)
        cu.setdefault("skirt_bottom", 0.29)
        crew_boss = cu.pop("boss", False)
        cu["_aboard"] = True  # stands on the car: no stepping legs / lunges
        humanoid(cu, k, M0=M, prefix=f"c{i + 1}_", parent="car")
        if crew_boss:
            k.prefix = f"c{i + 1}_"
            boss_banner(k, cu)
            k.prefix = ""
    if u.get("boss") or any(c.get("boss") for c in crew):
        boss_ring(k, {**u, **next((c for c in crew if c.get("boss")), {})})
    k.parts.append({"kind": "wheels", "names": ["wheel.L", "wheel.R"], "radius": 0.24})
    k.parts.append({"kind": "car", "name": "car"})
    return k


def elephant(u):
    """War elephant with crew. u["beast"] = quadruped overrides (kind defaults to elephant),
    u["tack"] = tack dict (howdah, howdah_trim, barding, cloth, cloth_trim, tusk_blades, plume,
    collar). u["crew"] = list of humanoid override dicts; each may set
      "seat": "neck" (mahout astride the neck, default for crew[0]) or "howdah" (stands in
      the tower, default for the rest), and optionally "at": (x, y) within that seat.
    Scale default 1.0 (the beast is modelled at true size relative to 1.0 men)."""
    k = Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    bs = {"kind": "elephant", **u.get("beast", {})}
    q = {**QUADS[bs["kind"]], **bs}
    tack = u.get("tack", {"howdah": "red", "cloth": "red"})
    quadruped(k, bs, prefix="beast_", parent="@root", tack=tack)
    crew = u.get("crew", [{"pose": "ride"}])
    hspots = [(-0.16, -0.02), (0.16, 0.24), (0.0, 0.12)]
    hi = 0
    n_how = sum(1 for i, c in enumerate(crew) if c.get("seat", "neck" if i == 0 else "howdah") == "howdah")
    if n_how == 1:
        hspots = [(0.0, 0.08)]
    for i, c in enumerate(crew):
        seat = c.get("seat", "neck" if i == 0 else "howdah")
        cu = {k2: v for k2, v in u.items() if k2 not in ("crew", "beast", "tack", "scale", "boss", "build", "type")}
        cu.update(c)
        if seat == "neck":
            ns = Vector(q.get("neck_seat", (0, -0.5, 1.36)))
            x, y = c.get("at", (0, ns.y))
            cu.setdefault("pose", "ride")
            cu.setdefault("skirt_bottom", 0.33)
            M = T((x, y, ns.z - 0.37))
            mounted = True
        else:
            x, y = c.get("at", hspots[hi % len(hspots)])
            hi += 1
            M = T((x, y, q.get("back_z", 1.28) + 0.045))
            mounted = False
        crew_boss = cu.pop("boss", False)
        cu["_aboard"] = True
        humanoid(cu, k, M0=M, prefix=f"c{i + 1}_", parent="beast_body", mounted=mounted)
        if crew_boss:
            k.prefix = f"c{i + 1}_"
            boss_banner(k, cu)
            k.prefix = ""
    if u.get("boss") or any(c.get("boss") for c in crew):
        boss_ring(k, {"boss_ring_scale": 2.0, **u})
    return k


BUILDERS = {"humanoid": humanoid, "beast": beast, "cavalry": cavalry, "chariot": chariot, "elephant": elephant}

# --------------------------------------------------------------------------
# Animation
#
# Every unit has exactly the clips in CLIPS. Walk and Attack follow one house style
# (ported from the Neanderthal Spear Band): a 20-frame two-step march with knee lift,
# a real body drop/bob, hip twist with shoulder counter-twist and a free-arm swing; and
# a 22-frame attack with the same four beats for every weapon and body type:
#
#     rest --(0..7 ease)--> COCK --(7..10 ease-out, fast)--> STRIKE --(10..14)--> FOLLOW
#          --(14..22 ease)--> rest
#
# COCK is the anticipation (weight back, twist away, weapon drawn), STRIKE the impact
# (lunge, weapon driven through), FOLLOW the follow-through / hold. Body types: humanoid
# ("biped": on foot, riding, or standing aboard a car / howdah), quadruped ("quad"),
# chariot car + wheels, and the part kinds parts/anim_vehicles.py registers.
#
# A part animation is fn(c, clip, t) -> Pose (t in 0..1, c = the part dict a builder
# appended to k.parts). Register new kinds with @part_anim("kind").
# Pose.R(bone, x, y, z, tr) adds a rotation (degrees, armature axes, about the bone's
# rest head, relative to the parent) and a translation; Pose.arm(...) places a hand by
# IK; Pose.fly(...) launches a projectile bone.
# --------------------------------------------------------------------------
CLIPS = {"Idle": 48, "Walk": 20, "Attack": 22}
ANTIC, IMPACT, FOLLOW = 7 / 22, 10 / 22, 14 / 22   # attack beats (fractions of the clip)
WALK_SHOT, ATTACK_SHOT = 5, 10                     # preview frames: full stride / impact
PART_ANIMS = {}                                    # part kind -> fn(c, clip, t) -> Pose


def part_anim(kind):
    """Register the animation of a part kind: fn(c, clip, t) -> Pose."""
    def deco(fn):
        PART_ANIMS[kind] = fn
        return fn
    return deco


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


ease = smooth


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = max(0.0, min(1.0, x))
    return x * x


def env(t, pts):
    """Piecewise curve through (t, value[, easing]) points (easing of the segment ending
    at that point; smoothstep by default)."""
    if t <= pts[0][0]:
        return pts[0][1]
    for a, b in zip(pts, pts[1:]):
        if t <= b[0]:
            fn = b[2] if len(b) > 2 else smooth
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return a[1] + (b[1] - a[1]) * fn(u)
    return pts[-1][1]


def beats(t):
    """The standard attack envelopes: (w, k). w = anticipation weight (0 -> 1 at ANTIC ->
    0 at IMPACT), k = strike weight (0 until ANTIC, snaps to 1 at IMPACT, eases to 0.85 by
    FOLLOW, back to 0 at the end). Non-biped parts use these to stay in sync."""
    w = env(t, [(0, 0), (ANTIC, 1), (IMPACT, 0, ease_out)])
    k = env(t, [(0, 0), (ANTIC, 0), (IMPACT, 1, ease_out), (FOLLOW, 0.85), (1, 0)])
    return w, k


def strike_env(t):  # kept for faction code written against the old kit
    return beats(t)


def impact(t, width=0.09):
    """A short jolt peaking just after IMPACT (camera-shake style body recoil)."""
    x = (t - IMPACT) / width
    return math.exp(-x * x * 2.5) if x > -0.6 else 0.0


def _q(x, y, z):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()


class Pose:
    """Per-frame bone deltas of one part (bone names without the part prefix).
    rot/tr are additive (degrees / units); arms = IK targets; fly = projectile launches."""

    def __init__(self, c=None):
        self.c = c
        self.rot, self.tr, self.scl, self.arms, self.fly = {}, {}, {}, {}, []

    def R(self, b, x=0.0, y=0.0, z=0.0, tr=None):
        r = self.rot.setdefault(b, [0.0, 0.0, 0.0])
        r[0] += x; r[1] += y; r[2] += z
        if tr is not None:
            v = self.tr.setdefault(b, [0.0, 0.0, 0.0])
            v[0] += tr[0]; v[1] += tr[1]; v[2] += tr[2]
        return self

    def scale(self, b, s):
        self.scl[b] = s
        return self

    def arm(self, side, wrist=None, dw=None, aim=None, turn=None, pole=None, keep=True):
        """Place hand `side` ("R"/"L") by two-bone IK (rest space, before spine motion).
        wrist: target relative to the shoulder, +x = outward (away from the body's centre)
        for either hand; dw: offset from the rest wrist (unit axes, not mirrored). aim: the
        direction the held item (rest direction c["grip"][side]) should point, unit axes as
        for the right hand (x is mirrored for "L"); turn: extra world rotation (deg XYZ).
        pole: where the elbow points (+x = outward). With no aim/turn, keep=True holds the
        item's rest orientation while the arm moves; keep=False lets it ride the forearm."""
        c = self.c
        sh, el, wr = (Vector(v) for v in c["arms"][side])
        o = -1.0 if side == "R" else 1.0  # unit-space x of "outward"
        if wrist is not None:
            off = Vector((wrist[0] * o, wrist[1], wrist[2]))
        else:
            off = wr - sh + (Vector(dw) if dw is not None else Vector())
        q = Quaternion()
        if aim is not None:
            g = Vector(c["grip"][side])
            q = g.rotation_difference(Vector((aim[0] if side == "R" else -aim[0], aim[1], aim[2])).normalized())
        if turn is not None:
            q = _q(*turn) @ q
        p = Vector((pole[0] * o, pole[1], pole[2])) if pole is not None else None
        self.arms[side] = (off, q, p, keep)
        return self

    def add(self, other, w=1.0):
        for b, r in other.rot.items():
            self.R(b, r[0] * w, r[1] * w, r[2] * w, tuple(v * w for v in other.tr.get(b, (0, 0, 0))))
        for b, v in other.tr.items():
            if b not in other.rot:
                self.R(b, tr=tuple(x * w for x in v))
        self.fly += other.fly
        return self


def _rest_arm(c, side):
    sh, el, wr = (Vector(v) for v in c["arms"][side])
    return (wr - sh, Quaternion(), None, True)


def blend(p0, p1, u):
    """Pose between p0 and p1 (u in 0..1): rotations / moves linear, hand targets on an arc
    around the shoulder, item orientations slerped."""
    out = Pose(p0.c or p1.c)
    for b in set(p0.rot) | set(p1.rot) | set(p0.tr) | set(p1.tr):
        r0, r1 = p0.rot.get(b, (0, 0, 0)), p1.rot.get(b, (0, 0, 0))
        t0, t1 = p0.tr.get(b, (0, 0, 0)), p1.tr.get(b, (0, 0, 0))
        out.R(b, *[a + (c - a) * u for a, c in zip(r0, r1)], tr=tuple(a + (c - a) * u for a, c in zip(t0, t1)))
    for b in set(p0.scl) | set(p1.scl):
        out.scl[b] = p0.scl.get(b, 1.0) + (p1.scl.get(b, 1.0) - p0.scl.get(b, 1.0)) * u
    for s in set(p0.arms) | set(p1.arms):
        a = p0.arms.get(s) or _rest_arm(out.c, s)
        b = p1.arms.get(s) or _rest_arm(out.c, s)
        la, lb = a[0].length, b[0].length
        dq = a[0].normalized().rotation_difference(b[0].normalized())
        d = Quaternion().slerp(dq, u) @ a[0].normalized()
        off = d * (la + (lb - la) * u)
        q = a[1].slerp(b[1], u)
        if a[2] is None and b[2] is None:
            p = None
        else:
            pa = a[2] if a[2] is not None else (b[2] if b[2] is not None else Vector())
            pb = b[2] if b[2] is not None else pa
            p = pa.lerp(pb, u)
        out.arms[s] = (off, q, p, a[3] and b[3])
    out.fly = p0.fly + p1.fly
    return out


def keyed(t, keys):
    """Pose at t from keys [(time, Pose[, easing]), ...] (easing of the segment ending at
    that key, smoothstep by default)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            fn = b[2] if len(b) > 2 else smooth
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return blend(a[1], b[1], fn(u))
    return keys[-1][1]


def std_keys(c, cock, strike, follow=None, hold=0.0, follow_t=FOLLOW):
    """The house attack rhythm. hold > 0 keeps the cock pose that long (fraction of the
    clip) before the strike (a bow at full draw)."""
    rest = Pose(c)
    keys = [(0.0, rest), (ANTIC, cock)]
    t_hit = IMPACT
    if hold:
        keys.append((ANTIC + hold, cock))
        t_hit = max(IMPACT, ANTIC + hold + 0.06)
    keys += [(t_hit, strike, ease_out), (max(follow_t, t_hit + 0.08), follow if follow is not None else strike),
             (1.0, rest)]
    return keys


def arm_ik(c, side, off, q, pole, keep):
    """Rotations (quaternions) of upperarm / forearm / hand placing the wrist at
    shoulder + off, the held item oriented by q (world, rest space)."""
    sh, el0, w0 = (Vector(v) for v in c["arms"][side])
    l1, l2 = (el0 - sh).length, (w0 - el0).length
    d = off.length
    lo, hi = abs(l1 - l2) + 1e-3, (l1 + l2) * 0.995
    if d < lo or d > hi:
        off = off.normalized() * max(lo, min(hi, d))
        d = off.length
    dr = off.normalized()
    if pole is None:
        e = el0 - sh
        rd = (w0 - sh).normalized()
        pole = e - rd * e.dot(rd)
        o = -1.0 if side == "R" else 1.0
        pole = pole.normalized() + Vector((o * 0.35, 0.35, -0.25))
    perp = pole - dr * pole.dot(dr)
    if perp.length < 1e-4:
        perp = Vector((0, 1, 0)) - dr * dr.y
    perp.normalize()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    el1 = sh + dr * a + perp * h
    w1 = sh + off
    q1 = (el0 - sh).rotation_difference(el1 - sh)
    q2 = (w0 - el0).rotation_difference(q1.inverted() @ (w1 - el1))
    qh = (q1 @ q2).inverted() @ q if keep else Quaternion()  # q here is relative to the spine
    return q1, q2, qh


def solve(pose, prefix=""):
    """Pose -> {full bone name: (Quaternion, tr Vector, scale)} + fly list."""
    out = Deltas()
    for b in set(pose.rot) | set(pose.tr):
        r = pose.rot.get(b, (0, 0, 0))
        out.put(prefix + b, _q(*r), Vector(pose.tr.get(b, (0, 0, 0))))
    for b, s in pose.scl.items():
        out.put(prefix + b, scale=s)
    # item orientations are world-space: undo the hips + spine rotation the arm rides on
    qs = _q(*pose.rot.get("hips", (0, 0, 0))) @ _q(*pose.rot.get("spine", (0, 0, 0)))
    for side, (off, q, pole, keep) in pose.arms.items():
        q1, q2, qh = arm_ik(pose.c, side, off, qs.inverted() @ q, pole, keep)
        out.put(prefix + "upperarm." + side, q1)
        out.put(prefix + "forearm." + side, q2)
        out.put(prefix + "hand." + side, qh)
    for f in pose.fly:
        out.fly.append({**f, "bone": prefix + f["bone"]})
    return out


class Deltas(dict):
    """{bone: [Quaternion, tr, scale]} plus .fly (projectiles in flight)."""

    def __init__(self):
        super().__init__()
        self.fly = []

    def put(self, b, q=None, tr=None, scale=None):
        o = self.get(b)
        if o is None:
            o = self[b] = [Quaternion(), Vector(), 1.0]
        if q is not None:
            o[0] = o[0] @ q
        if tr is not None:
            o[1] = o[1] + Vector(tr)
        if scale is not None:
            o[2] *= scale

    def merge(self, other):
        for b, (q, tr, s) in other.items():
            self.put(b, q, tr, s)
        self.fly += other.fly
        return self


# ---- humanoid ----------------------------------------------------------------------
def _sides(c):
    return (("R", -1.0), ("L", 1.0))


def walk_biped(P, c, t):
    """The march (Spear Band port). On foot: thighs swing +-26 deg with a sharp knee lift
    on the forward swing, the hips drop with the stride (feet stay on the ground) and bob,
    the hips twist and the shoulders counter-twist, free arms swing opposite the legs."""
    a = 2 * math.pi * ((t + c.get("phase", 0)) % 1.0)
    s, co = math.sin, math.cos
    mode = c["mode"]
    if mode == "ride":  # posting with the mount's 2-beat bounce, upper body lagging
        b = s(2 * a - 0.5)
        P.R("hips", x=2 * s(2 * a - 0.9), tr=(0, 0, 0.012 * b))
        P.R("spine", x=3 + 4 * s(2 * a - 1.3), z=-3 * s(a))
        P.R("head", x=-3 * s(2 * a - 1.9), z=2 * s(a))
        for side, o in _sides(c):
            busy = c["busy_" + side] or c.get("rein_" + side)
            P.R("upperarm." + side, x=(3 if busy else 6) * s(2 * a - 1.1))
            P.R("forearm." + side, x=-(4 if busy else 8) * max(0.0, s(2 * a - 1.4)))
        return
    if mode == "aboard":  # standing in a car / tower: knees soak up the bumps
        b = 0.5 + 0.5 * s(2 * a + 0.6)
        P.R("hips", tr=(0, 0, -0.016 * b))
        for side, o in _sides(c):
            P.R("thigh." + side, x=-10 * b)
            P.R("shin." + side, x=20 * b)
        P.R("spine", x=2 + 3 * s(2 * a - 0.4), z=-3 * s(a))
        P.R("head", x=-2 * s(2 * a - 1.0))
        for side, o in _sides(c):
            busy = c["busy_" + side]
            P.R("upperarm." + side, x=(2 if busy else 5) * s(2 * a - 0.8))
        return
    robe, kneel = c.get("robe"), c.get("kneel")
    A = 26.0 * (0.45 if robe else (0.3 if kneel else 1.0))
    K = 0.45 if robe else (0.3 if kneel else 1.0)
    drop = 0.0
    for side, ph in (("L", 0.0), ("R", math.pi)):
        sw, v = s(a + ph), co(a + ph)  # v > 0: this leg swinging forward (foot in the air)
        th = A * sw
        knee = K * (6 + 52 * max(0.0, v) ** 1.6 + 8 * max(0.0, -sw))
        P.R("thigh." + side, x=-(th + 10 * K * max(0.0, v)))
        P.R("shin." + side, x=knee)
        drop = max(drop, c["leg_len"] * (1 - co(math.radians(th))))
    bob = abs(s(a))
    P.R("hips", z=7 * K * s(a), tr=(0, 0, -drop * 0.85 - 0.0095 * K * bob))
    P.R("spine", x=5 + 1.5 * bob, z=-7 * K * s(a))
    P.R("head", x=-4 - 1.0 * bob, z=-1 * s(a))
    for side, o in _sides(c):
        sw = s(a) if side == "L" else -s(a)  # this arm swings back while its leg goes forward
        if c["busy_" + side]:  # held weapons stay steady (world-fixed) while the hand sways a little
            P.arm(side, dw=(0, 0.014 * sw, 0.008 * abs(sw)), turn=(3 * sw, 0, 0))
        else:
            P.R("upperarm." + side, x=24 * sw)
            P.R("forearm." + side, x=-(10 + 12 * max(0.0, -sw)))


def idle_biped(P, c, t):
    p = 2 * math.pi * ((t + c.get("phase", 0)) % 1.0)
    s = math.sin
    P.R("spine", x=-1.6 * s(p))
    P.R("head", x=1.4 * s(p), z=3 * s(p - 0.6) if c["mode"] != "ride" else 2 * s(p))
    P.R("upperarm.R", x=1.5 * s(p))
    P.R("upperarm.L", y=-2.0 * (0.5 + 0.5 * s(p)))
    P.R("forearm.L", x=-3 * s(p))
    if c["mode"] == "foot":
        P.R("hips", tr=(0, 0, -0.004 * (0.5 - 0.5 * math.cos(p))))


def coil(P, c, a=1.0):
    """Anticipation: weight back and down, hips and shoulders wound away from the target
    (right side back), head turned to keep the eyes on it, front foot light."""
    m = c["mode"]
    if m == "foot" and not c.get("kneel"):
        P.R("hips", z=-12 * a, tr=(0, 0.028 * a, -0.03 * a))
        P.R("thigh.L", x=-22 * a)
        P.R("shin.L", x=28 * a)
        P.R("thigh.R", x=10 * a)
        P.R("shin.R", x=20 * a)
    elif m == "foot":  # kneeling: just rock back
        P.R("hips", tr=(0, 0.015 * a, -0.01 * a))
    elif m == "aboard":
        P.R("hips", z=-8 * a, tr=(0, 0.015 * a, -0.012 * a))
        P.R("thigh.L", x=-8 * a); P.R("shin.L", x=16 * a)
        P.R("thigh.R", x=-8 * a); P.R("shin.R", x=16 * a)
    else:
        P.R("hips", tr=(0, 0.01 * a, 0))
    P.R("spine", x=-2 * a, z=-22 * a)
    P.R("head", x=-6 * a, z=20 * a)


def lunge(P, c, a=1.0, reach=1.0, twist=1.0):
    """Impact: step and drop into the strike, hips and shoulders whip round, the spine
    pitches over the front foot, the head stays up on the target."""
    m = c["mode"]
    if m == "foot" and not c.get("kneel"):
        P.R("hips", z=10 * a * twist, tr=(0, -0.08 * a * reach, -0.055 * a))
        P.R("thigh.L", x=-40 * a)
        P.R("shin.L", x=36 * a)
        P.R("thigh.R", x=26 * a)
        P.R("shin.R", x=6 * a)
    elif m == "foot":
        P.R("hips", tr=(0, -0.025 * a, -0.005 * a))
    elif m == "aboard":
        P.R("hips", z=8 * a * twist, tr=(0, -0.03 * a, -0.02 * a))
        P.R("thigh.L", x=-14 * a); P.R("shin.L", x=22 * a)
        P.R("thigh.R", x=4 * a); P.R("shin.R", x=14 * a)
    else:
        P.R("hips", tr=(0, -0.025 * a, -0.006 * a))
    P.R("spine", x=(20 if m != "ride" else 16) * a, z=18 * a * twist)
    P.R("head", x=-18 * a, z=-14 * a * twist)


def off_arm(c, cock, strike, follow=None, side="L"):
    """The other arm: a free arm reaches at the target in the wind-up and flings back for
    balance on the strike; a shield arm brings the shield up and forward."""
    if c.get("rein_" + side):  # a rider's rein hand: gives the horse its head on the strike, then takes up
        for P, w in ((strike, 1.0), (follow, 0.9)):
            if P is not None:
                P.arm(side, dw=(0, -0.04 * w, 0.01 * w))
        cock.arm(side, dw=(0, 0.02, 0.015))
        return
    for P, w in ((strike, 1.0), (follow, 0.9)):
        if P is None:
            continue
        if c["busy_" + side]:
            P.arm(side, dw=(0, -0.08 * w, 0.03 * w))
        else:
            P.R("upperarm." + side, x=26 * w, y=(-48 if side == "L" else 48) * w)
            P.R("forearm." + side, x=-24 * w)
    if c["busy_" + side]:
        cock.arm(side, dw=(0, -0.05, 0.05))
    else:
        cock.R("upperarm." + side, x=-55)
        cock.R("forearm." + side, x=-30)


def body_keys(c, cock, strike, follow=None, reach=1.0, twist=1.0, **kw):
    coil(cock, c)
    lunge(strike, c, reach=reach, twist=twist)
    if follow is not None:
        lunge(follow, c, 0.9, reach=reach, twist=twist)
    return std_keys(c, cock, strike, follow, **kw)


def attack_biped(c, t):
    fn = ATTACKS.get(c["attack"])
    if fn is None:
        raise KeyError(f"unknown attack style {c['attack']!r} (register it with @kit.attack)")
    keys = fn(c)
    fly = None
    if isinstance(keys, dict):
        keys, fly = keys["keys"], keys.get("fly")
    P = keyed(t, keys)
    if fly and c.get("proj_dir"):
        t0, dur, dist, arc = fly
        P = blend(P, P, 0.0)  # copy (keys are shared between frames)
        if t0 <= t < t0 + dur:
            P.fly.append({"bone": "proj", "t0": t0, "u": (t - t0) / dur, "dist": dist, "arc": arc,
                          "dir": tuple(c["proj_dir"])})
        elif t0 + dur <= t < 0.85:
            P.scale("proj", 0.0)
        elif 0.85 <= t < 1.0:
            P.scale("proj", ease((t - 0.85) / 0.15))
    return P


@part_anim("biped")
def biped_frame(c, clip, t):
    if clip == "Attack":
        P = attack_biped(c, t)
    else:
        P = Pose(c)
        (walk_biped if clip == "Walk" else idle_biped)(P, c, t)
    return solve(P, c["prefix"])


# ---- attack styles: fn(c) -> keys [(t, Pose[, easing])] (see std_keys / body_keys) -----
# Wrist targets are relative to the shoulder, written for the right hand (x<0 = outward);
# Pose.arm mirrors them for the left. Factions add styles with @kit.attack("name").
def _overhand(c):
    sh, el, wr = c["arms"]["R"]
    return wr[2] > sh[2] + 0.02


@attack("thrust")  # spear / pike stab: drawn back level at the shoulder, lunge, drive it home
def a_thrust(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    if _overhand(c):  # overhand (phalanx): cocked high behind the head, stab down over the shield
        P0.arm("R", wrist=(0.06, 0.07, 0.13), aim=(0.05, -1, -0.12), pole=(1, 0.4, -0.2))
        P1.arm("R", wrist=(0.0, -0.25, 0.05), aim=(0.03, -1, -0.28), pole=(1, 0.3, -0.4))
        P2.arm("R", wrist=(0.0, -0.24, 0.02), aim=(0.03, -1, -0.32), pole=(1, 0.3, -0.4))
    else:
        P0.arm("R", wrist=(0.07, 0.08, 0.0), aim=(0.06, -1, 0.1), pole=(1, 0.6, 0.2))
        P1.arm("R", wrist=(-0.02, -0.27, -0.02), aim=(0.02, -1, -0.08), pole=(1, 0.2, -0.3))
        P2.arm("R", wrist=(-0.02, -0.25, -0.05), aim=(0.02, -1, -0.12), pole=(1, 0.2, -0.3))
    off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2)


@attack("thrust_low")  # underhand stab from the hip, point rising
def a_thrust_low(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.05, 0.1, -0.2), aim=(0.02, -1, 0.12), pole=(1, 0.5, 0))
    P1.arm("R", wrist=(-0.02, -0.25, -0.1), aim=(0.02, -1, 0.3))
    P2.arm("R", wrist=(-0.02, -0.24, -0.07), aim=(0.02, -1, 0.34))
    off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2)


@attack("couch")  # lance: levelled under the arm, driven through and held (the charge)
def a_couch(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.03, 0.07, -0.13), aim=(0.06, -1, 0.06), pole=(1, 0.6, 0))
    P1.arm("R", wrist=(0.0, -0.2, -0.1), aim=(0.04, -1, -0.05), pole=(1, 0.6, 0))
    P2.arm("R", wrist=(0.0, -0.2, -0.11), aim=(0.04, -1, -0.06), pole=(1, 0.6, 0))
    off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2, reach=1.2, follow_t=0.76)


@attack("swing")  # sword / club / axe / mace: raised high behind, hacked down across the body
def a_swing(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.06, 0.13, 0.2), aim=(-0.1, 0.9, 0.2), pole=(1, 0.5, 0.4))
    P1.arm("R", wrist=(-0.07, -0.25, -0.05), aim=(0.3, -0.9, -0.3), pole=(1, 0.4, -0.2))
    P2.arm("R", wrist=(-0.12, -0.18, -0.18), aim=(0.45, -0.55, -0.7), pole=(1, 0.4, -0.2))
    off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2)


@attack("chop")  # two-handed overhead chop (great axe / maul): both arms up, straight down
def a_chop(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(-0.03, 0.03, 0.27), aim=(0, 0.6, 0.8), pole=(1, 0.5, 0))
    P1.arm("R", wrist=(-0.07, -0.25, -0.06), aim=(0.05, -0.8, -0.6), pole=(1, 0.3, -0.2))
    P2.arm("R", wrist=(-0.07, -0.2, -0.16), aim=(0.05, -0.5, -0.86), pole=(1, 0.3, -0.2))
    if not c["busy_L"]:
        P0.arm("L", wrist=(-0.04, 0.0, 0.25)); P1.arm("L", wrist=(-0.06, -0.24, -0.06))
        P2.arm("L", wrist=(-0.06, -0.19, -0.15))
    return body_keys(c, P0, P1, P2, twist=0.4)


@attack("punch")  # brawler: chamber the fist, step in with a straight right
def a_punch(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.02, 0.06, -0.08), pole=(1, 0.6, -0.3))
    P1.arm("R", wrist=(-0.07, -0.27, 0.02), pole=(1, 0.2, -0.6))
    P2.arm("R", wrist=(-0.06, -0.25, 0.0), pole=(1, 0.2, -0.6))
    P0.arm("L", wrist=(-0.05, -0.17, 0.05))
    P1.arm("L", wrist=(-0.02, -0.05, -0.04))
    P2.arm("L", wrist=(-0.02, -0.06, -0.03))
    return body_keys(c, P0, P1, P2)


def _proj_keys(c, keys, t_rel, dist, dur=0.2, arc=0.12):
    """Attack keys plus a projectile: the "proj" bone leaves the hand at t_rel and flies
    `dist` along the hand's line (arcing), is hidden while 'reloading' and grows back in
    the hand over the last 15% of the clip."""
    return {"keys": keys, "fly": (t_rel, dur, dist, arc)}


@attack("throw")  # javelin: drawn back past the ear, the off hand sighting, whipped through
def a_throw(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.06, 0.15, 0.1), aim=(0.0, -0.85, 0.5), pole=(1, 0.3, -0.5))
    P1.arm("R", wrist=(0.0, -0.22, 0.12), aim=(0.0, -1, 0.15), pole=(1, 0.0, -0.6))
    P2.arm("R", wrist=(-0.06, -0.2, -0.12), aim=(0.1, -0.8, -0.5), pole=(1, 0.3, -0.4))
    off_arm(c, P0, P1, P2)
    return _proj_keys(c, body_keys(c, P0, P1, P2), IMPACT - 0.03, 2.4)


@attack("sling")  # sling: whirled back overhead, whipped over the top, the stone flies
def a_sling(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.08, 0.1, 0.2), turn=(60, 0, 0), pole=(1, 0.4, -0.4))
    P1.arm("R", wrist=(0.0, -0.24, 0.1), turn=(-50, 0, 0), pole=(1, 0, -0.6))
    P2.arm("R", wrist=(-0.06, -0.19, -0.14), turn=(-90, 0, 0), pole=(1, 0.3, -0.4))
    off_arm(c, P0, P1, P2)
    return _proj_keys(c, body_keys(c, P0, P1, P2), IMPACT - 0.02, 2.6, arc=0.2)


@attack("shoot")  # bow: draw to the cheek, hold, loose (string hand snaps back), arrow flies
def a_shoot(c):
    d = Vector(c.get("proj_dir") or (0.3, -1, 0)).normalized()
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    up = Vector((0, 0, 1))
    P0.arm("R", dw=tuple(-d * 0.22 + up * 0.03), keep=False)
    P0.arm("L", dw=tuple(d * 0.02 + up * 0.01))
    P1.arm("R", dw=tuple(-d * 0.27 + up * 0.05 + d.cross(up) * -0.06), keep=False)
    P1.arm("L", dw=tuple(d * 0.01 + up * 0.03), turn=(-12, 0, 0))
    P2.arm("R", dw=tuple(-d * 0.25 + up * 0.02 + d.cross(up) * -0.07), keep=False)
    P2.arm("L", dw=tuple(up * 0.02))
    # archers barely step: lean back into the draw, rock forward on the loose
    P0.R("spine", x=-5, z=-6); P0.R("head", x=4, z=6)
    P1.R("spine", x=4, z=3); P1.R("head", x=-3)
    P2.R("spine", x=2, z=2)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.012, -0.012)); P0.R("thigh.R", x=8); P0.R("shin.R", x=14)
        P1.R("hips", tr=(0, -0.01, -0.006))
    keys = std_keys(c, P0, P1, P2, hold=0.08)
    return _proj_keys(c, keys, ANTIC + 0.08 + 0.01, 2.8, dur=0.18, arc=0.05)


@attack("drum")  # both sticks raised high, one big two-handed slam, the whole body drops into it
def a_drum(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, dw=(0, 0.06, 0.2), turn=(-65, 0, 0))
        P1.arm(s, dw=(0, -0.01, -0.012), turn=(12, 0, 0))
        P2.arm(s, dw=(0, 0.0, 0.03), turn=(-10, 0, 0))
    P0.R("spine", x=-8); P0.R("head", x=-10)
    P1.R("spine", x=10); P1.R("head", x=10)
    P2.R("spine", x=6); P2.R("head", x=4)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0, 0.01)); P1.R("hips", tr=(0, 0, -0.035))
        for s in "RL":
            P1.R("thigh." + s, x=-12); P1.R("shin." + s, x=24)
            P2.R("thigh." + s, x=-8); P2.R("shin." + s, x=16)
        P2.R("hips", tr=(0, 0, -0.024))
    return std_keys(c, P0, P1, P2)


@attack("horn")  # hunch and draw breath, then rear back and blast the horn skyward
def a_horn(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.R("spine", x=12); P0.R("head", x=10)
    P0.arm("R", dw=(0, -0.02, -0.05))
    P1.R("spine", x=-14); P1.R("head", x=-18)
    P1.arm("R", dw=(0, 0.0, 0.05))
    P2.R("spine", x=-12); P2.R("head", x=-16)
    P2.arm("R", dw=(0, 0.0, 0.05))
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.01, -0.02)); P0.R("thigh.L", x=-8); P0.R("shin.L", x=16)
        P1.R("hips", tr=(0, 0.0, 0.006))

    return std_keys(c, P0, P1, P2, follow_t=0.76)


@attack("wave")  # banner / standard: hauled back, then swept forward and dipped at the enemy
def a_wave(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", dw=(0, 0.05, 0.08), turn=(-14, 0, 0))
    P1.arm("R", dw=(0, -0.1, 0.06), turn=(26, 0, 0))
    P2.arm("R", dw=(0, -0.09, 0.03), turn=(22, 0, 0))
    off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2, reach=0.7, twist=0.5)


@attack("cast")  # staff: raised high with both hands, then thrust at the foe, free palm pushing
def a_cast(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", dw=(0, 0.04, 0.16))
    P1.arm("R", dw=(0, -0.13, 0.02), turn=(22, 0, 0))
    P2.arm("R", dw=(0, -0.12, 0.0), turn=(20, 0, 0))
    if not c["busy_L"]:
        P0.arm("L", wrist=(-0.06, 0.02, 0.2))
        P1.arm("L", wrist=(-0.04, -0.27, 0.06))
        P2.arm("L", wrist=(-0.04, -0.25, 0.04))
    P0.R("spine", x=-10); P0.R("head", x=-8)
    lunge(P1, c, 0.7, twist=0.3)
    lunge(P2, c, 0.6, twist=0.3)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.02, 0.0))
    return std_keys(c, P0, P1, P2, follow_t=0.7)


@attack("command")  # leader: weapon raised to rally, then swept forward to point the attack
def a_command(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.04, 0.02, 0.27), aim=(0.0, 0.1, 1), pole=(1, 0.4, 0))
    P1.arm("R", wrist=(0.0, -0.27, 0.06), aim=(0.0, -1, 0.15), pole=(1, 0.3, -0.3))
    P2.arm("R", wrist=(0.0, -0.26, 0.05), aim=(0.0, -1, 0.12), pole=(1, 0.3, -0.3))
    off_arm(c, P0, P1, P2)
    coil(P0, c, 0.6)
    lunge(P1, c, 0.7)
    lunge(P2, c, 0.65)
    P0.R("head", x=-8)
    return std_keys(c, P0, P1, P2, follow_t=0.7)


@attack("drive")  # charioteer: gather the reins, then snap them forward to whip the team on
def a_drive(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for sd in "RL":
        P0.arm(sd, dw=(0, 0.07, 0.07))
        P1.arm(sd, dw=(0, -0.08, -0.03))
        P2.arm(sd, dw=(0, -0.06, -0.02))
    P0.R("spine", x=-8); P0.R("head", x=-6)
    P1.R("spine", x=12); P1.R("head", x=-8)
    P2.R("spine", x=9); P2.R("head", x=-6)
    if c["mode"] != "ride":
        P0.R("hips", tr=(0, 0.01, -0.01))
        P1.R("hips", tr=(0, -0.02, -0.02))
        for sd in "RL":
            P1.R("thigh." + sd, x=-10); P1.R("shin." + sd, x=18)
    return std_keys(c, P0, P1, P2)


@attack("bash")  # shield bash: shield pulled in, then punched forward behind the shoulder
def a_bash(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("L", dw=(-0.02, 0.07, 0.0))
    P1.arm("L", dw=(0.02, -0.16, 0.02))
    P2.arm("L", dw=(0.02, -0.14, 0.01))
    P0.arm("R", dw=(0, 0.04, 0.03))
    coil(P0, c)
    lunge(P1, c, 1.0, twist=-0.6)
    lunge(P2, c, 0.9, twist=-0.6)
    return std_keys(c, P0, P1, P2)


# ---- quadrupeds ----------------------------------------------------------------------
@part_anim("quad")
def quad_frame(c, clip, t):
    P = Pose(c)
    a = 2 * math.pi * ((t + c.get("phase", 0)) % 1.0)
    s, co = math.sin, math.cos
    kind = c["beast"]
    bear, ele = kind == "bear", kind == "elephant"
    if clip == "Idle":
        P.R("body", tr=(0, 0, 0.004 * s(2 * a)))
        P.R("neck", x=3 * s(a))
        P.R("head", x=-4 * s(a), z=6 * s(a) if bear else 3 * s(a))
        P.R("tail", z=12 * s(a))
        if ele:
            for i in range(1, 5):
                P.R(f"trunk.{i}", x=3 * s(a + i * 0.7), z=5 * s(a - i * 0.6))
        return solve(P, c["prefix"])
    # gait (Walk, and under the attack of a mount / chariot team)
    amp = {"bear": 24, "elephant": 15, "camel": 26}.get(kind, 30)
    flex_f, flex_b = (26, -16) if ele else (52, -36)
    gait = clip == "Walk" or not (bear or ele)
    if gait:
        for n, ph in (("FL", 0), ("BR", 0), ("FR", math.pi), ("BL", math.pi)):
            v = co(a + ph)
            P.R("leg." + n, x=-amp * s(a + ph) - (8 if n[0] == "F" else 0) * max(0.0, v))
            P.R("leg." + n + ".low", x=(flex_f if n[0] == "F" else flex_b) * max(0.0, v) ** 1.5)
        if ele:  # heavy rolling gait, the trunk swinging behind the beat
            P.R("body", y=2.4 * s(a), x=1.2 * s(2 * a), tr=(0, 0, 0.022 * abs(co(a)) - 0.011))
            P.R("neck", x=-2.5 * s(2 * a - 0.7))
            P.R("head", x=2.5 * s(2 * a - 1.3), z=3 * s(a - 0.5))
            P.R("tail", z=12 * s(a - 1.2))
            for i in range(1, 5):
                P.R(f"trunk.{i}", x=-3 + 4 * s(2 * a - 0.6 - i * 0.5), z=7 * s(a - 0.8 - i * 0.5))
        elif bear:  # shoulder-rolling lope
            P.R("body", y=3 * s(a), x=1.5 * s(2 * a), tr=(0, 0, 0.02 * abs(co(a)) - 0.01))
            P.R("neck", x=-4 * s(2 * a - 0.8), z=4 * s(a - 0.6))
            P.R("head", x=4 * s(2 * a - 1.4), z=5 * s(a - 1.0))
            P.R("tail", z=10 * s(a - 1.2))
        else:  # horse / camel: two bounces a stride, neck nods behind the body, tail trails
            P.R("body", x=2.5 * s(2 * a), tr=(0, 0, 0.03 * abs(co(a)) - 0.015))
            P.R("neck", x=-7 * s(2 * a - 0.8))
            P.R("head", x=6 * s(2 * a - 1.4))
            P.R("tail", x=-18 + 12 * s(2 * a - 1.6), z=6 * s(a - 1.2))
    if clip == "Attack":
        w, k = beats(t)
        j = impact(t)
        if bear:  # rear up, then come down with a raking swipe and a lunging bite
            P.R("body", x=-34 * w + 6 * k, tr=(0, -0.09 * k, -0.02 * j))
            for n in ("BL", "BR"):
                P.R("leg." + n, x=34 * w - 6 * k)
                P.R("leg." + n + ".low", x=-10 * w)
            P.R("leg.FL", x=-70 * w - 10 * k)
            P.R("leg.FL.low", x=-30 * w + 30 * k)
            P.R("leg.FR", x=-45 * w + 20 * k)
            P.R("leg.FR.low", x=-35 * w)
            P.R("neck", x=24 * w + 14 * k, z=-8 * k)
            P.R("head", x=8 * w - 14 * k)
            P.R("tail", x=-10 * w)
        elif ele:  # rear with the trunk raised (trumpet), then stomp down and gore with the tusks
            P.R("body", x=-14 * w + 5 * k, tr=(0, -0.1 * k, -0.03 * j))
            for n in ("BL", "BR"):
                P.R("leg." + n, x=14 * w - 5 * k)
            P.R("leg.FL", x=-34 * w + 6 * k)
            P.R("leg.FL.low", x=40 * w)
            P.R("leg.FR", x=-20 * w + 6 * k)
            P.R("leg.FR.low", x=26 * w)
            P.R("neck", x=-6 * w + 8 * k)
            P.R("head", x=-18 * w + 22 * k)
            for i in range(1, 5):
                P.R(f"trunk.{i}", x=-(34 - i * 3) * w + (8 + i * 4) * k, z=4 * j)
            P.R("tail", z=20 * s(3 * a), x=-10 * w)
        else:  # mount / team surge: gather (rear a little), then lunge forward head-first
            P.R("body", x=-9 * w + 3 * k, tr=(0, -0.09 * k, -0.012 * j))
            for n in ("FL", "FR"):
                P.R("leg." + n, x=-26 * w - 10 * k)
                P.R("leg." + n + ".low", x=44 * w)
            for n in ("BL", "BR"):
                P.R("leg." + n, x=9 * w + 14 * k)
            P.R("neck", x=-12 * w + 14 * k)
            P.R("head", x=-6 * w + 6 * k)
            P.R("tail", x=-25 * k + 10 * w)
    return solve(P, c["prefix"])


# ---- chariot car + wheels --------------------------------------------------------------
@part_anim("wheels")
def wheels_frame(c, clip, t):
    P = Pose(c)
    if clip == "Walk":
        ang = 360.0 * 2 * t
    elif clip == "Attack":  # the surge: wheels keep turning, faster through the strike
        ang = 360.0 * (t + env(t, [(0, 0), (ANTIC, 0), (FOLLOW, 1, ease_out), (1, 1)]))
    else:
        return solve(P, "")
    for n in c["names"]:
        P.R(n, x=ang)
    return solve(P, "")


@part_anim("car")
def car_frame(c, clip, t):
    P = Pose(c)
    a = 2 * math.pi * t
    if clip == "Walk":
        P.R(c["name"], x=1.5 * math.sin(4 * a), tr=(0, 0, 0.01 * abs(math.sin(2 * a))))
    elif clip == "Attack":
        w, k = beats(t)
        P.R(c["name"], x=1.2 * math.sin(4 * a) - 2 * w + 2 * k,
            tr=(0, -0.07 * k, 0.008 * abs(math.sin(2 * a)) + 0.01 * impact(t)))
    return solve(P, "")


def unit_frame(k, clip, t):
    out = Deltas()
    for c in k.parts:
        out.merge(PART_ANIMS[c["kind"]](c, clip, t))
    return out


def bake_animations(arm, k):
    """Key every clip in CLIPS as its own action on an NLA track (exported as glTF clips).
    Projectiles ("fly") are solved in world space: they leave the hand at release and
    keep their own heading whatever the arm does next."""
    sc = bpy.context.scene
    sc.render.fps = 24
    ad = arm.animation_data_create()
    bones = arm.data.bones
    rest = {b.name: b.matrix_local.copy() for b in bones}
    parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
    order = []
    seen = set()

    def visit(n):
        if n in seen:
            return
        if parent[n]:
            visit(parent[n])
        seen.add(n)
        order.append(n)
    for b in bones:
        visit(b.name)

    def locals_of(deltas):
        L = {}
        for n in order:
            q, tr, s_ = deltas.get(n, (Quaternion(), Vector(), 1.0))
            h = rest[n].to_translation()
            L[n] = T(tr * k.s) @ T(h) @ q.to_matrix().to_4x4() @ Matrix.Scale(s_, 4) @ T(-h)
        return L

    def worlds(L):
        W = {}
        for n in order:
            W[n] = (W[parent[n]] @ L[n]) if parent[n] else L[n]
        return W

    scaled = {c["prefix"] + "proj" for c in k.parts if c["kind"] == "biped" and c.get("proj_dir")} | k.scaled
    for clip, n in CLIPS.items():
        act = bpy.data.actions.new(f"{arm.name}_{clip}")
        ad.action = act
        cache = {}
        for f in range(n + 1):
            t = f / n
            deltas = unit_frame(k, clip, t)
            L = locals_of(deltas)
            if deltas.fly:
                W = worlds(L)
                for fl in deltas.fly:
                    b = fl["bone"]
                    if b not in rest:
                        continue
                    if fl["t0"] not in cache:
                        cache[fl["t0"]] = worlds(locals_of(unit_frame(k, clip, fl["t0"])))
                    W0 = cache[fl["t0"]][b]
                    d0 = (W0.to_3x3() @ Vector(fl["dir"])).normalized()
                    u_ = fl["u"]
                    hz = Vector((d0.x, d0.y, 0))
                    if hz.length < 0.2:
                        hz = Vector((0, -1, 0))
                    dd = (d0 * 0.5 + hz.normalized() * 0.5).normalized()
                    off = dd * fl["dist"] * u_ + Vector((0, 0, fl["arc"] * 4 * u_ * (1 - u_) - 0.3 * u_ * u_))
                    vel = dd * fl["dist"] + Vector((0, 0, fl["arc"] * 4 * (1 - 2 * u_) - 0.6 * u_))
                    turn = d0.rotation_difference(vel.normalized()).to_matrix().to_4x4()
                    p0 = W0 @ rest[b].to_translation()
                    Wt = T(off * k.s) @ T(p0) @ turn @ T(-p0) @ W0
                    L[b] = W[parent[b]].inverted() @ Wt
            for pb in arm.pose.bones:
                Rm = rest[pb.name]
                basis = Rm.inverted() @ L[pb.name] @ Rm
                loc, rot, scl = basis.decompose()
                pb.rotation_mode = "QUATERNION"
                pb.location = loc
                pb.rotation_quaternion = rot
                pb.keyframe_insert("location", frame=f)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                if pb.name in scaled:
                    pb.scale = scl
                    pb.keyframe_insert("scale", frame=f)
        ad.action = None
        tr_ = ad.nla_tracks.new()
        tr_.name = clip
        tr_.strips.new(clip, 0, act)
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)


def mute_tracks(arm):
    if arm.animation_data:
        for tr_ in arm.animation_data.nla_tracks:
            tr_.mute = True


# --------------------------------------------------------------------------
# Blender object creation / export / preview
# --------------------------------------------------------------------------
def palette_materials(img):
    mats = []
    for name, emit in (("ArmyPalette", 0.0), ("ArmyGlow", 0.9)):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        if emit:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
        mats.append(mat)
    return mats


def make_unit(unit_id, k, mats):
    finish_reins(k)
    me = bpy.data.meshes.new(unit_id)
    me.from_pydata([tuple(v) for v in k.v], [], k.f)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new(name="UVMap")
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
        col = k.fc[p.index]
        p.material_index = 1 if col.startswith("glow_") else 0
        c = pal_uv(col)
        for li in p.loop_indices:
            uv.data[li].uv = c
    ob = bpy.data.objects.new(unit_id, me)
    bpy.context.scene.collection.objects.link(ob)

    arm_data = bpy.data.armatures.new(unit_id + "_rig")
    arm = bpy.data.objects.new(unit_id + "_rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    # parents first (a bone may be declared before its parent, e.g. the elephant trunk)
    names = {b[0] for b in k.bones}
    order, done, todo = [], set(), list(k.bones)
    while todo:
        rest = [b for b in todo if b[3] and b[3] not in done and b[3] in names]
        ready = [b for b in todo if b not in rest]
        assert ready, "bone parent cycle"
        order += ready
        done |= {b[0] for b in ready}
        todo = rest
    for name, h, t, parent in order:
        assert name not in eb, f"duplicate bone {name}"
        b = arm_data.edit_bones.new(name)
        b.head, b.tail = h, t
        if (b.tail - b.head).length < 1e-4:
            b.tail = b.head + Vector((0, 0, 0.05))
        if parent:
            b.parent = eb[parent]
        eb[name] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {}
    for i, b in enumerate(k.vb):
        groups.setdefault(b, []).append(i)
    for b, idx in groups.items():
        assert b in eb, f"geometry bound to missing bone {b}"
        ob.vertex_groups.new(name=b).add(idx, 1.0, "REPLACE")
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    bake_animations(arm, k)
    return arm, ob


def export_glb(arm, ob, path):
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_skins=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS", export_yup=True)


def set_render_engine(sc):
    """EEVEE where a GPU context exists (desktop Blender); Cycles on the CPU otherwise
    (headless servers without EGL abort in EEVEE). KIT_ENGINE=CYCLES|EEVEE forces one."""
    import ctypes.util
    want = os.environ.get("KIT_ENGINE", "").upper()
    if not want:
        want = "EEVEE" if (sys.platform != "linux" or ctypes.util.find_library("EGL")) else "CYCLES"
    if want == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = int(os.environ.get("KIT_SAMPLES", "24"))
        sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 3
    else:
        sc.render.engine = "BLENDER_EEVEE"


def render_lineup(path, units, x_end=None, res=(2400, 1000)):
    sc = bpy.context.scene
    sc.frame_set(0)
    width = (x_end if x_end is not None else units[-1][0].location.x + 0.5) + 0.3
    cx = width / 2 - 0.15
    bpy.ops.mesh.primitive_plane_add(size=80, location=(cx, 0, 0))
    g = bpy.context.object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.27, 0.21, 1)
    g.data.materials.append(gm)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    tallest = max([c.dimensions.z for a, _ in units for c in a.children] or [1.5])
    cam.data.ortho_scale = max(width * 1.02, tallest * 3.4, 3.0)
    cam.location = (cx, -9.0, 4.6 + tallest * 0.35)
    cam.rotation_euler = (Vector((cx, 0, tallest * 0.48)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.5
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.7, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.render.resolution_x, sc.render.resolution_y = res
    set_render_engine(sc)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
