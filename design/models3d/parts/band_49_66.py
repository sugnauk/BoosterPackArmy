"""Gunpowder-age parts (levels 49-66: the Aztecs and conquistadors, Ottomans, Elizabethans,
Sengoku Japan, Joseon Korea, pirates, the Prussian / American / Napoleonic armies, the Zulu).

Firearms (both hands, "LR"):
  b49_musket   gun_style matchlock | flintlock | rifle | arquebus | blunderbuss, gun_len (0.58),
               bayonet (bool), stock / barrel / furniture colours. Rest pose b49_port (held at the
               ready), b49_charge (levelled at the waist, bayonet first) or b49_shoulder (upright).
               Attacks: b49_fire (cheek to the stock, fire, recoil; default) or b49_bayonet.
  b49_pistol   flintlock pistol in the right hand (attack b49_pistol).
  Muzzle flash and smoke are bones scaled from 0 (they are modelled at 2 % and popped to full
  size at the shot by the "b49_muzzle" part), so rest-pose renders show no flash.
Melee: b49_sword (blade_style katana | kilij | sabre | cutlass | rapier | broadsword),
  b49_polearm (pole_style bill | halberd | naginata | yari | woldo | trident | spontoon | pike),
  b49_macuahuitl, b49_grenade (thrown, attack "throw"), b49_linstock, b49_rammer,
  b49_mace (drum major's staff), b49_fan (war fan), b49_cross_staff, b49_telescope, b49_flag
  (flag_style cross | saltire | quartered | tricolour | plain | pennant | stripes), b49_conch.
Shields: b49_buckler, b49_chimalli (feather-fringed), b49_isihlangu (Zulu cowhide + stick),
  b49_tate (Japanese standing shield).
Worn: b49_coat (tail coat: coat, facing, turnback, lapels, buttons, epaulettes, wings),
  b49_crossbelts, b49_bandolier, b49_cuirass, b49_ruff, b49_sash, b49_farthingale,
  b49_samurai (sode + kusazuri), b49_do (ashigaru breastplate with mon), b49_sashimono,
  b49_tartan (kilt sett + sporran + plaid), b49_zulu_regalia (cow-tails, aprons),
  b49_feather_suit, b49_quilted, b49_pistol_brace (pistols slung on a sash), b49_powder_horn,
  b49_knapsack, b49_pelisse, b49_beard_fuses, b49_jolly_roger, b49_gorget, b49_kanmuri.
Drums: b49_drum (drum_style side | taiko | huehuetl | buk | davul | zulu).
Helmets / hats: b49_morion, b49_cabasset, b49_eagle, b49_jaguar, b49_quetzal, b49_bork,
  b49_turban, b49_turban_helm, b49_flatcap, b49_jingasa, b49_kabuto, b49_hachimaki,
  b49_jeonrip, b49_korean_helm, b49_tricorn, b49_bicorne, b49_mitre, b49_bearskin, b49_shako,
  b49_tarleton, b49_cuirassier, b49_papakha, b49_bonnet, b49_bandana, b49_roundhat,
  b49_stocking, b49_slouch, b49_busby, b49_zulu_band, b49_tonsure, b49_mehter, b49_fur_hat.
Emblems: b49_aoi, b49_mokko, b49_fret, b49_taegeuk, b49_heron, b49_crescent.
Builder: "b49_cannon" (cannon_style field | naval | bombard | korean | carronade, with a crew
  list of humanoid dicts), animated with parts/anim_vehicles.wheeled_gun; crew attack
  b49_linstock.
"""
import math
from mathutils import Vector, Matrix, Quaternion
import kit
from kit import Pose, shade, std_keys, body_keys, ANTIC, IMPACT, FOLLOW, env, ease_out
from parts import anim_vehicles as av

PALETTE_EXTRA = {
    "b49_smoke": "#dcd8cf", "b49_smoke_dark": "#aaa59b",
    "b49_steel": "#bcc4cc", "b49_steel_dark": "#7d858d",
    "b49_brass": "#d8ad3e", "b49_brass_dark": "#9a7424",
    "b49_belt": "#f2eee3", "b49_belt_dark": "#c9c2b0",
    "b49_navy": "#1f2d55", "b49_navy_dark": "#121a33",
    "b49_redcoat": "#b8261e", "b49_redcoat_dark": "#78150f",
    "b49_buff": "#d8be86", "b49_buff_dark": "#a88e58",
    "b49_quetzal": "#16a36e", "b49_quetzal_dark": "#0d6a46",
    "b49_jade": "#3fc49a", "b49_jade_dark": "#22805f",
    "b49_obsidian": "#2b2733", "b49_jaguar": "#dca63c", "b49_jaguar_dark": "#a4741f",
    "b49_spot": "#33241a", "b49_lacquer": "#2a2423", "b49_lacquer_red": "#9c2a20",
    "b49_cowhide": "#efe9dc", "b49_cowhide_brown": "#7b4a2b",
    "b49_fur_black": "#1b1817", "b49_fur_brown": "#5a3d27",
    "b49_feather_white": "#f6f2e8", "b49_scarlet": "#d4302a",
    "b49_chestnut": "#9a5a2e", "b49_chestnut_dark": "#5f3418",
    "b49_green_dark": "#24452a", "b49_rifle_green": "#2d4a32",
    "b49_skin_dark": "#6b4128", "b49_skin_dark2": "#4f2f1c",
    "b49_skin_pale": "#e0b08a",
}
SHADE_EXTRA = {
    "b49_smoke": "b49_smoke_dark", "b49_smoke_dark": "stone", "b49_steel": "b49_steel_dark",
    "b49_steel_dark": "iron_dark", "b49_brass": "b49_brass_dark", "b49_brass_dark": "bronze_dark",
    "b49_belt": "b49_belt_dark", "b49_belt_dark": "linen_dark", "b49_navy": "b49_navy_dark",
    "b49_navy_dark": "black", "b49_redcoat": "b49_redcoat_dark", "b49_redcoat_dark": "black",
    "b49_buff": "b49_buff_dark", "b49_buff_dark": "leather", "b49_quetzal": "b49_quetzal_dark",
    "b49_quetzal_dark": "black", "b49_jade": "b49_jade_dark", "b49_jade_dark": "b49_quetzal_dark",
    "b49_obsidian": "black", "b49_jaguar": "b49_jaguar_dark", "b49_jaguar_dark": "leather",
    "b49_spot": "black", "b49_lacquer": "black", "b49_lacquer_red": "red_dark",
    "b49_cowhide": "linen", "b49_cowhide_brown": "leather_dark", "b49_fur_black": "black",
    "b49_fur_brown": "leather_dark", "b49_feather_white": "plume_cream", "b49_scarlet": "red",
    "b49_chestnut": "b49_chestnut_dark", "b49_chestnut_dark": "black", "b49_green_dark": "black",
    "b49_rifle_green": "b49_green_dark", "b49_skin_dark": "b49_skin_dark2", "b49_skin_dark2": "eye",
    "b49_skin_pale": "skin",
}

FX = 0.02  # muzzle flash / smoke geometry is modelled at this fraction and popped by scale


def V(*a):
    return Vector(a)


def _up_of(d):
    d = Vector(d).normalized()
    u = Vector((0, 0, 1)) - d * d.z
    if u.length < 1e-3:
        u = Vector((0, 1, 0))
    return u.normalized()


def _shrink(k, n0, head_unit):
    """Scale vertices added since n0 towards head_unit (unit space * k.s) by FX."""
    h = head_unit
    for i in range(n0, len(k.v)):
        k.v[i] = h + (k.v[i] - h) * FX


def _fx_bones(k, u, M, d, parent, flash=True, smoke=True, size=1.0):
    """Muzzle flash + smoke bones at point M (body space of the parent bone), pointing d."""
    M, d = Vector(M), Vector(d).normalized()
    xf = k.xf.get(k.full(parent))
    names = []
    for nm, on in (("flash", flash), ("smoke", smoke)):
        if not on:
            continue
        b = u.get("_fx_prefix", "") + nm
        if xf is not None:
            k.xf[k.full(b)] = xf
        hd = M + d * (0.0 if nm == "flash" else 0.05)
        head_unit = (xf @ hd if xf is not None else hd) * k.s
        n0 = len(k.v)
        if nm == "flash":
            k.leaf(hd, d, 0.17 * size, 0.06 * size, 0.05 * size, "glow_orange", b, mid=0.3)
            k.ico(hd + d * 0.03 * size, 0.05 * size, "glow_gold", b)
            side = d.cross(Vector((0, 0, 1)))
            if side.length < 0.1:
                side = Vector((1, 0, 0))
            side.normalize()
            for sg in (-1, 1):
                k.leaf(hd, (d + side * sg * 0.9).normalized(), 0.08 * size, 0.025 * size, 0.02 * size,
                       "glow_amber", b)
        else:
            for o, r, c in ((V(0, 0, 0), 0.07, "b49_smoke"), (d * 0.08 + V(0, 0, 0.03), 0.06, "b49_smoke_dark"),
                            (d * 0.03 + V(0.04, 0, 0.05), 0.05, "b49_smoke")):
                k.ico(hd + o * size, r * size, c, b)
        _shrink(k, n0, head_unit)
        if "_extra_bones" in u:
            u["_extra_bones"].append((b, hd, hd + d * 0.05, parent))
        else:
            k.bone(b, hd, hd + d * 0.05, parent)
        k.scaled.add(k.full(b))
        names.append(b)
    k.parts.append({"kind": "b49_muzzle", "prefix": k.prefix,
                    "flash": names[0] if flash else None, "smoke": names[-1] if smoke else None,
                    "t0": u.get("_fx_t0", IMPACT), "drift": tuple(d)})


@kit.part_anim("b49_muzzle")
def _muzzle_frame(c, clip, t):
    P = Pose(c)
    f, s = c.get("flash"), c.get("smoke")
    if clip != "Attack":
        if f:
            P.scale(f, 0.0)
        if s:
            P.scale(s, 0.0)
        return kit.solve(P, c["prefix"])
    t0 = c["t0"]
    if f:
        P.scale(f, max(0.0, env(t, [(0, 0), (t0 - 0.004, 0), (t0 + 0.012, 1.25 / FX, ease_out), (t0 + 0.07, 0)])))
    if s:
        g = env(t, [(0, 0), (t0, 0), (t0 + 0.05, 0.7 / FX, ease_out), (0.72, 1.15 / FX), (0.84, 0)])
        P.scale(s, max(0.0, g))
        u_ = max(0.0, min(1.0, (t - t0) / (1 - t0)))
        d = Vector(c["drift"])
        P.R(s, tr=tuple(d * 0.12 * u_ + Vector((0, 0, 0.1 * u_))))
    return kit.solve(P, c["prefix"])


# ---------------------------------------------------------------------------------
# poses (generated: the elbow solved for natural arm lengths)
# ---------------------------------------------------------------------------------
L_UP, L_FORE = 0.152, 0.145


def _elbow(sh, wr, side):
    o = -1 if side == "R" else 1
    return tuple(kit.leg_ik(Vector(sh), Vector(wr), L_UP, L_FORE, bend=(o * 0.8, 0.5, -0.6)))


def _gun_pose(wr_R, d, gap, extra=None, twist=0.0):
    """Two-handed long-gun pose: right hand at wr_R (body space), gun along d, the left hand
    `gap` further along the gun."""
    wr_R, d = Vector(wr_R), Vector(d).normalized()
    wl = wr_R + d * gap
    P = {"ge_dir": tuple(d), "gun_gap": gap, "twist": twist,
         "wrist_R": tuple(wr_R), "elbow_R": _elbow(kit.BASE_JOINTS["shoulder_R"], wr_R, "R"),
         "wrist_L": tuple(wl), "elbow_L": _elbow(kit.BASE_JOINTS["shoulder_L"], wl, "L")}
    P.update(extra or {})
    return P


def _rotz(v, deg):
    a = math.radians(deg)
    return Vector((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2]))


# held at the ready, muzzle up across the chest
kit.POSES["b49_port"] = _gun_pose((-0.05, -0.13, 0.45), (0.18, -0.55, 0.82), 0.16,
                                  {"knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)})
# shouldered (march / sentry): butt at the hip, muzzle straight up by the right shoulder
kit.POSES["b49_shoulder"] = _gun_pose((-0.17, -0.06, 0.44), (-0.02, 0.06, 1), 0.14)
# bayonet levelled at the waist, bladed stance (left shoulder forward)
_TW = -30
kit.POSES["b49_charge"] = _gun_pose(_rotz((-0.02, -0.12, 0.5), -_TW), _rotz((0, -1, 0.14), -_TW), 0.15,
                                    {"lean": 6, "head": (0, 0, 26), **kit.LUNGE}, twist=_TW)
# pistol levelled at arm's length
kit.POSES["b49_pistol"] = {"lean": 2, "twist": -8, "head": (0, 0, 6),
                           "elbow_R": (-0.2, -0.13, 0.62), "wrist_R": (-0.17, -0.27, 0.64),
                           "ge_dir": (0, -1, 0.15),
                           "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
kit.POSES["b49_pistol_low"] = {"lean": 3, "twist": -6, "head": (0, 0, 4),
                               "elbow_R": (-0.21, -0.04, 0.5), "wrist_R": (-0.18, -0.15, 0.45),
                               "ge_dir": (0, -1, 0.35),
                               "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
# gunner with a linstock held upright beside him
kit.POSES["b49_gunner"] = {"lean": 2, "head": (0, 0, -8),
                           "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.1, 0.55),
                           "knee_R": (-0.11, 0.0, 0.22), "ankle_R": (-0.125, 0.02, 0.055)}
# staff / mace held upright (officers, chaplains, drum majors)
kit.POSES["b49_staff"] = {"lean": -2, "head": (-4, 0, 0),
                          "elbow_R": (-0.22, -0.04, 0.52), "wrist_R": (-0.2, -0.12, 0.58),
                          "elbow_L": (0.21, 0.0, 0.5), "wrist_L": (0.2, -0.05, 0.38)}
# hands on the hips (commander / boatswain)
kit.POSES["b49_akimbo"] = {"lean": -2, "head": (-4, 0, -10),
                           "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.1, 0.55),
                           "elbow_L": (0.25, 0.04, 0.53), "wrist_L": (0.15, 0.0, 0.45),
                           "knee_R": (-0.11, -0.01, 0.22), "ankle_R": (-0.125, 0.0, 0.055),
                           "knee_L": (0.11, -0.01, 0.22), "ankle_L": (0.125, 0.0, 0.055)}
# conch / bugle at the lips
kit.POSES["b49_blow"] = {"lean": -4, "head": (-10, 0, 0),
                         "elbow_R": (-0.19, -0.1, 0.6), "wrist_R": (-0.06, -0.16, 0.72),
                         "elbow_L": (0.2, -0.02, 0.5), "wrist_L": (0.21, -0.06, 0.38)}
# naginata / two-handed polearm held diagonally
kit.POSES["b49_polearm2"] = {"lean": 4, "twist": -10, "head": (0, 0, 8),
                             "elbow_R": (-0.21, 0.03, 0.5), "wrist_R": (-0.15, -0.06, 0.44),
                             "elbow_L": (0.16, -0.1, 0.55), "wrist_L": (0.05, -0.2, 0.6),
                             "spear_dir": (0.25, -0.6, 0.76), "spear_grip": 0.25,
                             "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
# two-handed sword (katana) held up in front (seigan / hasso)
kit.POSES["b49_katana"] = {"lean": 4, "twist": -6, "head": (0, 0, 4),
                           "elbow_R": (-0.2, -0.08, 0.52), "wrist_R": (-0.08, -0.2, 0.55),
                           "elbow_L": (0.17, -0.09, 0.5), "wrist_L": (0.0, -0.2, 0.5),
                           "sword_dir": (0.05, -0.55, 0.85),
                           "knee_L": (0.10, -0.07, 0.22), "ankle_L": (0.11, -0.10, 0.055),
                           "knee_R": (-0.10, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055)}


# ---------------------------------------------------------------------------------
# attacks
# ---------------------------------------------------------------------------------
def _frame_turn(d0, aim):
    """Euler (deg, XYZ) rotating the gun frame (d0, up) onto (aim, up): no roll."""
    d0, a = Vector(d0).normalized(), Vector(aim).normalized()
    B0 = Matrix((d0, _up_of(d0), d0.cross(_up_of(d0)))).transposed()
    B1 = Matrix((a, _up_of(a), a.cross(_up_of(a)))).transposed()
    e = (B1 @ B0.transposed()).to_euler("XYZ")
    return tuple(math.degrees(x) for x in e)


def _gun_hands(P, c, wr_world, aim, spine=(0, 0, 0), hips_tr=(0, 0, 0), gap=None):
    """Place both hands on a long gun: right hand at wr_world (unit space), gun along aim,
    the left hand `gap` further along. spine = the spine rotation this pose adds (deg)."""
    shR, _, _ = (Vector(v) for v in c["arms"]["R"])
    shL, _, wl0 = (Vector(v) for v in c["arms"]["L"])
    gap = c.get("gun_gap", 0.15) if gap is None else gap
    piv = (shR + shL) / 2 - Vector((0, 0, 0.15))
    Ri = kit._q(*spine).to_matrix().inverted()
    aim = Vector(aim).normalized()
    to_local = lambda p: piv + Ri @ (Vector(p) - piv - Vector(hips_tr))
    wR = to_local(wr_world)
    wL = to_local(Vector(wr_world) + aim * gap)
    turn = _frame_turn(c["grip"]["R"], aim)
    offR = wR - shR
    P.arm("R", wrist=(-offR.x, offR.y, offR.z), turn=turn, pole=(1, 0.6, -0.4))
    P.arm("L", dw=tuple(wL - wl0), pole=(1, 0.0, -0.8))
    return P


@kit.attack("b49_fire")
def a_fire(c):
    """Musket volley: bring the stock to the cheek and take aim (cock), fire (the gun kicks
    back and up, shoulders rock back), hold the smoke, then back to the ready."""
    shR, shL = Vector(c["arms"]["R"][0]), Vector(c["arms"]["L"][0])
    C0 = (shR + shL) / 2
    tw = -32
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    base = C0 + Vector((-0.06, -0.13, 0.0))
    foot = c["mode"] == "foot" and not c.get("kneel")
    for P, back, up, pitch, sx, a in ((P0, 0.0, 0.0, 0.0, 0, 0.0), (P1, 0.035, 0.012, 9.0, -5, 1.0),
                                      (P2, 0.018, 0.006, 4.0, -2, 0.7)):
        aim = Vector((0, -math.cos(math.radians(pitch)), math.sin(math.radians(pitch))))
        P.R("spine", x=sx, z=tw)
        P.R("head", x=8 - sx, z=-tw - 4)
        htr = (0, 0.01 + 0.012 * a, -0.02) if foot else (0, 0, 0)
        if foot:  # weight settles back onto the rear leg, recoil rocks it further
            P.R("hips", tr=htr); P.R("thigh.L", x=-12); P.R("shin.L", x=14)
            P.R("thigh.R", x=6 + 4 * a); P.R("shin.R", x=10)
        _gun_hands(P, c, base + Vector(htr) + Vector((0, back, up)), aim, spine=(sx, 0, tw), hips_tr=htr)
    return std_keys(c, P0, P1, P2, hold=0.0)


@kit.attack("b49_bayonet")
def a_bayonet(c):
    """Bayonet charge: gun drawn back at the hip, then driven forward with a full lunge."""
    shR = Vector(c["arms"]["R"][0])
    wr0 = Vector(c["arms"]["R"][2])
    d0 = Vector(c["grip"]["R"])
    keys = []
    for dwr, aim in ((V(0.02, 0.1, -0.02), (0, -1, 0.2)), (V(0.0, -0.17, 0.02), (0, -1, 0.02)),
                     (V(0.0, -0.15, 0.0), (0, -1, 0.0))):
        P = Pose(c)
        _gun_hands(P, c, wr0 + dwr, Vector(aim))
        keys.append(P)
    return body_keys(c, *keys, reach=1.0, twist=0.4, follow_t=0.72)


@kit.attack("b49_pistol")
def a_pistol(c):
    """Pistol: raised muzzle-up by the head, then snapped level at arm's length and fired."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.02, -0.02, 0.2), aim=(0, -0.15, 1), pole=(1, 0.3, -0.5))
    P1.arm("R", wrist=(-0.02, -0.28, 0.04), aim=(0, -1, 0.25), pole=(1, 0.1, -0.6))
    P2.arm("R", wrist=(-0.02, -0.27, 0.05), aim=(0, -1, 0.12), pole=(1, 0.1, -0.6))
    kit.off_arm(c, P0, P1, P2)
    return body_keys(c, P0, P1, P2, reach=0.45, twist=0.6)


@kit.attack("b49_linstock")
def a_linstock(c):
    """Gunner: lean in and touch the match to the vent, then flinch away as the gun fires."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(-0.14, -0.22, -0.12), aim=(0.75, -0.25, -0.6), pole=(1, 0.3, -0.2))
    P1.arm("R", wrist=(0.06, 0.06, 0.1), aim=(0.1, 0.3, 1), pole=(1, 0.5, -0.3))
    P2.arm("R", wrist=(0.05, 0.04, 0.06), aim=(0.05, 0.2, 1), pole=(1, 0.5, -0.3))
    P0.R("spine", x=14, z=12); P0.R("head", x=-4, z=8)
    P1.R("spine", x=-8, z=-16); P1.R("head", x=-6, z=-26)
    P2.R("spine", x=-5, z=-10); P2.R("head", x=-4, z=-18)
    if not c["busy_L"]:
        P0.R("upperarm.L", x=-20, y=-10); P1.R("upperarm.L", x=-40, y=-30); P1.R("forearm.L", x=-40)
        P2.R("upperarm.L", x=-30, y=-20); P2.R("forearm.L", x=-30)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, -0.02, -0.03)); P0.R("thigh.L", x=-14); P0.R("shin.L", x=24)
        P0.R("thigh.R", x=8); P0.R("shin.R", x=10)
        P1.R("hips", tr=(0, 0.04, -0.01)); P1.R("thigh.R", x=12); P1.R("shin.R", x=12)
        P2.R("hips", tr=(0, 0.03, -0.012)); P2.R("thigh.R", x=10); P2.R("shin.R", x=10)
    return std_keys(c, P0, P1, P2)


@kit.attack("b49_ram")
def a_ram(c):
    """Rammer / sponge: both hands on the staff, drawn back, then rammed home."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", dw=(0.02, 0.1, 0.02))
    P1.arm("R", dw=(0.0, -0.14, -0.04))
    P2.arm("R", dw=(0.0, -0.12, -0.03))
    if not c["busy_L"]:
        P0.arm("L", dw=(-0.02, 0.08, 0.0)); P1.arm("L", dw=(0.0, -0.13, -0.03)); P2.arm("L", dw=(0, -0.11, -0.02))
    return body_keys(c, P0, P1, P2, reach=0.7, twist=0.4)


kit.ATTACK_FROM_GEAR[:0] = [("b49_musket", "b49_fire"), ("b49_pistol", "b49_pistol"), ("b49_grenade", "throw"),
                            ("b49_linstock", "b49_linstock"), ("b49_rammer", "b49_ram"), ("b49_macuahuitl", "swing"),
                            ("b49_polearm", "thrust"), ("b49_flag", "wave"), ("b49_fan", "command"),
                            ("b49_mace", "command"), ("b49_cross_staff", "cast"), ("b49_conch", "horn"),
                            ("b49_telescope", "command"), ("b49_sword", "swing")]


# ---------------------------------------------------------------------------------
# firearms
# ---------------------------------------------------------------------------------
def _gun_frame(d):
    d = Vector(d).normalized()
    up = _up_of(d)
    side = d.cross(up).normalized()  # unit's right for a forward gun
    return d, up, side


@kit.gear("b49_musket", hands="LR")
def g_musket(k, J, u):
    w = J["wrist_R"]
    d, up, side = _gun_frame(u.get("ge_dir", (0, -1, 0.3)))
    style = u.get("gun_style", "flintlock")
    L = u.get("gun_len", {"rifle": 0.5, "arquebus": 0.52, "blunderbuss": 0.42}.get(style, 0.58))
    stock, barrel = u.get("stock", "wood"), u.get("barrel", "iron_dark")
    furn = u.get("furniture", "b49_brass" if style in ("flintlock", "rifle", "blunderbuss") else "iron")
    bone = "hand.R"
    # butt and stock
    b0 = w - d * 0.2 - up * (0.035 if style != "matchlock" else 0.015)
    k.beam(b0, w - d * 0.02 - up * 0.005, 0.03, 0.068 if style != "matchlock" else 0.05, stock, bone,
           taper=(0.85, 0.45), up=up)
    k.beam(b0 - d * 0.004, b0 + d * 0.01, 0.033, 0.072, furn if style != "matchlock" else shade(stock), bone, up=up)
    k.beam(w - d * 0.04 + up * 0.002, w + d * (L - 0.06), 0.026, 0.028, stock, bone, up=up)
    # barrel
    mz = w + d * L + up * 0.014
    rb = 0.012 if style != "blunderbuss" else 0.014
    k.cyl(w + d * 0.0 + up * 0.014, mz, rb * 1.1, rb, 6, barrel, bone)
    if style == "blunderbuss":
        k.cyl(mz - d * 0.06, mz, rb, rb * 2.4, 8, furn, bone)
    for t in (0.22, 0.4):
        p = w + d * L * t + up * 0.008
        k.cyl(p - d * 0.008, p + d * 0.008, 0.02, 0.02, 6, furn, bone)
    k.cyl(mz - d * 0.012, mz, rb * 1.3, rb * 1.3, 6, furn, bone)  # muzzle ring
    # lock on the right side, trigger guard below
    lk = w + d * 0.05 + side * 0.017 + up * 0.008
    k.box(None, (0.012, 0.07, 0.03), "iron", bone, mat=kit.basis_mat(side, d, up, lk))
    if style == "matchlock" or style == "arquebus":
        sp = lk + side * 0.006 - d * 0.02
        k.beam(sp, sp + up * 0.035 + d * 0.025, 0.008, 0.008, furn, bone)  # serpentine
        k.ico(sp + up * 0.04 + d * 0.03, 0.009, "glow_orange", bone)        # smouldering match
        for i in range(3):  # coil of match cord on the stock
            p = w - d * (0.08 + i * 0.02) - up * 0.04 + side * 0.016
            k.cyl(p - side * 0.004, p + side * 0.004, 0.022, 0.022, 6, u.get("match", "linen_dark"), bone)
    else:
        k.beam(lk + d * 0.006, lk + d * 0.006 + up * 0.03 - d * 0.012, 0.008, 0.01, "iron_dark", bone)  # cock
        k.box(None, (0.01, 0.012, 0.028), "iron", bone, mat=kit.basis_mat(side, d, up, lk + d * 0.03 + up * 0.02))
    k.beam(w + d * 0.025 - up * 0.02, w + d * 0.075 - up * 0.02, 0.008, 0.008, furn, bone, up=up)
    # ramrod under the barrel
    k.cyl(w + d * 0.1 - up * 0.006, mz - d * 0.02 - up * 0.006, 0.0045, 0.0045, 4,
          "wood_dark" if style == "matchlock" else "iron", bone)
    if u.get("sling_strap"):
        k.cyl(w - d * 0.12 - up * 0.04, w + d * 0.3 - up * 0.01, 0.006, 0.006, 4, u["sling_strap"], bone)
    tip = mz
    if u.get("bayonet"):
        bs = mz - up * 0.018
        k.cyl(mz - d * 0.04 - up * 0.004, mz - up * 0.004, 0.016, 0.016, 6, "iron", bone)
        k.beam(mz - up * 0.006, bs, 0.006, 0.006, "iron", bone)
        k.leaf(bs, d, u.get("bayonet_len", 0.18), 0.012, 0.007, u.get("bayonet_color", "b49_steel"), bone, mid=0.1)
        tip = bs + d * u.get("bayonet_len", 0.18)
    if u.get("attack") != "b49_bayonet":
        _fx_bones(k, u, mz + d * 0.01, d, "hand.R")


@kit.gear("b49_pistol", hands="R")
def g_pistol(k, J, u):
    w = J["wrist_R"]
    d, up, side = _gun_frame(u.get("ge_dir", (0, -1, 0.2)))
    stock, barrel = u.get("stock", "wood_dark"), u.get("barrel", "iron_dark")
    furn = u.get("furniture", "b49_brass")
    bone = "hand.R"
    # grip angled down from the hand, barrel forward
    g0 = w - up * 0.05 - d * 0.035
    k.beam(g0, w + d * 0.02 + up * 0.012, 0.026, 0.034, stock, bone, taper=(0.9, 0.8), up=d)
    k.ico(g0 - up * 0.008, 0.02, furn, bone)
    k.beam(w + d * 0.0 + up * 0.012, w + d * 0.16 + up * 0.012, 0.022, 0.022, stock, bone, up=up)
    mz = w + d * 0.2 + up * 0.024
    k.cyl(w + up * 0.024, mz, 0.011, 0.01, 6, barrel, bone)
    k.cyl(mz - d * 0.01, mz, 0.013, 0.013, 6, furn, bone)
    k.box(None, (0.01, 0.045, 0.02), "iron", bone, mat=kit.basis_mat(side, d, up, w + side * 0.014 + up * 0.016))
    k.beam(w + up * 0.02 + side * 0.012, w + up * 0.045 + side * 0.012 - d * 0.012, 0.007, 0.008, "iron_dark", bone)
    _fx_bones(k, u, mz + d * 0.01, d, "hand.R", size=0.7)


@kit.gear("b49_pistol_brace", hands="")  # pistols slung on a sash / bandolier across the chest
def g_pistol_brace(k, J, u):
    sc = u.get("brace_color", "red_dark")
    k.box((0, -0.083, 0.575), (0.05, 0.014, 0.32), sc, "spine", rot=(0, -38, 0))
    k.box((0, 0.083, 0.575), (0.05, 0.014, 0.32), sc, "spine", rot=(0, 38, 0))
    n = u.get("brace_n", 3)
    for i in range(n):
        t = (i + 0.5) / n
        p = Vector((0.1 - 0.2 * t, -0.098, 0.68 - 0.24 * t))
        k.beam(p, p + Vector((0.02, -0.005, -0.1)), 0.016, 0.022, "wood_dark", "spine")
        k.cyl(p, p + Vector((-0.03, -0.012, 0.07)), 0.008, 0.008, 5, "iron_dark", "spine")
        k.stud(p, 0.012, "b49_brass", "spine")


@kit.gear("b49_powder_horn", hands="")
def g_powder_horn(k, J, u):
    c = u.get("horn_color", "bone")
    k.cyl((0.14, -0.04, 0.42), (0.17, 0.06, 0.4), 0.032, 0.012, 7, c, "spine")
    k.cyl((0.135, -0.05, 0.42), (0.14, -0.065, 0.42), 0.034, 0.034, 7, "wood_dark", "spine")
    k.box((0, -0.083, 0.575), (0.022, 0.012, 0.32), u.get("horn_strap", "leather"), "spine", rot=(0, 38, 0))


@kit.gear("b49_knapsack", hands="")  # knapsack with a rolled blanket on top
def g_knapsack(k, J, u):
    c = u.get("knapsack", "leather")
    k.chamfer((0, 0.115, 0.56), (0.2, 0.08, 0.18), c, "spine", bevel=0.2)
    k.cyl((-0.13, 0.12, 0.68), (0.13, 0.12, 0.68), 0.035, 0.035, 8, u.get("blanket", "linen_dark"), "spine")
    for sx in (-1, 1):
        k.box((sx * 0.07, -0.0, 0.62), (0.025, 0.17, 0.012), u.get("strap_color", "b49_belt"), "spine",
              rot=(-60, 0, 0))


@kit.gear("b49_grenade", hands="R")  # hand grenade with a lit fuse (thrown)
def g_grenade(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0.02, -0.85, 0.42))).normalized()
    c = w + Vector((0, -0.01, 0.045))
    kit.add_proj(u, c, d)
    k.ico(c, 0.045, "black", "proj")
    k.cyl(c + Vector((0, 0, 0.035)), c + Vector((0, 0, 0.06)), 0.012, 0.012, 5, "iron_dark", "proj")
    k.ico(c + Vector((0, 0, 0.07)), 0.014, "glow_orange", "proj")
    k.box((0.13, -0.03, 0.42), (0.07, 0.1, 0.08), u.get("pouch", "leather"), "spine")  # grenadier's pouch
    k.stud((0.168, -0.03, 0.43), 0.02, u.get("pouch_badge", "b49_brass"), "spine", n=(1, 0, 0))


# ---------------------------------------------------------------------------------
# melee weapons
# ---------------------------------------------------------------------------------
@kit.gear("b49_sword", hands="R")
def g_b49_sword(k, J, u):
    """Curved / straight blades: blade_style katana | kilij | sabre | cutlass | rapier | broadsword.
    The blade is rigid on the hand. Its flat faces `side`: the width (edge to back), the crossguard, the knuckle bow
    and any curve all lie in the plane of d and `edge`, so a curved blade sweeps back along its width like a real
    sabre (not sideways through its flat, which reads as a bent sword). Curve (sagitta at the tip): kilij 0.07,
    sabre 0.04, cutlass 0.035, katana 0.028; rapier and broadsword are straight. blade_curve overrides it."""
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.4, 0.6))))).normalized()
    side = d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    side.normalize()
    edge = d.cross(side).normalized()  # across the blade, toward its back: the curve bends this way
    st = u.get("blade_style", "sabre")
    blade, hilt = u.get("blade", "b49_steel"), u.get("hilt", "b49_brass")
    L = u.get("blade_len", {"katana": 0.42, "rapier": 0.46, "cutlass": 0.3, "kilij": 0.36,
                            "broadsword": 0.38}.get(st, 0.38))
    bone = "hand.R"
    grip_len = 0.13 if st == "katana" else 0.06
    k.cyl(w - d * grip_len, w + d * 0.03, 0.014, 0.014, 6, u.get("grip", "leather_dark" if st != "katana" else "black"),
          bone)
    if st == "katana":
        for t in (-0.1, -0.06, -0.02):
            k.cyl(w + d * (t - 0.006), w + d * (t + 0.006), 0.016, 0.016, 6, u.get("grip_wrap", "linen"), bone)
        k.cyl(w + d * 0.03, w + d * 0.04, 0.032, 0.032, 8, u.get("tsuba", "b49_obsidian"), bone)  # tsuba
    elif st in ("sabre", "cutlass", "broadsword", "rapier"):
        k.stud(w - d * 0.07, 0.018, hilt, bone)
        k.box(None, (0.02, 0.09, 0.018), hilt, bone, mat=kit.basis_mat(side, edge, d, w + d * 0.04))
        if st in ("cutlass", "broadsword", "sabre"):  # knuckle bow / basket
            k.beam(w + d * 0.04 - edge * 0.035, w - d * 0.06 - edge * 0.03, 0.012, 0.012, hilt, bone)
            if st != "sabre":
                k.cyl(w + d * 0.03 - edge * 0.02, w + d * 0.05 - edge * 0.02, 0.04, 0.04, 8, hilt, bone)
        if st == "rapier":
            k.beam(w + d * 0.04 - edge * 0.035, w - d * 0.05 - edge * 0.028, 0.008, 0.008, hilt, bone)
            k.cyl(w + d * 0.035, w + d * 0.05, 0.032, 0.026, 8, hilt, bone)
    elif st == "kilij":
        k.box(None, (0.018, 0.08, 0.016), hilt, bone, mat=kit.basis_mat(side, edge, d, w + d * 0.04))
        k.beam(w - d * 0.06, w - d * 0.08 - edge * 0.02, 0.016, 0.02, hilt, bone)
    base = w + d * 0.05
    curve = u.get("blade_curve", {"katana": 0.028, "kilij": 0.07, "sabre": 0.04, "cutlass": 0.035}.get(st, 0.0))
    wid = {"cutlass": 0.04, "broadsword": 0.036, "rapier": 0.014, "kilij": 0.034}.get(st, 0.028)
    n = 4 if curve else 1
    pts = [base + d * L * i / n + edge * curve * (i / n) ** 2 for i in range(n + 1)]
    # the blade as one flat outline in the plane of d and edge (thin across `side`): segment by segment along its
    # centreline, its two edges parallel to it, then the point. A straight blade ends in a symmetric point about a
    # blade-width and a half long; a curved one's edge sweeps up to a point near its back (no separate tip
    # piece, so nothing reads as a spearhead on a stick).
    th = 0.008 if st != "rapier" else 0.007
    nrm = d.cross(edge).normalized()  # (the outline's facing, U x V: across the flat)

    def at(t):
        c = Vector((L * t, curve * t * t))
        tg = Vector((L, 2 * curve * t)).normalized()
        return c, Vector((-tg.y, tg.x)), tg

    def hw(t):
        return wid * 0.5 * (1.0 - 0.18 * t) * (1.0 + 0.3 * max(0.0, (t - 0.7) / 0.3) if st == "kilij" else 1.0)

    tip_len = wid * (1.6 if not curve else 1.3) if st != "rapier" else 0.035
    tl = tip_len / L
    ts = [(1.0 - tl) * i / n for i in range(n + 1)]
    for i in range(n):
        (c0, n0, _), (c1, n1, _) = at(ts[i]), at(ts[i + 1])
        quad = [tuple(c0 - n0 * hw(ts[i])), tuple(c1 - n1 * hw(ts[i + 1])), tuple(c1 + n1 * hw(ts[i + 1])),
                tuple(c0 + n0 * hw(ts[i]))]
        k.prism(quad, d, edge, nrm, base, th, blade, bone)
    ce, ne, te = at(ts[-1])
    h = hw(ts[-1])
    if curve:  # the cutting edge (the convex side, -edge) sweeps up to meet the back near the point
        point = ce + te * tip_len + ne * h * 0.5
    else:
        point = ce + te * tip_len
    k.prism([tuple(ce - ne * h), tuple(point), tuple(ce + ne * h)], d, edge, nrm, base, th * 0.85, blade, bone)
    if st in ("katana", "sabre", "cutlass"):  # the fuller along the back, standing proud of both flats
        for i in range(min(2, n)):
            k.beam(pts[i] + edge * wid * 0.22, pts[i + 1] + edge * wid * 0.22, 0.006, 0.011, shade(blade), bone,
                   up=side)


@kit.gear("b49_scabbard", hands="")  # sword in its scabbard at the left hip (katana: thrust through the obi)
def g_scabbard(k, J, u):
    c = u.get("scabbard", "black")
    if u.get("scabbard_style") == "katana":
        k.beam((0.1, -0.1, 0.48), (0.16, 0.24, 0.36), 0.026, 0.03, c, "hips")
        k.beam((0.1, -0.1, 0.48), (0.07, -0.2, 0.52), 0.022, 0.022, "black", "hips")
        k.cyl((0.095, -0.12, 0.49), (0.1, -0.13, 0.49), 0.028, 0.028, 8, "b49_obsidian", "hips")
    else:
        k.beam((0.13, -0.04, 0.43), (0.17, 0.16, 0.12), 0.024, 0.034, c, "hips")
        k.cyl((0.13, -0.05, 0.44), (0.125, -0.07, 0.48), 0.014, 0.014, 6, "leather_dark", "hips")
        k.stud((0.125, -0.075, 0.49), 0.02, u.get("hilt", "b49_brass"), "hips")


@kit.gear("b49_macuahuitl", hands="R")  # Aztec wooden broadsword edged with obsidian blades
def g_macuahuitl(k, J, u):
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.4, 0.6))))).normalized()
    side = d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    side.normalize()
    edge = d.cross(side).normalized()
    L = u.get("blade_len", 0.42)
    c = u.get("club_color", "wood")
    k.cyl(w - d * 0.07, w + d * 0.05, 0.015, 0.015, 6, "leather_dark", "hand.R")
    k.stud(w - d * 0.08, 0.02, c, "hand.R")
    k.beam(w + d * 0.04, w + d * L, 0.022, 0.07, c, "hand.R", taper=(1, 1.15), up=side)
    k.cyl(w + d * L, w + d * (L + 0.02), 0.035, 0.0, 6, c, "hand.R")
    for i in range(6):
        t = 0.1 + i * (L - 0.12) / 6
        for sg in (-1, 1):
            p = w + d * t + edge * sg * 0.04
            k.leaf(p - edge * sg * 0.01, edge * sg, 0.035, 0.018, 0.005, u.get("obsidian", "b49_obsidian"), "hand.R",
                   side=d)


@kit.gear("b49_polearm", hands="R")
def g_polearm(k, J, u):
    """pole_style bill | halberd | naginata | yari | woldo | trident | spontoon | pike | iklwa."""
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    st = u.get("pole_style", "yari")
    L = u.get("spear_len", {"pike": 2.0, "yari": 1.45, "naginata": 1.15, "woldo": 1.15, "bill": 1.3,
                            "halberd": 1.35, "trident": 1.3, "spontoon": 1.15, "iklwa": 0.75}.get(st, 1.3))
    g = u.get("spear_grip", 0.35)
    a, b = w - d * L * g, w + d * L * (1 - g)
    bone = "hand.R"
    tipc = u.get("spear_tip", "b49_steel")
    shaft = u.get("shaft", "wood" if st not in ("naginata", "yari") else "b49_lacquer")
    k.cyl(a, b, 0.012, 0.011, 6, shaft, bone)
    kit.grip_wrap(k, w, d, u.get("grip", "leather_dark"), bone, n=2, r=0.0155)
    side = Vector(u.get("pole_side", (0, -1, 0)))  # the cutting edge faces the enemy
    side = (side - d * side.dot(d))
    side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    perp = d.cross(side).normalized()
    if st in ("yari", "pike", "spontoon", "iklwa"):
        hl = {"yari": 0.17, "pike": 0.13, "spontoon": 0.16, "iklwa": 0.22}[st]
        wd = {"yari": 0.018, "pike": 0.022, "spontoon": 0.04, "iklwa": 0.04}[st]
        k.cyl(b - d * 0.04, b + d * 0.01, 0.016, 0.013, 6, u.get("collar_color", "iron_dark" if st != "yari" else "b49_brass"), bone)
        k.leaf(b, d, hl, wd, 0.008, tipc, bone, mid=0.15 if st == "yari" else 0.35, side=perp)
        if st == "spontoon":
            k.beam(b + d * 0.03 - perp * 0.05, b + d * 0.03 + perp * 0.05, 0.012, 0.012, tipc, bone)
            k.box(b - d * 0.06, (0.03, 0.03, 0.03), u.get("tassel", "white"), bone)
        if st == "pike" or u.get("pole_langets"):
            k.beam(b - d * 0.12, b, 0.02, 0.006, "iron", bone, up=perp)
    elif st == "naginata":
        k.cyl(b - d * 0.05, b, 0.016, 0.016, 6, "b49_brass", bone)
        k.cyl(b - d * 0.01, b + d * 0.005, 0.028, 0.028, 8, "b49_obsidian", bone)
        pts = [b + d * 0.25 * i / 3 + side * 0.04 * (i / 3) ** 2 for i in range(4)]
        for i in range(3):
            k.beam(pts[i], pts[i + 1], 0.008, 0.034 * (1 - 0.15 * i), tipc, bone, up=perp)
        k.leaf(pts[-1], (pts[-1] - pts[-2]).normalized(), 0.06, 0.016, 0.005, tipc, bone, mid=0.05, side=side)
    elif st == "woldo":  # Korean crescent glaive: broad curved blade with a back spike
        k.cyl(b - d * 0.04, b, 0.017, 0.017, 6, "b49_brass", bone)
        pts = [b + d * 0.22 * i / 3 + side * (0.03 + 0.05 * (i / 3) ** 2) for i in range(4)]
        for i in range(3):
            k.beam(pts[i] - side * 0.02, pts[i + 1] - side * 0.02, 0.008, 0.06 - 0.01 * i, tipc, bone, up=perp)
        k.leaf(pts[-1], (pts[-1] - pts[-2]).normalized(), 0.07, 0.02, 0.005, tipc, bone, mid=0.1, side=side)
        k.leaf(b + d * 0.06, -side, 0.06, 0.012, 0.005, tipc, bone)
        k.box(b + d * 0.03 - side * 0.03, (0.03, 0.03, 0.04), u.get("tassel", "red"), bone)
    elif st == "trident":
        k.cyl(b - d * 0.03, b + d * 0.01, 0.016, 0.016, 6, "iron_dark", bone)
        k.beam(b - perp * 0.08, b + perp * 0.08, 0.014, 0.014, tipc, bone)
        k.leaf(b, d, 0.16, 0.016, 0.007, tipc, bone, mid=0.2, side=perp)
        for sg in (-1, 1):
            k.cyl(b + perp * sg * 0.075, b + perp * sg * 0.085 + d * 0.11, 0.008, 0.002, 4, tipc, bone)
    elif st in ("bill", "halberd"):
        k.cyl(b - d * 0.12, b, 0.014, 0.014, 6, "iron_dark", bone)
        k.leaf(b, d, 0.14, 0.016, 0.006, tipc, bone, mid=0.2, side=perp)  # top spike
        if st == "bill":  # hooked blade curving forward + back spur
            k.beam(b - d * 0.12 + side * 0.005, b + d * 0.02 + side * 0.05, 0.008, 0.06, tipc, bone, up=perp)
            k.leaf(b + d * 0.02 + side * 0.05, (side * 0.6 - d * 0.8).normalized(), 0.06, 0.02, 0.005, tipc, bone,
                   side=perp)
            k.leaf(b - d * 0.06, -side, 0.06, 0.012, 0.005, tipc, bone)
        else:  # halberd: axe blade + back fluke
            k.beam(b - d * 0.11, b - d * 0.11 + side * 0.11, 0.008, 0.09, tipc, bone, taper=(1, 1.4), up=d)
            k.leaf(b - d * 0.1, -side, 0.08, 0.016, 0.005, tipc, bone)
    if u.get("pole_tassel"):
        k.box(b - d * 0.08, (0.03, 0.03, 0.06), u["pole_tassel"], bone)
    if u.get("sauroter_b49", True):
        k.cyl(a, a - d * 0.05, 0.014, 0.006, 5, "iron_dark", bone)


@kit.gear("b49_linstock", hands="R")  # gunner's linstock: staff with a forked head holding the slow match
def g_linstock(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("linstock_dir", (0.05, -0.12, 1))).normalized()
    a, b = w - d * 0.38, w + d * 0.48
    k.cyl(a, b, 0.011, 0.011, 6, "wood", "hand.R")
    k.cyl(a, a - d * 0.04, 0.012, 0.0, 4, "iron", "hand.R")
    perp = d.cross(Vector((1, 0, 0))).normalized()
    for sg in (-1, 1):
        k.cyl(b, b + d * 0.06 + perp * sg * 0.035, 0.007, 0.006, 4, "iron_dark", "hand.R")
        k.ico(b + d * 0.065 + perp * sg * 0.037, 0.012, "glow_orange", "hand.R")
    k.cyl(b - d * 0.05, b + d * 0.05, 0.016, 0.016, 5, "linen_dark", "hand.R")


@kit.gear("b49_rammer", hands="R")  # rammer / sponge staff
def g_rammer(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("rammer_dir", (0.05, -0.1, 1))).normalized()
    a, b = w - d * 0.3, w + d * 0.6
    k.cyl(a, b, 0.011, 0.011, 6, "wood", "hand.R")
    k.cyl(b, b + d * 0.09, 0.03, 0.03, 8, u.get("sponge", "fur_dark"), "hand.R")
    k.cyl(a, a - d * 0.05, 0.026, 0.026, 8, "wood_dark", "hand.R")


@kit.gear("b49_mace", hands="R")  # drum major's mace / officer's cane
def g_dm_mace(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("mace_dir", (0.0, -0.1, 1))).normalized()
    a, b = w - d * 0.2, w + d * 0.62
    c = u.get("mace_color", "wood_dark")
    k.cyl(a, b, 0.012, 0.012, 6, c, "hand.R")
    k.ico(b + d * 0.04, 0.05, u.get("mace_head", "b49_brass"), "hand.R")
    k.cyl(b + d * 0.08, b + d * 0.13, 0.016, 0.0, 6, u.get("mace_head", "b49_brass"), "hand.R")
    k.ico(a - d * 0.01, 0.02, u.get("mace_head", "b49_brass"), "hand.R")
    for t in (0.35, 0.55):  # cords
        p = w + d * 0.62 * t
        k.cyl(p, p + Vector((0.03, 0.02, -0.12)), 0.007, 0.007, 4, u.get("mace_cord", "white"), "hand.R")


@kit.gear("b49_fan", hands="R")  # gunbai war fan
def g_fan(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("fan_dir", (0.0, -0.4, 1))).normalized()
    k.cyl(w - d * 0.05, w + d * 0.12, 0.012, 0.012, 6, "b49_lacquer", "hand.R")
    c = w + d * 0.22
    perp = d.cross(Vector((1, 0, 0))).normalized()
    side = d.cross(perp).normalized()
    k.cyl(c - perp * 0.008, c + perp * 0.008, 0.11, 0.11, 12, u.get("fan_color", "b49_lacquer"), "hand.R")
    k.cyl(c - perp * 0.011, c + perp * 0.011, 0.05, 0.05, 10, u.get("fan_disc", "gold"), "hand.R")
    k.cyl(c - perp * 0.012, c + perp * 0.012, 0.025, 0.025, 8, u.get("fan_dot", "red"), "hand.R")


@kit.gear("b49_cross_staff", hands="R")  # processional cross
def g_cross_staff(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y - 0.02, 0.0)), Vector((w.x, w.y - 0.04, 1.2))
    g = u.get("cross_color", "gold")
    k.cyl(a, b, 0.013, 0.013, 6, "wood_dark", "hand.R")
    k.box(b + Vector((0, 0, 0.1)), (0.03, 0.02, 0.22), g, "hand.R")
    k.box(b + Vector((0, 0, 0.14)), (0.15, 0.02, 0.03), g, "hand.R")
    k.ico(b, 0.025, g, "hand.R")


@kit.gear("b49_telescope", hands="R")
def g_telescope(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("scope_dir", (0.1, -0.5, 0.85))).normalized()
    k.cyl(w - d * 0.06, w + d * 0.12, 0.016, 0.016, 8, u.get("scope_color", "b49_brass"), "hand.R")
    k.cyl(w + d * 0.12, w + d * 0.26, 0.019, 0.02, 8, "leather_dark", "hand.R")
    k.cyl(w + d * 0.26, w + d * 0.28, 0.023, 0.023, 8, u.get("scope_color", "b49_brass"), "hand.R")


@kit.gear("b49_conch", hands="R")  # horagai conch trumpet at the lips
def g_conch(k, J, u):
    w = J["wrist_R"]
    m = Vector((-0.01, -0.12, 0.77))
    c = u.get("conch", "b49_cowhide")
    k.cyl(m, w + Vector((0, -0.03, 0.02)), 0.012, 0.025, 6, "b49_brass", "hand.R")
    k.ico(w + Vector((0.01, -0.07, 0.0)), (0.06, 0.08, 0.06), c, "hand.R")
    k.cyl(w + Vector((0.01, -0.1, 0.0)), w + Vector((0.03, -0.2, -0.02)), 0.05, 0.0, 7, shade(c), "hand.R")
    k.box(w + Vector((0, -0.04, -0.06)), (0.02, 0.02, 0.08), u.get("conch_net", "red"), "hand.R")


@kit.gear("b49_flag", hands="R")  # signal / colour flag on a staff
def g_flag(k, J, u):
    w = J["wrist_R"]
    H = u.get("flag_pole", 1.35)
    a, b = Vector((w.x, w.y, 0.05)), Vector((w.x, w.y, H))
    k.cyl(a, b, 0.012, 0.012, 6, u.get("pole_color", "wood"), "hand.R")
    k.ico(b + Vector((0, 0, 0.02)), 0.022, u.get("finial", "b49_brass"), "hand.R")
    st = u.get("flag_style", "plain")
    c1, c2 = u.get("flag", "red"), u.get("flag2", "white")
    W, Hf = u.get("flag_w", 0.34), u.get("flag_h", 0.24)
    x0 = w.x - W / 2  # flies to the unit's right (outward)
    cz = H - Hf / 2 - 0.02
    X, Z, Y = Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    C = Vector((x0, w.y, cz))
    if st == "pennant":
        k.prism([(W / 2, Hf / 2), (-W / 2, 0.0), (W / 2, -Hf / 2)], X, Z, Y, C, 0.012, c1, "hand.R")
        return
    k.box(C, (W, 0.012, Hf), c1, "hand.R")
    if st == "cross":
        k.box(C, (W, 0.016, Hf * 0.22), c2, "hand.R")
        k.box(C, (W * 0.15, 0.016, Hf), c2, "hand.R")
    elif st == "saltire":
        ang = math.degrees(math.atan2(Hf, W))
        for sg in (-1, 1):
            k.box(C, (math.hypot(W, Hf), 0.016, Hf * 0.16), c2, "hand.R", rot=(0, sg * ang, 0))
    elif st == "quartered":
        for qx, qz in ((-1, 1), (1, -1)):
            k.box(C + Vector((qx * W / 4, 0, qz * Hf / 4)), (W / 2, 0.016, Hf / 2), c2, "hand.R")
    elif st == "tricolour":
        c3 = u.get("flag3", "red")
        for i, cc in enumerate((c2, None, c3)):
            if cc:
                k.box(C + Vector(((i - 1) * W / 3, 0, 0)), (W / 3, 0.016, Hf), cc, "hand.R")
    elif st == "stripes":
        for i in range(3):
            k.box(C + Vector((0, 0, (i - 1) * Hf / 3)), (W, 0.016, Hf / 6), c2, "hand.R")
    elif st == "diagonal":
        k.prism([(W / 2, Hf / 2), (-W / 2, -Hf / 2), (W / 2, -Hf / 2)], X, Z, Y, C, 0.016, c2, "hand.R")


# ---------------------------------------------------------------------------------
# shields
# ---------------------------------------------------------------------------------
@kit.gear("b49_buckler", hands="L")  # small round steel buckler / rodela with a spiked boss
def g_buckler(k, J, u):
    C, U, Vv, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.12)
    f, rim = u.get("shield_field", "b49_steel"), u.get("shield_rim", "b49_brass")
    k.cyl(C - N * 0.03, C, r * 0.8, r, 14, shade(f), "forearm.L")
    k.cyl(C, C + N * 0.008, r, r * 0.97, 14, f, "forearm.L")
    k.ring(C + N * 0.008, N, r * 0.93, 14, (2 * math.pi * r * 0.93 / 14 * 1.1, 0.018, 0.012), rim, "forearm.L")
    k.cyl(C + N * 0.008, C + N * 0.035, r * 0.32, r * 0.18, 8, rim, "forearm.L")
    k.cyl(C + N * 0.035, C + N * 0.075, 0.014, 0.0, 5, "iron", "forearm.L")
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.stud(C + N * 0.012 + (U * math.cos(a) + Vv * math.sin(a)) * r * 0.62, 0.008, rim, "forearm.L", n=N)
    if u.get("emblem"):
        kit.shield_emblem(k, J, u, F=C + N * 0.012)


@kit.gear("b49_chimalli", hands="L")  # Aztec feather-work shield with hanging feather fringe
def g_chimalli(k, J, u):
    u2 = {**u, "shield_shape": "round", "emblem": u.get("emblem", "b49_fret"), "shield_studs": False}
    kit.GEAR["shield"](k, J, u2)
    C, U, Vv, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.16)
    fc = u.get("fringe", "b49_quetzal")
    for i in range(7):
        x = (i - 3) / 3.0 * r * 0.8
        p = C + U * x - Vv * (r * 0.92 - abs(x) * 0.35) + N * 0.0
        k.box(None, (0.03, 0.12, 0.012), fc if i % 2 == 0 else u.get("fringe2", "b49_feather_white"), "forearm.L",
              taper=(0.3, 1), mat=kit.basis_mat(U, Vv, N, p - Vv * 0.05))


@kit.gear("b49_isihlangu", hands="L")  # Zulu cowhide war shield with the stick and fur tip
def g_isihlangu(k, J, u):
    u2 = {**u, "shield_shape": "figure8", "shield_pinch": 0.0, "shield_studs": False, "emblem": None}
    kit.GEAR["shield"](k, J, u2)  # figure8 with no pinch = the tall 1.05 x 1.75 oval of the isihlangu
    C, U, Vv, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.17)
    ry = r * 1.75
    k.cyl(C - Vv * ry * 1.05 - N * 0.02, C + Vv * ry * 1.25 - N * 0.02, 0.01, 0.01, 5, "wood", "forearm.L")
    k.cyl(C + Vv * ry * 1.2 - N * 0.02, C + Vv * ry * 1.4 - N * 0.02, 0.022, 0.012, 6, u.get("shield_tuft", "b49_fur_black"),
          "forearm.L")
    for i in range(5):  # laced hide strips down the middle
        k.box(None, (0.04, 0.03, 0.01), u.get("lacing", "b49_cowhide"), "forearm.L",
              mat=kit.basis_mat(U, Vv, N, C + Vv * (i - 2) * ry * 0.33 + N * 0.016))


@kit.gear("b49_tate", hands="L")  # Japanese wooden standing shield with the clan mon
def g_tate(k, J, u):
    C, U, Vv, N = kit.shield_frame(J, u)
    w, h = u.get("tate_w", 0.26), u.get("tate_h", 0.5)
    M = kit.basis_mat(U, Vv, N, C)
    f = u.get("shield_field", "wood")
    k.box(None, (w, h, 0.03), f, "forearm.L", mat=M)
    for x in (-w / 3, 0, w / 3):
        k.box(None, (0.004, h, 0.034), shade(f), "forearm.L", mat=M @ kit.T((x + w / 6, 0, 0)))
    for y in (-h * 0.35, h * 0.35):
        k.box(None, (w * 1.02, 0.03, 0.04), "b49_lacquer", "forearm.L", mat=M @ kit.T((0, y, 0)))
    kit.shield_emblem(k, J, u, F=C + N * 0.02 + Vv * 0.04)


# ---------------------------------------------------------------------------------
# emblems
# ---------------------------------------------------------------------------------
def _es2(u):
    return u["emblem_scale"] if u.get("emblem_scale") else kit._es(u)


@kit.emblem("b49_aoi")  # Tokugawa hollyhock: three heart leaves in a ring
def e_aoi(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    k.ring(F, N, 0.1 * s, 14, (0.048 * s, 0.014 * s, 0.012), ec, bone)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        dv = U * math.cos(a) + Vv * math.sin(a)
        k.leaf(F + N * 0.006, dv, 0.08 * s, 0.035 * s, 0.006, ec, bone, mid=0.6, side=U * -math.sin(a) + Vv * math.cos(a))


@kit.emblem("b49_mokko")  # Oda quince: five lobes round a flower
def e_mokko(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    for i in range(5):
        a = math.radians(90 + 72 * i)
        p = F + (U * math.cos(a) + Vv * math.sin(a)) * 0.06 * s
        k.cyl(p, p + N * 0.008, 0.042 * s, 0.042 * s, 8, ec, bone)
    k.cyl(F + N * 0.006, F + N * 0.012, 0.03 * s, 0.03 * s, 8, u.get("emblem_color2", "black"), bone)
    k.cyl(F + N * 0.01, F + N * 0.016, 0.014 * s, 0.014 * s, 6, ec, bone)


@kit.emblem("b49_fret")  # Aztec stepped fret (xicalcoliuhqui) + a central disc
def e_fret(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    k.cyl(F, F + N * 0.008, 0.05 * s, 0.05 * s, 10, ec, bone)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        dv, pv = U * math.cos(a) + Vv * math.sin(a), U * -math.sin(a) + Vv * math.cos(a)
        p = F + dv * 0.09 * s
        k.box(None, (0.05 * s, 0.02 * s, 0.01), u.get("emblem_color2", "white"), bone,
              mat=kit.basis_mat(pv, dv, N, p + N * 0.006))
        k.box(None, (0.02 * s, 0.04 * s, 0.01), u.get("emblem_color2", "white"), bone,
              mat=kit.basis_mat(pv, dv, N, p + pv * 0.025 * s + dv * 0.01 * s + N * 0.006))


@kit.emblem("b49_taegeuk")  # red-and-blue yin-yang
def e_taegeuk(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    r = 0.1 * s
    pts = lambda a0: [(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r) for a in range(a0, a0 + 181, 20)]
    k.prism(pts(0), U, Vv, N, F + N * 0.005, 0.008, "red", bone)
    k.prism(pts(180), U, Vv, N, F + N * 0.005, 0.008, "blue", bone)
    k.cyl(F + U * r * 0.5, F + U * r * 0.5 + N * 0.012, r * 0.5, r * 0.5, 10, "red", bone)
    k.cyl(F - U * r * 0.5, F - U * r * 0.5 + N * 0.012, r * 0.5, r * 0.5, 10, "blue", bone)


@kit.emblem("b49_heron")  # Tlaxcalan white heron on a disc
def e_heron(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    k.cyl(F + Vv * -0.02 * s, F + Vv * -0.02 * s + N * 0.01, 0.045 * s, 0.045 * s, 8, ec, bone)
    k.strip(F, U, Vv, N, (0, 0.0), (0.03 * s, 0.08 * s), 0.016 * s, 0.012, ec, bone, lift=0.006)
    k.strip(F, U, Vv, N, (0.03 * s, 0.08 * s), (0.08 * s, 0.07 * s), 0.012 * s, 0.012, "gold", bone, lift=0.008)


@kit.emblem("b49_crescent")  # Ottoman crescent
def e_crescent(k, F, U, Vv, N, u, ec, bone):
    s = _es2(u)
    pts = [(math.cos(math.radians(a)) * 0.08 * s * r, math.sin(math.radians(a)) * 0.08 * s * r + (0.012 * s if r < 1 else 0))
           for r, rng in ((1.0, range(-120, 121, 20)), (0.72, range(110, -111, -20))) for a in rng]
    k.prism(pts, U, Vv, N, F + N * 0.006, 0.01, ec, bone)


# ---------------------------------------------------------------------------------
# drums
# ---------------------------------------------------------------------------------
@kit.gear("b49_drum", hands="LR")
def g_b49_drum(k, J, u):
    """drum_style side (military snare: painted shell, coloured hoops, cords, white sling) |
    taiko | buk | davul | zulu (cowhide) | huehuetl (tall carved standing drum on the ground)."""
    st = u.get("drum_style", "side")
    body = u.get("drum_body", "red")
    hoop = u.get("drum_hoop", shade(body))
    c = Vector(u.get("drum_pos", (0, -0.2, 0.40)))
    r = u.get("drum_r", {"taiko": 0.14, "buk": 0.13, "davul": 0.14, "huehuetl": 0.1}.get(st, 0.11))
    bone = "spine"
    if st == "huehuetl":  # stands on the ground in front of the drummer
        c = Vector((0, -0.24, 0.0))
        bone = "root"
        top = 0.5
        k.cyl(c + Vector((0, 0, 0.1)), c + Vector((0, 0, top)), r, r * 1.05, 10, body, bone)
        k.cyl(c + Vector((0, 0, top)), c + Vector((0, 0, top + 0.012)), r * 1.02, r * 1.02, 10, u.get("drumhead", "b49_jaguar"), bone)
        for i in range(5):
            k.stud(c + Vector((math.cos(i * 1.3) * r * 0.6, math.sin(i * 1.3) * r * 0.6, top + 0.014)), 0.016,
                   "b49_spot", bone)
        for i in range(3):  # carved feet
            a = math.radians(90 + 120 * i)
            o = Vector((math.cos(a), math.sin(a), 0))
            k.box(c + o * r * 0.75 + Vector((0, 0, 0.05)), (0.06, 0.06, 0.1), shade(body), bone, taper=(0.7, 0.7))
        k.ring(c + Vector((0, 0, 0.3)), (0, 0, 1), r * 1.04, 10, (0.06, 0.02, 0.05), u.get("drum_band", "b49_jade"),
               bone, color2=u.get("drum_band2", "red"))
        k.ring(c + Vector((0, 0, 0.4)), (0, 0, 1), r * 1.05, 10, (0.06, 0.02, 0.02), "gold", bone)
    else:
        h = {"taiko": 0.17, "buk": 0.16, "davul": 0.12, "zulu": 0.16}.get(st, 0.14)
        bulge = 1.12 if st in ("taiko", "buk") else 1.0
        z0, z1 = c + Vector((0, 0, -h / 2)), c + Vector((0, 0, h / 2))
        if bulge > 1:
            k.cyl(z0, c, r, r * bulge, 12, body, bone)
            k.cyl(c, z1, r * bulge, r, 12, body, bone)
        else:
            k.cyl(z0, z1, r, r, 12, body, bone)
        head = u.get("drumhead", "drumhead" if st != "zulu" else "b49_cowhide")
        for zz, sg in ((z1, 1), (z0, -1)):
            if st == "side":
                k.cyl(zz - Vector((0, 0, 0.018 if sg > 0 else -0.018)), zz, r + 0.008, r + 0.008, 12, hoop, bone)
            k.cyl(zz, zz + Vector((0, 0, 0.004 * sg)), r - 0.004, r - 0.004, 12, head, bone)
        if st == "side":  # V cords
            for i in range(10):
                a0, a1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 0.5) / 10
                p0 = c + Vector((math.cos(a0) * (r + 0.003), math.sin(a0) * (r + 0.003), h / 2 - 0.02))
                p1 = c + Vector((math.cos(a1) * (r + 0.003), math.sin(a1) * (r + 0.003), -h / 2 + 0.02))
                k.cyl(p0, p1, 0.004, 0.004, 3, u.get("drum_cord", "white"), bone)
            if u.get("drum_emblem"):
                k.box(c + Vector((0, -r - 0.004, 0)), (0.06, 0.01, 0.06), u["drum_emblem"], bone, rot=(0, 45, 0))
        elif st in ("taiko", "buk", "davul"):
            k.studs(z1 - Vector((0, 0, 0.012)), (0, 0, 1), r + 0.004, 14, 0.008, u.get("tacks", "b49_brass"), bone)
            k.studs(z0 + Vector((0, 0, 0.012)), (0, 0, 1), r + 0.004, 14, 0.008, u.get("tacks", "b49_brass"), bone)
            if st == "buk":
                kit.EMBLEMS["b49_taegeuk"](k, z1 + Vector((0, 0, 0.004)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                                           Vector((0, 0, 1)), {"emblem_scale": r / 0.13}, "red", bone)
            if st == "taiko" and u.get("drum_mon"):
                kit.EMBLEMS[u["drum_mon"]](k, c + Vector((0, -r * bulge - 0.002, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)),
                                           Vector((0, -1, 0)), {"emblem_scale": 0.55, "emblem_color2": body},
                                           u.get("drum_mon_color", "gold"), bone)
        elif st == "zulu":
            for i in range(8):
                a = 2 * math.pi * i / 8
                k.cyl(c + Vector((math.cos(a) * r, math.sin(a) * r, h / 2)),
                      c + Vector((math.cos(a) * r, math.sin(a) * r, -h / 2)), 0.006, 0.006, 3, "leather_dark", bone)
        k.box((0, -0.083, 0.575), (0.04, 0.014, 0.32), u.get("drum_sling", "b49_belt"), "spine", rot=(0, 38, 0))
    for s in "RL":
        w = J["wrist_" + s]
        d = Vector((0.15 if s == "R" else -0.15, -0.55, 0.8 if s == "L" else 0.6)).normalized()
        if st == "huehuetl":
            continue  # played with the hands
        L = 0.22 if st in ("taiko", "buk") else 0.16
        k.cyl(w - d * 0.02, w + d * L, 0.012 if L > 0.2 else 0.009, 0.012 if L > 0.2 else 0.009, 6, "wood_dark", "hand." + s)
        if st not in ("taiko", "side"):
            k.ico(w + d * (L + 0.01), 0.02, u.get("stick_head", "drumhead"), "hand." + s)


# ---------------------------------------------------------------------------------
# worn: uniforms and armour
# ---------------------------------------------------------------------------------
@kit.gear("b49_coat", hands="")
def g_coat(k, J, u):
    """Tail coat over trousers/breeches. coat (default torso), facing (lapels, collar, cuffs),
    turnback (lining shown on the tails), lapels (bool), buttons, epaulettes, wings, coat_len,
    coat_front (closed skirt front, for greatcoats / frock coats)."""
    c = u.get("coat", u.get("torso", "b49_redcoat"))
    fc = u.get("facing", shade(c))
    tb = u.get("turnback", fc)
    bt = u.get("buttons", "b49_brass")
    bottom = u.get("coat_len", 0.27)
    # tails behind and the open skirts at the sides
    for sx in (-1, 1):
        k.box((sx * 0.06, 0.07, (0.47 + bottom) / 2), (0.1, 0.03, 0.47 - bottom), c, "hips", taper=(1.0, 1.0),
              rot=(-8, sx * 4, 0))
        k.box((sx * 0.105, 0.075, (0.47 + bottom) / 2 + 0.01), (0.012, 0.034, 0.47 - bottom - 0.02), tb, "hips",
              rot=(-8, sx * 4, 0))
        k.box((sx * 0.115, -0.02, 0.4), (0.03, 0.14, 0.13), c, "hips", taper=(1, 0.8))
        if u.get("coat_front"):
            k.box((sx * 0.06, -0.075, (0.47 + bottom) / 2), (0.1, 0.03, 0.47 - bottom), c, "hips", rot=(8, 0, 0))
    k.box((0, 0.105, 0.47), (0.03, 0.02, 0.02), bt, "hips")
    # lapels / plastron, buttons, collar
    if u.get("lapels"):
        for sx in (-1, 1):
            k.box((sx * 0.045, -0.081, 0.6), (0.05, 0.012, 0.18), fc, "spine", taper=(1.25, 1))
            for z in (0.54, 0.6, 0.66):
                k.stud((sx * 0.062, -0.089, z), 0.009, bt, "spine", n=(0, -1, 0))
    elif u.get("plastron"):
        k.box((0, -0.081, 0.6), (0.11, 0.012, 0.18), fc, "spine", taper=(1.2, 1))
    else:
        for z in (0.5, 0.55, 0.6, 0.65):
            k.stud((0, -0.084, z), 0.009, bt, "spine", n=(0, -1, 0))
    if u.get("waistcoat"):
        k.box((0, -0.081, 0.53), (0.07, 0.012, 0.1), u["waistcoat"], "spine")
    k.box((0, -0.005, 0.708), (0.13, 0.115, 0.04), u.get("collar", fc), "spine", taper=(1, 1))
    for s in "RL":
        w, e = J["wrist_" + s], J["elbow_" + s]
        d = (w - e).normalized()
        k.cyl(w - d * 0.075, w - d * 0.02, 0.041, 0.041, 8, u.get("cuff", fc), "forearm." + s)
    ep = u.get("epaulettes")
    if ep:
        for sx in (-1, 1):
            k.chamfer((sx * 0.135, 0.0, 0.705), (0.08, 0.09, 0.025), ep, "spine", bevel=0.3, rot=(0, sx * 18, 0))
            k.ring((sx * 0.15, 0.0, 0.69), (sx * 0.3, 0, 1), 0.045, 8, (0.018, 0.012, 0.045),
                   u.get("epaulette_fringe", ep), "spine")
    if u.get("wings"):  # musicians' / flank company shoulder wings
        for sx in (-1, 1):
            k.chamfer((sx * 0.15, 0.0, 0.69), (0.06, 0.1, 0.04), u["wings"], "spine", bevel=0.3, rot=(0, sx * 30, 0))
    if u.get("lace"):  # chevrons of lace on the sleeves (drummers)
        for s in "RL":
            sh, el = J["shoulder_" + s], J["elbow_" + s]
            for t in (0.4, 0.7):
                p = sh.lerp(el, t)
                k.cyl(p - (el - sh).normalized() * 0.006, p + (el - sh).normalized() * 0.006, 0.047, 0.047, 8,
                      u["lace"], "upperarm." + s)


@kit.gear("b49_crossbelts", hands="")  # white crossed belts, cartridge box behind, bayonet scabbard
def g_crossbelts(k, J, u):
    c = u.get("belts", "b49_belt")
    for sg in (-1, 1):
        k.box((0, -0.086, 0.575), (0.035, 0.012, 0.32), c, "spine", rot=(0, sg * 36, 0))
        k.box((0, 0.086, 0.575), (0.035, 0.012, 0.32), c, "spine", rot=(0, sg * 36, 0))
    k.box((0, -0.094, 0.58), (0.035, 0.012, 0.035), u.get("belt_plate", "b49_brass"), "spine")
    k.chamfer((-0.06, 0.1, 0.45), (0.12, 0.06, 0.08), "black", "spine", bevel=0.2)
    k.beam((0.13, 0.0, 0.43), (0.15, 0.06, 0.28), 0.02, 0.03, "black", "hips")


@kit.gear("b49_bandolier", hands="")  # arquebusier's bandolier of powder charges ("apostles")
def g_bandolier(k, J, u):
    k.box((0, -0.084, 0.575), (0.035, 0.012, 0.32), u.get("bandolier", "leather_dark"), "spine", rot=(0, -38, 0))
    for i in range(6):
        t = (i + 0.5) / 6
        p = Vector((-0.1 + 0.2 * t, -0.094, 0.68 - 0.24 * t))
        k.cyl(p, p - Vector((0, 0, 0.05)), 0.012, 0.012, 5, u.get("apostles", "wood"), "spine")
        k.cyl(p + Vector((0, 0, 0.004)), p + Vector((0, 0, 0.012)), 0.013, 0.013, 5, "leather_dark", "spine")
    k.cyl((0.13, -0.05, 0.43), (0.15, -0.05, 0.33), 0.03, 0.04, 6, "leather_dark", "spine")  # powder flask


@kit.gear("b49_cuirass", hands="")  # steel breast- and backplate with a ridge and rivets
def g_cuirass(k, J, u):
    c, tr = u.get("cuirass", "b49_steel"), u.get("cuirass_trim", "b49_brass")
    k.chamfer((0, 0.0, 0.585), (0.245, 0.18, 0.22), c, "spine", bevel=0.28, taper=(1.15, 1.05))
    k.box((0, -0.092, 0.59), (0.016, 0.014, 0.18), shade(c), "spine")
    k.studs((0, 0.0, 0.485), (0, 0, 1), 0.112, 10, 0.009, tr, "spine", start=200, arc=140)
    k.box((0, 0.0, 0.48), (0.25, 0.185, 0.02), tr, "spine")
    if u.get("tassets"):
        for sx in (-1, 1):
            k.box((sx * 0.065, -0.07, 0.4), (0.1, 0.03, 0.12), c, "hips", taper=(1.1, 1), rot=(8, 0, 0))
            k.box((sx * 0.065, -0.085, 0.36), (0.1, 0.012, 0.012), tr, "hips", rot=(8, 0, 0))


@kit.gear("b49_ruff", hands="")  # pleated lace ruff
def g_ruff(k, J, u):
    c = u.get("ruff", "white")
    r = u.get("ruff_r", 0.1)
    k.cyl((0, -0.005, 0.7), (0, -0.005, 0.735), r, r, 14, c, "spine")
    k.ring((0, -0.005, 0.7175), (0, 0, 1), r, 14, (2 * math.pi * r / 14 * 0.7, 0.02, 0.04), shade(c), "spine")


@kit.gear("b49_sash", hands="")  # waist sash with hanging ends
def g_sash(k, J, u):
    c = u.get("sash_color", "red")
    k.box((0, 0, 0.465), (0.232, 0.168, 0.05), c, "spine")
    k.box((0.07, -0.085, 0.38), (0.04, 0.012, 0.14), c, "hips", rot=(0, -8, 0))
    k.box((0.1, -0.08, 0.38), (0.035, 0.012, 0.12), shade(c), "hips", rot=(0, 6, 0))


@kit.gear("b49_gorget", hands="")
def g_gorget(k, J, u):
    k.box((0, -0.088, 0.665), (0.08, 0.012, 0.045), u.get("gorget", "gold"), "spine", taper=(0.7, 1))


@kit.gear("b49_farthingale", hands="")  # wide jewelled court gown (Elizabeth I)
def g_farthingale(k, J, u):
    c, c2 = u.get("gown", "white"), u.get("gown2", "gold")
    k.cyl((0, 0, 0.47), (0, 0, 0.42), 0.12, 0.25, 14, c, "hips")
    k.cyl((0, 0, 0.42), (0, 0, 0.05), 0.25, 0.27, 14, c, "hips")
    k.cyl((0, 0, 0.07), (0, 0, 0.04), 0.272, 0.275, 14, c2, "hips")
    k.box((0, -0.25, 0.25), (0.13, 0.04, 0.38), u.get("gown_panel", c2), "hips", taper=(0.6, 1))
    for i, z in enumerate((0.15, 0.27, 0.38)):
        k.studs((0, 0, z), (0, 0, 1), 0.262, 12, 0.012, u.get("pearls", "white"), "hips", start=i * 15)
    k.box((0, -0.08, 0.57), (0.09, 0.012, 0.2), c2, "spine", taper=(1.4, 1))  # stomacher
    k.studs((0, -0.005, 0.69), (0, 0.25, 1), 0.09, 10, 0.011, u.get("pearls", "white"), "spine", start=200, arc=140)
    for s in "RL":  # puffed sleeves
        sh, el = J["shoulder_" + s], J["elbow_" + s]
        k.ico(sh.lerp(el, 0.45), (0.065, 0.065, 0.085), c, "upperarm." + s)


@kit.gear("b49_samurai", hands="")  # sode shoulder plates + kusazuri skirt plates in laced rows
def g_samurai(k, J, u):
    c, lace = u.get("armor_color", "b49_lacquer"), u.get("lacing", "red")
    for s in "RL":
        sh, el = J["shoulder_" + s], J["elbow_" + s]
        sx = -1 if s == "R" else 1
        d = (el - sh).normalized()
        for i in range(2):
            p = sh + d * (0.025 + 0.045 * i) + Vector((sx * 0.03, 0, 0))
            k.box(p, (0.018, 0.1, 0.044), c if i % 2 == 0 else lace, "upperarm." + s, rot=(0, sx * 12, 0))
    for i in range(6):
        a = math.radians(-90 + 60 * i + 30)
        p = Vector((math.cos(a) * 0.14, math.sin(a) * 0.12, 0.38))
        for j in range(2):
            k.box(p + Vector((0, 0, -j * 0.04)), (0.1, 0.022, 0.042), c if j % 2 == 0 else lace, "hips",
                  rot=(0, 0, math.degrees(a) + 90))
    for z in (0.5, 0.56, 0.62):  # dō lacing rows
        k.box((0, -0.083, z), (0.22, 0.008, 0.012), lace, "spine")
    if u.get("do_mon"):
        kit.EMBLEMS[u["do_mon"]](k, Vector((0, -0.09, 0.6)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)),
                                 {"emblem_scale": 0.4}, u.get("mon_color", "gold"), "spine")


@kit.gear("b49_do", hands="")  # ashigaru okegawa-dō with the clan mon on the chest
def g_do(k, J, u):
    c = u.get("do_color", "b49_lacquer")
    k.chamfer((0, 0.0, 0.575), (0.24, 0.175, 0.2), c, "spine", bevel=0.25, taper=(1.12, 1.05))
    for z in (0.52, 0.58, 0.64):
        k.box((0, -0.088, z), (0.2, 0.006, 0.008), shade(c) if c != "b49_lacquer" else "iron_dark", "spine")
    for sx in (-1, 1):
        k.box((sx * 0.065, -0.07, 0.4), (0.09, 0.03, 0.1), c, "hips", rot=(8, 0, 0))
    if u.get("do_mon"):
        kit.EMBLEMS[u["do_mon"]](k, Vector((0, -0.094, 0.6)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)),
                                 {"emblem_scale": 0.42}, u.get("mon_color", "gold"), "spine")


@kit.gear("b49_sashimono", hands="")  # back banner on a pole
def g_sashimono(k, J, u):
    f = u.get("sashimono", "white")
    pole0, top = Vector((0.0, 0.11, 0.48)), Vector((0.0, 0.13, 1.28))
    k.cyl(pole0, top, 0.01, 0.01, 5, "b49_lacquer", "spine")
    k.cyl(top + Vector((0, 0, -0.02)), top + Vector((0, 0, -0.02)) + Vector((0.13, 0, 0)), 0.008, 0.008, 4, "b49_lacquer", "spine")
    c = top + Vector((0.065, 0.005, -0.2))
    k.box(c, (0.14, 0.01, 0.34), f, "spine")
    if u.get("sashimono_band"):
        k.box(c + Vector((0, 0, 0.13)), (0.142, 0.014, 0.06), u["sashimono_band"], "spine")
    mon = u.get("sashimono_mon")
    if mon:
        for sg in (-1, 1):
            kit.EMBLEMS[mon](k, c + Vector((0, sg * 0.007, -0.02)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, sg, 0)),
                             {"emblem_scale": 0.55, "emblem_color2": f}, u.get("mon_color", "black"), "spine")


@kit.gear("b49_tartan", hands="")  # sett stripes on the kilt, sporran, plaid over the shoulder
def g_tartan(k, J, u):
    hb = u.get("skirt_bottom", 0.29)
    c1, c2 = u.get("sett", "b49_green_dark"), u.get("sett2", "black")
    k.ring((0, 0, (0.47 + hb) / 2), (0, 0, 1), 0.137, 10, (0.016, 0.012, 0.47 - hb), c1, "hips", start=8)
    k.ring((0, 0, hb + 0.06), (0, 0, 1), 0.148, 10, (0.08, 0.01, 0.012), c2, "hips")
    k.box((0, -0.15, hb + 0.08), (0.08, 0.03, 0.09), u.get("sporran", "b49_cowhide"), "hips", taper=(0.8, 1))
    for sx in (-0.02, 0.02):
        k.box((sx, -0.165, hb + 0.03), (0.012, 0.01, 0.06), "black", "hips")
    if u.get("plaid", True):
        k.box((0.04, 0.0, 0.6), (0.06, 0.17, 0.3), u.get("plaid_color", u.get("kilt", "b49_green_dark")), "spine",
              rot=(0, 34, 0))


@kit.gear("b49_zulu_regalia", hands="")  # cow-tail fringes on arms and legs, hide aprons
def g_zulu(k, J, u):
    tail = u.get("cowtails", "b49_cowhide")
    for s in "RL":
        sh, el = J["shoulder_" + s], J["elbow_" + s]
        k.ring(sh.lerp(el, 0.6), (el - sh), 0.05, 6, (0.024, 0.016, 0.07), tail, "upperarm." + s)
        kn = J["knee_" + s]
        k.ring(kn + Vector((0, 0, -0.04)), (0, 0, 1), 0.048, 6, (0.024, 0.016, 0.08), tail, "shin." + s)
    ap = u.get("apron", "b49_fur_brown")
    k.box((0, -0.12, 0.38), (0.16, 0.02, 0.16), ap, "hips", taper=(1.0, 0.8))
    k.box((0, 0.12, 0.35), (0.2, 0.02, 0.22), u.get("apron_back", "b49_cowhide_brown"), "hips")
    for x in (-0.05, 0.0, 0.05):
        k.box((x, -0.128, 0.31), (0.03, 0.012, 0.06), shade(ap), "hips", taper=(0.3, 1), rot=(180, 0, 0))
    if u.get("cape_feathers"):
        k.chamfer((0, 0.0, 0.69), (0.3, 0.2, 0.06), u["cape_feathers"], "spine", bevel=0.35)
        k.ring((0, 0.0, 0.65), (0, 0, 1), 0.13, 10, (0.05, 0.02, 0.08), u["cape_feathers"], "spine")


@kit.gear("b49_feather_suit", hands="")  # tlahuiztli feather rows on chest, arms and thighs
def g_feather_suit(k, J, u):
    c1, c2 = u.get("feather", "b49_feather_white"), u.get("feather2", "leather")
    for i, z in enumerate((0.5, 0.56, 0.62, 0.68)):
        k.ring((0, 0, z), (0, 0, 1), 0.12 + (z - 0.5) * 0.15, 10, (0.06, 0.02, 0.05), c1 if i % 2 else c2, "spine",
               start=i * 15)
    for s in "RL":
        for bn, a_, b_ in (("upperarm." + s, "shoulder_" + s, "elbow_" + s), ("thigh." + s, "hip_" + s, "knee_" + s)):
            A, B = J[a_], J[b_]
            k.ring(A.lerp(B, 0.5), B - A, 0.05, 6, (0.03, 0.016, 0.06), c2, bn)


@kit.gear("b49_quilted", hands="")  # ichcahuipilli / jack: quilted cotton armour lines
def g_quilted(k, J, u):
    c = shade(u.get("torso", "white"))
    for z in (0.5, 0.56, 0.62):
        k.box((0, -0.08, z), (0.22, 0.006, 0.008), c, "spine")
    for x in (-0.06, 0.0, 0.06):
        k.box((x, -0.08, 0.57), (0.006, 0.006, 0.2), c, "spine")


@kit.gear("b49_pelisse", hands="")  # hussar pelisse slung over the left shoulder
def g_pelisse(k, J, u):
    c, fur = u.get("pelisse", "b49_navy"), u.get("pelisse_fur", "b49_fur_black")
    k.box((0.1, 0.06, 0.55), (0.12, 0.08, 0.3), c, "spine", rot=(0, -10, 0))
    k.box((0.1, 0.06, 0.4), (0.13, 0.09, 0.04), fur, "spine", rot=(0, -10, 0))
    k.box((0.07, 0.02, 0.7), (0.15, 0.17, 0.035), fur, "spine")


@kit.gear("b49_beard_fuses", hands="")  # Blackbeard: braided beard with slow-match fuses smoking in it
def g_beard_fuses(k, J, u):
    b = u.get("beard", "hair_black")
    k.box((0, -0.08, 0.64), (0.17, 0.08, 0.12), b, "head", taper=(1.2, 1))
    for sx in (-0.05, 0.0, 0.05):
        k.cyl((sx, -0.1, 0.62), (sx * 1.2, -0.11, 0.55), 0.016, 0.01, 5, b, "head")
        k.cyl((sx * 1.2, -0.11, 0.55), (sx * 1.2, -0.11, 0.535), 0.012, 0.012, 5, "red", "head")
    for sx in (-1, 1):
        p = Vector((sx * 0.1, -0.02, 0.9))
        k.cyl(p, p + Vector((sx * 0.03, 0.0, -0.16)), 0.008, 0.008, 4, "linen_dark", "head")
        k.ico(p + Vector((sx * 0.03, 0.0, -0.17)), 0.015, "glow_orange", "head")
        k.ico(p + Vector((sx * 0.035, -0.01, -0.12)), 0.03, "b49_smoke", "head")


@kit.gear("b49_jolly_roger", hands="")  # skull and crossbones on the boss's back banner
def g_jolly(k, J, u):
    c = Vector((0.0, 0.16, 1.42)) + Vector(u.get("boss_banner_offset", (0, 0, 0))) + Vector((0, 0.01, -0.24))
    for sy in (-1, 1):
        f = c + Vector((0, sy * 0.012, 0))
        k.chamfer(f + Vector((0, 0, 0.04)), (0.075, 0.008, 0.07), "white", "spine", bevel=0.3)
        k.box(f + Vector((0, 0, -0.005)), (0.045, 0.008, 0.03), "white", "spine")
        for sx in (-1, 1):
            k.box(f + Vector((sx * 0.017, sy * 0.002, 0.045)), (0.018, 0.008, 0.018), "black", "spine")
            k.box(f + Vector((0, 0, -0.07)), (0.17, 0.008, 0.022), "white", "spine", rot=(0, sx * 35, 0))


@kit.gear("b49_kanmuri", hands="")  # big jinbaori surcoat collar flare (boss)
def g_kanmuri(k, J, u):
    c = u.get("jinbaori", "red")
    k.box((0, 0.09, 0.5), (0.27, 0.04, 0.42), c, "spine", taper=(0.95, 1), rot=(-6, 0, 0))
    k.chamfer((0, 0.02, 0.695), (0.3, 0.18, 0.04), c, "spine", bevel=0.3)
    if u.get("jinbaori_mon"):
        kit.EMBLEMS[u["jinbaori_mon"]](k, Vector((0, 0.115, 0.55)), Vector((-1, 0, 0)), Vector((0, 0, 1)),
                                       Vector((0, 1, 0)), {"emblem_scale": 0.8}, u.get("mon_color", "gold"), "spine")


# ---------------------------------------------------------------------------------
# helmets and hats (head space; head centre ~(0, 0, 0.84), crown top ~0.95)
# ---------------------------------------------------------------------------------
def _plume(k, base, tip, c, r=0.03):
    k.cyl(base, tip, r, r * 0.4, 6, c, "head")


@kit.helmet("b49_morion")  # Spanish comb morion: high comb, brim curving up front and back
def h_morion(k, u):
    M, tr = u.get("helmet_color", "b49_steel"), u.get("helmet_trim", "b49_brass")
    k.chamfer((0, 0.0, 0.935), (0.24, 0.24, 0.14), M, "head", bevel=0.4)
    k.cyl((0, 0, 0.872), (0, 0, 0.884), 0.17, 0.17, 12, M, "head")
    for sy in (-1, 1):  # upturned peaks
        k.box((0, sy * 0.17, 0.9), (0.1, 0.06, 0.012), M, "head", taper=(0.4, 1), rot=(sy * -35, 0, 0))
    pts = [(math.cos(math.radians(a)) * 0.13, math.sin(math.radians(a)) * 0.085) for a in range(0, 181, 20)]
    k.prism(pts, Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 0, 0.965)), 0.018, M, "head")
    k.box((0, 0, 0.965), (0.022, 0.27, 0.012), tr, "head")
    k.studs((0, 0, 0.88), (0, 0, 1), 0.125, 10, 0.009, tr, "head")
    if u.get("plume"):
        _plume(k, Vector((0, 0.1, 0.95)), Vector((0, 0.2, 1.08)), u["plume"], 0.035)


@kit.helmet("b49_cabasset")  # pear-shaped cabasset with a stalk and narrow brim
def h_cabasset(k, u):
    M, tr = u.get("helmet_color", "b49_steel"), u.get("helmet_trim", "b49_brass")
    k.cyl((0, 0, 0.87), (0, 0, 0.98), 0.125, 0.105, 10, M, "head")
    k.cyl((0, 0, 0.98), (0, 0, 1.06), 0.105, 0.03, 10, M, "head")
    k.cyl((0, 0.0, 1.06), (0, 0.02, 1.09), 0.012, 0.006, 5, M, "head")
    k.cyl((0, 0, 0.866), (0, 0, 0.878), 0.155, 0.155, 12, M, "head")
    k.studs((0, 0, 0.885), (0, 0, 1), 0.122, 10, 0.009, tr, "head")


@kit.helmet("b49_eagle")  # Aztec eagle-warrior headdress: the face looks out of the open beak
def h_eagle(k, u):
    F, beak = u.get("helmet_color", "b49_feather_white"), u.get("beak", "gold")
    k.chamfer((0, 0.02, 0.93), (0.26, 0.27, 0.17), F, "head", bevel=0.35)
    k.box((0, 0.1, 0.8), (0.24, 0.08, 0.2), F, "head")
    for sx in (-1, 1):
        k.box((sx * 0.12, 0.0, 0.82), (0.03, 0.18, 0.15), F, "head")
        k.ico((sx * 0.1, -0.1, 0.99), 0.022, "white", "head")
        k.ico((sx * 0.105, -0.115, 0.99), 0.012, "black", "head")
    # upper beak hooked over the brow, lower beak under the chin
    k.beam((0, -0.08, 0.98), (0, -0.22, 0.95), 0.12, 0.07, beak, "head", taper=(0.45, 0.6))
    k.beam((0, -0.215, 0.955), (0, -0.235, 0.9), 0.05, 0.03, beak, "head", taper=(0.3, 0.6))
    k.beam((0, -0.06, 0.735), (0, -0.17, 0.74), 0.11, 0.035, beak, "head", taper=(0.5, 0.6))
    k.box((0, -0.1, 0.96), (0.14, 0.05, 0.02), u.get("helmet_trim", "red"), "head")
    for i in range(5):  # crest feathers fanning behind
        a = math.radians(-50 + i * 25)
        k.box((math.sin(a) * 0.05, 0.12, 1.02), (0.035, 0.012, 0.18), u.get("crest", "b49_quetzal") if i % 2 == 0 else F,
              "head", taper=(0.5, 1), rot=(-30, math.degrees(a), 0))


@kit.helmet("b49_jaguar")  # jaguar-warrior head: the jaws open over the face, ears, spotted pelt
def h_jaguar(k, u):
    F, sp = u.get("helmet_color", "b49_jaguar"), u.get("spots", "b49_spot")
    k.chamfer((0, 0.02, 0.93), (0.26, 0.27, 0.17), F, "head", bevel=0.35)
    k.box((0, 0.1, 0.79), (0.25, 0.08, 0.24), F, "head")
    for sx in (-1, 1):
        k.box((sx * 0.125, 0.0, 0.8), (0.03, 0.18, 0.18), F, "head")
        k.box((sx * 0.09, 0.02, 1.03), (0.05, 0.03, 0.06), F, "head", taper=(0.4, 1))  # ears
        k.ico((sx * 0.07, -0.18, 1.01), 0.016, "glow_amber", "head")                   # eyes
    k.beam((0, -0.08, 0.98), (0, -0.21, 0.975), 0.18, 0.08, F, "head", taper=(0.75, 0.7))   # snout
    k.box((0, -0.215, 0.98), (0.05, 0.02, 0.03), "black", "head")
    for sx in (-0.05, 0.05):
        k.cyl((sx, -0.2, 0.94), (sx, -0.2, 0.9), 0.012, 0.0, 4, "teeth", "head")            # fangs
    k.beam((0, -0.05, 0.72), (0, -0.15, 0.73), 0.14, 0.035, F, "head", taper=(0.7, 0.6))
    for (x, y, z) in ((0.05, 0.1, 0.99), (-0.06, 0.06, 1.0), (0.11, -0.02, 0.92), (-0.12, 0.05, 0.88),
                      (0.0, 0.14, 0.88), (0.1, 0.12, 0.8), (-0.08, -0.12, 0.99)):
        k.stud((x, y, z), 0.02, sp, "head")
    if u.get("plume"):
        for sx in (-1, 1):
            _plume(k, Vector((sx * 0.04, 0.1, 1.0)), Vector((sx * 0.08, 0.2, 1.18)), u["plume"], 0.03)


@kit.helmet("b49_quetzal")  # headband with a tall fan of quetzal feathers
def h_quetzal(k, u):
    b = u.get("band", "red")
    k.box((0, 0, 0.9), (0.24, 0.23, 0.04), b, "head")
    k.box((0, -0.118, 0.9), (0.05, 0.01, 0.04), u.get("helmet_trim", "gold"), "head")
    n = u.get("feather_n", 5)
    for i in range(n):
        a = math.radians(-40 + i * 80 / max(1, n - 1))
        c = u.get("crest", "b49_quetzal") if i % 2 == 0 else u.get("crest2", "red")
        k.box((math.sin(a) * 0.06, 0.08, 1.05), (0.035, 0.012, 0.26), c, "head", taper=(0.4, 1),
              rot=(-20, math.degrees(a), 0))


@kit.helmet("b49_bork")  # janissary börk: tall white felt cap, the fold hanging down the back, spoon holder
def h_bork(k, u):
    c = u.get("helmet_color", "b49_feather_white")
    k.cyl((0, 0, 0.86), (0, 0, 0.92), 0.13, 0.13, 10, u.get("helmet_trim", "b49_brass"), "head")
    k.cyl((0, 0.01, 0.92), (0, 0.05, 1.12), 0.12, 0.09, 10, c, "head")
    k.beam((0, 0.06, 1.1), (0, 0.17, 0.72), 0.17, 0.035, c, "head", taper=(0.9, 1))
    k.box((0, -0.13, 0.95), (0.05, 0.02, 0.12), u.get("helmet_trim", "b49_brass"), "head", taper=(0.7, 1))
    if u.get("plume"):
        _plume(k, Vector((0, -0.13, 1.0)), Vector((0, -0.12, 1.22)), u["plume"], 0.025)


@kit.helmet("b49_turban")  # wrapped turban, optional red kavuk crown
def h_turban(k, u):
    c = u.get("helmet_color", "white")
    k.ico((0, 0.0, 0.93), (0.15, 0.15, 0.1), c, "head", sub=1)
    k.ring((0, 0, 0.91), (0, 0.1, 1), 0.13, 8, (0.06, 0.04, 0.03), shade(c), "head")
    if u.get("kavuk"):
        k.cyl((0, 0, 0.97), (0, 0, 1.07), 0.07, 0.05, 8, u["kavuk"], "head")
    if u.get("plume"):
        _plume(k, Vector((0, -0.13, 0.96)), Vector((0.02, -0.12, 1.12)), u["plume"], 0.022)


@kit.helmet("b49_turban_helm")  # sipahi-style conical helmet over a turban wrap
def h_turban_helm(k, u):
    M = u.get("helmet_color", "b49_steel")
    k.ring((0, 0, 0.89), (0, 0, 1), 0.13, 8, (0.06, 0.05, 0.04), u.get("turban", "white"), "head")
    k.cyl((0, 0, 0.9), (0, 0, 1.02), 0.12, 0.07, 10, M, "head")
    k.cyl((0, 0, 1.02), (0, 0, 1.12), 0.07, 0.0, 10, M, "head")
    k.box((0, -0.12, 0.84), (0.016, 0.014, 0.12), M, "head")
    kit.cheek_guards(k, M, u.get("helmet_trim", "b49_brass"), x=0.115, y=-0.02, z=0.79, d=0.07, h=0.1)


@kit.helmet("b49_flatcap")  # Tudor flat cap with a feather
def h_flatcap(k, u):
    c = u.get("helmet_color", "black")
    k.cyl((0, 0.0, 0.89), (0, 0.0, 0.93), 0.12, 0.17, 12, c, "head")
    k.cyl((0, 0.0, 0.93), (0, 0.0, 0.95), 0.17, 0.12, 12, c, "head")
    if u.get("plume"):
        _plume(k, Vector((0.1, 0.02, 0.94)), Vector((0.17, 0.12, 1.04)), u["plume"], 0.02)


@kit.helmet("b49_jingasa")  # ashigaru conical lacquered hat with the mon on the front
def h_jingasa(k, u):
    c = u.get("helmet_color", "b49_lacquer")
    k.cyl((0, 0, 0.89), (0, 0, 1.0), 0.22, 0.0, 12, c, "head")
    k.cyl((0, 0, 0.885), (0, 0, 0.895), 0.222, 0.222, 12, shade(c) if c != "b49_lacquer" else "iron_dark", "head")
    if u.get("emblem"):
        kit.EMBLEMS[u["emblem"]](k, Vector((0, -0.13, 0.95)), Vector((1, 0, 0)), Vector((0, -0.45, 1)).normalized(),
                                 Vector((0, -1, 0.45)).normalized(), {"emblem_scale": 0.38},
                                 u.get("mon_color", "gold"), "head")
    for sx in (-1, 1):
        k.box((sx * 0.1, -0.03, 0.8), (0.006, 0.006, 0.12), "linen", "head")


@kit.helmet("b49_kabuto")  # samurai helmet: ribbed bowl, flared shikoro, fukigaeshi, maedate crest
def h_kabuto(k, u):
    M, tr = u.get("helmet_color", "b49_lacquer"), u.get("helmet_trim", "gold")
    lace = u.get("lacing", "red")
    k.chamfer((0, 0.005, 0.935), (0.25, 0.25, 0.15), M, "head", bevel=0.42)
    for i in range(6):
        a = math.radians(30 * i)
        k.box((0, 0, 0.97), (0.01, 0.25, 0.012), tr if i == 0 else shade(M) if M != "b49_lacquer" else "iron_dark",
              "head", rot=(0, 0, math.degrees(a)))
    k.cyl((0, 0, 0.86), (0, 0, 0.875), 0.14, 0.14, 12, tr, "head")
    for i in range(2):  # shikoro: flaring neck guard rows (open at the face)
        z = 0.86 - i * 0.045
        r = 0.135 + i * 0.022
        k.cyl((0, 0.02, z), (0, 0.025, z - 0.042), r, r + 0.018, 12, M if i % 2 == 0 else lace, "head")
    for sx in (-1, 1):  # fukigaeshi
        k.box((sx * 0.14, -0.09, 0.87), (0.03, 0.08, 0.07), M, "head", rot=(0, sx * -30, sx * 30))
        k.box((sx * 0.15, -0.11, 0.87), (0.012, 0.03, 0.03), tr, "head", rot=(0, 0, sx * 30))
    k.box((0, -0.13, 0.88), (0.2, 0.04, 0.012), M, "head")  # visor
    crest = u.get("maedate", "crescent")
    if crest == "crescent":
        pts = [(math.cos(math.radians(a)) * 0.12 * r, math.sin(math.radians(a)) * 0.07 * r + (0.02 if r < 1 else 0))
               for r, rng in ((1.0, range(190, 351, 20)), (0.78, range(340, 199, -20))) for a in rng]
        k.prism([(x, -y) for x, y in pts], Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)),
                Vector((0, -0.14, 0.97)), 0.01, tr, "head")
    elif crest == "kuwagata":  # antler horns
        for sx in (-1, 1):
            k.beam((sx * 0.03, -0.14, 0.9), (sx * 0.1, -0.16, 1.12), 0.024, 0.01, tr, "head", taper=(0.5, 1))
            k.beam((sx * 0.1, -0.16, 1.12), (sx * 0.08, -0.16, 1.2), 0.012, 0.01, tr, "head")
    elif crest == "fern":  # Ieyasu's shida (fern-leaf) crest: a wide spray
        for i in range(7):
            a = math.radians(-60 + 20 * i)
            k.leaf(Vector((0, -0.14, 0.94)), Vector((math.sin(a), -0.15, math.cos(a))), 0.18, 0.03, 0.006, tr, "head")
    if crest:
        k.box((0, -0.135, 0.92), (0.04, 0.015, 0.05), tr, "head")
    if u.get("menpo"):  # face mask over mouth and chin, with a moustache
        mp = u.get("menpo")
        k.box((0, -0.11, 0.77), (0.15, 0.04, 0.09), mp, "head", taper=(0.8, 1))
        k.box((0, -0.135, 0.795), (0.07, 0.012, 0.012), "black", "head")
        k.box((0, -0.13, 0.81), (0.03, 0.02, 0.04), mp, "head", taper=(0.6, 0.6))
        for sx in (-1, 1):
            k.box((sx * 0.1, -0.07, 0.78), (0.03, 0.06, 0.08), mp, "head")


@kit.helmet("b49_hachimaki")  # headband with the knot and tails behind
def h_hachimaki(k, u):
    c = u.get("band", "white")
    k.box((0, 0, 0.9), (0.235, 0.225, 0.03), c, "head")
    k.ico((0, 0.12, 0.905), 0.02, c, "head")
    for sx in (-1, 1):
        k.box((sx * 0.02, 0.13, 0.86), (0.02, 0.01, 0.08), c, "head", rot=(15, sx * 20, 0))
    if u.get("hachimaki_disc"):
        k.cyl((0, -0.112, 0.9), (0, -0.118, 0.9), 0.02, 0.02, 8, u["hachimaki_disc"], "head")


@kit.helmet("b49_jeonrip")  # Joseon military felt hat: wide brim, domed crown, tassel and feather
def h_jeonrip(k, u):
    c = u.get("helmet_color", "black")
    k.cyl((0, 0, 0.885), (0, 0, 0.895), 0.24, 0.24, 14, c, "head")
    k.chamfer((0, 0, 0.95), (0.21, 0.21, 0.13), c, "head", bevel=0.45)
    k.cyl((0, 0, 1.01), (0, 0, 1.04), 0.03, 0.015, 6, u.get("helmet_trim", "gold"), "head")
    k.box((0, 0.0, 0.985), (0.05, 0.05, 0.08), u.get("tassel", "red"), "head", taper=(0.4, 0.4), rot=(180, 0, 0))
    if u.get("plume"):
        _plume(k, Vector((0.06, 0.04, 0.98)), Vector((0.16, 0.12, 1.14)), u["plume"], 0.02)
    for sx in (-1, 1):  # chin string of beads
        k.box((sx * 0.105, -0.04, 0.8), (0.008, 0.008, 0.16), u.get("beads", "b49_jade"), "head")


@kit.helmet("b49_korean_helm")  # Joseon helmet: tall riveted bowl, spike and tassel, hanging side flaps
def h_korean_helm(k, u):
    M, tr = u.get("helmet_color", "b49_lacquer"), u.get("helmet_trim", "gold")
    k.cyl((0, 0, 0.865), (0, 0, 1.0), 0.13, 0.11, 10, M, "head")
    k.chamfer((0, 0, 1.0), (0.22, 0.22, 0.06), M, "head", bevel=0.4)
    k.cyl((0, 0, 1.02), (0, 0, 1.16), 0.012, 0.004, 5, tr, "head")
    k.ico((0, 0, 1.04), (0.04, 0.04, 0.05), u.get("tassel", "red"), "head")
    k.box((0, -0.14, 0.875), (0.22, 0.05, 0.012), tr, "head")  # visor
    for i in range(3):
        kit.helm_band(k, 0.89 + i * 0.045, 0.13 - i * 0.006, tr, h=0.01, sides=10)
    flap = u.get("flap", "b49_navy")
    for sx in (-1, 1):
        k.box((sx * 0.13, 0.03, 0.77), (0.03, 0.15, 0.17), flap, "head", taper=(1, 1.15))
    k.box((0, 0.13, 0.77), (0.24, 0.03, 0.17), flap, "head")
    k.studs((0, 0.01, 0.75), (0, 0, 1), 0.14, 8, 0.01, tr, "head", start=90, arc=180)


@kit.helmet("b49_tricorn")  # cocked hat: three brims turned up into a triangle, point to the front
def h_tricorn(k, u):
    c, lace = u.get("helmet_color", "black"), u.get("helmet_trim")
    k.cyl((0, 0.005, 0.88), (0, 0.005, 0.99), 0.122, 0.112, 10, c, "head")
    R = 0.215
    corners = [Vector((math.cos(math.radians(a)) * R, math.sin(math.radians(a)) * R + 0.01, 0.0))
               for a in (-90, 30, 150)]
    k.prism([(p.x, p.y) for p in corners], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)),
            Vector((0, 0, 0.88)), 0.014, c, "head")
    for i in range(3):
        p0, p1 = corners[i], corners[(i + 1) % 3]
        mid = (p0 + p1) / 2
        out = Vector((mid.x, mid.y - 0.01, 0)).normalized()
        along = (p1 - p0).normalized()
        L = (p1 - p0).length
        M = kit.basis_mat(along, out.cross(along) * -1, Vector((0, 0, 1)), mid * 0.93 + Vector((0, 0, 0.93)))
        M = M @ kit.euler((-16, 0, 0))
        k.box(None, (L * 0.92, 0.022, 0.1), c, "head", taper=(1.06, 1), mat=M)
        if lace:
            k.box(None, (L * 0.96, 0.026, 0.014), lace, "head", mat=M @ kit.T((0, 0, 0.05)))
    if u.get("cockade"):
        k.cyl((0.07, -0.135, 0.95), (0.075, -0.15, 0.95), 0.025, 0.025, 8, u["cockade"], "head")
    if u.get("plume"):
        for sx in (-1, 1):
            k.ico((sx * 0.1, 0.06, 0.985), (0.04, 0.04, 0.03), u["plume"], "head")


@kit.helmet("b49_bicorne")  # bicorne: worn athwart (side to side) or fore-and-aft
def h_bicorne(k, u):
    c, lace = u.get("helmet_color", "black"), u.get("helmet_trim", "gold")
    fa = u.get("bicorne_fore_aft", False)
    k.cyl((0, 0.005, 0.88), (0, 0.005, 0.95), 0.12, 0.115, 10, c, "head")
    U = Vector((0, 1, 0)) if fa else Vector((1, 0, 0))
    N = Vector((1, 0, 0)) if fa else Vector((0, -1, 0))
    w = u.get("bicorne_w", 0.2)
    pts = [(math.cos(math.radians(a)) * w, math.sin(math.radians(a)) * 0.13) for a in range(0, 181, 18)]
    k.prism(pts, U, Vector((0, 0, 1)), N, Vector((0, 0.005, 0.89)), 0.07, c, "head")
    if lace:
        pts2 = [(math.cos(math.radians(a)) * (w + 0.004), math.sin(math.radians(a)) * 0.134) for a in range(0, 181, 18)]
        k.prism(pts2, U, Vector((0, 0, 1)), N, Vector((0, 0.005, 0.887)), 0.075, lace, "head")
        k.prism(pts, U, Vector((0, 0, 1)), N, Vector((0, 0.005, 0.893)), 0.08, c, "head")
    cp = (Vector((0.037, -0.07, 0.98)) if fa else Vector((0.07, -0.042, 0.97)))
    if u.get("cockade"):
        nn = Vector((1, 0, 0)) if fa else Vector((0, -1, 0))
        k.cyl(cp, cp + nn * 0.012, 0.03, 0.03, 8, u["cockade"], "head")
        if u.get("cockade2"):
            k.cyl(cp + nn * 0.01, cp + nn * 0.016, 0.018, 0.018, 8, u["cockade2"], "head")
    if u.get("plume"):
        k.ring((0, 0.005, 0.995), U, 0.06, 6, (0.05, 0.05, 0.04), u["plume"], "head", arc=180)


@kit.helmet("b49_mitre")  # grenadier mitre: tall brass front plate, cloth back, pompom (fusilier: short)
def h_mitre(k, u):
    H = u.get("mitre_h", 0.27)
    plate, cloth = u.get("helmet_color", "b49_brass"), u.get("helmet_cloth", "b49_redcoat")
    k.cyl((0, 0.01, 0.87), (0, 0.03, 0.87 + H * 0.85), 0.122, 0.05, 8, cloth, "head")
    k.box((0, -0.105, 0.87 + H * 0.45), (0.21, 0.016, H * 0.95), plate, "head", taper=(0.25, 1), rot=(-8, 0, 0))
    k.box((0, -0.11, 0.9), (0.22, 0.02, 0.05), u.get("helmet_trim", shade(plate)), "head")
    k.ico((0, -0.05, 0.87 + H * 0.95), 0.035, u.get("pompom", "white"), "head")
    k.ico((0, -0.115, 0.87 + H * 0.4), 0.032, u.get("mitre_badge", "b49_belt"), "head")
    k.cyl((0, 0.01, 0.865), (0, 0.01, 0.885), 0.128, 0.128, 8, u.get("headband", cloth), "head")


@kit.helmet("b49_bearskin")  # tall fur cap, optional brass plate, plume, cords
def h_bearskin(k, u):
    fur = u.get("helmet_color", "b49_fur_black")
    H = u.get("bearskin_h", 0.3)
    k.cyl((0, 0.01, 0.86), (0, 0.01, 0.86 + H), 0.13, 0.15, 9, fur, "head")
    k.chamfer((0, 0.01, 0.86 + H), (0.3, 0.3, 0.07), fur, "head", bevel=0.45)
    if u.get("bearskin_plate"):
        k.box((0, -0.13, 0.86 + H * 0.33), (0.13, 0.014, 0.12), u["bearskin_plate"], "head", taper=(0.7, 1))
    if u.get("plume"):
        k.cyl((0.13, 0.01, 0.86 + H * 0.5), (0.15, 0.03, 0.86 + H * 1.15), 0.03, 0.022, 6, u["plume"], "head")
        if u.get("plume2"):
            k.cyl((0.15, 0.03, 0.86 + H * 1.05), (0.155, 0.035, 0.86 + H * 1.2), 0.03, 0.01, 6, u["plume2"], "head")
    if u.get("cords"):
        k.box((0, -0.14, 0.86 + H * 0.65), (0.24, 0.01, 0.014), u["cords"], "head", rot=(0, 18, 0))
    if u.get("cockade"):
        k.cyl((0.13, -0.02, 0.86 + H * 0.45), (0.15, -0.02, 0.86 + H * 0.45), 0.025, 0.025, 8, u["cockade"], "head")


@kit.helmet("b49_shako")  # shako: stovepipe (default) or belgic (raised false front)
def h_shako(k, u):
    c = u.get("helmet_color", "black")
    H = u.get("shako_h", 0.18)
    flare = 1.0 if u.get("shako_style") == "stovepipe" else 1.1
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.87 + H), 0.125, 0.125 * flare, 10, c, "head")
    k.cyl((0, 0.005, 0.87 + H), (0, 0.005, 0.882 + H), 0.125 * flare, 0.125 * flare, 10,
          u.get("shako_top", shade(c) if c != "black" else "leather_dark"), "head")
    if u.get("shako_style") == "belgic":
        k.box((0, -0.11, 0.87 + H + 0.03), (0.2, 0.014, 0.1), c, "head", taper=(0.7, 1))
    k.box((0, -0.12, 0.865), (0.22, 0.08, 0.012), "black", "head", rot=(12, 0, 0))  # peak
    k.box((0, -0.128, 0.87 + H * 0.45), (0.07, 0.012, 0.08), u.get("helmet_trim", "b49_brass"), "head", taper=(0.7, 1))
    if u.get("shako_band"):
        k.cyl((0, 0.005, 0.87 + H - 0.02), (0, 0.005, 0.87 + H), 0.128 * flare, 0.128 * flare, 10, u["shako_band"], "head")
    if u.get("cords"):
        k.box((0, -0.13, 0.87 + H * 0.22), (0.24, 0.01, 0.012), u["cords"], "head", rot=(0, 15, 0))
    if u.get("plume"):
        k.cyl((0, -0.105, 0.87 + H), (0, -0.1, 0.87 + H + 0.13), 0.022, 0.03, 6, u["plume"], "head")
    elif u.get("pompom"):
        k.ico((0, -0.11, 0.9 + H), 0.03, u["pompom"], "head")
    if u.get("cockade"):
        k.cyl((0, -0.118, 0.87 + H - 0.03), (0, -0.132, 0.87 + H - 0.03), 0.025, 0.025, 8, u["cockade"], "head")


@kit.helmet("b49_tarleton")  # light dragoon leather helmet with a fur crest and turban
def h_tarleton(k, u):
    c = u.get("helmet_color", "black")
    k.chamfer((0, 0.01, 0.93), (0.25, 0.25, 0.15), c, "head", bevel=0.4)
    k.box((0, -0.13, 0.87), (0.2, 0.07, 0.012), c, "head", rot=(10, 0, 0))
    k.cyl((0, 0.01, 0.88), (0, 0.01, 0.92), 0.13, 0.13, 10, u.get("turban", "b49_navy"), "head")
    for i in range(4):  # crest: forward-sweeping fur ridge
        y = 0.1 - i * 0.06
        k.chamfer((0, y, 1.0 + 0.012 * i), (0.07, 0.09, 0.09), u.get("crest", "b49_fur_black"), "head", bevel=0.4)
    if u.get("plume"):
        _plume(k, Vector((0.12, 0.0, 0.92)), Vector((0.14, 0.02, 1.1)), u["plume"], 0.022)


@kit.helmet("b49_cuirassier")  # steel helmet, brass comb and long black horsehair mane, plume
def h_cuirassier(k, u):
    M, tr = u.get("helmet_color", "b49_steel"), u.get("helmet_trim", "b49_brass")
    k.chamfer((0, 0.01, 0.935), (0.245, 0.24, 0.15), M, "head", bevel=0.42)
    k.box((0, -0.125, 0.875), (0.2, 0.06, 0.012), "black", "head", rot=(14, 0, 0))
    k.box((0, 0.0, 0.88), (0.25, 0.25, 0.03), u.get("turban", "b49_fur_black"), "head")
    k.beam((0, -0.09, 0.98), (0, 0.12, 1.05), 0.04, 0.08, tr, "head")
    k.beam((0, 0.12, 1.05), (0, 0.24, 0.72), 0.05, 0.05, u.get("mane", "black"), "head", taper=(0.6, 1))
    kit.cheek_guards(k, tr, tr, x=0.12, y=-0.03, z=0.8, d=0.06, h=0.12, rivet=False)
    if u.get("plume"):
        _plume(k, Vector((0.12, 0.0, 0.93)), Vector((0.15, 0.02, 1.13)), u["plume"], 0.024)


@kit.helmet("b49_papakha")  # Cossack sheepskin cap with a coloured cloth top
def h_papakha(k, u):
    fur = u.get("helmet_color", "b49_fur_black")
    k.cyl((0, 0.005, 0.86), (0, 0.005, 1.03), 0.135, 0.14, 9, fur, "head")
    k.cyl((0, 0.005, 1.03), (0, 0.005, 1.04), 0.12, 0.12, 9, u.get("helmet_top", "red"), "head")
    if u.get("helmet_trim"):
        k.box((0, 0.005, 1.042), (0.2, 0.012, 0.008), u["helmet_trim"], "head")
        k.box((0, 0.005, 1.042), (0.012, 0.2, 0.008), u["helmet_trim"], "head")


@kit.helmet("b49_bonnet")  # Highland feather bonnet: ostrich-feather tower, diced band, hackle
def h_bonnet(k, u):
    c = u.get("helmet_color", "black")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.9), 0.13, 0.13, 10, u.get("dicing", "white"), "head")
    k.ring((0, 0.005, 0.885), (0, 0, 1), 0.132, 10, (0.04, 0.008, 0.03), u.get("dicing2", "red"), "head")
    for i in range(4):
        z = 0.92 + i * 0.065
        k.chamfer((0.0, 0.03 + i * 0.015, z), (0.28 - i * 0.03, 0.27 - i * 0.02, 0.09), c, "head", bevel=0.4)
    for i in range(5):  # hanging tails behind the right ear
        k.box((-0.13, 0.04 + i * 0.02, 0.86), (0.03, 0.02, 0.12), c, "head", taper=(0.5, 1), rot=(180, 0, 0))
    _plume(k, Vector((0.12, 0.0, 0.95)), Vector((0.13, 0.0, 1.13)), u.get("hackle", "red"), 0.03)


@kit.helmet("b49_bandana")  # kerchief tied at the back, tails hanging
def h_bandana(k, u):
    c = u.get("helmet_color", "red")
    k.chamfer((0, 0.012, 0.915), (0.222, 0.222, 0.07), c, "head", bevel=0.45)
    k.box((0, 0.11, 0.87), (0.22, 0.03, 0.1), c, "head")
    k.ico((0.02, 0.13, 0.9), 0.025, shade(c), "head")
    for sx in (-1, 1):
        k.box((0.02 + sx * 0.02, 0.14, 0.84), (0.03, 0.01, 0.09), c, "head", rot=(15, sx * 15, 0))
    if u.get("bandana_dots"):
        for x, z in ((-0.06, 0.95), (0.05, 0.96), (0.0, 0.93)):
            k.stud((x, -0.1, z), 0.013, u["bandana_dots"], "head", n=(0, -1, 0.3))


@kit.helmet("b49_roundhat")  # sailor's low round hat with a ribbon (or the marines' tall round hat)
def h_roundhat(k, u):
    c = u.get("helmet_color", "black")
    H = u.get("roundhat_h", 0.08)
    k.cyl((0, 0.005, 0.875), (0, 0.005, 0.885), 0.155, 0.155, 12, c, "head")
    k.cyl((0, 0.005, 0.885), (0, 0.005, 0.885 + H), 0.12, 0.115, 10, c, "head")
    k.cyl((0, 0.005, 0.89), (0, 0.005, 0.915), 0.123, 0.123, 10, u.get("helmet_trim", "b49_navy"), "head")
    if u.get("cockade"):
        k.cyl((0.04, -0.118, 0.9), (0.04, -0.13, 0.9), 0.022, 0.022, 8, u["cockade"], "head")
    if u.get("plume"):
        k.ring((0, 0.005, 0.885 + H), (1, 0, 0), 0.05, 6, (0.04, 0.04, 0.04), u["plume"], "head", arc=180)


@kit.helmet("b49_stocking")  # knitted stocking (Monmouth / liberty) cap flopping to one side
def h_stocking(k, u):
    c = u.get("helmet_color", "red")
    k.chamfer((0, 0.01, 0.93), (0.24, 0.235, 0.09), c, "head", bevel=0.35)
    k.cyl((0, 0.01, 0.875), (0, 0.01, 0.9), 0.123, 0.123, 10, u.get("helmet_trim", shade(c)), "head")
    k.cyl((0, 0.02, 0.96), (0.06, 0.06, 1.04), 0.09, 0.04, 8, c, "head")
    k.cyl((0.06, 0.06, 1.04), (0.14, 0.08, 0.98), 0.04, 0.02, 6, c, "head")


@kit.helmet("b49_slouch")  # wide-brimmed felt hat (buccaneers, militia), one side pinned up
def h_slouch(k, u):
    c = u.get("helmet_color", "leather_dark")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.882), 0.19, 0.19, 12, c, "head")
    k.cyl((0, 0.005, 0.882), (0, 0.005, 0.97), 0.118, 0.1, 10, c, "head")
    k.cyl((0, 0.005, 0.89), (0, 0.005, 0.91), 0.123, 0.123, 10, u.get("helmet_trim", shade(c)), "head")
    if u.get("brim_up"):
        k.box((0.15, 0.005, 0.92), (0.02, 0.2, 0.09), c, "head", rot=(0, -15, 0))
    if u.get("plume"):
        _plume(k, Vector((0.1, 0.06, 0.95)), Vector((0.12, 0.2, 1.07)), u["plume"], 0.03)


@kit.helmet("b49_busby")  # hussar fur busby with a coloured bag and plume
def h_busby(k, u):
    fur = u.get("helmet_color", "b49_fur_brown")
    k.cyl((0, 0.005, 0.86), (0, 0.005, 1.04), 0.13, 0.135, 9, fur, "head")
    k.box((-0.08, 0.04, 1.0), (0.06, 0.12, 0.1), u.get("busby_bag", "red"), "head", rot=(0, 30, 0))
    _plume(k, Vector((0, -0.1, 1.0)), Vector((0, -0.09, 1.18)), u.get("plume", "white"), 0.03)
    if u.get("cords"):
        k.box((0, -0.135, 0.94), (0.22, 0.01, 0.012), u["cords"], "head", rot=(0, 15, 0))


@kit.helmet("b49_zulu_band")  # leopard-skin headband, ear flaps, feathers; optional isicoco head-ring
def h_zulu_band(k, u):
    c = u.get("band", "b49_jaguar")
    k.cyl((0, 0.005, 0.88), (0, 0.005, 0.925), 0.124, 0.12, 10, c, "head")
    for x in (-0.07, 0.0, 0.07):
        k.stud((x, -0.118, 0.903), 0.012, "b49_spot", "head", n=(0, -1, 0))
    if u.get("ear_flaps"):
        for sx in (-1, 1):
            k.box((sx * 0.125, -0.0, 0.83), (0.025, 0.08, 0.1), u["ear_flaps"], "head")
    if u.get("isicoco"):
        k.cyl((0, 0.02, 0.96), (0, 0.02, 0.98), 0.08, 0.08, 10, "black", "head")
    for i, (x, h, c2) in enumerate(u.get("feathers_b49", ())):
        k.box((x, 0.03, 0.97 + h / 2), (0.03, 0.012, h), c2, "head", taper=(0.3, 1), rot=(-10, x * 200, 0))


@kit.helmet("b49_tonsure")  # monk's hood thrown back (tonsured head)
def h_tonsure(k, u):
    c = u.get("helmet_color", "leather")
    k.ring((0, 0.01, 0.9), (0, 0, 1), 0.112, 10, (0.04, 0.03, 0.05), u.get("hair", "hair_brown"), "head")
    k.box((0, 0.12, 0.72), (0.22, 0.08, 0.1), c, "head", taper=(1.2, 1))
    k.box((0, 0.1, 0.66), (0.26, 0.1, 0.06), c, "spine")


@kit.helmet("b49_mehter")  # Ottoman bandsman's tall red cap with a white band
def h_mehter(k, u):
    c = u.get("helmet_color", "red")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.92), 0.13, 0.13, 10, u.get("helmet_trim", "white"), "head")
    k.cyl((0, 0.005, 0.92), (0, 0.03, 1.1), 0.12, 0.08, 10, c, "head")
    k.ico((0, 0.03, 1.11), 0.03, "b49_brass", "head")


@kit.helmet("b49_fur_hat")  # Bashkir pointed fur-trimmed cap
def h_fur_hat(k, u):
    c = u.get("helmet_color", "red")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.93), 0.135, 0.135, 10, u.get("helmet_trim", "b49_fur_brown"), "head")
    k.cyl((0, 0.005, 0.93), (0, 0.01, 1.1), 0.12, 0.02, 10, c, "head")


# ---------------------------------------------------------------------------------
# cannon builder (machine: animated with anim_vehicles.wheeled_gun)
# ---------------------------------------------------------------------------------
def _wheel(k, nm, c, r, spokes, rim, hub, parent, sx, tread=0.035):
    ax = Vector((1, 0, 0))
    k.bone(nm, c, c + ax * sx * 0.08, parent)
    n = 14 if r > 0.12 else 10
    k.ring(c, ax, r * 0.9, n, (2 * math.pi * r * 0.9 / n * 1.12, r * 0.18, tread), rim, nm)
    k.cyl(c - ax * 0.035, c + ax * 0.035, r * 0.2, r * 0.2, 8, hub, nm)
    R = kit.frame(ax)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        k.cyl(c + o * r * 0.18, c + o * r * 0.82, 0.011, 0.009, 4, shade(rim) if rim != "wood" else "wood", nm)
    if r > 0.12:
        k.ring(c, ax, r * 0.99, n, (2 * math.pi * r / n * 1.1, 0.012, tread + 0.006), "iron_dark", nm)


def cannon(u):
    """Gun + crew. cannon_style field | naval | bombard | korean | carronade; carriage (colour),
    barrel_color, gun_scale, crew = [humanoid dicts with "at": (x, y)]."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    st = u.get("cannon_style", "field")
    car = u.get("carriage", "wood")
    bar = u.get("barrel_color", "bronze")
    trim = u.get("carriage_trim", "iron_dark")
    gs = u.get("gun_scale", 1.0)
    S = lambda v: Vector(v) * gs
    wheels = []
    if st in ("field", "korean"):
        wr = 0.2 if st == "field" else 0.13
        ax_y, ax_z = 0.08, wr
        k.bone("carriage", S((0, ax_y, ax_z)), S((0, ax_y - 0.2, ax_z)), "root")
        for sx in (-1, 1):  # cheeks: from the axle to the trail on the ground
            k.beam(S((sx * 0.08, ax_y - 0.12, ax_z + 0.07)), S((sx * 0.05, 0.62, 0.04)), 0.035 * gs, 0.08 * gs, car,
                   "carriage", up=(1, 0, 0))
            k.stud(S((sx * 0.1, ax_y - 0.05, ax_z + 0.08)), 0.014 * gs, trim, "carriage")
        k.box(S((0, 0.55, 0.06)), S((0.14, 0.1, 0.05)), car, "carriage")
        k.box(S((0, 0.64, 0.03)), S((0.12, 0.04, 0.05)), trim, "carriage")
        k.cyl(S((-0.22, ax_y, ax_z)), S((0.22, ax_y, ax_z)), 0.022 * gs, 0.022 * gs, 6, trim, "carriage")
        if st == "field":
            k.box(S((0, 0.3, 0.2)), S((0.1, 0.12, 0.05)), car, "carriage")  # elevating quoin
        piv = S((0, ax_y - 0.02, ax_z + 0.1))
        L0, L1, r0, r1 = (0.26, -0.5, 0.055, 0.04) if st == "field" else (0.2, -0.36, 0.045, 0.04)
        for sx, nm in ((1, "wheel.L"), (-1, "wheel.R")):
            _wheel(k, nm, S((sx * (0.23 if st == "field" else 0.18), ax_y, ax_z)), wr * gs, 12 if st == "field" else 8,
                   car if st == "field" else "wood", trim, "carriage", sx)
            wheels.append(nm)
        radius = wr * gs
    elif st in ("naval", "carronade"):
        k.bone("carriage", S((0, 0.0, 0.1)), S((0, -0.2, 0.1)), "root")
        if st == "naval":  # stepped truck carriage on four trucks
            for sx in (-1, 1):
                k.box(S((sx * 0.09, 0.02, 0.15)), S((0.035, 0.42, 0.14)), car, "carriage")
                k.box(S((sx * 0.09, 0.12, 0.24)), S((0.035, 0.2, 0.06)), car, "carriage")
            k.box(S((0, 0.02, 0.1)), S((0.2, 0.38, 0.035)), car, "carriage")
            piv = S((0, 0.02, 0.27))
            L0, L1, r0, r1 = 0.24, -0.5, 0.055, 0.042
            for sx, sy, nm in ((1, -0.15, "wheel.FL"), (-1, -0.15, "wheel.FR"), (1, 0.17, "wheel.BL"), (-1, 0.17, "wheel.BR")):
                _wheel(k, nm, S((sx * 0.13, sy, 0.065)), 0.065 * gs, 0, "wood", trim, "carriage", sx, tread=0.04)
                wheels.append(nm)
            radius = 0.065 * gs
            k.cyl(S((-0.12, 0.3, 0.2)), S((0.12, 0.3, 0.2)), 0.012 * gs, 0.012 * gs, 4, "linen_dark", "carriage")  # breeching
        else:  # carronade on a slide
            k.box(S((0, 0.05, 0.12)), S((0.16, 0.6, 0.05)), car, "carriage")
            k.box(S((0, -0.05, 0.2)), S((0.14, 0.18, 0.12)), car, "carriage")
            piv = S((0, -0.03, 0.29))
            L0, L1, r0, r1 = 0.14, -0.26, 0.075, 0.06
            for sx, sy, nm in ((1, -0.2, "wheel.FL"), (-1, -0.2, "wheel.FR"), (1, 0.3, "wheel.BL"), (-1, 0.3, "wheel.BR")):
                _wheel(k, nm, S((sx * 0.1, sy, 0.05)), 0.05 * gs, 0, "wood", trim, "carriage", sx, tread=0.03)
                wheels.append(nm)
            radius = 0.05 * gs
    else:  # bombard on a heavy wooden bed with small solid wheels
        k.bone("carriage", S((0, 0.05, 0.12)), S((0, -0.15, 0.12)), "root")
        k.box(S((0, 0.05, 0.13)), S((0.32, 0.9, 0.08)), car, "carriage")
        for sx in (-1, 1):
            k.box(S((sx * 0.14, 0.05, 0.22)), S((0.04, 0.8, 0.1)), car, "carriage")
        piv = S((0, 0.08, 0.32))
        L0, L1, r0, r1 = 0.4, -0.5, 0.1, 0.13
        for sx, sy, nm in ((1, -0.28, "wheel.FL"), (-1, -0.28, "wheel.FR"), (1, 0.36, "wheel.BL"), (-1, 0.36, "wheel.BR")):
            c = S((sx * 0.2, sy, 0.09))
            ax = Vector((1, 0, 0))
            k.bone(nm, c, c + ax * sx * 0.08, "carriage")
            k.cyl(c - ax * 0.035 * gs, c + ax * 0.035 * gs, 0.09 * gs, 0.09 * gs, 10, "wood_dark", nm)
            k.cyl(c + ax * sx * 0.036 * gs, c + ax * sx * 0.045 * gs, 0.03 * gs, 0.03 * gs, 6, trim, nm)
            k.box(c + ax * sx * 0.038 * gs, (0.012, 0.15 * gs, 0.02 * gs), trim, nm)
            wheels.append(nm)
        radius = 0.09 * gs
    # barrel along -Y, trunnions at piv
    k.bone("barrel", piv, piv + Vector((0, -0.2, 0)), "carriage")
    br = piv + Vector((0, L0 * gs, 0))
    mz = piv + Vector((0, L1 * gs, 0))
    if st == "bombard":  # stepped bronze bombard: chamber + wide flaring muzzle
        k.cyl(br, piv + Vector((0, 0.08 * gs, 0)), r0 * gs * 0.75, r0 * gs, 10, bar, "barrel")
        k.cyl(piv + Vector((0, 0.08 * gs, 0)), mz, r0 * gs * 1.25, r1 * gs, 12, bar, "barrel")
        for t in (0.15, 0.45, 0.8, 0.98):
            p = piv.lerp(mz, t) + Vector((0, 0.08 * gs * (1 - t), 0))
            rr = (r0 * 1.25 + (r1 - r0 * 1.25) * t) * gs + 0.012
            k.cyl(p - Vector((0, 0.02, 0)), p + Vector((0, 0.02, 0)), rr, rr, 12, u.get("barrel_trim", "gold"), "barrel")
        k.cyl(mz, mz + Vector((0, 0.004, 0)), r1 * gs * 0.7, r1 * gs * 0.7, 10, "black", "barrel")
        k.ring(piv.lerp(mz, 0.45), (0, 1, 0), (r0 * 1.25) * gs + 0.01, 8, (0.04, 0.02, 0.04), "glow_amber"
               if u.get("glow_bands") else u.get("barrel_trim", "gold"), "barrel", arc=180, start=0)
    else:
        k.cyl(br, mz, r0 * gs, r1 * gs, 10, bar, "barrel")
        k.ico(br + Vector((0, 0.03 * gs, 0)), r0 * gs * 0.75, bar, "barrel")                 # breech
        k.ico(br + Vector((0, 0.075 * gs, 0)), 0.022 * gs, bar, "barrel")                     # cascabel
        for t in (0.08, 0.35, 0.62):
            p = br.lerp(mz, t)
            rr = (r0 + (r1 - r0) * t) * gs + 0.008
            k.cyl(p - Vector((0, 0.012, 0)), p + Vector((0, 0.012, 0)), rr, rr, 10, shade(bar), "barrel")
        k.cyl(mz + Vector((0, 0.03 * gs, 0)), mz, r1 * gs * 1.25, r1 * gs * 1.3, 10, bar, "barrel")  # muzzle swell
        k.cyl(mz, mz + Vector((0, 0.004, 0)), r1 * gs * 0.6, r1 * gs * 0.6, 8, "black", "barrel")
        k.cyl(piv + Vector((-r0 * gs - 0.03, 0, 0)), piv + Vector((r0 * gs + 0.03, 0, 0)), 0.02 * gs, 0.02 * gs, 6,
              shade(bar), "barrel")  # trunnions
        if st == "korean":
            for t in (0.2, 0.5, 0.8):
                p = br.lerp(mz, t)
                rr = (r0 + (r1 - r0) * t) * gs + 0.012
                k.cyl(p - Vector((0, 0.018, 0)), p + Vector((0, 0.018, 0)), rr, rr, 10, bar, "barrel")
        if u.get("barrel_emblem"):
            k.box(br.lerp(mz, 0.25) + Vector((0, 0, r0 * gs)), (0.05, 0.05, 0.01), u["barrel_emblem"], "barrel",
                  rot=(0, 0, 45))
    k.ico(br + Vector((0, -0.02, r0 * gs * 0.9)), 0.012, "black", "barrel")  # vent
    _fx_bones(k, {"_fx_t0": IMPACT}, mz + Vector((0, -0.01, 0)), (0, -1, 0.05), "barrel", size=1.6 * gs)
    av.wheeled_gun(k, "carriage", "barrel", wheels, radius, recoil=0.07 * gs, flash=None)
    # extras: shot pile / powder keg
    if u.get("shot_pile", True):
        for i, (x, y, z) in enumerate(((0.24, 0.36, 0.03), (0.28, 0.36, 0.03), (0.26, 0.4, 0.03), (0.26, 0.375, 0.065))):
            k.ico(S((x, y, z)), 0.03 * gs, "iron_dark", "root")
    # crew
    crew = u.get("crew", [{"pose": "b49_gunner", "gear": ["b49_linstock"]}])
    spots = [(-0.33, 0.28), (0.33, 0.25), (-0.33, -0.1)]
    for i, c in enumerate(crew):
        x, y = c.get("at", spots[i])
        cu = {k2: v for k2, v in u.items() if k2 not in ("crew", "scale", "boss", "build", "type", "gear", "pose",
                                                          "attack", "cannon_style", "carriage", "barrel_color")}
        cu.update(c)
        cu["anim_phase"] = 0.1 * i
        kit.humanoid(cu, k, M0=kit.T((x, y, 0)), prefix=f"c{i + 1}_", parent="root")
    return k


kit.BUILDERS["b49_cannon"] = cannon


@kit.gear("b49_moustache", hands="")  # moustache (and optional side whiskers / queue)
def g_moustache(k, J, u):
    c = u.get("moustache", "hair_black")
    for sx in (-1, 1):
        k.box((sx * 0.03, -0.112, 0.785), (0.05, 0.02, 0.02), c, "head", rot=(0, sx * 18, 0))
    if u.get("whiskers"):
        for sx in (-1, 1):
            k.box((sx * 0.105, -0.05, 0.8), (0.02, 0.05, 0.07), c, "head")
    if u.get("queue"):
        k.cyl((0, 0.11, 0.86), (0, 0.15, 0.68), 0.02, 0.014, 5, u["queue"], "head")
        k.box((0, 0.125, 0.82), (0.04, 0.02, 0.03), "black", "head")


# long pike carried upright on the march (levelled two-handed by the "pike" attack)
kit.POSES["b49_pike_up"] = {"lean": 2, "twist": -6, "head": (0, 0, 4),
                            "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.12, 0.45),
                            "spear_dir": (0, -0.06, 1), "spear_grip": 0.18,
                            "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}
# spear held ready without a shield (free left arm)
kit.POSES["b49_spear"] = {"lean": 3, "twist": -8, "head": (0, 0, 6),
                          "elbow_R": (-0.22, -0.02, 0.50), "wrist_R": (-0.21, -0.12, 0.44),
                          "spear_dir": (0, -0.12, 1), "spear_grip": 0.4,
                          "elbow_L": (0.21, -0.03, 0.5), "wrist_L": (0.2, -0.1, 0.4),
                          "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.08, 0.055)}


@kit.gear("b49_cross_badge", hands="")  # St George's cross on the chest (and back)
def g_cross_badge(k, J, u):
    c = u.get("cross_color", "red")
    for sy in (-1, 1):
        k.box((0, sy * 0.082, 0.58), (0.035, 0.012, 0.17), c, "spine")
        k.box((0, sy * 0.082, 0.6), (0.17, 0.012, 0.035), c, "spine")


@kit.gear("b49_stripes", hands="")  # striped sailor's shirt
def g_stripes(k, J, u):
    c = u.get("stripe", "b49_navy")
    for z in (0.5, 0.56, 0.62):
        k.box((0, 0, z), (0.235 + (z - 0.5) * 0.25, 0.165, 0.018), c, "spine")


@kit.gear("b49_hunting_shirt", hands="")  # fringed rifleman's hunting shirt: shoulder cape and fringes
def g_hunting_shirt(k, J, u):
    c = u.get("torso", "linen")
    fr = u.get("shirt_fringe", "linen_dark")
    k.chamfer((0, 0.0, 0.665), (0.29, 0.19, 0.08), c, "spine", bevel=0.3)
    k.ring((0, 0.0, 0.62), (0, 0, 1), 0.13, 12, (0.03, 0.012, 0.04), fr, "spine")
    k.box((0, -0.083, 0.55), (0.012, 0.012, 0.22), fr, "spine")


@kit.gear("b49_orders", hands="")  # stars of chivalric orders on the left breast
def g_orders(k, J, u):
    for i, (x, z) in enumerate(((0.065, 0.6), (0.06, 0.54), (0.03, 0.57))):
        c = u.get("orders", "b49_steel") if i != 2 else "gold"
        for a in (0, 45):
            k.box((x, -0.088, z), (0.035, 0.008, 0.012), c, "spine", rot=(0, a, 0))
            k.box((x, -0.088, z), (0.012, 0.008, 0.035), c, "spine", rot=(0, a, 0))


@kit.gear("b49_cloak", hands="")  # long cloak over both shoulders, falling to the calves
def g_cloak(k, J, u):
    c = u.get("cloak", "b49_navy")
    k.chamfer((0, 0.01, 0.69), (0.33, 0.2, 0.05), c, "spine", bevel=0.3)
    k.box((0, 0.1, 0.42), (0.3, 0.03, 0.5), c, "spine", taper=(0.85, 1), rot=(-6, 0, 0))
    for sx in (-1, 1):
        k.box((sx * 0.15, 0.02, 0.45), (0.03, 0.17, 0.44), c, "spine", taper=(1, 0.8))
    k.box((0, 0.0, 0.72), (0.14, 0.12, 0.04), u.get("cloak_collar", shade(c)), "spine")


@kit.helmet("b49_tam")  # Highland blue bonnet (wide flat Balmoral) with a red toorie
def h_tam(k, u):
    c = u.get("helmet_color", "b49_navy")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.9), 0.125, 0.125, 10, u.get("dicing", "red"), "head")
    k.cyl((0, 0.005, 0.9), (0.01, 0.03, 0.935), 0.13, 0.155, 12, c, "head")
    k.cyl((0.01, 0.03, 0.935), (0.012, 0.034, 0.955), 0.155, 0.12, 12, c, "head")
    k.ico((0.012, 0.034, 0.97), 0.025, u.get("toorie", "red"), "head")
    if u.get("plume"):
        _plume(k, Vector((0.12, 0.0, 0.92)), Vector((0.15, 0.05, 1.05)), u["plume"], 0.02)


@kit.helmet("b49_crown_hair")  # small jewelled crown worn over the hair (queens)
def h_crown_hair(k, u):
    g, j = u.get("helmet_color", "gold"), u.get("jewel", "red")
    k.cyl((0, 0.01, 0.95), (0, 0.01, 0.99), 0.09, 0.095, 10, g, "head")
    for i in range(8):
        a = 2 * math.pi * i / 8
        p = Vector((0.092 * math.cos(a), 0.01 + 0.092 * math.sin(a), 0.99))
        k.cyl(p, p + Vector((0, 0, 0.04 if i % 2 == 0 else 0.025)), 0.014, 0.0, 4, g, "head")
        k.stud(Vector((0.095 * math.cos(a), 0.01 + 0.095 * math.sin(a), 0.97)), 0.01, j if i % 2 else "white", "head")
    k.ico((0, 0.01, 1.03), 0.02, j, "head")
