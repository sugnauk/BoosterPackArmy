"""L7 Eastern Zhou Warbands: black/red lacquered lamellar, olive robes, bronze
helmets with red tassels, ge dagger-axes and ji halberds, taotie-faced shields.
Boss: Sun Tzu, strategist general with bamboo-slip scroll, jian and guan cap."""
import kit
from kit import Vector

PALETTE_EXTRA = {
    "zhou_lacquer": "#251b19", "zhou_lacquer_hi": "#4a3328",
    "zhou_red": "#a32b1f", "zhou_red_dark": "#5f1812",
    "zhou_olive": "#646140", "zhou_olive_dark": "#403f28",
    "zhou_robe": "#3f5a3a", "zhou_robe_dark": "#283a25",
    "zhou_bamboo": "#d0b06a", "zhou_bamboo_dark": "#a2843f",
}
SHADE_EXTRA = {"zhou_lacquer": "black", "zhou_lacquer_hi": "zhou_lacquer", "zhou_red": "zhou_red_dark",
               "zhou_red_dark": "black", "zhou_olive": "zhou_olive_dark", "zhou_olive_dark": "black",
               "zhou_robe": "zhou_robe_dark", "zhou_robe_dark": "black", "zhou_bamboo": "zhou_bamboo_dark"}

# overhand two-handed-style polearm thrust, free left hand forward on guard
kit.POSES["zhou_spear_level"] = {
    "lean": 7, "twist": -14, "head": (0, 0, 10),
    "elbow_R": (-0.25, 0.07, 0.70), "wrist_R": (-0.21, -0.02, 0.80),
    "elbow_L": (0.21, -0.09, 0.53), "wrist_L": (0.17, -0.21, 0.59),
    "spear_dir": (0.06, -1, -0.02), "spear_grip": 0.55,
    **kit.LUNGE,
}
# chariot ge-man: polearm held upright, ready to hook
kit.POSES["zhou_ge_ready"] = {
    "lean": 3, "twist": -8, "head": (0, 0, 6),
    "elbow_R": (-0.22, -0.02, 0.50), "wrist_R": (-0.21, -0.12, 0.44),
    "elbow_L": (0.21, -0.04, 0.50), "wrist_L": (0.16, -0.15, 0.46),
    "ge_dir": (0.03, -0.25, 1),
}
# Sun Tzu: points the army onward with the left hand, bamboo-slip treatise in the right,
# wide planted stance, head turned to the line of advance.
kit.POSES["zhou_suntzu_command"] = {
    "lean": 2, "twist": 10, "head": (-4, 0, 22),
    "elbow_L": (0.27, -0.06, 0.72), "wrist_L": (0.36, -0.14, 0.78),
    "elbow_R": (-0.21, 0.02, 0.50), "wrist_R": (-0.11, -0.11, 0.54),
    "knee_L": (0.12, -0.05, 0.22), "ankle_L": (0.14, -0.09, 0.055),
    "knee_R": (-0.11, 0.03, 0.22), "ankle_R": (-0.13, 0.06, 0.055),
}


@kit.helmet("zhou_helm")
def zhou_h_helm(k, u):
    """Bronze bowl helmet with lacquered lamellar curtain and red tassel."""
    M = u.get("helmet_color", "bronze")
    k.chamfer((0, 0.005, 0.93), (0.25, 0.245, 0.14), M, "head", bevel=0.42)
    k.box((0, 0.0, 0.865), (0.258, 0.252, 0.022), u.get("helmet_trim", "zhou_red"), "head")
    cur = u.get("curtain", "zhou_lacquer")
    for sx in (-1, 1):
        k.box((sx * 0.124, 0.035, 0.79), (0.026, 0.13, 0.13), cur, "head", taper=(1.1, 1))
        k.box((sx * 0.139, 0.035, 0.80), (0.004, 0.12, 0.008), "zhou_red", "head")
    k.box((0, 0.122, 0.785), (0.25, 0.03, 0.15), cur, "head", taper=(1, 1))
    for z in (0.75, 0.80):
        k.box((0, 0.138, z), (0.24, 0.004, 0.008), "zhou_red", "head")
    k.studs((0, 0.003, 0.865), (0, 0, 1), 0.131, 10, 0.008, "bronze_light", "head", start=200, arc=320)
    k.box((0, 0.0, 0.99), (0.026, 0.23, 0.016), u.get("helmet_trim", "zhou_red"), "head")      # crest ridge
    k.box((0, -0.128, 0.84), (0.02, 0.014, 0.06), M, "head", taper=(0.7, 1))                 # nasal
    k.cyl((0, 0, 0.99), (0, 0, 1.03), 0.022, 0.016, 6, M, "head")
    k.cyl((0, 0, 1.03), (0, 0.03, 1.1), 0.04, 0.0, 6, u.get("tassel", "zhou_red"), "head")


@kit.helmet("zhou_guan")
def zhou_h_guan(k, u):
    """Scholar-general's black guan cap over a topknot, gold band and hairpin."""
    c, t = u.get("helmet_color", "black"), u.get("helmet_trim", "gold")
    k.box((0, 0.015, 0.99), (0.1, 0.13, 0.035), t, "head")
    k.box((0, 0.015, 1.05), (0.085, 0.12, 0.09), c, "head", taper=(1, 1.3))
    k.cyl((-0.085, 0.015, 1.04), (0.085, 0.015, 1.04), 0.01, 0.01, 6, t, "head")
    for sx in (-1, 1):
        k.ico((sx * 0.088, 0.015, 1.04), 0.016, t, "head")
        k.box((sx * 0.116, -0.01, 0.85), (0.008, 0.012, 0.17), c, "head")   # chin cords


@kit.gear("zhou_band_tails", hands="")
def zhou_g_band_tails(k, J, u):
    c = u.get("band", "zhou_red")
    k.ico((0, 0.12, 0.92), 0.028, c, "head")
    for sx in (-1, 1):
        k.box((sx * 0.025, 0.15, 0.84), (0.028, 0.008, 0.15), c, "head", taper=(1.3, 1), rot=(25, 0, sx * 8))


def _ge_blade(k, b, d, length, bone):
    fwd = Vector((0, -1, 0))
    blade = fwd - d * fwd.dot(d)
    if blade.length < 0.1:
        blade = Vector((0, 0, 1)) - d * d.z
    blade.normalize()
    k.cyl(b - d * 0.03, b + d * 0.03, 0.019, 0.019, 6, "zhou_red", bone)           # lashing
    k.leaf(b - blade * 0.01, blade, length, 0.032, 0.008, "bronze_light", bone, mid=0.22, side=d)
    k.leaf(b, -blade, 0.055, 0.016, 0.006, "bronze", bone, mid=0.4, side=d)       # tang
    k.cyl(b - d * 0.035, b - d * 0.035 - blade * 0.02 + Vector((0, 0, -0.1)), 0.02, 0.006, 5, "zhou_red", bone)


@kit.gear("zhou_ge", hands="R")
def zhou_g_ge(k, J, u):
    """Dagger-axe: lacquered shaft, bronze blade at right angles, red tassel."""
    w = J["wrist_R"]
    d = Vector(u.get("ge_dir", (0.05, -0.4, 1))).normalized()
    L, g = u.get("ge_len", 0.85), u.get("ge_grip", 0.3)
    a, b = w - d * L * g, w + d * L * (1 - g)
    k.cyl(a, b, 0.012, 0.011, 6, u.get("shaft", "zhou_lacquer"), "hand.R")
    k.cyl(w - d * 0.05, w + d * 0.05, 0.016, 0.016, 6, "zhou_red", "hand.R")
    k.cyl(a, a - d * 0.05, 0.016, 0.006, 6, "bronze", "hand.R")
    k.cyl(b, b + d * 0.035, 0.014, 0.0, 6, "bronze", "hand.R")
    _ge_blade(k, b - d * 0.04, d, u.get("ge_blade", 0.2), "hand.R")


@kit.gear("zhou_ji", hands="R")
def zhou_g_ji(k, J, u):
    """Ji halberd: long spear with a ge blade lashed below the point."""
    kit.GEAR["spear"](k, J, u)
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.15), u.get("spear_grip", 0.4)
    _ge_blade(k, w + d * (L * (1 - g) - 0.02), d, 0.16, "hand.R")


@kit.gear("zhou_shield", hands="L")
def zhou_g_shield(k, J, u):
    """Rect lacquered shield with a red taotie mask."""
    u = {**u, "shield_shape": "rect", "emblem": None, "hide_spots": None}
    kit.GEAR["shield"](k, J, u)
    C, U, V, N = kit.shield_frame(J, u)
    F = C + N * 0.016
    ec, bone = u.get("emblem_color", "zhou_red"), "forearm.L"
    k.strip(F, U, V, N, (0, -0.1), (0, 0.06), 0.028, 0.012, ec, bone, lift=0.004)          # nose ridge
    for sx in (-1, 1):
        e = F + U * sx * 0.06 + V * 0.035
        k.cyl(e, e + N * 0.014, 0.03, 0.03, 8, ec, bone)
        k.cyl(e + N * 0.014, e + N * 0.02, 0.013, 0.013, 6, u.get("eye_color", "bronze_light"), bone)
        k.strip(F, U, V, N, (sx * 0.02, 0.085), (sx * 0.11, 0.1), 0.022, 0.012, ec, bone, lift=0.004)  # brows
        k.strip(F, U, V, N, (sx * 0.04, -0.07), (sx * 0.11, -0.11), 0.02, 0.012, ec, bone, lift=0.004)  # jaw curls
    k.cyl(F + V * -0.02, F + V * -0.02 + N * 0.03, 0.022, 0.01, 6, "bronze", bone)


@kit.gear("zhou_scroll", hands="R")
def zhou_g_scroll(k, J, u):
    """Bamboo-slip treatise held open in the right hand."""
    w = J["wrist_R"]
    M = kit.T(w + Vector((0.01, -0.05, 0.075))) @ kit.euler((-18, 0, 12))
    for i in range(7):
        x = -0.06 + i * 0.019
        k.box(None, (0.017, 0.01, 0.16), "zhou_bamboo" if i % 2 == 0 else "zhou_bamboo_dark", "hand.R",
              mat=M @ kit.T((x, 0, 0)))
        if i % 2 == 0:
            k.box(None, (0.004, 0.004, 0.09), "black", "hand.R", mat=M @ kit.T((x, -0.006, 0.01)))  # characters
    for z in (-0.05, 0.05):
        k.box(None, (0.15, 0.014, 0.008), "zhou_red", "hand.R", mat=M @ kit.T((0.0, 0, z)))
    k.cyl(M @ Vector((0.078, 0.0, -0.085)), M @ Vector((0.078, 0.0, 0.085)), 0.026, 0.026, 8,
          "zhou_bamboo_dark", "hand.R")


@kit.gear("zhou_jian_belt", hands="")
def zhou_g_jian_belt(k, J, u):
    """Sheathed bronze jian hanging at the left hip."""
    h = Vector((0.16, -0.07, 0.5))
    d = Vector((0.12, 0.55, -1)).normalized()
    t = u.get("boss_trim", "gold")
    k.beam(h + d * 0.02, h + d * 0.4, 0.036, 0.016, "zhou_lacquer", "hips")
    k.beam(h + d * 0.36, h + d * 0.42, 0.04, 0.02, t, "hips")
    k.box(h, (0.07, 0.03, 0.022), t, "hips", rot=(-28, 0, 6))
    k.cyl(h, h - d * 0.1, 0.014, 0.014, 6, "zhou_red", "hips")
    k.ico(h - d * 0.11, 0.022, t, "hips")
    k.cyl(h - d * 0.09, h - d * 0.09 + Vector((0.0, -0.01, -0.12)), 0.012, 0.004, 4, "zhou_red", "hips")


@kit.gear("zhou_wide_sleeves", hands="")
def zhou_g_wide_sleeves(k, J, u):
    c = u.get("sleeve", "zhou_robe")
    for s in "RL":
        w, e = J["wrist_" + s], J["elbow_" + s]
        d = (w - e).normalized()
        k.cyl(w - d * 0.08, w - d * 0.01, 0.042, 0.064, 8, c, "forearm." + s)
        k.cyl(w - d * 0.014, w - d * 0.002, 0.066, 0.066, 8, u.get("cuff", "gold"), "forearm." + s)
    w, e = J["wrist_L"], J["elbow_L"]  # pointing index finger
    d = (w - e).normalized()
    k.box(None, (0.02, 0.02, 0.065), u["skin"], "hand.L", mat=kit.T(w + d * 0.08) @ kit.frame(d))


FACTION = {
    "id": "eastern_zhou_warbands", "level": 7, "age": 1, "name": "Eastern Zhou Warbands",
    "style": {"skin": "skin", "hair": "hair_black", "torso": "zhou_lacquer", "torso_hi": "zhou_red",
              "torso_detail": "scale", "torso_trim": "zhou_red", "kilt": "zhou_olive", "hem": "zhou_red",
              "sleeve": "zhou_olive", "forearm": "zhou_olive", "belt": "zhou_lacquer", "buckle": "bronze_light",
              "boots": "zhou_lacquer", "flag": "zhou_red", "shaft": "zhou_lacquer", "spear_tip": "bronze_light",
              "shield_field": "zhou_lacquer", "shield_rim": "zhou_red", "emblem": None, "hair_style": "topknot"},
    "units": {
        "shield_infantry": {"role": "Shield infantry", "pose": "sword_ready", "helmet": "zhou_helm",
                            "pauldrons": "zhou_lacquer", "shield_r": 0.21, "ge_dir": (0.08, -0.5, 1),
                            "attack": "swing", "busy_L": True, "gear": ["zhou_ge", "zhou_shield"]},
        "long_spear_line": {"role": "Spear infantry", "pose": "zhou_spear_level", "helmet": "zhou_helm",
                            "spear_len": 1.6, "attack": "thrust", "gear": ["zhou_ji"]},
        "composite_bowmen": {"role": "Ranged infantry", "pose": "bow", "helmet": "zhou_helm",
                             "helmet_color": "zhou_lacquer_hi", "torso": "zhou_olive", "torso_detail": "tunic",
                             "torso_trim": None, "strap": "zhou_red", "bow": "zhou_lacquer", "bow_tips": "zhou_red",
                             "quiver_color": "zhou_lacquer", "fletch": "zhou_red", "bracers": "zhou_red",
                             "gear": ["bow", "quiver"]},
        "signal_drummers": {"role": "Signal support", "pose": "drum", "helmet": "band", "band": "zhou_red",
                            "torso": "zhou_olive", "torso_detail": "tunic", "torso_trim": None, "strap": "zhou_red",
                            "drum_body": "zhou_red", "gear": ["drum", "zhou_band_tails"]},
        "chariot_scouts": {"role": "Chariot", "type": "chariot", "chariot_color": "zhou_lacquer",
                           "chariot_trim": "bronze", "chariot_emblem": "zhou_red", "spokes": 14, "plume": "zhou_red",
                           "horse": {"coat": "horse_bay", "mane": "black"},
                           "crew": [{"pose": "drive", "helmet": "zhou_helm", "at": (-0.12, 0.2)},
                                    {"pose": "zhou_ge_ready", "helmet": "zhou_helm", "ge_len": 1.3,
                                     "ge_grip": 0.35, "attack": "thrust", "at": (0.13, 0.25),
                                     "gear": ["zhou_ge"]}]},
        "war_banner": {"role": "Signal support", "pose": "banner", "helmet": "band", "band": "zhou_red",
                       "torso": "zhou_olive", "torso_detail": "tunic", "torso_trim": None,
                       "flag_emblem": "plume_white", "gear": ["banner", "zhou_band_tails"]},
        "sun_tzu": {"role": "Featured boss", "name": "Sun Tzu", "boss": True, "pose": "zhou_suntzu_command",
                    "attack": "command", "helmet": "zhou_guan", "hair_under": True, "beard": "hair_black",
                    "torso": "zhou_lacquer", "torso_hi": "gold", "torso_trim": "gold", "belt": "gold",
                    "buckle": "zhou_red", "kilt": "zhou_robe", "long_robe": "zhou_robe", "hem": "gold",
                    "sleeve": "zhou_robe", "forearm": "zhou_robe", "cape": "zhou_red", "clasp": "gold",
                    "collar": None, "pauldrons": "gold", "boss_banner": "zhou_red", "boss_banner2": "zhou_lacquer",
                    "boss_trim": "bronze_light", "boss_emblem": "bars", "boss_emblem_color": "gold",
                    "glow": "glow_teal", "glow2": "glow_cyan", "boss_ring": "runes", "boss_base": "zhou_lacquer",
                    "boss_banner_style": "streamer", "boss_banner_offset": (0.17, 0.04, -0.02), "busy_R": True,
                    "gear": ["zhou_scroll", "zhou_jian_belt", "zhou_wide_sleeves"]},
    },
}
