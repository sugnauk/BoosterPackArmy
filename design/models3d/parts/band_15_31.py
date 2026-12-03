"""Parts for levels 15-31 (Qin and Han China, Maurya, the Hellenistic kingdoms, Carthage,
Gaul, Rome, Numidia, Ptolemaic Egypt, Northern Wei, Sasanian Persia, Goguryeo, Byzantium
and the Arthurian knights). Everything is prefixed b15_.

Helmets (u["helmet"]):
  b15_qin_topknot   bare head, braided hair with the Qin side topknot (hair colour)
  b15_qin_cap       officer's cloth cap over the topknot, ribbons tied under the chin
  b15_mian          the emperor's mianguan: flat board over a crown, bead strings front/back
  b15_turban        wrapped Indian turban with a front knot (helmet_color, jewel)
  b15_montefortino  Roman / Celtic knobbed bowl helmet, cheek guards; helm_feathers = colour
                    for the three upright feathers; takes a kit crest (crest_transverse)
  b15_celtic        iron cap with bronze bands, knob, optional horns (helm_horns colour)
  b15_pelt_hood     wolf (or bear) head worn over a cap, pelt down the back (pelt)
  b15_han_helm      iron lamellar hood open at the face, small red tassel
  b15_wei_helm      Northern-dynasty bowl helmet, brow point, flared lamellar flaps, spike
  b15_goguryeo_helm tall tapering helmet of vertical strips with a two-feather crest
  b15_feather_hat   Goguryeo jougwan: small peaked cap with two tall feathers
  b15_headscarf     cloth wrap with a top knot (levies)
  b15_spangen       spangenhelm (Sasanian, Byzantine): banded cone, nasal; aventail = mail
                    colour for a face veil, plume colour, crest
  b15_masked        Hellenistic cavalry helmet with an iron face mask (plume)
  b15_coif          mail coif with a cape over the shoulders (helmet_color = mail)
  b15_nasal         conical nasal helmet over a mail coif
  b15_kettle        kettle hat (wide brim) over a mail coif
  b15_great_helm    flat-topped great helm, eye slits, cross; knight_crest: plume | horns |
                    wings | crown | fan (crest colour), over a coif
  b15_vulture_crown Ptolemaic queen: black wig, gold vulture, uraeus, horns and sun disc
  b15_cap_feather   soft bonnet with a feather (heralds, pages)

Worn gear: b15_lamellar (lam, lam2, lam_rows, lam_studs, lam_skirt, lam_shoulders,
lam_apron), b15_surcoat (charge, charge_color on the chest), b15_tabard (tabard, tabard2,
quartered), b15_quilted (gambeson lines), b15_torc, b15_moustache, b15_plaid (plaid
stripes on the legs), b15_phalerae, b15_satchel, b15_back_flag (flag on a back pole),
b15_robe_sash.
Held gear: b15_crossbow (LR, attack b15_crossbow), b15_scutum (L), b15_kite, b15_heater (L,
heraldic: shield_field, field2, shield_charge or charge, shield_charge_color), b15_pilum (R, thrown), b15_lance (R; pennon),
b15_trumpet (R; trumpet_flag), b15_aquila (R eagle standard), b15_derafsh (R Derafsh
Kaviani), b15_grail_banner (R), b15_dao (R ring-pommel sabre), b15_boathook (R),
b15_war_drum (LR Chinese barrel drum with studs), b15_ankh_sceptre (R).
Emblems: b15_wings, b15_tanit, b15_triskele, b15_chi_rho, b15_grail, b15_bends, b15_dragon.
Attack: b15_crossbow (shoulder, hold, loose with a kick, lower to span).
Builders: qin_chariot (kit chariot + parasol) and armoured_horse (kit cavalry + scale trapper,
crinet and chamfron: horse_armour, horse_armour2); set "build": band_15_31.<name>.
"""
import math
from mathutils import Vector
import kit
from kit import Pose, std_keys, shade, basis_mat, T

PALETTE_EXTRA = {
    "b15_mail": "#7f878e", "b15_mail_dark": "#555b61",
    "b15_steel": "#b7bec6",
    "b15_lacquer": "#5b3a26", "b15_lacquer_dark": "#3a2418",
    "b15_padded": "#cdb88d", "b15_padded_dark": "#9c8760",
    "b15_wolf": "#8a8378", "b15_wolf_dark": "#5a544c",
    "b15_feather": "#efe9dc", "b15_feather_dark": "#b7ad98",
}
SHADE_EXTRA = {"b15_mail": "b15_mail_dark", "b15_mail_dark": "black", "b15_steel": "b15_mail",
               "b15_lacquer": "b15_lacquer_dark", "b15_lacquer_dark": "black",
               "b15_padded": "b15_padded_dark", "b15_padded_dark": "leather_dark",
               "b15_wolf": "b15_wolf_dark", "b15_wolf_dark": "black",
               "b15_feather": "b15_feather_dark", "b15_feather_dark": "linen_dark"}

Z = Vector((0, 0, 1))


# ---- helpers ----------------------------------------------------------------------
def ell_ring(k, z, rx, ry, n, size, c1, c2, bone, start=0.0, arc=360.0, tilt=0.0):
    """Ring of plates on an ellipse (torso / skirt lamellar). size = (w, thick, h)."""
    for i in range(n):
        a = math.radians(start + arc * (i + 0.5) / n)
        p = Vector((rx * math.cos(a), ry * math.sin(a), z))
        nn = Vector((math.cos(a) / rx, math.sin(a) / ry, 0)).normalized()
        t = Vector((-nn.y, nn.x, 0))
        up = (Z * math.cos(math.radians(tilt)) + nn * math.sin(math.radians(tilt))).normalized()
        k.box(None, size, c1 if (i % 2 == 0 or not c2) else c2, bone, taper=(0.92, 1),
              mat=basis_mat(t, up.cross(t).normalized(), up, p))


def torso_rx(z):
    return 0.105 + (z - 0.45) / 0.25 * 0.037 + 0.012


def torso_ry(z):
    return 0.075 + (z - 0.45) / 0.25 * 0.0075 + 0.012


def charge(k, F, U, V, N, kind, col, s, bone, col2=None):
    """Heraldic charge on a flat face centred at F (U right, V up, N out)."""
    if not kind:
        return
    st = lambda a, b, w, d=0.008: k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), w * s, d, col,
                                         bone, lift=0.003)
    if kind == "cross":
        st((-0.1, 0.02), (0.1, 0.02), 0.035); st((0, -0.13), (0, 0.13), 0.035)
    elif kind == "saltire":
        st((-0.09, -0.11), (0.09, 0.11), 0.035); st((0.09, -0.11), (-0.09, 0.11), 0.035)
    elif kind == "bend":
        st((-0.1, 0.12), (0.1, -0.1), 0.045)
    elif kind == "bends3":
        for o in (-0.07, 0.0, 0.07):
            st((-0.09 + o, 0.1 + o * 0.3), (0.07 + o, -0.08 + o * 0.3), 0.026)
    elif kind == "chevron":
        st((-0.1, -0.06), (0.0, 0.06), 0.035); st((0.1, -0.06), (0.0, 0.06), 0.035)
    elif kind == "fess":
        st((-0.11, 0.0), (0.11, 0.0), 0.05)
    elif kind == "pale":
        st((0, -0.13), (0, 0.13), 0.06)
    elif kind == "quarterly":
        for qx, qy in ((-1, 1), (1, -1)):
            k.box(None, (0.1 * s, 0.11 * s, 0.006), col, bone,
                  mat=basis_mat(U, V, N, F + U * qx * 0.05 * s + V * qy * 0.055 * s + N * 0.003))
    elif kind == "star":
        pts = []
        for i in range(10):
            a = math.radians(90 + 36 * i)
            r = 0.085 * s if i % 2 == 0 else 0.035 * s
            pts.append((math.cos(a) * r, math.sin(a) * r))
        k.prism(pts, U, V, N, F + N * 0.004, 0.008, col, bone)
    elif kind in kit.EMBLEMS:
        kit.EMBLEMS[kind](k, F, U, V, N, {"shield_r": 0.175 * s}, col, bone)


# ---- helmets ----------------------------------------------------------------------
@kit.helmet("b15_qin_topknot")
def h_qin_topknot(k, u):
    h = u.get("hair") or "hair_black"
    k.chamfer((0, 0.012, 0.935), (0.232, 0.226, 0.08), h, "head", bevel=0.3)
    k.box((0, 0.065, 0.86), (0.232, 0.11, 0.16), h, "head")
    for sx in (-1, 1):
        k.box((sx * 0.112, -0.03, 0.875), (0.03, 0.05, 0.08), h, "head")
    for x in (-0.06, 0.0, 0.06):  # braids up the back of the head
        k.box((x, 0.118, 0.86), (0.026, 0.012, 0.15), shade(h) if h != "hair_black" else "hair_brown", "head")
    # the topknot sits on the right of the crown, tied with a ribbon
    k.ico((-0.055, 0.03, 1.0), (0.05, 0.05, 0.042), h, "head")
    k.cyl((-0.055, 0.03, 0.96), (-0.055, 0.03, 0.985), 0.03, 0.03, 6, u.get("band", "red"), "head")
    k.box((-0.05, 0.08, 0.95), (0.016, 0.008, 0.08), u.get("band", "red"), "head", rot=(30, 0, 0))


@kit.helmet("b15_qin_cap")
def h_qin_cap(k, u):
    h_qin_topknot(k, {**u, "band": u.get("band", "red")})
    c = u.get("helmet_color", "b15_lacquer")
    k.box((0, 0.04, 1.0), (0.17, 0.15, 0.05), c, "head", taper=(0.8, 0.8), rot=(-12, 0, 0))   # flat cap
    k.box((0, 0.1, 1.03), (0.12, 0.06, 0.04), c, "head", rot=(-30, 0, 0))
    for sx in (-1, 1):  # ties down to the chin
        k.box((sx * 0.112, -0.02, 0.81), (0.008, 0.012, 0.18), u.get("helmet_trim", "red"), "head", rot=(0, sx * 6, 0))
    k.box((0, -0.07, 0.73), (0.06, 0.02, 0.02), u.get("helmet_trim", "red"), "head")


@kit.helmet("b15_mian")
def h_mian(k, u):
    g, b = u.get("helmet_color", "gold"), u.get("mian_board", "black")
    k.chamfer((0, 0.012, 0.935), (0.232, 0.226, 0.08), u.get("hair") or "hair_black", "head", bevel=0.3)
    k.box((0, 0.065, 0.86), (0.232, 0.11, 0.16), u.get("hair") or "hair_black", "head")
    k.cyl((0, 0.0, 0.9), (0, 0.0, 1.02), 0.1, 0.085, 10, b, "head")                   # crown cap
    k.cyl((0, 0.0, 0.905), (0, 0.0, 0.93), 0.122, 0.122, 10, g, "head")
    k.box((0, -0.01, 1.04), (0.24, 0.36, 0.022), b, "head", rot=(-6, 0, 0))            # the board
    k.box((0, -0.01, 1.055), (0.25, 0.37, 0.008), u.get("mian_top", "red_dark"), "head", rot=(-6, 0, 0))
    k.box((0, -0.01, 1.03), (0.25, 0.37, 0.008), g, "head", rot=(-6, 0, 0))
    for sy, y in ((-1, -0.19), (1, 0.17)):  # bead strings (liu)
        for i in range(6):
            x = -0.1 + i * 0.04
            z0 = 1.03 + (0.02 if sy < 0 else -0.02)
            k.box((x, y, z0 - 0.08), (0.006, 0.006, 0.16), "black", "head")
            for j, z in enumerate((z0 - 0.04, z0 - 0.09, z0 - 0.14)):
                k.stud((x, y, z), 0.011, u.get("bead", "red") if j % 2 == 0 else "white", "head")
    k.cyl((-0.17, 0.0, 0.96), (0.17, 0.0, 0.96), 0.008, 0.008, 5, g, "head")         # hairpin
    for sx in (-1, 1):
        k.box((sx * 0.13, 0.0, 0.86), (0.01, 0.012, 0.16), u.get("bead", "red"), "head")  # ear ribbons


@kit.helmet("b15_turban")
def h_turban(k, u):
    c = u.get("helmet_color", "white")
    for i, (z, r) in enumerate(((0.885, 0.13), (0.925, 0.134), (0.965, 0.122))):
        k.cyl((0, 0.005, z - 0.022), (0, 0.005, z + 0.022), r, r - 0.008, 10, c if i % 2 == 0 else shade(c), "head",
              twist=0.3 * i)
    k.chamfer((0, 0.01, 0.99), (0.2, 0.2, 0.06), c, "head", bevel=0.4)
    k.ico((0, -0.1, 0.99), (0.06, 0.045, 0.055), u.get("turban_knot", c), "head")       # front knot
    if u.get("jewel"):
        k.stud((0, -0.14, 0.97), 0.018, u["jewel"], "head", n=(0, -1, 0))
    k.box((0.0, 0.12, 0.88), (0.05, 0.02, 0.12), shade(c), "head", rot=(15, 0, 0))     # tail


@kit.helmet("b15_montefortino")
def h_montefortino(k, u):
    M, trim = u.get("helmet_color", "bronze"), u.get("helmet_trim", "bronze_dark")
    k.chamfer((0, 0.005, 0.935), (0.25, 0.245, 0.16), M, "head", bevel=0.45)
    k.cyl((0, 0.005, 0.862), (0, 0.005, 0.875), 0.133, 0.133, 12, trim, "head")
    k.box((0, 0.128, 0.85), (0.22, 0.06, 0.016), M, "head", rot=(-15, 0, 0))            # small neck brim
    k.cyl((0, 0.0, 1.01), (0, 0.0, 1.035), 0.02, 0.016, 6, trim, "head")                 # the knob
    k.ico((0, 0.0, 1.045), 0.024, M, "head")
    if u.get("cheek_guards", True):
        kit.cheek_guards(k, M, trim, x=0.118, y=-0.04, z=0.79, d=0.09, h=0.13, flare=4)
    if u.get("helm_feathers"):  # Polybius' three upright feathers
        f = u["helm_feathers"]
        for sx in (-1, 0, 1):
            b = Vector((sx * 0.035, 0.0, 1.03))
            k.beam(b, b + Vector((sx * 0.05, 0.03, 0.2)), 0.03, 0.01, f, "head", taper=(0.4, 1))
    u["_crest_top"] = Vector((0, 0.0, 1.045))


@kit.helmet("b15_celtic")
def h_celtic(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    k.chamfer((0, 0.005, 0.93), (0.245, 0.24, 0.15), M, "head", bevel=0.45)
    kit.helm_band(k, 0.868, 0.13, trim, h=0.022, sides=12, rivets=8, rivet_color="bronze_light")
    k.box((0, 0.0, 0.99), (0.03, 0.24, 0.016), trim, "head")
    k.cyl((0, 0, 1.0), (0, 0, 1.06), 0.02, 0.012, 6, trim, "head")
    k.ico((0, 0, 1.065), 0.022, trim, "head")
    kit.cheek_guards(k, M, trim, x=0.116, y=-0.03, z=0.8, d=0.085, h=0.12, flare=6)
    if u.get("helm_horns"):
        for sx in (-1, 1):
            p0 = Vector((sx * 0.1, 0.0, 0.96))
            p1 = p0 + Vector((sx * 0.09, -0.02, 0.07))
            k.cyl(p0, p1, 0.026, 0.018, 6, u["helm_horns"], "head")
            k.cyl(p1, p1 + Vector((sx * 0.02, -0.02, 0.08)), 0.018, 0.0, 6, u["helm_horns"], "head")
            k.ico(p1 + Vector((sx * 0.02, -0.02, 0.085)), 0.015, trim, "head")
    u["_crest_top"] = Vector((0, 0, 1.06))


@kit.helmet("b15_pelt_hood")
def h_pelt_hood(k, u):
    p = u.get("pelt", "b15_wolf")
    k.chamfer((0, 0.01, 0.93), (0.24, 0.235, 0.13), p, "head", bevel=0.4)
    k.box((0, -0.12, 0.93), (0.13, 0.1, 0.07), p, "head", taper=(0.7, 0.8))              # snout over the brow
    k.box((0, -0.175, 0.92), (0.05, 0.03, 0.035), "black", "head")
    for sx in (-1, 1):
        k.box((sx * 0.04, -0.1, 0.968), (0.024, 0.01, 0.018), u.get("pelt_eye", "glow_amber"), "head")
        k.box((sx * 0.07, 0.02, 1.02), (0.04, 0.03, 0.07), p, "head", taper=(0.2, 0.5))  # ears
        k.box((sx * 0.08, -0.13, 0.885), (0.012, 0.012, 0.03), "teeth", "head", taper=(0.2, 0.2), rot=(180, 0, 0))
        k.box((sx * 0.12, 0.03, 0.8), (0.03, 0.14, 0.16), p, "head", taper=(1, 0.8))      # pelt sides
    k.box((0, 0.12, 0.8), (0.22, 0.04, 0.2), p, "head")
    # pelt down the back and the paws knotted on the chest
    k.box((0, 0.105, 0.5), (0.26, 0.03, 0.3), p, "spine", taper=(0.7, 1), rot=(-5, 0, 0))
    for sx in (-1, 1):
        k.beam((sx * 0.12, 0.05, 0.7), (sx * 0.03, -0.09, 0.64), 0.04, 0.03, p, "spine")
    k.ico((0, -0.092, 0.64), 0.025, shade(p), "spine")


@kit.helmet("b15_han_helm")
def h_han(k, u):
    M, lac = u.get("helmet_color", "iron"), u.get("helmet_trim", "black")
    k.chamfer((0, 0.008, 0.95), (0.24, 0.235, 0.1), M, "head", bevel=0.45)
    # vertical lamellae all round but the face
    k.ring((0, 0.01, 0.84), Z, 0.132, 14, (0.03, 0.016, 0.2), M, "head", color2=shade(M), start=-30, arc=240)
    k.cyl((0, 0.01, 0.94), (0, 0.01, 0.955), 0.135, 0.135, 12, lac, "head")
    k.cyl((0, 0.01, 0.74), (0, 0.01, 0.752), 0.138, 0.138, 12, lac, "head")
    k.cyl((0, 0, 1.0), (0, 0, 1.03), 0.018, 0.014, 6, lac, "head")
    k.cyl((0, 0, 1.03), (0, 0.03, 1.1), 0.034, 0.0, 6, u.get("tassel", "red"), "head")


@kit.helmet("b15_wei_helm")
def h_wei(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "red")
    flap = u.get("flap", M)
    k.chamfer((0, 0.005, 0.93), (0.25, 0.245, 0.15), M, "head", bevel=0.4)
    kit.helm_band(k, 0.866, 0.13, trim, h=0.02)
    k.box((0, -0.13, 0.875), (0.06, 0.02, 0.06), M, "head", taper=(0.1, 1), rot=(180, 0, 0))   # brow point
    for sx in (-1, 1):  # flared side flaps of lamellae
        for i in range(3):
            k.box((sx * 0.13, -0.02 + i * 0.045, 0.79), (0.02, 0.042, 0.16), flap if i % 2 == 0 else shade(flap),
                  "head", taper=(1, 1), rot=(0, sx * -14, 0))
        k.box((sx * 0.145, 0.02, 0.712), (0.012, 0.13, 0.014), trim, "head", rot=(0, sx * -14, 0))
    for i, x in enumerate((-0.08, -0.027, 0.027, 0.08)):
        k.box((x, 0.135, 0.79), (0.05, 0.02, 0.16), flap if i % 2 == 0 else shade(flap), "head", rot=(14, 0, 0))
    k.cyl((0, 0, 1.0), (0, 0, 1.1), 0.014, 0.008, 6, M, "head")                           # spike
    k.cyl((0, 0, 1.06), (0, 0.01, 1.16), 0.035, 0.0, 6, u.get("tassel", trim), "head")
    u["_crest_top"] = Vector((0, 0, 1.1))


@kit.helmet("b15_goguryeo_helm")
def h_goguryeo(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    n = 12
    for i in range(n):  # tapering vertical strips meeting at the top
        a = 2 * math.pi * (i + 0.5) / n
        o = Vector((math.cos(a), math.sin(a), 0))
        k.beam(o * 0.13 + Vector((0, 0, 0.86)), o * 0.04 + Vector((0, 0, 1.07)), 0.07, 0.014,
               M if i % 2 == 0 else shade(M), "head", taper=(0.55, 1), up=o)
    kit.helm_band(k, 0.868, 0.134, trim, h=0.022, sides=12, rivets=10)
    k.cyl((0, 0, 1.06), (0, 0, 1.1), 0.045, 0.03, 8, trim, "head")
    f = u.get("plume", "b15_feather")
    for sx in (-1, 1):  # two upright feathers
        b = Vector((sx * 0.025, 0.0, 1.09))
        k.beam(b, b + Vector((sx * 0.06, 0.02, 0.24)), 0.04, 0.01, f, "head", taper=(0.3, 1))
    for sx in (-1, 1):  # lamellar cheek flaps
        k.box((sx * 0.122, -0.01, 0.79), (0.022, 0.11, 0.15), u.get("flap", M), "head", taper=(1, 0.8))
    k.box((0, 0.125, 0.79), (0.23, 0.024, 0.16), u.get("flap", M), "head")
    u["_crest_top"] = Vector((0, 0, 1.1))


@kit.helmet("b15_feather_hat")
def h_feather_hat(k, u):
    c = u.get("helmet_color", "b15_lacquer")
    k.cyl((0, 0.01, 0.88), (0, 0.01, 1.03), 0.125, 0.06, 8, c, "head")
    k.cyl((0, 0.01, 0.875), (0, 0.01, 0.895), 0.13, 0.13, 8, u.get("helmet_trim", "gold"), "head")
    f = u.get("plume", "b15_feather")
    for sx in (-1, 1):
        b = Vector((sx * 0.07, 0.02, 0.93))
        k.beam(b, b + Vector((sx * 0.05, 0.03, 0.28)), 0.04, 0.01, f, "head", taper=(0.3, 1))
    for sx in (-1, 1):
        k.box((sx * 0.1, -0.03, 0.8), (0.008, 0.01, 0.14), "leather_dark", "head", rot=(0, sx * 8, 0))


@kit.helmet("b15_headscarf")
def h_headscarf(k, u):
    c = u.get("helmet_color", "linen")
    k.chamfer((0, 0.012, 0.935), (0.238, 0.232, 0.09), c, "head", bevel=0.3)
    k.box((0, 0.07, 0.87), (0.236, 0.1, 0.13), c, "head")
    k.ico((0, 0.02, 1.0), (0.05, 0.05, 0.04), c, "head")
    k.box((0, 0.0, 0.888), (0.24, 0.232, 0.022), shade(c), "head")
    for sx in (-1, 1):
        k.box((sx * 0.03, 0.13, 0.84), (0.025, 0.01, 0.12), c, "head", rot=(20, 0, sx * 10))


@kit.helmet("b15_spangen")
def h_spangen(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.95), 0.128, 0.115, 10, M, "head")
    k.cyl((0, 0.005, 0.95), (0, 0.005, 1.08), 0.115, 0.012, 10, M, "head")
    kit.helm_band(k, 0.875, 0.132, trim, h=0.028, sides=10, rivets=10, rivet_color="bronze_light")
    for i in range(4):
        a = math.radians(45 + 90 * i)
        o = Vector((math.cos(a), math.sin(a), 0))
        k.beam(o * 0.124 + Vector((0, 0.005, 0.89)), o * 0.02 + Vector((0, 0.005, 1.075)), 0.026, 0.014, trim,
               "head", up=o)
    k.cyl((0, 0.005, 1.07), (0, 0.005, 1.11), 0.02, 0.012, 6, trim, "head")
    if u.get("nose_guard", True):
        kit.nose_guard(k, trim, z=0.83, y=-0.13, h=0.09)
    av = u.get("aventail")
    if av:  # mail curtain all round, veiling the face below the eyes
        k.box((0, -0.112, 0.765), (0.2, 0.02, 0.11), av, "head", taper=(1, 1))
        for sx in (-1, 1):
            k.box((sx * 0.12, 0.0, 0.78), (0.025, 0.22, 0.17), av, "head")
        k.box((0, 0.12, 0.78), (0.23, 0.025, 0.17), av, "head")
        k.chamfer((0, 0.01, 0.69), (0.3, 0.22, 0.05), av, "spine", bevel=0.3)
    elif u.get("cheek_guards", True):
        kit.cheek_guards(k, M, trim, x=0.12, y=-0.03, z=0.8, d=0.08, h=0.12, flare=5)
        k.box((0, 0.12, 0.81), (0.23, 0.03, 0.12), u.get("neck_guard", M), "head")
    if u.get("plume"):
        top = Vector((0, 0.005, 1.11))
        k.cyl(top, top + Vector((0, 0.05, 0.12)), 0.03, 0.05, 6, u["plume"], "head")
        k.cyl(top + Vector((0, 0.05, 0.12)), top + Vector((0, 0.13, 0.08)), 0.05, 0.01, 6, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0.005, 1.1))


@kit.helmet("b15_masked")
def h_masked(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    k.chamfer((0, 0.008, 0.935), (0.252, 0.248, 0.15), M, "head", bevel=0.35)
    k.box((0, 0.0, 0.866), (0.26, 0.254, 0.016), trim, "head")
    k.box((0, -0.115, 0.8), (0.2, 0.025, 0.17), u.get("mask", "b15_steel"), "head", taper=(0.85, 1))  # face mask
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.13, 0.842), (0.04, 0.01, 0.016), "black", "head")
        k.box((sx * 0.12, -0.01, 0.8), (0.02, 0.2, 0.15), M, "head")
    k.box((0, -0.132, 0.8), (0.022, 0.012, 0.06), u.get("mask", "b15_steel"), "head", taper=(1.4, 1))
    k.box((0, -0.13, 0.755), (0.05, 0.008, 0.008), "black", "head")
    k.box((0, 0.118, 0.81), (0.24, 0.03, 0.12), M, "head")
    k.box((0, 0.0, 1.0), (0.03, 0.2, 0.014), trim, "head")
    if u.get("plume") and not u.get("crest"):
        top = Vector((0, 0.0, 1.0))
        kit.plume_socket(k, top, trim)
        k.cyl(top + Vector((0, 0, 0.04)), top + Vector((0, 0.08, 0.17)), 0.04, 0.012, 6, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0.01, 1.0))


def _coif(k, u, face=True):
    c = u.get("coif", "b15_mail")
    k.chamfer((0, 0.012, 0.905), (0.245, 0.24, 0.16), c, "head", bevel=0.35)
    for sx in (-1, 1):
        k.box((sx * 0.108, 0.01, 0.765), (0.045, 0.17, 0.18), c, "head", taper=(1, 1.1))
    k.box((0, 0.1, 0.765), (0.22, 0.05, 0.18), c, "head")
    if face:
        k.box((0, -0.085, 0.705), (0.2, 0.05, 0.05), c, "head")
    k.chamfer((0, 0.01, 0.695), (0.32, 0.22, 0.06), c, "spine", bevel=0.3)            # mail cape


@kit.helmet("b15_coif")
def h_coif(k, u):
    _coif(k, {**u, "coif": u.get("helmet_color", u.get("coif", "b15_mail"))})


@kit.helmet("b15_nasal")
def h_nasal(k, u):
    _coif(k, u)
    M, trim = u.get("helmet_color", "b15_steel"), u.get("helmet_trim", "b15_mail")
    k.cyl((0, 0.005, 0.89), (0, 0.005, 0.95), 0.132, 0.124, 10, M, "head")
    k.cyl((0, 0.005, 0.95), (0, 0.02, 1.08), 0.124, 0.0, 10, M, "head")
    kit.helm_band(k, 0.895, 0.135, trim, h=0.022, sides=10)
    kit.nose_guard(k, M, z=0.83, y=-0.135, h=0.1)
    u["_crest_top"] = Vector((0, 0.02, 1.07))


@kit.helmet("b15_kettle")
def h_kettle(k, u):
    _coif(k, u)
    M = u.get("helmet_color", "b15_steel")
    k.chamfer((0, 0.005, 0.96), (0.24, 0.235, 0.13), M, "head", bevel=0.45)
    k.cyl((0, 0.005, 0.9), (0, 0.005, 0.885), 0.13, 0.21, 12, M, "head")               # wide brim
    k.cyl((0, 0.005, 0.885), (0, 0.005, 0.878), 0.21, 0.21, 12, shade(M), "head")
    k.box((0, 0.005, 1.02), (0.02, 0.22, 0.014), shade(M), "head")


@kit.helmet("b15_great_helm")
def h_great_helm(k, u):
    M, trim = u.get("helmet_color", "b15_steel"), u.get("helmet_trim", "gold")
    k.chamfer((0, 0.01, 0.695), (0.32, 0.22, 0.06), u.get("coif", "b15_mail"), "spine", bevel=0.3)
    k.cyl((0, 0.005, 0.715), (0, 0.005, 0.995), 0.138, 0.132, 12, M, "head")
    k.cyl((0, 0.005, 0.995), (0, 0.005, 1.01), 0.132, 0.11, 12, shade(M), "head")
    k.box((0, -0.13, 0.855), (0.22, 0.02, 0.022), "black", "head")                      # eye slits
    k.box((0, -0.136, 0.855), (0.02, 0.02, 0.05), M, "head")
    k.box((0, -0.138, 0.8), (0.03, 0.012, 0.18), trim, "head")                          # cross
    k.box((0, -0.138, 0.9), (0.15, 0.012, 0.024), trim, "head")
    for sx in (-1, 1):
        for i in range(3):  # breaths
            k.box((sx * (0.05 + i * 0.016), -0.128, 0.77 + i * 0.01), (0.008, 0.012, 0.016), "black", "head")
    kit.helm_band(k, 0.72, 0.141, trim, h=0.016, sides=12)
    top = Vector((0, 0.005, 1.01))
    cr, cc = u.get("knight_crest"), u.get("crest_color", "red")
    if cr == "plume":
        for i, (dx, dy) in enumerate(((-0.03, 0), (0.03, 0), (0, 0.03))):
            k.cyl(top + Vector((dx, dy, 0)), top + Vector((dx * 2, dy + 0.06, 0.2)), 0.035, 0.012, 6,
                  cc if i < 2 else shade(cc), "head")
    elif cr == "horns":
        for sx in (-1, 1):
            p0 = top + Vector((sx * 0.08, 0, -0.01))
            k.cyl(p0, p0 + Vector((sx * 0.06, 0, 0.12)), 0.03, 0.02, 6, cc, "head")
            k.cyl(p0 + Vector((sx * 0.06, 0, 0.12)), p0 + Vector((sx * 0.03, 0, 0.22)), 0.02, 0.0, 6, cc, "head")
    elif cr == "wings":
        for sx in (-1, 1):
            k.beam(top + Vector((sx * 0.03, 0.02, 0)), top + Vector((sx * 0.16, 0.06, 0.2)), 0.1, 0.012, cc,
                   "head", taper=(0.4, 1), up=(0, 1, 0))
    elif cr == "crown":
        k.cyl(top + Vector((0, 0, -0.03)), top + Vector((0, 0, 0.02)), 0.14, 0.145, 12, "gold", "head")
        for i in range(6):
            a = 2 * math.pi * i / 6
            p = top + Vector((0.14 * math.cos(a), 0.14 * math.sin(a), 0.02))
            k.cyl(p, p + Vector((0, 0, 0.06)), 0.025, 0.0, 4, "gold", "head")
            k.stud(p + Vector((0, 0, 0.065)), 0.012, "gold", "head")
    elif cr == "fan":
        kit.crest_fan(k, top + Vector((0, 0, 0.0)), 0.15, cc, shade(cc))
    u["_crest_top"] = top


@kit.helmet("b15_vulture_crown")
def h_vulture(k, u):
    w, g, bl = u.get("hair") or "hair_black", u.get("helmet_color", "gold"), u.get("jewel", "blue")
    k.chamfer((0, 0.012, 0.935), (0.24, 0.232, 0.08), w, "head", bevel=0.3)           # bob wig
    for sx in (-1, 1):
        k.box((sx * 0.112, 0.0, 0.79), (0.04, 0.2, 0.26), w, "head")
    k.box((0, 0.09, 0.79), (0.24, 0.06, 0.26), w, "head")
    for i in range(4):  # fringe
        k.box((-0.075 + i * 0.05, -0.1, 0.905), (0.05, 0.03, 0.04), w, "head")
    kit.helm_band(k, 0.9, 0.126, g, h=0.03, sides=12)
    for sx in (-1, 1):  # vulture wings down the sides, striped
        k.box((sx * 0.135, 0.02, 0.82), (0.014, 0.17, 0.13), g, "head", taper=(1, 0.7))
        for z in (0.79, 0.83):
            k.box((sx * 0.142, 0.02, z), (0.006, 0.15, 0.012), bl, "head")
    k.box((0, -0.13, 0.94), (0.045, 0.03, 0.03), g, "head")                             # vulture head
    k.cyl((0.03, -0.13, 0.92), (0.03, -0.14, 1.0), 0.012, 0.009, 5, g, "head")          # uraeus
    k.box((0.03, -0.145, 1.0), (0.03, 0.012, 0.03), g, "head")
    k.cyl((0, 0.0, 0.955), (0, 0.0, 1.0), 0.1, 0.1, 10, g, "head")                       # modius
    k.ring((0, 0, 0.98), Z, 0.1, 10, (0.03, 0.01, 0.02), bl, "head", color2=u.get("jewel2", "red"))
    for sx in (-1, 1):  # cow horns
        k.cyl((sx * 0.03, 0, 1.0), (sx * 0.12, 0, 1.06), 0.014, 0.012, 5, "black", "head")
        k.cyl((sx * 0.12, 0, 1.06), (sx * 0.1, 0, 1.17), 0.012, 0.004, 5, "black", "head")
    k.cyl((0, -0.012, 1.1), (0, 0.012, 1.1), 0.085, 0.085, 12, u.get("disc", "red"), "head")  # sun disc
    k.cyl((0, -0.016, 1.1), (0, 0.016, 1.1), 0.05, 0.05, 10, g, "head")
    for sx in (-1, 1):
        k.ico((sx * 0.13, -0.06, 0.8), 0.02, g, "head")                                 # earrings


@kit.helmet("b15_cap_feather")
def h_cap_feather(k, u):
    c = u.get("helmet_color", "red")
    if u.get("hair"):
        k.box((0, 0.065, 0.86), (0.235, 0.11, 0.15), u["hair"], "head")
    k.chamfer((0, 0.005, 0.95), (0.25, 0.25, 0.09), c, "head", bevel=0.4)
    k.cyl((0, 0.005, 0.9), (0, 0.005, 0.93), 0.133, 0.133, 12, shade(c), "head")
    k.beam((0.08, 0.05, 0.96), (0.15, 0.14, 1.12), 0.04, 0.01, u.get("plume", "b15_feather"), "head",
           taper=(0.3, 1))


# ---- worn gear --------------------------------------------------------------------
@kit.gear("b15_lamellar", hands="")
def g_lamellar(k, J, u):
    """Lamellar / plate rows round the torso, optional skirt rows, shoulder flaps,
    rivets (lam_studs) and the Qin pointed apron (lam_apron)."""
    c1 = u.get("lam", "iron")
    c2 = u.get("lam2", shade(c1))
    for z in u.get("lam_rows", (0.5, 0.56, 0.62)):
        ell_ring(k, z, torso_rx(z), torso_ry(z), 12, (0.06, 0.012, 0.062), c1, c2, "spine")
        if u.get("lam_studs"):
            for i in range(5):
                a = math.radians(228 + 84 * (i + 0.5) / 5)
                k.stud((torso_rx(z) * math.cos(a) * 1.04, torso_ry(z) * math.sin(a) * 1.06, z + 0.012), 0.009,
                       u["lam_studs"], "spine", n=(math.cos(a), math.sin(a), 0))
    if u.get("lam_skirt"):
        for i, z in enumerate((0.41, 0.35)):
            ell_ring(k, z, 0.135 + i * 0.012, 0.11 + i * 0.012, 12, (0.072, 0.012, 0.07), c1, c2, "hips",
                     start=i * 15, tilt=-8)
    if u.get("lam_apron"):
        k.box((0, -0.098, 0.4), (0.16, 0.016, 0.12), c1, "hips", taper=(0.25, 1), rot=(180, 0, 0))
        for z in (0.43, 0.39):
            k.stud((0, -0.107, z), 0.009, u.get("lam_studs") or c2, "hips", n=(0, -1, 0))
    if u.get("lam_shoulders", True):
        for s, sx in (("R", -1), ("L", 1)):
            sh, el = J["shoulder_" + s], J["elbow_" + s]
            d = (el - sh).normalized()
            for i, t in enumerate((0.02, 0.06)):
                k.cyl(sh + d * (t - 0.02), sh + d * (t + 0.035), 0.058 - i * 0.004, 0.06 - i * 0.004, 8,
                      c1 if i == 0 else c2, "upperarm." + s)
            if u.get("lam_studs"):
                k.stud(sh + d * 0.02 + Vector((sx * 0.058, 0, 0)), 0.01, u["lam_studs"], "upperarm." + s)


@kit.gear("b15_surcoat", hands="")
def g_surcoat(k, J, u):
    """Heraldic charge on the chest of a surcoat (torso / kilt carry the surcoat colour),
    belt and the front slit of the skirt."""
    F = Vector((0, -0.094, 0.585))
    charge(k, F, Vector((1, 0, 0)), Z, Vector((0, -1, 0)), u.get("charge", "cross"),
           u.get("charge_color", "red"), 0.62, "spine")
    hb = u.get("skirt_bottom", 0.22)
    k.box((0, -0.15, (0.4 + hb) / 2), (0.012, 0.01, 0.4 - hb), shade(u["kilt"]), "hips", rot=(-8, 0, 0))


@kit.gear("b15_tabard", hands="")
def g_tabard(k, J, u):
    """Quartered herald's tabard: chest panel, front and back flaps, shoulder wings."""
    a, b = u.get("tabard", "blue"), u.get("tabard2", "gold")
    for sx in (-1, 1):
        for sz, z in ((1, 0.62), (-1, 0.52)):
            k.box((sx * 0.055, -0.088, z), (0.11, 0.014, 0.1), a if sx * sz > 0 else b, "spine")
        for sz, z in ((1, 0.38), (-1, 0.28)):
            k.box((sx * 0.06, -0.165, z), (0.12, 0.014, 0.1), a if sx * sz > 0 else b, "hips", rot=(-8, 0, 0))
            k.box((sx * 0.06, 0.165, z), (0.12, 0.014, 0.1), b if sx * sz > 0 else a, "hips", rot=(8, 0, 0))
        k.box((sx * 0.17, 0.0, 0.65), (0.07, 0.16, 0.012), a if sx < 0 else b, "spine", rot=(0, sx * -35, 0))
    if u.get("tabard_charge"):
        charge(k, Vector((0, -0.098, 0.57)), Vector((1, 0, 0)), Z, Vector((0, -1, 0)), u["tabard_charge"],
               u.get("tabard_charge_color", "gold"), 0.45, "spine")


@kit.gear("b15_quilted", hands="")
def g_quilted(k, J, u):
    c = shade(u["torso"])
    for x in (-0.07, -0.025, 0.025, 0.07):
        k.box((x, -0.083, 0.57), (0.008, 0.01, 0.2), c, "spine")
    for x in (-0.06, 0.0, 0.06):
        k.box((x, -0.16, 0.36), (0.008, 0.01, 0.12), shade(u["kilt"]), "hips", rot=(-8, 0, 0))


@kit.gear("b15_torc", hands="")
def g_torc(k, J, u):
    g = u.get("torc", "gold")
    k.ring((0, -0.005, 0.69), (0, 0.15, 1), 0.075, 10, (0.05, 0.018, 0.018), g, "spine", start=210, arc=300)
    for sx in (-1, 1):
        k.ico((sx * 0.028, -0.07, 0.682), 0.018, g, "spine")


@kit.gear("b15_moustache", hands="")
def g_moustache(k, J, u):
    c = u.get("moustache", u.get("hair") or "hair_red")
    k.box((0, -0.115, 0.79), (0.09, 0.02, 0.018), c, "head")
    for sx in (-1, 1):
        k.box((sx * 0.05, -0.112, 0.755), (0.02, 0.018, 0.07), c, "head", taper=(0.6, 1), rot=(0, sx * -10, 0))


@kit.gear("b15_plaid", hands="")
def g_plaid(k, J, u):
    c = u.get("plaid", "red")
    for s in "RL":
        hip, knee, ank = J["hip_" + s], J["knee_" + s], J["ankle_" + s]
        for a, b, r, bone in ((hip, knee, 0.049, "thigh." + s), (knee, ank, 0.04, "shin." + s)):
            d = (b - a)
            for t in (0.3, 0.7):
                p = a + d * t
                k.cyl(p - d.normalized() * 0.008, p + d.normalized() * 0.008, r, r, 8, c, bone)
        d = (knee - hip)
        k.beam(hip + d * 0.05 + Vector((0, -0.046, 0)), knee - d * 0.05 + Vector((0, -0.04, 0)), 0.014, 0.008, c,
               "thigh." + s)


@kit.gear("b15_phalerae", hands="")
def g_phalerae(k, J, u):
    s, g = u.get("phalerae_strap", "leather_dark"), u.get("phalerae", "gold")
    k.box((0, -0.094, 0.6), (0.17, 0.012, 0.18), s, "spine")
    for (x, z) in ((-0.05, 0.66), (0.05, 0.66), (0, 0.6), (-0.05, 0.54), (0.05, 0.54)):
        k.cyl((x, -0.1, z), (x, -0.108, z), 0.024, 0.024, 8, g, "spine")
        k.stud((x, -0.108, z), 0.012, shade(g), "spine", n=(0, -1, 0))


@kit.gear("b15_satchel", hands="")
def g_satchel(k, J, u):
    c = u.get("satchel", "leather_light")
    k.box((0, -0.08, 0.575), (0.04, 0.014, 0.33), "leather_dark", "spine", rot=(0, -38, 0))
    k.box((0.16, -0.02, 0.4), (0.05, 0.14, 0.12), c, "hips")
    k.box((0.165, -0.02, 0.44), (0.054, 0.144, 0.04), shade(c), "hips")
    k.cyl((-0.15, -0.04, 0.36), (-0.15, -0.04, 0.44), 0.035, 0.03, 6, u.get("flask", "bronze"), "hips")
    k.cyl((-0.15, -0.04, 0.44), (-0.15, -0.04, 0.47), 0.012, 0.012, 5, "wood", "hips")
    k.stud((0.19, -0.09, 0.41), 0.018, u.get("satchel_mark", "red"), "hips", n=(0, -1, 0))


@kit.gear("b15_back_flag", hands="")
def g_back_flag(k, J, u):
    """Small signal flag on a pole strapped to the back."""
    p0, p1 = Vector((0.0, 0.12, 0.45)), Vector((0.0, 0.14, 1.25))
    k.cyl(p0, p1, 0.01, 0.01, 5, u.get("shaft", "wood"), "spine")
    k.cyl(p1, p1 + Vector((0, 0, 0.05)), 0.018, 0.0, 4, "bronze", "spine")
    X = Vector((1, 0, 0))
    k.prism([(0, 0), (0.24, -0.05), (0, -0.18)], X, Z, Vector((0, 1, 0)), p1 + Vector((0.01, 0.0, -0.03)), 0.012,
            u.get("flag", "red"), "spine")
    k.box(p1 + Vector((0.06, 0.0, -0.09)), (0.04, 0.016, 0.04), u.get("flag_mark", "black"), "spine")


@kit.gear("b15_robe_sash", hands="")
def g_robe_sash(k, J, u):
    c = u.get("robe_sash", "gold")
    k.box((0, -0.08, 0.575), (0.05, 0.016, 0.33), c, "spine", rot=(0, 38, 0))
    k.box((0, -0.085, 0.47), (0.24, 0.016, 0.05), c, "spine")


# ---- held gear --------------------------------------------------------------------
@kit.gear("b15_crossbow", hands="LR")
def g_crossbow(k, J, u):
    """Crossbow: stock from the cheek along the line of the two hands, bronze lock, a
    recurved prod across the front, string to the nut; the bolt (proj) flies."""
    wr, wl = J["wrist_R"], J["wrist_L"]
    d = (wl - wr).normalized()
    side = d.cross(Z).normalized()
    up = side.cross(d).normalized()
    wood = u.get("xbow", "wood")
    butt, front = wr - d * 0.12, wl + d * 0.13
    k.beam(butt, front, 0.03, 0.04, wood, "hand.R", up=up)
    k.beam(butt - up * 0.01, butt + d * 0.1 - up * 0.01, 0.034, 0.06, shade(wood), "hand.R", up=up)
    k.box(None, (0.03, 0.05, 0.04), u.get("lock", "bronze"), "hand.R",
          mat=basis_mat(side, up, d, wr + d * 0.03 + up * 0.012))
    k.beam(wr + d * 0.02 - up * 0.02, wr + d * 0.02 - up * 0.07, 0.012, 0.012, u.get("lock", "bronze"), "hand.R",
           up=d)  # trigger
    pc = u.get("prod", "wood_dark")
    pf = front - d * 0.02
    pts = []
    for i in range(7):
        t = -1 + 2 * i / 6
        pts.append(pf + side * t * 0.22 + d * (-0.06 * (1 - t * t) + 0.0) + d * (0.03 * abs(t) ** 3))
    for a, b in zip(pts, pts[1:]):
        k.cyl(a, b, 0.013, 0.013, 5, pc, "hand.R")
    nut = wr + d * 0.07 + up * 0.025
    for p in (pts[0], pts[-1]):
        k.cyl(p, nut, 0.004, 0.004, 3, "linen", "hand.R")
        k.ico(p, 0.016, u.get("prod_tips", "bronze"), "hand.R")
    kit.add_proj(u, nut, d)
    k.cyl(nut, nut + d * 0.26, 0.006, 0.006, 4, "wood", "proj")
    k.leaf(nut + d * 0.26, d, 0.05, 0.014, 0.006, u.get("arrow_tip", "bronze_light"), "proj")
    for sg in (-1, 1):
        k.box(None, (0.004, 0.02, 0.04), u.get("fletch", "white"), "proj",
              mat=basis_mat(side, d.cross(side), d, nut + d * 0.03 + up * sg * 0.008))
    if u.get("xbow_quiver", True):  # bolt case at the right hip
        q = u.get("quiver_color", "leather")
        k.box((-0.16, 0.02, 0.36), (0.05, 0.08, 0.15), q, "hips")
        for dx in (-0.012, 0.012):
            k.cyl((-0.16 + dx, 0.02, 0.43), (-0.16 + dx, 0.02, 0.48), 0.005, 0.005, 3, "wood", "hips")
            k.box((-0.16 + dx, 0.02, 0.49), (0.004, 0.02, 0.03), u.get("fletch", "white"), "hips")


def _scutum_panels(k, C, U, V, N, w, h, field, rim, bone, rows=5):
    R = w * 1.1
    for i in range(rows):
        a = math.radians((i - (rows - 1) / 2) * (60 / (rows - 1)))
        x, zoff = math.sin(a) * R, (math.cos(a) - 1) * R
        hh = h * (0.9 if abs(i - (rows - 1) / 2) > 1.4 else 1.0)
        M = basis_mat(U * math.cos(a) - N * math.sin(a), V, N * math.cos(a) + U * math.sin(a),
                      C + U * x + N * zoff)
        pw = 2 * R * math.sin(math.radians(30 / (rows - 1))) * 1.08
        k.box(None, (pw * 1.06, hh * 1.04, 0.026), rim, bone, mat=M @ T((0, 0, -0.012)))
        k.box(None, (pw, hh, 0.02), field, bone, mat=M @ T((0, 0, 0.004)))


@kit.gear("b15_scutum", hands="L")
def g_scutum(k, J, u):
    """Curved tall scutum: panels on an arc, vertical spina, iron boss, winged emblem."""
    C, U, V, N = kit.shield_frame(J, u)
    s = u.get("shield_r", 0.175) / 0.175
    w, h = 0.3 * s, 0.54 * s
    field, rim = u.get("shield_field", "red"), u.get("shield_rim", "bronze")
    _scutum_panels(k, C, U, V, N, w, h, field, rim, "forearm.L")
    F = C + N * 0.016
    k.beam(F - V * h * 0.47, F + V * h * 0.47, 0.028, 0.014, rim, "forearm.L", up=N)
    k.box(None, (0.1 * s, 0.08 * s, 0.02), shade(rim), "forearm.L", mat=basis_mat(U, V, N, F + N * 0.004))
    em = u.get("emblem", "b15_wings")
    if em:
        kit.EMBLEMS[em](k, F + N * 0.006, U, V, N, {**u, "shield_r": 0.2 * s}, u.get("emblem_color", "gold"),
                        "forearm.L")
    k.cyl(F + N * 0.004, F + N * 0.035, 0.05 * s, 0.025 * s, 8, u.get("boss_color", "iron"), "forearm.L")


def _outline_shield(k, J, u, pts, scale):
    C, U, V, N = kit.shield_frame(J, u)
    field, rim = u.get("shield_field", "white"), u.get("shield_rim", "b15_steel")
    k.prism([(x * scale * 1.07, y * scale * 1.05 - 0.004) for x, y in pts], U, V, N, C - N * 0.012, 0.022, rim,
            "forearm.L")
    k.prism([(x * scale, y * scale) for x, y in pts], U, V, N, C + N * 0.002, 0.02, field, "forearm.L")
    F = C + N * 0.013
    if u.get("field2"):  # party per pale
        half = [(x, y) for x, y in pts if x >= 0]
        k.prism([(0, max(y for _, y in pts) * scale)] + [(x * scale, y * scale) for x, y in half] +
                [(0, min(y for _, y in pts) * scale)], U, V, N, F - N * 0.002, 0.004, u["field2"], "forearm.L")
    charge(k, F, U, V, N, u.get("shield_charge", u.get("charge", "cross")),
           u.get("shield_charge_color", u.get("charge_color", "red")), scale * 1.2, "forearm.L")
    if u.get("shield_boss"):
        k.cyl(F, F + N * 0.03, 0.035, 0.02, 8, u["shield_boss"], "forearm.L")
    return C, U, V, N


@kit.gear("b15_kite", hands="L")
def g_kite(k, J, u):
    pts = [(0.0, 0.2), (0.1, 0.18), (0.15, 0.1), (0.14, -0.02), (0.09, -0.16), (0.0, -0.33), (-0.09, -0.16),
           (-0.14, -0.02), (-0.15, 0.1), (-0.1, 0.18)]
    _outline_shield(k, J, u, pts, u.get("shield_r", 0.175) / 0.175)


@kit.gear("b15_heater", hands="L")
def g_heater(k, J, u):
    pts = [(-0.15, 0.15), (0.15, 0.15), (0.148, 0.02), (0.12, -0.1), (0.06, -0.19), (0.0, -0.23),
           (-0.06, -0.19), (-0.12, -0.1), (-0.148, 0.02)]
    _outline_shield(k, J, u, pts, u.get("shield_r", 0.175) / 0.175)


@kit.gear("b15_pilum", hands="R")
def g_pilum(k, J, u):
    """Pilum: wooden shaft, pyramidal binding block, long thin iron shank, tiny point."""
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0, -0.6, 0.35))).normalized()
    kit.add_proj(u, w, d)
    a, b = w - d * 0.34, w + d * 0.22
    k.cyl(a, b, 0.012, 0.012, 6, u.get("shaft", "wood"), "proj")
    k.cyl(w - d * 0.04, w + d * 0.04, 0.015, 0.015, 6, "leather_dark", "proj")
    k.cyl(b - d * 0.01, b + d * 0.05, 0.02, 0.012, 4, "iron_dark", "proj")
    k.cyl(b + d * 0.05, b + d * 0.36, 0.006, 0.006, 4, "iron", "proj")
    k.cyl(b + d * 0.36, b + d * 0.41, 0.012, 0.0, 4, "iron", "proj")
    k.cyl(a, a - d * 0.03, 0.013, 0.0, 4, "iron", "proj")


@kit.gear("b15_lance", hands="R")
def g_lance(k, J, u):
    """Knight's lance / kontos: long shaft, vamplate cone at the grip, steel head, pennon."""
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0.08, -1, 0.05))).normalized()
    L, g = u.get("spear_len", 1.7), u.get("spear_grip", 0.3)
    a, b = w - d * L * g, w + d * L * (1 - g)
    sc = u.get("shaft", "wood")
    k.cyl(a, w, 0.016, 0.02, 6, sc, "hand.R")
    k.cyl(w, b, 0.02, 0.011, 6, sc, "hand.R")
    if u.get("lance_stripes"):
        for t in (0.25, 0.45, 0.65):
            p = w + (b - w) * t
            k.cyl(p - d * 0.04, p + d * 0.04, 0.019 - t * 0.008, 0.018 - t * 0.008, 6, u["lance_stripes"], "hand.R")
    if u.get("vamplate", True):
        k.cyl(w + d * 0.05, w + d * 0.13, 0.065, 0.018, 8, u.get("vamplate_color", "b15_steel"), "hand.R")
    tip = u.get("spear_tip", "b15_steel")
    k.leaf(b, d, 0.12, 0.022, 0.012, tip, "hand.R", mid=0.3)
    k.cyl(b - d * 0.03, b + d * 0.01, 0.016, 0.012, 6, shade(tip), "hand.R")
    if u.get("pennon"):
        side = Vector((0, 0, 1)) - d * d.z
        side = (-side).normalized()
        p = b - d * 0.06
        X = -d
        k.prism([(0, 0), (0.24, -0.02), (0.18, -0.06), (0.24, -0.1), (0, -0.1)], X, -side, X.cross(-side), p, 0.01,
                u["pennon"], "hand.R")
        if u.get("pennon2"):
            k.prism([(0, -0.035), (0.21, -0.045), (0.21, -0.065), (0, -0.065)], X, -side, X.cross(-side), p, 0.014,
                    u["pennon2"], "hand.R")


@kit.gear("b15_trumpet", hands="R")
def g_trumpet(k, J, u):
    """Long straight herald's trumpet from the lips, bell flared, a heraldic flag hanging."""
    m = Vector((0, -0.12, 0.775))
    w = J["wrist_R"]
    d = (w - m)
    d = Vector((d.x * 0.3, d.y - 0.3, d.z + 0.15)).normalized()
    c = u.get("trumpet_color", "gold")
    end = m + d * 0.55
    k.cyl(m, end, 0.01, 0.014, 6, c, "head")
    k.cyl(end, end + d * 0.1, 0.014, 0.06, 10, c, "head")
    for t in (0.2, 0.45):
        k.cyl(m + d * (0.55 * t - 0.01), m + d * (0.55 * t + 0.01), 0.018, 0.018, 6, shade(c), "head")
    fl = u.get("trumpet_flag")
    if fl:
        p = m + d * 0.3
        side = d.cross(Z).normalized()
        fw = Z.cross(side).normalized()
        k.box(None, (0.012, 0.2, 0.16), fl, "head", mat=basis_mat(side, fw, Z, p + Vector((0, 0, -0.09))))
        k.box(None, (0.016, 0.2, 0.03), u.get("trumpet_flag2", "gold"), "head",
              mat=basis_mat(side, fw, Z, p + Vector((0, 0, -0.17))))
        if u.get("trumpet_charge"):
            k.box(None, (0.02, 0.06, 0.06), u["trumpet_charge"], "head",
                  mat=basis_mat(side, fw, Z, p + Vector((0, 0, -0.09))) @ kit.euler((45, 0, 0)))


@kit.gear("b15_aquila", hands="R")
def g_aquila(k, J, u):
    """Eagle standard: pole, laurel wreath, placard, eagle with raised wings."""
    w = J["wrist_R"]
    x, y = w.x, w.y
    g = u.get("standard_color", "gold")
    k.cyl((x, y, 0.0), (x, y, 1.42), 0.014, 0.014, 6, "wood_dark", "hand.R")
    k.cyl((x, y, 0.0), (x, y, -0.06), 0.014, 0.0, 4, "iron", "hand.R")
    if u.get("aquila_placard", True):
        k.box((x, y, 1.12), (0.16, 0.016, 0.1), u.get("flag", "red"), "hand.R")
        k.box((x, y, 1.12), (0.17, 0.02, 0.016), g, "hand.R")
        for dz in (-0.055, 0.055):
            k.box((x, y, 1.12 + dz), (0.17, 0.02, 0.012), g, "hand.R")
    k.ring((x, y, 1.28), (0, 1, 0), 0.07, 10, (0.03, 0.02, 0.02), u.get("wreath", "laurel"), "hand.R")
    t = Vector((x, y, 1.42))
    k.box(t, (0.1, 0.04, 0.02), g, "hand.R")
    k.chamfer(t + Vector((0, 0.0, 0.07)), (0.05, 0.06, 0.1), g, "hand.R", bevel=0.3)
    k.box(t + Vector((0, -0.035, 0.12)), (0.035, 0.05, 0.035), g, "hand.R")
    k.box(t + Vector((0, -0.065, 0.115)), (0.014, 0.024, 0.016), "bronze_dark", "hand.R", taper=(0.5, 0.5))
    for sx in (-1, 1):
        k.beam(t + Vector((sx * 0.02, 0, 0.09)), t + Vector((sx * 0.12, 0.01, 0.22)), 0.06, 0.012, g, "hand.R",
               taper=(0.5, 1), up=(0, 1, 0))
        k.beam(t + Vector((sx * 0.1, 0, 0.18)), t + Vector((sx * 0.16, 0.01, 0.26)), 0.04, 0.01, shade(g),
               "hand.R", taper=(0.4, 1), up=(0, 1, 0))


@kit.gear("b15_derafsh", hands="R")
def g_derafsh(k, J, u):
    """Derafsh Kaviani: crossbar banner of purple with a gold four-pointed star, jewels,
    tassels in three colours, a gold ball finial."""
    w = J["wrist_R"]
    x, y = w.x, w.y
    k.cyl((x, y, 0.0), (x, y, 1.5), 0.014, 0.014, 6, "wood_dark", "hand.R")
    k.cyl((x - 0.17, y, 1.42), (x + 0.17, y, 1.42), 0.012, 0.012, 6, "gold", "hand.R")
    fl = u.get("flag", "purple")
    k.box((x, y + 0.01, 1.22), (0.3, 0.014, 0.38), fl, "hand.R")
    c = Vector((x, y + 0.01, 1.24))
    pts = []
    for i in range(8):
        a = math.radians(90 + 45 * i)
        r = 0.13 if i % 2 == 0 else 0.04
        pts.append((math.cos(a) * r, math.sin(a) * r))
    for sy in (-1, 1):
        k.prism(pts, Vector((1, 0, 0)), Z, Vector((0, sy, 0)), c + Vector((0, sy * 0.009, 0)), 0.006, "gold",
                "hand.R")
        k.stud(c + Vector((0, sy * 0.014, 0)), 0.022, u.get("jewel", "red"), "hand.R", n=(0, sy, 0))
    k.box((x, y + 0.01, 1.03), (0.3, 0.018, 0.022), "gold", "hand.R")
    for i, col in enumerate(("red", "gold", "purple",
                             "red", "gold")):
        k.box((x - 0.12 + i * 0.06, y + 0.01, 0.97), (0.018, 0.012, 0.11), col, "hand.R", taper=(0.4, 1),
              rot=(180, 0, 0))
    k.ico(Vector((x, y, 1.54)), 0.04, "gold", "hand.R")
    k.cyl((x, y, 1.57), (x, y, 1.66), 0.02, 0.0, 4, "gold", "hand.R")


@kit.gear("b15_grail_banner", hands="R")
def g_grail_banner(k, J, u):
    """Tall banner with a crossbar, swallow tails and the golden Grail."""
    w = J["wrist_R"]
    x, y = w.x, w.y
    k.cyl((x, y, 0.0), (x, y, 1.5), 0.014, 0.014, 6, "wood_dark", "hand.R")
    k.cyl((x, y, 1.5), (x, y, 1.6), 0.024, 0.0, 4, "gold", "hand.R")
    k.cyl((x - 0.17, y, 1.45), (x + 0.17, y, 1.45), 0.012, 0.012, 6, "gold", "hand.R")
    fl, f2 = u.get("flag", "white"), u.get("flag2", "blue")
    k.box((x, y + 0.01, 1.25), (0.3, 0.014, 0.38), fl, "hand.R")
    for sx in (-1, 1):
        k.box((x + sx * 0.08, y + 0.01, 1.02), (0.14, 0.014, 0.1), fl, "hand.R", taper=(0.05, 1), rot=(180, 0, 0))
        k.box((x + sx * 0.142, y + 0.01, 1.25), (0.016, 0.018, 0.38), f2, "hand.R")
    F = Vector((x, y + 0.01, 1.26))
    for sy in (-1, 1):
        kit.EMBLEMS["b15_grail"](k, F + Vector((0, sy * 0.009, 0)), Vector((1, 0, 0)), Z, Vector((0, sy, 0)),
                                 {"shield_r": 0.2}, u.get("grail", "gold"), "hand.R")


@kit.gear("b15_dao", hands="R")
def g_dao(k, J, u):
    """Ring-pommel sabre (Han / Wei / Goguryeo): kit straight blade + ring pommel."""
    kit.GEAR["sword"](k, J, {"blade_shape": "straight", "blade_len": 0.36, "hilt": "iron_dark", **u})
    w = J["wrist_R"]
    fd = (J["wrist_R"] - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.4, 0.6))))).normalized()
    side = d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    k.ring(w - d * 0.1, side, 0.03, 6, (0.024, 0.01, 0.012), u.get("hilt", "iron_dark"), "hand.R")
    if u.get("sword_tassel"):
        k.cyl(w - d * 0.12, w - d * 0.12 + Vector((0, 0.02, -0.1)), 0.012, 0.004, 4, u["sword_tassel"], "hand.R")


@kit.gear("b15_boathook", hands="R")
def g_boathook(k, J, u):
    """Marine's boarding pike with a back-curved hook below the point."""
    kit.GEAR["spear"](k, J, u)
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.15), u.get("spear_grip", 0.4)
    b = w + d * (L * (1 - g) - 0.05)
    side = d.cross(Vector((1, 0, 0))).normalized()
    hk = b - side * 0.06 - d * 0.02
    k.cyl(b, hk, 0.012, 0.01, 5, "iron", "hand.R")
    k.cyl(hk, hk - d * 0.07 + side * 0.02, 0.01, 0.0, 5, "iron", "hand.R")
    if u.get("rope"):
        k.ring(w - d * 0.2, d, 0.045, 8, (0.035, 0.02, 0.02), u["rope"], "hand.R")


@kit.gear("b15_war_drum", hands="LR")
def g_war_drum(k, J, u):
    """Chinese war drum: kit drum, bigger, a ring of nail studs and a painted band."""
    r = u.get("drum_r", 0.14)
    kit.GEAR["drum"](k, J, {**u, "drum_r": r})
    c = Vector(u.get("drum_pos", (0, -0.2, 0.40)))
    k.studs(c + Vector((0, 0, 0.055)), Z, r + 0.004, 12, 0.009, u.get("drum_studs", "gold"), "spine")
    k.studs(c + Vector((0, 0, -0.06)), Z, r + 0.004, 12, 0.009, u.get("drum_studs", "gold"), "spine")
    k.cyl(c + Vector((0, 0, -0.015)), c + Vector((0, 0, 0.015)), r + 0.006, r + 0.006, 12,
          u.get("drum_band", "black"), "spine")


@kit.gear("b15_ankh_sceptre", hands="R")
def g_ankh_sceptre(k, J, u):
    """Was-sceptre / ankh staff of gold with a lapis band."""
    w = J["wrist_R"]
    g = u.get("staff_metal", "gold")
    a, b = Vector((w.x, w.y - 0.02, 0.02)), Vector((w.x, w.y - 0.04, 1.05))
    k.cyl(a, b, 0.014, 0.014, 6, g, "hand.R")
    k.cyl(a, a + Vector((0, 0, 0.04)), 0.02, 0.0, 4, g, "hand.R")
    for z in (0.3, 0.7):
        k.cyl(a.lerp(b, z) - Vector((0, 0, 0.01)), a.lerp(b, z) + Vector((0, 0, 0.01)), 0.018, 0.018, 6,
              u.get("jewel", "blue"), "hand.R")
    k.box(b + Vector((0, 0, 0.02)), (0.13, 0.02, 0.022), g, "hand.R")
    k.ring(b + Vector((0, 0, 0.08)), (0, 1, 0), 0.05, 8, (0.04, 0.018, 0.02), g, "hand.R")
    k.stud(b + Vector((0, -0.015, 0.08)), 0.018, u.get("orb", "glow_amber"), "hand.R")


# ---- emblems ----------------------------------------------------------------------
@kit.emblem("b15_wings")  # Jupiter's winged thunderbolt (scutum)
def e_wings(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    for sx in (-1, 1):
        for i, (a, b) in enumerate((((0.06, 0.0), (0.2, 0.11)), ((0.06, -0.02), (0.2, 0.04)),
                                    ((0.06, -0.04), (0.18, -0.03)))):
            k.strip(F, U, V, N, (sx * a[0] * s, a[1] * s), (sx * b[0] * s, b[1] * s), 0.022 * s, 0.008, ec, bone,
                    lift=0.003)
        k.strip(F, U, V, N, (sx * 0.02 * s, 0.07 * s), (sx * 0.05 * s, 0.2 * s), 0.018 * s, 0.008, ec, bone,
                lift=0.003)
        k.strip(F, U, V, N, (sx * 0.02 * s, -0.07 * s), (sx * 0.05 * s, -0.2 * s), 0.018 * s, 0.008, ec, bone,
                lift=0.003)


@kit.emblem("b15_tanit")  # the sign of Tanit (Carthage)
def e_tanit(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.prism([(-0.07 * s, -0.11 * s), (0.07 * s, -0.11 * s), (0.015 * s, 0.02 * s), (-0.015 * s, 0.02 * s)],
            U, V, N, F + N * 0.004, 0.008, ec, bone)
    k.strip(F, U, V, N, (-0.08 * s, 0.03 * s), (0.08 * s, 0.03 * s), 0.02 * s, 0.008, ec, bone, lift=0.004)
    for sx in (-1, 1):
        k.strip(F, U, V, N, (sx * 0.08 * s, 0.03 * s), (sx * 0.09 * s, 0.07 * s), 0.018 * s, 0.008, ec, bone,
                lift=0.004)
    k.cyl(F + V * 0.085 * s, F + V * 0.085 * s + N * 0.01, 0.038 * s, 0.038 * s, 8, ec, bone)


@kit.emblem("b15_triskele")
def e_triskele(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.cyl(F, F + N * 0.01, 0.025 * s, 0.025 * s, 8, ec, bone)
    for i in range(3):
        a0 = math.radians(90 + 120 * i)
        p = (math.cos(a0) * 0.03 * s, math.sin(a0) * 0.03 * s)
        for j in range(3):
            a = a0 + math.radians(40 * (j + 1))
            r = 0.03 + 0.025 * (j + 1)
            q = (math.cos(a) * r * s, math.sin(a) * r * s)
            k.strip(F, U, V, N, p, q, 0.02 * s, 0.008, ec, bone, lift=0.003)
            p = q


@kit.emblem("b15_chi_rho")
def e_chi_rho(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.strip(F, U, V, N, (0, -0.12 * s), (0, 0.12 * s), 0.024 * s, 0.008, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (-0.08 * s, -0.08 * s), (0.08 * s, 0.06 * s), 0.024 * s, 0.008, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (0.08 * s, -0.08 * s), (-0.08 * s, 0.06 * s), 0.024 * s, 0.008, ec, bone, lift=0.004)
    k.ring(F + V * 0.085 * s + N * 0.004, N, 0.035 * s, 6, (0.024 * s, 0.014, 0.008), ec, bone, start=-90, arc=270)


@kit.emblem("b15_grail")
def e_grail(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    k.prism([(-0.07 * s, 0.1 * s), (0.07 * s, 0.1 * s), (0.05 * s, 0.03 * s), (0.015 * s, 0.0),
             (-0.015 * s, 0.0), (-0.05 * s, 0.03 * s)], U, V, N, F + N * 0.004, 0.008, ec, bone)
    k.strip(F, U, V, N, (0, 0.0), (0, -0.08 * s), 0.02 * s, 0.008, ec, bone, lift=0.004)
    k.strip(F, U, V, N, (-0.05 * s, -0.1 * s), (0.05 * s, -0.1 * s), 0.024 * s, 0.008, ec, bone, lift=0.004)
    for i in range(5):  # rays
        a = math.radians(50 + 20 * i)
        k.strip(F, U, V, N, (math.cos(a) * 0.12 * s, 0.1 * s + math.sin(a) * 0.04 * s),
                (math.cos(a) * 0.16 * s, 0.1 * s + math.sin(a) * 0.09 * s), 0.012 * s, 0.006, ec, bone, lift=0.004)


@kit.emblem("b15_bends")
def e_bends(k, F, U, V, N, u, ec, bone):
    charge(k, F, U, V, N, "bends3", ec, kit._es(u), bone)


@kit.emblem("b15_dragon")  # a rampant red dragon, very stylised
def e_dragon(k, F, U, V, N, u, ec, bone):
    s = kit._es(u)
    for a, b, w in (((-0.06, -0.1), (0.0, -0.02), 0.04), ((0.0, -0.02), (0.04, 0.07), 0.05),
                    ((0.04, 0.07), (0.0, 0.12), 0.03), ((0.0, 0.12), (-0.05, 0.11), 0.02),
                    ((0.02, 0.04), (0.11, 0.1), 0.03), ((0.03, 0.02), (0.1, -0.03), 0.025),
                    ((-0.06, -0.1), (-0.1, -0.05), 0.018), ((0.0, -0.04), (0.06, -0.12), 0.018)):
        k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), w * s, 0.008, ec, bone, lift=0.004)


# ---- poses ------------------------------------------------------------------------
kit.POSES["b15_xbow"] = {"twist": -32, "head": (0, 0, 28),
                         "elbow_L": (0.13, -0.17, 0.62), "wrist_L": (0.07, -0.31, 0.62),
                         "elbow_R": (-0.21, 0.02, 0.6), "wrist_R": (-0.05, -0.12, 0.65),
                         "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
kit.POSES["b15_xbow_kneel"] = {**kit.POSES["b15_xbow"]}
kit.POSES["b15_trumpet"] = {"lean": -6, "head": (-10, 0, 0),
                            "elbow_R": (-0.2, -0.1, 0.62), "wrist_R": (-0.08, -0.25, 0.7),
                            "elbow_L": (0.20, -0.02, 0.50), "wrist_L": (0.21, -0.06, 0.38)}
kit.POSES["b15_shieldwall"] = {**kit.SHIELD_UP, "lean": 5, "twist": -10, "head": (0, 0, 8),
                               "elbow_R": (-0.25, 0.07, 0.70), "wrist_R": (-0.21, -0.02, 0.80),
                               "spear_dir": (0.06, -1, -0.15), "spear_grip": 0.5,
                               "elbow_L": (0.21, -0.07, 0.53), "wrist_L": (0.12, -0.21, 0.52),
                               "knee_L": (0.10, -0.07, 0.22), "ankle_L": (0.11, -0.10, 0.055),
                               "knee_R": (-0.10, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055)}
kit.POSES["b15_sarissa"] = {  # pike upright on the march, small shield slung on the left forearm
    **kit.SHIELD_UP, "lean": 2, "twist": -6, "head": (0, 0, 4),
    "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.2, -0.12, 0.45),
    "spear_dir": (0, -0.05, 1), "spear_grip": 0.2,
    "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}
kit.POSES["b15_levelled"] = {  # long spear levelled two-handed at the hip
    "lean": 6, "twist": -12, "head": (0, 0, 10),
    "elbow_R": (-0.22, 0.04, 0.52), "wrist_R": (-0.17, -0.08, 0.5),
    "elbow_L": (0.2, -0.1, 0.52), "wrist_L": (0.08, -0.25, 0.54),
    "spear_dir": (0.08, -1, 0.06), "spear_grip": 0.3, **kit.LUNGE}


# ---- attack -----------------------------------------------------------------------
@kit.attack("b15_crossbow")
def a_crossbow(c):
    """Crossbow: shoulder it and sight (weight settles, eye down the stock), hold, loose
    with a kick (muzzle jumps), then lower it to span the next bolt."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, dw=(0, 0.015, 0.035), turn=(4, 0, 0))
        P1.arm(s, dw=(0, 0.04, 0.06), turn=(-14, 0, 0))
        P2.arm(s, dw=(0, 0.02, -0.06), turn=(24, 0, 0))
    P0.R("spine", x=3, z=-4); P0.R("head", x=6, z=4)
    P1.R("spine", x=-6, z=3); P1.R("head", x=-4)
    P2.R("spine", x=10); P2.R("head", x=8)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.01, -0.016)); P0.R("thigh.R", x=6); P0.R("shin.R", x=12)
        P1.R("hips", tr=(0, 0.022, -0.004))
        P2.R("hips", tr=(0, 0.006, -0.03))
        for s in "RL":
            P2.R("thigh." + s, x=-10); P2.R("shin." + s, x=20)
    keys = std_keys(c, P0, P1, P2, hold=0.08, follow_t=0.74)
    return kit._proj_keys(c, keys, kit.ANTIC + 0.08 + 0.01, 3.0, dur=0.16, arc=0.03)


kit.ATTACK_FROM_GEAR[:0] = [("b15_crossbow", "b15_crossbow"), ("b15_pilum", "throw"), ("b15_trumpet", "horn"),
                            ("b15_aquila", "wave"), ("b15_derafsh", "wave"), ("b15_grail_banner", "wave"),
                            ("b15_dao", "swing"), ("b15_lance", "couch"), ("b15_boathook", "thrust"),
                            ("b15_war_drum", "drum"), ("b15_ankh_sceptre", "cast")]


# ---- builders ---------------------------------------------------------------------
def qin_chariot(u):
    """Kit chariot with a bronze-ribbed parasol over the car (the Qin command chariot)."""
    k = kit.chariot(u)
    cy, fz = 0.2, 0.30
    pc = u.get("parasol", "white")
    k.cyl((0.0, cy + 0.17, fz), (0.0, cy + 0.17, fz + 1.2), 0.014, 0.014, 6, "wood_dark", "car")
    top = Vector((0.0, cy + 0.05, fz + 1.25))
    k.cyl(top - Vector((0, 0, 0.12)), top, 0.42, 0.03, 12, pc, "car")
    k.cyl(top - Vector((0, 0, 0.14)), top - Vector((0, 0, 0.12)), 0.43, 0.42, 12, u.get("parasol_trim", "red"), "car")
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.cyl(top + Vector((0, 0, 0.005)), top + Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, -0.115)), 0.006,
              0.006, 3, "bronze", "car")
    k.ico(top + Vector((0, 0, 0.02)), 0.03, "bronze", "car")
    k.beam((0.0, cy + 0.17, fz + 1.12), top, 0.02, 0.02, "wood_dark", "car")
    return k


kit.BUILDERS["qin_chariot"] = qin_chariot


def armoured_horse(u):
    """Kit cavalry + a cataphract trapper on the horse instead of the kit's box barding:
    rows of scales hanging down both flanks and over the chest, a scaled crinet round the
    neck and a chamfron on the face. horse_armour / horse_armour2 (colours),
    horse_armour_rows (default 3)."""
    k = kit.cavalry(u)
    c1 = u.get("horse_armour", "iron")
    c2 = u.get("horse_armour2", shade(c1))
    q = {**kit.QUADS["horse"], **u.get("horse", {})}
    bw, bl, bh = q["body"]
    bc = Vector(q["body_c"])
    old = k.prefix
    k.prefix = "horse_"
    top = bc.z + bh / 2
    nrow = u.get("horse_armour_rows", 3)
    n = 7
    for r in range(nrow):
        z = top - 0.05 - r * 0.075
        for sx in (-1, 1):
            for i in range(n):
                y = bc.y - bl * 0.5 + bl * (i + 0.5) / n + (0.02 if r % 2 else 0)
                k.box((sx * (bw / 2 + 0.03 + r * 0.004), y, z), (0.02, bl / n * 1.02, 0.085),
                      c1 if (i + r) % 2 == 0 else c2, "body", taper=(1, 0.9), rot=(0, sx * -6, 0))
    for r in range(2):  # over the rump behind the saddle
        y = bc.y + 0.2 + r * 0.09
        k.box((0, y, top + 0.012), (bw + 0.06, 0.095, 0.03), c1 if r % 2 == 0 else c2, "body")
    for r in range(nrow):  # chest
        k.box((0, bc.y - bl * 0.5 - 0.06 - r * 0.004, top - 0.07 - r * 0.075), (bw * 0.95, 0.03, 0.085),
              c1 if r % 2 == 0 else c2, "body")
    n0, n1, r0, r1 = q["neck"]
    n0, n1 = Vector(n0), Vector(n1)
    for i in range(4):  # crinet
        a, b = n0.lerp(n1, i / 4), n0.lerp(n1, (i + 1) / 4 + 0.03)
        rr = r0 + (r1 - r0) * i / 4
        k.cyl(a, b, rr * 1.18, rr * 1.12, 8, c1 if i % 2 == 0 else c2, "neck")
    hd = Vector(q["head_dir"]).normalized()
    hc = n1 + hd * q["head_len"] * 0.45 + Vector((0, 0, 0.02))
    up = Vector((0, hd.z, -hd.y))
    if up.z < 0:
        up = -up
    x = Vector((1, 0, 0))
    k.box(None, (q["head_w"] * 0.95, 0.024, q["head_len"] * 0.85), c1, "head",
          mat=basis_mat(x, up, hd, hc + up * q["head_w"] * 0.5))
    k.stud(hc + up * q["head_w"] * 0.6 - hd * 0.03, 0.022, u.get("horse_armour_boss", "gold"), "head", n=up)
    if u.get("horse_armour_spike"):
        k.cyl(hc + up * q["head_w"] * 0.55 - hd * 0.08, hc + up * 0.16 - hd * 0.12, 0.016, 0.0, 5,
              u["horse_armour_spike"], "head")
    k.prefix = old
    return k


kit.BUILDERS["armoured_horse"] = armoured_horse
