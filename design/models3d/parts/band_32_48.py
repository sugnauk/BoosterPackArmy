"""Early-medieval to Tudor parts (levels 32-48: Franks, Carolingians, Vikings, Normans, the
Holy Roman Empire, crusaders and Templars, Ayyubids, Sherwood outlaws, Mongols, English of
Agincourt, Hussites, Inca, Tudor England). Everything is prefixed b32_.

Helmets (u["helmet"]; helmet_color / helmet_trim as in the kit; most take "coif" = a mail
colour for a mail hood under the helmet):
  b32_nasal        conical Norman / Viking helm with a broad nasal (nasal=False drops it)
  b32_spangen      segmented spangenhelm; spectacles=True for the Viking spectacle guard
  b32_great_helm   flat-topped "bucket" great helm (helm_top flat|sugar, helm_cross colour,
                   helm_crown colour) -- a closed helmet (see CLOSED)
  b32_kettle       kettle hat (broad iron brim)
  b32_bascinet     bascinet with mail aventail; visor=True adds the pointed hounskull visor
                   (closed), helm_crown adds a crown circlet
  b32_morion       Tudor comb morion (plume colour optional)
  b32_close_helm   Tudor close helmet / armet with visor slits (closed)
  b32_mongol       Mongol bowl helmet with spike, plume tassel and lamellar neck flaps
  b32_fur_hat      Mongol fur-brimmed hat with a cloth crown (helmet_color, fur colour)
  b32_turban       wrapped turban (turban_spike=True over a helmet point)
  b32_hood         hooded capelet with a liripipe tail (hood_feather colour)
  b32_cap          soft pointed cap with a turned-up brim (hood_feather colour) -- Robin's
  b32_coif         bare mail coif
  b32_tonsure      monk's tonsure (set hair_under)
  b32_mitre        bishop's mitre with lappets
  b32_imperial_crown  Carolingian octagonal plate crown with arch and cross
  b32_tudor_bonnet flat Tudor bonnet with a laid feather and jewels
  b32_bear_hood    berserker bear-head hood
  b32_inca_helm    round Inca cane/copper helmet; helm_feathers = [colours] for a crest
  b32_llautu       Inca braided headband with a fringe / feathers (feathers list)
CLOSED = the helmets that hide the face: put "closed_helmets": CLOSED in the unit / style.

Worn gear: b32_mail (hauberk rings over torso + skirt), b32_surcoat (tabard with a cross or
emblem front and back: surcoat_emblem, surcoat_color2), b32_gambeson (quilting), b32_plate
(breastplate, fauld, gorget, couters, poleyns), b32_deel (Mongol robe flap + sash),
b32_unku (Inca tocapu tunic), b32_vest (Mongol wrestler's zodog), b32_back_banner (raven /
tug / flag on the back: back_banner = raven|tug|flag).
Shields (left arm): b32_kite, b32_heater, b32_round (planked Viking / Saracen round shield
with an iron boss), b32_buckler, b32_inca_shield, b32_pavise (slung on the back).
Weapons: b32_crossbow, b32_handgonne (both fire with the b32_aim attack), b32_throw_axe
(thrown), b32_lance (couched lance with pennon), b32_pole (two-handed: pole_head =
dane_axe | flail | bill | pollaxe | halberd | partisan | staff | macana), b32_linstock
(gunner's match staff, one hand), b32_star_mace (Inca champi), b32_cross_staff (processional cross), b32_trumpet (herald),
b32_lyre (skald), b32_banner (flag: banner_style square|tails|vexillum, banner_emblem),
b32_tug (Mongol horse-tail standard), b32_trap (a gin trap thrown at the enemy).
Emblems: b32_pattee, b32_lions, b32_eagle, b32_raven, b32_chalice, b32_rose, b32_quarters,
b32_bayeux, b32_pinwheel, b32_tocapu, b32_bend, b32_cross, b32_chevrons, b32_chief.
Poses: b32_pole (two-handed port), b32_pole_level, b32_xbow (crossbow shouldered), b32_heal,
b32_skald, b32_trumpet, b32_staff_hold (two-handed staff/pole in front).
Attacks: b32_aim (crossbow / gun: shoulder, aim, loose with a kick), b32_pole_chop and
b32_pole_thrust (two-handed polearms: the left hand slides along the shaft with the right).
Builders: b32_war_wagon (Hussite wagon fort section, animated with anim_vehicles.tank),
b32_cannon (Tudor culverin + gunner, animated with anim_vehicles.wheeled_gun).
"""
import math
from mathutils import Vector
import kit
from kit import Pose, std_keys, body_keys, shade, T, euler, basis_mat, ANTIC, IMPACT
from parts import anim_vehicles as av

PALETTE_EXTRA = {
    "b32_mail": "#7f878e", "b32_mail_dark": "#4b5258",
    "b32_steel": "#c3cad0", "b32_steel_dark": "#7c858c",
    "b32_quilt": "#d6c49a", "b32_quilt_dark": "#a8945f",
    "b32_white": "#eeeae0", "b32_black": "#26221f",
    "b32_fur_grey": "#8c8170", "b32_fur_white": "#e6dfd0",
    "b32_feather_red": "#c8352a", "b32_feather_yellow": "#e8b52a", "b32_feather_green": "#3f9a4a",
}
SHADE_EXTRA = {"b32_mail": "b32_mail_dark", "b32_mail_dark": "black", "b32_steel": "b32_steel_dark",
               "b32_steel_dark": "iron_dark", "b32_quilt": "b32_quilt_dark", "b32_quilt_dark": "leather_light",
               "b32_white": "linen", "b32_black": "black", "b32_fur_grey": "fur_dark", "b32_fur_white": "b32_fur_grey",
               "b32_feather_red": "red_dark", "b32_feather_yellow": "bronze", "b32_feather_green": "tunic_green"}

CLOSED = ("corinthian", "b32_great_helm", "b32_close_helm", "b32_bascinet_visor")

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ======================================================================================
# helpers
# ======================================================================================
def coif(k, u, color, chin=False, collar=True):
    """Mail hood under a helmet: sides and back of the head, chin piece, collar on the shoulders."""
    for sx in (-1, 1):
        k.box((sx * 0.112, 0.012, 0.8), (0.03, 0.2, 0.17), color, "head", taper=(1, 1.05))
    k.box((0, 0.11, 0.8), (0.235, 0.035, 0.18), color, "head")
    if chin:
        k.box((0, -0.075, 0.735), (0.2, 0.07, 0.05), color, "head", taper=(0.8, 1))
    if collar:
        k.cyl((0, 0.005, 0.73), (0, 0.005, 0.665), 0.11, 0.15, 10, color, "spine")
        k.cyl((0, 0.005, 0.672), (0, 0.005, 0.662), 0.152, 0.152, 10, shade(color), "spine")


def emblem_on(k, name, F, U, V, N, size, color, bone, color2=None):
    """Draw a registered emblem at F on the plane U/V facing N, scaled so 1.0 = a shield's."""
    if name and name in kit.EMBLEMS:
        uu = {"shield_r": 0.175 * size}
        if color2:
            uu["emblem_color2"] = color2
        kit.EMBLEMS[name](k, F, U, V, N, uu, color, bone)


def flag_emblem(k, name, c, size, color, bone, color2=None, thick=0.014):
    """Emblem on both faces of a flag hanging in the X/Z plane centred at c."""
    for sy in (-1, 1):
        n = Y * sy
        emblem_on(k, name, c + n * (thick / 2 + 0.001), X * -sy, Z, n, size, color, bone, color2)


def glow_flash(k, p, d, name, parent, size=0.07):
    p, d = Vector(p), Vector(d).normalized()
    k.bone(name, p, p + d * 0.05, parent)
    k.leaf(p, d, size * 2.2, size, size * 0.8, "glow_orange", name, mid=0.3)
    k.ico(p + d * size * 0.4, size * 0.7, "glow_gold", name)


# ======================================================================================
# helmets
# ======================================================================================
@kit.helmet("b32_coif")
def h_coif(k, u):
    c = u.get("helmet_color", "b32_mail")
    k.chamfer((0, 0.01, 0.925), (0.245, 0.24, 0.1), c, "head", bevel=0.4)
    coif(k, u, c)


@kit.helmet("b32_nasal")
def h_nasal(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "iron_dark")
    if u.get("coif"):
        coif(k, u, u["coif"])
    k.cyl((0, 0, 0.862), (0, 0, 0.935), 0.128, 0.124, 10, M, "head")
    k.cyl((0, 0, 0.935), (0, -0.012, 1.13), 0.124, 0.0, 10, M, "head")
    kit.helm_band(k, 0.868, 0.132, trim, h=0.022, sides=10)
    for i in range(4):
        a = math.radians(90 * i + 45)
        k.beam((0.122 * math.cos(a), 0.122 * math.sin(a), 0.94), (0.01 * math.cos(a), 0.01 * math.sin(a) - 0.012, 1.12),
               0.012, 0.01, trim, "head")
    if u.get("nasal", True):
        k.box((0, -0.134, 0.83), (0.036, 0.014, 0.12), M, "head", taper=(0.8, 1))
        k.box((0, -0.142, 0.83), (0.01, 0.006, 0.1), trim, "head")
    u["_crest_top"] = Vector((0, -0.012, 1.12))


@kit.helmet("b32_spangen")
def h_spangen(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    if u.get("coif"):
        coif(k, u, u["coif"])
    k.chamfer((0, 0.005, 0.93), (0.252, 0.248, 0.16), M, "head", bevel=0.42)
    k.cyl((0, 0, 0.99), (0, 0, 1.06), 0.07, 0.0, 8, M, "head")
    kit.helm_band(k, 0.866, 0.131, trim, h=0.026, sides=12, rivets=10)
    for i in range(4):  # the frame bands
        a = math.radians(90 * i)
        k.beam((0.128 * math.cos(a), 0.128 * math.sin(a), 0.87), (0.03 * math.cos(a), 0.03 * math.sin(a), 1.04),
               0.022, 0.012, trim, "head")
    k.ico((0, 0, 1.06), 0.018, trim, "head")
    if u.get("spectacles"):  # Gjermundbu spectacle guard
        for sx in (-1, 1):
            k.ring((sx * 0.045, -0.125, 0.842), (0, -1, 0), 0.032, 6, (0.026, 0.014, 0.016), trim, "head")
        k.box((0, -0.132, 0.815), (0.025, 0.014, 0.06), trim, "head")
    elif u.get("nasal", True):
        k.box((0, -0.134, 0.83), (0.032, 0.014, 0.11), trim, "head", taper=(0.8, 1))
    if u.get("plume"):
        k.cyl((0, 0, 1.05), (0, 0.06, 1.2), 0.03, 0.01, 6, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0, 1.05))


@kit.helmet("b32_great_helm")
def h_great_helm(k, u):
    M, trim = u.get("helmet_color", "b32_steel"), u.get("helmet_trim", "iron_dark")
    top = u.get("helm_top", "flat")
    k.cyl((0, 0.0, 0.70), (0, 0.0, 0.965), 0.138, 0.134, 12, M, "head")
    if top == "sugar":
        k.cyl((0, 0, 0.965), (0, 0, 1.06), 0.134, 0.05, 12, M, "head")
        k.ico((0, 0, 1.06), 0.05, M, "head")
        ctop = Vector((0, 0, 1.08))
    else:
        k.cyl((0, 0, 0.965), (0, 0, 0.99), 0.134, 0.118, 12, shade(M), "head")
        ctop = Vector((0, 0, 0.99))
    kit.helm_band(k, 0.705, 0.141, trim, h=0.016, sides=12)
    k.box((0, -0.136, 0.855), (0.21, 0.02, 0.022), "black", "head")             # eye slit
    k.box((0, -0.14, 0.886), (0.22, 0.012, 0.02), trim, "head")
    cc = u.get("helm_cross", trim)
    k.box((0, -0.143, 0.79), (0.026, 0.012, 0.12), cc, "head")                  # the cross reinforce
    k.box((0, -0.143, 0.81), (0.11, 0.012, 0.022), cc, "head")
    for sx in (-1, 1):
        for i in range(3):  # breaths
            k.box((sx * (0.035 + 0.018 * i), -0.137, 0.77), (0.008, 0.01, 0.03), "black", "head")
        k.stud((sx * 0.12, -0.06, 0.88), 0.011, trim, "head", n=(sx, -0.5, 0))
    if u.get("helm_crown"):
        g = u["helm_crown"]
        k.cyl(ctop + Vector((0, 0, -0.03)), ctop + Vector((0, 0, 0.0)), 0.125, 0.128, 12, g, "head")
        for i in range(6):
            a = 2 * math.pi * i / 6
            k.cyl(ctop + Vector((0.126 * math.cos(a), 0.126 * math.sin(a), -0.005)),
                  ctop + Vector((0.13 * math.cos(a), 0.13 * math.sin(a), 0.06)), 0.024, 0.0, 4, g, "head")
            k.stud(ctop + Vector((0.13 * math.cos(a + 0.5), 0.13 * math.sin(a + 0.5), -0.015)), 0.011,
                   u.get("jewel", "red"), "head")
    if u.get("helm_mantle"):  # cloth mantling hanging behind
        k.box((0, 0.135, 0.86), (0.2, 0.02, 0.24), u["helm_mantle"], "head", taper=(1.2, 1), rot=(8, 0, 0))
    u["_crest_top"] = ctop


@kit.helmet("b32_kettle")
def h_kettle(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "iron_dark")
    if u.get("coif"):
        coif(k, u, u["coif"])
    k.chamfer((0, 0.005, 0.935), (0.236, 0.232, 0.15), M, "head", bevel=0.45)
    k.cyl((0, 0, 0.892), (0, 0, 0.866), 0.125, 0.182, 14, M, "head")
    k.cyl((0, 0, 0.866), (0, 0, 0.857), 0.182, 0.182, 14, trim, "head")
    k.box((0, 0.0, 1.0), (0.022, 0.228, 0.02), trim, "head")
    kit.helm_band(k, 0.895, 0.128, trim, h=0.014, sides=12, rivets=8)
    u["_crest_top"] = Vector((0, 0, 1.0))


@kit.helmet("b32_bascinet")
def h_bascinet(k, u):
    M, trim = u.get("helmet_color", "b32_steel"), u.get("helmet_trim", "iron_dark")
    av_c = u.get("aventail", "b32_mail")
    # mail aventail to the shoulders
    for sx in (-1, 1):
        k.box((sx * 0.112, 0.015, 0.78), (0.03, 0.2, 0.15), av_c, "head")
    k.box((0, 0.11, 0.78), (0.235, 0.035, 0.16), av_c, "head")
    k.box((0, -0.08, 0.725), (0.2, 0.06, 0.06), av_c, "head", taper=(0.8, 1))
    k.cyl((0, 0.005, 0.72), (0, 0.005, 0.66), 0.115, 0.16, 10, av_c, "spine")
    # the pointed skull
    k.cyl((0, 0.01, 0.84), (0, 0.01, 0.95), 0.13, 0.126, 10, M, "head")
    k.cyl((0, 0.01, 0.95), (0, 0.04, 1.1), 0.126, 0.0, 10, M, "head")
    for sx in (-1, 1):
        k.box((sx * 0.118, 0.0, 0.79), (0.024, 0.15, 0.1), M, "head")
    kit.helm_band(k, 0.845, 0.133, trim, h=0.014, sides=10, rivets=10)
    if u.get("visor"):  # hounskull "pig-face" visor
        b = Vector((0, -0.11, 0.84))
        k.cyl(b, b + Vector((0, -0.14, -0.015)), 0.11, 0.016, 8, M, "head")
        k.box((0, -0.16, 0.868), (0.17, 0.05, 0.012), "black", "head")
        for sx in (-1, 1):
            k.box((sx * 0.06, -0.15, 0.868), (0.05, 0.03, 0.03), M, "head")
            k.stud((sx * 0.12, -0.04, 0.85), 0.014, trim, "head", n=(sx, 0, 0))
        for i in range(4):
            k.stud((0.02 * (i - 1.5), -0.2, 0.81), 0.006, "black", "head")
    if u.get("helm_crown"):
        g = u["helm_crown"]
        k.cyl((0, 0.01, 0.93), (0, 0.01, 0.97), 0.132, 0.126, 10, g, "head")
        for i in range(8):
            a = 2 * math.pi * i / 8
            p0 = Vector((0.13 * math.cos(a), 0.01 + 0.13 * math.sin(a), 0.965))
            k.cyl(p0, p0 + Vector((0.008 * math.cos(a), 0.008 * math.sin(a), 0.055 if i % 2 == 0 else 0.03)),
                  0.02, 0.0, 4, g, "head")
            k.stud(p0 + Vector((0, 0, -0.02)), 0.01, u.get("jewel", "red") if i % 2 else "white", "head")
    u["_crest_top"] = Vector((0, 0.04, 1.1))


@kit.helmet("b32_bascinet_visor")  # the same with the hounskull visor down (a closed helmet)
def h_bascinet_visor(k, u):
    u["visor"] = True
    h_bascinet(k, u)


@kit.helmet("b32_morion")
def h_morion(k, u):
    M, trim = u.get("helmet_color", "b32_steel"), u.get("helmet_trim", "bronze")
    k.chamfer((0, 0.005, 0.925), (0.245, 0.25, 0.15), M, "head", bevel=0.45)
    # boat-shaped brim, rising front and back
    k.cyl((0, 0, 0.872), (0, 0, 0.862), 0.17, 0.17, 12, M, "head")
    for sy in (-1, 1):
        k.box((0, sy * 0.19, 0.89), (0.2, 0.08, 0.014), M, "head", rot=(sy * -28, 0, 0))
        k.box((0, sy * 0.225, 0.912), (0.16, 0.012, 0.02), trim, "head", rot=(sy * -28, 0, 0))
    for sx in (-1, 1):
        k.box((sx * 0.165, 0, 0.86), (0.04, 0.2, 0.012), M, "head", rot=(0, sx * 14, 0))
    # the comb
    pts = [(-0.11, 0.0), (-0.09, 0.05), (-0.04, 0.085), (0.04, 0.085), (0.09, 0.05), (0.11, 0.0)]
    k.prism(pts, Y, Z, X, (0, 0.0, 0.97), 0.016, M, "head")
    k.studs((0, 0, 0.88), (0, 0, 1), 0.128, 8, 0.009, trim, "head")
    if u.get("plume"):
        k.cyl((0.03, 0.1, 0.95), (0.06, 0.2, 1.12), 0.03, 0.012, 6, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0, 1.05))


@kit.helmet("b32_close_helm")
def h_close(k, u):
    M, trim = u.get("helmet_color", "b32_steel"), u.get("helmet_trim", "iron_dark")
    k.chamfer((0, 0.0, 0.86), (0.255, 0.26, 0.27), M, "head", bevel=0.4)
    k.box((0, -0.0, 1.0), (0.018, 0.24, 0.04), M, "head")                        # comb
    k.box((0, -0.12, 0.81), (0.17, 0.06, 0.12), M, "head", taper=(0.6, 1.2), rot=(10, 0, 0))   # bevor
    k.box((0, -0.133, 0.875), (0.18, 0.012, 0.016), "black", "head")             # sight
    k.box((0, -0.132, 0.9), (0.2, 0.012, 0.012), trim, "head")
    for sx in (-1, 1):
        k.stud((sx * 0.12, -0.03, 0.86), 0.014, trim, "head", n=(sx, 0, 0))
        k.box((sx * 0.05, -0.145, 0.83), (0.045, 0.006, 0.006), "black", "head")
    k.cyl((0, 0.01, 0.73), (0, 0.01, 0.69), 0.11, 0.13, 10, M, "head")          # gorget
    if u.get("plume"):
        k.cyl((0, 0.1, 0.98), (0, 0.25, 1.12), 0.035, 0.012, 6, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0, 1.0))


@kit.helmet("b32_mongol")
def h_mongol(k, u):
    M, trim = u.get("helmet_color", "iron"), u.get("helmet_trim", "bronze")
    fl = u.get("flaps", "leather")
    for sx in (-1, 1):  # lamellar flaps over the ears
        k.box((sx * 0.116, 0.02, 0.8), (0.028, 0.17, 0.15), fl, "head", taper=(1, 1.1))
        for z in (0.76, 0.81):
            k.box((sx * 0.131, 0.02, z), (0.006, 0.17, 0.008), shade(fl), "head")
    k.box((0, 0.118, 0.79), (0.24, 0.03, 0.17), fl, "head")
    k.box((0, 0.134, 0.76), (0.22, 0.006, 0.008), shade(fl), "head")
    k.cyl((0, 0, 0.865), (0, 0, 0.94), 0.13, 0.12, 10, M, "head")
    k.cyl((0, 0, 0.94), (0, 0, 1.06), 0.12, 0.02, 10, M, "head")
    kit.helm_band(k, 0.87, 0.134, u.get("fur") or trim, h=0.03 if u.get("fur") else 0.02, sides=10)
    for i in range(4):
        a = math.radians(90 * i + 45)
        k.beam((0.12 * math.cos(a), 0.12 * math.sin(a), 0.9), (0.02 * math.cos(a), 0.02 * math.sin(a), 1.05),
               0.01, 0.01, trim, "head")
    k.cyl((0, 0, 1.05), (0, 0, 1.15), 0.012, 0.004, 5, trim, "head")
    k.ico((0, 0, 1.07), 0.018, trim, "head")
    if u.get("plume"):  # dyed horsehair tassel
        k.cyl((0, 0, 1.08), (0, 0.03, 1.0), 0.03, 0.06, 7, u["plume"], "head")
    u["_crest_top"] = Vector((0, 0, 1.1))


@kit.helmet("b32_fur_hat")
def h_fur_hat(k, u):
    c, fur = u.get("helmet_color", "red"), u.get("fur", "fur")
    k.cyl((0, 0.005, 0.9), (0, 0.005, 1.06), 0.125, 0.03, 8, c, "head")
    k.ico((0, 0.005, 1.065), 0.022, u.get("helmet_trim", "gold"), "head")
    k.cyl((0, 0.005, 0.855), (0, 0.005, 0.93), 0.15, 0.142, 10, fur, "head")
    for sx in (-1, 1):  # ear flaps
        k.box((sx * 0.12, 0.03, 0.81), (0.04, 0.12, 0.09), fur, "head", taper=(1, 0.8))
    k.box((0, 0.11, 0.81), (0.2, 0.05, 0.1), fur, "head")
    k.box((0, -0.14, 0.925), (0.12, 0.03, 0.05), fur, "head", rot=(-20, 0, 0))   # turned-up front
    if u.get("plume"):
        k.cyl((0, 0.005, 1.06), (0, 0.05, 1.18), 0.012, 0.025, 5, u["plume"], "head")


@kit.helmet("b32_turban")
def h_turban(k, u):
    c = u.get("helmet_color", "b32_white")
    if u.get("turban_spike"):
        k.cyl((0, 0, 0.94), (0, 0, 1.12), 0.1, 0.0, 8, u.get("helmet_metal", "iron"), "head")
        k.cyl((0, 0, 1.08), (0, 0, 1.17), 0.012, 0.0, 5, u.get("helmet_metal", "iron"), "head")
    else:
        k.chamfer((0, 0.005, 0.96), (0.22, 0.22, 0.12), c, "head", bevel=0.45)
    for i, (z, r) in enumerate(((0.875, 0.134), (0.912, 0.14), (0.95, 0.128))):
        k.cyl((0, 0.005, z - 0.022), (0, 0.005 + (0.01 if i % 2 else -0.01), z + 0.022), r, r - 0.008, 10,
              c if i % 2 == 0 else shade(c), "head", twist=0.3 * i)
    k.box((0, -0.13, 0.9), (0.04, 0.02, 0.07), u.get("helmet_trim", shade(c)), "head", rot=(0, 30, 0))
    if u.get("turban_tail"):
        k.box((0.06, 0.12, 0.8), (0.05, 0.02, 0.2), c, "head", rot=(10, 0, 0))
    u["_crest_top"] = Vector((0, 0, 1.0))


@kit.helmet("b32_hood")
def h_hood(k, u):
    c = u.get("helmet_color", "tunic_green")
    k.chamfer((0, 0.015, 0.915), (0.25, 0.25, 0.13), c, "head", bevel=0.4)
    for sx in (-1, 1):
        k.box((sx * 0.115, 0.02, 0.8), (0.035, 0.18, 0.2), c, "head")
    k.box((0, 0.115, 0.8), (0.24, 0.04, 0.2), c, "head")
    k.box((0, -0.113, 0.88), (0.2, 0.02, 0.025), shade(c), "head")            # rim round the face
    # the capelet over the shoulders, dagged hem, and the liripipe
    k.cyl((0, 0.01, 0.72), (0, 0.01, 0.6), 0.13, 0.2, 10, c, "spine")
    k.ring((0, 0.01, 0.595), (0, 0, 1), 0.195, 10, (0.06, 0.02, 0.04), shade(c), "spine")
    k.cyl((0, 0.12, 0.95), (0, 0.2, 0.78), 0.035, 0.012, 5, c, "head")
    if u.get("hood_feather"):
        k.beam((0.08, 0.02, 0.97), (0.16, 0.12, 1.13), 0.03, 0.008, u["hood_feather"], "head", taper=(0.3, 1))


@kit.helmet("b32_cap")
def h_cap_b32(k, u):
    c = u.get("helmet_color", "tunic_green")
    k.cyl((0, 0.01, 0.88), (0, 0.06, 1.06), 0.13, 0.015, 8, c, "head")
    k.cyl((0, 0.01, 0.87), (0, 0.01, 0.91), 0.15, 0.14, 10, shade(c), "head")
    k.box((0, -0.14, 0.905), (0.16, 0.04, 0.04), shade(c), "head", taper=(1, 0.5), rot=(-25, 0, 0))   # peak
    if u.get("hood_feather"):
        k.beam((-0.09, -0.02, 0.92), (-0.2, 0.18, 1.12), 0.035, 0.008, u["hood_feather"], "head", taper=(0.25, 1))
        k.beam((-0.09, -0.02, 0.92), (-0.19, 0.17, 1.1), 0.004, 0.012, shade(u["hood_feather"]), "head")


@kit.helmet("b32_tonsure")
def h_tonsure(k, u):
    k.cyl((0, 0.01, 0.975), (0, 0.01, 0.985), 0.075, 0.075, 10, u.get("skin", "skin"), "head")


@kit.helmet("b32_mitre")
def h_mitre(k, u):
    c, tr = u.get("helmet_color", "b32_white"), u.get("helmet_trim", "gold")
    k.cyl((0, 0, 0.88), (0, 0, 0.93), 0.128, 0.128, 10, c, "head")
    k.cyl((0, 0, 0.885), (0, 0, 0.905), 0.131, 0.131, 10, tr, "head")
    for sy in (-1, 1):
        pts = [(-0.12, 0.0), (0.12, 0.0), (0.1, 0.14), (0.0, 0.24), (-0.1, 0.14)]
        k.prism(pts, X, Z, Y, (0, sy * 0.04, 0.92), 0.04, c, "head")
        k.box((0, sy * 0.063, 1.02), (0.022, 0.008, 0.2), tr, "head")
    k.box((0, -0.064, 1.0), (0.12, 0.008, 0.02), tr, "head")
    for sx in (-1, 1):
        k.box((sx * 0.05, 0.13, 0.79), (0.03, 0.01, 0.16), c, "head", rot=(8, 0, 0))
        k.box((sx * 0.05, 0.135, 0.72), (0.032, 0.01, 0.02), tr, "head", rot=(8, 0, 0))


@kit.helmet("b32_imperial_crown")
def h_imp_crown(k, u):
    g, j = u.get("helmet_color", "gold"), u.get("jewel", "red")
    k.cyl((0, 0, 0.88), (0, 0, 0.96), 0.13, 0.11, 8, u.get("crown_inner", "purple"), "head")
    for i in range(8):  # the eight plates
        a = 2 * math.pi * (i + 0.5) / 8
        p = Vector((0.134 * math.cos(a), 0.134 * math.sin(a), 0.94))
        tall = i % 2 == 0
        k.box(p, (0.1, 0.016, 0.13 if tall else 0.1), g, "head", rot=(0, 0, math.degrees(a) + 90))
        k.box(p + Vector((0, 0, 0.065 if tall else 0.05)), (0.1, 0.016, 0.02), g, "head",
              rot=(90, 0, math.degrees(a) + 90))
        o = Vector((math.cos(a), math.sin(a), 0))
        k.stud(p + o * 0.01, 0.016, j if tall else u.get("jewel2", "blue"), "head", n=o)
        if tall:
            for dz in (-0.04, 0.04):
                k.stud(p + o * 0.01 + Vector((0, 0, dz)), 0.008, "white", "head", n=o)
    # arch front to back and the cross on the front plate
    pts = [Vector((0, -0.13, 1.0)), Vector((0, -0.08, 1.08)), Vector((0, 0.0, 1.1)), Vector((0, 0.08, 1.08)),
           Vector((0, 0.13, 1.0))]
    for a_, b_ in zip(pts, pts[1:]):
        k.beam(a_, b_, 0.024, 0.016, g, "head")
    k.box((0, -0.135, 1.06), (0.016, 0.016, 0.09), g, "head")
    k.box((0, -0.135, 1.075), (0.06, 0.016, 0.016), g, "head")


@kit.helmet("b32_tudor_bonnet")
def h_bonnet(k, u):
    c, tr = u.get("helmet_color", "black"), u.get("helmet_trim", "gold")
    k.cyl((0, 0.005, 0.9), (0, 0.005, 0.96), 0.13, 0.135, 10, c, "head")
    k.cyl((0, 0.01, 0.955), (0, 0.01, 0.975), 0.2, 0.19, 14, c, "head")          # the flat brim
    k.studs((0, 0.01, 0.965), (0, 0, 1), 0.185, 10, 0.012, tr, "head")
    k.stud((0, 0.006, 0.99), 0.03, u.get("jewel", "red"), "head")
    if u.get("plume"):
        k.beam((0.06, -0.05, 0.99), (0.22, 0.12, 0.98), 0.07, 0.012, u["plume"], "head", taper=(0.4, 1), up=(0, 0, 1))


@kit.helmet("b32_bear_hood")
def h_bear(k, u):
    f = u.get("helmet_color", "bear_brown")
    k.chamfer((0, 0.02, 0.92), (0.26, 0.27, 0.15), f, "head", bevel=0.4)
    k.chamfer((0, -0.11, 0.95), (0.16, 0.14, 0.09), f, "head", bevel=0.35)       # snout over the brow
    k.chamfer((0, -0.19, 0.94), (0.09, 0.08, 0.06), u.get("muzzle", "bear_muzzle"), "head", bevel=0.3)
    k.box((0, -0.228, 0.95), (0.04, 0.02, 0.025), "black", "head")
    for sx in (-1, 1):
        k.ico((sx * 0.09, 0.0, 1.01), (0.035, 0.025, 0.035), f, "head")
        k.box((sx * 0.05, -0.15, 0.975), (0.025, 0.01, 0.015), "black", "head")
        k.box((sx * 0.025, -0.19, 0.91), (0.012, 0.012, 0.035), "teeth", "head", taper=(0.3, 0.3), rot=(180, 0, 0))
    k.box((0, 0.12, 0.79), (0.26, 0.05, 0.22), f, "head")
    for sx in (-1, 1):  # paws over the shoulders
        k.box((sx * 0.11, -0.06, 0.68), (0.08, 0.09, 0.05), f, "spine")
        for i in range(3):
            k.box((sx * (0.09 + 0.02 * i), -0.11, 0.665), (0.012, 0.03, 0.012), "claw", "spine", taper=(0.4, 0.4))


@kit.helmet("b32_inca_helm")
def h_inca(k, u):
    M, trim = u.get("helmet_color", "b32_inca_cane"), u.get("helmet_trim", "bronze")
    M = M if M in kit.PALETTE else "wood"
    k.chamfer((0, 0.005, 0.93), (0.25, 0.245, 0.16), M, "head", bevel=0.48)
    for z in (0.89, 0.93, 0.97):
        k.cyl((0, 0.005, z - 0.006), (0, 0.005, z + 0.006), 0.127 - (z - 0.89) * 0.6, 0.127 - (z - 0.89) * 0.6, 10,
              shade(M), "head")
    kit.helm_band(k, 0.868, 0.131, trim, h=0.022, sides=10)
    k.ico((0, 0.0, 1.01), 0.028, trim, "head")
    fe = u.get("helm_feathers")
    if fe:
        for i, c in enumerate(fe):
            a = math.radians(-50 + 100 * i / max(1, len(fe) - 1))
            k.beam((0, 0.03, 1.0), (0.2 * math.sin(a), 0.05 + 0.04 * math.cos(a), 1.0 + 0.2 * math.cos(a)), 0.04, 0.01,
                   c, "head", taper=(0.3, 1), up=(0, 1, 0))
    u["_crest_top"] = Vector((0, 0, 1.0))


@kit.helmet("b32_llautu")
def h_llautu(k, u):
    c = u.get("helmet_color", "red")
    k.cyl((0, 0.005, 0.89), (0, 0.005, 0.925), 0.125, 0.125, 10, c, "head")
    k.ring((0, 0.005, 0.907), (0, 0, 1), 0.127, 10, (0.03, 0.01, 0.034), u.get("helmet_trim", "b32_black"), "head",
           color2=c)
    if u.get("fringe"):  # the royal fringe over the brow
        for i in range(7):
            k.box((-0.06 + 0.02 * i, -0.13, 0.86), (0.012, 0.008, 0.05), u["fringe"], "head")
    for i, f in enumerate(u.get("feathers", [])):
        k.beam((0, 0.0, 0.92), (0.06 * (i - (len(u["feathers"]) - 1) / 2), 0.02, 1.13), 0.03, 0.008, f, "head",
               taper=(0.3, 1), up=(0, 1, 0))


# ======================================================================================
# worn gear
# ======================================================================================
@kit.gear("b32_mail", hands="")
def g_mail(k, J, u):
    """Mail hauberk: ring rows over the torso (torso colour should be the mail) and the
    skirt (kilt), with a riding slit at the front."""
    c = u.get("mail", "b32_mail")
    d = shade(c)
    for z in (0.5, 0.55, 0.6, 0.65):
        w = 0.21 + (z - 0.45) / 0.25 * 0.07
        k.box((0, -0.079, z), (w, 0.006, 0.008), d, "spine")
        k.box((0, 0.079, z), (w, 0.006, 0.008), d, "spine")
    hb = u.get("skirt_bottom", 0.29)
    for z in (0.42, 0.36, 0.3, 0.24):
        if z > hb + 0.02:
            r = 0.112 + (0.47 - z) / (0.47 - hb) * 0.04
            k.cyl((0, 0, z - 0.004), (0, 0, z + 0.004), r + 0.003, r + 0.003, 10, d, "hips", twist=0.31)
    k.box((0, -0.15, (hb + 0.38) / 2), (0.014, 0.01, 0.38 - hb), d, "hips")


@kit.gear("b32_gambeson", hands="")
def g_gambeson(k, J, u):
    c = shade(u.get("torso", "b32_quilt"))
    for x in (-0.07, -0.025, 0.025, 0.07):
        k.box((x, -0.079, 0.575), (0.008, 0.006, 0.22), c, "spine")
    for z in (0.53, 0.62):
        k.box((0, -0.079, z), (0.22, 0.006, 0.008), c, "spine")
    for z in (0.42, 0.36):
        r = 0.112 + (0.47 - z) / 0.18 * 0.04
        k.cyl((0, 0, z - 0.004), (0, 0, z + 0.004), r + 0.003, r + 0.003, 10, c, "hips", twist=0.31)


@kit.gear("b32_surcoat", hands="")
def g_surcoat(k, J, u):
    """Sleeveless surcoat: front/back panels over the torso (torso colour shows at the
    sides as mail), skirt = kilt colour. surcoat (colour), surcoat_emblem (EMBLEMS name,
    default b32_cross), surcoat_emblem_color, surcoat_color2."""
    c = u.get("surcoat", u.get("kilt", "b32_white"))
    for sy in (-1, 1):
        k.box((0, sy * 0.081, 0.575), (0.2, 0.008, 0.24), c, "spine", taper=(1.3, 1))
        k.box((0, sy * 0.06, 0.695), (0.2, 0.05, 0.02), c, "spine")
    k.box((0, 0, 0.47), (0.232, 0.168, 0.026), u.get("belt", "leather_dark"), "spine")
    em = u.get("surcoat_emblem", "b32_cross")
    ec = u.get("surcoat_emblem_color", "red")
    for sy in (-1, 1):
        n = Y * sy
        emblem_on(k, em, Vector((0, sy * 0.087, 0.585)), X * -sy, Z, n, u.get("surcoat_emblem_size", 0.75), ec,
                  "spine", u.get("surcoat_color2"))


@kit.gear("b32_plate", hands="")
def g_plate(k, J, u):
    """Plate harness: breastplate with a ridge, fauld lames, gorget, couters and poleyns.
    Set sleeve / forearm / thigh / shin to the steel colour in the unit for full plate."""
    s = u.get("plate", "b32_steel")
    d = shade(s)
    k.chamfer((0, -0.055, 0.585), (0.24, 0.09, 0.21), s, "spine", bevel=0.35, taper=(1.12, 1))
    k.box((0, -0.1, 0.59), (0.012, 0.012, 0.17), d, "spine")
    k.box((0, -0.098, 0.67), (0.2, 0.012, 0.014), d, "spine")
    k.cyl((0, 0, 0.71), (0, 0, 0.665), 0.085, 0.13, 10, s, "spine")
    if not u.get("long_robe"):
        for i, z in enumerate((0.45, 0.415, 0.38)):
            k.cyl((0, 0, z + 0.02), (0, 0, z - 0.02), 0.12 + i * 0.012, 0.13 + i * 0.012, 10, s if i % 2 == 0 else d,
                  "hips")
    for sd in "RL":
        el = J["elbow_" + sd]
        k.ico(el + Vector((0, 0.01, 0)), 0.045, s, "forearm." + sd)
        k.stud(el + Vector((0.04 if sd == "L" else -0.04, 0.02, 0)), 0.02, d, "forearm." + sd)
        if u.get("plate_legs", True):
            kn = J["knee_" + sd]
            k.ico(kn + Vector((0, -0.02, 0)), (0.048, 0.04, 0.05), s, "shin." + sd)
            k.stud(kn + Vector((0, -0.055, 0)), 0.016, d, "shin." + sd)


@kit.gear("b32_deel", hands="")
def g_deel(k, J, u):
    """Mongol deel: the overlapping front flap across the chest, collar and broad sash."""
    tr = u.get("deel_trim", "gold")
    k.beam((0.09, -0.081, 0.69), (-0.1, -0.081, 0.49), 0.05, 0.008, tr, "spine")
    k.box((0, -0.04, 0.705), (0.16, 0.08, 0.022), tr, "spine")
    k.box((0, 0, 0.465), (0.235, 0.17, 0.06), u.get("sash", "b32_white"), "spine")
    k.box((0.05, -0.09, 0.43), (0.04, 0.01, 0.08), u.get("sash", "b32_white"), "spine")


@kit.gear("b32_vest", hands="")
def g_vest(k, J, u):
    """Mongol wrestler's zodog: open-fronted sleeved jacket over the shoulders."""
    c = u.get("vest", "red")
    for sx in (-1, 1):
        k.box((sx * 0.08, 0.0, 0.66), (0.08, 0.17, 0.1), c, "spine")
        k.box((sx * 0.1, 0.03, 0.57), (0.03, 0.12, 0.12), c, "spine")
    k.box((0, 0.08, 0.6), (0.23, 0.012, 0.2), c, "spine")


@kit.gear("b32_unku", hands="")
def g_unku(k, J, u):
    """Inca unku tunic: a tocapu band at the waist and a chequered yoke."""
    a, b = u.get("tocapu", "b32_black"), u.get("tocapu2", "b32_white")
    for i in range(8):
        x = -0.1 + i * 0.0285
        k.box((x, -0.081, 0.43), (0.028, 0.008, 0.028), a if i % 2 else b, "spine")
        k.box((x, -0.081, 0.402), (0.028, 0.008, 0.028), b if i % 2 else a, "spine")
    for i, x in enumerate((-0.045, 0.0, 0.045)):
        k.box((x, -0.081, 0.645), (0.04, 0.008, 0.04), a if i % 2 else u.get("tocapu3", "red"), "spine", rot=(0, 45, 0))
    hb = u.get("skirt_bottom", 0.29)
    k.cyl((0, 0, hb + 0.03), (0, 0, hb + 0.012), 0.149, 0.152, 10, a, "hips", twist=0.31)


@kit.gear("b32_back_banner", hands="")
def g_back_banner(k, J, u):
    """Banner on a pole strapped to the back: back_banner = raven | tug | flag."""
    st = u.get("back_banner", "raven")
    p0, p1 = Vector((0.0, 0.135, 0.42)), Vector((0.0, 0.16, 1.5))
    k.cyl(p0, p1, 0.013, 0.013, 6, "wood_dark", "spine")
    if st == "tug":
        _tug_head(k, p1, u, "spine")
        return
    fl = u.get("back_flag", "b32_white")
    if st == "raven":  # the Hrafnsmerki: a rounded triangular flag with a fringe
        pts = [(0, 0), (0, -0.34), (0.12, -0.3), (0.24, -0.2), (0.32, -0.08), (0.34, 0.0)]
        k.prism(pts, X, Z, Y, p1 + Vector((0.0, 0.01, -0.02)), 0.014, fl, "spine")
        for i in range(6):
            a = math.radians(-90 + 90 * i / 5)
            r = 0.34
            k.box(p1 + Vector((0.34 + 0.0 * i, 0.01, -0.02)) + Vector((r * math.cos(a) - 0.34, 0, r * math.sin(a))),
                  (0.02, 0.016, 0.04), u.get("back_fringe", "red"), "spine")
        flag_emblem(k, "b32_raven", p1 + Vector((0.12, 0.01, -0.13)), 0.75, u.get("back_emblem_color", "b32_black"),
                    "spine")
    else:
        c = p1 + Vector((0.15, 0.01, -0.18))
        k.box(c, (0.3, 0.014, 0.3), fl, "spine")
        flag_emblem(k, u.get("back_emblem"), c, 0.8, u.get("back_emblem_color", "red"), "spine")
    k.leaf(p1, Z, 0.08, 0.025, 0.008, "iron", "spine")


# ======================================================================================
# shields
# ======================================================================================
def _shield_emblem(k, u, C, U, V, N, face, dv=0.0, size=None):
    em = u.get("emblem")
    if em and em in kit.EMBLEMS:
        uu = dict(u)
        if size is not None:
            uu["shield_r"] = 0.175 * size
        kit.EMBLEMS[em](k, C + N * face + V * dv, U, V, N, uu, u.get("emblem_color", "gold"), "forearm.L")


def _outline(k, pts, sc, U, V, N, C, thick, color):
    k.prism([(x * sc, y * sc) for x, y in pts], U, V, N, C, thick, color, "forearm.L")


@kit.gear("b32_kite", hands="L")
def g_kite(k, J, u):
    """Norman kite shield: shield_r (half-width, 0.15), shield_field, shield_rim, emblem,
    shield_boss (colour or None)."""
    u.setdefault("shield_offset", (0.03, -0.04, -0.07))
    C, U, V, N = kit.shield_frame(J, u)
    w = u.get("shield_r", 0.15)
    h = w * 2.9
    pts = [(w * math.cos(math.radians(a)), h * 0.3 + w * 0.5 * math.sin(math.radians(a))) for a in range(0, 181, 30)]
    pts += [(-w * 0.96, h * 0.12), (-w * 0.7, -h * 0.25), (-w * 0.3, -h * 0.55), (0, -h * 0.7),
            (w * 0.3, -h * 0.55), (w * 0.7, -h * 0.25), (w * 0.96, h * 0.12)]
    rim, field = u.get("shield_rim", "leather_dark"), u.get("shield_field", "red")
    _outline(k, pts, 1.06, U, V, N, C - N * 0.012, 0.016, rim)
    _outline(k, pts, 1.0, U, V, N, C, 0.016, field)
    _shield_emblem(k, u, C, U, V, N, 0.009, dv=h * 0.02, size=w / 0.17)
    if u.get("shield_boss", "iron"):
        k.cyl(C + N * 0.008 + V * h * 0.12, C + N * 0.03 + V * h * 0.12, 0.03, 0.014, 8, u.get("shield_boss", "iron"),
              "forearm.L")


@kit.gear("b32_heater", hands="L")
def g_heater(k, J, u):
    """Heater shield (flat top): shield_r (half-width, 0.15), shield_field, shield_rim, emblem."""
    u.setdefault("shield_offset", (0.03, -0.04, -0.03))
    C, U, V, N = kit.shield_frame(J, u)
    w = u.get("shield_r", 0.15)
    h = w * 2.3
    pts = [(w, h * 0.45), (-w, h * 0.45), (-w, h * 0.05), (-w * 0.88, -h * 0.2), (-w * 0.6, -h * 0.4),
           (0, -h * 0.58), (w * 0.6, -h * 0.4), (w * 0.88, -h * 0.2), (w, h * 0.05)]
    rim, field = u.get("shield_rim", "leather_dark"), u.get("shield_field", "red")
    _outline(k, pts, 1.07, U, V, N, C - N * 0.012, 0.016, rim)
    _outline(k, pts, 1.0, U, V, N, C, 0.016, field)
    _shield_emblem(k, u, C, U, V, N, 0.009, dv=h * 0.02, size=w / 0.16)


@kit.gear("b32_round", hands="L")
def g_round(k, J, u):
    """Planked round shield with an iron boss: shield_r (0.19), shield_field, shield_rim,
    emblem (painted under the boss), shield_boss (colour)."""
    C, U, V, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.19)
    rim, field = u.get("shield_rim", "leather_dark"), u.get("shield_field", "red")
    k.cyl(C - N * 0.03, C - N * 0.004, r * 0.85, r * 1.03, 14, rim, "forearm.L")
    k.cyl(C - N * 0.004, C + N * 0.008, r, r, 14, field, "forearm.L")
    for x in (-0.5, 0.0, 0.5):
        k.box(None, (0.006, r * 1.9 * math.sqrt(1 - (x * 0.8) ** 2), 0.002), shade(field), "forearm.L",
              mat=basis_mat(U, V, N, C + N * 0.009 + U * x * r * 0.62))
    _shield_emblem(k, u, C, U, V, N, 0.009, size=r / 0.19)
    b = u.get("shield_boss", "iron")
    k.cyl(C + N * 0.008, C + N * 0.02, 0.055 * r / 0.19, 0.055 * r / 0.19, 10, shade(b), "forearm.L")
    k.cyl(C + N * 0.02, C + N * 0.05, 0.048 * r / 0.19, 0.02 * r / 0.19, 10, b, "forearm.L")
    if u.get("shield_studs", True):
        k.studs(C + N * 0.008, N, r * 0.96, 10, 0.009, shade(rim), "forearm.L")


@kit.gear("b32_buckler", hands="L")
def g_buckler(k, J, u):
    u.setdefault("shield_offset", (0.0, -0.05, 0.0))
    C, U, V, N = kit.shield_frame(J, u)
    r, c = u.get("shield_r", 0.085), u.get("shield_field", "b32_steel")
    k.cyl(C - N * 0.01, C + N * 0.01, r, r * 0.9, 12, c, "forearm.L")
    k.cyl(C + N * 0.01, C + N * 0.035, r * 0.45, r * 0.15, 8, shade(c), "forearm.L")
    k.cyl(C - N * 0.012, C - N * 0.002, r * 1.05, r * 1.05, 12, shade(c), "forearm.L")


@kit.gear("b32_inca_shield", hands="L")
def g_inca_shield(k, J, u):
    """Small square Inca shield of cane covered in cloth, a tocapu field and a fringe."""
    C, U, V, N = kit.shield_frame(J, u)
    s = u.get("shield_r", 0.14)
    M = basis_mat(U, V, N, C)
    k.box(None, (s * 1.5, s * 1.5, 0.02), u.get("shield_rim", "wood"), "forearm.L", mat=M @ T((0, 0, -0.008)))
    a, b = u.get("shield_field", "red"), u.get("emblem_color", "b32_feather_yellow")
    for i in range(3):
        for j in range(3):
            k.box(None, (s * 0.42, s * 0.42, 0.006), a if (i + j) % 2 else b, "forearm.L",
                  mat=M @ T(((i - 1) * s * 0.45, (j - 1) * s * 0.45, 0.006)))
    for i in range(6):
        k.box(None, (s * 0.2, s * 0.35, 0.006), u.get("fringe", "b32_feather_green"), "forearm.L",
              mat=M @ T((-s * 0.62 + i * s * 0.25, -s * 0.9, 0.004)))


@kit.gear("b32_pavise", hands="")
def g_pavise(k, J, u):
    """Crossbowman's pavise slung on the back, painted (emblem, emblem_color)."""
    c = Vector((0.0, 0.135, 0.5))
    Mb = T(c) @ euler((8, 0, 0))
    w, h = 0.36, 0.56
    f = u.get("pavise", u.get("shield_field", "red"))
    k.box(None, (w + 0.02, 0.03, h + 0.02), u.get("shield_rim", "wood_dark"), "spine", mat=Mb)
    k.box(None, (w, 0.012, h), f, "spine", mat=Mb @ T((0, 0.018, 0)))
    k.box(None, (0.07, 0.03, h), shade(f), "spine", mat=Mb @ T((0, 0.024, 0)))           # the central ridge
    n = (Mb.to_3x3() @ Y).normalized()
    emblem_on(k, u.get("pavise_emblem", u.get("emblem")), Mb @ Vector((0, 0.04, 0.06)), Mb.to_3x3() @ -X,
              Mb.to_3x3() @ Z, n, 1.05, u.get("pavise_emblem_color", u.get("emblem_color", "gold")), "spine")
    k.box((0, -0.03, 0.6), (0.03, 0.17, 0.015), "leather_dark", "spine", rot=(0, 40, 0))


# ======================================================================================
# weapons
# ======================================================================================
@kit.gear("b32_crossbow", hands="R")
def g_crossbow(k, J, u):
    """Crossbow (tiller along xbow_dir from the right hand, bolt on the proj bone)."""
    w = J["wrist_R"]
    d = Vector(u.get("xbow_dir", (0.02, 0.15, 1))).normalized()
    side = d.cross(Vector((0, -1, 0))) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    side.normalize()
    top = side.cross(d).normalized()           # the face the bolt lies on
    u["ge_dir"] = tuple(d)
    wood = u.get("stock", "wood")
    k.beam(w - d * 0.14 - top * 0.015, w + d * 0.36, 0.035, 0.04, wood, "hand.R", taper=(0.8, 0.7), up=top)
    k.beam(w - d * 0.2 - top * 0.03, w - d * 0.1, 0.04, 0.07, shade(wood), "hand.R", up=top)      # butt
    f = w + d * 0.34
    prod = u.get("prod", "iron_dark")
    for sg in (-1, 1):
        k.beam(f, f + side * sg * 0.2 - d * 0.04, 0.02, 0.016, prod, "hand.R", taper=(0.5, 1), up=top)
        k.cyl(f + side * sg * 0.2 - d * 0.04, w + d * 0.08 + top * 0.02, 0.0035, 0.0035, 3, "linen", "hand.R")
    k.cyl(f + d * 0.02, f + d * 0.09, 0.03, 0.03, 6, "iron", "hand.R")       # stirrup
    k.box(w + d * 0.02 - top * 0.035, (0.012, 0.012, 0.08), "iron_dark", "hand.R", rot=(0, 0, 0))  # trigger
    nut = w + d * 0.08 + top * 0.025
    kit.add_proj(u, nut, d)
    k.cyl(nut, nut + d * 0.3, 0.006, 0.006, 4, "wood", "proj")
    k.leaf(nut + d * 0.3, d, 0.04, 0.014, 0.006, "iron", "proj")
    for sg in (-1, 1):
        k.box(None, (0.004, 0.018, 0.035), u.get("fletch", "b32_white"), "proj",
              mat=basis_mat(side, top, d, nut + d * 0.02 + top * sg * 0.008))
    if u.get("bolt_case", True):
        k.box((-0.13, 0.04, 0.4), (0.06, 0.05, 0.13), "leather", "hips")
        for i in range(3):
            k.cyl((-0.14 + 0.02 * i, 0.04, 0.46), (-0.14 + 0.02 * i, 0.045, 0.5), 0.005, 0.005, 3, "wood", "hips")


@kit.gear("b32_handgonne", hands="R")
def g_handgonne(k, J, u):
    """Hussite pistala: an iron tube on a wooden tiller, fired from the shoulder."""
    w = J["wrist_R"]
    d = Vector(u.get("xbow_dir", (0.02, 0.15, 1))).normalized()
    u["ge_dir"] = tuple(d)
    k.cyl(w - d * 0.2, w + d * 0.12, 0.02, 0.022, 6, "wood", "hand.R")
    k.cyl(w + d * 0.1, w + d * 0.42, 0.032, 0.028, 8, u.get("barrel", "iron_dark"), "hand.R")
    for t in (0.14, 0.28, 0.4):
        k.cyl(w + d * (t - 0.01), w + d * (t + 0.01), 0.036, 0.036, 8, "iron", "hand.R")
    m = w + d * 0.43
    kit.add_proj(u, m, d)
    k.ico(m + d * 0.02, 0.022, "glow_orange", "proj")
    k.ico(m + d * 0.04, 0.03, "plume_cream", "proj")
    k.box((-0.13, 0.03, 0.42), (0.05, 0.05, 0.08), "leather", "hips")   # powder pouch


@kit.gear("b32_throw_axe", hands="R")
def g_throw_axe(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0, -0.6, 0.35))).normalized()
    kit.add_proj(u, w, d)
    k.cyl(w - d * 0.07, w + d * 0.22, 0.012, 0.011, 6, "wood", "proj")
    bd = kit.blade_dir(d, "forward", (0, -1, 0))
    kit.axe_head(k, w + d * 0.18, d, bd, u, bone="proj", size=0.75, beard=False, color=u.get("blade", "iron"))
    for i, x in enumerate((0.13, -0.13)):  # spares on the belt
        p = Vector((x, -0.04, 0.44))
        k.cyl(p + Vector((0, 0, 0.05)), p - Vector((0, 0, 0.14)), 0.01, 0.01, 5, "wood", "hips")
        k.box(p + Vector((0, -0.04, 0.03)), (0.012, 0.08, 0.06), u.get("blade", "iron"), "hips", taper=(1, 1.4))


@kit.gear("b32_lance", hands="R")
def g_lance(k, J, u):
    """Knight's lance: spear_dir / spear_len (1.9) / spear_grip, vamplate, pennon (colour),
    pennon2 (second colour)."""
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0.06, -1, 0.05))).normalized()
    L, g = u.get("spear_len", 1.9), u.get("spear_grip", 0.3)
    a, b = w - d * L * g, w + d * L * (1 - g)
    sh = u.get("shaft", "wood")
    k.cyl(a, w + d * 0.1, 0.016, 0.022, 6, sh, "hand.R")
    k.cyl(w + d * 0.1, b, 0.022, 0.01, 6, sh, "hand.R")
    k.cyl(w + d * 0.08, w + d * 0.16, 0.012, 0.06, 8, u.get("vamplate", "iron"), "hand.R")
    k.leaf(b, d, 0.1, 0.02, 0.012, u.get("spear_tip", "iron"), "hand.R", mid=0.3)
    if u.get("pennon"):
        side = Z - d * d.z
        side = side.normalized() if side.length > 1e-3 else Z
        n = d.cross(side).normalized()
        p0 = b - d * 0.08
        k.prism([(0, 0), (-0.25, 0.0), (-0.3, -0.06), (-0.2, -0.06), (-0.25, -0.12), (0, -0.1)], d, side, n,
                p0, 0.008, u["pennon"], "hand.R")
        if u.get("pennon2"):
            k.prism([(0, -0.035), (-0.22, -0.035), (-0.22, -0.065), (0, -0.065)], d, side, n, p0, 0.011,
                    u["pennon2"], "hand.R")


def _pole_head(k, u, top, d, side, bone):
    st = u.get("pole_head", "bill")
    metal = u.get("blade", "iron")
    fwd = kit.blade_dir(d, "forward", (0, -1, 0))
    if st == "dane_axe":
        kit.axe_head(k, top - d * 0.05, d, fwd, u, bone=bone, size=1.35, beard=True, color=metal)
    elif st == "flail":
        hinge = top + d * 0.02
        k.cyl(top - d * 0.03, hinge, 0.02, 0.02, 6, "iron_dark", bone)
        tip = hinge + Vector((0, -0.05, -0.04)) + fwd * 0.02
        k.cyl(hinge, hinge + (tip - hinge) * 0.4, 0.007, 0.007, 4, "iron_dark", bone)
        sd = (Vector((0, -0.3, -1))).normalized()
        k.cyl(hinge + Vector((0, -0.02, -0.02)), hinge + Vector((0, -0.02, -0.02)) + sd * 0.26, 0.026, 0.024, 6,
              u.get("flail_color", "wood_dark"), bone)
        for i in range(3):
            p = hinge + Vector((0, -0.02, -0.02)) + sd * (0.08 + i * 0.07)
            k.ring(p, sd, 0.028, 4, (0.016, 0.02, 0.016), "iron", bone, start=45 * i)
    elif st == "staff":
        k.cyl(top - d * 0.04, top + d * 0.02, 0.02, 0.02, 6, "iron_dark", bone)
    elif st == "linstock":
        k.cyl(top, top + d * 0.05, 0.012, 0.0, 5, "iron", bone)
        k.beam(top, top + side * 0.05 + d * 0.06, 0.008, 0.008, "iron_dark", bone)
        k.ico(top + side * 0.05 + d * 0.07, 0.016, "glow_orange", bone)
    elif st == "macana":
        k.beam(top - d * 0.22, top + d * 0.12, 0.08, 0.02, u.get("macana", "wood_dark"), bone, taper=(1.2, 1), up=fwd)
        for t in (-0.15, -0.05, 0.05):
            k.stud(top + d * t + fwd * 0.0, 0.016, "gold", bone)
    else:
        # bill / halberd / pollaxe / partisan: spike + blade (+ back hook / hammer)
        k.cyl(top - d * 0.02, top + d * 0.2, 0.018, 0.0, 4, metal, bone)
        if st == "partisan":
            k.leaf(top - d * 0.02, d, 0.26, 0.06, 0.012, metal, bone, mid=0.3)
            for sg in (-1, 1):
                k.leaf(top + d * 0.02, (d + side * sg * 1.1).normalized(), 0.08, 0.02, 0.008, metal, bone)
            return
        if st == "bill":
            pts = [(0, -0.08), (0.04, -0.09), (0.09, -0.04), (0.11, 0.06), (0.06, 0.12), (0.02, 0.07), (0, 0.04)]
            k.prism(pts, fwd, d, side, top - d * 0.05, 0.012, metal, bone)
            k.leaf(top + d * 0.0 - fwd * 0.01, (-fwd + d * 0.3).normalized(), 0.07, 0.016, 0.008, metal, bone)
        elif st == "halberd":
            pts = [(0, -0.07), (0.1, -0.1), (0.13, 0.0), (0.12, 0.08), (0, 0.04)]
            k.prism(pts, fwd, d, side, top - d * 0.05, 0.012, metal, bone)
            k.leaf(top, -fwd, 0.08, 0.018, 0.008, metal, bone)
        else:  # pollaxe: axe blade, hammer back, top spike
            k.prism([(0, -0.05), (0.08, -0.07), (0.09, 0.05), (0, 0.03)], fwd, d, side, top - d * 0.04, 0.012,
                    metal, bone)
            k.beam(top - d * 0.03, top - d * 0.03 - fwd * 0.06, 0.035, 0.035, shade(metal), bone, up=d)
        k.cyl(top - d * 0.12, top - d * 0.02, 0.02, 0.02, 6, shade(metal), bone)   # langets


@kit.gear("b32_pole", hands="LR")
def g_pole(k, J, u):
    """Two-handed polearm along the line right hand -> left hand (or pole_dir):
    pole_len (1.35), pole_below (fraction behind the right hand, 0.25), pole_head."""
    wr, wl = J["wrist_R"], J["wrist_L"]
    d = Vector(u.get("pole_dir", tuple(wl - wr))).normalized()
    L = u.get("pole_len", 1.35)
    a, b = wr - d * L * u.get("pole_below", 0.25), wr + d * L * (1 - u.get("pole_below", 0.25))
    u["ge_dir"] = tuple(d)
    side = d.cross(Vector((0, -1, 0)))
    side = side.normalized() if side.length > 1e-3 else X
    k.cyl(a, b, 0.015, 0.014, 6, u.get("shaft", "wood"), "hand.R")
    if u.get("pole_head") == "staff":
        k.cyl(a - d * 0.02, a + d * 0.04, 0.02, 0.02, 6, "iron_dark", "hand.R")
    _pole_head(k, u, b, d, side, "hand.R")


@kit.gear("b32_linstock", hands="R")
def g_linstock(k, J, u):
    """Gunner's linstock: a staff with a smouldering match in its forked head."""
    w = J["wrist_R"]
    d = Vector(u.get("pole_dir", (0, -0.15, 1))).normalized()
    u["ge_dir"] = tuple(d)
    a, b = w - d * 0.35, w + d * 0.65
    k.cyl(a, b, 0.013, 0.012, 6, "wood", "hand.R")
    side = d.cross(Vector((0, -1, 0))).normalized()
    _pole_head(k, {"pole_head": "linstock"}, b, d, side, "hand.R")


@kit.gear("b32_star_mace", hands="R")
def g_star_mace(k, J, u):
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("club_dir", tuple(fd + Vector((0, -0.2, 1.2))))).normalized()
    L = u.get("mace_len", 0.4)
    k.cyl(w - d * 0.07, w + d * L, 0.013, 0.013, 6, u.get("shaft", "wood_dark"), "hand.R")
    kit.grip_wrap(k, w, d, u.get("grip", "red"), "hand.R", r=0.016)
    h = w + d * L
    c = u.get("mace_head", "bronze")
    R = kit.frame(d)
    k.cyl(h - d * 0.02, h + d * 0.02, 0.04, 0.04, 8, shade(c), "hand.R")
    for i in range(6):
        a = 2 * math.pi * i / 6
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        k.cyl(h + o * 0.03, h + o * 0.09, 0.022, 0.0, 4, c, "hand.R")


@kit.gear("b32_cross_staff", hands="R")
def g_cross_staff(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y - 0.02, 0.0)), Vector((w.x, w.y - 0.04, 1.25))
    k.cyl(a, b, 0.015, 0.014, 6, u.get("staff_color", "wood"), "hand.R")
    g = u.get("staff_metal", "gold")
    k.ico(b, 0.03, g, "hand.R")
    k.box(b + Vector((0, 0, 0.12)), (0.025, 0.025, 0.22), g, "hand.R")
    k.box(b + Vector((0, 0, 0.16)), (0.15, 0.025, 0.025), g, "hand.R")
    for p in ((0, 0, 0.23), (0.075, 0, 0.16), (-0.075, 0, 0.16)):
        k.stud(b + Vector(p), 0.017, g, "hand.R")
    k.stud(b + Vector((0, -0.016, 0.16)), 0.016, u.get("jewel", "red"), "hand.R", n=(0, -1, 0))
    if u.get("staff_cloth"):
        k.box(b + Vector((0, 0.0, -0.08)), (0.12, 0.012, 0.16), u["staff_cloth"], "hand.R", taper=(0.8, 1))


@kit.gear("b32_trumpet", hands="R")
def g_trumpet(k, J, u):
    """Long straight herald's trumpet from the lips past the right hand, with a hanging banner."""
    m = Vector((-0.005, -0.112, 0.775))
    w = J["wrist_R"]
    d = (w - m).normalized()
    e = m + d * 0.55
    c = u.get("trumpet", "gold")
    k.cyl(m, e - d * 0.08, 0.009, 0.013, 6, c, "head")
    k.cyl(e - d * 0.08, e, 0.016, 0.05, 8, c, "head")
    k.cyl(e, e + d * 0.008, 0.052, 0.052, 8, shade(c), "head")
    for t in (0.18, 0.34):
        k.ico(m + d * 0.55 * t, 0.02, shade(c), "head")
    fl = u.get("flag", "red")
    c0 = m + d * 0.3 + Vector((0, 0, -0.1))
    M = basis_mat(d, Z.cross(d).normalized(), Z, c0)
    k.box(None, (0.2, 0.012, 0.15), fl, "head", mat=M)
    k.box(None, (0.2, 0.016, 0.02), u.get("flag2", "gold"), "head", mat=M @ T((0, 0, 0.075)))
    for i in range(4):
        k.box(None, (0.03, 0.012, 0.04), u.get("flag2", "gold"), "head", mat=M @ T((-0.075 + i * 0.05, 0, -0.09)))
    nn = Z.cross(d).normalized()
    for sg in (-1, 1):
        emblem_on(k, u.get("flag_emblem"), c0 + nn * sg * 0.008, d * -sg, Z, nn * sg, 0.5,
                  u.get("flag_emblem_color", "gold"), "head")


@kit.gear("b32_lyre", hands="LR")
def g_lyre(k, J, u):
    """Skald's lyre held against the chest by the left hand, plucked by the right."""
    wl = J["wrist_L"]
    c = u.get("lyre", "wood")
    base = wl + Vector((-0.03, -0.02, -0.02))
    U_, V_ = Vector((-1, 0, 0.0)), Vector((0, -0.2, 1)).normalized()
    N_ = U_.cross(V_).normalized()
    k.box(None, (0.13, 0.025, 0.24), c, "hand.L", mat=basis_mat(U_, N_, V_, base + V_ * 0.12))
    k.box(None, (0.07, 0.03, 0.12), "black", "hand.L", mat=basis_mat(U_, N_, V_, base + V_ * 0.17 + N_ * 0.004))
    for i in range(5):
        x = -0.03 + 0.015 * i
        k.cyl(base + U_ * x + V_ * 0.04 + N_ * 0.016, base + U_ * x + V_ * 0.22 + N_ * 0.016, 0.002, 0.002, 3,
              "linen", "hand.L")
    k.box(None, (0.15, 0.03, 0.025), shade(c), "hand.L", mat=basis_mat(U_, N_, V_, base + V_ * 0.245))


kit.POSES["b32_skald"] = {"lean": -2, "head": (-8, 0, 6),
                          "elbow_L": (0.2, -0.08, 0.53), "wrist_L": (0.1, -0.16, 0.56),
                          "elbow_R": (-0.2, -0.06, 0.52), "wrist_R": (-0.07, -0.17, 0.6),
                          "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}


def _banner_flag(k, u, w, top, bone):
    st = u.get("banner_style", "square")
    fl, fl2 = u.get("flag", "red"), u.get("flag2", "gold")
    em, ec = u.get("banner_emblem"), u.get("banner_emblem_color", "gold")
    o = -1 if u.get("banner_side", "out") == "out" else 1    # flag flies away from the body
    if st == "vexillum":
        k.box(top + Vector((0, 0, -0.06)), (0.32, 0.02, 0.025), "wood_dark", bone)
        c = top + Vector((0, 0.0, -0.26))
        k.box(c, (0.28, 0.014, 0.36), fl, bone)
        k.box(c + Vector((0, 0, -0.19)), (0.28, 0.016, 0.03), fl2, bone)
        for i in range(5):
            k.box(c + Vector((-0.12 + i * 0.06, 0, -0.22)), (0.02, 0.014, 0.05), fl2, bone, taper=(0.3, 1),
                  rot=(180, 0, 0))
        flag_emblem(k, em, c + Vector((0, 0, 0.02)), 0.9, ec, bone)
        return
    W, H = (0.4, 0.3) if st == "square" else (0.42, 0.26)
    x0 = top + Vector((0, 0, -0.04))
    c = x0 + Vector((o * W / 2, 0, -H / 2))
    if st == "tails":  # Norman gonfanon: three tails streaming out
        k.box(x0 + Vector((o * W * 0.3, 0, -H / 2)), (W * 0.6, 0.014, H), fl, bone)
        for i in range(3):
            z = -H / 6 - i * H / 3
            p = x0 + Vector((o * (W * 0.6 + 0.1), 0, z))
            k.box(None, (H / 3 * 0.8, 0.014, 0.2), fl if i % 2 == 0 else fl2, bone, taper=(0.25, 1),
                  mat=T(p) @ euler((0, -90 * o, 0)))
        c = x0 + Vector((o * W * 0.3, 0, -H / 2))
        flag_emblem(k, em, c, 0.75, ec, bone)
    else:
        k.box(c, (W, 0.014, H), fl, bone)
        k.box(c + Vector((0, 0, H / 2)), (W, 0.018, 0.022), fl2, bone)
        k.box(c + Vector((o * W / 2, 0, 0)), (0.022, 0.018, H), fl2, bone)
        flag_emblem(k, em, c, 0.95, ec, bone, color2=u.get("banner_emblem_color2"))


@kit.gear("b32_banner", hands="R")
def g_banner_b32(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y, 0.0)), Vector((w.x, w.y, u.get("pole_h", 1.55)))
    k.cyl(a, b, 0.014, 0.014, 6, "wood_dark", "hand.R")
    tip = u.get("banner_tip", "cross")
    g = u.get("spear_tip", "gold")
    if tip == "cross":
        k.box(b + Vector((0, 0, 0.07)), (0.02, 0.02, 0.14), g, "hand.R")
        k.box(b + Vector((0, 0, 0.09)), (0.08, 0.02, 0.02), g, "hand.R")
    else:
        k.leaf(b, Z, 0.1, 0.03, 0.01, g, "hand.R")
    k.ico(b, 0.025, g, "hand.R")
    _banner_flag(k, u, w, b, "hand.R")


def _tug_head(k, p, u, bone):
    g = u.get("tug_metal", "iron")
    k.cyl(p, p + Z * 0.2, 0.014, 0.0, 4, g, bone)
    k.beam(p + Z * 0.05 + X * -0.08, p + Z * 0.05 + X * 0.08, 0.02, 0.02, g, bone)
    for sx in (-1, 1):
        k.cyl(p + Z * 0.05 + X * sx * 0.08, p + Z * 0.15 + X * sx * 0.08, 0.012, 0.0, 4, g, bone)
    k.cyl(p - Z * 0.02, p + Z * 0.02, 0.06, 0.06, 8, g, bone)
    hair = u.get("tug_hair", "b32_white")
    for i in range(8):
        a = 2 * math.pi * i / 8
        o = Vector((math.cos(a), math.sin(a), 0))
        k.cyl(p - Z * 0.02 + o * 0.05, p - Z * 0.32 + o * 0.085, 0.03, 0.012, 4, hair if i % 2 else shade(hair), bone)


@kit.gear("b32_tug", hands="R")
def g_tug(k, J, u):
    w = J["wrist_R"]
    a, b = Vector((w.x, w.y, 0.0)), Vector((w.x, w.y, 1.5))
    k.cyl(a, b, 0.014, 0.014, 6, "wood_dark", "hand.R")
    _tug_head(k, b, u, "hand.R")
    if u.get("flag"):
        c = b + Vector((-0.16, 0, -0.45))
        k.prism([(0, 0.12), (-0.3, 0.06), (-0.3, -0.02), (0, -0.12)], X * -1, Z, Y, b + Vector((0, 0, -0.45)), 0.014,
                u["flag"], "hand.R")


@kit.gear("b32_trap", hands="R")
def g_trap(k, J, u):
    """A gin trap (sprung jaws on a chain) carried and thrown at the enemy's feet."""
    w = J["wrist_R"]
    d = Vector(u.get("jav_dir", (0, -0.6, 0.35))).normalized()
    kit.add_proj(u, w, d)
    c = w + d * 0.06
    k.cyl(c - Z * 0.01, c + Z * 0.01, 0.07, 0.07, 8, "iron_dark", "proj")
    for sx in (-1, 1):  # the toothed jaws
        k.beam(c + X * sx * 0.07, c + X * sx * 0.03 + Z * 0.07, 0.02, 0.012, "iron", "proj")
        for i in range(3):
            k.cyl(c + X * sx * (0.045 + 0.008 * i) + Z * (0.02 + 0.02 * i), c + X * sx * 0.03 + Z * (0.03 + 0.02 * i),
                  0.008, 0.0, 3, "iron", "proj")
    k.cyl(c - Y * 0.07, c - Y * 0.12, 0.012, 0.012, 4, "iron_dark", "proj")
    k.cyl((0.14, -0.01, 0.62), (-0.12, -0.02, 0.4), 0.03, 0.03, 6, u.get("rope", "linen_dark"), "spine")  # rope coil
    k.cyl((0.12, 0.05, 0.4), (0.13, 0.05, 0.52), 0.055, 0.055, 8, u.get("rope", "linen_dark"), "hips")


# ======================================================================================
# emblems  fn(k, F, U, V, N, u, color, bone)
# ======================================================================================
def _s(u):
    return kit._es(u)


@kit.emblem("b32_cross")
def e_cross(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    k.strip(F, U, V, N, (-0.085 * s, 0.03 * s), (0.085 * s, 0.03 * s), 0.035 * s, 0.006, ec, bone, lift=0.003)
    k.strip(F, U, V, N, (0, -0.12 * s), (0, 0.12 * s), 0.035 * s, 0.006, ec, bone, lift=0.003)


@kit.emblem("b32_pattee")
def e_pattee(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    for i in range(4):
        a = math.radians(90 * i)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for (r, t) in ((0.0, 0.0), (0.11, 0.055), (0.11, -0.055)):
            pts.append(((r * ca - t * sa) * s, (r * sa + t * ca) * s))
        pts = [pts[0], pts[2], pts[1]]
        k.prism(pts, U, V, N, F + N * 0.004, 0.006, ec, bone)
    k.cyl(F, F + N * 0.006, 0.022 * s, 0.022 * s, 6, ec, bone)


def _lion(k, F, U, V, N, cx, cy, s, ec, bone):
    st = lambda a, b, w_: k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), w_ * s, 0.006, ec, bone,
                                 lift=0.003)
    st((cx - 0.04, cy), (cx + 0.03, cy), 0.026)
    st((cx + 0.035, cy + 0.008), (cx + 0.055, cy + 0.016), 0.03)
    st((cx - 0.032, cy), (cx - 0.036, cy - 0.025), 0.011)
    st((cx + 0.022, cy), (cx + 0.026, cy - 0.025), 0.011)
    st((cx - 0.04, cy + 0.005), (cx - 0.058, cy + 0.028), 0.008)


@kit.emblem("b32_lions")  # three (or u["lions"]) lions passant guardant
def e_lions(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    n = u.get("lions", 3)
    for i in range(n):
        _lion(k, F, U, V, N, -0.008, (0.07 - i * 0.07) if n == 3 else (0.035 - i * 0.07), s, ec, bone)


@kit.emblem("b32_eagle")
def e_eagle(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    st = lambda a, b, w_: k.strip(F, U, V, N, (a[0] * s, a[1] * s), (b[0] * s, b[1] * s), w_ * s, 0.006, ec, bone,
                                 lift=0.003)
    st((0, -0.06), (0, 0.045), 0.04)
    st((0, 0.055), (0.014, 0.08), 0.03)
    st((0.02, 0.078), (0.036, 0.07), 0.012)
    for sx in (-1, 1):
        for a, b in (((0.02, 0.03), (0.11, 0.075)), ((0.02, 0.015), (0.115, 0.025)), ((0.02, 0.0), (0.1, -0.03))):
            st((a[0] * sx, a[1]), (b[0] * sx, b[1]), 0.026)
        st((0.015 * sx, -0.055), (0.04 * sx, -0.09), 0.012)
    st((0, -0.06), (0, -0.1), 0.05)


@kit.emblem("b32_raven")
def e_raven(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    body = [(-0.1, -0.05), (-0.02, -0.04), (0.05, -0.02), (0.08, 0.02), (0.12, 0.02), (0.08, 0.05),
            (0.04, 0.04), (-0.02, 0.0), (-0.07, -0.02)]
    wing = [(-0.03, -0.01), (0.03, 0.0), (0.0, 0.1), (-0.06, 0.12), (-0.04, 0.05)]
    for pts in (body, wing):
        k.prism([(x * s, y * s) for x, y in pts], U, V, N, F + N * 0.004, 0.006, ec, bone)
    for x in (-0.02, 0.02):
        k.strip(F, U, V, N, (x * s, -0.035 * s), (x * s, -0.07 * s), 0.008 * s, 0.006, ec, bone, lift=0.003)


@kit.emblem("b32_chalice")
def e_chalice(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    cup = [(-0.07, 0.09), (0.07, 0.09), (0.06, 0.04), (0.03, 0.01), (-0.03, 0.01), (-0.06, 0.04)]
    k.prism([(x * s, y * s) for x, y in cup], U, V, N, F + N * 0.004, 0.006, ec, bone)
    k.strip(F, U, V, N, (0, 0.01 * s), (0, -0.07 * s), 0.018 * s, 0.006, ec, bone, lift=0.003)
    k.strip(F, U, V, N, (-0.045 * s, -0.08 * s), (0.045 * s, -0.08 * s), 0.02 * s, 0.006, ec, bone, lift=0.003)
    k.cyl(F + N * 0.003, F + N * 0.008, 0.012 * s, 0.012 * s, 6, ec, bone)


@kit.emblem("b32_rose")  # Tudor rose: red outer petals, white inner, gold seed
def e_rose(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    inner = u.get("emblem_color2", "b32_white")
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        p = F + (U * math.cos(a) + V * math.sin(a)) * 0.052 * s
        k.cyl(p, p + N * 0.006, 0.04 * s, 0.04 * s, 7, ec, bone)
    for i in range(5):
        a = 2 * math.pi * (i + 0.5) / 5 + math.pi / 2
        p = F + (U * math.cos(a) + V * math.sin(a)) * 0.026 * s
        k.cyl(p + N * 0.004, p + N * 0.01, 0.024 * s, 0.024 * s, 6, inner, bone)
    k.cyl(F + N * 0.008, F + N * 0.013, 0.016 * s, 0.016 * s, 6, "gold", bone)


@kit.emblem("b32_quarters")  # quartered royal arms (England and France modern)
def e_quarters(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    q = 0.075 * s
    blue, red = u.get("emblem_color2", "blue"), ec
    for i, (x, y) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        c = F + (U * x + V * y) * q * 0.55
        col = blue if i in (0, 3) else red
        k.box(None, (q * 1.08, q * 1.08, 0.006), col, bone, mat=basis_mat(U, V, N, c + N * 0.003))
        if col == blue:
            for dx, dy in ((-0.3, 0.25), (0.3, 0.25), (0, -0.25)):
                k.stud(c + (U * dx + V * dy) * q + N * 0.007, 0.012 * s, "gold", bone, n=N)
        else:
            for dy in (0.3, 0.0, -0.3):
                k.box(None, (q * 0.6, q * 0.12, 0.006), "gold", bone, mat=basis_mat(U, V, N, c + V * dy * q + N * 0.007))


@kit.emblem("b32_bayeux")  # cross with roundels (Bayeux Tapestry shields)
def e_bayeux(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    e_cross(k, F, U, V, N, u, ec, bone)
    for x, y in ((-0.06, 0.09), (0.06, 0.09), (-0.06, -0.05), (0.06, -0.05)):
        k.cyl(F + (U * x + V * y) * s, F + (U * x + V * y) * s + N * 0.008, 0.017 * s, 0.017 * s, 6,
              u.get("emblem_color2", ec), bone)


@kit.emblem("b32_pinwheel")  # Viking painted round shield: alternating sectors
def e_pinwheel(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    R = 0.17 * s
    for i in range(0, 8, 2):
        a0, a1 = 2 * math.pi * i / 8 + 0.3, 2 * math.pi * (i + 1) / 8 + 0.3
        pts = [(0, 0)] + [(R * math.cos(a0 + (a1 - a0) * t / 3), R * math.sin(a0 + (a1 - a0) * t / 3)) for t in range(4)]
        k.prism(pts, U, V, N, F + N * 0.003, 0.006, ec, bone)


@kit.emblem("b32_tocapu")
def e_tocapu(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    q = 0.05 * s
    c2 = u.get("emblem_color2", "b32_black")
    for i in range(3):
        for j in range(3):
            k.box(None, (q * 0.95, q * 0.95, 0.006), ec if (i + j) % 2 else c2, bone,
                  mat=basis_mat(U, V, N, F + (U * (i - 1) + V * (j - 1)) * q + N * 0.003))


@kit.emblem("b32_bend")
def e_bend(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    k.strip(F, U, V, N, (-0.1 * s, 0.11 * s), (0.1 * s, -0.11 * s), 0.05 * s, 0.006, ec, bone, lift=0.003)


@kit.emblem("b32_chief")  # upper half in the emblem colour (the Templar beauseant)
def e_chief(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    k.box(None, (0.3 * s, 0.13 * s, 0.006), ec, bone, mat=basis_mat(U, V, N, F + V * 0.075 * s + N * 0.003))


@kit.emblem("b32_chevrons")
def e_chevrons(k, F, U, V, N, u, ec, bone):
    s = _s(u)
    for dy in (0.04, -0.04):
        for sx in (-1, 1):
            k.strip(F, U, V, N, (0, (dy + 0.04) * s), (sx * 0.09 * s, (dy - 0.03) * s), 0.028 * s, 0.006, ec, bone,
                    lift=0.003)


# ======================================================================================
# poses
# ======================================================================================
kit.POSES["b32_pole"] = {  # two-handed carry, the head up over the left shoulder
    "lean": 3, "twist": -6, "head": (0, 0, 4),
    "elbow_R": (-0.21, -0.04, 0.53), "wrist_R": (-0.13, -0.15, 0.47),
    "elbow_L": (0.1, -0.12, 0.56), "wrist_L": (-0.02, -0.19, 0.66),
    "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}
kit.POSES["b32_pole_level"] = {  # polearm levelled forward at hip height (bill / pike guard)
    "lean": 5, "twist": -10, "head": (0, 0, 8),
    "elbow_R": (-0.2, 0.06, 0.5), "wrist_R": (-0.12, -0.05, 0.44),
    "elbow_L": (0.13, -0.12, 0.53), "wrist_L": (0.03, -0.24, 0.53),
    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055),
    "knee_R": (-0.1, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055)}
kit.POSES["b32_staff_hold"] = {  # quarterstaff held across the body, both hands wide
    "lean": 4, "twist": -8, "head": (0, 0, 6),
    "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.16, -0.14, 0.42),
    "elbow_L": (0.17, -0.1, 0.55), "wrist_L": (0.05, -0.2, 0.66),
    "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055),
    "knee_R": (-0.1, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055)}
kit.POSES["b32_xbow"] = {  # crossbow shouldered, prod up beside the head
    "lean": 0, "twist": -4, "head": (0, 0, 4), "xbow_dir": (0.02, 0.15, 1),
    "elbow_R": (-0.22, -0.03, 0.51), "wrist_R": (-0.17, -0.13, 0.6),
    "knee_L": (0.10, -0.05, 0.22), "ankle_L": (0.11, -0.07, 0.055)}
kit.POSES["b32_trumpet"] = {"lean": -6, "head": (-14, 0, 0),
                            "elbow_R": (-0.2, -0.1, 0.6), "wrist_R": (-0.08, -0.22, 0.74),
                            "elbow_L": (0.2, -0.02, 0.5), "wrist_L": (0.21, -0.06, 0.38)}
kit.POSES["b32_heal"] = {"lean": -2, "head": (-6, 0, 0),  # chaplain: cross staff upright, blessing hand
                         "elbow_R": (-0.22, -0.06, 0.54), "wrist_R": (-0.19, -0.12, 0.62),
                         "elbow_L": (0.21, -0.12, 0.6), "wrist_L": (0.16, -0.25, 0.7)}


# ======================================================================================
# attacks
# ======================================================================================
def _left_on_shaft(c, P, wrist, aim, gap):
    sh_r = Vector(c["arms"]["R"][0])
    wl0 = Vector(c["arms"]["L"][2])
    wr = sh_r + Vector((-wrist[0], wrist[1], wrist[2]))
    P.arm("L", dw=tuple(wr + Vector(aim).normalized() * gap - wl0), pole=(1, 0.2, -0.6))


@kit.attack("b32_aim")
def a_aim(c):
    """Crossbow / hand-gun: brought down off the shoulder to the cheek, the left hand under
    the tiller, held on target, loosed with a kick back, then lowered."""
    keys = []
    for wrist, aim in (((0.02, -0.12, 0.01), (0.0, -1, 0.04)), ((0.03, -0.08, 0.04), (0.0, -1, 0.2)),
                       ((0.03, -0.1, 0.0), (0.0, -1, 0.1))):
        P = Pose(c)
        P.arm("R", wrist=wrist, aim=aim, pole=(1, 0.3, -0.4))
        _left_on_shaft(c, P, wrist, (0, -1, aim[2] - 0.1), 0.2)
        keys.append(P)
    P0, P1, P2 = keys
    P0.R("spine", x=4, z=-8); P0.R("head", x=6, z=8)
    P1.R("spine", x=-5, z=-6); P1.R("head", x=2, z=6)
    P2.R("spine", x=-2, z=-6); P2.R("head", x=4, z=6)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, -0.01, -0.012)); P0.R("thigh.L", x=-10); P0.R("shin.L", x=12)
        P1.R("hips", tr=(0, 0.025, -0.008)); P1.R("thigh.R", x=8); P1.R("shin.R", x=10)
        P2.R("hips", tr=(0, 0.012, -0.01))
    keys = std_keys(c, P0, P1, P2, hold=0.08)
    return kit._proj_keys(c, keys, ANTIC + 0.08 + 0.01, 3.0, dur=0.16, arc=0.03)


def _gap(c):
    """Distance between the hands on the shaft, from the rest pose."""
    return max(0.12, (Vector(c["arms"]["L"][2]) - Vector(c["arms"]["R"][2])).length)


@kit.attack("b32_pole_chop")
def a_pole_chop(c):
    """Two-handed polearm (dane axe, flail, bill, pollaxe, staff): heaved up over the head,
    then brought down with the whole body, the left hand riding the shaft."""
    keys = []
    for wrist, aim in (((-0.02, 0.03, 0.22), (0.05, 0.55, 0.83)), ((-0.07, -0.24, -0.08), (0.05, -0.8, -0.6)),
                       ((-0.07, -0.2, -0.16), (0.05, -0.55, -0.83))):
        P = Pose(c)
        P.arm("R", wrist=wrist, aim=aim, pole=(1, 0.4, -0.1))
        _left_on_shaft(c, P, wrist, aim, _gap(c))
        keys.append(P)
    return body_keys(c, *keys, twist=0.5)


@kit.attack("b32_pole_thrust")
def a_pole_thrust(c):
    """Two-handed thrust (bill, halberd, partisan, spear in both hands): drawn back at the
    hip, then driven forward with a lunge."""
    keys = []
    for wrist, aim in (((0.05, 0.1, -0.12), (0.03, -1, 0.18)), ((-0.02, -0.2, -0.08), (0.02, -1, 0.02)),
                       ((-0.02, -0.18, -0.1), (0.02, -1, -0.04))):
        P = Pose(c)
        P.arm("R", wrist=wrist, aim=aim, pole=(1, 0.5, 0))
        _left_on_shaft(c, P, wrist, aim, _gap(c))
        keys.append(P)
    return body_keys(c, *keys, reach=0.9, twist=0.6)


kit.ATTACK_FROM_GEAR[:0] = [("b32_crossbow", "b32_aim"), ("b32_handgonne", "b32_aim"), ("b32_pole", "b32_pole_chop"),
                            ("b32_lance", "couch"), ("b32_throw_axe", "throw"), ("b32_trap", "throw"),
                            ("b32_trumpet", "horn"), ("b32_lyre", "aulos"), ("b32_tug", "wave"),
                            ("b32_cross_staff", "cast"), ("b32_star_mace", "swing")]

# ======================================================================================
# machines
# ======================================================================================
def _wheel(k, c, r, nm, parent, spokes=8, color="wood", rim="iron_dark", sx=1):
    ax = X
    k.bone(nm, c, c + ax * sx * 0.08, parent)
    k.cyl(c - ax * 0.035, c + ax * 0.035, 0.04, 0.04, 8, shade(color), nm)
    k.ring(c, ax, r * 0.92, 14, (2 * math.pi * r * 0.92 / 14 * 1.12, r * 0.13, 0.045), color, nm)
    k.ring(c, ax, r, 14, (2 * math.pi * r / 14 * 1.12, r * 0.06, 0.05), rim, nm)
    R = kit.frame(ax)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        o = (R @ Vector((math.cos(a), math.sin(a), 0, 0))).to_3d()
        k.cyl(c + o * 0.03, c + o * r * 0.86, 0.013, 0.011, 4, color, nm)


def _crew(k, u, spec, M, i, parent):
    cu = {k2: v for k2, v in u.items() if k2 not in ("crew", "scale", "boss", "build", "type", "role", "name")}
    cu.update(spec)
    return kit.humanoid(cu, k, M0=M, prefix=f"c{i + 1}_", parent=parent)


def war_wagon(u):
    """Hussite war wagon: plank-walled wagon with a chalice on its flanks, a small gun at
    the front port and a crew member over the wall. Animated with anim_vehicles.tank
    (wheels, hull bob, gun recoil + flash); the crew stands aboard."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("hull", (0, 0.0, 0.3), (0, -0.2, 0.3), "root")
    wood, wd = u.get("wagon", "wood"), u.get("wagon_dark", "wood_dark")
    paint = u.get("wagon_paint", "b32_black")
    k.box((0, 0.0, 0.3), (0.52, 1.0, 0.05), wd, "hull")
    for sx in (-1, 1):
        x = sx * 0.265
        for i in range(4):  # horizontal planks with gaps
            k.box((x, 0.0, 0.36 + i * 0.085), (0.03, 1.0, 0.07), wood if i % 2 == 0 else shade(wood), "hull")
        for y in (-0.45, -0.15, 0.15, 0.45):
            k.box((x + sx * 0.02, y, 0.5), (0.02, 0.05, 0.36), wd, "hull")
        k.box((x + sx * 0.012, 0.0, 0.535), (0.012, 0.28, 0.24), paint, "hull")
        emblem_on(k, u.get("wagon_emblem", "b32_chalice"), Vector((x + sx * 0.02, 0.0, 0.535)), Y * -sx, Z, X * sx,
                  0.95, u.get("wagon_emblem_color", "red"), "hull")
        for y in (-0.3, 0.3):  # loopholes
            k.box((x + sx * 0.018, y, 0.6), (0.01, 0.06, 0.03), "black", "hull")
        k.cyl((x + sx * 0.03, -0.5, 0.3), (x + sx * 0.03, 0.5, 0.3), 0.02, 0.02, 4, "iron_dark", "hull")
    # front wall with the gun port, low back board
    for i in range(4):
        k.box((0, -0.49, 0.36 + i * 0.085), (0.53, 0.03, 0.07), wood if i % 2 else shade(wood), "hull")
    k.box((0, -0.5, 0.56), (0.12, 0.02, 0.09), "black", "hull")
    k.box((0, 0.49, 0.4), (0.53, 0.03, 0.15), wood, "hull")
    k.cyl((0, -0.5, 0.27), (0, -0.95, 0.12), 0.02, 0.02, 5, wd, "hull")         # the shaft
    k.box((0, -0.95, 0.12), (0.4, 0.03, 0.03), wd, "hull")
    wheels = []
    for sx, s_ in ((1, "L"), (-1, "R")):
        for j, y in enumerate((-0.32, 0.32)):
            nm = f"wheel.{s_}{j}"
            _wheel(k, Vector((sx * 0.315, y, 0.19)), 0.19, nm, "hull", spokes=8, color=wd, sx=sx)
            wheels.append(nm)
    k.bone("gun", (0, -0.4, 0.56), (0, -0.55, 0.56), "hull")
    k.box((0, -0.35, 0.5), (0.1, 0.18, 0.06), wd, "gun")
    k.cyl((0, -0.32, 0.56), (0, -0.72, 0.565), 0.04, 0.034, 8, "iron_dark", "gun")
    for t in (-0.4, -0.55, -0.7):
        k.cyl((0, t - 0.012, 0.562), (0, t + 0.012, 0.562), 0.045, 0.045, 8, "iron", "gun")
    glow_flash(k, (0, -0.74, 0.566), (0, -1, 0.02), "flash", "gun", size=0.08)
    crew = u.get("crew", [{"pose": "b32_pole", "gear": ["b32_pole"], "pole_head": "flail"}])
    spots = [(0.06, 0.12), (-0.1, 0.25)]
    for i, c in enumerate(crew):
        x, y = c.get("at", spots[i])
        _crew(k, u, {**c, "_aboard": True}, T((x, y, 0.33)), i, "hull")
    av.tank(k, "hull", None, "gun", wheels, radius=0.19, recoil=0.06, flash="flash")
    return k


def cannon(u):
    """Tudor bronze culverin on a two-wheeled field carriage with its gunner (linstock).
    Animated with anim_vehicles.wheeled_gun; the gunner walks beside it and touches off
    the charge on the strike."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    k.bone("carriage", (0, 0.0, 0.24), (0, -0.2, 0.24), "root")
    wood, metal = u.get("carriage_color", "wood"), u.get("barrel_color", "bronze")
    for sx in (-1, 1):  # the cheeks running back into the trail
        k.beam((sx * 0.085, -0.12, 0.33), (sx * 0.05, 0.62, 0.04), 0.05, 0.11, wood, "carriage", up=(0, -1, 0))
        k.stud((sx * 0.115, -0.05, 0.3), 0.016, "iron_dark", "carriage")
    k.box((0, 0.58, 0.05), (0.14, 0.12, 0.05), shade(wood), "carriage")
    k.cyl((-0.27, 0.0, 0.24), (0.27, 0.0, 0.24), 0.025, 0.025, 6, "iron_dark", "carriage")   # axle
    if u.get("carriage_paint"):
        for sx in (-1, 1):
            k.beam((sx * 0.112, -0.05, 0.28), (sx * 0.09, 0.4, 0.13), 0.006, 0.05, u["carriage_paint"], "carriage",
                   up=(0, -1, 0))
    k.cyl((0.0, 0.42, 0.18), (0.0, 0.42, 0.3), 0.07, 0.07, 8, "wood_dark", "carriage")       # powder keg
    k.cyl((0.0, 0.42, 0.22), (0.0, 0.42, 0.235), 0.073, 0.073, 8, "iron_dark", "carriage")
    k.bone("barrel", (0, -0.02, 0.36), (0, -0.2, 0.36), "carriage")
    k.cyl((0, 0.22, 0.355), (0, -0.05, 0.36), 0.07, 0.066, 10, metal, "barrel")
    k.cyl((0, -0.05, 0.36), (0, -0.62, 0.375), 0.058, 0.045, 10, metal, "barrel")
    k.cyl((0, -0.62, 0.375), (0, -0.68, 0.377), 0.056, 0.056, 10, metal, "barrel")           # muzzle swell
    k.cyl((0, -0.681, 0.377), (0, -0.684, 0.377), 0.03, 0.03, 8, "black", "barrel")
    for t, r in ((0.2, 0.076), (-0.05, 0.072), (-0.3, 0.062), (-0.55, 0.054)):
        k.cyl((0, t - 0.012, 0.36), (0, t + 0.012, 0.36), r, r, 10, shade(metal), "barrel")
    k.ico((0, 0.26, 0.355), 0.04, metal, "barrel")                                             # cascabel
    k.cyl((-0.12, -0.02, 0.36), (0.12, -0.02, 0.36), 0.025, 0.025, 6, shade(metal), "barrel")  # trunnions
    for sx in (-1, 1):
        k.box((sx * 0.06, -0.2, 0.41), (0.03, 0.05, 0.03), shade(metal), "barrel")            # dolphins
    emblem_on(k, u.get("barrel_emblem", "b32_rose"), Vector((0, 0.08, 0.428)), X, -Y, Z, 0.5,
              u.get("barrel_emblem_color", "red"), "barrel")
    glow_flash(k, (0, -0.7, 0.378), (0, -1, 0.02), "flash", "barrel", size=0.09)
    for sx, nm in ((1, "wheel.L"), (-1, "wheel.R")):
        _wheel(k, Vector((sx * 0.26, 0.0, 0.24)), 0.24, nm, "carriage", spokes=10, color=u.get("wheel", "wood_dark"),
               sx=sx)
    crew = u.get("crew", [{"pose": "spear_ready", "gear": ["b32_linstock"], "attack": "thrust_low"}])
    for i, c in enumerate(crew):
        x, y = c.get("at", (0.42, 0.28))
        _crew(k, u, c, T((x, y, 0)) @ euler((0, 0, c.get("face", -30))), i, "root")
    av.wheeled_gun(k, "carriage", "barrel", ["wheel.L", "wheel.R"], 0.24, recoil=0.1, flash="flash")
    return k


kit.BUILDERS.update({"b32_war_wagon": war_wagon, "b32_cannon": cannon})
