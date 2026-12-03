"""Levels 67-84 (Age VI American Civil War, Age VII the World Wars, Age VIII the early Cold War):
uniforms, headgear, firearms, field kit, crew-served guns, tanks, armoured cars, trucks and
aircraft in the kit's chunky low-poly style. Every machine is animated by parts/anim_vehicles
(av.tank / av.wheeled_gun / av.hover); humanoids keep the kit's biped Walk, with new attacks
built on kit.Pose / std_keys / body_keys in the house beat structure.

Helmets (u["helmet"]): b67_kepi, b67_slouch, b67_tophat, b67_homburg, b67_adrian, b67_pickel,
b67_stahl, b67_brodie, b67_m1, b67_ssh40, b67_peaked, b67_side, b67_beret, b67_softcap,
b67_patrol, b67_flying, b67_ushanka, b67_straw.  Common options: helmet_color, helmet_trim,
badge ("star" | "disc" | "eagle" | "cross" | colour name), badge_color, net (colour),
red_cross (True: white disc + red cross on the helmet), hair_under.

Long arms (two-handed): gear "b67_rifle" (both hands on it) or "b67_rifle1" (carried in the
right hand only, the left arm swings): gun_style musket | bolt | garand | carbine | scope |
ppsh | thompson | mp40 | pps | bren | dp | mg42 | bar | lewis | m1919 | ptrd | boys | maxim;
gun_dir / gun_shift / bayonet / gun_wood / gun_metal / muzzle_flash / burst.
One-handed: b67_pistol (pistol_style revolver | luger | flare), b67_cane, b67_machete,
b67_wrench, b67_megaphone, b67_rod (plotting rod), b67_handset, b67_grenade, b67_satchel.
Two-handed tools: b67_flamer, b67_detector, b67_bangalore, b67_flags, b67_key (telegraph),
b67_binoculars (left hand), b67_ammo_box (left hand), b67_shell (mortar bomb, both hands).
Worn: b67_webbing, b67_pack, b67_bedroll, b67_canteen, b67_gasmask, b67_bandolier,
b67_armband, b67_medbag, b67_grenades, b67_lifebelt, b67_radio_pack, b67_wire_reel,
b67_aframe, b67_moustache, b67_chin_beard, b67_cigar, b67_pipe, b67_glasses, b67_scarf,
b67_medals, b67_buttons, b67_shoulder_boards, b67_bow_tie, b67_coat_cape, b67_hero_star,
b67_headset, b67_flame_tanks, b67_cross_belt, b67_holster, b67_map_case.

Attacks: b67_fire (shoulder and fire), b67_burst (same, three-round burst), b67_hipfire
(braced burst from the hip), b67_bayonet (levelled charge and lunge), b67_pistol, b67_flare
(Very pistol fired skyward), b67_tap (telegraph key), b67_call (handset to the ear, then call
the strike), b67_semaphore, b67_aid (medic), b67_lanyard (gun crew), b67_drop (mortar loader),
b67_spot (binoculars up, then point), b67_sweep (mine detector), b67_flame (flamethrower).

Builders (u["type"]): b67_tracked (tanks, carriers, halftracks, SP guns, AVRE), b67_wheeled
(armoured cars, trucks, jeeps, rocket trucks, motorcycle combination), b67_gun (field guns,
AT / AA guns, howitzers, mortars, rocket launchers, heavy MGs on mounts, with a walking crew),
b67_plane (biplanes, triplanes, monoplane fighters, hovering), b67_crew (a team of 2-3 men).
"""
import math
from mathutils import Vector, Matrix, Quaternion
import kit
from kit import Pose, std_keys, body_keys, shade, env, ease_out, ANTIC, IMPACT, FOLLOW, T, euler, basis_mat
from parts import anim_vehicles as av

PALETTE_EXTRA = {
    # Union blue and the Civil War
    "b67_union_blue": "#24346a", "b67_union_dark": "#151e3d", "b67_sky_blue": "#7d9cc8",
    "b67_berdan": "#3e5a3c", "b67_brass": "#d6a640", "b67_cav_yellow": "#e0b22e", "b67_art_red": "#b3332a",
    "b67_frock_black": "#22232a", "b67_waistcoat": "#4b3a2c", "b67_shirt": "#e8e2d2",
    # Great War
    "b67_horizon": "#7f96b8", "b67_horizon_dark": "#56698a", "b67_feldgrau1": "#6f7360",
    "b67_feldgrau1_dark": "#4a4d40", "b67_pickel_black": "#25221f",
    # WWII Germany
    "b67_feldgrau": "#5d6352", "b67_feldgrau_dark": "#3d4136", "b67_panzer_grey": "#4c5258",
    "b67_panzer_grey_dark": "#30353a", "b67_dunkelgelb": "#b59c5e", "b67_dunkelgelb_dark": "#7f6c3f",
    "b67_winter_white": "#e4e4dc", "b67_winter_white_dark": "#b6b8b0", "b67_splinter": "#8a8a5c",
    # Britain
    "b67_khaki": "#8a7b4f", "b67_khaki_dark": "#5e5333", "b67_khaki_light": "#b9a878", "b67_webbing": "#a99c72",
    "b67_raf_blue": "#55688c", "b67_raf_blue_dark": "#36435c", "b67_brit_green": "#5b6537",
    "b67_brit_earth": "#8a6d45", "b67_sky_duck": "#b5c3a8", "b67_beret_black": "#1f1f24",
    "b67_commando_green": "#2f5b34", "b67_navy": "#1e2a45",
    # USA WWII / Korea
    "b67_od": "#5f5d3b", "b67_od_dark": "#3f3e27", "b67_od_light": "#8b8659", "b67_tan_jacket": "#a99b70",
    "b67_us_star": "#efeee6", "b67_navy_blue": "#1f3c7a",
    # Soviet / North Korea / China / Cuba
    "b67_sov_khaki": "#8b8455", "b67_sov_khaki_dark": "#5e5937", "b67_sov_green": "#4c5a33",
    "b67_sov_green_dark": "#323c22", "b67_star_red": "#cc2a22", "b67_quilt": "#7e7a52",
    "b67_kpa_tan": "#9a8a5c", "b67_kpa_tan_dark": "#6b5f3e", "b67_pla_grey": "#6c7783",
    "b67_pla_grey_dark": "#48515b", "b67_straw": "#d9bf73", "b67_straw_dark": "#a88d47",
    "b67_cuba_olive": "#55603a", "b67_cuba_olive_dark": "#394027", "b67_m26_red": "#b8241c",
    "b67_fur": "#6a5640", "b67_fur_light": "#9a8466",
    # aircraft and materials
    "b67_baron_red": "#c0211a", "b67_baron_red_dark": "#7c1410", "b67_canvas": "#cbbf96",
    "b67_lozenge": "#76707a", "b67_cockpit": "#1d2226", "b67_glass": "#9fc4d6", "b67_rubber": "#24231f",
    "b67_steel": "#7d8289", "b67_steel_dark": "#4b4f55", "b67_gunmetal": "#34373b",
    "b67_red_cross": "#d0241c", "b67_flesh_pale": "#d9a27a",
}
SHADE_EXTRA = {
    "b67_union_blue": "b67_union_dark", "b67_union_dark": "black", "b67_sky_blue": "b67_union_blue",
    "b67_berdan": "black", "b67_brass": "bronze_dark", "b67_cav_yellow": "bronze", "b67_art_red": "red_dark",
    "b67_frock_black": "black", "b67_waistcoat": "leather_dark", "b67_shirt": "linen",
    "b67_horizon": "b67_horizon_dark", "b67_horizon_dark": "b67_union_dark",
    "b67_feldgrau1": "b67_feldgrau1_dark", "b67_feldgrau1_dark": "black", "b67_pickel_black": "black",
    "b67_feldgrau": "b67_feldgrau_dark", "b67_feldgrau_dark": "black",
    "b67_panzer_grey": "b67_panzer_grey_dark", "b67_panzer_grey_dark": "black",
    "b67_dunkelgelb": "b67_dunkelgelb_dark", "b67_dunkelgelb_dark": "leather_dark",
    "b67_winter_white": "b67_winter_white_dark", "b67_winter_white_dark": "stone", "b67_splinter": "b67_feldgrau",
    "b67_khaki": "b67_khaki_dark", "b67_khaki_dark": "black", "b67_khaki_light": "b67_khaki",
    "b67_webbing": "b67_khaki", "b67_raf_blue": "b67_raf_blue_dark", "b67_raf_blue_dark": "black",
    "b67_brit_green": "b67_od_dark", "b67_brit_earth": "leather", "b67_sky_duck": "b67_khaki_light",
    "b67_beret_black": "black", "b67_commando_green": "b67_sov_green_dark", "b67_navy": "black",
    "b67_od": "b67_od_dark", "b67_od_dark": "black", "b67_od_light": "b67_od", "b67_tan_jacket": "b67_khaki",
    "b67_us_star": "linen", "b67_navy_blue": "b67_navy",
    "b67_sov_khaki": "b67_sov_khaki_dark", "b67_sov_khaki_dark": "black", "b67_sov_green": "b67_sov_green_dark",
    "b67_sov_green_dark": "black", "b67_star_red": "red_dark", "b67_quilt": "b67_sov_khaki_dark",
    "b67_kpa_tan": "b67_kpa_tan_dark", "b67_kpa_tan_dark": "black", "b67_pla_grey": "b67_pla_grey_dark",
    "b67_pla_grey_dark": "black", "b67_straw": "b67_straw_dark", "b67_straw_dark": "leather",
    "b67_cuba_olive": "b67_cuba_olive_dark", "b67_cuba_olive_dark": "black", "b67_m26_red": "red_dark",
    "b67_fur": "fur_dark", "b67_fur_light": "b67_fur",
    "b67_baron_red": "b67_baron_red_dark", "b67_baron_red_dark": "black", "b67_canvas": "linen_dark",
    "b67_lozenge": "purple", "b67_cockpit": "black", "b67_glass": "b67_steel", "b67_rubber": "black",
    "b67_steel": "b67_steel_dark", "b67_steel_dark": "b67_gunmetal", "b67_gunmetal": "black",
    "b67_red_cross": "red_dark", "b67_flesh_pale": "skin",
}

V = Vector
Z = V((0, 0, 1))
I4 = Matrix.Identity(4)


def _n(v):
    return V(v).normalized()


def _perp_up(d, up=(0, 0, 1)):
    """Unit vector perpendicular to d, closest to `up` (the gun's top)."""
    d = _n(d)
    u = V(up) - d * d.dot(V(up))
    if u.length < 1e-3:
        u = V((0, 1, 0)) - d * d.y
    return u.normalized()


def star(k, c, n, r, color, bone, thick=0.008, up=(0, 0, 1), rot=0.0):
    """Five-pointed star centred at c facing n."""
    n = _n(n)
    upv = _perp_up(n, up)
    s = upv.cross(n).normalized()
    pts = []
    for i in range(10):
        a = math.radians(90 + 36 * i + rot)
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    k.prism(pts, s, upv, n, V(c), thick, color, bone)


def red_cross(k, c, n, r, bone, field="white", cross="b67_red_cross", disc=True, up=(0, 0, 1)):
    n = _n(n)
    upv = _perp_up(n, up)
    s = upv.cross(n).normalized()
    c = V(c)
    if disc:
        k.cyl(c - n * 0.003, c + n * 0.004, r, r, 8, field, bone)
    M = basis_mat(s, upv, n, c + n * 0.006)
    k.box(None, (r * 1.3, r * 0.42, 0.006), cross, bone, mat=M)
    k.box(None, (r * 0.42, r * 1.3, 0.006), cross, bone, mat=M)


def iron_cross(k, c, n, r, bone, up=(0, 0, 1)):
    """Balkenkreuz: black cross with white edges (vehicle marking)."""
    n = _n(n)
    upv = _perp_up(n, up)
    s = upv.cross(n).normalized()
    M = basis_mat(s, upv, n, V(c))
    k.box(None, (r * 2.0, r * 0.62, 0.006), "white", bone, mat=M)
    k.box(None, (r * 0.62, r * 2.0, 0.006), "white", bone, mat=M)
    M2 = basis_mat(s, upv, n, V(c) + n * 0.004)
    k.box(None, (r * 1.7, r * 0.36, 0.006), "black", bone, mat=M2)
    k.box(None, (r * 0.36, r * 1.7, 0.006), "black", bone, mat=M2)


def roundel(k, c, n, r, bone, rings=("b67_navy_blue", "white", "red")):
    n = _n(n)
    for i, col in enumerate(rings):
        rr = r * (1 - i * 0.33)
        k.cyl(V(c) + n * (0.002 * i), V(c) + n * (0.002 * i + 0.004), rr, rr, 10, col, bone)


def badge(k, u, c, n=(0, -1, 0), r=0.024):
    b = u.get("badge")
    if not b:
        return
    col = u.get("badge_color", {"star": "b67_star_red", "cross": "b67_red_cross"}.get(b, "b67_brass"))
    if b == "star":
        star(k, c, n, r, col, "head")
    elif b == "disc":
        k.cyl(V(c) - _n(n) * 0.004, V(c) + _n(n) * 0.006, r * 0.7, r * 0.7, 8, col, "head")
    elif b == "eagle":  # spread-wing badge (no other symbol)
        k.box(V(c), (r * 2.4, 0.008, r * 0.5), col, "head", taper=(0.4, 1))
        k.stud(V(c) + V((0, -0.004, -r * 0.35)), r * 0.45, col, "head", n=n)
    elif b == "cross":
        red_cross(k, c, n, r * 0.9, "head")
    else:
        k.stud(V(c), r * 0.6, b, "head", n=n)


def helmet_extras(k, u, z=0.93, r=0.13):
    if u.get("red_cross"):
        red_cross(k, (0, -r - 0.006, z), (0, -1, 0.15), 0.036, "head")
        for sx in (-1, 1):
            red_cross(k, (sx * (r + 0.004), 0.0, z), (sx, 0, 0.15), 0.032, "head")
    if u.get("net"):
        nc = u["net"]
        top = V((0, 0.005, z + 0.077))
        for i in range(6):  # net cords following the dome down to a band
            a = math.radians(60 * i + 30)
            side = V((math.cos(a) * (r + 0.004), 0.005 + math.sin(a) * (r + 0.004), z - 0.01))
            mid = (top + side) / 2 + V((math.cos(a), math.sin(a), 0.6)).normalized() * 0.018
            k.beam(top, mid, 0.012, 0.01, nc, "head")
            k.beam(mid, side, 0.012, 0.01, nc, "head")
        k.cyl((0, 0.005, z - 0.018), (0, 0.005, z - 0.004), r + 0.006, r + 0.004, 10, nc, "head")
    if u.get("helmet_band"):  # camouflage band / foliage strap
        k.cyl((0, 0.005, z - 0.035), (0, 0.005, z - 0.015), r + 0.006, r + 0.004, 10, u["helmet_band"], "head")
    if u.get("goggles"):
        g = u["goggles"]
        k.box((0, 0.0, z - 0.02), (2 * r + 0.012, 2 * r + 0.004, 0.022), "leather_dark", "head")
        for sx in (-1, 1):
            k.cyl((sx * 0.045, -r + 0.004, z + 0.005), (sx * 0.045, -r - 0.022, z + 0.012), 0.03, 0.028, 8, g, "head")
            k.cyl((sx * 0.045, -r - 0.022, z + 0.012), (sx * 0.045, -r - 0.026, z + 0.013), 0.02, 0.02, 8,
                  "b67_glass", "head")


# ---- helmets / headgear (head space) ---------------------------------------------------
@kit.helmet("b67_kepi")  # Civil War forage cap: soft crown slouching forward, leather visor
def h_kepi(k, u):
    M = u.get("helmet_color", "b67_union_blue")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.915), 0.12, 0.122, 10, M, "head")
    k.box((0, -0.035, 0.965), (0.21, 0.2, 0.11), M, "head", taper=(0.85, 0.7), rot=(16, 0, 0))
    k.chamfer((0, -0.07, 1.018), (0.17, 0.12, 0.03), M, "head", bevel=0.35, rot=(16, 0, 0))
    k.box((0, -0.135, 0.872), (0.2, 0.07, 0.012), "black", "head", rot=(-18, 0, 0))
    k.box((0, -0.12, 0.88), (0.2, 0.01, 0.012), u.get("helmet_trim", "black"), "head")
    if u.get("badge", "b67_brass"):
        badge(k, {"badge": "disc", **u}, (0, -0.135, 0.96), (0, -1, 0.3), 0.028)
    helmet_extras(k, u, 0.93, 0.12)


@kit.helmet("b67_slouch")  # Hardee / slouch hat: tall crown, wide brim (pinned up on one side)
def h_slouch(k, u):
    M = u.get("helmet_color", "b67_frock_black")
    k.cyl((0, 0.01, 0.875), (0, 0.01, 1.03), 0.122, 0.105, 10, M, "head")
    k.box((0, 0.01, 1.03), (0.03, 0.15, 0.03), shade(M), "head")  # crease
    k.cyl((0, 0.01, 0.885), (0, 0.01, 0.875), 0.215, 0.22, 14, M, "head")
    k.cyl((0, 0.01, 0.89), (0, 0.01, 0.92), 0.124, 0.122, 10, u.get("helmet_trim", "b67_brass"), "head")
    if u.get("hat_pinned"):
        k.box((0.16, 0.01, 0.95), (0.03, 0.22, 0.14), M, "head", rot=(0, 18, 0))
        k.stud((0.17, -0.02, 0.98), 0.016, "b67_brass", "head")
        if u.get("plume"):
            k.cyl((0.12, 0.05, 1.0), (0.05, 0.16, 1.08), 0.03, 0.01, 6, u["plume"], "head")
    badge(k, u, (0, -0.118, 0.96), (0, -1, 0.2), 0.024)
    helmet_extras(k, u, 0.92, 0.12)


@kit.helmet("b67_tophat")  # stovepipe hat
def h_tophat(k, u):
    M = u.get("helmet_color", "black")
    k.cyl((0, 0.005, 0.875), (0, 0.005, 1.17), 0.112, 0.118, 10, M, "head")
    k.cyl((0, 0.005, 0.885), (0, 0.005, 0.872), 0.17, 0.172, 14, M, "head")
    k.cyl((0, 0.005, 0.89), (0, 0.005, 0.93), 0.116, 0.117, 10, u.get("helmet_trim", "b67_frock_black"), "head")


@kit.helmet("b67_homburg")  # homburg: dented crown, curled brim
def h_homburg(k, u):
    M = u.get("helmet_color", "black")
    k.cyl((0, 0.01, 0.875), (0, 0.01, 1.0), 0.124, 0.112, 10, M, "head")
    k.box((0, 0.01, 1.0), (0.04, 0.17, 0.03), shade(M), "head")
    k.cyl((0, 0.01, 0.885), (0, 0.01, 0.875), 0.175, 0.18, 14, M, "head")
    for sx in (-1, 1):
        k.box((sx * 0.17, 0.01, 0.895), (0.025, 0.2, 0.03), M, "head", rot=(0, sx * -30, 0))
    k.cyl((0, 0.01, 0.887), (0, 0.01, 0.915), 0.126, 0.126, 10, u.get("helmet_trim", "b67_frock_black"), "head")


@kit.helmet("b67_adrian")  # French Adrian helmet: dome, comb, front and back peaks
def h_adrian(k, u):
    M = u.get("helmet_color", "b67_horizon_dark")
    k.chamfer((0, 0.01, 0.955), (0.25, 0.25, 0.15), M, "head", bevel=0.45)
    k.box((0, 0.008, 1.03), (0.032, 0.2, 0.05), M, "head", taper=(0.5, 0.85))         # comb
    k.box((0, 0.008, 1.005), (0.03, 0.22, 0.012), shade(M), "head")
    k.box((0, -0.15, 0.897), (0.22, 0.09, 0.014), M, "head", rot=(-12, 0, 0))           # front peak
    k.box((0, 0.155, 0.895), (0.22, 0.1, 0.014), M, "head", rot=(16, 0, 0))             # back peak
    k.cyl((0, 0.005, 0.899), (0, 0.005, 0.911), 0.13, 0.13, 12, shade(M), "head")
    k.box((0, -0.128, 0.945), (0.03, 0.01, 0.04), u.get("helmet_trim", "b67_steel"), "head", taper=(0.5, 1))
    helmet_extras(k, u, 0.955, 0.13)


@kit.helmet("b67_pickel")  # Pickelhaube: leather dome, peaks, brass spike and plate (or field cover)
def h_pickel(k, u):
    M = u.get("helmet_color", "b67_pickel_black")
    tr = u.get("helmet_trim", "b67_brass")
    k.chamfer((0, 0.008, 0.935), (0.245, 0.245, 0.17), M, "head", bevel=0.42)
    k.box((0, -0.145, 0.872), (0.21, 0.08, 0.012), M, "head", rot=(-14, 0, 0))
    k.box((0, 0.14, 0.87), (0.2, 0.08, 0.012), M, "head", rot=(20, 0, 0))
    k.cyl((0, 0.008, 1.0), (0, 0.008, 1.03), 0.04, 0.03, 8, tr, "head")
    k.cyl((0, 0.008, 1.03), (0, 0.008, 1.13), 0.022, 0.0, 6, tr, "head")
    if not u.get("cover"):
        k.box((0, -0.128, 0.94), (0.09, 0.012, 0.08), tr, "head", taper=(0.6, 1))
    for sx in (-1, 1):
        k.stud((sx * 0.12, -0.02, 0.885), 0.014, tr, "head", n=(sx, 0, 0))
    helmet_extras(k, u, 0.93, 0.125)


@kit.helmet("b67_stahl")  # Stahlhelm M16 / M35: deep dome with flared skirt over ears and neck
def h_stahl(k, u):
    M = u.get("helmet_color", "b67_feldgrau")
    k.chamfer((0, 0.008, 0.945), (0.25, 0.255, 0.16), M, "head", bevel=0.45)
    k.ring((0, 0.01, 0.86), (0, 0, 1), 0.132, 12, (0.08, 0.03, 0.1), M, "head", start=140, arc=260)
    k.ring((0, 0.01, 0.81), (0, 0, 1), 0.148, 10, (0.095, 0.02, 0.05), M, "head", start=150, arc=240)
    k.box((0, -0.13, 0.9), (0.2, 0.05, 0.02), M, "head", rot=(-20, 0, 0))            # front brim
    if u.get("helmet_lugs", True):
        for sx in (-1, 1):
            k.stud((sx * 0.13, -0.02, 0.93), 0.016, shade(M), "head", n=(sx, 0, 0))
    helmet_extras(k, u, 0.93, 0.13)


@kit.helmet("b67_brodie")  # Brodie "soup bowl": shallow bowl, wide flat brim
def h_brodie(k, u):
    M = u.get("helmet_color", "b67_khaki_dark")
    k.chamfer((0, 0.0, 0.94), (0.225, 0.23, 0.12), M, "head", bevel=0.45)
    k.cyl((0, 0.0, 0.9), (0, 0.0, 0.912), 0.19, 0.184, 14, M, "head")
    k.cyl((0, 0.0, 0.896), (0, 0.0, 0.902), 0.193, 0.193, 14, shade(M), "head")
    k.stud((0, 0.0, 1.0), 0.016, shade(M), "head")
    if u.get("chinstrap", True):
        k.box((0, -0.05, 0.765), (0.19, 0.012, 0.014), "leather_dark", "head")
    helmet_extras(k, u, 0.94, 0.11)


@kit.helmet("b67_m1")  # US M1 / ROK steel pot (optionally netted, medic crosses)
def h_m1(k, u):
    M = u.get("helmet_color", "b67_od")
    k.chamfer((0, 0.008, 0.94), (0.255, 0.258, 0.165), M, "head", bevel=0.45)
    k.cyl((0, 0.01, 0.877), (0, 0.01, 0.89), 0.14, 0.137, 12, M, "head")
    k.cyl((0, 0.01, 0.873), (0, 0.01, 0.879), 0.142, 0.142, 12, shade(M), "head")
    for sx in (-1, 1):
        k.box((sx * 0.128, 0.03, 0.845), (0.03, 0.15, 0.06), M, "head")
    if u.get("chinstrap", True):
        for sx in (-1, 1):
            k.box((sx * 0.126, -0.03, 0.79), (0.008, 0.012, 0.09), "b67_khaki_light", "head", rot=(14, 0, 0))
    badge(k, u, (0, -0.135, 0.945), (0, -1, 0.3), 0.026)
    helmet_extras(k, u, 0.945, 0.13)


@kit.helmet("b67_ssh40")  # Soviet SSh-40: tall rounded dome with a slight flare, red star
def h_ssh40(k, u):
    M = u.get("helmet_color", "b67_sov_green")
    k.chamfer((0, 0.008, 0.935), (0.248, 0.25, 0.18), M, "head", bevel=0.48)
    k.cyl((0, 0.01, 0.855), (0, 0.01, 0.87), 0.142, 0.132, 12, M, "head")
    k.box((0, -0.122, 0.872), (0.2, 0.04, 0.016), M, "head", rot=(-15, 0, 0))
    badge(k, {"badge": "star", **u}, (0, -0.128, 0.94), (0, -1, 0.35), 0.026)
    helmet_extras(k, u, 0.94, 0.125)


@kit.helmet("b67_peaked")  # officer's peaked cap: band, broad top, black visor, badge
def h_peaked(k, u):
    M = u.get("helmet_color", "b67_feldgrau")
    band = u.get("cap_band", shade(M))
    k.cyl((0, 0.008, 0.868), (0, 0.008, 0.92), 0.119, 0.121, 12, band, "head")
    k.cyl((0, 0.008, 0.92), (0, 0.008, 0.965), 0.121, 0.16, 12, M, "head")
    k.chamfer((0, 0.0, 0.975), (0.33, 0.31, 0.035), M, "head", bevel=0.35, rot=(-7, 0, 0))
    k.box((0, -0.14, 0.88), (0.2, 0.08, 0.012), u.get("visor", "black"), "head", rot=(-22, 0, 0))
    k.box((0, -0.124, 0.905), (0.2, 0.008, 0.01), u.get("helmet_trim", "b67_brass"), "head")   # chin cord
    b = u.get("badge", "eagle")
    if b:
        badge(k, {**u, "badge": b}, (0, -0.135, 0.96), (0, -1, 0.3), 0.024)
        k.stud((0, -0.124, 0.895), 0.013, u.get("cockade", u.get("badge_color", "b67_brass")), "head", n=(0, -1, 0))
    helmet_extras(k, u, 0.93, 0.12)


@kit.helmet("b67_side")  # side cap / pilotka / garrison cap: a folded boat on the head
def h_side(k, u):
    M = u.get("helmet_color", "b67_sov_khaki")
    k.box((0.012, 0.005, 0.925), (0.19, 0.26, 0.07), M, "head", taper=(0.35, 0.96), rot=(0, -6, 0))
    k.box((0.012, 0.005, 0.895), (0.205, 0.262, 0.02), shade(M), "head", rot=(0, -6, 0))
    badge(k, u, (0.0, -0.132, 0.915), (0, -1, 0.1), 0.02)


@kit.helmet("b67_beret")  # beret pulled to one side
def h_beret(k, u):
    M = u.get("helmet_color", "b67_beret_black")
    k.cyl((0, 0.005, 0.87), (0, 0.005, 0.9), 0.12, 0.123, 10, shade(M) if M != "black" else M, "head")
    k.chamfer((-0.035, 0.0, 0.935), (0.27, 0.26, 0.06), M, "head", bevel=0.45, rot=(0, -14, 0))
    badge(k, u, (0.055, -0.122, 0.915), (0, -1, 0.1), 0.022)


@kit.helmet("b67_softcap")  # soft cloth cap with visor (Mao / PLA / KPA), star badge
def h_softcap(k, u):
    M = u.get("helmet_color", "b67_pla_grey")
    k.cyl((0, 0.005, 0.868), (0, 0.005, 0.925), 0.12, 0.124, 10, M, "head")
    k.chamfer((0, -0.005, 0.95), (0.27, 0.27, 0.06), M, "head", bevel=0.4, rot=(-6, 0, 0))
    k.box((0, -0.14, 0.875), (0.19, 0.07, 0.014), M if not u.get("visor") else u["visor"], "head", rot=(-20, 0, 0))
    badge(k, {"badge": "star", **u}, (0, -0.13, 0.93), (0, -1, 0.15), 0.024)


@kit.helmet("b67_patrol")  # stiff flat-topped patrol cap (rebels in the sierra)
def h_patrol(k, u):
    M = u.get("helmet_color", "b67_cuba_olive")
    k.cyl((0, 0.005, 0.868), (0, 0.005, 0.99), 0.12, 0.118, 10, M, "head")
    k.cyl((0, 0.005, 0.99), (0, 0.005, 0.998), 0.118, 0.112, 10, shade(M), "head")
    k.box((0, -0.15, 0.872), (0.2, 0.08, 0.012), M, "head", rot=(-22, 0, 0))
    badge(k, u, (0, -0.122, 0.93), (0, -1, 0.05), 0.022)


@kit.helmet("b67_flying")  # leather flying helmet, goggles up on the brow
def h_flying(k, u):
    M = u.get("helmet_color", "leather")
    k.chamfer((0, 0.012, 0.9), (0.245, 0.245, 0.17), M, "head", bevel=0.42)
    for sx in (-1, 1):
        k.box((sx * 0.118, 0.0, 0.79), (0.03, 0.1, 0.11), M, "head", taper=(1, 0.8))
        k.box((sx * 0.13, 0.0, 0.8), (0.012, 0.04, 0.04), shade(M), "head")
    k.box((0, 0.11, 0.8), (0.2, 0.03, 0.12), M, "head")
    helmet_extras(k, {**u, "goggles": u.get("goggles", "b67_steel")}, 0.915, 0.122)


@kit.helmet("b67_ushanka")  # fur hat with ear flaps
def h_ushanka(k, u):
    M = u.get("helmet_color", "b67_quilt")
    F = u.get("helmet_trim", "b67_fur")
    k.chamfer((0, 0.01, 0.95), (0.26, 0.26, 0.12), M, "head", bevel=0.4)
    k.cyl((0, 0.01, 0.86), (0, 0.01, 0.93), 0.135, 0.137, 12, F, "head")
    k.box((0, -0.13, 0.94), (0.23, 0.05, 0.07), F, "head", rot=(-15, 0, 0))
    for sx in (-1, 1):
        k.box((sx * 0.128, 0.01, 0.8), (0.04, 0.13, 0.13), F, "head", taper=(1, 0.8))
    k.box((0, 0.13, 0.82), (0.24, 0.04, 0.1), F, "head")
    badge(k, {"badge": "star", **u}, (0, -0.158, 0.95), (0, -1, 0.3), 0.022)


@kit.helmet("b67_straw")  # straw hat: "cone" (coolie hat) or "brim" (wide-brimmed sombrero)
def h_straw(k, u):
    M = u.get("helmet_color", "b67_straw")
    if u.get("hat_style", "brim") == "cone":
        k.cyl((0, 0.005, 0.88), (0, 0.005, 1.04), 0.25, 0.0, 12, M, "head")
        k.cyl((0, 0.005, 0.875), (0, 0.005, 0.882), 0.252, 0.25, 12, shade(M), "head")
    else:
        k.cyl((0, 0.01, 0.875), (0, 0.01, 1.01), 0.125, 0.105, 10, M, "head")
        k.cyl((0, 0.01, 0.885), (0, 0.01, 0.875), 0.22, 0.225, 14, M, "head")
        for sx in (-1, 1):
            k.box((sx * 0.21, 0.01, 0.9), (0.03, 0.26, 0.03), M, "head", rot=(0, sx * -25, 0))
        k.cyl((0, 0.01, 0.89), (0, 0.01, 0.915), 0.127, 0.125, 10, u.get("helmet_trim", "leather_dark"), "head")
    if u.get("foliage"):
        for i in range(5):
            a = math.radians(30 + 72 * i)
            k.box((0.1 * math.cos(a), 0.1 * math.sin(a), 0.98), (0.03, 0.012, 0.1), u["foliage"], "head",
                  taper=(0.2, 1), rot=(20, 0, math.degrees(a) + 90))


# ---- poses ------------------------------------------------------------------------------
ARM1, ARM2 = 0.147, 0.14
SH = {"R": V((-0.155, 0, 0.64)), "L": V((0.155, 0, 0.64))}


def _elbow(side, wr, bend):
    return kit.leg_ik(SH[side], wr, ARM1, ARM2, bend=bend)


def body_dir(world, twist=0.0, lean=0.0):
    """Body-space direction that points along `world` once the pose's lean/twist apply."""
    R = euler((lean, 0, twist)).to_3x3()
    return (R.inverted() @ V(world)).normalized()


def gun_pose(name, wr, d, gap=0.18, twist=0.0, lean=0.0, head=(0, 0, 0), free_L=False, L=None,
             bend_R=(-0.8, 0.5, -0.7), bend_L=(0.8, 0.2, -1.0), **extra):
    """Register a pose holding a long gun: right wrist at wr (body space), the gun along d
    (body space), the left hand gap further along it (unless free_L / L given)."""
    d = _n(d)
    wr = V(wr) if wr is not None else V(L) - d * gap
    p = {"lean": lean, "twist": twist, "head": head, "gun_dir": tuple(d), "spear_dir": tuple(d),
         "wrist_R": tuple(wr), "elbow_R": tuple(_elbow("R", wr, bend_R))}
    if not free_L:
        wl = V(L) if L is not None else wr + d * gap
        p["wrist_L"] = tuple(wl)
        p["elbow_L"] = tuple(_elbow("L", wl, bend_L))
        reach = (wl - SH["L"]).length
        if reach > ARM1 + ARM2:
            print(f"  [band_67_84] pose {name}: left hand {reach:.3f} out of reach")
    p.update(extra)
    kit.POSES[name] = p
    return p


def aim_pose(name, twist=-35.0, pitch=0.02, back=0.15, inward=0.05, drop=0.04, gap=0.17, lean=0.0, **extra):
    """Rifle shouldered and aimed dead ahead (the b67_fire geometry), as a rest pose."""
    d = body_dir((0, -1, pitch), twist, lean)
    inw = V((1, 0, 0))
    wr = SH["R"] + d * back + inw * inward - Z * drop
    return gun_pose(name, wr, d, gap, twist=twist, lean=lean, head=(0, 6, -twist * 0.85), **extra)


KNEEL_R = {"kneel": "R"}
STEP_L = {"knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
WIDE = {"knee_R": (-0.11, 0.0, 0.22), "ankle_R": (-0.125, 0.01, 0.055),
        "knee_L": (0.11, -0.03, 0.22), "ankle_L": (0.125, -0.05, 0.055)}

# port arms: diagonal across the chest, muzzle up by the left shoulder
gun_pose("b67_port", (-0.10, -0.13, 0.47), (0.5, -0.25, 0.85), 0.2, lean=2, **STEP_L)
# low ready: across the body, muzzle forward-left and down
gun_pose("b67_low", (-0.11, -0.12, 0.5), (0.9, -0.38, -0.1), 0.17, twist=-38, head=(0, 0, 30), lean=4, **STEP_L)
# shoulder arms: upright at the right side, hand under the butt (left arm free)
gun_pose("b67_shoulder", (-0.2, -0.03, 0.43), (0.02, 0.06, 1), free_L=True, gun_shift=0.13, **STEP_L)
# right-shoulder shift: sloped over the right shoulder, muzzle up and back
gun_pose("b67_slope", (-0.13, -0.1, 0.56), (-0.05, 0.6, 0.8), free_L=True, gun_shift=0.12, lean=1, **STEP_L)
# trail / carry: hanging in the right hand, muzzle forward-down (left arm free)
gun_pose("b67_trail", (-0.19, -0.04, 0.38), (0.03, -0.95, -0.25), free_L=True, gun_shift=-0.05, **STEP_L)
# bayonet charge: levelled at the hip, leaning in
gun_pose("b67_charge", (-0.12, -0.06, 0.5), (0.8, -0.6, 0.05), 0.18, twist=-30, lean=10, head=(4, 0, 24),
         **{"knee_L": (0.11, -0.09, 0.215), "ankle_L": (0.12, -0.14, 0.055),
            "knee_R": (-0.11, 0.06, 0.21), "ankle_R": (-0.12, 0.13, 0.055)})
# hip: SMG / LMG / flamethrower held at the hip pointing ahead
gun_pose("b67_hip", None, body_dir((0.05, -1, 0.0), -40), 0.17, twist=-40, head=(0, 0, 30), L=(0.03, -0.2, 0.5),
         **WIDE)
# hip, heavier weapon carried lower with a wide brace
gun_pose("b67_hip_low", None, body_dir((0.05, -1, -0.05), -42), 0.15, twist=-42, lean=6,
         head=(0, 0, 32), L=(0.04, -0.19, 0.48), **WIDE)
# aimed (sniper / marksman), standing and kneeling
aim_pose("b67_aim", **STEP_L)
aim_pose("b67_kneel_aim", **KNEEL_R)
# slung over the shoulder, muzzle up behind (left arm free, right hand on the sling)
gun_pose("b67_slung", (-0.17, -0.06, 0.5), (0.0, 0.25, 1), free_L=True, gun_shift=-0.25, **STEP_L)
# carrying a heavy AT rifle on the right shoulder, muzzle forward
gun_pose("b67_shoulder_carry", (-0.17, -0.06, 0.62), (0.05, -1, 0.15), free_L=True, gun_shift=-0.18,
         **{"elbow_R": (-0.24, 0.02, 0.5)}, **STEP_L)
# one-handed: pistol / flare pistol raised, sidearm drawn
kit.POSES["b67_pistol"] = {"lean": 1, "twist": -10, "head": (0, 0, 8),
                           "elbow_R": (-0.22, -0.06, 0.53), "wrist_R": (-0.19, -0.18, 0.58),
                           "gun_dir": (0.05, -1, 0.2), "spear_dir": (0.05, -1, 0.2), **STEP_L}
# relaxed standing with one item in the right hand (wrench, cane, handset, megaphone)
kit.POSES["b67_hold"] = {"lean": 1, "elbow_R": (-0.21, -0.03, 0.5), "wrist_R": (-0.2, -0.12, 0.43),
                         "gun_dir": (0, -0.2, 1), "spear_dir": (0, -0.2, 1), **STEP_L}
# signaller: telegraph box / flags / handset
kit.POSES["b67_signal"] = {"lean": 2, "head": (6, 0, 0),
                           "elbow_R": (-0.2, -0.06, 0.52), "wrist_R": (-0.1, -0.17, 0.5),
                           "elbow_L": (0.2, -0.06, 0.5), "wrist_L": (0.08, -0.17, 0.46), **STEP_L}
kit.POSES["b67_flags"] = {"lean": 0, "head": (-4, 0, 0),
                          "elbow_R": (-0.23, -0.02, 0.52), "wrist_R": (-0.23, -0.1, 0.42),
                          "elbow_L": (0.23, -0.02, 0.52), "wrist_L": (0.23, -0.1, 0.42), **WIDE}
# medic: bag on the hip, bandage in hand
kit.POSES["b67_medic"] = {"lean": 4, "head": (6, 0, 0), "elbow_R": (-0.21, -0.05, 0.5),
                          "wrist_R": (-0.15, -0.16, 0.47), "elbow_L": (0.2, 0.0, 0.5), "wrist_L": (0.2, -0.04, 0.38),
                          **STEP_L}
# binoculars carried in the left hand at the chest, right hand free
kit.POSES["b67_observer"] = {"lean": 2, "head": (-4, 0, 0), "elbow_L": (0.21, -0.06, 0.5),
                             "wrist_L": (0.1, -0.16, 0.55), **STEP_L}
# officer / leader: hands behind the back or at rest, chin up
kit.POSES["b67_leader"] = {"lean": -2, "head": (-6, 0, 0), "elbow_R": (-0.21, 0.01, 0.5),
                           "wrist_R": (-0.2, -0.08, 0.4), "gun_dir": (0, -0.3, 1), "spear_dir": (0, -0.3, 1),
                           "elbow_L": (0.21, 0.04, 0.5), "wrist_L": (0.15, 0.1, 0.42),
                           "knee_R": (-0.1, 0.0, 0.22), "ankle_R": (-0.11, 0.02, 0.055),
                           "knee_L": (0.1, -0.03, 0.22), "ankle_L": (0.11, -0.04, 0.055)}
# pointing the way, the right hand pointing ahead
kit.POSES["b67_orator"] = {"lean": 3, "twist": 8, "head": (-6, 0, -6), "elbow_R": (-0.22, -0.12, 0.6),
                           "wrist_R": (-0.21, -0.27, 0.68), "gun_dir": (0, -1, 0.3), "spear_dir": (0, -1, 0.3),
                           "elbow_L": (0.21, 0.02, 0.5), "wrist_L": (0.2, -0.05, 0.4), **STEP_L}
# gun crewman holding the firing lanyard / rammer
kit.POSES["b67_gunner"] = {"lean": 6, "twist": 10, "head": (0, 0, -10), "elbow_R": (-0.2, -0.08, 0.5),
                           "wrist_R": (-0.16, -0.2, 0.44), "elbow_L": (0.21, -0.02, 0.5), "wrist_L": (0.2, -0.06, 0.39),
                           **WIDE}
# loader carrying an ammo box (left) / shell (both hands)
kit.POSES["b67_loader"] = {"lean": 3, "elbow_L": (0.22, 0.0, 0.5), "wrist_L": (0.21, -0.03, 0.37),
                           "elbow_R": (-0.21, -0.05, 0.5), "wrist_R": (-0.13, -0.17, 0.5), **STEP_L}
kit.POSES["b67_shell"] = {"lean": 4, "head": (6, 0, 0), "elbow_R": (-0.2, -0.07, 0.52), "wrist_R": (-0.07, -0.18, 0.53),
                          "elbow_L": (0.2, -0.07, 0.52), "wrist_L": (0.07, -0.18, 0.53), **STEP_L}
# throw (grenade / satchel)
kit.POSES["b67_throw"] = {**kit.POSES["throw"], "jav_dir": (0.02, -0.6, 0.6)}
# two hands on a pole held low ahead (mine detector / bangalore)
gun_pose("b67_pole", None, (0.45, -0.7, -0.55), 0.16, lean=12, twist=-20, head=(10, 0, 16), L=(0.05, -0.19, 0.47),
         **STEP_L)


# ---- muzzle flash part ------------------------------------------------------------------
@kit.part_anim("b67_flash")
def flash_frame(c, clip, t):
    P = Pose(c)
    if clip == "Attack":
        av._flash(P, c["flash"], t, c["shots"])
    else:
        P.scale(c["flash"], 0.0)
    return kit.solve(P, c["prefix"])


SHOTS = {"single": (IMPACT,), "burst": (IMPACT, IMPACT + 0.06, IMPACT + 0.12),
         "flame": (IMPACT, IMPACT + 0.045, IMPACT + 0.09, IMPACT + 0.135, IMPACT + 0.18)}


def flash_bone(k, u, muzzle, d, parent="hand.R", size=0.05, shots="single", name="flash", flame=False):
    """Muzzle-flash bone (scaled 0, popping at the shots) with glow geometry, on a humanoid
    hand (body space; inherits the hand's pose transform) or a machine bone."""
    muzzle, d = V(muzzle), _n(d)
    if parent in ("hand.R", "hand.L") and "_extra_bones" in u:
        k.set_xf([name], k.xf.get(k.full(parent), I4))
        u["_extra_bones"].append((name, muzzle, muzzle + d * 0.05, parent))
    else:
        k.bone(name, muzzle, muzzle + d * 0.05, parent)
    if flame:
        k.leaf(muzzle, d, size * 9, size * 1.6, size * 1.4, "glow_orange", name, mid=0.45)
        k.leaf(muzzle + d * size, d, size * 6, size * 1.0, size * 0.9, "glow_gold", name, mid=0.4)
    else:
        k.leaf(muzzle, d, size * 2.4, size, size * 0.85, "glow_orange", name, mid=0.3)
        k.ico(muzzle + d * size * 0.45, size * 0.65, "glow_gold", name)
    k.scaled.add(k.full(name))
    k.parts.append({"kind": "b67_flash", "prefix": k.prefix, "flash": name,
                    "shots": SHOTS[shots] if isinstance(shots, str) else tuple(shots)})


# ---- long guns --------------------------------------------------------------------------
GUNS = {  # L: muzzle distance from the grip; st: stock length; wd: wooden fore-end to
    "musket": dict(L=0.6, st=0.17, wd=0.52, bands=(0.2, 0.36, 0.5), ramrod=True, bay=0.18),
    "bolt": dict(L=0.53, st=0.16, wd=0.42, bands=(0.4,), bolt=True, bay=0.15),
    "garand": dict(L=0.5, st=0.16, wd=0.38, bands=(0.34,), bay=0.13),
    "carbine": dict(L=0.39, st=0.14, wd=0.28, bands=(0.25,), bolt=True, bay=0.11),
    "scope": dict(L=0.55, st=0.16, wd=0.42, bands=(0.4,), bolt=True, scope=True),
    "ppsh": dict(L=0.33, st=0.15, wd=0.06, jacket=0.2, drum=True),
    "pps": dict(L=0.3, st=0.13, metal_stock=True, mag=(0.07, 0.13, "curve"), jacket=0.15, grip=True),
    "thompson": dict(L=0.34, st=0.15, wd=0.0, drum=True, fore_grip=0.19, fins=True, grip=True),
    "mp40": dict(L=0.3, st=0.1, metal_stock=True, mag=(0.08, 0.15, "straight"), grip=True),
    "bren": dict(L=0.56, st=0.17, wd=0.0, top_mag=True, bipod=True, cone=True, handle=True, grip=True),
    "dp": dict(L=0.55, st=0.17, wd=0.02, pan=True, bipod=True, jacket=0.3, cone=True),
    "mg42": dict(L=0.52, st=0.15, metal_stock=False, wd=0.0, jacket=0.3, square=True, bipod=True, belt=True,
                 grip=True),
    "bar": dict(L=0.52, st=0.16, wd=0.25, mag=(0.05, 0.08, "straight"), bipod=True, cone=True),
    "lewis": dict(L=0.5, st=0.16, wd=0.0, jacket=0.3, fat=True, pan=True, grip=True),
    "m1919": dict(L=0.5, st=0.14, wd=0.0, jacket=0.3, belt=True, bipod=True, grip=True),
    "ptrd": dict(L=0.9, st=0.16, wd=0.1, brake=True, bipod=True, grip=False),
    "boys": dict(L=0.8, st=0.17, wd=0.06, brake=True, bipod=True, top_mag=True),
}


def long_gun(k, u, w, d, bone="hand.R", style=None, flash=True):
    style = style or u.get("gun_style", "bolt")
    g = GUNS[style]
    d = _n(d)
    up = _perp_up(d, u.get("gun_up", (0, 0, 1)))
    side = d.cross(up).normalized()
    sh = u.get("gun_shift", 0.0)
    P = lambda t, o=0.0: V(w) + d * (t + sh) + up * o
    wood, metal = u.get("gun_wood", "wood"), u.get("gun_metal", "b67_gunmetal")
    L = g["L"] * u.get("gun_len", 1.0)
    # stock
    if g.get("metal_stock"):
        k.beam(P(-g["st"], -0.01), P(-0.01, 0.0), 0.012, 0.04, metal, bone, up=up)
        k.box(None, (0.03, 0.05, 0.012), metal, bone, mat=basis_mat(side, up, d, P(-g["st"], -0.012)))
    else:
        k.beam(P(-g["st"], -0.018), P(-0.01, 0.0), 0.034, 0.062, wood, bone, taper=(0.9, 0.55), up=up)
        k.beam(P(-g["st"] - 0.004, -0.018), P(-g["st"] + 0.012, -0.018), 0.036, 0.066, shade(wood), bone, up=up)
    # receiver, grip, trigger guard
    k.beam(P(-0.03, 0.004), P(0.1, 0.006), 0.03, 0.036, metal, bone, up=up)
    if g.get("grip"):
        k.beam(P(0.0, -0.01), P(-0.02, -0.07), 0.024, 0.03, wood if not g.get("metal_stock") else metal, bone, up=d)
    k.box(None, (0.012, 0.03, 0.02), metal, bone, mat=basis_mat(side, d, up, P(0.025, -0.022)))
    wd = g.get("wd", 0.0)
    if wd > 0.1:
        k.beam(P(0.09, -0.004), P(wd, -0.002), 0.03, 0.032, wood, bone, taper=(0.9, 0.9), up=up)
    # barrel / jacket
    j = g.get("jacket")
    if j:
        if g.get("square"):
            k.beam(P(0.09, 0.006), P(0.09 + j, 0.006), 0.034, 0.036, metal, bone, up=up)
            for i in range(3):
                k.box(None, (0.036, 0.018, 0.006), "black", bone,
                      mat=basis_mat(side, d, up, P(0.13 + i * 0.07, 0.025)))
        else:
            r = 0.032 if g.get("fat") else 0.02
            k.cyl(P(0.09, 0.006), P(0.09 + j, 0.006), r, r * 0.9, 8, metal if not g.get("fat") else "b67_steel_dark", bone)
            if style in ("ppsh",):
                for i in range(3):
                    k.stud(P(0.12 + i * 0.05, 0.006 + r), 0.008, "black", bone, n=up)
    k.cyl(P(0.08, 0.008), P(L, 0.008), 0.009, 0.008, 6, metal, bone)
    for t in g.get("bands", ()):
        k.cyl(P(t * L / g["L"] - 0.008, 0.002), P(t * L / g["L"] + 0.008, 0.002), 0.02, 0.02, 6,
              u.get("gun_bands", "b67_brass" if style == "musket" else metal), bone)
    if g.get("ramrod"):
        k.cyl(P(0.12, -0.016), P(L - 0.02, -0.014), 0.004, 0.004, 4, "b67_steel", bone)
    if g.get("bolt"):
        k.cyl(P(0.06, 0.012), P(0.06, 0.0) + side * 0.04, 0.005, 0.005, 4, "b67_steel", bone)
        k.stud(P(0.06, 0.0) + side * 0.043, 0.01, "b67_steel", bone)
    if g.get("scope") or u.get("scope"):
        k.cyl(P(-0.01, 0.045), P(0.19, 0.045), 0.013, 0.013, 8, "black", bone)
        k.cyl(P(-0.02, 0.045), P(-0.01, 0.045), 0.017, 0.015, 8, "black", bone)
        k.cyl(P(0.19, 0.045), P(0.21, 0.045), 0.015, 0.018, 8, "black", bone)
        k.stud(P(0.212, 0.045), 0.012, "b67_glass", bone, n=d)
        for t in (0.03, 0.15):
            k.beam(P(t, 0.02), P(t, 0.036), 0.01, 0.01, "black", bone, up=d)
    if g.get("drum"):
        c = P(0.07, -0.055)
        k.cyl(c - side * 0.02, c + side * 0.02, 0.048, 0.048, 10, metal, bone)
        k.cyl(c - side * 0.022, c + side * 0.022, 0.02, 0.02, 6, "b67_steel", bone)
    if g.get("mag"):
        t0, ln, sty = g["mag"]
        if sty == "curve":
            k.beam(P(t0, -0.015), P(t0 + 0.02, -0.075), 0.02, 0.034, metal, bone, up=d)
            k.beam(P(t0 + 0.02, -0.075), P(t0 + 0.06, -ln), 0.02, 0.034, metal, bone, up=d)
        else:
            k.beam(P(t0, -0.015), P(t0 + 0.005, -ln), 0.02, 0.03, metal, bone, up=d)
    if g.get("top_mag"):
        k.beam(P(0.04, 0.02), P(0.05, 0.09), 0.018, 0.045, metal, bone, up=d)
        k.beam(P(0.05, 0.09), P(0.09, 0.13), 0.018, 0.045, metal, bone, up=d)
    if g.get("pan"):
        k.cyl(P(0.04, 0.025), P(0.04, 0.045), 0.06, 0.06, 12, metal if style == "dp" else "b67_steel_dark", bone)
        k.stud(P(0.04, 0.05), 0.016, "b67_steel", bone, n=up)
    if g.get("fore_grip"):
        k.beam(P(g["fore_grip"], 0.0), P(g["fore_grip"] - 0.01, -0.06), 0.022, 0.028, wood, bone, up=d)
    if g.get("fins"):
        for t in (0.12, 0.15, 0.18):
            k.cyl(P(t - 0.004, 0.008), P(t + 0.004, 0.008), 0.016, 0.016, 6, metal, bone)
    if g.get("handle"):
        k.beam(P(0.17, 0.02), P(0.17, 0.06), 0.012, 0.03, metal, bone, up=d)
    if g.get("belt"):
        b0 = P(0.04, -0.005) + side * 0.025
        for i in range(4):
            k.box(None, (0.008, 0.03, 0.022), "b67_brass", bone,
                  mat=basis_mat(d, side, up, b0 + side * 0.01 * i - up * (0.02 + 0.027 * i)))
    if g.get("bipod"):
        for sg in (-1, 1):
            k.cyl(P(L - 0.08, -0.005), P(L - 0.16, -0.04) + side * sg * 0.025, 0.006, 0.006, 4, metal, bone)
    muz = L
    if g.get("cone"):
        k.cyl(P(L - 0.01, 0.008), P(L + 0.03, 0.008), 0.01, 0.018, 6, metal, bone)
        muz = L + 0.03
    if g.get("brake"):
        k.cyl(P(L - 0.01, 0.008), P(L + 0.045, 0.008), 0.02, 0.02, 6, metal, bone)
        k.cyl(P(L + 0.012, 0.008), P(L + 0.022, 0.008), 0.024, 0.024, 6, "black", bone)
        muz = L + 0.045
    if u.get("bayonet"):
        bl = u.get("bayonet_len", g.get("bay", 0.15))
        k.cyl(P(L - 0.04, 0.0), P(L + 0.002, 0.0), 0.012, 0.012, 6, "b67_steel_dark", bone)
        k.leaf(P(L, -0.004), d, bl, 0.016, 0.005, "b67_steel", bone, mid=0.1, side=up)
    if u.get("sling", True) and style not in ("mp40", "ppsh", "pps", "thompson"):
        k.beam(P(-g["st"] * 0.7, -0.04), P(min(0.3, L * 0.6), -0.03), 0.01, 0.006,
               u.get("sling_color", "leather_dark"), bone, up=up)
    if flash and u.get("muzzle_flash", True):
        heavy = style in ("ptrd", "boys")
        burst = u.get("burst", style in ("ppsh", "pps", "thompson", "mp40", "bren", "dp", "mg42", "bar", "lewis",
                                         "m1919"))
        flash_bone(k, u, P(muz + 0.01, 0.008), d, bone, size=0.075 if heavy else (0.06 if burst else 0.05),
                   shots="burst" if burst else "single")
    return P


def _gun_dir(u):
    return V(u.get("gun_dir", u.get("spear_dir", (0, -0.2, 1))))


@kit.gear("b67_rifle", hands="LR")
def g_rifle(k, J, u):
    long_gun(k, u, J["wrist_R"], _gun_dir(u))


@kit.gear("b67_rifle1", hands="R")
def g_rifle1(k, J, u):
    long_gun(k, u, J["wrist_R"], _gun_dir(u))


@kit.gear("b67_pistol", hands="R")
def g_pistol(k, J, u):
    w, d = J["wrist_R"], _n(_gun_dir(u))
    up = _perp_up(d)
    side = d.cross(up)
    st = u.get("pistol_style", "luger")
    m = u.get("gun_metal", "b67_gunmetal")
    P = lambda t, o=0.0: w + d * t + up * o
    k.beam(P(0.0, -0.035), P(0.02, 0.02), 0.024, 0.032, u.get("gun_wood", "wood_dark") if st != "luger" else m,
           "hand.R", up=d)
    if st == "flare":
        k.beam(P(-0.0, 0.03), P(0.06, 0.03), 0.03, 0.04, "b67_steel_dark", "hand.R", up=up)
        k.cyl(P(0.03, 0.035), P(0.16, 0.035), 0.022, 0.022, 8, "b67_brass", "hand.R")
        muz = P(0.165, 0.035)
    else:
        k.beam(P(-0.01, 0.03), P(0.08, 0.03), 0.022, 0.03, m, "hand.R", up=up)
        if st == "revolver":
            k.cyl(P(0.02, 0.03) - side * 0.014, P(0.02, 0.03) + side * 0.014, 0.022, 0.022, 6, m, "hand.R")
        k.cyl(P(0.05, 0.035), P(0.12, 0.035), 0.008, 0.008, 6, m, "hand.R")
        muz = P(0.125, 0.035)
    flash_bone(k, u, muz, d, "hand.R", size=0.05 if st == "flare" else 0.035)
    if st == "flare":  # the flare itself flies off skyward
        kit.add_proj(u, muz, d)
        k.ico(muz + d * 0.02, 0.022, "glow_red", "proj")


def _hand_item(J, s="R"):
    w, e = J["wrist_" + s], J["elbow_" + s]
    return w, (w - e).normalized()


@kit.gear("b67_cane", hands="R")
def g_cane(k, J, u):
    w = J["wrist_R"]
    d = _n(_gun_dir(u))
    k.cyl(w - d * 0.42, w + d * 0.06, 0.011, 0.012, 6, u.get("cane_color", "wood_dark"), "hand.R")
    k.cyl(w + d * 0.06, w + d * 0.06 + V((0, -0.05, 0.0)), 0.013, 0.013, 6, u.get("cane_color", "wood_dark"), "hand.R")
    k.cyl(w - d * 0.42, w - d * 0.44, 0.013, 0.013, 6, "b67_brass", "hand.R")


@kit.gear("b67_machete", hands="R")
def g_machete(k, J, u):
    w = J["wrist_R"]
    d = _n(u.get("sword_dir", (0.05, -0.5, 0.85)))
    side = _perp_up(d, (0, -1, 0)).cross(d).normalized()
    k.cyl(w - d * 0.04, w + d * 0.05, 0.015, 0.014, 6, "wood_dark", "hand.R")
    k.leaf(w + d * 0.05, d, 0.32, 0.034, 0.006, "b67_steel", "hand.R", mid=0.75, side=side)
    k.beam(w + d * 0.05, w + d * 0.3, 0.008, 0.004, "b67_steel_dark", "hand.R", up=side)


@kit.gear("b67_wrench", hands="R")
def g_wrench(k, J, u):
    w = J["wrist_R"]
    d = _n(u.get("sword_dir", (0.05, -0.4, 0.9)))
    side = _perp_up(d, (0, -1, 0)).cross(d).normalized()
    k.beam(w - d * 0.04, w + d * 0.22, 0.03, 0.012, "b67_steel", "hand.R", up=side.cross(d))
    for t, sg in ((0.24, 1), (-0.06, -1)):
        c = w + d * t
        k.box(None, (0.075, 0.016, 0.05), "b67_steel", "hand.R", mat=basis_mat(side, side.cross(d), d, c))
        k.box(None, (0.03, 0.02, 0.03), "b67_steel_dark", "hand.R", mat=basis_mat(side, side.cross(d), d, c + d * sg * 0.015))


@kit.gear("b67_megaphone", hands="R")
def g_megaphone(k, J, u):
    w = J["wrist_R"]
    m = V((0, -0.12, 0.78))  # at the mouth (bound to the head so it stays there)
    d = _n((0.0, -1, 0.05))
    c = u.get("megaphone_color", "b67_steel")
    k.cyl(m, m + d * 0.26, 0.025, 0.085, 10, c, "head")
    k.cyl(m + d * 0.25, m + d * 0.265, 0.088, 0.09, 10, shade(c), "head")
    k.box(V(w) + V((0, -0.01, 0.03)), (0.02, 0.02, 0.07), "wood_dark", "hand.R")


@kit.gear("b67_rod", hands="R")
def g_rod(k, J, u):
    w = J["wrist_R"]
    d = _n(_gun_dir(u))
    k.cyl(w - d * 0.3, w + d * 0.6, 0.009, 0.009, 5, u.get("rod_color", "wood"), "hand.R")
    k.cyl(w + d * 0.6, w + d * 0.66, 0.028, 0.028, 4, "black", "hand.R")
    k.box(w + d * 0.68, (0.06, 0.012, 0.02), "b67_red_cross", "hand.R")


@kit.gear("b67_handset", hands="R")
def g_handset(k, J, u):
    w = J["wrist_R"]
    k.box(w + V((0, -0.01, 0.045)), (0.03, 0.03, 0.11), "black", "hand.R")
    k.box(w + V((0, -0.035, 0.1)), (0.032, 0.04, 0.03), "black", "hand.R")
    k.box(w + V((0, -0.035, -0.01)), (0.032, 0.04, 0.03), "black", "hand.R")


@kit.gear("b67_grenade", hands="R")
def g_grenade(k, J, u):
    w = J["wrist_R"]
    d = _n(u.get("jav_dir", (0.02, -0.6, 0.6)))
    kit.add_proj(u, w, d)
    if u.get("grenade_style", "stick") == "stick":
        k.cyl(w - d * 0.05, w + d * 0.12, 0.011, 0.011, 6, "wood", "proj")
        k.cyl(w + d * 0.12, w + d * 0.19, 0.03, 0.03, 8, u.get("grenade_color", "b67_feldgrau_dark"), "proj")
    else:
        k.ico(w + d * 0.04, 0.035, u.get("grenade_color", "b67_od_dark"), "proj")
    for i in range(2):  # spares on the belt
        k.cyl(V((-0.06 + i * 0.04, -0.09, 0.44)), V((-0.06 + i * 0.04, -0.1, 0.56)), 0.01, 0.01, 5, "wood", "spine")
        k.cyl(V((-0.06 + i * 0.04, -0.1, 0.56)), V((-0.06 + i * 0.04, -0.102, 0.61)), 0.026, 0.026, 8,
              u.get("grenade_color", "b67_feldgrau_dark"), "spine")


@kit.gear("b67_satchel", hands="R")
def g_satchel(k, J, u):
    w = J["wrist_R"]
    d = _n(u.get("jav_dir", (0.02, -0.6, 0.6)))
    kit.add_proj(u, w, d)
    k.box(w + d * 0.06, (0.08, 0.06, 0.1), u.get("satchel_color", "b67_khaki"), "proj")
    k.box(w + d * 0.06 + V((0, 0, 0.055)), (0.07, 0.04, 0.015), "leather_dark", "proj")


@kit.gear("b67_flamer", hands="LR")
def g_flamer(k, J, u):
    w, d = J["wrist_R"], _n(_gun_dir(u))
    up = _perp_up(d)
    P = lambda t, o=0.0: w + d * t + up * o
    k.cyl(P(-0.12), P(0.42), 0.016, 0.014, 6, "b67_gunmetal", "hand.R")
    k.cyl(P(0.0, -0.02), P(0.0, -0.08), 0.014, 0.014, 6, "wood_dark", "hand.R")
    k.cyl(P(0.2, -0.02), P(0.2, -0.07), 0.013, 0.013, 6, "wood_dark", "hand.R")
    k.cyl(P(0.4), P(0.47), 0.024, 0.02, 6, "b67_steel", "hand.R")
    k.ico(P(0.47, 0.0), 0.012, "glow_orange", "hand.R")
    flash_bone(k, u, P(0.48), d, "hand.R", size=0.055, shots="flame", flame=True)
    # tanks on the back + hose
    for sx in (-1, 1):
        k.cyl(V((sx * 0.055, 0.13, 0.4)), V((sx * 0.055, 0.13, 0.66)), 0.05, 0.05, 8, u.get("tank_color", "b67_feldgrau_dark"), "spine")
        k.cyl(V((sx * 0.055, 0.13, 0.66)), V((sx * 0.055, 0.13, 0.69)), 0.05, 0.03, 8, u.get("tank_color", "b67_feldgrau_dark"), "spine")
    k.box(V((0, 0.1, 0.5)), (0.16, 0.03, 0.03), "black", "spine")
    k.cyl(V((-0.06, 0.12, 0.42)), V((-0.16, 0.02, 0.4)), 0.012, 0.012, 5, "b67_rubber", "spine")


@kit.gear("b67_detector", hands="LR")
def g_detector(k, J, u):
    w, d = J["wrist_R"], _n(_gun_dir(u))
    up = _perp_up(d)
    k.cyl(w - d * 0.12, w + d * 0.55, 0.011, 0.011, 6, "b67_steel_dark", "hand.R")
    c = w + d * 0.58
    k.cyl(c - up * 0.008, c + up * 0.008, 0.08, 0.08, 10, "b67_od_dark", "hand.R")
    k.cyl(c - up * 0.01, c + up * 0.01, 0.05, 0.05, 8, "black", "hand.R")
    k.box(V((0.0, 0.12, 0.56)), (0.14, 0.07, 0.12), "b67_khaki_dark", "spine")      # amplifier pack
    k.box(V((0, -0.0, 0.83)), (0.25, 0.04, 0.03), "black", "head")                    # headphones band
    for sx in (-1, 1):
        k.cyl(V((sx * 0.115, 0, 0.83)), V((sx * 0.135, 0, 0.83)), 0.03, 0.03, 8, "black", "head")


@kit.gear("b67_bangalore", hands="LR")
def g_bangalore(k, J, u):
    w, d = J["wrist_R"], _n(_gun_dir(u))
    k.cyl(w - d * 0.25, w + d * 0.75, 0.022, 0.022, 8, u.get("tube_color", "b67_od_dark"), "hand.R")
    for t in (-0.25, 0.25, 0.75):
        k.cyl(w + d * (t - 0.01), w + d * (t + 0.01), 0.027, 0.027, 8, "b67_steel_dark", "hand.R")
    k.cyl(w + d * 0.75, w + d * 0.82, 0.022, 0.0, 8, "b67_steel_dark", "hand.R")


@kit.gear("b67_flags", hands="LR")
def g_flags(k, J, u):
    for s, col in (("R", u.get("flag", "red")), ("L", u.get("flag2", u.get("flag", "red")))):
        w = J["wrist_" + s]
        d = _n((0.0, -0.3, 1))
        k.cyl(w - d * 0.05, w + d * 0.36, 0.008, 0.008, 5, "wood", "hand." + s)
        sx = -1 if s == "R" else 1
        c = w + d * 0.28 + V((sx * 0.075, 0, 0))
        k.box(c, (0.14, 0.008, 0.13), col, "hand." + s)
        k.box(c + V((sx * 0.035, -0.006, 0.033)), (0.07, 0.006, 0.065), u.get("flag_inner", "white"), "hand." + s)


@kit.gear("b67_key", hands="LR")  # telegraph: field key box on the left hand, the right hand tapping
def g_key(k, J, u):
    wl = J["wrist_L"]
    c = wl + V((-0.05, -0.02, 0.04))
    k.box(c, (0.14, 0.11, 0.06), u.get("box_color", "wood"), "hand.L")
    k.box(c + V((0, 0, 0.033)), (0.12, 0.09, 0.008), "black", "hand.L")
    k.box(c + V((-0.02, -0.01, 0.045)), (0.02, 0.06, 0.012), "b67_brass", "hand.L")
    k.cyl(c + V((-0.02, -0.035, 0.05)), c + V((-0.02, -0.035, 0.065)), 0.01, 0.01, 6, "black", "hand.L")
    k.cyl(c + V((0.04, 0.0, 0.035)), c + V((0.04, 0.0, 0.065)), 0.012, 0.012, 6, "b67_brass", "hand.L")
    k.cyl(c + V((0.06, 0.04, 0.0)), V((0.12, 0.1, 0.3)), 0.005, 0.005, 3, "black", "hand.L")


@kit.gear("b67_binoculars", hands="L")
def g_binoculars(k, J, u):
    w = J["wrist_L"]
    for sx in (-1, 1):
        a = w + V((sx * 0.022 - 0.02, -0.02, 0.03))
        k.cyl(a + V((0, 0.03, 0)), a + V((0, -0.05, 0)), 0.018, 0.02, 8, "black", "hand.L")
        k.stud(a + V((0, -0.052, 0)), 0.013, "b67_glass", "hand.L", n=(0, -1, 0))
    k.box(w + V((-0.02, -0.01, 0.03)), (0.03, 0.03, 0.02), "black", "hand.L")


@kit.gear("b67_ammo_box", hands="L")
def g_ammo_box(k, J, u):
    w = J["wrist_L"]
    c = w + V((0.0, 0.0, -0.06))
    k.box(c, (0.06, 0.15, 0.1), u.get("box_color", "b67_od_dark"), "hand.L")
    k.box(c + V((0, 0, 0.055)), (0.065, 0.155, 0.012), shade(u.get("box_color", "b67_od_dark")), "hand.L")
    k.box(w + V((0, 0, 0.0)), (0.012, 0.05, 0.02), "black", "hand.L")


@kit.gear("b67_shell", hands="LR")
def g_shell(k, J, u):
    c = (J["wrist_R"] + J["wrist_L"]) / 2 + V((0, -0.02, 0.02))
    d = _n((0, -0.3, 1))
    k.cyl(c - d * 0.08, c + d * 0.08, 0.035, 0.03, 8, u.get("shell_color", "b67_od_dark"), "hand.R")
    k.cyl(c + d * 0.08, c + d * 0.12, 0.03, 0.0, 8, u.get("shell_color", "b67_od_dark"), "hand.R")
    k.cyl(c - d * 0.08, c - d * 0.15, 0.015, 0.015, 6, "b67_steel", "hand.R")
    for i in range(3):
        k.box(c - d * 0.14, (0.05, 0.004, 0.04), "b67_steel", "hand.R", rot=(0, 0, 60 * i))


# ---- worn kit ---------------------------------------------------------------------------
@kit.gear("b67_webbing", hands="")
def g_webbing(k, J, u):
    c = u.get("webbing", "b67_webbing")
    for sx in (-1, 1):
        k.box((sx * 0.065, -0.082, 0.58), (0.024, 0.01, 0.24), c, "spine", rot=(0, sx * -8, 0))
        k.box((sx * 0.065, 0.082, 0.58), (0.024, 0.01, 0.24), c, "spine", rot=(0, sx * 8, 0))
        k.box((sx * 0.07, 0.0, 0.705), (0.03, 0.17, 0.012), c, "spine")
        n = u.get("pouches", 2)
        for i in range(n):
            x = sx * (0.04 + i * 0.05)
            k.box((x, -0.093, 0.475), (0.045, 0.026, 0.055), u.get("pouch", c), "spine")
            k.box((x, -0.1, 0.5), (0.047, 0.012, 0.012), shade(u.get("pouch", c)), "spine")
    k.box((0, 0, 0.465), (0.232, 0.168, 0.038), c, "spine")
    k.box((0, -0.086, 0.465), (0.035, 0.008, 0.03), "b67_brass", "spine")


@kit.gear("b67_pack", hands="")
def g_pack(k, J, u):
    c = u.get("pack", "b67_khaki")
    k.chamfer((0, 0.125, 0.56), (0.19, 0.08, 0.18), c, "spine", bevel=0.25)
    k.box((0, 0.17, 0.57), (0.14, 0.012, 0.1), shade(c), "spine")
    if u.get("pack_roll"):
        k.cyl((-0.12, 0.12, 0.67), (0.12, 0.12, 0.67), 0.04, 0.04, 8, u["pack_roll"], "spine")
    if u.get("shovel"):
        k.box((0.0, 0.172, 0.44), (0.07, 0.01, 0.09), "b67_steel_dark", "spine")
        k.cyl((0.0, 0.17, 0.49), (0.0, 0.17, 0.58), 0.01, 0.01, 5, "wood", "spine")


@kit.gear("b67_bedroll", hands="")
def g_bedroll(k, J, u):
    c = u.get("bedroll", "b67_frock_black")
    pts = [V((-0.12, -0.075, 0.46)), V((0.0, -0.1, 0.57)), V((0.11, -0.07, 0.69)), V((0.13, 0.03, 0.72)),
           V((0.1, 0.1, 0.65)), V((0.0, 0.11, 0.55)), V((-0.12, 0.08, 0.46)), V((-0.15, 0.0, 0.44))]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k.cyl(a, b, 0.035, 0.035, 6, c, "spine")
    for p in (pts[1], pts[5]):
        k.cyl(p - V((0.01, 0, 0.012)), p + V((0.01, 0, 0.012)), 0.038, 0.038, 6, "leather_dark", "spine")


@kit.gear("b67_canteen", hands="")
def g_canteen(k, J, u):
    c = u.get("canteen", "b67_od_dark")
    k.cyl((-0.125, 0.03, 0.42), (-0.15, 0.03, 0.42), 0.045, 0.045, 8, c, "spine")
    k.cyl((-0.135, 0.03, 0.465), (-0.135, 0.03, 0.48), 0.012, 0.012, 5, "black", "spine")


@kit.gear("b67_gasmask", hands="")
def g_gasmask(k, J, u):
    c = u.get("gasmask", "b67_feldgrau_dark")
    k.cyl((0.05, 0.115, 0.4), (0.05, 0.115, 0.56), 0.042, 0.042, 8, c, "spine")
    for z in (0.43, 0.48, 0.53):
        k.cyl((0.05, 0.115, z), (0.05, 0.115, z + 0.008), 0.045, 0.045, 8, shade(c), "spine")
    k.cyl((0.05, 0.115, 0.56), (0.05, 0.115, 0.575), 0.045, 0.04, 8, shade(c), "spine")


@kit.gear("b67_bandolier", hands="")
def g_bandolier(k, J, u):
    c = u.get("bandolier", "leather")
    k.box((0.0, -0.088, 0.58), (0.05, 0.016, 0.33), c, "spine", rot=(0, -40, 0))
    k.box((0.0, 0.088, 0.58), (0.05, 0.016, 0.33), c, "spine", rot=(0, 40, 0))
    for i in range(5):
        t = -0.1 + i * 0.05
        k.stud((t * 0.64, -0.1, 0.58 - t * 0.77), 0.012, u.get("bandolier_studs", "b67_brass"), "spine", n=(0, -1, 0))


@kit.gear("b67_armband", hands="")
def g_armband(k, J, u):
    sh, el = J["shoulder_L"], J["elbow_L"]
    d = (el - sh).normalized()
    m = sh + (el - sh) * 0.55
    k.cyl(m - d * 0.02, m + d * 0.02, 0.047, 0.046, 8, u.get("armband", "white"), "upperarm.L")
    if u.get("armband_cross", True):
        out = V((1, -0.3, 0)).normalized()
        red_cross(k, m + out * 0.046, out, 0.018, "upperarm.L", disc=False, up=-d)


@kit.gear("b67_medbag", hands="")
def g_medbag(k, J, u):
    c = u.get("medbag", "b67_khaki_light")
    k.box((0, -0.088, 0.58), (0.03, 0.012, 0.34), u.get("strap", "leather"), "spine", rot=(0, 38, 0))
    k.chamfer((0.16, -0.01, 0.42), (0.07, 0.15, 0.12), c, "spine", bevel=0.2)
    red_cross(k, (0.197, -0.01, 0.43), (1, 0, 0), 0.04, "spine")


@kit.gear("b67_grenades", hands="")
def g_grenades(k, J, u):
    for i, x in enumerate((-0.05, -0.01)):
        k.cyl((x, -0.095, 0.43), (x + 0.01, -0.1, 0.55), 0.01, 0.01, 5, "wood", "spine")
        k.cyl((x + 0.01, -0.1, 0.55), (x + 0.012, -0.1, 0.6), 0.025, 0.025, 8, u.get("grenade_color", "b67_feldgrau_dark"), "spine")


@kit.gear("b67_lifebelt", hands="")
def g_lifebelt(k, J, u):
    k.ring((0, 0, 0.49), (0, 0, 1), 0.13, 12, (0.08, 0.05, 0.05), u.get("lifebelt", "b67_khaki_light"), "spine")


@kit.gear("b67_radio_pack", hands="")
def g_radio_pack(k, J, u):
    c = u.get("radio_color", "b67_od_dark")
    k.chamfer((0, 0.135, 0.57), (0.2, 0.1, 0.24), c, "spine", bevel=0.15)
    k.box((0, 0.187, 0.6), (0.12, 0.008, 0.08), "black", "spine")
    for x in (-0.04, 0.0, 0.04):
        k.stud((x, 0.19, 0.58), 0.012, "b67_steel", "spine", n=(0, 1, 0))
    a = V((-0.07, 0.15, 0.69))
    k.cyl(a, a + V((-0.02, 0.06, 0.6)), 0.007, 0.004, 4, "black", "spine")
    k.stud(a + V((-0.02, 0.06, 0.6)), 0.012, "black", "spine")


@kit.gear("b67_wire_reel", hands="")
def g_wire_reel(k, J, u):
    c = V((0, 0.14, 0.58))
    k.cyl(c - V((0.09, 0, 0)), c + V((0.09, 0, 0)), 0.075, 0.075, 10, "black", "spine")
    for sx in (-1, 1):
        k.cyl(c + V((sx * 0.09, 0, 0)), c + V((sx * 0.1, 0, 0)), 0.09, 0.09, 10, "b67_steel_dark", "spine")
    k.box((0, 0.08, 0.58), (0.18, 0.03, 0.05), "leather_dark", "spine")


@kit.gear("b67_aframe", hands="")
def g_aframe(k, J, u):
    for sx in (-1, 1):
        k.cyl((sx * 0.08, 0.12, 0.3), (sx * 0.06, 0.15, 1.0), 0.013, 0.013, 5, "wood", "spine")
    for z in (0.45, 0.62):
        k.cyl((-0.08, 0.13, z), (0.08, 0.13, z), 0.011, 0.011, 5, "wood", "spine")
    k.chamfer((0, 0.19, 0.62), (0.2, 0.12, 0.26), u.get("load", "b67_khaki_light"), "spine", bevel=0.3)
    k.box((0, 0.19, 0.62), (0.21, 0.13, 0.02), "leather_dark", "spine")


@kit.gear("b67_moustache", hands="")
def g_moustache(k, J, u):
    c = u.get("moustache", u.get("hair", "hair_black"))
    st = u.get("moustache_style", "full")
    if st == "toothbrush":
        k.box((0, -0.112, 0.79), (0.03, 0.02, 0.02), c, "head")
    elif st == "walrus":
        k.box((0, -0.112, 0.788), (0.085, 0.022, 0.025), c, "head", taper=(1.2, 1))
        for sx in (-1, 1):
            k.box((sx * 0.04, -0.11, 0.768), (0.02, 0.018, 0.03), c, "head")
    else:
        k.box((0, -0.112, 0.79), (0.07, 0.02, 0.02), c, "head", taper=(1.15, 1))


@kit.gear("b67_chin_beard", hands="")
def g_chin_beard(k, J, u):
    c = u.get("beard_color", "hair_black")
    k.chamfer((0, -0.075, 0.725), (0.15, 0.07, 0.08), c, "head", bevel=0.3)
    for sx in (-1, 1):
        k.box((sx * 0.095, -0.03, 0.78), (0.03, 0.09, 0.1), c, "head", rot=(0, sx * 10, 0))


@kit.gear("b67_cigar", hands="")
def g_cigar(k, J, u):
    a, b = V((-0.02, -0.11, 0.775)), V((-0.04, -0.2, 0.76))
    k.cyl(a, b, 0.011, 0.012, 6, "leather", "head")
    k.cyl(b, b + (b - a).normalized() * 0.008, 0.012, 0.01, 6, "glow_orange", "head")


@kit.gear("b67_pipe", hands="")
def g_pipe(k, J, u):
    a, b = V((0.02, -0.11, 0.775)), V((0.04, -0.18, 0.75))
    k.cyl(a, b, 0.007, 0.007, 5, "black", "head")
    k.cyl(b + V((0, 0, -0.01)), b + V((0, 0, 0.04)), 0.02, 0.022, 6, "wood_dark", "head")


@kit.gear("b67_glasses", hands="")
def g_glasses(k, J, u):
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.111, 0.845), (0.05, 0.006, 0.04), "black", "head")
        k.box((sx * 0.045, -0.114, 0.845), (0.036, 0.004, 0.026), "b67_glass", "head")


@kit.gear("b67_scarf", hands="")
def g_scarf(k, J, u):
    c = u.get("scarf", "white")
    k.cyl((0, 0, 0.68), (0, 0, 0.72), 0.075, 0.068, 10, c, "spine")
    k.box((0.04, 0.1, 0.6), (0.05, 0.02, 0.18), c, "spine", rot=(-15, 0, 10))
    k.box((-0.03, -0.08, 0.64), (0.04, 0.02, 0.1), c, "spine", rot=(10, 0, 0))


@kit.gear("b67_medals", hands="")
def g_medals(k, J, u):
    cols = u.get("medal_colors", ("red", "b67_union_blue", "bronze_light", "green"))
    for i, c in enumerate(cols):
        k.box((0.045 + (i % 3) * 0.022, -0.086, 0.64 - (i // 3) * 0.02), (0.02, 0.008, 0.016), c, "spine")
    if u.get("medal_cross"):
        k.box((0.0, -0.075, 0.69), (0.03, 0.01, 0.03), u["medal_cross"], "head", rot=(0, 45, 0))


@kit.gear("b67_buttons", hands="")
def g_buttons(k, J, u):
    c = u.get("button_color", "b67_brass")
    rows = u.get("button_rows", 1)
    xs = (0.0,) if rows == 1 else (-0.035, 0.035)
    for x in xs:
        for z in (0.5, 0.55, 0.6, 0.65):
            k.stud((x, -0.084 - (0.68 - z) * 0.0, z), 0.008, c, "spine", n=(0, -1, 0))


@kit.gear("b67_shoulder_boards", hands="")
def g_shoulder_boards(k, J, u):
    c = u.get("boards", "b67_brass")
    for sx in (-1, 1):
        k.box((sx * 0.105, 0.0, 0.708), (0.06, 0.1, 0.012), c, "spine")


@kit.gear("b67_bow_tie", hands="")
def g_bow_tie(k, J, u):
    c = u.get("tie", "b67_navy")
    for sx in (-1, 1):
        k.box((sx * 0.018, -0.072, 0.69), (0.03, 0.012, 0.03), c, "spine", taper=(1, 0.4))
    k.box((0, -0.105, 0.69), (0.07, 0.02, 0.04), u.get("collar_color", "b67_shirt"), "spine", rot=(-10, 0, 0))


@kit.gear("b67_coat_cape", hands="")
def g_coat_cape(k, J, u):
    c = u.get("coat_cape", "b67_sky_blue")
    k.cyl((0, 0.005, 0.715), (0, 0.005, 0.54), 0.1, 0.205, 12, c, "spine")
    k.cyl((0, 0.005, 0.545), (0, 0.005, 0.535), 0.205, 0.207, 12, shade(c), "spine")


@kit.gear("b67_hero_star", hands="")
def g_hero_star(k, J, u):
    star(k, (0.06, -0.092, 0.64), (0, -1, 0), 0.022, u.get("hero_star", "gold"), "spine")


@kit.gear("b67_headset", hands="")
def g_headset(k, J, u):
    k.box((0, 0.0, 0.96 if not u.get("helmet") else 0.99), (0.24, 0.03, 0.02), "black", "head")
    for sx in (-1, 1):
        k.box((sx * 0.12, 0.0, 0.91 if not u.get("helmet") else 0.93), (0.012, 0.02, 0.1), "black", "head")
        k.cyl((sx * 0.108, 0, 0.83), (sx * 0.135, 0, 0.83), 0.035, 0.035, 8, "black", "head")


@kit.gear("b67_cross_belt", hands="")
def g_cross_belt(k, J, u):
    c = u.get("cross_belt", "leather")
    k.box((0, -0.086, 0.58), (0.03, 0.01, 0.32), c, "spine", rot=(0, -36, 0))
    k.box((0, 0.086, 0.58), (0.03, 0.01, 0.32), c, "spine", rot=(0, 36, 0))
    k.box((0, 0, 0.465), (0.232, 0.168, 0.036), c, "spine")
    k.box((0, -0.088, 0.465), (0.035, 0.008, 0.03), "b67_brass", "spine")


@kit.gear("b67_holster", hands="")
def g_holster(k, J, u):
    k.box((-0.13, -0.03, 0.42), (0.035, 0.07, 0.1), u.get("holster", "leather_dark"), "spine", rot=(10, 0, 0))


@kit.gear("b67_map_case", hands="")
def g_map_case(k, J, u):
    k.box((0.13, -0.04, 0.4), (0.025, 0.12, 0.1), u.get("map_case", "leather"), "spine")


@kit.gear("b67_flame_tanks", hands="")
def g_flame_tanks(k, J, u):
    pass


# ---- attacks ----------------------------------------------------------------------------
def _qanim(P):
    """Animated hips + spine rotation of a pose (what the arms ride on)."""
    return kit._q(*P.rot.get("hips", (0, 0, 0))) @ kit._q(*P.rot.get("spine", (0, 0, 0)))


def _rest_twist(c):
    v = V(c["arms"]["L"][0]) - V(c["arms"]["R"][0])
    return math.degrees(math.atan2(v.y, v.x))


def _gap(c):
    g = (V(c["arms"]["L"][2]) - V(c["arms"]["R"][2])).length
    return g if (c["busy_L"] and 0.1 < g < 0.26) else 0.18


def hold_gun(P, c, aim, back=0.15, inward=0.05, drop=0.04, gap=None, lift=0.0):
    """Both hands on a long gun pointing along `aim` (world): the trigger hand `back` along
    the line from the right shoulder (+inward, -drop), the left hand `gap` further along the
    gun. Positions are worked out in the rest frame the arms ride in, so the gun stays
    straight between the hands however the hips and spine are turned."""
    q = _qanim(P)
    a = q.inverted() @ V(aim).normalized()
    shr, shl = V(c["arms"]["R"][0]), V(c["arms"]["L"][0])
    inw = shl - shr
    inw.z = 0
    inw.normalize()
    wr = shr + a * back + inw * inward - Z * drop + Z * lift
    off = wr - shr
    P.arm("R", wrist=(-off.x, off.y, off.z), aim=tuple(aim), pole=(1, 0.2, -0.6))
    wl = wr + a * (gap if gap is not None else _gap(c))
    P.arm("L", dw=tuple(wl - V(c["arms"]["L"][2])), pole=(1, 0.0, -0.8))
    return P


def _turn(P, c, total, x=0.0, head=True, split=0.4):
    """Turn the body so its shoulders sit `total` degrees from square (rest twist counted)."""
    th = total - _rest_twist(c)
    P.R("hips", z=th * split)
    P.R("spine", z=th * (1 - split), x=x)
    if head:
        P.R("head", z=-th * 0.85)
    return th


def _brace(P, c, a=1.0, low=False):
    if c["mode"] == "foot" and not c.get("kneel"):
        P.R("hips", tr=(0, 0.012 * a, -(0.035 if low else 0.015) * a))
        P.R("thigh.L", x=-10 * a)
        P.R("shin.L", x=(22 if low else 14) * a)
        P.R("thigh.R", x=6 * a)
        P.R("shin.R", x=(18 if low else 8) * a)
    elif c["mode"] == "aboard":
        P.R("hips", tr=(0, 0.006 * a, -0.008 * a))


def _shot_keys(c, aim, settle, recoil, follow, burst=False):
    rest = Pose(c)
    keys = [(0.0, rest), (ANTIC, aim), (IMPACT - 0.006, settle), (IMPACT + 0.03, recoil, ease_out)]
    if burst:
        keys += [(IMPACT + 0.06, settle), (IMPACT + 0.09, recoil, ease_out),
                 (IMPACT + 0.12, settle), (IMPACT + 0.15, recoil, ease_out), (FOLLOW + 0.06, follow)]
    else:
        keys += [(FOLLOW, follow)]
    keys.append((1.0, rest))
    return keys


def _fire(c, burst, hip=False, total=-35.0, ride_total=-25.0):
    tot = ride_total if c["mode"] == "ride" else total
    Ps = [Pose(c) for _ in range(4)]
    aims = [(0, -1, 0.02), (0, -1, 0.02), (0, -1, 0.14 if not hip else 0.08), (0, -1, 0.05)]
    for i, P in enumerate(Ps):
        _turn(P, c, tot, x=(-4 if i == 2 else (-1 if i == 3 else 0)) + (3 if hip else 0))
        if i == 2:
            P.R("hips", tr=(0, 0.012, 0))
            P.R("head", x=-3)
        _brace(P, c, 1.0 if i in (1, 2) else 0.8, low=hip)
        if not hip:
            P.R("head", y=7)
        back = (0.1 if hip else 0.15) - (0.03 if i == 2 else 0.0)
        hold_gun(P, c, aims[i], back=back, inward=0.0 if hip else 0.05, drop=0.21 if hip else 0.04)
    return _shot_keys(c, Ps[0], Ps[1], Ps[2], Ps[3], burst)


@kit.attack("b67_fire")  # shoulder the rifle and aim, settle, fire: the kick throws the muzzle up
def a_fire(c):
    return _fire(c, False)


@kit.attack("b67_burst")  # shouldered automatic: three kicks
def a_burst(c):
    return _fire(c, True)


@kit.attack("b67_hipfire")  # braced low, a burst from the hip
def a_hipfire(c):
    return _fire(c, True, hip=True, total=-25.0)


@kit.attack("b67_flame")  # flamethrower: braced, the jet roars out, a step into it
def a_flame(c):
    Ps = [Pose(c) for _ in range(3)]
    for i, P in enumerate(Ps):
        _turn(P, c, -25, x=2 + 4 * (i > 0))
        _brace(P, c, 1.0, low=True)
        if i:
            P.R("hips", tr=(0, -0.03, 0))
        hold_gun(P, c, (0, -1, 0.05 - 0.04 * (i > 0)), back=0.1 + 0.02 * (i > 0), inward=0.0, drop=0.2)
    return std_keys(c, Ps[0], Ps[1], Ps[2], follow_t=0.78)


@kit.attack("b67_bayonet")  # bayonet: rifle drawn back at the hip, lunge and drive the point home
def a_bayonet(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    kit.coil(P0, c, 0.8)
    kit.lunge(P1, c, 1.0, reach=1.1, twist=0.5)
    kit.lunge(P2, c, 0.9, reach=1.1, twist=0.5)
    hold_gun(P0, c, (0.05, -1, 0.12), back=0.03, inward=0.02, drop=0.17)
    hold_gun(P1, c, (0.0, -1, 0.0), back=0.2, inward=0.04, drop=0.1)
    hold_gun(P2, c, (0.0, -1, -0.06), back=0.19, inward=0.04, drop=0.12)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_sweep")  # mine detector: swept out to the right, then across to the left
def a_sweep(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    kit.coil(P0, c, 0.4)
    kit.lunge(P1, c, 0.5, reach=0.6, twist=0.6)
    kit.lunge(P2, c, 0.45, reach=0.6, twist=0.6)
    hold_gun(P0, c, (-0.55, -0.7, -0.45), back=0.05, inward=0.03, drop=0.17)
    hold_gun(P1, c, (0.55, -0.7, -0.5), back=0.08, inward=0.06, drop=0.17)
    hold_gun(P2, c, (0.6, -0.65, -0.5), back=0.08, inward=0.06, drop=0.17)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_pistol")  # sidearm: turn side-on, arm out, aim, fire (the wrist flips up)
def a_pistol(c):
    Ps = [Pose(c) for _ in range(4)]
    for i, P in enumerate(Ps):
        _turn(P, c, -25)
        _brace(P, c, 0.7)
        up = 0.3 if i == 2 else 0.03
        P.arm("R", wrist=(0.0, -0.27, 0.06 + (0.02 if i == 2 else 0)), aim=(0.0, -1, up), pole=(1, 0.2, -0.5))
    kit.off_arm(c, Ps[0], Ps[2], Ps[3])
    return _shot_keys(c, Ps[0], Ps[1], Ps[2], Ps[3])


@kit.attack("b67_flare")  # Very pistol: raised high, fired into the sky, the flare climbs away
def a_flare(c):
    Ps = [Pose(c) for _ in range(4)]
    for i, P in enumerate(Ps):
        P.R("spine", x=-6, z=-8)
        P.R("head", x=-16)
        P.arm("R", wrist=(0.0, -0.13, 0.25 + (0.02 if i == 2 else 0)), aim=(0, -0.5, 0.9 if i != 2 else 1.0),
              pole=(1, 0.3, -0.3))
        if c["mode"] == "foot":
            P.R("hips", tr=(0, 0.01, -0.01))
    kit.off_arm(c, Ps[0], Ps[2], Ps[3])
    keys = _shot_keys(c, Ps[0], Ps[1], Ps[2], Ps[3])
    return {"keys": keys, "fly": (IMPACT, 0.4, 1.6, 1.2)}


@kit.attack("b67_tap")  # telegraph: hand lifted, then the key hammered down, leaning in
def a_tap(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", dw=(0.0, 0.03, 0.1), turn=(-30, 0, 0))
    P0.R("spine", x=-4); P0.R("head", x=-4)
    P1.arm("R", dw=(0.03, -0.01, -0.012), turn=(10, 0, 0))
    P1.R("spine", x=9); P1.R("head", x=10)
    P2.arm("R", dw=(0.03, -0.01, 0.0))
    P2.R("spine", x=7); P2.R("head", x=6)
    for P in (P0, P1, P2):
        P.arm("L", dw=(0, 0, 0.02 if P is P0 else -0.01))
    if c["mode"] == "foot":
        P1.R("hips", tr=(0, 0, -0.02)); P1.R("thigh.L", x=-8); P1.R("shin.L", x=16)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_call")  # radio / phone: handset to the ear, then the arm flung out to call the strike
def a_call(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    kit.coil(P0, c, 0.4)
    P0.arm("R", wrist=(-0.06, -0.02, 0.2), aim=(0.0, 0.2, 1), pole=(1, 0.3, -0.2))
    P0.R("head", z=-12, y=-6)
    kit.lunge(P1, c, 0.6, twist=0.6)
    kit.lunge(P2, c, 0.55, twist=0.6)
    P1.arm("R", wrist=(0.02, -0.27, 0.07), aim=(0.0, -1, 0.2), pole=(1, 0.3, -0.3))
    P2.arm("R", wrist=(0.02, -0.26, 0.05), aim=(0.0, -1, 0.15), pole=(1, 0.3, -0.3))
    kit.off_arm(c, P0, P1, P2)
    return std_keys(c, P0, P1, P2, follow_t=0.72)


@kit.attack("b67_semaphore")  # flags: both raised high, then snapped down and out to the sides
def a_semaphore(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, wrist=(0.06, -0.02, 0.27), aim=(-0.1, -0.2, 1), pole=(1, 0.3, 0))
        P1.arm(s, wrist=(0.2, -0.14, -0.08), aim=(-0.7, -0.4, -0.55), pole=(1, 0.3, 0))
        P2.arm(s, wrist=(0.2, -0.13, -0.06), aim=(-0.7, -0.4, -0.5), pole=(1, 0.3, 0))
    P0.R("spine", x=-6); P0.R("head", x=-10)
    P1.R("spine", x=8); P1.R("head", x=4)
    P2.R("spine", x=6)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0, 0.012))
        P1.R("hips", tr=(0, 0, -0.03))
        for s in "RL":
            P1.R("thigh." + s, x=-10); P1.R("shin." + s, x=20)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_aid")  # medic: reach into the bag, then bend and press the dressing forward
def a_aid(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    kit.coil(P0, c, 0.4)
    P0.R("spine", x=8, z=26); P0.R("head", x=10, z=-10)
    P0.arm("R", wrist=(-0.2, -0.1, -0.2), pole=(1, 0.3, -0.3))
    kit.lunge(P1, c, 0.7, reach=0.7, twist=0.3)
    kit.lunge(P2, c, 0.65, reach=0.7, twist=0.3)
    for P, z in ((P1, -0.12), (P2, -0.13)):
        P.R("spine", x=14)
        P.arm("R", wrist=(0.0, -0.25, z), aim=(0, -1, -0.3), pole=(1, 0.3, -0.4))
        P.arm("L", wrist=(-0.06, -0.22, z + 0.02), pole=(1, 0.3, -0.4))
    return std_keys(c, P0, P1, P2, follow_t=0.74)


@kit.attack("b67_lanyard")  # gun crew: lean in on the lanyard, yank it as the gun fires, flinch away
def a_lanyard(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.R("spine", x=10, z=-8); P0.R("head", x=6)
    P0.arm("R", wrist=(0.02, -0.2, -0.12), pole=(1, 0.3, -0.4))
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, -0.01, -0.02)); P0.R("thigh.L", x=-14); P0.R("shin.L", x=20)
    for P, w in ((P1, 1.0), (P2, 0.85)):
        P.R("spine", x=-9 * w, z=14 * w); P.R("head", x=8 * w, z=20 * w)
        P.arm("R", wrist=(0.08, 0.1, -0.12), pole=(1, 0.4, -0.2))
        P.arm("L", wrist=(-0.07, 0.0, 0.18), pole=(1, 0.3, 0.3))
        if c["mode"] == "foot":
            P.R("hips", tr=(0, 0.03 * w, -0.02 * w)); P.R("thigh.R", x=12 * w); P.R("shin.R", x=18 * w)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_drop")  # mortar loader: bomb raised over the tube, dropped in, duck with ears covered
def a_drop(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, wrist=(-0.06, -0.2, 0.1), pole=(1, 0.3, -0.3))
        P1.arm(s, wrist=(-0.05, -0.0, 0.17), pole=(1, 0.3, 0.3))
        P2.arm(s, wrist=(-0.05, -0.0, 0.17), pole=(1, 0.3, 0.3))
    P0.R("spine", x=6); P0.R("head", x=8)
    for P, w in ((P1, 1.0), (P2, 0.9)):
        P.R("spine", x=26 * w); P.R("head", x=16 * w)
        if c["mode"] == "foot":
            P.R("hips", tr=(0, 0.02 * w, -0.07 * w))
            for s in "RL":
                P.R("thigh." + s, x=-30 * w); P.R("shin." + s, x=55 * w)
    return std_keys(c, P0, P1, P2)


@kit.attack("b67_spot")  # observer: binoculars to the eyes, then lowered and the target pointed out
def a_spot(c):
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("L", wrist=(-0.12, -0.16, 0.2), pole=(1, 0.0, -0.6))
    P0.arm("R", wrist=(-0.08, -0.16, 0.18), pole=(1, 0.0, -0.6))
    P0.R("spine", x=-3); P0.R("head", x=-4)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.01, 0.0))
    kit.lunge(P1, c, 0.6, twist=0.5)
    kit.lunge(P2, c, 0.55, twist=0.5)
    for P in (P1, P2):
        P.arm("R", wrist=(0.03, -0.27, 0.08), pole=(1, 0.3, -0.3))
        P.arm("L", wrist=(-0.0, -0.1, -0.05), pole=(1, 0.3, -0.3))
    return std_keys(c, P0, P1, P2, follow_t=0.72)


@kit.attack("b67_grip")  # MG gunner on the grips: settle in, then the gun hammers through the burst
def a_grip(c):
    P0, P1, P2, P3 = Pose(c), Pose(c), Pose(c), Pose(c)
    for P, (sx, dy, dz, hy) in ((P0, (6, -0.01, -0.005, 0.0)), (P1, (8, -0.012, -0.008, -0.004)),
                                (P2, (3, 0.018, 0.01, 0.012)), (P3, (5, 0.0, 0.0, 0.004))):
        P.R("spine", x=sx); P.R("head", x=-sx * 0.6)
        P.R("hips", tr=(0, hy, 0))
        for sd in "RL":
            P.arm(sd, dw=(0, dy, dz))
    return _shot_keys(c, P0, P1, P2, P3, burst=True)


kit.ATTACK_FROM_GEAR[:0] = [
    ("b67_flamer", "b67_flame"), ("b67_detector", "b67_sweep"), ("b67_bangalore", "b67_bayonet"),
    ("b67_rifle", "b67_fire"), ("b67_pistol", "b67_pistol"), ("b67_key", "b67_tap"),
    ("b67_handset", "b67_call"), ("b67_flags", "b67_semaphore"), ("b67_binoculars", "b67_spot"),
    ("b67_megaphone", "horn"), ("b67_wrench", "swing"), ("b67_machete", "swing"), ("b67_grenade", "throw"),
    ("b67_satchel", "throw"), ("b67_cane", "command"), ("b67_rod", "thrust"), ("b67_shell", "b67_drop"),
    ("b67_medbag", "b67_aid"), ("b67_ammo_box", "b67_lanyard"),
]


# ---- machines ---------------------------------------------------------------------------
HUMAN_KEYS = {"skin", "hair", "beard", "beard_style", "torso", "torso_hi", "torso_detail", "torso_trim", "kilt",
              "hem", "skirt_bottom", "feet", "belt", "buckle", "trousers", "thigh", "shin", "boots", "sleeve",
              "forearm", "hands", "helmet", "helmet_color", "helmet_trim", "badge", "badge_color", "leg_wraps",
              "hair_under", "webbing", "pouch", "net", "red_cross", "cap_band", "gun_wood", "gun_metal", "collar",
              "strap", "goggles", "visor", "moustache", "beard_color", "foot_skin", "torso_trim", "armbands",
              "helmet_band", "pack", "canteen", "hat_pinned", "badge"}


def crew_member(k, u, spec, at, prefix, parent="root", aboard=True, mounted=False, z=0.0, heading=0.0):
    cu = {n: v for n, v in u.items() if n in HUMAN_KEYS}
    cu.update(spec)
    if aboard:
        cu["_aboard"] = True
    M = T((at[0], at[1], z)) @ euler((0, 0, heading))
    kit.humanoid(cu, k, M0=M, prefix=prefix, parent=parent, mounted=mounted)
    return cu


def wheel(k, c, r, w, bone, style="disc", tyre="b67_rubber", hub="b67_steel_dark", side=1, spokes=8, wood="wood"):
    c = V(c)
    ax = V((1, 0, 0))
    if style == "spoked":  # artillery / wagon wheel
        k.ring(c, ax, r * 0.9, 16, (2 * math.pi * r * 0.9 / 16 * 1.12, r * 0.16, w), wood, bone)
        k.ring(c, ax, r * 0.99, 16, (2 * math.pi * r / 16 * 1.12, r * 0.05, w * 1.05), hub, bone)
        R = kit.frame(ax)
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            o = (R @ V((math.cos(a), math.sin(a), 0, 0))).to_3d()
            k.cyl(c + o * r * 0.12, c + o * r * 0.84, r * 0.05, r * 0.04, 4, wood, bone)
        k.cyl(c - ax * w * 0.8, c + ax * w * 0.8, r * 0.16, r * 0.16, 8, hub, bone)
        return
    k.cyl(c - ax * w / 2, c + ax * w / 2, r, r, 10, tyre, bone)
    k.cyl(c + ax * side * w / 2, c + ax * side * (w / 2 + 0.006), r * 0.62, r * 0.6, 8, hub, bone)
    if style == "road":
        k.cyl(c + ax * side * (w / 2 + 0.006), c + ax * side * (w / 2 + 0.016), r * 0.2, r * 0.18, 6, "b67_gunmetal", bone)
    else:
        k.cyl(c + ax * side * (w / 2 + 0.006), c + ax * side * (w / 2 + 0.014), r * 0.25, r * 0.22, 6, tyre, bone)
        for i in range(4):
            a = math.pi / 2 * i + 0.4
            k.stud(c + ax * side * (w / 2 + 0.008) + V((0, math.cos(a), math.sin(a))) * r * 0.4, r * 0.06, "b67_gunmetal", bone)


def markings(k, u, centre, normal, size, bone, up=(0, 0, 1)):
    m = u.get("marking")
    if not m:
        return
    c, n = V(centre), _n(normal)
    if m == "cross":
        iron_cross(k, c, n, size * 0.6, bone, up=up)
    elif m == "star":  # Allied white star (in a ring)
        star(k, c, n, size, u.get("marking_color", "b67_us_star"), bone, up=up)
        if u.get("marking_ring", True):
            k.ring(c - n * 0.002, n, size * 1.12, 12, (size * 0.6, size * 0.12, 0.006), u.get("marking_color", "b67_us_star"), bone)
    elif m == "red_star":
        star(k, c, n, size, "b67_star_red", bone, up=up)
    elif m == "roundel":
        roundel(k, c, n, size, bone)
    elif m == "number":
        for i in range(3):
            k.box(None, (size * 0.3, size * 0.9, 0.006), u.get("marking_color", "white"), bone,
                  mat=basis_mat(_perp_up(n, up).cross(n), _perp_up(n, up), n, c + _perp_up(n, up).cross(n) * (i - 1) * size * 0.45))
    elif m == "kpa":  # red star on a white disc
        k.cyl(c - n * 0.003, c + n * 0.003, size, size, 10, "white", bone)
        star(k, c + n * 0.004, n, size * 0.8, "b67_star_red", bone, up=up)


def tracks(k, u, L, W, wr, tw, n, bone, y0=None, y1=None):
    """Both track runs + road wheels (bones), return wheel bone names."""
    tc = u.get("track_color", "b67_rubber")
    y0 = -L / 2 if y0 is None else y0
    y1 = L / 2 if y1 is None else y1
    ln = y1 - y0
    ym = (y0 + y1) / 2
    th = 2 * wr + 0.03
    names = []
    for sx, s in ((1, "L"), (-1, "R")):
        x = sx * (W / 2 - tw / 2)
        k.box((x, ym, 0.012), (tw, ln * 0.84, 0.024), tc, bone)                                  # ground run
        k.box((x, ym, th - 0.012), (tw, ln * 0.98, 0.024), tc, bone)                             # top run
        k.box((x, y0 + ln * 0.05, th * 0.48), (tw, 0.03, th * 0.8), tc, bone, rot=(32, 0, 0))   # front slope
        k.box((x, y1 - ln * 0.05, th * 0.48), (tw, 0.03, th * 0.8), tc, bone, rot=(-32, 0, 0))
        for i in range(int(ln / 0.06)):
            k.box((x, y0 + 0.06 + i * 0.06, th + 0.002), (tw * 1.02, 0.014, 0.012), shade(tc) if tc != "b67_rubber" else "b67_gunmetal", bone)
        for i in range(n):
            y = y0 + ln * (0.12 + 0.76 * i / max(1, n - 1))
            nm = f"wheel.{s}{i}"
            c = V((x, y, wr + 0.012))
            k.bone(nm, c, c + V((sx * 0.05, 0, 0)), bone)
            wheel(k, c, wr, tw * 0.7, nm, "road", tyre="b67_rubber", hub=u.get("wheel_hub", u.get("body", "b67_od")), side=sx)
            names.append(nm)
        for y in (y0 + ln * 0.03, y1 - ln * 0.03):  # sprocket / idler
            k.cyl(V((x - tw * 0.4, y, th * 0.55)), V((x + tw * 0.4, y, th * 0.55)), wr * 0.75, wr * 0.75, 8, "b67_gunmetal", bone)
    return names


def _gun_barrel(k, u, base, d, length, r, bone, brake=False, mantlet=None, col=None):
    col = col or u.get("gun_color", u.get("body", "b67_od"))
    base, d = V(base), _n(d)
    k.cyl(base, base + d * length, r * 1.25, r, 8, col, bone)
    end = base + d * length
    if brake:
        k.cyl(end - d * 0.01, end + d * 0.06, r * 1.7, r * 1.7, 8, col, bone)
        k.cyl(end + d * 0.015, end + d * 0.035, r * 1.9, r * 1.9, 8, "black", bone)
        end = end + d * 0.06
    elif u.get("muzzle_ring", True):
        k.cyl(end - d * 0.02, end + d * 0.005, r * 1.35, r * 1.35, 8, col, bone)
    return end


def _vehicle_flash(k, u, muzzle, d, bone, size=0.08, name="flash"):
    av._glow_flash(k, muzzle, d, name, bone, size=size)


def b67_tracked(u):
    """Tracked AFV. u keys: L, W, H (superstructure), wr (road wheel r), n_wheels, body, body2 (camo
    patches), turret: {y, size (w, l, h), shape box|cast|round, gun (length), gun_r, brake, mantlet,
    cupola, gun_z} or None; open_top (carrier / SPG compartment), casemate {y, size, gun...} (SPG /
    AVRE petard), halftrack (front wheels), skirts, glacis, fender, exhaust, wading, fascine,
    stowage, marking (cross|star|red_star|number), crew [{spec, at:(x,y), on:"hull"|"turret"}]."""
    sc = u.get("scale", 1.0)
    k = kit.Kit(sc)
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    L, W, H = u.get("L", 1.3), u.get("W", 0.74), u.get("H", 0.2)
    wr, tw = u.get("wr", 0.07), u.get("tw", 0.14)
    col, col2 = u.get("body", "b67_od"), u.get("body2")
    th = 2 * wr + 0.03
    zt = th + 0.005
    hz = zt + H / 2
    k.bone("hull", (0, 0, hz), (0, -0.2, hz), "root")
    y0 = -L / 2
    if u.get("halftrack"):
        y0 = -L * 0.08
        fr = u.get("front_wr", 0.11)
        for sx, s in ((1, "L"), (-1, "R")):
            c = V((sx * (W / 2 - 0.05), -L * 0.36, fr))
            nm = "fwheel." + s
            k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
            wheel(k, c, fr, 0.07, nm, "disc", side=sx, hub=col)
            k.box((sx * (W / 2 - 0.05), -L * 0.36, fr * 2 + 0.02), (0.11, fr * 2.4, 0.02), col, "hull")
    wheels = tracks(k, u, L, W, wr, tw, u.get("n_wheels", 5), "hull", y0=y0, y1=L / 2)
    if u.get("halftrack"):
        wheels += ["fwheel.L", "fwheel.R"]
    # lower hull between the tracks + fenders
    k.box((0, 0, (0.05 + zt) / 2 + 0.02), (W - 2 * tw, L * 0.92, zt - 0.03), shade(col), "hull")
    k.box((0, 0, zt), (W + 0.02, L * 1.0, 0.02), col, "hull")
    # superstructure
    tp = u.get("taper", (0.9, 0.88))
    if u.get("open_top"):
        wall = 0.025
        for sx in (-1, 1):
            k.box((sx * (W / 2 - wall / 2), 0.0, hz), (wall, L * 0.9, H), col, "hull", taper=(1, 1))
        k.box((0, -L * 0.45 + 0.04, hz), (W, 0.03, H), col, "hull", rot=(-25, 0, 0))
        k.box((0, L * 0.45 - 0.01, hz), (W, 0.03, H), col, "hull")
        k.box((0, 0, zt + 0.02), (W - 0.05, L * 0.86, 0.02), "b67_gunmetal", "hull")
    else:
        k.chamfer((0, u.get("sup_y", 0.0), hz), (W * u.get("sup_w", 0.94), L * u.get("sup_l", 0.92), H), col, "hull",
                  bevel=0.18, taper=tp)
    if u.get("glacis", True) and not u.get("open_top"):
        k.box((0, -L * 0.47, zt + H * 0.25), (W * 0.9, 0.04, H * 0.75), col, "hull", rot=(-50, 0, 0))
    if u.get("hull_front"):  # driver's plate / visor / MG ball on the front
        k.box((W * 0.18, -L * 0.45, zt + H * 0.75), (0.1, 0.02, 0.035), "black", "hull")
        k.stud((-W * 0.18, -L * 0.455, zt + H * 0.6), 0.03, shade(col), "hull", n=(0, -1, 0))
    if col2:  # camo patches / whitewash wear
        for (x, y, sx_, sy_) in ((0.2, 0.2, 0.18, 0.22), (-0.22, -0.15, 0.2, 0.18), (0.05, -0.3, 0.16, 0.12)):
            k.box((x * W, y * L, hz + H / 2 + 0.002), (sx_ * W * 2, sy_ * L * 1.2, 0.006), col2, "hull", rot=(0, 0, 20))
        for sx in (-1, 1):
            k.box((sx * (W / 2 + 0.003), 0.15 * L * sx, hz), (0.006, L * 0.25, H * 0.6), col2, "hull")
    if u.get("skirts"):
        for sx in (-1, 1):
            k.box((sx * (W / 2 + 0.02), 0.03, th * 0.62), (0.012, L * 0.86, th * 0.62), u.get("skirt_color", col), "hull")
    if u.get("exhaust"):
        for sx in (-1, 1):
            k.cyl((sx * W * 0.25, L * 0.49, zt + 0.03), (sx * W * 0.25, L * 0.52, zt + 0.03), 0.03, 0.03, 6, "b67_gunmetal", "hull")
    if u.get("wading"):  # D-Day deep-wading trunks
        k.box((0, L * 0.5 + 0.06, hz + 0.12), (W * 0.7, 0.1, H + 0.32), col, "hull", taper=(0.9, 1))
        k.box((0, L * 0.5 + 0.06, hz + 0.29), (W * 0.72, 0.11, 0.02), shade(col), "hull")
    if u.get("stowage"):
        k.cyl((-W * 0.3, L * 0.38, hz + H / 2 + 0.035), (W * 0.3, L * 0.38, hz + H / 2 + 0.035), 0.04, 0.04, 8, u["stowage"], "hull")
        k.box((W * 0.3, L * 0.3, hz + H / 2 + 0.04), (0.1, 0.12, 0.07), "b67_od_dark", "hull")
    if u.get("fascine"):
        c = V((0, -L * 0.42, hz + H / 2 + 0.12))
        k.cyl(c - V((W * 0.48, 0, 0)), c + V((W * 0.48, 0, 0)), 0.14, 0.14, 10, "wood", "hull")
        for x in (-0.25, 0, 0.25):
            k.cyl(c + V((x * W - 0.012, 0, 0)), c + V((x * W + 0.012, 0, 0)), 0.145, 0.145, 10, "leather_dark", "hull")
    if u.get("dozer"):
        k.box((0, -L * 0.55, 0.13), (W * 1.05, 0.04, 0.24), col, "hull", rot=(-12, 0, 0))
        for sx in (-1, 1):
            k.beam((sx * W * 0.45, -L * 0.53, 0.12), (sx * W * 0.45, -L * 0.25, 0.1), 0.03, 0.04, shade(col), "hull")
    # markings on the hull sides
    for sx in (-1, 1):
        hw, t0 = (W / 2, 1.0) if u.get("open_top") else (W / 2 * u.get("sup_w", 0.94), tp[0])
        nx = _n((sx * H, 0, hw * (1 - t0)))
        markings(k, u, V((sx * hw * (1 + t0) / 2, 0.08 * L, hz)) + nx * 0.006, nx,
                 u.get("marking_size", 0.07), "hull")
    turret, gun, flash = None, None, None
    T_ = u.get("turret")
    if T_:
        tw_, tl, tht = T_.get("size", (0.42, 0.46, 0.16))
        ty = T_.get("y", 0.02)
        tz = hz + H / 2
        k.bone("turret", (0, ty, tz), (0, ty, tz + 0.15), "hull")
        turret = "turret"
        shape = T_.get("shape", "box")
        if shape == "round":
            k.cyl((0, ty, tz), (0, ty, tz + tht), tw_ / 2, tw_ / 2 * 0.86, 12, col, "turret")
        elif shape == "cast":
            k.chamfer((0, ty, tz + tht / 2), (tw_, tl, tht), col, "turret", bevel=0.4, taper=(0.82, 0.8))
        else:
            k.chamfer((0, ty, tz + tht / 2), (tw_, tl, tht), col, "turret", bevel=0.15, taper=T_.get("taper", (0.88, 0.85)))
        if T_.get("bustle"):
            k.chamfer((0, ty + tl * 0.55, tz + tht * 0.5), (tw_ * 0.8, tl * 0.35, tht * 0.75), col, "turret", bevel=0.2)
        if T_.get("cupola", True):
            k.cyl((tw_ * 0.18, ty + tl * 0.2, tz + tht), (tw_ * 0.18, ty + tl * 0.2, tz + tht + 0.045), 0.07, 0.065, 10, col, "turret")
            k.cyl((tw_ * 0.18, ty + tl * 0.2, tz + tht + 0.045), (tw_ * 0.18, ty + tl * 0.2, tz + tht + 0.055), 0.07, 0.07, 10, shade(col), "turret")
        if T_.get("skirt"):  # turret Schuerzen
            k.box((0, ty, tz + tht * 0.5), (tw_ * 1.12, tl * 1.15, tht * 0.8), u.get("skirt_color", col), "turret", taper=(0.97, 0.97))
        for sx in (-1, 1):
            markings(k, {**u, "marking": T_.get("marking", u.get("marking"))},
                     (sx * (tw_ / 2 * 0.92 + 0.003), ty + 0.02, tz + tht * 0.5), (sx, 0, 0), u.get("marking_size", 0.07) * 0.8, "turret")
        gz = tz + T_.get("gun_z", tht * 0.5)
        gy = ty - tl / 2
        k.bone("gun", (0, gy, gz), (0, gy - 0.15, gz), "turret")
        gun = "gun"
        m = T_.get("mantlet", (tw_ * 0.4, 0.06, tht * 0.6))
        k.chamfer((0, gy - m[1] / 2 + 0.01, gz), m, col, "gun", bevel=0.25)
        end = _gun_barrel(k, u, (0, gy, gz), (0, -1, 0), T_.get("gun", 0.5), T_.get("gun_r", 0.025), "gun",
                          brake=T_.get("brake"))
        if T_.get("coax"):
            k.cyl((tw_ * 0.12, gy - 0.02, gz), (tw_ * 0.12, gy - 0.08, gz), 0.01, 0.01, 5, "black", "gun")
        _vehicle_flash(k, u, end + V((0, -0.01, 0)), (0, -1, 0), "gun", size=0.06 + T_.get("gun_r", 0.025))
        flash = "flash"
    C = u.get("casemate")
    if C:  # fixed superstructure gun (SPG / petard): gun on the hull, no turret bone
        cw, cl, ch = C.get("size", (0.5, 0.5, 0.2))
        cy = C.get("y", 0.0)
        cz = hz + H / 2
        if C.get("open"):
            for sx in (-1, 1):
                k.box((sx * cw / 2, cy, cz + ch / 2), (0.02, cl, ch), col, "hull", taper=(1, 0.8))
            k.box((0, cy - cl / 2, cz + ch / 2), (cw, 0.02, ch), col, "hull", rot=(-15, 0, 0))
        else:
            k.chamfer((0, cy, cz + ch / 2), (cw, cl, ch), col, "hull", bevel=0.15, taper=(0.85, 0.85))
        gz = cz + C.get("gun_z", ch * 0.6)
        gy = cy - cl / 2
        k.bone("gun", (0, gy, gz), (0, gy - 0.15, gz), "hull")
        gun = "gun"
        k.chamfer((0, gy, gz), (0.12, 0.08, 0.1), col, "gun", bevel=0.25)
        end = _gun_barrel(k, u, (0, gy, gz), (0, -1, 0), C.get("gun", 0.45), C.get("gun_r", 0.025), "gun",
                          brake=C.get("brake"))
        _vehicle_flash(k, u, end + V((0, -0.01, 0)), (0, -1, 0), "gun", size=0.06 + C.get("gun_r", 0.025))
        flash = "flash"
    for c_, sz, rot, cc in u.get("extra_boxes", ()):
        k.box(c_, sz, cc or col, "hull", rot=rot)
    for p0, p1, rr, cc in u.get("extra_cyls", ()):
        k.cyl(p0, p1, rr, rr, 8, cc or col, "hull")
    if T_ and T_.get("open"):
        tw_, tl, tht = T_.get("size", (0.42, 0.46, 0.16))
        k.box((0, T_.get("y", 0.02), hz + H / 2 + tht + 0.001), (tw_ * 0.72, tl * 0.7, 0.006), "b67_gunmetal", "turret")
    for i, cm in enumerate(u.get("crew", [])):
        on = cm.get("on", "turret" if turret else "hull")
        x, y = cm.get("at", (0.1, 0.0))
        base = (hz + H / 2) if on == "hull" else (hz + H / 2 + (T_ or {}).get("size", (0, 0, 0.16))[2])
        crew_member(k, u, cm["spec"], (x, y), f"c{i + 1}_", parent=on, z=base - cm.get("depth", 0.45))
    av.tank(k, "hull", turret, gun, wheels, radius=wr, recoil=u.get("recoil", 0.07), flash=flash,
            phase=u.get("anim_phase", 0.0))
    if u.get("boss"):
        kit.boss_ring(k, {"boss_ring_scale": 2.2, **u})
    return k


def b67_wheeled(u):
    """Wheeled vehicle: armoured car, truck (cab + tilt), jeep, rocket truck, motorcycle combo.
    u: style car|truck|jeep|rocket|moto, L, W, wr, axles (y list), body, turret (as b67_tracked),
    crew [{spec, at, on, depth, mounted}], gun_mount {at:(x,y), style, ...} (pintle MG with a gunner
    humanoid instead: put the gunner in crew)."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    st = u.get("style", "car")
    L, W = u.get("L", 1.2), u.get("W", 0.62)
    wr = u.get("wr", 0.12)
    col = u.get("body", "b67_od")
    hz = wr + 0.12
    k.bone("hull", (0, 0, hz), (0, -0.2, hz), "root")
    axles = u.get("axles", (-L * 0.32, L * 0.32))
    wheels = []
    if st == "moto":
        for i, (x, y) in enumerate(((0.0, -0.32), (0.0, 0.26), (0.34, 0.12))):
            nm = f"wheel.{i}"
            c = V((x, y, wr))
            k.bone(nm, c, c + V((0.05, 0, 0)), "hull")
            wheel(k, c, wr, 0.05, nm, "disc", side=1, hub="b67_steel_dark")
            wheels.append(nm)
        k.beam((0, -0.3, 0.2), (0, 0.24, 0.24), 0.07, 0.1, col, "hull")                       # frame / tank
        k.chamfer((0, -0.08, 0.32), (0.1, 0.22, 0.09), col, "hull", bevel=0.3)                # fuel tank
        k.box((0, 0.1, 0.33), (0.1, 0.16, 0.03), "leather_dark", "hull")                       # saddle
        k.cyl((0, -0.34, 0.15), (0, -0.25, 0.42), 0.012, 0.012, 5, "b67_steel_dark", "hull")   # fork
        k.cyl((-0.14, -0.25, 0.44), (0.14, -0.25, 0.44), 0.01, 0.01, 5, "b67_steel_dark", "hull")  # bars
        k.box((0, -0.36, 0.3), (0.06, 0.04, 0.03), "b67_glass", "hull")
        k.chamfer((0.34, 0.08, 0.24), (0.24, 0.46, 0.16), col, "hull", bevel=0.35, taper=(0.9, 0.8))   # sidecar
        k.box((0.34, -0.2, 0.25), (0.18, 0.12, 0.1), col, "hull", taper=(0.6, 0.6), rot=(-20, 0, 0))
        k.cyl((0.0, 0.1, 0.12), (0.34, 0.1, 0.12), 0.015, 0.015, 5, "b67_steel_dark", "hull")
        k.cyl((0.06, 0.2, 0.14), (0.06, 0.38, 0.14), 0.02, 0.02, 6, "b67_gunmetal", "hull")   # exhaust
    else:
        for ai, y in enumerate(axles):
            for sx, s in ((1, "L"), (-1, "R")):
                nm = f"wheel.{s}{ai}"
                c = V((sx * (W / 2 - 0.02), y, wr))
                k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
                wheel(k, c, wr, u.get("tyre_w", 0.08), nm, "disc", side=sx, hub=col)
                wheels.append(nm)
        k.box((0, 0, wr + 0.02), (W * 0.5, L * 0.9, 0.06), "b67_gunmetal", "hull")          # chassis
        for y in axles:
            k.cyl((-W / 2 + 0.06, y, wr), (W / 2 - 0.06, y, wr), 0.02, 0.02, 5, "b67_gunmetal", "hull")
    if st == "car":  # armoured car: long bonnet, fighting compartment, turret
        k.chamfer((0, -L * 0.28, hz + 0.05), (W * 0.7, L * 0.42, 0.16), col, "hull", bevel=0.25, taper=(0.9, 0.9))
        k.box((0, -L * 0.48, hz + 0.04), (W * 0.62, 0.03, 0.12), "b67_gunmetal", "hull")        # radiator louvres
        k.chamfer((0, L * 0.12, hz + 0.1), (W * 0.92, L * 0.5, 0.26), col, "hull", bevel=0.18, taper=(0.9, 0.88))
        for sx in (-1, 1):
            k.box((sx * W * 0.47, -L * 0.03, wr + 0.1), (0.1, L * 0.95, 0.02), col, "hull")       # mudguards
            k.box((sx * W * 0.42, L * 0.1, hz + 0.08), (0.006, 0.08, 0.03), "black", "hull")
        top = hz + 0.23
    elif st in ("truck", "rocket"):
        k.chamfer((0, -L * 0.38, hz + 0.08), (W * 0.62, L * 0.22, 0.2), col, "hull", bevel=0.25, taper=(0.9, 0.85))  # bonnet
        k.box((0, -L * 0.49, hz + 0.06), (W * 0.5, 0.02, 0.16), "b67_gunmetal", "hull")
        k.chamfer((0, -L * 0.18, hz + 0.17), (W * 0.86, L * 0.2, 0.36), col, "hull", bevel=0.12)             # cab
        k.box((0, -L * 0.28, hz + 0.25), (W * 0.7, 0.012, 0.1), "b67_glass", "hull")
        for sx in (-1, 1):
            k.box((sx * W * 0.44, -L * 0.15, hz + 0.25), (0.006, 0.1, 0.09), "b67_glass", "hull")
            k.box((sx * W * 0.48, -L * 0.38, wr + 0.11), (0.1, 0.3, 0.02), col, "hull")
            k.cyl((sx * W * 0.2, -L * 0.5, hz + 0.1), (sx * W * 0.2, -L * 0.51, hz + 0.1), 0.03, 0.03, 8, "b67_glass", "hull")
        k.box((0, L * 0.2, hz + 0.0), (W, L * 0.6, 0.04), "wood", "hull")                                  # bed
        if st == "truck":
            for sx in (-1, 1):
                k.box((sx * W * 0.49, L * 0.2, hz + 0.08), (0.02, L * 0.6, 0.12), col, "hull")
            k.box((0, L * 0.5, hz + 0.08), (W, 0.02, 0.12), col, "hull")
            if u.get("tilt", True):
                tc = u.get("tilt_color", "b67_khaki")
                k.chamfer((0, L * 0.21, hz + 0.27), (W * 1.0, L * 0.58, 0.36), tc, "hull", bevel=0.35, taper=(0.98, 1))
                for y in (-0.1, 0.05, 0.2, 0.35):
                    k.box((0, L * y + L * 0.12, hz + 0.27), (W * 1.01, 0.012, 0.37), shade(tc), "hull")
            if u.get("cargo"):
                for i in range(3):
                    k.box((-0.1 + i * 0.1, L * 0.4, hz + 0.08), (0.08, 0.1, 0.08), u["cargo"], "hull")
        top = hz + 0.36
    elif st == "jeep":
        k.chamfer((0, -L * 0.3, hz + 0.05), (W * 0.84, L * 0.34, 0.12), col, "hull", bevel=0.2)            # bonnet
        k.box((0, -L * 0.48, hz + 0.03), (W * 0.62, 0.02, 0.1), "b67_gunmetal", "hull")
        for sx in (-1, 1):
            k.cyl((sx * W * 0.25, -L * 0.48, hz + 0.06), (sx * W * 0.25, -L * 0.5, hz + 0.06), 0.03, 0.03, 8, "b67_glass", "hull")
        k.box((0, L * 0.1, hz + 0.0), (W, L * 0.65, 0.12), col, "hull")                                   # tub
        k.box((0, -L * 0.12, hz + 0.15), (W * 0.9, 0.02, 0.16), u.get("windscreen", "b67_gunmetal"), "hull", rot=(10, 0, 0))
        for sx in (-1, 1):
            k.box((sx * W * 0.47, -L * 0.3, wr + 0.08), (0.1, L * 0.3, 0.015), col, "hull")
        k.cyl((W * 0.3, L * 0.45, hz + 0.05), (W * 0.3, L * 0.45, hz + 0.2), 0.06, 0.06, 8, "b67_rubber", "hull")  # spare
        top = hz + 0.06
    else:
        top = hz + 0.1
    if st == "rocket":  # Katyusha rails on a pivoting frame (turret = traverse, gun = elevation)
        k.bone("turret", (0, L * 0.18, hz + 0.04), (0, L * 0.18, hz + 0.15), "hull")
        k.box((0, L * 0.18, hz + 0.06), (0.3, 0.3, 0.06), "b67_gunmetal", "turret")
        piv = V((0, L * 0.42, hz + 0.12))
        k.bone("gun", piv, piv + V((0, -0.15, 0)), "turret")
        d = _n((0, -1, 0.42))
        upv = _perp_up(d)
        for sx in (-1, 1):
            k.beam(piv + V((sx * 0.08, 0, -0.04)), piv + V((sx * 0.08, 0.0, 0.08)), 0.03, 0.03, "b67_gunmetal", "turret")
        for i in range(8):
            x = -0.21 + i * 0.06
            a = piv + V((x, 0.0, 0.0))
            k.beam(a, a + d * 0.75, 0.02, 0.012, "b67_gunmetal", "gun", up=upv)
            if i % 2 == 0:
                k.cyl(a + d * 0.2 + upv * 0.03, a + d * 0.62 + upv * 0.03, 0.022, 0.022, 6, u.get("rocket_color", "b67_sov_green_dark"), "gun")
                k.cyl(a + d * 0.62 + upv * 0.03, a + d * 0.68 + upv * 0.03, 0.022, 0.0, 6, "b67_steel_dark", "gun")
        k.box(piv + d * 0.38 - upv * 0.02, (0.5, 0.5, 0.012), "b67_gunmetal", "gun",
              rot=(math.degrees(math.atan2(0.42, 1)), 0, 0))
        k.box((0, L * 0.5, hz + 0.18), (W, 0.03, 0.3), "b67_od_dark", "hull")    # cover
        _vehicle_flash(k, u, piv + d * 0.8 + upv * 0.03, d, "gun", size=0.1)
        turret, gun, flash = "turret", "gun", "flash"
    else:
        turret, gun, flash = None, None, None
    T_ = u.get("turret")
    if T_ and st != "rocket":
        tw_, tl, tht = T_.get("size", (0.34, 0.34, 0.14))
        ty = T_.get("y", L * 0.1)
        k.bone("turret", (0, ty, top), (0, ty, top + 0.15), "hull")
        if T_.get("shape") == "round":
            k.cyl((0, ty, top), (0, ty, top + tht), tw_ / 2, tw_ / 2 * 0.85, 10, col, "turret")
        else:
            k.chamfer((0, ty, top + tht / 2), (tw_, tl, tht), col, "turret", bevel=0.2, taper=(0.85, 0.85))
        gz, gy = top + tht * 0.5, ty - tl / 2
        k.bone("gun", (0, gy, gz), (0, gy - 0.15, gz), "turret")
        k.chamfer((0, gy, gz), (0.08, 0.06, 0.07), col, "gun", bevel=0.25)
        end = _gun_barrel(k, u, (0, gy, gz), (0, -1, 0), T_.get("gun", 0.3), T_.get("gun_r", 0.016), "gun",
                          col="b67_gunmetal" if T_.get("mg") else None)
        if T_.get("mg"):  # Vickers water jacket
            k.cyl((0, gy - 0.02, gz), (0, gy - 0.2, gz), 0.03, 0.03, 8, shade(col), "gun")
        _vehicle_flash(k, u, end + V((0, -0.01, 0)), (0, -1, 0), "gun", size=0.06)
        turret, gun, flash = "turret", "gun", "flash"
    for sx in (-1, 1):
        markings(k, u, (sx * (W * 0.47), u.get("marking_y", L * 0.12), hz + 0.12), (sx, 0, 0), u.get("marking_size", 0.07), "hull")
    if u.get("bonnet_star"):
        markings(k, u, (0, -L * 0.3, hz + 0.13), (0, 0, 1), 0.06, "hull", up=(0, -1, 0))
    for i, cm in enumerate(u.get("crew", [])):
        x, y = cm.get("at", (0.0, 0.0))
        parent = cm.get("on", "hull")
        crew_member(k, u, cm["spec"], (x, y), f"c{i + 1}_", parent=parent, z=cm.get("z", hz) - cm.get("depth", 0.3),
                    mounted=cm.get("mounted", False))
    burst = u.get("burst")
    av.tank(k, "hull", turret, gun, wheels, radius=wr, recoil=u.get("recoil", 0.04),
            flash=None if burst else flash, phase=u.get("anim_phase", 0.0))
    if burst and flash:
        k.parts.append({"kind": "b67_flash", "prefix": k.prefix, "flash": flash, "shots": SHOTS["burst"]})
    return k


def b67_gun(u):
    """Crew-served gun with its crew on foot. u: gun = field|at|aa|howitzer|mortar|heavy_mortar|nebel|
    maxim|tripod|flak; gun_color, wheel_r, elev (deg), crew [{spec, at:(x,y), heading}], shield."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    g = u.get("gun", "field")
    col = u.get("gun_color", "b67_od")
    tube = u.get("tube_color", col)
    r = u.get("wheel_r", {"field": 0.26, "at": 0.16, "howitzer": 0.2, "heavy_mortar": 0.15, "nebel": 0.17,
                          "maxim": 0.1, "aa": 0.12, "flak": 0.0}.get(g, 0.0))
    elev = u.get("elev", {"aa": 40, "flak": 55, "mortar": 55, "heavy_mortar": 50, "nebel": 30, "howitzer": 12,
                          "field": 4, "at": 2}.get(g, 0))
    axle = V((0, u.get("axle_y", 0.0), max(r, 0.08)))
    k.bone("carriage", axle, axle + V((0, -0.15, 0)), "root")
    wheels = []
    if r > 0 and g != "aa":
        ws = u.get("wheel_style", "spoked" if g == "field" else "disc")
        span = {"field": 0.27, "at": 0.24, "howitzer": 0.24, "heavy_mortar": 0.2, "nebel": 0.22, "maxim": 0.12}.get(g, 0.24)
        for sx, s in ((1, "L"), (-1, "R")):
            c = axle + V((sx * span, 0, 0))
            nm = "wheel." + s
            k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "carriage")
            wheel(k, c, r, 0.045 if ws == "spoked" else 0.06, nm, ws, side=sx, hub=col if ws != "spoked" else "b67_gunmetal",
                  wood=u.get("wheel_wood", "wood"))
            wheels.append(nm)
        k.cyl(axle - V((span, 0, 0)), axle + V((span, 0, 0)), 0.02, 0.02, 6, "b67_gunmetal", "carriage")
    d = _n((0, -math.cos(math.radians(elev)), math.sin(math.radians(elev))))
    if g == "field":  # Napoleon: bronze tube on a wooden trail carriage
        for sx in (-1, 1):
            k.beam(axle + V((sx * 0.06, -0.05, 0.04)), V((sx * 0.03, 0.62, 0.04)), 0.04, 0.06, "wood", "carriage", up=(0, 0, 1))
        k.box(V((0, 0.62, 0.05)), (0.1, 0.06, 0.06), "b67_gunmetal", "carriage")
        piv = axle + V((0, -0.02, 0.1))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.cyl(piv + d * -0.22, piv + d * 0.55, 0.07, 0.05, 10, tube, "barrel")
        k.cyl(piv + d * -0.24, piv + d * -0.22, 0.06, 0.07, 10, tube, "barrel")
        k.ico(piv + d * -0.27, 0.035, tube, "barrel")
        k.cyl(piv + d * 0.5, piv + d * 0.56, 0.058, 0.058, 10, tube, "barrel")
        k.cyl(piv - V((0.09, 0, 0)), piv + V((0.09, 0, 0)), 0.025, 0.025, 6, tube, "barrel")
        muz, fsize, rec = piv + d * 0.57, 0.12, 0.1
        k.box(V((0.1, 0.4, 0.1)), (0.06, 0.08, 0.06), "wood_dark", "carriage")
    elif g in ("at", "howitzer", "heavy_mortar"):
        for sx in (-1, 1):  # split trails
            k.beam(axle + V((sx * 0.05, 0.02, -0.02)), V((sx * 0.22, 0.6, 0.03)), 0.04, 0.05, col, "carriage")
            k.box(V((sx * 0.22, 0.62, 0.03)), (0.06, 0.05, 0.05), "b67_gunmetal", "carriage")
        k.chamfer(axle + V((0, -0.02, 0.07)), (0.16, 0.24, 0.08), col, "carriage", bevel=0.25)
        if u.get("shield", g == "at"):
            k.box(axle + V((0, -0.1, 0.2)), (0.46, 0.02, 0.3), col, "carriage", taper=(0.9, 1), rot=(8, 0, 0))
            k.box(axle + V((0, -0.11, 0.06)), (0.32, 0.02, 0.09), col, "carriage")
        piv = axle + V((0, -0.0, 0.14 if g != "heavy_mortar" else 0.1))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        ln = {"at": 0.62, "howitzer": 0.45, "heavy_mortar": 0.55}[g]
        rad = {"at": 0.02, "howitzer": 0.035, "heavy_mortar": 0.05}[g]
        k.chamfer(piv, (0.1, 0.26, 0.08), col, "barrel", bevel=0.25,
                  rot=(math.degrees(math.atan2(d.z, -d.y)), 0, 0))
        k.cyl(piv - d * 0.12, piv + d * ln, rad * 1.3, rad, 8, tube, "barrel")
        end = piv + d * ln
        if g == "at" and u.get("brake", True):
            k.cyl(end, end + d * 0.05, rad * 1.8, rad * 1.8, 8, tube, "barrel")
            end = end + d * 0.05
        if g == "heavy_mortar":
            k.cyl(piv - d * 0.2, piv - d * 0.12, 0.09, 0.09, 10, "b67_gunmetal", "barrel")
        muz, fsize, rec = end, 0.08 + rad, 0.07
    elif g == "aa":  # Bofors: cruciform platform, seats, long barrel with flash-hider
        k.chamfer(axle + V((0, 0, -0.02)), (0.5, 0.5, 0.06), col, "carriage", bevel=0.2)
        for a in (0, 90, 180, 270):
            o = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            k.beam(axle + o * 0.2 + V((0, 0, -0.04)), axle + o * 0.55 + V((0, 0, -0.07)), 0.05, 0.04, col, "carriage")
            k.cyl(axle + o * 0.55 + V((0, 0, -0.07)), axle + o * 0.55 + V((0, 0, -0.1)), 0.04, 0.04, 6, "b67_gunmetal", "carriage")
        for sx in (-1, 1):  # wheels at rest beside the platform (not turning: static)
            k.cyl(axle + V((sx * 0.33, 0.25, 0.0)), axle + V((sx * 0.39, 0.25, 0.0)), 0.11, 0.11, 10, "b67_rubber", "carriage")
            k.box(axle + V((sx * 0.13, 0.0, 0.16)), (0.03, 0.18, 0.2), col, "carriage", taper=(1, 0.7))
            k.box(axle + V((sx * 0.22, 0.12, 0.13)), (0.09, 0.08, 0.02), "black", "carriage")
        piv = axle + V((0, 0.02, 0.24))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.chamfer(piv, (0.14, 0.24, 0.12), col, "barrel", bevel=0.2, rot=(math.degrees(math.atan2(d.z, -d.y)), 0, 0))
        k.cyl(piv + d * 0.08, piv + d * 0.72, 0.022, 0.018, 8, "b67_gunmetal", "barrel")
        k.cyl(piv + d * 0.7, piv + d * 0.8, 0.03, 0.03, 8, "b67_gunmetal", "barrel")
        k.box(piv + d * 0.0 + V((0, 0, 0.09)), (0.1, 0.08, 0.1), "b67_brass", "barrel")   # clip of rounds
        muz, fsize, rec = piv + d * 0.8, 0.09, 0.08
    elif g == "flak":  # pedestal AA gun
        k.cyl(axle + V((0, 0, -0.08)), axle + V((0, 0, 0.0)), 0.3, 0.28, 10, col, "carriage")
        k.cyl(axle, axle + V((0, 0, 0.25)), 0.08, 0.06, 8, col, "carriage")
        piv = axle + V((0, 0, 0.3))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.chamfer(piv, (0.14, 0.2, 0.12), col, "barrel", bevel=0.2, rot=(math.degrees(math.atan2(d.z, -d.y)), 0, 0))
        k.cyl(piv - d * 0.12, piv + d * 0.7, 0.03, 0.022, 8, "b67_gunmetal", "barrel")
        k.box(piv + V((0, 0.05, -0.05)), (0.3, 0.02, 0.16), col, "barrel")
        muz, fsize, rec = piv + d * 0.72, 0.09, 0.08
    elif g == "mortar":
        k.cyl(axle + V((0, 0.12, -0.06)), axle + V((0, 0.12, -0.04)), 0.12, 0.12, 8, "b67_gunmetal", "carriage")
        piv = axle + V((0, 0.12, -0.03))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.cyl(piv, piv + d * 0.55, 0.04, 0.036, 8, tube, "barrel")
        k.cyl(piv + d * 0.53, piv + d * 0.56, 0.044, 0.044, 8, tube, "barrel")
        bp = piv + d * 0.32
        for sx in (-1, 1):
            k.cyl(bp, V((sx * 0.14, bp.y - 0.1, axle.z - 0.07)), 0.012, 0.01, 5, "b67_gunmetal", "carriage")
        k.cyl(bp - V((0.07, 0, 0)), bp + V((0.07, 0, 0)), 0.012, 0.012, 5, "b67_gunmetal", "carriage")
        muz, fsize, rec = piv + d * 0.57, 0.08, 0.05
    elif g == "nebel":  # six-barrel rocket launcher
        for sx in (-1, 1):
            k.beam(axle + V((sx * 0.04, 0.02, -0.02)), V((sx * 0.12, 0.5, 0.02)), 0.035, 0.04, col, "carriage")
        piv = axle + V((0, 0.0, 0.14))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        for i in range(6):
            a = math.radians(60 * i + 30)
            o = V((math.cos(a) * 0.075, 0, math.sin(a) * 0.075))
            o = V((o.x, -o.z * d.z, o.z * (-d.y)))
            k.cyl(piv + o - d * 0.18, piv + o + d * 0.32, 0.034, 0.034, 8, tube, "barrel")
        k.cyl(piv - d * 0.05, piv + d * 0.05, 0.12, 0.12, 8, "b67_gunmetal", "barrel")
        k.cyl(piv + d * 0.24, piv + d * 0.28, 0.12, 0.12, 8, "b67_gunmetal", "barrel")
        muz, fsize, rec = piv + d * 0.34, 0.14, 0.04
    elif g == "maxim":  # Maxim on the Sokolov mount: wheels, shield, water jacket
        k.beam(axle + V((0, 0.02, 0.0)), V((0, 0.45, 0.05)), 0.04, 0.03, col, "carriage")
        k.cyl(V((-0.06, 0.45, 0.05)), V((0.06, 0.45, 0.05)), 0.01, 0.01, 5, "b67_gunmetal", "carriage")
        k.box(axle + V((0, -0.06, 0.18)), (0.28, 0.015, 0.22), col, "carriage", rot=(10, 0, 0))
        k.box(axle + V((0, -0.065, 0.27)), (0.06, 0.02, 0.04), "black", "carriage")
        piv = axle + V((0, 0.06, 0.16))
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.box(piv + V((0, 0.06, 0)), (0.08, 0.16, 0.08), "b67_gunmetal", "barrel")
        k.cyl(piv + V((0, -0.02, 0.005)), piv + V((0, -0.3, 0.005)), 0.035, 0.035, 8, u.get("jacket", "b67_gunmetal"), "barrel")
        k.cyl(piv + V((0, 0.0, 0.04)), piv + V((0, 0.0, 0.06)), 0.02, 0.02, 6, "b67_brass", "barrel")
        for sx in (-1, 1):
            k.cyl(piv + V((sx * 0.03, 0.14, 0.0)), piv + V((sx * 0.03, 0.17, 0.0)), 0.012, 0.012, 5, "wood_dark", "barrel")
        k.cyl(piv + V((0, -0.3, 0.005)), piv + V((0, -0.36, 0.005)), 0.012, 0.016, 6, "b67_gunmetal", "barrel")
        k.box(piv + V((0.08, 0.04, -0.03)), (0.06, 0.1, 0.06), "b67_od_dark", "barrel")          # ammo box
        muz, fsize, rec = piv + V((0, -0.37, 0.005)), 0.06, 0.02
    else:  # tripod / sled MG (Hotchkiss, MG08, Browning M1917/M1919, SG-43, Vickers)
        h = u.get("mg_height", 0.22)
        piv = V((0, 0.0, h))
        for (x, y) in ((-0.13, -0.16), (0.13, -0.16), (0.0, 0.25)):
            k.cyl(piv, V((x, y, 0.0)), 0.012, 0.011, 5, col, "carriage")
        k.bone("barrel", piv, piv + d * 0.1, "carriage")
        k.box(piv + V((0, 0.07, 0.02)), (0.07, 0.16, 0.08), "b67_gunmetal", "barrel")
        jt = u.get("mg_style", "jacket")
        if jt == "jacket":
            k.cyl(piv + V((0, -0.01, 0.025)), piv + V((0, -0.3, 0.025)), 0.032, 0.032, 8, u.get("jacket", "b67_gunmetal"), "barrel")
        elif jt == "fins":  # Hotchkiss: brass cooling rings
            k.cyl(piv + V((0, -0.01, 0.025)), piv + V((0, -0.32, 0.025)), 0.012, 0.012, 6, "b67_gunmetal", "barrel")
            for i in range(5):
                y = -0.03 - i * 0.025
                k.cyl(piv + V((0, y, 0.025)), piv + V((0, y - 0.012, 0.025)), 0.03, 0.03, 8, "b67_brass", "barrel")
        else:  # perforated
            k.cyl(piv + V((0, -0.01, 0.025)), piv + V((0, -0.3, 0.025)), 0.022, 0.022, 8, "b67_gunmetal", "barrel")
        k.cyl(piv + V((0, -0.3, 0.025)), piv + V((0, -0.36, 0.025)), 0.01, 0.015, 6, "b67_gunmetal", "barrel")
        for sx in (-1, 1):
            k.cyl(piv + V((sx * 0.03, 0.15, 0.02)), piv + V((sx * 0.03, 0.19, 0.0)), 0.012, 0.012, 5, "wood_dark", "barrel")
        k.box(piv + V((0.08, 0.02, -0.02)), (0.06, 0.1, 0.07), "b67_od_dark", "barrel")
        for i in range(4):
            k.box(piv + V((0.05 - 0.01 * i, 0.04, -0.04 - 0.025 * i)), (0.03, 0.01, 0.02), "b67_brass", "barrel")
        muz, fsize, rec = piv + V((0, -0.37, 0.025)), 0.06, 0.02
    if u.get("gun_marking"):
        markings(k, {"marking": u["gun_marking"]}, axle + V((0, -0.12, 0.22)), (0, -1, 0), 0.05, "carriage")
    burst = g in ("maxim", "tripod")
    av._glow_flash(k, muz, d, "flash", "barrel", size=fsize)
    ax = d if g not in ("maxim", "tripod") else V((0, -1, 0))
    av.wheeled_gun(k, "carriage", "barrel", wheels, max(r, 0.1), recoil=u.get("recoil", rec),
                   flash=None if burst or g == "nebel" else "flash", axis=tuple(ax), phase=u.get("anim_phase", 0.0))
    if burst:
        k.parts.append({"kind": "b67_flash", "prefix": k.prefix, "flash": "flash", "shots": SHOTS["burst"]})
        k.scaled.add("flash")
    elif g == "nebel":
        k.parts.append({"kind": "b67_flash", "prefix": k.prefix, "flash": "flash", "shots": SHOTS["flame"]})
        k.scaled.add("flash")
    for i, cm in enumerate(u.get("crew", [])):
        x, y = cm.get("at", (0.3, 0.3))
        crew_member(k, u, {"anim_phase": 0.15 * (i + 1), **cm["spec"]}, (x, y), f"c{i + 1}_", aboard=False,
                    heading=cm.get("heading", 0.0))
    return k


def b67_plane(u):
    """Fighter hovering above the field (av.hover). u: plane = triplane|biplane|spitfire|hurricane,
    body, body2 (camo / underside), wing, accent (cowl / nose), marking (cross|roundel), pilot (spec)."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    pl = u.get("plane", "biplane")
    col = u.get("body", "b67_canvas")
    wing = u.get("wing", col)
    acc = u.get("accent", col)
    z = u.get("hover_z", 0.85)
    k.bone("body", (0, 0, z), (0, -0.2, z), "root")
    mono = pl in ("spitfire", "hurricane")
    Lf = 1.05 if mono else 0.9
    # fuselage: nose to tail, tapering
    if mono:
        k.chamfer((0, -0.25, z), (0.17, 0.42, 0.17), col, "body", bevel=0.35)
        k.beam((0, -0.05, z + 0.0), (0, 0.6, z + 0.02), 0.15, 0.13, col, "body", taper=(0.35, 0.45))
        k.cyl((0, -0.46, z), (0, -0.52, z), 0.075, 0.055, 10, acc, "body")
        k.chamfer((0, -0.06, z + 0.09), (0.1, 0.22, 0.08), "b67_glass", "body", bevel=0.4)        # canopy
        k.box((0, 0.1, z + 0.08), (0.08, 0.12, 0.06), col, "body", taper=(0.6, 0.5))
        if pl == "hurricane":
            k.box((0, -0.1, z + 0.08), (0.12, 0.3, 0.06), col, "body")
            k.box((0, -0.0, z - 0.1), (0.1, 0.2, 0.06), col, "body")                              # radiator
    else:
        k.chamfer((0, -0.2, z), (0.19, 0.32, 0.19), col, "body", bevel=0.3)
        k.beam((0, -0.05, z), (0, 0.55, z + 0.03), 0.17, 0.17, col, "body", taper=(0.25, 0.4))
        k.cyl((0, -0.36, z), (0, -0.41, z), 0.11, 0.1, 10, acc, "body")                           # cowl
        k.box((0, -0.05, z + 0.1), (0.13, 0.09, 0.02), "b67_cockpit", "body")
        for sx in (-1, 1):  # twin Spandau MGs on the cowling
            k.cyl((sx * 0.03, -0.18, z + 0.1), (sx * 0.03, -0.36, z + 0.1), 0.011, 0.011, 5, "b67_gunmetal", "body")
    # wings
    if mono:
        span = 0.82
        for sx in (-1, 1):
            pts = [(0.06, -0.14), (span * 0.5, -0.13), (span * 0.85, -0.09), (span, -0.02), (span * 0.9, 0.05),
                   (span * 0.5, 0.09), (0.06, 0.1)] if pl == "spitfire" else \
                  [(0.06, -0.15), (span * 0.8, -0.12), (span, -0.06), (span * 0.96, 0.05), (span * 0.5, 0.08), (0.06, 0.1)]
            pts = [(sx * x, y) for x, y in pts]
            if sx < 0:
                pts = pts[::-1]
            k.prism(pts, V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), V((0, -0.12, z - 0.05)), 0.03, wing, "body")
            k.prism(pts, V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), V((0, -0.12, z - 0.068)), 0.006, u.get("body2", wing), "body")
            markings(k, {**u, "marking": u.get("marking")}, (sx * span * 0.6, -0.12, z - 0.03), (0, 0, 1), 0.07, "body", up=(0, -1, 0))
            for i in range(2):
                k.cyl((sx * (0.32 + i * 0.06), -0.25, z - 0.05), (sx * (0.32 + i * 0.06), -0.33, z - 0.05), 0.007, 0.007, 4, "b67_gunmetal", "body")
        k.prism([(-0.28, 0.0), (0.28, 0.0), (0.2, 0.08), (-0.2, 0.08)], V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)),
                V((0, 0.52, z + 0.02)), 0.02, wing, "body")
        k.prism([(0.0, 0.0), (0.1, 0.0), (0.13, 0.17), (0.04, 0.2)], V((0, 1, 0)), V((0, 0, 1)), V((1, 0, 0)),
                V((0, 0.5, z + 0.05)), 0.02, col, "body")
        for sx in (-1, 1):  # undercarriage
            k.cyl((sx * 0.2, -0.2, z - 0.06), (sx * 0.22, -0.22, z - 0.28), 0.012, 0.012, 5, "b67_gunmetal", "body")
            k.cyl((sx * 0.2 - 0.02, -0.22, z - 0.3), (sx * 0.2 + 0.02, -0.22, z - 0.3), 0.05, 0.05, 8, "b67_rubber", "body")
        side_mark = (0.0, 0.25, z + 0.01)
    else:
        n_w = 3 if pl == "triplane" else 2
        span = 0.62 if pl == "triplane" else 0.78
        zs = [z - 0.1, z + 0.08, z + 0.26] if pl == "triplane" else [z - 0.08, z + 0.2]
        chord = 0.2 if pl == "triplane" else 0.22
        for i, wz in enumerate(zs):
            sp = span * (0.85 if (pl == "triplane" and i == 0) else 1.0)
            k.box((0, -0.15 + (0.02 if i == len(zs) - 1 else 0), wz), (sp * 2, chord, 0.03), wing, "body")
            k.box((0, -0.15, wz - 0.017), (sp * 2, chord * 0.95, 0.006), u.get("body2", wing), "body")
            for sx in (-1, 1):
                k.box((sx * sp, -0.15, wz), (0.03, chord + 0.004, 0.032), u.get("wingtip", acc), "body")
        for sx in (-1, 1):  # struts
            k.cyl((sx * span * 0.6, -0.15, zs[0]), (sx * span * 0.6, -0.15, zs[-1]), 0.012, 0.012, 4, "wood_dark", "body")
            k.cyl((0.08 * sx, -0.2, z + 0.05), (0.06 * sx, -0.16, zs[-1]), 0.01, 0.01, 4, "wood_dark", "body")
        top = zs[-1] + 0.018
        for sx in (-1, 1):
            markings(k, {**u, "marking": u.get("marking")}, (sx * span * 0.7, -0.15, top), (0, 0, 1), 0.06, "body", up=(0, -1, 0))
        k.box((0, 0.5, z + 0.03), (0.42, 0.1, 0.02), wing, "body")                                     # tailplane
        k.prism([(0.0, 0.0), (0.1, 0.0), (0.12, 0.13), (0.03, 0.15)], V((0, 1, 0)), V((0, 0, 1)), V((1, 0, 0)),
                V((0, 0.48, z + 0.05)), 0.02, u.get("rudder", "white"), "body")
        for sx in (-1, 1):  # undercarriage + axle wing
            k.cyl((sx * 0.08, -0.25, z - 0.08), (sx * 0.12, -0.25, z - 0.3), 0.012, 0.012, 4, "wood_dark", "body")
            k.cyl((sx * 0.08, -0.12, z - 0.08), (sx * 0.12, -0.24, z - 0.3), 0.012, 0.012, 4, "wood_dark", "body")
            k.cyl((sx * 0.12, -0.25, z - 0.32), (sx * 0.17, -0.25, z - 0.32), 0.065, 0.065, 8, "b67_rubber", "body")
        k.box((0, -0.25, z - 0.32), (0.26, 0.06, 0.02), wing, "body")
        side_mark = (0.0, 0.3, z + 0.01)
    for sx in (-1, 1):
        markings(k, u, (sx * 0.06, side_mark[1], side_mark[2]), (sx, 0, 0), 0.05, "body")
    if u.get("tail_mark"):
        markings(k, {**u, "marking": u["tail_mark"]}, (0.012, 0.56, z + 0.14), (1, 0, 0), 0.04, "body")
    # propeller
    nose = V((0, -0.53 if mono else -0.42, z))
    k.bone("prop", nose, nose + V((0, -0.08, 0)), "body")
    k.cyl(nose, nose + V((0, -0.06, 0)), 0.04, 0.0, 8, u.get("spinner", acc), "prop")
    for a in ((0, 90) if not mono else (0, 120, 240)):
        o = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        for sg in ((1, -1) if not mono else (1,)):
            k.beam(nose + V((0, -0.02, 0)), nose + V((0, -0.02, 0)) + o * sg * 0.3, 0.05, 0.012,
                   u.get("prop_color", "wood" if not mono else "black"), "prop", taper=(0.6, 1), up=(0, -1, 0))
    # pilot (head + shoulders in the cockpit)
    ps = {"skin": u.get("skin", "skin"), "hair": u.get("hair", "hair_brown"), "helmet": "b67_flying",
          "helmet_color": "leather", "goggles": "b67_steel", **u.get("pilot", {})}
    hx = V((0, -0.02 if not mono else -0.06, z + (0.0 if not mono else -0.04)))
    k.prefix = "p_"
    k.set_xf(["head"], T(hx + V((0, 0, -0.76))))
    k.bone("head", (0, 0, 0.72), (0, 0, 0.96), "@body")
    k.prefix = ""
    k.box(hx + V((0, 0.02, 0.05)), (0.17, 0.11, 0.08), ps.get("torso", "leather"), "body")
    k.prefix = "p_"
    kit.build_head(k, kit.clean_style({**kit.DEFAULT_STYLE, **ps}))
    kit.HELMETS[ps["helmet"]](k, ps)
    if ps.get("scarf"):
        k.box((0.0, 0.1, 0.72), (0.05, 0.12, 0.03), ps["scarf"], "head", rot=(-20, 0, 0))
        k.cyl((0, 0, 0.7), (0, 0, 0.74), 0.07, 0.07, 8, ps["scarf"], "head")
    k.prefix = ""
    # guns + flash
    if mono:
        for sx in (-1, 1):
            nm = "flash" if sx < 0 else "flash2"
            av._glow_flash(k, V((sx * 0.35, -0.34, z - 0.05)), (0, -1, 0), nm, "body", size=0.05)
        k.parts.append({"kind": "b67_flash", "prefix": "", "flash": "flash2", "shots": SHOTS["burst"]})
        k.scaled.add("flash2")
    else:
        av._glow_flash(k, V((0.0, -0.38, z + 0.1)), (0, -1, 0), "flash", "body", size=0.05)
    av.hover(k, "body", ["prop"], "y", gun=None, bank=u.get("bank", 1.0), flash="flash", phase=u.get("anim_phase", 0.0))
    if u.get("boss"):
        kit.boss_ring(k, {"boss_ring_scale": 1.6, **u})
        k.bone("banner", (0, 0.45, z + 0.1), (0, 0.45, z + 0.3), "body")
        k.prefix = ""
        kit.boss_banner(k, {**u, "boss_banner_offset": (0, 0.36, z - 0.42)}, bone="banner")
    return k


def b67_crew(u):
    """A team of 2-3 men on foot. u["members"] = [{spec..., "at": (x, y)}]."""
    k = kit.Kit(u.get("scale", 1.0))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    for i, m in enumerate(u["members"]):
        spec = {n: v for n, v in m.items() if n not in ("at", "heading")}
        spec.setdefault("anim_phase", 0.17 * i)
        base = {n: v for n, v in u.items() if n not in ("members", "type", "build", "scale", "boss", "name", "role")}
        crew_member(k, base, spec, m.get("at", (0.2 * i, 0.0)), f"m{i + 1}_", aboard=False, heading=m.get("heading", 0.0))
    return k


kit.BUILDERS.update({"b67_tracked": b67_tracked, "b67_wheeled": b67_wheeled, "b67_gun": b67_gun,
                     "b67_plane": b67_plane, "b67_crew": b67_crew})


# ---- late additions: MG gunner, antenna, rifle on the back ---------------------------------
kit.POSES["b67_mg_kneel"] = {"kneel": "R", "lean": 16, "head": (-10, 0, 0),
                             "elbow_R": (-0.17, -0.11, 0.55), "wrist_R": (-0.05, -0.22, 0.52),
                             "elbow_L": (0.17, -0.11, 0.55), "wrist_L": (0.05, -0.22, 0.52)}
kit.POSES["b67_mg_stand"] = {"lean": 18, "head": (-12, 0, 0), "crouch": 0.08,
                             "elbow_R": (-0.17, -0.11, 0.55), "wrist_R": (-0.05, -0.22, 0.52),
                             "elbow_L": (0.17, -0.11, 0.55), "wrist_L": (0.05, -0.22, 0.52),
                             "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)}
kit.POSES["b67_ride_port"] = {**kit.POSES["b67_port"], **kit.RIDE_LEGS}
kit.POSES["b67_moto"] = {**kit.RIDE_LEGS, "lean": 14, "head": (-12, 0, 0),
                         "elbow_R": (-0.2, -0.14, 0.5), "wrist_R": (-0.14, -0.3, 0.45),
                         "elbow_L": (0.2, -0.14, 0.5), "wrist_L": (0.14, -0.3, 0.45)}
kit.POSES["b67_yagi"] = {"lean": -2, "head": (-6, 0, 0), "elbow_R": (-0.22, -0.04, 0.58),
                         "wrist_R": (-0.19, -0.1, 0.66), "elbow_L": (0.2, -0.04, 0.5), "wrist_L": (0.12, -0.12, 0.52),
                         **STEP_L}


@kit.gear("b67_yagi", hands="R")  # portable radar / direction-finding aerial on a mast
def g_yagi(k, J, u):
    w = J["wrist_R"]
    a, b = V((w.x, w.y, 0.0)), V((w.x, w.y, 1.3))
    k.cyl(a, b, 0.013, 0.011, 6, "b67_steel_dark", "hand.R")
    k.cyl(b + V((0, 0.12, 0)), b + V((0, -0.42, 0)), 0.01, 0.01, 5, "b67_steel", "hand.R")
    for i in range(6):
        y = 0.08 - i * 0.09
        ln = 0.34 - i * 0.03
        k.cyl(b + V((-ln / 2, y, 0)), b + V((ln / 2, y, 0)), 0.006, 0.006, 4, "b67_steel", "hand.R")
    k.box(V((w.x, w.y, 0.55)), (0.06, 0.06, 0.1), "black", "hand.R")


@kit.gear("b67_back_rifle", hands="")  # rifle slung across the back
def g_back_rifle(k, J, u):
    long_gun(k, {**u, "gun_shift": 0.0, "bayonet": False}, V((0.02, 0.13, 0.5)), (0.55, 0.15, 0.82),
             bone="spine", style=u.get("back_gun", "bolt"), flash=False)
    k.box((0, -0.088, 0.58), (0.022, 0.01, 0.33), "leather_dark", "spine", rot=(0, 36, 0))
