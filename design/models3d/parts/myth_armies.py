"""The Age of Myth's enemy armies (campaign stages 32-41, art ids 101-110): beasts, fliers and monsters on the
kit's quadruped and humanoid, in the units' low-poly language. (The player's Age of Myth troops are parts/myth.py.)

  QUADS     myth_wolf, myth_boar, myth_cat, myth_goat, myth_stag, myth_drake (a winged drake), myth_wyrmling,
            myth_wyvern (a mount), myth_chimera
  builders  "myth_beast"     a beast on its own: u["beast"] = {"kind": ..., coat, mane}, extras per kind (tusks,
                             antlers, horns, wings, spines, fire glow, glowing eyes); u["wings"] = colour adds wings
            "myth_cavalry"   kit.cavalry on a myth mount (u["horse"]["kind"]), wings on a winged mount
            "myth_spirit"    a floating spirit or charm on the drone rig (wisps, binding obelisks, familiars):
                             u["spirit"] = "wisp" | "obelisk" | "flame"
  helpers   wings(k, ...)    a pair of membrane wings on a bone
Wings ride the body bone (they bob and pitch with the gait); flapping is left to the gait's bounce.
"""
import math

from mathutils import Vector as V

import kit
from parts import band_85_100 as b85

kit.PALETTE.update({
    "myth_wolf": "#7d7a74", "myth_wolf_dark": "#45423e", "myth_boar": "#6b4a36", "myth_boar_dark": "#3a281d",
    "myth_cat": "#c79a4d", "myth_cat_dark": "#6e4f21", "myth_goat": "#d8d0bf", "myth_goat_dark": "#8d8474",
    "myth_stag": "#9a6a40", "myth_stag_dark": "#523620", "myth_scale_red": "#b3402e", "myth_scale_red_dark": "#5c1d15",
    "myth_scale_green": "#4f8a4a", "myth_scale_green_dark": "#26452a", "myth_membrane": "#d77a58",
    "myth_membrane_dark": "#7a3a28", "myth_stone": "#8c8a86", "myth_stone_dark": "#4d4b48", "myth_rune": "#7fe3ff",
})
kit.SHADE.update({
    "myth_wolf": "myth_wolf_dark", "myth_wolf_dark": "black", "myth_boar": "myth_boar_dark", "myth_boar_dark": "black",
    "myth_cat": "myth_cat_dark", "myth_cat_dark": "black", "myth_goat": "myth_goat_dark", "myth_goat_dark": "black",
    "myth_stag": "myth_stag_dark", "myth_stag_dark": "black", "myth_scale_red": "myth_scale_red_dark",
    "myth_scale_red_dark": "black", "myth_scale_green": "myth_scale_green_dark", "myth_scale_green_dark": "black",
    "myth_membrane": "myth_membrane_dark", "myth_membrane_dark": "black", "myth_stone": "myth_stone_dark",
    "myth_stone_dark": "black", "myth_rune": "glow_cyan",
})

H = kit.QUADS["b85_hound"]
kit.QUADS.update({
    "myth_wolf": {**H, "coat": "myth_wolf", "mane": "myth_wolf_dark"},
    "myth_cat": {**H, "body": (0.2, 0.66, 0.17), "head_len": 0.2, "head_w": 0.15, "coat": "myth_cat",
                 "mane": "myth_cat_dark", "tail": ((0, 0.35, 0.39), (0, 0.62, 0.3)), "round_ears": True, "ears": False},
    "myth_boar": {**kit.QUADS["bear"], "body_c": (0, 0, 0.36), "body": (0.3, 0.62, 0.3),
                  "chest": ((0, -0.2, 0.4), (0.3, 0.22, 0.32)), "rump": ((0, 0.22, 0.36), (0.28, 0.2, 0.26)),
                  "hump": ((0, -0.1, 0.52), (0.22, 0.24, 0.1)), "hip_z": 0.3, "knee_z": 0.15, "leg_r": 0.055,
                  "neck": ((0, -0.3, 0.4), (0, -0.38, 0.4), 0.12, 0.11), "head_dir": (0, -1, -0.35), "head_len": 0.22,
                  "head_w": 0.17, "tail": ((0, 0.33, 0.42), (0, 0.38, 0.34)), "coat": "myth_boar",
                  "mane": "myth_boar_dark", "muzzle": "myth_boar_dark", "round_ears": False, "ears": True, "foot": "hoof"},
    "myth_goat": {**kit.QUADS["horse"], "body_c": (0, 0, 0.44), "body": (0.24, 0.52, 0.26), "hip_z": 0.38,
                  "knee_z": 0.19, "neck": ((0, -0.22, 0.52), (0, -0.34, 0.74), 0.08, 0.06), "head_len": 0.22,
                  "coat": "myth_goat", "mane": "myth_goat_dark", "mane_strip": False},
    "myth_stag": {**kit.QUADS["horse"], "body": (0.22, 0.6, 0.26), "leg_r": 0.045, "coat": "myth_stag",
                  "mane": "myth_stag_dark", "mane_strip": False, "tail": ((0, 0.33, 0.62), (0, 0.38, 0.52))},
    "myth_drake": {**kit.QUADS["bear"], "body_c": (0, 0, 0.42), "body": (0.3, 0.7, 0.26),
                   "chest": ((0, -0.24, 0.46), (0.3, 0.24, 0.3)), "rump": ((0, 0.26, 0.42), (0.28, 0.22, 0.26)),
                   "hump": None, "hip_z": 0.36, "knee_z": 0.18, "leg_r": 0.06, "foot": "paw",
                   "neck": ((0, -0.3, 0.5), (0, -0.48, 0.78), 0.11, 0.08), "head_dir": (0, -1, -0.2), "head_len": 0.28,
                   "head_w": 0.15, "tail": ((0, 0.36, 0.44), (0, 0.9, 0.3)), "coat": "myth_scale_red",
                   "mane": "myth_scale_red_dark", "muzzle": "myth_scale_red_dark", "round_ears": False, "teeth": True},
})
kit.QUADS["myth_wyrmling"] = {**kit.QUADS["myth_drake"], "coat": "myth_scale_green", "mane": "myth_scale_green_dark",
                              "muzzle": "myth_scale_green_dark"}
kit.QUADS["myth_wyvern"] = {**kit.QUADS["myth_drake"], "body_c": (0, 0, 0.56), "body": (0.3, 0.74, 0.3),
                            "hip_z": 0.48, "knee_z": 0.24, "neck": ((0, -0.32, 0.64), (0, -0.52, 0.92), 0.11, 0.08),
                            "coat": "myth_scale_green", "mane": "myth_scale_green_dark", "muzzle": "myth_scale_green_dark",
                            "seat_z": 0.74}
kit.QUADS["myth_chimera"] = {**kit.QUADS["bear"], "coat": "myth_cat", "mane": "myth_cat_dark", "muzzle": "myth_cat_dark",
                             "tail": ((0, 0.38, 0.55), (0, 0.7, 0.8))}
if kit.QUADS["myth_drake"].get("hump") is None:
    for _k in ("myth_drake", "myth_wyrmling", "myth_wyvern"):
        kit.QUADS[_k].pop("hump", None)

WINGED = {"myth_drake", "myth_wyrmling", "myth_wyvern", "myth_chimera"}


def wings(k, root, span, col, bone, rib=None, up=0.18, sweep=0.12):
    """Two membrane wings from root (the shoulders, body space): a bony leading edge and three fingers of skin."""
    rib = rib or kit.SHADE.get(col, col)
    for sx in (-1, 1):
        r0 = V(root) + V((sx * 0.08, 0, 0))
        tip = r0 + V((sx * span, sweep, up))
        elbow = r0 + V((sx * span * 0.45, -0.05, up * 0.9))
        k.cyl(r0, elbow, 0.025, 0.02, 5, rib, bone)
        k.cyl(elbow, tip, 0.02, 0.008, 5, rib, bone)
        for i, f in enumerate((0.0, 0.45, 0.8)):
            a = elbow.lerp(tip, f)
            b = r0 + V((sx * span * (0.2 + 0.32 * i), 0.18 + 0.1 * i, up * 0.1))
            k.add([r0, a, b], [[0, 1, 2], [0, 2, 1]], col, bone)
            k.add([a, elbow.lerp(tip, min(1.0, f + 0.45)), b], [[0, 1, 2], [0, 2, 1]], col, bone)


def _head_point(q):
    n1 = V(q["neck"][1])
    hd = V(q["head_dir"]).normalized()
    return n1 + hd * q["head_len"] * 0.45 + V((0, 0, 0.02)), hd


def _extras(k, kind, q, u, prefix=""):
    """Kind extras on a quadruped built with this prefix (body, neck and head bones)."""
    body, head = prefix + "body", prefix + "head"
    coat, dark = q["coat"], q.get("mane", kit.SHADE.get(q["coat"], q["coat"]))
    hc, hd = _head_point(q)
    g = u.get("glow", "glow_orange")
    if kind == "myth_boar":
        for sx in (-1, 1):
            k.leaf(hc + V((sx * 0.06, -0.08, -0.06)), (sx * 0.4, -0.6, 0.7), 0.1, 0.018, 0.012, "ivory", head)
        for i in range(5):
            k.box((0, -0.22 + i * 0.09, 0.53 - 0.01 * i), (0.03, 0.06, 0.07), dark, body, taper=(0.4, 0.5))
    elif kind == "myth_goat":
        for sx in (-1, 1):
            p = hc + V((sx * 0.04, 0.06, 0.08))
            k.cyl(p, p + V((sx * 0.05, 0.1, 0.06)), 0.025, 0.02, 5, "myth_goat_dark", head)
            k.cyl(p + V((sx * 0.05, 0.1, 0.06)), p + V((sx * 0.09, 0.12, -0.04)), 0.02, 0.006, 5, "myth_goat_dark", head)
    elif kind == "myth_stag":
        ant = u.get("antlers", "ivory")
        for sx in (-1, 1):
            p = hc + V((sx * 0.04, 0.05, 0.08))
            t = p + V((sx * 0.12, 0.06, 0.26))
            k.cyl(p, t, 0.016, 0.008, 5, ant, head)
            for f in (0.4, 0.75):
                a = p.lerp(t, f)
                k.cyl(a, a + V((sx * 0.02, -0.08, 0.08)), 0.01, 0.004, 4, ant, head)
    elif kind in ("myth_wolf", "myth_cat"):
        for sx in (-1, 1):
            k.box(hc + V((sx * 0.05, -0.03, 0.04)), (0.02, 0.022, 0.018), u.get("eyes", "glow_gold"), head)
            if kind == "myth_cat":
                k.leaf(hc + V((sx * 0.03, -0.08, -0.04)), (0, -0.2, -1), 0.09, 0.012, 0.008, "teeth", head)
    elif kind in ("myth_drake", "myth_wyrmling", "myth_wyvern"):
        for sx in (-1, 1):
            p = hc + V((sx * 0.04, 0.06, 0.06))
            k.cyl(p, p + V((sx * 0.03, 0.14, 0.08)), 0.02, 0.004, 5, "bone", head)
            k.box(hc + V((sx * 0.05, -0.04, 0.04)), (0.02, 0.022, 0.018), g, head)
        for i in range(6):
            k.box((0, -0.26 + i * 0.11, 0.57 - 0.012 * i), (0.02, 0.05, 0.07), dark, body, taper=(0.3, 0.4),
                  rot=(-30, 0, 0))
        if u.get("fire"):
            k.ico(hc + V((0, -0.14, -0.04)), (0.035, 0.05, 0.03), g, head)
    elif kind == "myth_chimera":
        for sx in (-1, 1):  # the goat's horns over the lion's mane, the serpent tail's head
            p = hc + V((sx * 0.06, 0.05, 0.1))
            k.cyl(p, p + V((sx * 0.06, 0.12, 0.1)), 0.025, 0.006, 5, "myth_goat_dark", head)
        k.ico(hc + V((0, 0.06, 0.0)), (0.2, 0.14, 0.18), "myth_cat_dark", head)
        t1 = V(q["tail"][1])
        k.ico(t1, (0.05, 0.07, 0.05), "myth_scale_green", prefix + "tail")
    if kind in WINGED and u.get("wings", True):
        wc = u.get("wing_color", "myth_membrane")
        span = {"myth_wyrmling": 0.42, "myth_drake": 0.6, "myth_wyvern": 0.78, "myth_chimera": 0.5}[kind]
        top = q["body_c"][2] + q["body"][2] / 2
        wings(k, (0, -0.16, top - 0.02), span, wc, body)


def beast_builder(u):
    """A myth beast on its own: the kit quadruped's gait and lunge, with its kind's extras."""
    k = b85._new_kit(u, default=u.get("default_scale", 1.0))
    spec = {**u["beast"]}
    q = {**kit.QUADS[spec["kind"]], **spec}
    kit.quadruped(k, spec, prefix="", parent="root", tack=u.get("tack", {"bridle": False}))
    _extras(k, spec["kind"], q, u)
    if u.get("boss"):
        kit.boss_ring(k, u)
    return k


def cavalry_builder(u):
    """A rider on a myth mount (wolf, goat, stag, wyvern): kit.cavalry, plus the mount's extras."""
    hs = {"kind": "myth_wolf", **u.get("horse", {})}
    u2 = {**u, "horse": hs}
    u2.setdefault("tack", {"saddle": u.get("saddle", "leather_dark"), "bridle": False})
    k = kit.cavalry(u2)
    q = {**kit.QUADS[hs["kind"]], **hs}
    _extras(k, hs["kind"], q, u, prefix="horse_")
    return k


def spirit_builder(u):
    """A floating spirit on the drone rig (hover bob and a pulse at the strike): a glowing wisp, a rune-carved binding
    obelisk, or a living flame."""
    style = u.get("spirit", "wisp")
    g = u.get("glow", "glow_cyan")
    if style == "obelisk":
        v = {**u, "drone_style": "relay_orb", "body": u.get("body", "myth_stone"), "body2": u.get("body2", "myth_stone_dark"),
             "glow": g}
    else:
        v = {**u, "drone_style": "relay_orb", "body": u.get("body", g), "body2": u.get("body2", g), "glow": g}
    k = b85.drone_builder(v)
    if style == "obelisk":
        # a tall carved stone on the orb's place: four tapering faces with a glowing rune band
        z = u.get("hover_z", 0.68)
        k.box((0, 0, z + 0.2), (0.18, 0.18, 0.5), "myth_stone", "body", taper=(0.5, 0.5))
        k.box((0, 0, z - 0.12), (0.16, 0.16, 0.2), "myth_stone_dark", "body", taper=(1.0, 1.0))
        for dz in (0.08, 0.28):
            k.box((0, 0, z + dz), (0.19, 0.19, 0.03), g, "body")
    return k


kit.BUILDERS.update({"myth_beast": beast_builder, "myth_cavalry": cavalry_builder, "myth_spirit": spirit_builder})
