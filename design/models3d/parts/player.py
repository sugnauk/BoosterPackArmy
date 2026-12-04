"""The player's own troops (player/*.py): the house look that tells them from the campaign's armies at a glance.

Every player troop is built from kit and parts/ pieces (never an enemy unit recoloured) and wears the house look:
  1. house colours: a tabard, surcoat, sash or cloth panel (horses and beasts: a caparison) in the player's colour;
  2. the heraldic mark: the house plaque (a heater-shaped plaque, field + crown charge, polished rim) on shields,
     chests, chariots and saddle cloths, and a small plume on the helmet or a swallow-tailed pennant on the spear;
  3. clean, bright trim: polished brass on belts, buckles, helmet rims and shield rims.

Colours: the `player_` palette entries, the general's colours (data/action.json "king"): the house colour (by default
the general's gold, colour 2), the field (by default his blue, colour 5), his metal (gold) and the charge. Their hex
values are used by no other palette entry, so the game can find a channel in a baked model and recolour it with the
player's own choice, as it does the general's `king_` channels (CHANNELS; tools/import_units3d.py records where each
sits in every player model):
  player_pri, player_pri_dark, player_pri_light   the house colour (tabards, sashes, caparisons, robes' panels)
  player_sec, player_sec_dark                     the field (plaque fields, plumes, pennant stripes, cloaks)
  player_metal, player_metal_dark                 the polished trim (rims, buckles, fittings)
  player_charge                                   the charge on the plaque

Gear (u["gear"]; `troop(...)` adds the right ones):
  house_tabard   front and back panels over the chest falling over the kilt, polished hems, the plaque on the chest
  house_sash     a broad sash from the right shoulder to the left hip, polished edges, a plaque medallion at the hip
  house_panel    a cloth panel hanging from the belt front and back (robes, bare-chested figures), plaque on it
  house_plaque   the plaque alone on the chest (u["plaque_at"], u["plaque_size"])
  house_badge    uniform eras: the plaque as a crossbelt plate / chest badge (u["badge_at"], u["badge_size"])
  house_armband  uniform eras: a band in the house colour round the left upper arm, polished edges
  house_hat_plate  uniform eras: the plaque as a shako / helmet plate (u["hat_plate_at"] head-space, size)
For uniforms (gunpowder and later) give the house colour to the facings (facing, cuff, collar, turnback) and use
house=("sash", "hat_plate") or ("badge", "armband"): never a real nation's insignia.
  house_plume    a small plume in a polished socket on the head (u["plume_at"] head-space point, u["plume_len"])
  house_pennant  a swallow-tailed pennant under the spearhead (spear_dir / spear_len / spear_grip as the spear)
Emblem (u["emblem"]): "house" (the plaque on a shield face).
"""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "player_pri": "#dcb43c", "player_pri_dark": "#9c7b25", "player_pri_light": "#ecd282",
    "player_sec": "#325aaa", "player_sec_dark": "#1e3a71",
    "player_metal": "#ebc35a", "player_metal_dark": "#a8862f",
    "player_charge": "#f4f0e3",
}
SHADE_EXTRA = {"player_pri": "player_pri_dark", "player_pri_dark": "leather_dark", "player_pri_light": "player_pri",
               "player_sec": "player_sec_dark", "player_sec_dark": "black",
               "player_metal": "player_metal_dark", "player_metal_dark": "bronze_dark",
               "player_charge": "player_pri_light"}

# the channels by name (tools/import_units3d.py and the game read these)
CHANNELS = {n[len("player_"):]: h for n, h in PALETTE_EXTRA.items()}

HEATER = [(-1, 1), (1, 1), (1, 0.15), (0.62, -0.55), (0, -1), (-0.62, -0.55), (-1, 0.15)]


def plaque(k, F, U, V, N, s, bone, u=None):
    """The house plaque at F on the plane (U right, V up, N out), half-width s: a polished rim, the field and a
    crown charge (three points on a band)."""
    u = u or {}
    F, U, V, N = Vector(F), Vector(U), Vector(V), Vector(N)
    k.prism([(x * 1.16, y * 1.13 - 0.02) for x, y in HEATER], U * s, V * s, N, F, 0.012,
            u.get("plaque_rim", "player_metal"), bone)
    k.prism(HEATER, U * s, V * s, N, F + N * 0.007, 0.008, u.get("plaque_field", "player_sec"), bone)
    c, o = u.get("plaque_charge", "player_charge"), F + N * 0.013
    k.prism([(-0.62, -0.25), (0.62, -0.25), (0.62, 0.0), (-0.62, 0.0)], U * s, V * s, N, o, 0.006, c, bone)
    for x, h in ((-0.48, 0.5), (0.0, 0.68), (0.48, 0.5)):
        k.prism([(x - 0.17, 0.0), (x + 0.17, 0.0), (x, h)], U * s, V * s, N, o, 0.006, c, bone)


@kit.emblem("house")
def e_house(k, F, U, V, N, u, ec, bone):
    plaque(k, F, U, V, N, 0.085 * u.get("shield_r", 0.175) / 0.175 * u.get("plaque_size", 1.0)
           * u.get("emblem_scale", 1.0), bone, u)


def _hem(k, c, w, color, bone, rot=(0, 0, 0)):
    k.box(c, (w, 0.016, 0.022), color, bone, rot=rot)


@kit.gear("house_tabard", hands="")
def g_tabard(k, J, u):
    c, t = u.get("tabard", "player_pri"), u.get("tabard_trim", "player_metal")
    for sy in (-1, 1):
        k.box((0, sy * 0.086, 0.585), (0.15, 0.012, 0.2), c, "spine", taper=(1.15, 1))
        for sx in (-1, 1):
            k.box((sx * 0.08, sy * 0.088, 0.585), (0.012, 0.014, 0.2), t, "spine", taper=(1, 1))
        # the skirt of the tabard, flared like the kilt beneath it
        k.box((0, sy * 0.142, 0.37), (0.13, 0.012, 0.2), c, "hips", taper=(1.0, 1), rot=(sy * 12, 0, 0))
        k.box((0, sy * 0.158, 0.285), (0.135, 0.014, 0.022), t, "hips", rot=(sy * 12, 0, 0))
    if u.get("tabard_plaque", True):
        plaque(k, (0, -0.094, 0.6), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.05, "spine", u)


@kit.gear("house_sash", hands="")
def g_sash(k, J, u):
    c, t = u.get("sash_color", "player_pri"), u.get("tabard_trim", "player_metal")
    for sy in (-1, 1):
        k.box((0, sy * 0.084, 0.575), (0.06, 0.014, 0.32), c, "spine", rot=(0, 38, 0))
        for o in (-0.033, 0.033):
            k.box((o * math.cos(math.radians(38)), sy * 0.086, 0.575 - o * math.sin(math.radians(38))),
                  (0.008, 0.016, 0.32), t, "spine", rot=(0, 38, 0))
    k.box((0.115, 0, 0.47), (0.03, 0.17, 0.06), c, "spine")  # the knot at the hip
    plaque(k, (0.07, -0.1, 0.47), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.035, "spine", u)


@kit.gear("house_panel", hands="")
def g_panel(k, J, u):
    c, t = u.get("tabard", "player_pri"), u.get("tabard_trim", "player_metal")
    lo = u.get("panel_bottom", 0.25)
    h = 0.45 - lo
    r = u.get("panel_r", 0.15)
    for sy in (-1, 1):
        k.box((0, sy * r, 0.45 - h / 2), (0.12, 0.012, h), c, "hips", rot=(sy * 8, 0, 0))
        k.box((0, sy * (r + 0.012), lo + 0.015), (0.125, 0.014, 0.022), t, "hips", rot=(sy * 8, 0, 0))
    plaque(k, (0, -r - 0.012, 0.45 - h * 0.4), (-1, 0, 0), (0, 0, 1), (0, -1, 0), 0.04, "hips", u)


@kit.gear("house_plaque", hands="")
def g_plaque(k, J, u):
    plaque(k, u.get("plaque_at", (0, -0.094, 0.6)), (-1, 0, 0), (0, 0, 1), (0, -1, 0),
           0.05 * u.get("plaque_size", 1.0), "spine", u)


@kit.gear("house_badge", hands="")
def g_badge(k, J, u):
    plaque(k, u.get("badge_at", (0, -0.1, 0.565)), (-1, 0, 0), (0, 0, 1), (0, -1, 0),
           0.04 * u.get("badge_size", 1.0), "spine", u)


@kit.gear("house_armband", hands="")
def g_armband(k, J, u):
    a, b = Vector(J["shoulder_L"]), Vector(J["elbow_L"])
    d = (b - a).normalized()
    c = a.lerp(b, 0.42)
    k.cyl(c - d * 0.03, c + d * 0.03, 0.043, 0.042, 8, u.get("armband", "player_pri"), "upperarm.L")
    for e in (-0.033, 0.033):
        k.cyl(c + d * (e - 0.005), c + d * (e + 0.005), 0.045, 0.045, 8, "player_metal", "upperarm.L")


@kit.gear("house_hat_plate", hands="")
def g_hat_plate(k, J, u):
    plaque(k, u.get("hat_plate_at", (0, -0.125, 0.98)), (-1, 0, 0), (0, 0, 1), (0, -1, 0.15),
           0.034 * u.get("hat_plate_size", 1.0), "head", u)


@kit.gear("house_plume", hands="")
def g_plume(k, J, u):
    p = Vector(u.get("plume_at", (0, 0.01, 1.0)))
    L = u.get("plume_len", 0.12)
    k.cyl(p - Vector((0, 0, 0.02)), p + Vector((0, 0, 0.012)), 0.017, 0.014, 6, "player_metal", "head")
    k.box(p + Vector((0, 0.02, L * 0.45)), (0.03, 0.045, L), u.get("plume_color", "player_sec"), "head",
          taper=(0.6, 1.5), rot=(-18, 0, 0))
    k.box(p + Vector((0, 0.045, L * 0.85)), (0.022, 0.03, L * 0.45), u.get("plume_tip", "player_pri"), "head",
          taper=(0.4, 1.0), rot=(-35, 0, 0))


@kit.gear("house_pennant", hands="")
def g_pennant(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.15), u.get("spear_grip", 0.4)
    b = w + d * L * (1 - g)
    f = Vector(u.get("pennant_dir", (0.35, 1, 0.2)))
    f = (f - d * d.dot(f)).normalized()
    n = f.cross(d).normalized()
    o = b - d * 0.05
    pts = [(0, 0), (0.2, -0.015), (0.13, -0.05), (0.2, -0.085), (0, -0.09)]
    k.prism(pts, f, d, n, o, 0.008, u.get("pennant", "player_pri"), "hand.R")
    k.prism([(0, -0.03), (0.15, -0.035), (0.15, -0.055), (0, -0.06)], f, d, n, o + n * 0.004, 0.006,
            u.get("pennant2", "player_sec"), "hand.R")
    k.cyl(o + d * 0.004, o - d * 0.1, 0.015, 0.015, 6, "player_metal", "hand.R")


# ---- the house look on a spec ---------------------------------------------------------------
TRIM = {"buckle": "player_metal", "helmet_trim": "player_metal", "shield_rim": "player_metal",
        "clasp": "player_metal", "bow_tips": "player_metal", "hilt": "player_metal"}


def dress(spec, house="tabard", tuft=True, pennant=None):
    """The house look on one figure spec (returns a new dict): house = tabard | sash | panel | plaque | badge |
    armband | hat_plate, or a tuple of them, or None (already dressed), tuft (bool): the house plume on the helmet, pennant (default: any spear carries one), bright trim where
    the spec names none, the plaque on the shield."""
    s = dict(spec)
    for k_, v in TRIM.items():
        s.setdefault(k_, v)
    gear = list(s.get("gear", []))
    for h in ([house] if isinstance(house, str) else list(house or ())):
        gear.append("house_" + h)
    if tuft:
        gear.append("house_plume")
    if pennant is None:
        pennant = "spear" in gear or "sarissa" in gear
    if pennant:
        gear.append("house_pennant")
    if any(w in g for g in gear for w in ("shield", "scutum", "round", "kite", "heater", "buckler")):
        s.setdefault("emblem", "house")
    s["gear"] = gear
    return s


def troop(name, role, house="tabard", tuft=True, pennant=None, **spec):
    """A foot troop in the house look."""
    return {"name": name, "role": role, **dress(spec, house, tuft, pennant)}


def crewed(name, role, crew, house="tabard", tuft=True, **spec):
    """A chariot / elephant / engine / pair spec whose crew (or pair) all wear the house look. Each crew dict may
    set "house" / "tuft" / "pennant" for itself."""
    key = "pair" if spec.get("type") == "pb_pair" else "crew"
    spec[key] = [dress({k_: v for k_, v in c.items() if k_ not in ("house", "tuft", "pennant")},
                       c.get("house", house), c.get("tuft", tuft), c.get("pennant")) for c in crew]
    return {"name": name, "role": role, **spec}
