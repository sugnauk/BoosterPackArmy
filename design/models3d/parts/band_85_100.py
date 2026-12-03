"""Parts for levels 85-100: the Cold War guerrilla and Gulf armies (Cuba, Vietnam, Iraq) and
the far-future armies of Age IX (cyborgs, robots, drones, hover tanks, mechs, aliens).

Every registered name is prefixed "b85_" so other part modules can't clash with it.

Humanoid style helpers
    uniform(col, ...)      dict of style keys for fatigues (shirt, trousers, boots, sleeves)
    armour_suit(col, ...)  dict of style keys for a power-armoured / robotic body

Helmets (u["helmet"]; the closed ones hide the face, list them in u["closed_helmets"],
CLOSED is a ready tuple):
    b85_patrol_cap, b85_beret, b85_pith, b85_boonie, b85_steel (Soviet-style steel helmet,
    optional net "helmet_net"), b85_visor*, b85_bot*, b85_marine*, b85_knight*, b85_xeno*,
    b85_sun_crown*, b85_chrono*, b85_android* (* = closed)
    options: helmet_color, helmet_trim, badge (colour), visor (glow colour)

Worn gear: b85_webbing, b85_chest_rig, b85_pack, b85_radio_pack, b85_armband, b85_cigar,
    b85_moustache, b85_goatee, b85_medbag, b85_armour (power armour plates), b85_cyber,
    b85_stakes (bamboo stakes on the back), b85_ammo_box (left hand), b85_shoulder_boards

Held gear and their attacks (picked automatically, or set u["attack"]):
    b85_rifle   (gun = ak | mosin | sks | garand | carbine | fal | sniper | lmg | laser | plasma |
                 bio | rail; bayonet)              -> b85_fire  (b85_burst for machine guns)
    b85_pistol  (pistol = pistol | flare)         -> b85_pistol / b85_flare (fires a flare skyward)
    b85_launcher (launcher = rpg | strela | b40)  -> b85_rocket (b85_rocket_up for strela)
    b85_mortar  (tube on the ground, the round flies)      -> b85_mortar
    b85_hmg     (DShK on a tripod, the gunner kneels)       -> b85_hmg (burst, gun recoils)
    b85_grenade / b85_satchel / b85_aidpack (thrown)       -> throw
    b85_shovel  (entrenching tool / pick)                  -> chop
    b85_plasma_sword (energy blade)                        -> swing
    b85_glaive  (energy polearm)                           -> thrust
    b85_power_fist (both hands)                            -> punch
    b85_claws   (alien blade-claws, both hands)            -> swing
    b85_sun_staff (staff with a sun disc; a plasma bolt flies) -> b85_bolt
    b85_bicycle (laden supply bicycle wheeled at the left side; wheels turn on the walk)

Muzzle flashes and recoil of held guns: the "b85_flash" part (pops the flash bones on the
shots of the house Attack beat, jolts the hands / gun bone; flashes hidden otherwise).

Builders (u["type"]):
    b85_tank      tank_style = t72 | t55 | wedge | dome | solar | nanite | chrono | expedition | patrol
                  -> av.tank
    b85_truck     truck with a twin AA cannon on the bed                      -> av.tank
    b85_drone     drone_style = quad | relay | relay_mast | relay_orb | gun | orbital | paradox | assembler
                  -> av.hover
    b85_hovertank (Martian hover tank)                                        -> av.hover
    b85_mech      mech_style = security | combat | titan | omega | enforcer   -> av.mech
    b85_beast     quadrupeds: b85_hound, b85_bug, b85_crawler (kit quad animation) + extras
    b85_team      two-man weapon team: u["crew"] = [spec, spec] humanoid overrides, each with "at"
"""
import math
from mathutils import Matrix, Vector
import kit
from kit import Pose, T, basis_mat, body_keys, euler, shade, std_keys, env, ease_out, beats, solve
from kit import ANTIC, IMPACT, FOLLOW
from parts import anim_vehicles as av

V = Vector

PALETTE_EXTRA = {
    # shared modern / future colours
    "b85_olive": "#5d6b3c", "b85_olive_dark": "#3c4626", "b85_olive_light": "#7f8c55",
    "b85_khaki": "#a8935f", "b85_khaki_dark": "#77653d",
    "b85_sand": "#c8ad7a", "b85_sand_dark": "#8f7a4f",
    "b85_gunmetal": "#3e4349", "b85_gunmetal_dark": "#25292d", "b85_steel": "#8e979f", "b85_steel_dark": "#5d656c",
    "b85_rubber": "#24221f", "b85_canvas": "#8d8463", "b85_canvas_dark": "#625b42",
    "b85_bamboo": "#b9a45a", "b85_bamboo_dark": "#80703a",
    "b85_chrome": "#c9d2da", "b85_white": "#e8ecef", "b85_white_dark": "#b3bac1",
    "b85_flesh_pink": "#d79a86", "b85_chitin": "#3b3350", "b85_chitin_dark": "#221d30",
    "b85_chitin_light": "#6c5c8c", "b85_bio_green": "#7fbf3f", "b85_bio_green_dark": "#4a7424",
}
SHADE_EXTRA = {
    "b85_olive": "b85_olive_dark", "b85_olive_dark": "black", "b85_olive_light": "b85_olive",
    "b85_khaki": "b85_khaki_dark", "b85_khaki_dark": "leather_dark",
    "b85_sand": "b85_sand_dark", "b85_sand_dark": "leather_dark",
    "b85_gunmetal": "b85_gunmetal_dark", "b85_gunmetal_dark": "black", "b85_steel": "b85_steel_dark",
    "b85_steel_dark": "b85_gunmetal", "b85_rubber": "black", "b85_canvas": "b85_canvas_dark",
    "b85_canvas_dark": "leather_dark", "b85_bamboo": "b85_bamboo_dark", "b85_bamboo_dark": "wood_dark",
    "b85_chrome": "b85_steel", "b85_white": "b85_white_dark", "b85_white_dark": "b85_steel_dark",
    "b85_flesh_pink": "skin", "b85_chitin": "b85_chitin_dark", "b85_chitin_dark": "black",
    "b85_chitin_light": "b85_chitin", "b85_bio_green": "b85_bio_green_dark", "b85_bio_green_dark": "black",
}
kit.PALETTE.update(PALETTE_EXTRA)
kit.SHADE.update(SHADE_EXTRA)

CLOSED = ("b85_visor", "b85_bot", "b85_marine", "b85_knight", "b85_xeno", "b85_sun_crown", "b85_chrono",
          "b85_android")


def uniform(col, boots="b85_rubber", sleeve=None, shirt=None, rolled=False, belt="leather_dark", **kw):
    """Style keys for fatigues: shirt (torso), trousers (thighs + shins), boots, sleeves."""
    shirt = shirt or col
    d = {"torso": shirt, "torso_hi": shirt, "torso_detail": "tunic", "trousers": True, "kilt": col,
         "thigh": col, "shin": col, "boots": boots, "sleeve": sleeve or shirt,
         "forearm": None if rolled else (sleeve or shirt), "belt": belt, "buckle": "iron"}
    d.update(kw)
    return d


def armour_suit(col, trim=None, under="b85_gunmetal", glow="glow_cyan", **kw):
    """Style keys for an armoured / robotic body (metal skin, plated limbs)."""
    trim = trim or shade(col)
    d = {"skin": under, "skin_shade": shade(under), "torso": col, "torso_hi": trim, "torso_detail": "muscle",
         "trousers": True, "kilt": under, "thigh": col, "shin": col, "boots": trim, "sleeve": col,
         "forearm": col, "hands": under, "belt": under, "buckle": glow, "armour": col, "armour_trim": trim,
         "glow": glow, "pauldrons": col, "closed_helmets": CLOSED}
    d.update(kw)
    return d


# ---- small helpers ------------------------------------------------------------------
def gframe(origin, d, up=(0, 0, 1)):
    """Local frame for a held item: x = side, y = along d, z = up (perpendicular to d)."""
    d = V(d).normalized()
    u = V(up) - d * d.dot(V(up))
    if u.length < 1e-3:
        u = V((0, 1, 0)) - d * d.y
    u.normalize()
    x = d.cross(u).normalized()
    return basis_mat(x, d, u, V(origin))


def gbox(k, G, c, size, col, bone, taper=(1, 1), rot=(0, 0, 0)):
    k.box(None, size, col, bone, taper=taper, mat=G @ T(c) @ euler(rot))


def gcham(k, G, c, size, col, bone, bevel=0.3, taper=(1, 1), rot=(0, 0, 0)):
    k.chamfer(None, size, col, bone, bevel=bevel, taper=taper, mat=G @ T(c) @ euler(rot))


def gcyl(k, G, p0, p1, r0, r1=None, sides=6, col="iron", bone="hand.R"):
    k.cyl(G @ V(p0), G @ V(p1), r0, r1, sides, col, bone)


def _M0(k):
    return k.xf.get(k.full("root"), Matrix.Identity(4))


def to_body(k, p, bone="spine"):
    """Figure-local point (the humanoid's own ground frame, before its placement M0) -> the
    body space of `bone` (undo the pose / crouch transform)."""
    M = k.xf.get(k.full(bone))
    return (M.inverted() @ _M0(k) @ V(p)) if M is not None else V(p)


def to_local(k, p, bone="spine"):
    """Body-space point of `bone` -> figure-local (ground frame) coordinates."""
    return _M0(k).inverted() @ k.xf[k.full(bone)] @ V(p)


def glow_flash(k, p, d, name, parent, size=0.06, col="glow_orange", col2="glow_gold", xf=None):
    """Muzzle-flash bone at p pointing d, with glow geometry; registered as scaled."""
    p, d = V(p), V(d).normalized()
    if xf is not None:
        k.xf[k.full(name)] = xf
    k.bone(name, p, p + d * 0.05, parent)
    k.leaf(p, d, size * 2.4, size, size * 0.8, col, name, mid=0.3)
    k.ico(p + d * size * 0.45, size * 0.7, col2, name)
    k.scaled.add(k.full(name))


def extra_bone(k, u, name, head, tail, parent, xf_of="spine"):
    """A bone added to a humanoid (gear time): same body-space transform as `xf_of`."""
    k.xf[k.full(name)] = k.xf[k.full(xf_of)]
    u["_extra_bones"].append((name, V(head), V(tail), parent))
    return name


def add_flash_part(k, flashes, shots=(IMPACT,), jolt=(), recoil=(), jolt_deg=6.0, recoil_dist=0.03,
                   axis=(0, 1, 0)):
    k.parts.append({"kind": "b85_flash", "prefix": k.prefix, "flash": list(flashes), "shots": list(shots),
                    "jolt": list(jolt), "recoil": list(recoil), "jolt_deg": jolt_deg,
                    "recoil_dist": recoil_dist, "axis": tuple(axis)})


BURST = (IMPACT, IMPACT + 0.07, IMPACT + 0.14)


@kit.part_anim("b85_flash")
def flash_frame(c, clip, t):
    """Muzzle flashes pop on the house shots; jolt bones kick (x rotation) and recoil bones
    slam back along `axis` with each shot; everything is still outside the Attack."""
    P = Pose(c)
    if clip != "Attack":
        for f in c["flash"]:
            P.scale(f, 0.0)
        return solve(P, c["prefix"])
    s, j = 0.0, 0.0
    for t0 in c["shots"]:
        s = max(s, env(t, [(0, 0), (t0 - 0.004, 0), (t0 + 0.01, 1.25, ease_out), (t0 + 0.055, 0)]))
        j += env(t, [(0, 0), (t0 - 0.005, 0), (t0 + 0.012, 1, ease_out), (t0 + 0.065, 0)])
    for f in c["flash"]:
        P.scale(f, max(s, 0.0))
    for b in c["jolt"]:
        P.R(b, x=-c["jolt_deg"] * j)
    ax = V(c["axis"])
    for b in c["recoil"]:
        P.R(b, tr=tuple(ax * c["recoil_dist"] * j))
    return solve(P, c["prefix"])


# =====================================================================================
# Helmets / headgear (head space: head block centred (0, 0, 0.84), 0.215 wide)
# =====================================================================================
@kit.helmet("b85_patrol_cap")  # Castro-style patrol cap: flat-topped, short peak
def h_patrol_cap(k, u):
    M = u.get("helmet_color", "b85_olive")
    k.cyl((0, 0.008, 0.875), (0, 0.0, 1.0), 0.124, 0.132, 10, M, "head")
    k.cyl((0, 0.0, 0.995), (0, 0.0, 1.005), 0.134, 0.132, 10, shade(M), "head")
    k.box((0, -0.13, 0.885), (0.2, 0.08, 0.014), shade(M), "head", taper=(0.8, 1), rot=(-12, 0, 0))
    k.cyl((0, 0.008, 0.875), (0, 0.008, 0.895), 0.126, 0.126, 10, u.get("helmet_trim", shade(M)), "head")
    if u.get("badge"):
        k.stud((0, -0.128, 0.94), 0.018, u["badge"], "head", n=(0, -1, 0))


@kit.helmet("b85_beret")  # beret pulled down to the right, badge over the left eye
def h_beret(k, u):
    M = u.get("helmet_color", "black")
    k.cyl((0, 0.005, 0.885), (0, 0.005, 0.915), 0.122, 0.122, 12, u.get("helmet_trim", "leather_dark"), "head")
    k.chamfer((-0.035, 0.01, 0.95), (0.27, 0.26, 0.07), M, "head", bevel=0.45, rot=(0, 12, 0))
    if u.get("badge"):
        k.box((0.05, -0.122, 0.935), (0.035, 0.012, 0.04), u["badge"], "head", rot=(0, 0, 0))
        k.stud((0.05, -0.13, 0.935), 0.012, shade(u["badge"]), "head", n=(0, -1, 0))


@kit.helmet("b85_pith")  # Vietnamese pith helmet: high dome, all-round brim, star badge
def h_pith(k, u):
    M = u.get("helmet_color", "b85_olive")
    k.chamfer((0, 0.0, 0.96), (0.25, 0.27, 0.21), M, "head", bevel=0.5)
    k.cyl((0, 0.0, 0.895), (0, 0.0, 0.85), 0.14, 0.172, 12, M, "head")
    k.cyl((0, 0.0, 0.852), (0, 0.0, 0.845), 0.172, 0.172, 12, shade(M), "head")
    k.cyl((0, 0.0, 0.885), (0, 0.0, 0.9), 0.143, 0.143, 12, u.get("helmet_trim", shade(M)), "head")
    k.cyl((0, 0.0, 1.06), (0, 0.0, 1.075), 0.03, 0.02, 6, shade(M), "head")        # vent knob
    b = u.get("badge", "red")
    if b:
        k.cyl((0, -0.138, 0.935), (0, -0.15, 0.935), 0.03, 0.03, 10, b, "head")
        k.stud((0, -0.151, 0.935), 0.017, "gold", "head", n=(0, -1, 0))
    if u.get("helmet_net"):
        for z, r in ((0.94, 0.13), (1.01, 0.11)):
            kit.helm_band(k, z, r, u["helmet_net"], h=0.008, sides=10)


@kit.helmet("b85_boonie")  # soft bush hat, drooping brim
def h_boonie(k, u):
    M = u.get("helmet_color", "b85_olive")
    k.cyl((0, 0.0, 0.88), (0, 0.0, 0.98), 0.128, 0.115, 10, M, "head")
    k.cyl((0, 0.0, 0.98), (0, 0.0, 0.99), 0.115, 0.1, 10, shade(M), "head")
    k.cyl((0, 0.0, 0.895), (0, 0.0, 0.86), 0.13, 0.2, 12, M, "head")
    k.cyl((0, 0.0, 0.9), (0, 0.0, 0.92), 0.13, 0.126, 10, u.get("helmet_trim", shade(M)), "head")
    if u.get("helmet_leaves"):  # foliage camouflage stuck in the band
        for i in range(6):
            a = math.radians(30 + i * 60)
            k.box((0.13 * math.cos(a), 0.13 * math.sin(a), 0.95), (0.03, 0.012, 0.09), u["helmet_leaves"], "head",
                  taper=(0.2, 1), rot=(0, 15 * math.cos(a), math.degrees(a) + 90))


@kit.helmet("b85_nonla")  # Vietnamese conical leaf hat
def h_nonla(k, u):
    M = u.get("helmet_color", "b85_bamboo")
    k.cyl((0, 0.0, 0.895), (0, 0.0, 1.06), 0.27, 0.0, 14, M, "head")
    k.cyl((0, 0.0, 0.89), (0, 0.0, 0.9), 0.272, 0.272, 14, shade(M), "head")
    for z, r in ((0.94, 0.2), (0.99, 0.12)):
        k.cyl((0, 0.0, z), (0, 0.0, z + 0.006), r + 0.004, r - 0.004, 14, shade(M), "head")
    for sx in (-1, 1):
        k.box((sx * 0.1, -0.03, 0.8), (0.005, 0.005, 0.15), "white", "head", rot=(0, sx * 8, 0))


@kit.helmet("b85_lamp_cap")  # soft cap with a miner's lamp (tunnel engineers)
def h_lamp_cap(k, u):
    M = u.get("helmet_color", "b85_olive")
    k.chamfer((0, 0.01, 0.93), (0.24, 0.24, 0.12), M, "head", bevel=0.45)
    k.box((0, -0.13, 0.885), (0.18, 0.06, 0.012), shade(M), "head", rot=(-10, 0, 0))
    kit.helm_band(k, 0.9, 0.122, "black", h=0.016)
    k.cyl((0, -0.12, 0.93), (0, -0.15, 0.93), 0.028, 0.03, 8, "b85_gunmetal", "head")
    k.cyl((0, -0.15, 0.93), (0, -0.155, 0.93), 0.024, 0.024, 8, "glow_white", "head")


@kit.helmet("b85_steel")  # Soviet-pattern steel helmet (SSh-68): deep dome, flared skirt
def h_steel(k, u):
    M = u.get("helmet_color", "b85_olive")
    k.chamfer((0, 0.008, 0.935), (0.26, 0.262, 0.15), M, "head", bevel=0.45)
    k.cyl((0, 0.01, 0.885), (0, 0.01, 0.84), 0.137, 0.152, 12, M, "head")
    k.cyl((0, 0.01, 0.845), (0, 0.01, 0.838), 0.153, 0.153, 12, shade(M), "head")
    for sx in (-1, 1):
        k.box((sx * 0.11, -0.04, 0.77), (0.008, 0.012, 0.1), "leather_dark", "head", rot=(0, sx * 10, 0))
    if u.get("helmet_net"):
        for z in (0.9, 0.96):
            kit.helm_band(k, z, 0.137 if z < 0.95 else 0.115, u["helmet_net"], h=0.009, sides=12)
        k.box((0, 0.0, 1.008), (0.012, 0.2, 0.008), u["helmet_net"], "head")
        k.box((0, 0.0, 1.008), (0.2, 0.012, 0.008), u["helmet_net"], "head")
    if u.get("badge"):
        k.box((0, -0.14, 0.93), (0.04, 0.01, 0.04), u["badge"], "head", rot=(0, 45, 0))


def _visor_band(k, u, z=0.85, w=0.2, h=0.045, y=-0.128):
    g = u.get("visor", u.get("glow", "glow_cyan"))
    k.box((0, y, z), (w, 0.02, h), g, "head", taper=(0.85, 1))
    return g


@kit.helmet("b85_visor")  # sealed combat helmet with a glowing visor band
def h_visor(k, u):
    M, tr = u.get("helmet_color", "b85_gunmetal"), u.get("helmet_trim", "b85_gunmetal_dark")
    k.chamfer((0, 0.0, 0.86), (0.245, 0.25, 0.25), M, "head", bevel=0.32)
    k.box((0, -0.118, 0.85), (0.22, 0.03, 0.07), tr, "head")
    _visor_band(k, u)
    k.box((0, -0.122, 0.775), (0.12, 0.03, 0.05), tr, "head", taper=(0.7, 1))        # chin guard
    for sx in (-1, 1):
        k.cyl((sx * 0.12, 0.0, 0.85), (sx * 0.14, 0.0, 0.85), 0.04, 0.035, 8, tr, "head")
    if u.get("helmet_fin"):
        k.box((0, 0.02, 0.995), (0.03, 0.2, 0.05), u["helmet_fin"], "head", taper=(1, 0.6))
    if u.get("antenna", True):
        k.cyl((0.13, 0.03, 0.88), (0.15, 0.06, 1.06), 0.006, 0.004, 4, "black", "head")


@kit.helmet("b85_bot")  # robot head: boxy skull, mono-eye slot, jaw grille, antenna
def h_bot(k, u):
    M, tr = u.get("helmet_color", "b85_steel"), u.get("helmet_trim", "b85_steel_dark")
    k.chamfer((0, 0.0, 0.86), (0.22, 0.23, 0.2), M, "head", bevel=0.18)
    k.box((0, -0.11, 0.875), (0.18, 0.03, 0.05), "black", "head")
    g = u.get("visor", u.get("glow", "glow_red"))
    k.box((0, -0.123, 0.875), (0.06, 0.012, 0.03), g, "head")
    for i in range(4):
        k.box((-0.045 + i * 0.03, -0.117, 0.795), (0.014, 0.012, 0.05), tr, "head")
    for sx in (-1, 1):
        k.chamfer((sx * 0.115, 0.0, 0.86), (0.03, 0.09, 0.09), tr, "head", bevel=0.3)
    k.cyl((-0.06, 0.04, 0.96), (-0.07, 0.05, 1.08), 0.008, 0.006, 4, tr, "head")
    k.ico((-0.07, 0.05, 1.085), 0.014, g, "head")


@kit.helmet("b85_android")  # smooth android head: oval faceplate, two eye lights
def h_android(k, u):
    M, tr = u.get("helmet_color", "b85_white"), u.get("helmet_trim", "b85_gunmetal")
    k.chamfer((0, 0.0, 0.86), (0.215, 0.225, 0.23), M, "head", bevel=0.4)
    k.chamfer((0, -0.095, 0.84), (0.16, 0.05, 0.16), tr, "head", bevel=0.4)
    g = u.get("visor", u.get("glow", "glow_cyan"))
    for sx in (-1, 1):
        k.box((sx * 0.04, -0.122, 0.86), (0.04, 0.012, 0.016), g, "head")
    k.box((0, 0.0, 0.975), (0.03, 0.2, 0.02), tr, "head")


@kit.helmet("b85_marine")  # power-armour helm: domed, ribbed snout grille, lenses
def h_marine(k, u):
    M, tr = u.get("helmet_color", "b85_olive"), u.get("helmet_trim", "b85_gunmetal")
    k.chamfer((0, 0.01, 0.86), (0.26, 0.27, 0.26), M, "head", bevel=0.38)
    k.chamfer((0, -0.125, 0.79), (0.12, 0.08, 0.09), tr, "head", bevel=0.25, taper=(0.8, 0.9))
    for z in (0.775, 0.795, 0.815):
        k.box((0, -0.165, z), (0.08, 0.01, 0.008), "black", "head")
    g = u.get("visor", u.get("glow", "glow_red"))
    for sx in (-1, 1):
        k.cyl((sx * 0.05, -0.12, 0.87), (sx * 0.05, -0.138, 0.87), 0.025, 0.025, 8, g, "head")
    k.box((0, 0.0, 0.99), (0.04, 0.24, 0.02), u.get("helmet_fin", tr), "head")
    for sx in (-1, 1):
        k.cyl((sx * 0.13, 0.03, 0.82), (sx * 0.145, 0.03, 0.82), 0.045, 0.045, 8, tr, "head")


@kit.helmet("b85_knight")  # plasma knight: tall great-helm, glowing T-visor, blade fin
def h_knight(k, u):
    M, tr = u.get("helmet_color", "gold"), u.get("helmet_trim", "bronze")
    k.chamfer((0, 0.0, 0.875), (0.245, 0.255, 0.28), M, "head", bevel=0.3, taper=(0.9, 0.9))
    g = u.get("visor", u.get("glow", "glow_orange"))
    k.box((0, -0.128, 0.88), (0.18, 0.02, 0.025), g, "head")
    k.box((0, -0.128, 0.83), (0.03, 0.02, 0.09), g, "head")
    k.box((0, 0.0, 1.03), (0.025, 0.27, 0.07), u.get("helmet_fin", tr), "head", taper=(1, 0.55))
    k.box((0, -0.12, 0.98), (0.2, 0.02, 0.02), tr, "head")
    for sx in (-1, 1):
        k.box((sx * 0.13, 0.03, 0.97), (0.02, 0.06, 0.12), tr, "head", taper=(0.3, 0.6), rot=(-20, sx * 20, 0))


@kit.helmet("b85_xeno")  # alien head: elongated ridged skull swept back, glowing eyes, mandibles
def h_xeno(k, u):
    M = u.get("helmet_color", "b85_chitin")
    k.ico((0, 0.03, 0.87), (0.12, 0.16, 0.12), M, "head", rot=(-25, 0, 0))
    k.ico((0, 0.14, 0.97), (0.07, 0.13, 0.07), M, "head", rot=(-40, 0, 0))
    for i in range(3):
        k.box((0, 0.02 + i * 0.07, 0.99 + i * 0.03), (0.02, 0.06, 0.04), shade(M), "head", rot=(-30, 0, 0))
    g = u.get("visor", u.get("glow", "glow_green"))
    for sx in (-1, 1):
        k.ico((sx * 0.055, -0.105, 0.87), (0.03, 0.015, 0.018), g, "head", rot=(0, sx * 20, 0))
        k.box((sx * 0.04, -0.12, 0.76), (0.02, 0.06, 0.02), u.get("helmet_trim", "teeth"), "head",
              taper=(0.3, 0.3), rot=(-30, sx * -20, 0))
    k.box((0, -0.1, 0.785), (0.07, 0.04, 0.04), "red_dark", "head")


@kit.helmet("b85_sun_crown")  # solar emperor: gilded mask-helm with a radiant halo of rays
def h_sun_crown(k, u):
    M, tr = u.get("helmet_color", "gold"), u.get("helmet_trim", "bronze")
    k.chamfer((0, 0.0, 0.87), (0.24, 0.25, 0.26), M, "head", bevel=0.35)
    g = u.get("visor", u.get("glow", "glow_gold"))
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.126, 0.87), (0.05, 0.015, 0.018), g, "head", rot=(0, 0, sx * -8))
    k.box((0, -0.126, 0.81), (0.02, 0.015, 0.06), tr, "head")
    c = V((0, 0.07, 0.92))
    k.cyl(c + V((0, 0.0, 0)), c + V((0, 0.02, 0)), 0.11, 0.11, 12, tr, "head")
    for i in range(12):  # the rays: alternating long and short
        a = math.radians(i * 30)
        L = 0.17 if i % 2 == 0 else 0.11
        d = V((math.cos(a), 0, math.sin(a)))
        k.leaf(c + d * 0.09, d, L, 0.03, 0.01, M if i % 2 == 0 else g, "head", mid=0.3, side=V((0, 1, 0)).cross(d))


@kit.helmet("b85_chrono")  # chronological order: helm with a clock dial and a halo ring
def h_chrono(k, u):
    M, tr = u.get("helmet_color", "b85_white"), u.get("helmet_trim", "gold")
    k.chamfer((0, 0.0, 0.86), (0.245, 0.25, 0.25), M, "head", bevel=0.32)
    g = u.get("visor", u.get("glow", "glow_violet"))
    k.box((0, -0.126, 0.85), (0.2, 0.02, 0.03), g, "head")
    k.cyl((0, -0.12, 0.92), (0, -0.135, 0.92), 0.04, 0.04, 12, tr, "head")
    k.box((0.0, -0.137, 0.93), (0.008, 0.006, 0.03), "black", "head")
    k.box((0.01, -0.137, 0.92), (0.025, 0.006, 0.008), "black", "head")
    k.ring((0, 0.04, 0.9), (0, 0.4, 1), 0.17, 16, (0.05, 0.018, 0.018), g, "head", color2=tr)


# =====================================================================================
# Worn gear
# =====================================================================================
@kit.gear("b85_webbing", hands="")
def g_webbing(k, J, u):
    """Belt kit: ammo pouches, shoulder braces, canteen."""
    c = u.get("webbing", "b85_canvas")
    k.box((0, 0, 0.465), (0.232, 0.168, 0.034), c, "spine")
    for sx in (-1, 1):
        k.box((sx * 0.065, -0.09, 0.47), (0.05, 0.03, 0.05), shade(c), "spine")
        k.box((sx * 0.065, -0.084, 0.6), (0.025, 0.012, 0.25), c, "spine", rot=(0, sx * -8, 0))
        k.box((sx * 0.065, 0.084, 0.6), (0.025, 0.012, 0.25), c, "spine", rot=(0, sx * 8, 0))
    k.cyl((0.1, 0.07, 0.4), (0.1, 0.07, 0.48), 0.035, 0.035, 8, u.get("canteen", "b85_olive_dark"), "spine")


@kit.gear("b85_chest_rig", hands="")
def g_chest_rig(k, J, u):
    """Chest rig of magazine pouches (the Chinese-pattern rig of the Vietnam war)."""
    c = u.get("webbing", "b85_khaki")
    k.box((0, -0.088, 0.56), (0.19, 0.03, 0.1), c, "spine")
    for x in (-0.06, 0.0, 0.06):
        k.box((x, -0.105, 0.565), (0.05, 0.012, 0.085), shade(c), "spine")
    for sx in (-1, 1):
        k.box((sx * 0.06, -0.01, 0.66), (0.022, 0.17, 0.014), c, "spine", rot=(0, sx * -10, 0))


@kit.gear("b85_pack", hands="")
def g_pack(k, J, u):
    c = u.get("pack", "b85_canvas")
    k.chamfer((0, 0.115, 0.56), (0.18, 0.08, 0.2), c, "spine", bevel=0.25)
    k.box((0, 0.158, 0.53), (0.12, 0.012, 0.08), shade(c), "spine")
    if u.get("bedroll", True):
        k.cyl((-0.1, 0.12, 0.68), (0.1, 0.12, 0.68), 0.04, 0.04, 8, u.get("bedroll_color", "b85_olive_dark"), "spine")
    if u.get("pack_leaves"):
        for x, z in ((-0.06, 0.62), (0.05, 0.58), (0.0, 0.5)):
            k.box((x, 0.16, z), (0.06, 0.012, 0.08), u["pack_leaves"], "spine", taper=(0.2, 1), rot=(0, 30 * x / 0.06, 0))


@kit.gear("b85_radio_pack", hands="")
def g_radio_pack(k, J, u):
    """Back-pack radio set, whip antenna, handset cord."""
    c = u.get("radio", "b85_olive_dark")
    k.chamfer((0, 0.125, 0.56), (0.17, 0.1, 0.22), c, "spine", bevel=0.15)
    k.box((0, 0.177, 0.6), (0.12, 0.01, 0.06), "b85_gunmetal", "spine")
    for i, x in enumerate((-0.04, 0.0, 0.04)):
        k.cyl((x, 0.175, 0.66), (x, 0.19, 0.66), 0.012, 0.012, 6, "black" if i else "glow_amber", "spine")
    a0 = V((0.06, 0.13, 0.67))
    k.cyl(a0, a0 + V((0, 0, 0.03)), 0.015, 0.015, 6, "b85_gunmetal", "spine")
    k.cyl(a0 + V((0, 0, 0.03)), a0 + V((0.02, 0.06, 0.55)), 0.006, 0.003, 4, "black", "spine")
    k.cyl((-0.1, 0.1, 0.55), (-0.13, -0.02, 0.5), 0.005, 0.005, 3, "black", "spine")


@kit.gear("b85_armband", hands="")
def g_armband(k, J, u):
    """Armband on the left upper arm (two colours: the 26th of July red and black, a red cross...)."""
    sh, el = J["shoulder_L"], J["elbow_L"]
    d = (el - sh).normalized()
    m = sh + (el - sh) * 0.45
    c1, c2 = u.get("armband", "red"), u.get("armband2", "black")
    k.cyl(m - d * 0.022, m, 0.049, 0.048, 8, c1, "upperarm.L")
    k.cyl(m, m + d * 0.022, 0.048, 0.047, 8, c2, "upperarm.L")


@kit.gear("b85_cigar", hands="")
def g_cigar(k, J, u):
    k.cyl((0.02, -0.105, 0.778), (0.05, -0.17, 0.77), 0.008, 0.008, 5, "leather", "head")
    k.cyl((0.05, -0.17, 0.77), (0.053, -0.176, 0.769), 0.009, 0.009, 5, "glow_orange", "head")


@kit.gear("b85_moustache", hands="")
def g_moustache(k, J, u):
    c = u.get("moustache", "hair_black")
    k.box((0, -0.112, 0.79), (0.1, 0.022, 0.024), c, "head", taper=(0.8, 1))
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.11, 0.775), (0.02, 0.02, 0.03), c, "head")


@kit.gear("b85_goatee", hands="")
def g_goatee(k, J, u):
    c = u.get("goatee", "hair_grey")
    k.box((0, -0.108, 0.705), (0.05, 0.04, 0.1), c, "head", taper=(0.4, 0.8))
    k.box((0, -0.112, 0.79), (0.08, 0.02, 0.016), c, "head")


@kit.gear("b85_scarf", hands="")
def g_scarf(k, J, u):
    """Chequered krama / neck scarf, ends hanging at the chest."""
    c, c2 = u.get("scarf", "white"), u.get("scarf2", "black")
    k.cyl((0, 0, 0.665), (0, 0, 0.7), 0.075, 0.07, 8, c, "spine")
    for i in range(4):
        k.box((0.03 + 0.012 * (i % 2), -0.085, 0.64 - i * 0.03), (0.04, 0.012, 0.03), c if i % 2 else c2, "spine")


@kit.gear("b85_sandbags", hands="")
def g_sandbags(k, J, u):
    """A low wall of sandbags in front of a dug-in crew (bound to the root)."""
    c = u.get("sandbag", "b85_sand")
    for i, x in enumerate((-0.2, -0.07, 0.06, 0.19)):
        k.chamfer((x, -0.3, 0.04), (0.13, 0.09, 0.07), c if i % 2 else shade(c), "root", bevel=0.35)
    for x in (-0.13, 0.0, 0.13):
        k.chamfer((x, -0.31, 0.105), (0.13, 0.09, 0.065), c, "root", bevel=0.35)


@kit.gear("b85_shoulder_boards", hands="")
def g_shoulder_boards(k, J, u):
    c = u.get("boards", "gold")
    for sx in (-1, 1):
        k.box((sx * 0.12, 0.0, 0.7), (0.07, 0.11, 0.015), c, "spine", rot=(0, sx * 18, 0))
    for i in range(3):
        k.box((0.05, -0.081, 0.63 - i * 0.022), (0.04, 0.008, 0.012), ("red", "gold", "b85_olive_light")[i], "spine")


@kit.gear("b85_medbag", hands="")
def g_medbag(k, J, u):
    c = u.get("medbag", "b85_canvas")
    k.chamfer((0.14, -0.02, 0.43), (0.06, 0.14, 0.11), c, "spine", bevel=0.2)
    k.box((0.172, -0.02, 0.44), (0.006, 0.06, 0.016), "white", "spine")
    k.box((0.172, -0.02, 0.44), (0.006, 0.016, 0.06), "white", "spine")
    k.box((0.172, -0.02, 0.44), (0.008, 0.05, 0.012), "red", "spine")
    k.box((0.172, -0.02, 0.44), (0.008, 0.012, 0.05), "red", "spine")
    k.box((0, -0.08, 0.575), (0.03, 0.012, 0.3), shade(c), "spine", rot=(0, -38, 0))


@kit.gear("b85_stakes", hands="")
def g_stakes(k, J, u):
    """A bundle of sharpened bamboo stakes slung on the back."""
    for i, x in enumerate((-0.05, -0.02, 0.01, 0.04, 0.06)):
        p0 = V((x, 0.12, 0.4))
        p1 = V((x * 1.4 - 0.04, 0.15, 0.86 + 0.03 * (i % 2)))
        k.cyl(p0, p1, 0.011, 0.009, 5, "b85_bamboo", "spine")
        k.cyl(p1, p1 + (p1 - p0).normalized() * 0.06, 0.009, 0.0, 5, "b85_bamboo_dark", "spine")
    k.box((0, 0.13, 0.55), (0.16, 0.03, 0.025), "leather_dark", "spine")


@kit.gear("b85_armour", hands="")
def g_armour(k, J, u):
    """Power armour plates over the body: chest carapace, abdomen bands, back pack with
    thrusters and glow, thigh + knee plates, forearm housings."""
    c, tr, g = u.get("armour", "b85_gunmetal"), u.get("armour_trim", "b85_gunmetal_dark"), u.get("glow", "glow_cyan")
    bulk = u.get("armour_bulk", 1.0)
    k.chamfer((0, -0.01, 0.6), (0.27 * bulk, 0.19 * bulk, 0.18), c, "spine", bevel=0.25, taper=(1.1, 1))
    k.box((0, -0.1 * bulk, 0.62), (0.12, 0.012, 0.05), g, "spine", taper=(0.6, 1))
    for i, z in enumerate((0.5, 0.465)):
        k.chamfer((0, -0.005, z), (0.2 - i * 0.01, 0.15, 0.035), tr, "spine", bevel=0.3)
    if u.get("armour_pack", True):
        k.chamfer((0, 0.12 * bulk, 0.6), (0.2, 0.09, 0.2), tr, "spine", bevel=0.25)
        for sx in (-1, 1):
            k.cyl((sx * 0.06, 0.15 * bulk, 0.52), (sx * 0.06, 0.15 * bulk, 0.46), 0.03, 0.04, 8, c, "spine")
            k.cyl((sx * 0.06, 0.15 * bulk, 0.46), (sx * 0.06, 0.15 * bulk, 0.45), 0.034, 0.034, 8, g, "spine")
    for s in "RL":
        hip, knee, ank = J["hip_" + s], J["knee_" + s], J["ankle_" + s]
        d = (knee - hip).normalized()
        k.chamfer(None, (0.1, 0.1, (knee - hip).length * 0.7), c, "thigh." + s, bevel=0.3,
                  mat=T(hip.lerp(knee, 0.45) + V((0, -0.012, 0))) @ kit.frame(d))
        k.chamfer(knee + V((0, -0.035, 0.0)), (0.075, 0.05, 0.075), tr, "shin." + s, bevel=0.35)
        d2 = (ank - knee).normalized()
        k.chamfer(None, (0.09, 0.095, (ank - knee).length * 0.65), c, "shin." + s, bevel=0.3,
                  mat=T(knee.lerp(ank, 0.5) + V((0, -0.01, 0))) @ kit.frame(d2))
        el, wr = J["elbow_" + s], J["wrist_" + s]
        d3 = (wr - el).normalized()
        k.chamfer(None, (0.08, 0.08, (wr - el).length * 0.7), c, "forearm." + s, bevel=0.3,
                  mat=T(el.lerp(wr, 0.5)) @ kit.frame(d3))


@kit.gear("b85_cyber", hands="")
def g_cyber(k, J, u):
    """Cybernetic implants: a mechanical left forearm with glow joints, a face plate with a
    glowing eye, spine ports."""
    m, g = u.get("cyber_metal", "b85_steel"), u.get("glow", "glow_cyan")
    el, wr = J["elbow_L"], J["wrist_L"]
    d = (wr - el).normalized()
    k.chamfer(None, (0.07, 0.07, (wr - el).length * 0.85), m, "forearm.L", bevel=0.25,
              mat=T(el.lerp(wr, 0.5)) @ kit.frame(d))
    k.ico(el, 0.04, g, "forearm.L")
    k.box((-0.05, -0.1, 0.85), (0.07, 0.02, 0.09), m, "head")
    k.box((-0.045, -0.113, 0.845), (0.03, 0.01, 0.02), u.get("cyber_eye", "glow_red"), "head")
    for z in (0.5, 0.56, 0.62):
        k.box((0, 0.082, z), (0.05, 0.02, 0.025), m, "spine")
        k.box((0, 0.093, z), (0.02, 0.008, 0.01), g, "spine")


# =====================================================================================
# Firearms (held in both hands: the right hand on the grip, the left on the fore-end)
# =====================================================================================
GUN_FROM_GEAR = {}


def _gun_body(k, G, u, style, bone="hand.R"):
    """Model a long gun in the gun frame (y forward from the right hand, z up). Returns
    the muzzle point (local)."""
    wd, mt = u.get("gun_wood", "wood"), u.get("gun_metal", "b85_gunmetal")
    g = u.get("gun_glow", "glow_cyan")
    if style in ("mosin", "sks", "garand", "sniper", "carbine"):
        long_ = style in ("mosin", "sniper")
        L = 0.56 if long_ else 0.48
        if style == "carbine":
            L = 0.4
        gbox(k, G, (0, -0.12, 0.012), (0.03, 0.2, 0.05), wd, bone, taper=(1, 0.75), rot=(-6, 0, 0))   # butt
        gbox(k, G, (0, -0.215, 0.004), (0.034, 0.015, 0.06), shade(wd), bone)
        gbox(k, G, (0, 0.02, 0.03), (0.03, 0.12, 0.035), wd, bone)                                     # wrist
        gbox(k, G, (0, (0.08 + L * 0.8) / 2, 0.034), (0.032, L * 0.8 - 0.08, 0.034), wd, bone)          # fore-stock
        gbox(k, G, (0, 0.06, 0.054), (0.026, 0.1, 0.022), mt, bone)                                    # receiver
        k.stud(G @ V((-0.022, 0.03, 0.058)), 0.012, mt, bone)                                          # bolt knob
        gcyl(k, G, (0, 0.08, 0.055), (0, L, 0.055), 0.009, 0.008, 6, mt, bone)
        gbox(k, G, (0, L - 0.02, 0.07), (0.006, 0.012, 0.02), mt, bone)
        if style in ("sks", "garand"):
            gbox(k, G, (0, 0.06, 0.015), (0.022, 0.05, 0.03), mt, bone)                                # mag well
        if style == "sniper" or u.get("scope"):
            gcyl(k, G, (0, -0.03, 0.09), (0, 0.15, 0.09), 0.017, 0.017, 8, "black", bone)
            gcyl(k, G, (0, 0.15, 0.09), (0, 0.18, 0.09), 0.022, 0.022, 8, "black", bone)
            gcyl(k, G, (0, -0.05, 0.09), (0, -0.03, 0.09), 0.02, 0.017, 8, "black", bone)
            for y in (0.02, 0.1):
                gbox(k, G, (0, y, 0.072), (0.012, 0.012, 0.025), mt, bone)
        muzzle = V((0, L + 0.01, 0.055))
        if u.get("bayonet"):
            gcyl(k, G, (0.012, L - 0.05, 0.03), (0.012, L + 0.16, 0.03), 0.006, 0.0, 4, "iron", bone)
        return muzzle
    if style in ("ak", "fal"):
        gbox(k, G, (0, -0.12, 0.02), (0.03, 0.19, 0.05), wd if style == "ak" else mt, bone, taper=(1, 0.75),
             rot=(-8, 0, 0))
        gbox(k, G, (0, -0.21, 0.008), (0.034, 0.014, 0.062), shade(wd), bone)
        gbox(k, G, (0, -0.005, -0.02), (0.024, 0.03, 0.06), wd if style == "ak" else mt, bone, rot=(-18, 0, 0))
        gbox(k, G, (0, 0.06, 0.045), (0.036, 0.17, 0.048), mt, bone)                                   # receiver
        gbox(k, G, (0, 0.06, 0.072), (0.03, 0.15, 0.01), shade(mt), bone)
        gbox(k, G, (0, 0.1, -0.005), (0.026, 0.04, 0.06), mt, bone, rot=(12, 0, 0))                     # magazine
        gbox(k, G, (0, 0.118, -0.05), (0.026, 0.038, 0.05), mt, bone, rot=(28, 0, 0))
        gbox(k, G, (0, 0.21, 0.04), (0.04, 0.13, 0.04), wd if style == "ak" else "black", bone)        # handguard
        gcyl(k, G, (0, 0.2, 0.068), (0, 0.3, 0.068), 0.01, 0.01, 6, mt, bone)                          # gas tube
        gcyl(k, G, (0, 0.27, 0.045), (0, 0.44, 0.045), 0.009, 0.009, 6, mt, bone)
        gbox(k, G, (0, 0.4, 0.065), (0.008, 0.012, 0.03), mt, bone)
        gcyl(k, G, (0, 0.44, 0.045), (0, 0.47, 0.045), 0.012, 0.011, 6, mt, bone)
        if u.get("bayonet"):
            gcyl(k, G, (0, 0.4, 0.02), (0, 0.58, 0.02), 0.007, 0.0, 4, "iron", bone)
        return V((0, 0.475, 0.045))
    if style == "lmg":  # RPD / PK: long barrel, drum, bipod
        gbox(k, G, (0, -0.13, 0.02), (0.032, 0.18, 0.055), wd, bone, taper=(1, 0.75), rot=(-6, 0, 0))
        gbox(k, G, (0, 0.0, -0.02), (0.024, 0.03, 0.06), wd, bone, rot=(-18, 0, 0))
        gbox(k, G, (0, 0.07, 0.045), (0.042, 0.2, 0.055), mt, bone)
        gcyl(k, G, (-0.0, 0.08, -0.03), (0.0, 0.08, 0.02), 0.05, 0.05, 10, mt, bone)                    # drum
        gbox(k, G, (0, 0.23, 0.045), (0.04, 0.12, 0.042), wd, bone)
        gcyl(k, G, (0, 0.27, 0.05), (0, 0.6, 0.05), 0.011, 0.01, 6, mt, bone)
        gbox(k, G, (0, 0.1, 0.09), (0.012, 0.06, 0.02), mt, bone)                                      # carry handle
        for sx in (-1, 1):
            gcyl(k, G, (sx * 0.01, 0.52, 0.04), (sx * 0.035, 0.36, -0.02), 0.006, 0.006, 4, mt, bone)
        return V((0, 0.61, 0.05))
    if style == "laser":  # sci-fi rifle: chunky body, glowing cells, emitter
        gbox(k, G, (0, -0.12, 0.02), (0.035, 0.18, 0.05), mt, bone, taper=(1, 0.7))
        gbox(k, G, (0, -0.005, -0.02), (0.026, 0.035, 0.06), shade(mt), bone, rot=(-15, 0, 0))
        gcham(k, G, (0, 0.12, 0.045), (0.05, 0.3, 0.07), u.get("gun_body", mt), bone, bevel=0.25)
        for sx in (-1, 1):
            gbox(k, G, (sx * 0.027, 0.12, 0.05), (0.006, 0.18, 0.018), g, bone)
        gcham(k, G, (0, 0.06, 0.095), (0.03, 0.09, 0.03), "black", bone, bevel=0.3)
        gcyl(k, G, (0, 0.27, 0.045), (0, 0.4, 0.045), 0.016, 0.012, 6, shade(mt), bone)
        gcyl(k, G, (0, 0.4, 0.045), (0, 0.42, 0.045), 0.02, 0.02, 8, g, bone)
        return V((0, 0.425, 0.045))
    if style == "plasma":  # bulbous plasma chamber with coil rings
        gbox(k, G, (0, -0.11, 0.02), (0.035, 0.16, 0.05), mt, bone, taper=(1, 0.7))
        gbox(k, G, (0, -0.005, -0.02), (0.026, 0.035, 0.06), shade(mt), bone, rot=(-15, 0, 0))
        gcham(k, G, (0, 0.07, 0.045), (0.05, 0.16, 0.06), u.get("gun_body", mt), bone, bevel=0.3)
        k.ico(G @ V((0, 0.2, 0.05)), 0.045, g, bone)
        for y in (0.17, 0.23):
            gcyl(k, G, (0, y - 0.008, 0.05), (0, y + 0.008, 0.05), 0.05, 0.05, 8, mt, bone)
        gcyl(k, G, (0, 0.25, 0.05), (0, 0.38, 0.05), 0.02, 0.014, 6, mt, bone)
        return V((0, 0.385, 0.05))
    if style == "bio":  # organic alien gun: segmented chitin tube, glowing sacs
        c = u.get("gun_body", "b85_chitin")
        gbox(k, G, (0, -0.1, 0.02), (0.04, 0.16, 0.06), c, bone, taper=(0.7, 0.7))
        for i in range(4):
            y = 0.0 + i * 0.09
            gcyl(k, G, (0, y, 0.045), (0, y + 0.085, 0.045), 0.035 - i * 0.004, 0.03 - i * 0.004, 7,
                 c if i % 2 == 0 else shade(c), bone)
        for y in (0.06, 0.16):
            k.ico(G @ V((0.0, y, 0.0)), 0.03, g, bone)
        gcyl(k, G, (0, 0.36, 0.045), (0, 0.42, 0.045), 0.02, 0.03, 7, c, bone)
        return V((0, 0.425, 0.045))
    if style == "rail":  # two parallel rails with a glowing core
        gbox(k, G, (0, -0.11, 0.02), (0.035, 0.16, 0.05), mt, bone, taper=(1, 0.7))
        gbox(k, G, (0, -0.005, -0.02), (0.026, 0.035, 0.06), shade(mt), bone, rot=(-15, 0, 0))
        gcham(k, G, (0, 0.06, 0.045), (0.05, 0.14, 0.06), u.get("gun_body", mt), bone, bevel=0.25)
        for sz in (-1, 1):
            gbox(k, G, (0, 0.27, 0.045 + sz * 0.022), (0.03, 0.3, 0.012), mt, bone)
        gbox(k, G, (0, 0.25, 0.045), (0.01, 0.24, 0.012), g, bone)
        return V((0, 0.42, 0.045))
    raise KeyError(f"unknown gun {style!r}")


def _place_flash_bone(k, u, name, p, d, parent):
    u["_extra_bones"].append((name, V(p), V(p) + V(d).normalized() * 0.05, parent))


def _unit_bone(k, u, name, head, tail, parent):
    """Bone added by humanoid gear whose geometry is modelled in the figure's ground frame."""
    k.xf[k.full(name)] = _M0(k)
    u["_extra_bones"].append((name, V(head), V(tail), parent))


# humanoid gear: flash geometry in body space (xf of the parent), bone created with the
# humanoid's bones (after the gear)
def _gear_flash(k, u, p, d, parent, size=0.05, col="glow_orange", col2="glow_gold", name="b85_flash"):
    p, d = V(p), V(d).normalized()
    k.xf[k.full(name)] = k.xf[k.full(parent)]
    k.leaf(p, d, size * 2.4, size, size * 0.8, col, name, mid=0.3)
    k.ico(p + d * size * 0.45, size * 0.7, col2, name)
    k.scaled.add(k.full(name))
    _place_flash_bone(k, u, name, p, d, parent)


@kit.gear("b85_rifle", hands="LR")
def g_rifle(k, J, u):
    """Long gun from the right hand toward the left (the pose puts the left hand on the
    fore-end). gun: ak | mosin | sks | garand | carbine | fal | sniper | lmg | laser | plasma |
    bio | rail. Sets sword_dir (the item's line for the attack IK) and adds the muzzle flash."""
    wr, wl = J["wrist_R"], J["wrist_L"]
    d = (wl - wr).normalized()
    u["sword_dir"] = tuple(d)
    G = gframe(wr + V((0, 0, -0.01)), d) @ Matrix.Scale(u.get("gun_scale", 1.2), 4)
    style = u.get("gun", "ak")
    m = _gun_body(k, G, u, style)
    if u.get("sling_strap", True) and style in ("mosin", "sks", "ak", "sniper", "garand", "carbine"):
        gcyl(k, G, (0.02, -0.18, 0.0), (0.02, 0.3, 0.025), 0.004, 0.004, 3, "leather_dark", "hand.R")
    sci = style in ("laser", "plasma", "bio", "rail")
    _gear_flash(k, u, G @ m, d, "hand.R", size=0.06 if style == "lmg" else 0.05,
                col=u.get("gun_glow", "glow_cyan") if sci else "glow_orange",
                col2="glow_white" if sci else "glow_gold")
    burst = u.get("attack") == "b85_burst" or style == "lmg"
    add_flash_part(k, ["b85_flash"], BURST if burst else (IMPACT,), jolt=["hand.R"] if burst else [],
                   jolt_deg=4.0)


@kit.gear("b85_pistol", hands="R")
def g_pistol(k, J, u):
    """Pistol (or a flare pistol: pistol="flare", the flare flies skyward)."""
    w = J["wrist_R"]
    fd = (J["wrist_R"] - J["elbow_R"]).normalized()
    d = V(u.get("pistol_dir", tuple(fd))).normalized()
    u["sword_dir"] = tuple(d)
    G = gframe(w, d)
    flare = u.get("pistol") == "flare"
    mt = u.get("gun_metal", "b85_gunmetal" if not flare else "glow_orange")
    gbox(k, G, (0, 0.0, -0.01), (0.024, 0.03, 0.06), "black" if not flare else "b85_gunmetal", "hand.R",
         rot=(-15, 0, 0))
    if flare:
        gcyl(k, G, (0, -0.01, 0.035), (0, 0.13, 0.035), 0.022, 0.022, 8, "red", "hand.R")
        gcyl(k, G, (0, 0.12, 0.035), (0, 0.135, 0.035), 0.025, 0.025, 8, "b85_gunmetal", "hand.R")
        m = V((0, 0.14, 0.035))
        kit.add_proj(u, G @ m, d)
        k.cyl(G @ m - d * 0.03, G @ m + d * 0.01, 0.018, 0.018, 6, "glow_red", "proj")
        k.ico(G @ m + d * 0.02, 0.03, "glow_red", "proj")
        _gear_flash(k, u, G @ m, d, "hand.R", size=0.04, col="glow_red", col2="glow_gold")
    else:
        gbox(k, G, (0, 0.04, 0.03), (0.026, 0.11, 0.03), mt, "hand.R")
        gcyl(k, G, (0, 0.09, 0.03), (0, 0.11, 0.03), 0.007, 0.007, 6, "black", "hand.R")
        m = V((0, 0.11, 0.03))
        _gear_flash(k, u, G @ m, d, "hand.R", size=0.035)
    add_flash_part(k, ["b85_flash"], (IMPACT,), jolt=["hand.R"], jolt_deg=12.0)
    if u.get("holster", True) and not flare:
        k.box((-0.12, 0.0, 0.42), (0.03, 0.06, 0.09), "leather", "spine")


@kit.gear("b85_launcher", hands="LR")
def g_launcher(k, J, u):
    """Shoulder-fired tube: rpg (RPG-7 with its warhead), b40 (the Vietnamese copy),
    strela (long MANPADS tube aimed skyward). The warhead / missile is the projectile."""
    wr, wl = J["wrist_R"], J["wrist_L"]
    d = (wl - wr).normalized()
    u["sword_dir"] = tuple(d)
    style = u.get("launcher", "rpg")
    G = gframe(wr, d)
    tube = u.get("tube_color", "b85_olive_dark" if style == "strela" else "b85_gunmetal")
    z = 0.075
    if style == "strela":
        gcyl(k, G, (0, -0.32, z), (0, 0.42, z), 0.035, 0.035, 8, tube, "hand.R")
        gcyl(k, G, (0, -0.34, z), (0, -0.3, z), 0.042, 0.042, 8, "black", "hand.R")
        gcyl(k, G, (0, 0.4, z), (0, 0.44, z), 0.04, 0.04, 8, "black", "hand.R")
        gbox(k, G, (0, -0.0, 0.0), (0.024, 0.03, 0.08), "black", "hand.R", rot=(-10, 0, 0))
        gbox(k, G, (0.04, 0.02, z), (0.04, 0.1, 0.05), "b85_gunmetal", "hand.R")          # gripstock / seeker box
        m = V((0, 0.44, z))
        kit.add_proj(u, G @ m, d)
        k.cyl(G @ m - d * 0.05, G @ m + d * 0.05, 0.028, 0.028, 6, "b85_white", "proj")
        k.cyl(G @ m + d * 0.05, G @ m + d * 0.1, 0.028, 0.0, 6, "red", "proj")
    else:
        L0, L1 = -0.4, 0.3
        gcyl(k, G, (0, L0 + 0.06, z), (0, L1, z), 0.028, 0.028, 8, tube, "hand.R")
        gcyl(k, G, (0, L0, z), (0, L0 + 0.08, z), 0.04, 0.03, 8, tube, "hand.R")                 # venturi
        gcyl(k, G, (0, -0.05, z), (0, 0.12, z), 0.034, 0.034, 8, u.get("gun_wood", "wood"), "hand.R")  # heat guard
        gbox(k, G, (0, 0.0, 0.0), (0.024, 0.03, 0.08), "black", "hand.R", rot=(-10, 0, 0))
        gbox(k, G, (0, 0.2, 0.01), (0.024, 0.03, 0.07), "black", "hand.R", rot=(-10, 0, 0))
        gbox(k, G, (-0.04, 0.05, z + 0.02), (0.02, 0.06, 0.04), "black", "hand.R")                # sight
        m = V((0, L1, z))
        kit.add_proj(u, G @ m, d)
        hc = u.get("warhead", "b85_olive")
        k.cyl(G @ m - d * 0.06, G @ m + d * 0.03, 0.016, 0.03, 6, hc, "proj")
        k.cyl(G @ m + d * 0.03, G @ m + d * 0.1, 0.045, 0.045, 7, hc, "proj")
        k.cyl(G @ m + d * 0.1, G @ m + d * 0.19, 0.045, 0.0, 7, hc, "proj")
    _gear_flash(k, u, G @ V((0, -0.42 if style != "strela" else -0.35, z)), -d, "hand.R", size=0.06,
                name="b85_flash")                                                                  # back-blast
    add_flash_part(k, ["b85_flash"], (IMPACT,), jolt=["hand.R"], jolt_deg=5.0)


@kit.gear("b85_mortar", hands="LR")
def g_mortar(k, J, u):
    """Mortar on its baseplate and bipod in front of the (kneeling) gunner, a round in his
    hands. The fired round is the projectile; flash at the muzzle."""
    base = V(u.get("mortar_at", (0.02, -0.26, 0.0)))
    d = V(u.get("mortar_dir", (0.0, -0.45, 1))).normalized()
    L = u.get("mortar_len", 0.5)
    tube = u.get("tube_color", "b85_olive_dark")
    k.cyl(base + V((0, 0, 0.0)), base + V((0, 0, 0.025)), 0.1, 0.09, 8, "b85_gunmetal", "root")
    top = base + d * L
    k.cyl(base + d * 0.02, top, 0.035, 0.033, 8, tube, "root")
    k.cyl(top - d * 0.02, top, 0.04, 0.04, 8, shade(tube), "root")
    mid = base + d * L * 0.62
    for sx in (-1, 1):
        k.cyl(mid, V((base.x + sx * 0.12, base.y - 0.2, 0.0)), 0.009, 0.009, 4, "b85_gunmetal", "root")
    k.cyl(mid + V((-0.08, 0, 0)), mid + V((0.08, 0, 0)), 0.012, 0.012, 4, "b85_gunmetal", "root")
    k.box(mid + V((0.07, 0.02, 0.01)), (0.04, 0.04, 0.04), "black", "root")                       # sight
    # the round in the hand (next round) and the round fired (projectile, from the muzzle)
    w = (J["wrist_R"] + J["wrist_L"]) / 2
    k.cyl(w + V((-0.0, -0.03, -0.05)), w + V((0, -0.03, 0.1)), 0.026, 0.026, 6, u.get("shell", "b85_olive"),
          "hand.R")
    k.cyl(w + V((0, -0.03, 0.1)), w + V((0, -0.03, 0.14)), 0.026, 0.0, 6, "iron", "hand.R")
    pb = to_body(k, top, "spine")
    db = ((k.xf[k.full("spine")].inverted() @ _M0(k)).to_3x3() @ d).normalized()
    kit.add_proj(u, pb, db, parent="root")
    k.cyl(pb - db * 0.05, pb + db * 0.04, 0.026, 0.026, 6, u.get("shell", "b85_olive"), "proj")
    k.cyl(pb + db * 0.04, pb + db * 0.09, 0.026, 0.0, 6, "iron", "proj")
    _unit_bone(k, u, "b85_flash", top, top + d * 0.05, "root")
    k.leaf(top, d, 0.14, 0.06, 0.05, "glow_orange", "b85_flash", mid=0.3)
    k.ico(top + d * 0.03, 0.045, "glow_gold", "b85_flash")
    k.scaled.add(k.full("b85_flash"))
    add_flash_part(k, ["b85_flash"], (IMPACT + 0.03,))


@kit.gear("b85_hmg", hands="LR")
def g_hmg(k, J, u):
    """DShK heavy machine gun on a tripod in front of the kneeling gunner; the gun (its own
    bone, child of the root) recoils with each round of the burst."""
    wr, wl = J["wrist_R"], J["wrist_L"]
    grip = to_local(k, (wr + wl) / 2)                               # ground frame
    d = V(u.get("hmg_dir", (0.0, -1, 0.06))).normalized()
    G = gframe(grip, d)
    mt = u.get("gun_metal", "b85_gunmetal")
    bone = "b85_gun"
    mount = G @ V((0, 0.16, -0.03))
    _unit_bone(k, u, bone, mount, mount + d * 0.1, "root")
    gbox(k, G, (0, 0.02, 0.0), (0.09, 0.05, 0.03), mt, bone)                      # spade grips
    for sx in (-1, 1):
        gbox(k, G, (sx * 0.04, 0.0, -0.01), (0.018, 0.018, 0.05), "black", bone)
    gcham(k, G, (0, 0.14, 0.02), (0.07, 0.2, 0.08), mt, bone, bevel=0.2)          # receiver
    gbox(k, G, (0.05, 0.14, 0.03), (0.04, 0.08, 0.06), u.get("ammo_box", "b85_olive"), bone)
    gcyl(k, G, (0, 0.24, 0.025), (0, 0.66, 0.025), 0.02, 0.016, 8, mt, bone)
    for y in (0.3, 0.36, 0.42):  # cooling fins
        gcyl(k, G, (0, y, 0.025), (0, y + 0.02, 0.025), 0.03, 0.03, 8, shade(mt), bone)
    gcyl(k, G, (0, 0.62, 0.025), (0, 0.7, 0.025), 0.03, 0.025, 8, shade(mt), bone)  # muzzle brake
    gbox(k, G, (0, 0.2, 0.09), (0.02, 0.02, 0.06), mt, bone)                      # AA ring sight post
    k.cyl(mount, V((mount.x, mount.y, 0.0)) + V((0, 0, 0.12)), 0.018, 0.018, 6, mt, "root")
    for a in (90, 210, 330):
        o = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.22
        k.cyl(V((mount.x, mount.y, 0.13)), V((mount.x, mount.y, 0.0)) + o, 0.012, 0.012, 4, mt, "root")
    m = G @ V((0, 0.71, 0.025))
    _unit_bone(k, u, "b85_flash", m, m + d * 0.05, bone)
    k.leaf(m, d, 0.16, 0.07, 0.05, "glow_orange", "b85_flash", mid=0.3)
    k.ico(m + d * 0.03, 0.05, "glow_gold", "b85_flash")
    k.scaled.add(k.full("b85_flash"))
    add_flash_part(k, ["b85_flash"], BURST, recoil=[bone], recoil_dist=0.025, axis=tuple(-d))
    u["attack"] = u.get("attack", "b85_hmg")


@kit.gear("b85_grenade", hands="R")
def g_grenade(k, J, u):
    """Stick grenade (thrown with the javelin throw)."""
    w = J["wrist_R"]
    d = V(u.get("jav_dir", (0, -0.6, 0.6))).normalized()
    kit.add_proj(u, w, d)
    k.cyl(w - d * 0.05, w + d * 0.1, 0.012, 0.012, 6, "wood", "proj")
    k.cyl(w + d * 0.1, w + d * 0.17, 0.032, 0.032, 8, u.get("grenade", "b85_olive_dark"), "proj")
    for x in (-0.03, 0.0, 0.03):  # spare grenades in the belt
        k.cyl(V((x - 0.01, -0.09, 0.44)), V((x - 0.01, -0.09, 0.53)), 0.01, 0.01, 5, "wood", "spine")


@kit.gear("b85_satchel", hands="R")
def g_satchel(k, J, u):
    """Satchel charge (a canvas bag of explosive, thrown)."""
    w = J["wrist_R"]
    d = V(u.get("jav_dir", (0, -0.6, 0.6))).normalized()
    kit.add_proj(u, w, d)
    c = u.get("satchel_color", "b85_canvas")
    k.chamfer(w + V((0, 0, -0.08)), (0.09, 0.06, 0.1), c, "proj", bevel=0.2)
    k.box(w + V((0, 0, -0.03)), (0.02, 0.01, 0.07), "leather_dark", "proj")
    k.cyl(w + V((0, -0.03, -0.04)), w + V((0, -0.03, -0.12)), 0.006, 0.006, 3, "red", "proj")


@kit.gear("b85_aidpack", hands="R")
def g_aidpack(k, J, u):
    """A field dressing / aid pack (the medic tosses it to the wounded)."""
    w = J["wrist_R"]
    d = V(u.get("jav_dir", (0, -0.6, 0.6))).normalized()
    kit.add_proj(u, w, d)
    k.chamfer(w + V((0, -0.02, 0.03)), (0.07, 0.05, 0.05), "white", "proj", bevel=0.2)
    k.box(w + V((0, -0.047, 0.03)), (0.04, 0.006, 0.012), "red", "proj")
    k.box(w + V((0, -0.047, 0.03)), (0.012, 0.006, 0.04), "red", "proj")


@kit.gear("b85_shovel", hands="R")
def g_shovel(k, J, u):
    """Entrenching tool / pick (the tunnel engineer's chop)."""
    w = J["wrist_R"]
    d = V(u.get("club_dir", (0.05, -0.3, 1))).normalized()
    k.cyl(w - d * 0.1, w + d * 0.36, 0.013, 0.012, 6, "wood", "hand.R")
    head = w + d * 0.36
    if u.get("tool", "shovel") == "pick":
        side = V((0, -1, 0)) - d * d.y
        side.normalize()
        k.cyl(head - side * 0.15, head + side * 0.15, 0.016, 0.006, 5, "iron", "hand.R")
    else:
        k.box(None, (0.11, 0.015, 0.14), u.get("blade", "iron_dark"), "hand.R", taper=(0.8, 1),
              mat=basis_mat(V((1, 0, 0)), d.cross(V((1, 0, 0))).normalized(), d, head + d * 0.07))


@kit.gear("b85_plasma_sword", hands="R")
def g_plasma_sword(k, J, u):
    """Energy blade: metal hilt, a glowing core inside a translucent-looking blade."""
    w = J["wrist_R"]
    fd = (J["wrist_R"] - J["elbow_R"]).normalized()
    d = V(u.get("sword_dir", tuple(fd + V((0, -0.4, 0.6))))).normalized()
    u["sword_dir"] = tuple(d)
    hilt = u.get("hilt", "b85_gunmetal")
    k.cyl(w - d * 0.06, w + d * 0.05, 0.016, 0.016, 6, hilt, "hand.R")
    side = d.cross(V((0, 1, 0))) if abs(d.y) < 0.9 else V((1, 0, 0))
    side.normalize()
    k.box(None, (0.09, 0.03, 0.025), u.get("guard", "gold"), "hand.R",
          mat=basis_mat(side, d.cross(side).normalized(), d, w + d * 0.055))
    L = u.get("blade_len", 0.4)
    g, g2 = u.get("blade_glow", "glow_orange"), u.get("blade_core", "glow_white")
    k.leaf(w + d * 0.07, d, L, 0.032, 0.014, g, "hand.R", mid=0.75, side=side)
    k.leaf(w + d * 0.07, d, L * 0.9, 0.012, 0.018, g2, "hand.R", mid=0.7, side=side)


@kit.gear("b85_glaive", hands="R")
def g_glaive(k, J, u):
    """Energy polearm: long metal haft, a glowing crescent blade."""
    w = J["wrist_R"]
    d = V(u.get("spear_dir", (0, -0.12, 1))).normalized()
    Lh, g = u.get("spear_len", 1.3), u.get("spear_grip", 0.4)
    a, b = w - d * Lh * g, w + d * Lh * (1 - g)
    k.cyl(a, b, 0.014, 0.012, 6, u.get("shaft", "gold"), "hand.R")
    for t in (0.3, 0.55):
        p = a.lerp(b, t)
        k.cyl(p - d * 0.015, p + d * 0.015, 0.02, 0.02, 6, u.get("shaft_trim", "b85_gunmetal"), "hand.R")
    gl = u.get("blade_glow", "glow_gold")
    k.leaf(b, d, 0.26, 0.05, 0.012, gl, "hand.R", mid=0.35)
    k.leaf(b, d, 0.22, 0.016, 0.016, "glow_white", "hand.R", mid=0.35)
    side = d.cross(V((1, 0, 0))).normalized()
    k.leaf(b - d * 0.02, (side * 0.8 - d * 0.2).normalized(), 0.12, 0.03, 0.01, gl, "hand.R", mid=0.4)
    k.cyl(a, a - d * 0.06, 0.02, 0.0, 5, u.get("shaft_trim", "b85_gunmetal"), "hand.R")


@kit.gear("b85_power_fist", hands="")
def g_power_fist(k, J, u):
    """Oversized armoured gauntlets with glowing knuckles (shock troops)."""
    c, g = u.get("fist_color", u.get("armour", "b85_gunmetal")), u.get("glow", "glow_cyan")
    for s in "RL":
        w, el = J["wrist_" + s], J["elbow_" + s]
        d = (w - el).normalized()
        R = kit.frame(d)
        k.chamfer(None, (0.1, 0.1, 0.1), c, "hand." + s, bevel=0.25, mat=T(w + d * 0.035) @ R)
        k.chamfer(None, (0.085, 0.085, 0.1), shade(c), "forearm." + s, bevel=0.25, mat=T(w - d * 0.05) @ R)
        k.box(None, (0.08, 0.02, 0.02), g, "hand." + s, mat=T(w + d * 0.088) @ R)


@kit.gear("b85_claws", hands="")
def g_claws(k, J, u):
    """Alien blade-claws growing from both forearms."""
    c = u.get("claw_color", "bone")
    for s in "RL":
        w, el = J["wrist_" + s], J["elbow_" + s]
        d = (w - el).normalized()
        side = d.cross(V((0, 0, 1))) if abs(d.z) < 0.95 else V((1, 0, 0))
        side.normalize()
        for i, o in enumerate((-0.022, 0.0, 0.022)):
            base = w + d * 0.04 + side * o
            dd = (d + V((0, -0.3, 0.25))).normalized()
            k.leaf(base, dd, 0.16 + 0.04 * (i == 1), 0.018, 0.008, c, "hand." + s, mid=0.3)
        k.leaf(el, (el - w).normalized() + V((0, 0.3, 0.3)), 0.1, 0.02, 0.01, c, "forearm." + s, mid=0.3)


@kit.gear("b85_sun_staff", hands="R")
def g_sun_staff(k, J, u):
    """Staff crowned with a sun disc and a plasma orb; the orb is the projectile."""
    w = J["wrist_R"]
    a, b = V((w.x, w.y - 0.02, 0.0)), V((w.x, w.y - 0.04, 1.12))
    k.cyl(a, b, 0.016, 0.014, 6, u.get("staff_color", "gold"), "hand.R")
    for z in (0.5, 0.75):
        p = a.lerp(b, z)
        k.cyl(p, p + V((0, 0, 0.03)), 0.024, 0.024, 6, u.get("staff_trim", "bronze"), "hand.R")
    c = b + V((0, 0, 0.1))
    Y = V((0, 1, 0))
    k.cyl(c - Y * 0.01, c + Y * 0.01, 0.1, 0.1, 12, u.get("staff_color", "gold"), "hand.R")
    for i in range(8):
        ang = math.radians(i * 45)
        dd = V((math.cos(ang), 0, math.sin(ang)))
        k.leaf(c + dd * 0.09, dd, 0.08, 0.02, 0.008, u.get("staff_color", "gold"), "hand.R", side=Y.cross(dd))
    p = c + V((0, -0.03, 0))
    kit.add_proj(u, p, (0, -1, 0.05))
    k.ico(p, 0.05, u.get("orb", "glow_gold"), "proj")
    k.ico(p, 0.035, "glow_white", "proj")


@kit.gear("b85_bicycle", hands="L")
def g_bicycle(k, J, u):
    """Laden supply bicycle wheeled at the porter's left side (the 'steel horses' of Dien
    Bien Phu): sacks hung over the frame, a steering pole; wheels turn on the walk."""
    x0 = u.get("bike_x", 0.27)
    fr = u.get("bike_color", "black")
    R = 0.2
    yf, yb = -0.34, 0.3
    wf, wb = V((x0, yf, R)), V((x0, yb, R))
    for nm, c in (("b85_wheel_f", wf), ("b85_wheel_b", wb)):
        _unit_bone(k, u, nm, c, c + V((0.05, 0, 0)), "root")
        k.ring(c, (1, 0, 0), R, 12, (2 * math.pi * R / 12 * 1.05, 0.03, 0.025), "b85_rubber", nm)
        for i in range(4):
            o = V((0, math.cos(i * math.pi / 4), math.sin(i * math.pi / 4)))
            k.cyl(c - o * R, c + o * R, 0.004, 0.004, 3, "b85_steel", nm)
        k.cyl(c - V((0.02, 0, 0)), c + V((0.02, 0, 0)), 0.02, 0.02, 6, "b85_steel", nm)
    _unit_bone(k, u, "b85_bike", V((x0, 0, 0.2)), V((x0, -0.1, 0.2)), "root")
    seat, head = V((x0, yb - 0.08, 0.5)), V((x0, yf + 0.06, 0.56))
    for p0, p1 in ((wb, seat), (seat, head), (head, wf), (wb, V((x0, 0.0, 0.25))), (V((x0, 0.0, 0.25)), head),
                   (V((x0, 0.0, 0.25)), seat)):
        k.cyl(p0, p1, 0.012, 0.012, 4, fr, "b85_bike")
    k.box(seat + V((0, 0, 0.02)), (0.05, 0.1, 0.02), "leather_dark", "b85_bike")
    k.cyl(head + V((-0.12, 0, 0.05)), head + V((0.12, 0, 0.05)), 0.01, 0.01, 4, fr, "b85_bike")
    sk = u.get("sack", "b85_canvas")
    for sy in (-0.08, 0.1):  # sacks hung over the top tube, both sides
        for sx in (-1, 1):
            k.chamfer(V((x0 + sx * 0.07, sy, 0.38)), (0.08, 0.15, 0.2), sk if sy < 0 else shade(sk), "b85_bike",
                      bevel=0.3)
    k.box(V((x0, 0.0, 0.56)), (0.18, 0.3, 0.05), "b85_bamboo", "b85_bike")
    k.parts.append({"kind": "b85_wheels", "prefix": k.prefix, "names": ["b85_wheel_f", "b85_wheel_b"],
                    "radius": R})


@kit.part_anim("b85_wheels")
def bike_wheels(c, clip, t):
    """Wheels rolled along with the march (whole turns per Walk loop) and the attack surge."""
    P = Pose(c)
    turns = max(1, round(0.9 / (2 * math.pi * c["radius"])))
    if clip == "Walk":
        ang = 360.0 * turns * t
    elif clip == "Attack":
        ang = 120.0 * env(t, [(0, 0), (ANTIC, -0.2), (FOLLOW, 1, ease_out), (1, 1)])
    else:
        return solve(P, c["prefix"])
    for n in c["names"]:
        P.R(n, x=-ang)
    return solve(P, c["prefix"])


@kit.gear("b85_ammo_box", hands="L")
def g_ammo_box(k, J, u):
    w = J["wrist_L"]
    k.box(w + V((0, 0, -0.07)), (0.08, 0.14, 0.1), u.get("ammo_box", "b85_olive"), "hand.L")
    k.box(w + V((0, 0, -0.015)), (0.02, 0.06, 0.02), "black", "hand.L")


@kit.gear("b85_binoculars", hands="L")
def g_binoculars(k, J, u):
    w = J["wrist_L"]
    for sx in (-0.022, 0.022):
        k.cyl(w + V((sx, 0.03, 0.04)), w + V((sx, -0.06, 0.04)), 0.02, 0.022, 6, "black", "hand.L")


@kit.gear("b85_handset", hands="L")
def g_handset(k, J, u):
    """Radio handset held at the ear (the left hand)."""
    w = J["wrist_L"]
    k.box(w + V((-0.02, -0.01, 0.06)), (0.03, 0.04, 0.12), "black", "hand.L", rot=(10, 0, 0))
    k.cyl(w + V((-0.02, 0.0, 0.0)), V((0.12, 0.08, 0.5)), 0.004, 0.004, 3, "black", "hand.L")


@kit.gear("b85_energy_shield", hands="L")
def g_energy_shield(k, J, u):
    """Hexagonal energy shield: metal emitter frame, glowing face."""
    C, U, Vv, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.2)
    pts = [(math.cos(math.radians(30 + 60 * i)) * r, math.sin(math.radians(30 + 60 * i)) * r * 1.15) for i in range(6)]
    k.prism([(x * 1.08, y * 1.08) for x, y in pts], U, Vv, N, C - N * 0.01, 0.02, u.get("shield_rim", "b85_gunmetal"),
            "forearm.L")
    k.prism(pts, U, Vv, N, C + N * 0.004, 0.012, u.get("shield_field", "glow_cyan"), "forearm.L")
    k.cyl(C + N * 0.01, C + N * 0.03, 0.04, 0.03, 6, u.get("shield_rim", "b85_gunmetal"), "forearm.L")


# =====================================================================================
# Poses
# =====================================================================================
TW = -30   # rifle stance: torso bladed so both hands reach the gun, head turned to the front
kit.POSES.update({
    # rifle at the low ready across the body (right hand on the grip, left on the fore-end)
    "b85_rifle": {"twist": TW, "head": (2, 0, 26), "lean": 3,
                  "elbow_R": (-0.21, 0.06, 0.52), "wrist_R": (-0.1, -0.08, 0.5),
                  "elbow_L": (0.17, -0.12, 0.5), "wrist_L": (0.06, -0.26, 0.54),
                  "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    # rifle carried muzzle-up at the port (marksmen, militia)
    "b85_port": {"twist": TW, "head": (0, 0, 26), "lean": 2,
                 "elbow_R": (-0.2, 0.04, 0.5), "wrist_R": (-0.08, -0.1, 0.5),
                 "elbow_L": (0.16, -0.1, 0.52), "wrist_L": (0.02, -0.17, 0.66),
                 "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    # kneeling rifleman / sniper, rifle at the low ready
    "b85_kneel_rifle": {"twist": TW, "head": (2, 0, 26), "lean": 4,
                        "elbow_R": (-0.21, 0.06, 0.52), "wrist_R": (-0.1, -0.08, 0.5),
                        "elbow_L": (0.17, -0.12, 0.5), "wrist_L": (0.06, -0.26, 0.54),
                        "knee_L": (0.1, -0.16, 0.2), "ankle_L": (0.1, -0.12, 0.055)},
    # shoulder-fired tube on the right shoulder
    "b85_shoulder": {"twist": TW, "head": (4, 0, 26), "lean": 2,
                     "elbow_R": (-0.22, -0.02, 0.5), "wrist_R": (-0.12, -0.12, 0.58),
                     "elbow_L": (0.17, -0.14, 0.52), "wrist_L": (-0.02, -0.3, 0.64),
                     "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055),
                     "knee_R": (-0.11, 0.04, 0.21), "ankle_R": (-0.13, 0.08, 0.055)},
    # MANPADS tube raised skyward on the shoulder
    "b85_shoulder_up": {"twist": TW, "head": (-14, 0, 24), "lean": -4,
                        "elbow_R": (-0.22, -0.02, 0.52), "wrist_R": (-0.12, -0.1, 0.6),
                        "elbow_L": (0.16, -0.14, 0.58), "wrist_L": (-0.04, -0.24, 0.78),
                        "knee_L": (0.10, -0.07, 0.22), "ankle_L": (0.11, -0.10, 0.055),
                        "knee_R": (-0.11, 0.04, 0.21), "ankle_R": (-0.13, 0.08, 0.055)},
    # pistol held forward at the ready
    "b85_pistol": {"twist": -10, "head": (0, 0, 10),
                   "elbow_R": (-0.22, -0.06, 0.52), "wrist_R": (-0.17, -0.18, 0.55),
                   "pistol_dir": (0.05, -1, 0.2)},
    # flare pistol / pistol raised to the sky
    "b85_flare": {"twist": -6, "head": (-10, 0, 6),
                  "elbow_R": (-0.22, -0.04, 0.6), "wrist_R": (-0.2, -0.12, 0.72),
                  "pistol_dir": (0.0, -0.6, 1)},
    # radio operator: handset at the left ear, flare pistol low in the right
    "b85_radio": {"twist": -6, "head": (0, 0, 8),
                  "elbow_L": (0.21, -0.06, 0.6), "wrist_L": (0.13, -0.08, 0.78),
                  "elbow_R": (-0.22, -0.04, 0.5), "wrist_R": (-0.2, -0.12, 0.44),
                  "pistol_dir": (0.0, -0.9, 0.4)},
    # mortar / weapon crew kneeling, hands holding a round above the tube
    "b85_mortar": {"lean": 10, "head": (8, 0, 0),
                   "elbow_R": (-0.19, -0.1, 0.52), "wrist_R": (-0.03, -0.2, 0.58),
                   "elbow_L": (0.19, -0.1, 0.52), "wrist_L": (0.05, -0.2, 0.58)},
    # heavy machine gunner kneeling behind the gun, hands on the spade grips
    "b85_hmg": {"lean": 8, "head": (6, 0, 0),
                "elbow_R": (-0.2, -0.08, 0.5), "wrist_R": (-0.05, -0.2, 0.5),
                "elbow_L": (0.2, -0.08, 0.5), "wrist_L": (0.05, -0.2, 0.5)},
    # porter pushing the bicycle by the handlebar (left), right hand ready to throw
    "b85_bike": {"lean": 6, "twist": 6, "head": (0, 0, -6),
                 "elbow_L": (0.22, -0.08, 0.52), "wrist_L": (0.25, -0.2, 0.58),
                 "elbow_R": (-0.21, 0.0, 0.5), "wrist_R": (-0.2, -0.04, 0.38),
                 "jav_dir": (0.02, -0.7, 0.6)},
    # medic / grenadier: throwing hand cocked
    "b85_lob": {"lean": -3, "twist": -16, "head": (0, 0, 14),
                "elbow_R": (-0.25, 0.06, 0.62), "wrist_R": (-0.22, 0.04, 0.76),
                "elbow_L": (0.21, -0.1, 0.56), "wrist_L": (0.16, -0.22, 0.6),
                "jav_dir": (0.02, -0.7, 0.6),
                "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    # engineer with a shovel / pick over the shoulder
    "b85_dig": {"lean": 4, "twist": -8, "head": (0, 0, 6),
                "elbow_R": (-0.23, 0.0, 0.52), "wrist_R": (-0.18, -0.1, 0.56),
                "club_dir": (0.08, 0.25, 1),
                "knee_L": (0.10, -0.06, 0.22), "ankle_L": (0.11, -0.09, 0.055)},
    # power-armoured / robot brawler guard
    "b85_guard": {"lean": 6, "twist": -12, "head": (2, 0, 10),
                  "elbow_R": (-0.23, -0.04, 0.5), "wrist_R": (-0.15, -0.16, 0.6),
                  "elbow_L": (0.23, -0.06, 0.52), "wrist_L": (0.15, -0.2, 0.64),
                  "knee_R": (-0.12, 0.03, 0.21), "ankle_R": (-0.14, 0.08, 0.055),
                  "knee_L": (0.11, -0.07, 0.215), "ankle_L": (0.12, -0.10, 0.055)},
    # alien / beast-like crouch with claws spread
    "b85_claws": {"lean": 14, "twist": -8, "head": (-8, 0, 8),
                  "elbow_R": (-0.26, -0.04, 0.55), "wrist_R": (-0.27, -0.18, 0.6),
                  "elbow_L": (0.26, -0.04, 0.55), "wrist_L": (0.27, -0.18, 0.6),
                  "knee_R": (-0.13, 0.0, 0.21), "ankle_R": (-0.15, 0.06, 0.055),
                  "knee_L": (0.13, -0.06, 0.215), "ankle_L": (0.15, -0.09, 0.055)},
})


# =====================================================================================
# Attacks (house beats: rest -> COCK -> STRIKE -> FOLLOW -> rest)
# =====================================================================================
def _aim_keys(c, aim, wr_off=(0.07, -0.12, 0.03), recoil=0.035, kick=10.0, settle=True, hold=0.05,
              proj=None):
    """Shoulder the weapon (both hands, the left riding its fore-end), hold, fire: the gun
    kicks back and up, the body rocks back; follow-through back on aim."""
    sh = V(c["arms"]["R"][0])
    wr0, wl0 = V(c["arms"]["R"][2]), V(c["arms"]["L"][2])
    g = V(c["grip"]["R"])
    two = c["busy_L"]
    keys = []
    aim = V(aim).normalized()
    for wo, a_up in ((V((0, 0, 0)), 0.0), (V((0, recoil, recoil * 0.4)), math.radians(kick)),
                     (V((0, recoil * 0.25, 0.006)), math.radians(kick * 0.25))):
        P = Pose(c)
        a = (aim + V((0, 0, math.tan(a_up)))).normalized()
        wt = sh + V(wr_off) + wo   # right shoulder: +x = inward
        P.arm("R", dw=tuple(wt - wr0), aim=tuple(a), pole=(1, 0.3, -0.7))
        if two:
            q = g.rotation_difference(a)
            wl = wt + q @ (wl0 - wr0)
            P.arm("L", dw=tuple(wl - wl0), pole=(0.6, -0.3, -1))
        keys.append(P)
    P0, P1, P2 = keys
    if not two:
        kit.off_arm(c, P0, P1, P2)
    # body: settle into the aim, rock back with the shot
    P0.R("spine", x=4, z=-3); P0.R("head", x=6)
    P1.R("spine", x=-5, z=2); P1.R("head", x=-2)
    P2.R("spine", x=1); P2.R("head", x=3)
    if c["mode"] == "foot" and not c.get("kneel"):
        P0.R("hips", tr=(0, 0.004, -0.018))
        for s in "RL":
            P0.R("thigh." + s, x=-7); P0.R("shin." + s, x=14)
        P1.R("hips", tr=(0, 0.02, -0.01))
        P1.R("thigh.R", x=6); P1.R("shin.R", x=6)
        P2.R("hips", tr=(0, 0.008, -0.012))
    elif c["mode"] == "foot":
        P1.R("hips", tr=(0, 0.012, 0.0))
    keys = std_keys(c, P0, P1, P2, hold=hold)
    if proj and c.get("proj_dir"):
        return {"keys": keys, "fly": proj}
    return keys


@kit.attack("b85_fire")
def a_fire(c):
    """Rifle: shoulder it and take aim, fire (kick back and up, the body rocks back), recover."""
    return _aim_keys(c, (0, -1, 0.02))


@kit.attack("b85_burst")
def a_burst(c):
    """Machine gun from the hip/shoulder: braced, a three-round burst (the flash part
    jolts the hands with each round)."""
    return _aim_keys(c, (0, -1, 0.0), recoil=0.02, kick=5.0, hold=0.03)


@kit.attack("b85_rocket")
def a_rocket(c):
    """Shoulder-fired rocket: brace and aim, fire (back-blast, the warhead flies)."""
    return _aim_keys(c, (0, -1, 0.06), wr_off=(0.03, -0.1, 0.0), recoil=0.03, kick=6.0,
                     proj=(IMPACT, 0.2, 3.0, 0.04))


@kit.attack("b85_rocket_up")
def a_rocket_up(c):
    """MANPADS: the tube raised steeply at the sky, the missile streaks up."""
    return _aim_keys(c, (0, -0.75, 0.66), wr_off=(0.03, -0.08, 0.04), recoil=0.03, kick=5.0,
                     proj=(IMPACT, 0.22, 3.2, 0.0))


@kit.attack("b85_pistol")
def a_pistol(c):
    """Pistol: drawn back, then thrust out at arm's length and fired (wrist flicks up)."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.0, -0.12, 0.02), aim=(0.0, -1, 0.15), pole=(1, 0.3, -0.5))
    P1.arm("R", wrist=(-0.05, -0.27, 0.04), aim=(0.0, -1, 0.3), pole=(1, 0.2, -0.5))
    P2.arm("R", wrist=(-0.05, -0.26, 0.03), aim=(0.0, -1, 0.1), pole=(1, 0.2, -0.5))
    kit.off_arm(c, P0, P1, P2)
    keys = body_keys(c, P0, P1, P2, reach=0.4, twist=0.5)
    return keys


@kit.attack("b85_flare")
def a_flare(c):
    """Signaller: crouch with the flare pistol drawn in, then fire it high over the field."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    P0.arm("R", wrist=(0.02, -0.1, -0.05), aim=(0.0, -0.9, 0.4), pole=(1, 0.3, -0.5))
    P1.arm("R", wrist=(-0.03, -0.16, 0.24), aim=(0.0, -0.55, 1), pole=(1, 0.2, -0.3))
    P2.arm("R", wrist=(-0.03, -0.15, 0.22), aim=(0.0, -0.5, 1), pole=(1, 0.2, -0.3))
    if not c["busy_L"]:
        kit.off_arm(c, P0, P1, P2)
    P0.R("spine", x=6); P0.R("head", x=6)
    P1.R("spine", x=-8); P1.R("head", x=-16)
    P2.R("spine", x=-6); P2.R("head", x=-12)
    if c["mode"] == "foot":
        P0.R("hips", tr=(0, 0.01, -0.02))
        for s in "RL":
            P0.R("thigh." + s, x=-8); P0.R("shin." + s, x=16)
        P1.R("hips", tr=(0, 0.0, 0.01))
    keys = std_keys(c, P0, P1, P2)
    if c.get("proj_dir"):
        return {"keys": keys, "fly": (IMPACT, 0.3, 2.0, 0.6)}
    return keys


@kit.attack("b85_mortar")
def a_mortar(c):
    """Mortar: lift the round high over the muzzle, drop it in and duck away (the round
    fires just after), then come back up."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, dw=(0, -0.02, 0.12))
        P1.arm(s, dw=(0, -0.04, -0.08))
        P2.arm(s, dw=(0, 0.06, -0.02))
    P0.R("spine", x=-6); P0.R("head", x=-6)
    P1.R("spine", x=16); P1.R("head", x=10)
    P2.R("spine", x=-4, z=-10); P2.R("head", x=-12, z=12)
    P2.R("hips", tr=(0, 0.02, 0.0))
    keys = std_keys(c, P0, P1, P2)
    if c.get("proj_dir"):
        return {"keys": keys, "fly": (IMPACT + 0.03, 0.3, 3.0, 0.9)}
    return keys


@kit.attack("b85_hmg")
def a_hmg(c):
    """Heavy machine gunner: hunch onto the grips, the burst shakes him, sit back up."""
    P0, P1, P2 = Pose(c), Pose(c), Pose(c)
    for s in "RL":
        P0.arm(s, dw=(0, 0.01, -0.01))
        P1.arm(s, dw=(0, 0.025, 0.004))
        P2.arm(s, dw=(0, 0.015, 0.0))
    P0.R("spine", x=8); P0.R("head", x=8)
    P1.R("spine", x=2); P1.R("head", x=2)
    P2.R("spine", x=4); P2.R("head", x=4)
    P1.R("hips", tr=(0, 0.012, 0))
    return std_keys(c, P0, P1, P2)


@kit.attack("b85_bolt")
def a_bolt(c):
    """Sun priest: the staff raised high, then thrust at the foe; a plasma orb flies."""
    keys = kit.ATTACKS["cast"](c)
    if c.get("proj_dir"):
        return {"keys": keys, "fly": (IMPACT - 0.02, 0.22, 2.6, 0.1)}
    return keys


kit.ATTACK_FROM_GEAR[:0] = [("b85_rifle", "b85_fire"), ("b85_launcher", "b85_rocket"), ("b85_mortar", "b85_mortar"),
                            ("b85_hmg", "b85_hmg"), ("b85_grenade", "throw"), ("b85_satchel", "throw"),
                            ("b85_aidpack", "throw"), ("b85_shovel", "chop"), ("b85_plasma_sword", "swing"),
                            ("b85_glaive", "thrust"), ("b85_power_fist", "punch"), ("b85_claws", "swing"),
                            ("b85_sun_staff", "b85_bolt"), ("b85_pistol", "b85_pistol")]


# =====================================================================================
# Builders: weapon teams, tanks, trucks, drones, hover tanks, mechs, beasts
# =====================================================================================
def _new_kit(u, default=1.0):
    k = kit.Kit(u.get("scale", 1.45 if u.get("boss") else default))
    k.bone("root", (0, 0, 0), (0, 0, 0.1))
    return k


def _boss(k, u, bone, offset=(0, 0, 0), ring_scale=1.0):
    if not u.get("boss"):
        return
    kit.boss_ring(k, {"boss_ring_scale": ring_scale, **u})
    if u.get("boss_banner", True) is not False:
        kit.boss_banner(k, {"boss_banner_offset": offset, **u}, bone=bone)


def team(u):
    """Two-man weapon team: u["crew"] = [spec, spec] (humanoid overrides; "at": (x, y))."""
    k = _new_kit(u)
    for i, c in enumerate(u["crew"]):
        spec = {n: v for n, v in u.items() if n not in ("crew", "type", "build", "scale", "boss")}
        spec.update(c)
        x, y = c.get("at", (0, 0))
        spec["anim_phase"] = spec.get("anim_phase", 0.13 * i)
        kit.humanoid(spec, k, M0=T((x, y, 0)), prefix=f"c{i + 1}_", parent="root")
    return k


def _wheel(k, c, r, w, bone, col="b85_rubber", hub="b85_gunmetal", sides=10, glow=None):
    c = V(c)
    k.cyl(c - V((w / 2, 0, 0)), c + V((w / 2, 0, 0)), r, r, sides, col, bone)
    sx = 1 if c.x > 0 else -1
    k.cyl(c + V((sx * w / 2, 0, 0)), c + V((sx * (w / 2 + 0.006), 0, 0)), r * 0.55, r * 0.5, 6, glow or hub, bone)
    k.box(c + V((sx * (w / 2 + 0.004), 0, 0)), (0.008, r * 1.4, r * 0.25), hub, bone)


TANK_STYLES = {
    # Soviet-pattern MBTs (Iraqi T-72 "Asad Babil", T-55)
    "t72": dict(L=1.0, W=0.58, H=0.15, z=0.24, wheels=6, r=0.065, turret="dome", tw=0.44, tl=0.46, th=0.15,
                gun=0.82, gr=0.022, drums=True, skirt=True, cupola=True, smoke=False),
    "t55": dict(L=0.94, W=0.56, H=0.15, z=0.24, wheels=5, r=0.08, turret="round", tw=0.42, tl=0.42, th=0.17,
                gun=0.7, gr=0.02, drums=True, skirt=False, cupola=True, light=True, extractor=True),
    "wedge": dict(L=1.05, W=0.62, H=0.17, z=0.26, wheels=5, r=0.07, turret="angular", tw=0.46, tl=0.5, th=0.14,
                  gun=0.75, gr=0.02, twin=True, skirt=True, glow_strips=True, sci=True),
    "autonomous": dict(L=0.98, W=0.6, H=0.17, z=0.25, wheels=5, r=0.07, turret="sensor", tw=0.4, tl=0.42, th=0.16,
                       gun=0.66, gr=0.024, skirt=True, glow_strips=True, sci=True, pods=True),
    "solar": dict(L=1.02, W=0.6, H=0.16, z=0.27, wheels=5, r=0.07, turret="round", tw=0.44, tl=0.44, th=0.16,
                  gun=0.7, gr=0.03, skirt=True, glow_strips=True, sci=True, panels=True, coils=True),
    "nanite": dict(L=1.0, W=0.62, H=0.18, z=0.26, wheels=5, r=0.07, turret="blob", tw=0.44, tl=0.46, th=0.18,
                   gun=0.62, gr=0.018, tri=True, skirt=True, sci=True, glow_strips=True),
    "expedition": dict(L=1.06, W=0.6, H=0.2, z=0.32, wheels=3, r=0.13, wheeled=True, turret="angular", tw=0.38,
                       tl=0.42, th=0.13, gun=0.6, gr=0.022, twin=True, sci=True, glow_strips=True, pods=True),
    "chrono": dict(L=1.0, W=0.6, H=0.16, z=0.26, wheels=5, r=0.07, turret="round", tw=0.42, tl=0.44, th=0.15,
                   gun=0.72, gr=0.024, skirt=True, sci=True, glow_strips=True, halo=True, coils=True),
    "patrol": dict(L=0.6, W=0.46, H=0.12, z=0.2, wheels=3, r=0.06, turret="bot", tw=0.3, tl=0.3, th=0.2,
                   gun=0.3, gr=0.016, twin=True, sci=True, skirt=False),
}


def tank_builder(u):
    """Tank (or tracked / wheeled robot) in u["tank_style"] (TANK_STYLES), animated by av.tank.
    Colours: body, body2 (trim / tracks side), glow; u["boss"] adds ring + banner."""
    st = {**TANK_STYLES[u.get("tank_style", "t72")], **u.get("tank", {})}
    k = _new_kit(u)
    C, C2 = u.get("body", "b85_sand"), u.get("body2", shade(u.get("body", "b85_sand")))
    g = u.get("glow", "glow_cyan")
    L, W, H, z = st["L"], st["W"], st["H"], st["z"]
    k.bone("hull", (0, 0.1, z), (0, -0.1, z), "root")
    # hull: lower box + sloped glacis + engine deck
    k.chamfer((0, 0.0, z), (W * 0.82, L, H), C, "hull", bevel=0.18, taper=(1.0, 0.92))
    k.box((0, -L * 0.42, z + H * 0.1), (W * 0.8, L * 0.2, H * 0.9), C, "hull", taper=(1, 0.3), rot=(-20, 0, 0))
    k.box((0, L * 0.3, z + H * 0.55), (W * 0.6, L * 0.3, 0.03), C2, "hull")
    for i in range(3):
        k.box((0, L * 0.22 + i * 0.06, z + H * 0.58), (W * 0.5, 0.02, 0.015), "black", "hull")
    wheels = []
    tr = st["r"]
    if st.get("wheeled"):
        ys = [-L * 0.33, 0.0, L * 0.33]
        for sx in (-1, 1):
            for i, y in enumerate(ys):
                nm = f"wheel.{'L' if sx > 0 else 'R'}{i}"
                c = V((sx * (W * 0.45), y, tr))
                k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
                _wheel(k, c, tr, 0.09, nm, glow=g if st.get("sci") else None)
                wheels.append(nm)
            k.box((sx * W * 0.44, 0, z + H * 0.3), (0.06, L * 0.95, 0.03), C2, "hull")
    else:
        n = st["wheels"]
        for sx in (-1, 1):
            # track run: top + bottom belts, sprocket and idler
            x = sx * W * 0.43
            k.box((x, 0, tr * 2 + 0.01), (0.12, L * 0.98, 0.03), "b85_rubber", "hull")
            k.box((x, 0, 0.015), (0.12, L * 0.86, 0.03), "b85_rubber", "hull")
            for yy in (-L * 0.47, L * 0.47):
                k.cyl(V((x - 0.06, yy, tr + 0.02)), V((x + 0.06, yy, tr + 0.02)), tr * 0.8, tr * 0.8, 8, "b85_rubber",
                      "hull")
            for i in range(n):
                y = -L * 0.38 + L * 0.76 * i / (n - 1)
                nm = f"wheel.{'L' if sx > 0 else 'R'}{i}"
                c = V((x, y, tr + 0.01))
                k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
                _wheel(k, c, tr, 0.1, nm, col=u.get("road_wheel", "b85_gunmetal"), hub=shade(C),
                       glow=g if st.get("sci") else None, sides=8)
                wheels.append(nm)
            if st.get("skirt"):
                k.box((sx * (W * 0.49), -0.02, z - 0.02), (0.02, L * 0.9, tr * 1.6), C, "hull")
                k.box((sx * (W * 0.5), -0.02, z + tr * 0.4), (0.024, L * 0.9, 0.02), C2, "hull")
            else:
                k.box((sx * W * 0.43, 0, z + H * 0.05), (0.14, L * 0.98, 0.02), C2, "hull")       # fender
    if st.get("drums"):
        for sx in (-1, 1):
            k.cyl(V((sx * 0.22, L * 0.5, z + 0.04)), V((sx * 0.05, L * 0.5, z + 0.04)), 0.05, 0.05, 8, C2, "hull")
    if st.get("glow_strips"):
        for sx in (-1, 1):
            k.box((sx * W * 0.415, -0.05, z + H * 0.35), (0.012, L * 0.6, 0.02), g, "hull")
        k.box((0, -L * 0.5, z), (W * 0.5, 0.012, 0.025), g, "hull")
    if st.get("pods"):
        for sx in (-1, 1):
            k.chamfer((sx * W * 0.36, L * 0.25, z + H * 0.75), (0.1, 0.22, 0.1), C2, "hull", bevel=0.2)
            for j in range(2):
                k.cyl((sx * W * 0.36 - 0.02 + j * 0.04, L * 0.14, z + H * 0.75),
                      (sx * W * 0.36 - 0.02 + j * 0.04, L * 0.135, z + H * 0.75), 0.016, 0.016, 6, "glow_red", "hull")
    # turret
    tz = z + H / 2 + st["th"] / 2 - 0.01
    k.bone("turret", (0, 0.04, tz - 0.04), (0, 0.04, tz + 0.1), "hull")
    tw, tl, th = st["tw"], st["tl"], st["th"]
    sh = st["turret"]
    ty = 0.04
    if sh == "dome":
        k.chamfer((0, ty, tz), (tw, tl, th), C, "turret", bevel=0.48, taper=(0.78, 0.8))
        for sx in (-1, 1):
            k.chamfer((sx * tw * 0.25, ty - tl * 0.35, tz), (tw * 0.35, 0.1, th * 0.8), C, "turret", bevel=0.4)
    elif sh == "round":
        k.ico((0, ty, tz), (tw * 0.55, tl * 0.58, th * 0.75), C, "turret", sub=1)
        k.cyl((0, ty, tz - th * 0.45), (0, ty, tz - th * 0.25), tw * 0.5, tw * 0.5, 12, C2, "turret")
    elif sh == "angular":
        k.chamfer((0, ty, tz), (tw, tl, th), C, "turret", bevel=0.15, taper=(0.8, 0.75))
        k.box((0, ty - tl * 0.5, tz - 0.01), (tw * 0.8, 0.12, th * 0.8), C, "turret", taper=(1, 0.3), rot=(-90, 0, 0))
    elif sh == "sensor":
        k.chamfer((0, ty, tz), (tw, tl, th), C, "turret", bevel=0.3, taper=(0.85, 0.85))
        k.cyl((0, ty - tl * 0.45, tz + 0.01), (0, ty - tl * 0.55, tz + 0.01), 0.06, 0.055, 10, "black", "turret")
        k.cyl((0, ty - tl * 0.55, tz + 0.01), (0, ty - tl * 0.56, tz + 0.01), 0.04, 0.04, 10, g, "turret")
    elif sh == "blob":
        k.ico((0, ty, tz), (tw * 0.55, tl * 0.55, th * 0.6), C, "turret", sub=1)
        for sx in (-1, 1):
            k.ico((sx * tw * 0.35, ty + 0.05, tz - 0.01), (0.08, 0.12, 0.07), C2, "turret")
        k.ico((0, ty, tz + th * 0.45), 0.05, g, "turret")
    elif sh == "bot":
        k.chamfer((0, ty, tz), (tw, tl, th), C, "turret", bevel=0.35)
        k.box((0, ty - tl * 0.5, tz + 0.03), (tw * 0.6, 0.02, 0.04), g, "turret")
        k.cyl((0.08, ty, tz + th / 2), (0.1, ty + 0.02, tz + th / 2 + 0.18), 0.006, 0.004, 4, "black", "turret")
    if st.get("cupola"):
        k.cyl((-0.1, ty + 0.05, tz + th * 0.35), (-0.1, ty + 0.05, tz + th * 0.6), 0.06, 0.055, 8, C, "turret")
        k.cyl((-0.1, ty + 0.0, tz + th * 0.68), (-0.1, ty - 0.22, tz + th * 0.7), 0.01, 0.01, 6, "b85_gunmetal",
              "turret")                                                                        # DShK on the cupola
        k.cyl((0.1, ty + 0.06, tz + th * 0.35), (0.1, ty + 0.06, tz + th * 0.5), 0.05, 0.05, 8, C2, "turret")
    if st.get("light"):
        k.cyl((0.16, ty - 0.15, tz + 0.02), (0.16, ty - 0.22, tz + 0.02), 0.035, 0.035, 8, "b85_gunmetal", "turret")
        k.cyl((0.16, ty - 0.22, tz + 0.02), (0.16, ty - 0.225, tz + 0.02), 0.03, 0.03, 8, "glow_white", "turret")
    if st.get("panels"):
        for sx in (-1, 1):
            px = sx * (tw * 0.5 + 0.1)
            k.box((sx * (tw * 0.5 - 0.02), ty + 0.04, tz + th * 0.5), (0.08, 0.05, 0.035), "b85_gunmetal", "turret")
            k.box((px, ty + 0.04, tz + th * 0.5 + 0.01), (0.2, 0.2, 0.014), u.get("panel", "gold"),
                  "turret", rot=(0, sx * -14, 0))
            k.box((px, ty + 0.04, tz + th * 0.5 + 0.019), (0.16, 0.16, 0.01), g, "turret",
                  rot=(0, sx * -14, 0))
    if st.get("halo"):
        k.ring((0, ty, tz + th * 0.2), (0, 0, 1), tw * 0.62, 16, (0.05, 0.02, 0.02), u.get("trim", "gold"), "turret",
               color2=g)
    if st.get("sci"):
        k.cyl((0.12, ty + 0.12, tz + th / 2), (0.13, ty + 0.15, tz + th / 2 + 0.26), 0.006, 0.004, 4, "black",
              "turret")
        k.ico((0.13, ty + 0.15, tz + th / 2 + 0.26), 0.012, g, "turret")
    # gun
    gz = tz + (0.0 if sh != "bot" else 0.0)
    gy0 = ty - tl * 0.45
    k.bone("gun", (0, gy0, gz), (0, gy0 - 0.15, gz), "turret")
    k.box((0, gy0 - 0.02, gz), (0.12, 0.08, 0.09), C2, "gun")                            # mantlet
    GL, gr = st["gun"], st["gr"]
    xs = (-0.05, 0.05) if st.get("twin") else ((-0.06, 0.0, 0.06) if st.get("tri") else (0.0,))
    gc = u.get("gun_color", C if not st.get("sci") else "b85_gunmetal")
    for x in xs:
        k.cyl((x, gy0, gz), (x, gy0 - GL, gz), gr, gr * 0.9, 8, gc, "gun")
        if st.get("extractor") or u.get("tank_style", "t72") == "t72":
            k.cyl((x, gy0 - GL * 0.55, gz), (x, gy0 - GL * 0.7, gz), gr * 1.6, gr * 1.6, 8, gc, "gun")
        if st.get("coils"):
            for t_ in (0.3, 0.5, 0.7):
                k.cyl((x, gy0 - GL * t_, gz), (x, gy0 - GL * t_ - 0.025, gz), gr * 1.9, gr * 1.9, 8, g, "gun")
        if st.get("sci") and not st.get("coils"):
            k.cyl((x, gy0 - GL + 0.03, gz), (x, gy0 - GL - 0.005, gz), gr * 1.4, gr * 1.4, 8, g, "gun")
    m = V((0, gy0 - GL - 0.02, gz))
    fl_col = (g, "glow_white") if st.get("sci") else ("glow_orange", "glow_gold")
    glow_flash(k, m, (0, -1, 0), "flash", "gun", size=0.08, col=fl_col[0], col2=fl_col[1])
    av.tank(k, "hull", "turret", "gun", wheels, radius=tr, recoil=0.08, flash="flash", phase=u.get("anim_phase", 0.0))
    _boss(k, u, "turret", offset=(0, 0.1, 0.3))
    return k


def truck_builder(u):
    """Air-defence truck: cab, canvas-sided bed, three axles, a twin 23 mm cannon (ZU-23-2)
    on the bed (turret = mount, gun = the barrels, elevated); av.tank."""
    k = _new_kit(u)
    C, C2 = u.get("body", "b85_sand"), u.get("body2", shade(u.get("body", "b85_sand")))
    z = 0.3
    k.bone("hull", (0, 0.1, z), (0, -0.1, z), "root")
    k.box((0, 0.05, 0.22), (0.12, 1.15, 0.06), "b85_gunmetal_dark", "hull")                 # chassis
    k.chamfer((0, -0.42, 0.37), (0.44, 0.3, 0.28), C, "hull", bevel=0.18, taper=(1, 0.85))  # cab
    k.box((0, -0.575, 0.42), (0.36, 0.012, 0.1), "b85_steel_dark", "hull")                 # windscreen
    k.box((0, -0.57, 0.27), (0.42, 0.05, 0.12), C2, "hull", taper=(1, 0.8))               # hood / grille
    for sx in (-1, 1):
        k.cyl((sx * 0.14, -0.59, 0.28), (sx * 0.14, -0.6, 0.28), 0.025, 0.025, 6, "glow_white", "hull")
    k.box((0, 0.2, 0.3), (0.5, 0.72, 0.06), C, "hull")                                      # bed floor
    for sx in (-1, 1):
        k.box((sx * 0.245, 0.2, 0.37), (0.02, 0.72, 0.1), C, "hull")
    k.box((0, 0.555, 0.37), (0.5, 0.02, 0.1), C, "hull")
    wheels = []
    for i, y in enumerate((-0.38, 0.12, 0.38)):
        for sx in (-1, 1):
            nm = f"wheel.{'L' if sx > 0 else 'R'}{i}"
            c = V((sx * 0.25, y, 0.11))
            k.bone(nm, c, c + V((sx * 0.05, 0, 0)), "hull")
            _wheel(k, c, 0.11, 0.09, nm)
            wheels.append(nm)
        if i == 0:
            k.box((0, y, 0.21), (0.6, 0.18, 0.02), C2, "hull")                               # front mudguard
    # ZU-23-2 mount
    k.bone("turret", (0, 0.22, 0.34), (0, 0.22, 0.5), "hull")
    k.cyl((0, 0.22, 0.33), (0, 0.22, 0.4), 0.14, 0.12, 10, "b85_gunmetal", "turret")
    k.box((0, 0.24, 0.47), (0.3, 0.18, 0.12), u.get("gun_body", C2), "turret")
    for sx in (-1, 1):
        k.box((sx * 0.12, 0.33, 0.42), (0.06, 0.06, 0.06), "black", "turret")                # gunner seats
    k.box((0, 0.3, 0.58), (0.22, 0.012, 0.12), u.get("gun_body", C2), "turret", rot=(-20, 0, 0))  # shield
    d = V((0, -1, 0.75)).normalized()
    p0 = V((0, 0.18, 0.5))
    k.bone("gun", p0, p0 + d * 0.1, "turret")
    for sx in (-1, 1):
        a = p0 + V((sx * 0.06, 0, 0))
        k.cyl(a - d * 0.08, a + d * 0.22, 0.035, 0.035, 8, "b85_gunmetal", "gun")
        k.cyl(a + d * 0.22, a + d * 0.66, 0.014, 0.014, 6, "b85_gunmetal_dark", "gun")
        k.cyl(a + d * 0.62, a + d * 0.68, 0.022, 0.02, 6, "b85_gunmetal_dark", "gun")
        k.box(a + d * 0.0 + V((sx * 0.04, 0, -0.03)), (0.04, 0.08, 0.1), "b85_olive", "gun")  # ammo box
    m = p0 + d * 0.7
    k.bone("flash", m, m + d * 0.05, "gun")
    k.scaled.add(k.full("flash"))
    for sx in (-1, 1):
        a = m + V((sx * 0.06, 0, 0))
        k.leaf(a, d, 0.14, 0.05, 0.04, "glow_orange", "flash", mid=0.3)
        k.ico(a + d * 0.03, 0.035, "glow_gold", "flash")
    av.tank(k, "hull", "turret", "gun", wheels, radius=0.11, recoil=0.05, flash="flash", axis=tuple(d),
            phase=u.get("anim_phase", 0.0))
    return k


def hovertank_builder(u):
    """Hover tank: wedge hull floating on glowing thruster pads, a turret with a long
    energy cannon; av.hover (cruise bob / bank, flare-and-strafe burst)."""
    k = _new_kit(u)
    C, C2, g = u.get("body", "red"), u.get("body2", shade(u.get("body", "red"))), u.get("glow", "glow_orange")
    z = 0.36
    k.bone("body", (0, 0.1, z), (0, -0.1, z), "root")
    k.chamfer((0, 0.04, z), (0.62, 0.95, 0.16), C, "body", bevel=0.2, taper=(0.85, 0.8))
    k.box((0, -0.48, z - 0.01), (0.5, 0.18, 0.12), C, "body", taper=(1, 0.25), rot=(-75, 0, 0))
    for sx in (-1, 1):
        k.chamfer((sx * 0.34, 0.05, z - 0.04), (0.14, 0.8, 0.12), C2, "body", bevel=0.25, taper=(0.8, 0.9))
        for y in (-0.25, 0.3):
            k.cyl((sx * 0.34, y, z - 0.1), (sx * 0.34, y, z - 0.12), 0.08, 0.09, 10, "b85_gunmetal", "body")
            k.cyl((sx * 0.34, y, z - 0.12), (sx * 0.34, y, z - 0.13), 0.07, 0.07, 10, g, "body")
        k.box((sx * 0.41, 0.0, z), (0.012, 0.6, 0.02), g, "body")
    for sx in (-1, 1):  # rear fins + engines
        k.box((sx * 0.2, 0.46, z + 0.12), (0.02, 0.16, 0.14), C2, "body", taper=(1, 0.5), rot=(15, 0, 0))
        k.cyl((sx * 0.12, 0.5, z), (sx * 0.12, 0.54, z), 0.05, 0.05, 8, g, "body")
    tz = z + 0.15
    k.chamfer((0, 0.08, tz), (0.36, 0.42, 0.12), C, "body", bevel=0.2, taper=(0.8, 0.75))
    k.box((0, -0.12, tz + 0.03), (0.18, 0.012, 0.03), g, "body")
    k.bone("gun", (0, -0.12, tz), (0, -0.3, tz), "body")
    k.cyl((0, -0.1, tz), (0, -0.72, tz), 0.025, 0.02, 8, "b85_gunmetal", "gun")
    for t_ in (-0.3, -0.45, -0.6):
        k.cyl((0, t_, tz), (0, t_ - 0.03, tz), 0.04, 0.04, 8, g, "gun")
    glow_flash(k, (0, -0.74, tz), (0, -1, 0), "flash", "gun", size=0.07, col=g, col2="glow_white")
    av.hover(k, "body", [], "z", gun="gun", bank=0.7, flash="flash", phase=u.get("anim_phase", 0.0))
    _boss(k, u, "body")
    return k


def drone_builder(u):
    """Drones (av.hover). drone_style:
    quad       recon quadcopter: X frame, four rotors, camera ball
    gun        gun drone: armoured pod, four ducted fans, twin guns
    relay      relay drone: hub, parabolic dish, antenna masts with glowing tips, three rotors
    relay_mast relay drone: tall mast with signal rings on a tri-rotor
    relay_orb  relay drone: floating orb with a spinning signal ring
    orbital    orbital drone: saucer with a spinning outer ring, glowing belly, cannon
    paradox    hourglass core inside two spinning rings
    assembler  boxy body, two manipulator arms with welders, four ducted fans
    """
    k = _new_kit(u)
    st = u.get("drone_style", "quad")
    C, C2, g = u.get("body", "b85_gunmetal"), u.get("body2", shade(u.get("body", "b85_gunmetal"))), \
        u.get("glow", "glow_cyan")
    z = u.get("hover_z", 0.68)
    k.bone("body", (0, 0.1, z), (0, -0.1, z), "root")
    rotors, gun, flash = [], None, None
    axis = "z"

    def rotor(nm, p, r=0.12, blades=2, ducted=False):
        p = V(p)
        k.bone(nm, p, p + V((0, 0, 0.06)), "body")
        k.cyl(p - V((0, 0, 0.02)), p + V((0, 0, 0.01)), 0.022, 0.022, 6, "black", nm)
        for i in range(blades):
            a = math.pi * i / blades
            o = V((math.cos(a), math.sin(a), 0)) * r
            k.beam(p - o + V((0, 0, 0.012)), p + o + V((0, 0, 0.012)), 0.03, 0.006, u.get("blade", "black"), nm,
                   up=(0, 0, 1))
        if ducted:
            k.ring(p, (0, 0, 1), r + 0.02, 10, (2 * math.pi * (r + 0.02) / 10 * 1.05, 0.02, 0.05), C2, "body")
        rotors.append(nm)

    if st in ("quad", "gun", "assembler"):
        if st == "quad":
            k.chamfer((0, 0, z), (0.2, 0.26, 0.08), C, "body", bevel=0.3)
            k.box((0, 0.0, z + 0.045), (0.12, 0.16, 0.02), C2, "body")
            k.ico((0, -0.11, z - 0.05), 0.045, "black", "body")
            k.cyl((0, -0.13, z - 0.05), (0, -0.16, z - 0.05), 0.025, 0.025, 8, g, "body")
            arms = ((0.2, -0.2), (-0.2, -0.2), (0.2, 0.2), (-0.2, 0.2))
            for i, (x, y) in enumerate(arms):
                k.beam((0, 0, z + 0.01), (x, y, z + 0.02), 0.03, 0.025, C2, "body")
                k.cyl((x, y, z - 0.06), (x, y, z), 0.008, 0.008, 4, "black", "body")             # landing legs
                rotor(f"rotor.{i}", (x, y, z + 0.045), r=0.11)
                k.box((x, y, z + 0.02), (0.02, 0.02, 0.02), "glow_red" if y < 0 else "glow_green", "body")
            gun = None
            k.bone("gun", (0, -0.12, z - 0.05), (0, -0.25, z - 0.05), "body")
            k.cyl((0, -0.13, z - 0.05), (0, -0.2, z - 0.05), 0.012, 0.012, 6, "b85_gunmetal", "gun")
            gun = "gun"
            glow_flash(k, (0, -0.21, z - 0.05), (0, -1, 0), "flash", "gun", size=0.035, col=g, col2="glow_white")
        elif st == "gun":
            k.chamfer((0, 0.02, z), (0.26, 0.42, 0.14), C, "body", bevel=0.25, taper=(0.8, 0.85))
            k.chamfer((0, -0.18, z + 0.02), (0.16, 0.12, 0.08), C2, "body", bevel=0.3)
            k.box((0, -0.245, z + 0.025), (0.1, 0.01, 0.025), g, "body")
            for i, (x, y) in enumerate(((0.24, -0.16), (-0.24, -0.16), (0.24, 0.2), (-0.24, 0.2))):
                k.beam((0, y * 0.5, z), (x, y, z + 0.01), 0.04, 0.03, C2, "body")
                rotor(f"rotor.{i}", (x, y, z + 0.02), r=0.08, blades=3, ducted=True)
            k.bone("gun", (0, -0.15, z - 0.07), (0, -0.3, z - 0.07), "body")
            k.box((0, -0.12, z - 0.07), (0.16, 0.1, 0.06), "b85_gunmetal", "gun")
            for sx in (-1, 1):
                k.cyl((sx * 0.05, -0.15, z - 0.07), (sx * 0.05, -0.38, z - 0.07), 0.014, 0.014, 6,
                      "b85_gunmetal_dark", "gun")
            gun = "gun"
            k.bone("flash", (0, -0.4, z - 0.07), (0, -0.45, z - 0.07), "gun")
            k.scaled.add(k.full("flash"))
            for sx in (-1, 1):
                k.leaf((sx * 0.05, -0.4, z - 0.07), (0, -1, 0), 0.1, 0.04, 0.03, g if u.get("sci_flash", True)
                       else "glow_orange", "flash", mid=0.3)
                k.ico((sx * 0.05, -0.41, z - 0.07), 0.025, "glow_white", "flash")
        else:  # assembler
            k.chamfer((0, 0.02, z), (0.3, 0.32, 0.16), C, "body", bevel=0.2)
            k.box((0, 0.02, z + 0.085), (0.2, 0.2, 0.02), g, "body")
            k.ico((0, -0.15, z + 0.02), 0.04, g, "body")
            for i, (x, y) in enumerate(((0.24, -0.18), (-0.24, -0.18), (0.24, 0.2), (-0.24, 0.2))):
                k.beam((0, 0, z), (x, y, z + 0.01), 0.04, 0.03, C2, "body")
                rotor(f"rotor.{i}", (x, y, z + 0.02), r=0.08, blades=3, ducted=True)
            k.bone("gun", (0, -0.12, z - 0.08), (0, -0.25, z - 0.08), "body")
            for sx in (-1, 1):  # manipulator arms
                s0 = V((sx * 0.1, -0.08, z - 0.06))
                e = s0 + V((sx * 0.04, -0.12, -0.1))
                w = e + V((-sx * 0.04, -0.12, 0.02))
                k.beam(s0, e, 0.03, 0.03, C2, "gun")
                k.ico(e, 0.025, "b85_steel", "gun")
                k.beam(e, w, 0.025, 0.025, C2, "gun")
                for o in (-1, 1):
                    k.cyl(w, w + V((o * 0.02, -0.05, 0.0)), 0.008, 0.004, 4, "b85_steel", "gun")
            gun = "gun"
            glow_flash(k, (0, -0.32, z - 0.13), (0, -1, -0.2), "flash", "gun", size=0.04, col="glow_white",
                       col2=g)
    elif st in ("relay", "relay_mast", "relay_orb"):
        if st == "relay":
            k.chamfer((0, 0, z), (0.22, 0.22, 0.12), C, "body", bevel=0.3)
            k.cyl((0, 0, z + 0.06), (0, 0, z + 0.12), 0.02, 0.02, 6, C2, "body")
            dish_c = V((0, -0.04, z + 0.15))
            k.cyl(dish_c, dish_c + V((0, -0.06, 0.08)), 0.02, 0.13, 10, u.get("dish", "b85_white"), "body")
            k.ring(dish_c + V((0, -0.06, 0.08)), (0, -0.6, 0.8), 0.13, 10, (0.02, 0.012, 0.012), C2, "body")
            k.cyl(dish_c, dish_c + V((0, -0.12, 0.16)), 0.006, 0.006, 4, "black", "body")
            k.ico(dish_c + V((0, -0.12, 0.16)), 0.02, g, "body")
            for i in range(3):
                a = math.radians(90 + 120 * i)
                p = V((math.cos(a) * 0.22, math.sin(a) * 0.22, z))
                k.beam(V((0, 0, z)), p, 0.03, 0.025, C2, "body")
                rotor(f"rotor.{i}", p + V((0, 0, 0.03)), r=0.1)
            for sx in (-1, 1):
                k.cyl((sx * 0.08, 0.06, z - 0.05), (sx * 0.1, 0.08, z - 0.25), 0.005, 0.004, 4, "black", "body")
                k.ico((sx * 0.1, 0.08, z - 0.25), 0.014, g, "body")
            fl_at = dish_c + V((0, -0.12, 0.16))
        elif st == "relay_mast":
            k.chamfer((0, 0, z), (0.2, 0.2, 0.1), C, "body", bevel=0.35)
            k.cyl((0, 0, z + 0.05), (0, 0, z + 0.42), 0.012, 0.008, 6, C2, "body")
            for j, hz in enumerate((0.15, 0.27, 0.38)):
                k.ring((0, 0, z + hz), (0, 0, 1), 0.07 - j * 0.015, 8, (0.04, 0.012, 0.012), g, "body")
            k.ico((0, 0, z + 0.44), 0.025, g, "body")
            k.cyl((0, 0, z - 0.05), (0, 0, z - 0.12), 0.04, 0.02, 8, C2, "body")
            k.ico((0, 0, z - 0.13), 0.025, g, "body")
            for i in range(3):
                a = math.radians(90 + 120 * i)
                p = V((math.cos(a) * 0.2, math.sin(a) * 0.2, z))
                k.beam(V((0, 0, z)), p, 0.03, 0.025, C2, "body")
                rotor(f"rotor.{i}", p + V((0, 0, 0.03)), r=0.09, blades=3, ducted=True)
            fl_at = V((0, 0, z + 0.44))
        else:  # relay_orb
            k.ico((0, 0, z), 0.15, C, "body", sub=2)
            k.cyl((0, -0.13, z), (0, -0.155, z), 0.06, 0.06, 10, g, "body")
            for sx in (-1, 1):
                k.cyl((sx * 0.13, 0, z), (sx * 0.19, 0, z), 0.035, 0.024, 6, C2, "body")
                k.cyl((sx * 0.17, 0, z + 0.02), (sx * 0.18, 0.02, z + 0.22), 0.006, 0.005, 4, "black", "body")
                k.ico((sx * 0.18, 0.02, z + 0.22), 0.018, g, "body")
            nm = "ring"
            k.bone(nm, (0, 0, z), (0, 0, z + 0.06), "body")
            k.ring((0, 0, z), (0, 0, 1), 0.25, 12, (0.12, 0.035, 0.03), C2, nm, color2=g)
            rotors.append(nm)
            fl_at = V((0, -0.16, z))
        k.bone("gun", fl_at, fl_at + V((0, -0.1, 0)), "body")
        gun = "gun"
        k.bone("flash", fl_at, fl_at + V((0, -0.05, 0)), "gun")
        k.scaled.add(k.full("flash"))
        k.ico(fl_at, 0.07, g, "flash")
        k.ring(fl_at, (0, 1, 0.3), 0.11, 10, (0.07, 0.015, 0.015), "glow_white", "flash")
    elif st == "orbital":
        k.cyl((0, 0, z - 0.04), (0, 0, z + 0.02), 0.2, 0.22, 14, C, "body")
        k.cyl((0, 0, z + 0.02), (0, 0, z + 0.08), 0.22, 0.12, 14, C, "body")
        k.ico((0, 0, z + 0.09), (0.1, 0.1, 0.06), u.get("dome", g), "body")
        k.cyl((0, 0, z - 0.04), (0, 0, z - 0.07), 0.15, 0.08, 12, g, "body")
        nm = "ring"
        k.bone(nm, (0, 0, z), (0, 0, z + 0.06), "body")
        k.ring((0, 0, z - 0.01), (0, 0, 1), 0.27, 14, (0.11, 0.04, 0.03), C2, nm, color2=g)
        rotors.append(nm)
        k.bone("gun", (0, -0.16, z - 0.06), (0, -0.3, z - 0.06), "body")
        k.box((0, -0.15, z - 0.06), (0.08, 0.08, 0.06), C2, "gun")
        k.cyl((0, -0.16, z - 0.06), (0, -0.34, z - 0.06), 0.016, 0.014, 6, "b85_gunmetal", "gun")
        gun = "gun"
        glow_flash(k, (0, -0.36, z - 0.06), (0, -1, 0), "flash", "gun", size=0.045, col=g, col2="glow_white")
    elif st == "paradox":
        k.cyl((0, 0, z - 0.14), (0, 0, z), 0.12, 0.02, 8, C, "body")
        k.cyl((0, 0, z), (0, 0, z + 0.14), 0.02, 0.12, 8, C, "body")
        k.ico((0, 0, z), 0.04, g, "body")
        k.cyl((0, 0, z + 0.14), (0, 0, z + 0.16), 0.12, 0.12, 8, C2, "body")
        k.cyl((0, 0, z - 0.14), (0, 0, z - 0.16), 0.12, 0.12, 8, C2, "body")
        for i, (nm, ax) in enumerate((("ring.a", (1, 0, 0.3)), ("ring.b", (0, 1, -0.3)))):
            k.bone(nm, (0, 0, z), (0, 0, z + 0.06), "body")
            k.ring((0, 0, z), ax, 0.22 - i * 0.03, 14, (0.08, 0.025, 0.025), g if i == 0 else u.get("trim", "gold"),
                   nm)
            rotors.append(nm)
        k.bone("gun", (0, -0.0, z), (0, -0.15, z), "body")
        gun = "gun"
        glow_flash(k, (0, -0.06, z), (0, -1, 0), "flash", "gun", size=0.06, col=g, col2="glow_white")
    av.hover(k, "body", rotors, axis, gun=gun, bank=u.get("bank", 1.2), flash="flash",
             phase=u.get("anim_phase", 0.3))
    _boss(k, u, "body")
    return k


def mech_builder(u):
    """Walking robot (av.mech). mech_style: security | combat | titan | omega | enforcer.
    Colours: body, body2, glow; u["arm_l"]/u["arm_r"] = gun | gatling | cannon | claw | blade | missiles."""
    st = u.get("mech_style", "security")
    P = {
        "security": dict(hip=0.42, lw=0.08, tw=0.42, td=0.32, th=0.3, head="dome", arm_l="gatling", arm_r="gatling"),
        "combat": dict(hip=0.55, lw=0.07, tw=0.4, td=0.26, th=0.3, head="visor", arm_l="claw", arm_r="cannon"),
        "titan": dict(hip=0.62, lw=0.1, tw=0.56, td=0.36, th=0.38, head="visor", arm_l="cannon", arm_r="cannon",
                      pods=True),
        "omega": dict(hip=0.62, lw=0.1, tw=0.56, td=0.36, th=0.4, head="crown", arm_l="blade", arm_r="cannon",
                      pods=True, core=True),
        "enforcer": dict(hip=0.5, lw=0.065, tw=0.36, td=0.24, th=0.28, head="mono", arm_l="blade", arm_r="gun"),
    }[st]
    P.update(u.get("mech", {}))
    k = _new_kit(u)
    C, C2, g = u.get("body", "b85_steel"), u.get("body2", shade(u.get("body", "b85_steel"))), \
        u.get("glow", "glow_cyan")
    hz = P["hip"]
    lw = P["lw"]
    k.bone("pelvis", (0, 0, hz), (0, 0, hz + 0.1), "root")
    k.chamfer((0, 0, hz + 0.02), (P["tw"] * 0.7, P["td"] * 0.7, 0.12), C2, "pelvis", bevel=0.25)
    legs = []
    for sx, s_ in ((1, "L"), (-1, "R")):
        hip = V((sx * P["tw"] * 0.38, 0, hz))
        knee = V((sx * P["tw"] * 0.42, -0.1 * hz / 0.6, hz * 0.52))
        ank = V((sx * P["tw"] * 0.42, 0.03, 0.08))
        k.bone("thigh." + s_, hip, knee, "pelvis")
        k.bone("shin." + s_, knee, ank, "thigh." + s_)
        k.ico(hip, lw * 0.9, "b85_gunmetal", "thigh." + s_)
        k.beam(hip, knee, lw * 1.5, lw * 1.7, C, "thigh." + s_, taper=(0.85, 0.85))
        k.chamfer(knee + V((0, -0.03, 0)), (lw * 1.6, lw * 1.2, lw * 1.4), C2, "shin." + s_, bevel=0.3)
        k.beam(knee, ank, lw * 1.35, lw * 1.5, C, "shin." + s_, taper=(1.1, 1.0))
        k.box(knee.lerp(ank, 0.4) + V((0, -lw * 0.8, 0)), (lw * 0.8, 0.012, 0.06), g, "shin." + s_)
        k.chamfer(ank + V((0, -0.05, -0.04)), (lw * 2.0, lw * 3.6, 0.08), "b85_gunmetal", "shin." + s_, bevel=0.25)
        k.box(ank + V((0, -0.05 - lw * 1.9, -0.05)), (lw * 1.8, 0.05, 0.05), C2, "shin." + s_, taper=(1, 0.5))
        legs.append(("thigh." + s_, "shin." + s_))
    tz = hz + 0.08 + P["th"] / 2
    k.bone("torso", (0, 0, hz + 0.08), (0, 0, tz + P["th"] / 2), "pelvis")
    k.chamfer((0, 0, tz), (P["tw"], P["td"], P["th"]), C, "torso", bevel=0.22, taper=(1.1, 1.0))
    k.chamfer((0, P["td"] * 0.45, tz + 0.02), (P["tw"] * 0.7, 0.12, P["th"] * 0.8), C2, "torso", bevel=0.2)
    for sx in (-1, 1):
        k.cyl((sx * 0.08, P["td"] * 0.55, tz - 0.05), (sx * 0.08, P["td"] * 0.55, tz - 0.12), 0.03, 0.04, 6,
              "b85_gunmetal", "torso")
    top = tz + P["th"] / 2
    hd = P["head"]
    if hd == "dome":
        k.ico((0, -0.04, top), (0.13, 0.12, 0.08), C2, "torso")
        k.box((0, -0.15, top + 0.0), (0.16, 0.03, 0.04), "black", "torso")
        k.box((0, -0.165, top + 0.0), (0.06, 0.01, 0.025), g, "torso")
        k.cyl((0.1, -0.12, top - 0.04), (0.1, -0.2, top - 0.04), 0.03, 0.035, 8, "b85_gunmetal", "torso")
        k.cyl((0.1, -0.2, top - 0.04), (0.1, -0.205, top - 0.04), 0.03, 0.03, 8, "glow_white", "torso")
    elif hd in ("visor", "crown"):
        k.cyl((0, -0.02, top - 0.01), (0, -0.02, top + 0.04), 0.05, 0.05, 6, "b85_gunmetal", "torso")
        k.chamfer((0, -0.04, top + 0.09), (0.16, 0.17, 0.13), C, "torso", bevel=0.28)
        k.box((0, -0.125, top + 0.1), (0.13, 0.02, 0.035), g, "torso")
        if hd == "crown":
            for i, x in enumerate((-0.07, -0.035, 0.0, 0.035, 0.07)):
                k.box((x, -0.02, top + 0.19 + (0.03 if i == 2 else 0)), (0.025, 0.025, 0.08 + (0.06 if i == 2 else 0)),
                      u.get("trim", "gold"), "torso", taper=(0.2, 0.2))
            k.box((0, -0.04, top + 0.155), (0.17, 0.18, 0.02), u.get("trim", "gold"), "torso")
        else:
            k.cyl((0.06, 0.0, top + 0.15), (0.07, 0.03, top + 0.3), 0.006, 0.004, 4, "black", "torso")
    elif hd == "mono":
        k.chamfer((0, -0.04, top + 0.06), (0.13, 0.15, 0.11), C, "torso", bevel=0.35)
        k.cyl((0, -0.1, top + 0.06), (0, -0.125, top + 0.06), 0.035, 0.035, 10, g, "torso")
    if P.get("core"):
        k.ico((0, -P["td"] * 0.5, tz), 0.07, g, "torso")
        k.ring((0, -P["td"] * 0.5, tz), (0, -1, 0), 0.085, 10, (0.04, 0.02, 0.02), u.get("trim", "gold"), "torso")
    else:
        k.box((0, -P["td"] * 0.52, tz + 0.03), (P["tw"] * 0.45, 0.012, 0.03), g, "torso")
    if P.get("pods"):
        for sx in (-1, 1):
            c = V((sx * P["tw"] * 0.3, 0.02, top + 0.07))
            k.chamfer(c, (0.14, 0.18, 0.12), C2, "torso", bevel=0.2)
            for i in range(2):
                for j in range(2):
                    k.cyl(c + V((-0.03 + i * 0.06, -0.09, -0.025 + j * 0.05)),
                          c + V((-0.03 + i * 0.06, -0.095, -0.025 + j * 0.05)), 0.018, 0.018, 6, "glow_red", "torso")
    arms, guns, flashes = [], [], []
    for sx, s_ in ((1, "L"), (-1, "R")):
        sh = V((sx * (P["tw"] * 0.5 + 0.06), 0, top - 0.06))
        kind = P["arm_" + s_.lower()]
        k.bone("arm." + s_, sh, sh + V((0, 0, -0.1)), "torso")
        k.chamfer(sh, (0.14, 0.16, 0.13), C2, "arm." + s_, bevel=0.3)
        el = sh + V((sx * 0.02, -0.04, -0.2))
        k.beam(sh, el, 0.08, 0.08, C, "arm." + s_)
        g0 = el + V((0, -0.02, 0))
        k.bone("gun." + s_, g0, g0 + V((0, -0.1, 0)), "arm." + s_)
        guns.append("gun." + s_)
        arms.append("arm." + s_)
        muzzle = None
        if kind == "gatling":
            k.box(g0 + V((0, -0.06, 0)), (0.12, 0.2, 0.12), "b85_gunmetal", "gun." + s_)
            for i in range(4):
                a = math.radians(45 + 90 * i)
                o = V((math.cos(a) * 0.025, 0, math.sin(a) * 0.025))
                k.cyl(g0 + o + V((0, -0.16, 0)), g0 + o + V((0, -0.36, 0)), 0.012, 0.012, 5, "b85_gunmetal_dark",
                      "gun." + s_)
            muzzle = g0 + V((0, -0.37, 0))
        elif kind in ("cannon", "gun"):
            big = kind == "cannon"
            k.chamfer(g0 + V((0, -0.06, 0)), (0.13 if big else 0.1, 0.24, 0.13 if big else 0.1), C2, "gun." + s_,
                      bevel=0.25)
            k.cyl(g0 + V((0, -0.18, 0)), g0 + V((0, -0.44 if big else 0.36, 0)), 0.035 if big else 0.022,
                  0.03 if big else 0.02, 8, "b85_gunmetal", "gun." + s_)
            k.cyl(g0 + V((0, -0.3, 0)), g0 + V((0, -0.33, 0)), 0.05 if big else 0.03, 0.05 if big else 0.03, 8, g,
                  "gun." + s_)
            muzzle = g0 + V((0, -0.46 if big else -0.38, 0))
        elif kind == "claw":
            k.chamfer(g0 + V((0, -0.05, 0)), (0.11, 0.14, 0.11), C2, "gun." + s_, bevel=0.3)
            for o in (-1, 1):
                k.leaf(g0 + V((o * 0.03, -0.1, 0)), (o * 0.2, -1, -0.2), 0.16, 0.03, 0.015, "b85_steel", "gun." + s_)
        elif kind == "blade":
            k.chamfer(g0 + V((0, -0.04, 0)), (0.1, 0.12, 0.1), C2, "gun." + s_, bevel=0.3)
            k.leaf(g0 + V((0, -0.08, 0)), (0, -1, -0.15), 0.42, 0.05, 0.014, u.get("blade_glow", g), "gun." + s_,
                   mid=0.25, side=(1, 0, 0))
        if muzzle is not None:
            fn = "flash." + s_
            glow_flash(k, muzzle, (0, -1, 0), fn, "gun." + s_, size=0.06,
                       col=u.get("flash_glow", "glow_orange" if kind == "gatling" else g), col2="glow_white")
            flashes.append(fn)
    av.mech(k, "pelvis", "torso", legs, arms, guns, flashes, phase=u.get("anim_phase", 0.0),
            stride=u.get("stride", 1.0))
    _boss(k, u, "torso", offset=(0, P["td"] * 0.4, hz + 0.1), ring_scale=u.get("boss_ring_scale", 1.4))
    return k


kit.QUADS.update({
    "b85_hound": dict(body_c=(0, 0, 0.36), body=(0.22, 0.62, 0.18), chest=((0, -0.25, 0.38), (0.26, 0.22, 0.23)),
                      rump=((0, 0.25, 0.36), (0.21, 0.18, 0.17)), leg_x=0.085, leg_yf=-0.25, leg_yb=0.26, hip_z=0.31,
                      knee_z=0.15, leg_r=0.045, foot="paw", neck=((0, -0.34, 0.41), (0, -0.46, 0.46), 0.085, 0.075),
                      head_dir=(0, -1, -0.12), head_len=0.27, head_w=0.14, tail=((0, 0.35, 0.39), (0, 0.54, 0.45)),
                      coat="b85_flesh_pink", mane="b85_chitin", ears=True),
    "b85_bug": dict(body_c=(0, 0.0, 0.34), body=(0.34, 0.44, 0.18), chest=((0, -0.2, 0.36), (0.3, 0.16, 0.2)),
                    rump=((0, 0.26, 0.4), (0.38, 0.32, 0.28)), hump=((0, 0.05, 0.46), (0.3, 0.3, 0.1)),
                    leg_x=0.17, leg_yf=-0.18, leg_yb=0.16, hip_z=0.32, knee_z=0.17, leg_r=0.034, foot="paw",
                    neck=((0, -0.26, 0.36), (0, -0.32, 0.38), 0.08, 0.08), head_dir=(0, -1, -0.3), head_len=0.18,
                    head_w=0.16, tail=((0, 0.4, 0.42), (0, 0.48, 0.34)), coat="b85_chitin", mane="b85_chitin_dark",
                    muzzle="b85_chitin_dark"),
    "b85_crawler": dict(body_c=(0, 0.0, 0.32), body=(0.3, 0.42, 0.12), chest=((0, -0.18, 0.34), (0.26, 0.14, 0.14)),
                        rump=((0, 0.2, 0.34), (0.28, 0.16, 0.14)), leg_x=0.2, leg_yf=-0.17, leg_yb=0.17, hip_z=0.3,
                        knee_z=0.2, leg_r=0.03, foot="paw", neck=((0, -0.22, 0.34), (0, -0.28, 0.36), 0.05, 0.05),
                        head_dir=(0, -1, -0.1), head_len=0.12, head_w=0.12, tail=((0, 0.28, 0.36), (0, 0.32, 0.4)),
                        coat="b85_gunmetal", mane="b85_gunmetal_dark", muzzle="b85_gunmetal_dark"),
})


def beast_builder(u):
    """War beasts on the kit quadruped (Walk gait + lunge attack): u["beast"] = {"kind":
    b85_hound | b85_bug | b85_crawler, coat, mane, ...}; extras per kind (spines, glowing
    eyes, fangs, mandibles, carapace, sensor eye, glowing vats)."""
    k = _new_kit(u, default=u.get("default_scale", 1.0))
    spec = {**u["beast"]}
    kind = spec["kind"]
    q = {**kit.QUADS[kind], **spec}
    kit.quadruped(k, spec, prefix="", parent="root", tack=u.get("tack", {"bridle": False}))
    g = u.get("glow", "glow_green")
    coat, dark = q["coat"], q.get("mane", shade(q["coat"]))
    n1 = V(q["neck"][1])
    hd = V(q["head_dir"]).normalized()
    hc = n1 + hd * q["head_len"] * 0.45 + V((0, 0, 0.02))
    side = V((1, 0, 0))
    if kind == "b85_hound":
        for i in range(6):  # dorsal spines
            y = -0.26 + i * 0.1
            k.box((0, y, 0.475 - 0.008 * i), (0.02, 0.05, 0.08), dark, "body", taper=(0.3, 0.4), rot=(-30, 0, 0))
        for sx in (-1, 1):
            k.box(hc + V((sx * 0.055, -0.02, 0.04)), (0.02, 0.025, 0.02), g, "head")
            k.leaf(hc + V((sx * 0.03, -0.1, -0.05)), (0, -0.2, -1), 0.05, 0.012, 0.008, "teeth", "head")
            k.box((sx * 0.112, 0.0, 0.36), (0.015, 0.4, 0.025), g, "body")                     # glowing vein lines
            k.cyl((sx * 0.08, 0.02, 0.45), (sx * 0.06, 0.26, 0.43), 0.012, 0.012, 5, u.get("tube", "b85_gunmetal"),
                  "body")
        k.cyl(V(q["neck"][0]) + V((0, 0, 0.0)), V(q["neck"][0]).lerp(n1, 0.35), 0.1, 0.095, 8,
              u.get("collar", "b85_gunmetal"), "neck")
        k.box(hc + V((0, -0.06, -0.06)), (0.09, 0.08, 0.02), "red_dark", "head")
    elif kind == "b85_bug":
        for i in range(4):  # carapace bands on the abdomen
            y = 0.12 + i * 0.07
            k.box((0, y, 0.5 - i * 0.015), (0.36 - i * 0.03, 0.03, 0.03), dark, "body")
        for sx in (-1, 1):
            for y in (-0.02,):  # middle pair of (static) legs
                p0 = V((sx * 0.16, y, 0.34))
                k.cyl(p0, p0 + V((sx * 0.14, 0, 0.06)), 0.03, 0.025, 6, coat, "body")
                k.cyl(p0 + V((sx * 0.14, 0, 0.06)), p0 + V((sx * 0.2, -0.02, -0.3)), 0.025, 0.012, 6, coat, "body")
            k.leaf(hc + V((sx * 0.06, -0.06, -0.03)), (-sx * 0.5, -1, 0), 0.12, 0.02, 0.012, "bone", "head")
            k.ico(hc + V((sx * 0.06, -0.04, 0.04)), 0.022, g, "head")
            k.ico((sx * 0.12, 0.3, 0.5), 0.03, g, "body")
        k.box((0, 0.1, 0.54), (0.03, 0.4, 0.04), dark, "body", rot=(-8, 0, 0))
    elif kind == "b85_crawler":
        k.cyl((0, 0, 0.38), (0, 0, 0.42), 0.12, 0.1, 8, shade(coat), "body")
        k.ico((0, 0, 0.44), (0.08, 0.08, 0.04), g, "body")
        for sx in (-1, 1):
            k.box((sx * 0.155, 0, 0.32), (0.012, 0.36, 0.02), g, "body")
        k.cyl(hc + V((0, -0.04, 0.0)), hc + V((0, -0.08, 0.0)), 0.035, 0.035, 8, g, "head")
        for sx in (-1, 1):
            k.leaf(hc + V((sx * 0.04, -0.05, -0.03)), (sx * 0.3, -1, -0.3), 0.1, 0.02, 0.01, "b85_steel", "head")
    if u.get("boss"):
        kit.boss_ring(k, u)
    return k


kit.BUILDERS.update({"b85_tank": tank_builder, "b85_truck": truck_builder, "b85_drone": drone_builder,
                     "b85_hovertank": hovertank_builder, "b85_mech": mech_builder, "b85_beast": beast_builder,
                     "b85_team": team})
