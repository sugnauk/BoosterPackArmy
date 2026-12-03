"""L12 Achaemenid Persian Empire: Persian blue, royal purple, gold and yellow.
Immortals in fluted caps and rosette robes with apple-butted spears and violin
shields, Median trousers and hoods, wicker spara walls, golden eagle standard.
Boss: Xerxes I, the Age I climax boss (crenellated kidaris, purple-and-gold
robes, royal spear and sceptre, winged disc over his banner, double glow dais)."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "persia_purple": "#6b2d93", "persia_purple_dark": "#3f1858",
    "persia_blue": "#2a5fc4", "persia_blue_dark": "#18397c",
    "persia_yellow": "#e9c440", "persia_yellow_dark": "#b08b22",
    "persia_saffron": "#d9862b",
    "persia_wicker": "#b99b5c", "persia_wicker_dark": "#86693a",
}
SHADE_EXTRA = {"persia_purple": "persia_purple_dark", "persia_purple_dark": "black",
               "persia_blue": "persia_blue_dark", "persia_blue_dark": "black",
               "persia_yellow": "persia_yellow_dark", "persia_yellow_dark": "bronze_dark",
               "persia_saffron": "persia_yellow_dark",
               "persia_wicker": "persia_wicker_dark", "persia_wicker_dark": "leather_dark"}

# ---- poses -------------------------------------------------------------------
kit.POSES["persia_immortal"] = {  # disciplined overhand spear couched above the violin shield
    **kit.SHIELD_UP, "lean": 4, "twist": -12, "head": (0, 0, 10),
    "elbow_R": (-0.26, 0.06, 0.69), "wrist_R": (-0.22, -0.03, 0.79),
    "spear_dir": (0.05, -1, -0.24), "spear_grip": 0.5, "spear_len": 1.25,
    "knee_L": (0.10, -0.07, 0.22), "ankle_L": (0.11, -0.10, 0.055),
    "knee_R": (-0.10, 0.03, 0.215), "ankle_R": (-0.11, 0.05, 0.055),
}
kit.POSES["persia_xerxes"] = {  # King of Kings: royal spear levelled overhand for the thrust,
    # golden sceptre held upright at his side, wide regal stance
    "lean": 5, "twist": -14, "head": (-4, 0, 10),
    "elbow_R": (-0.27, 0.06, 0.70), "wrist_R": (-0.22, -0.03, 0.80),
    "spear_dir": (0.06, -1, -0.16), "spear_grip": 0.42, "spear_len": 1.55,
    "elbow_L": (0.23, -0.03, 0.51), "wrist_L": (0.22, -0.13, 0.48), "sceptre_dir": (0.08, -0.25, 1),
    "knee_L": (0.12, -0.08, 0.22), "ankle_L": (0.14, -0.12, 0.055),
    "knee_R": (-0.12, 0.04, 0.215), "ankle_R": (-0.14, 0.08, 0.055),
}


shield_frame = kit.shield_frame
robe_r = kit.robe_r


# ---- helmets -----------------------------------------------------------------
@kit.helmet("persia_fluted_cap")  # tall fluted felt cap of the Immortals
def h_fluted(k, u):
    c, trim = u.get("helmet_color", "persia_yellow"), u.get("helmet_trim", "gold")
    k.cyl((0, 0, 0.86), (0, 0, 1.07), 0.124, 0.14, 12, c, "head")
    k.ring((0, 0, 0.965), (0, 0, 1), 0.133, 12, (0.022, 0.014, 0.19), kit.shade(c), "head", start=15)
    k.cyl((0, 0, 1.065), (0, 0, 1.08), 0.145, 0.145, 12, trim, "head")
    k.cyl((0, 0, 0.855), (0, 0, 0.885), 0.13, 0.13, 12, trim, "head")
    for sx in (-1, 1):  # fillet ribbons behind
        k.box((sx * 0.035, 0.13, 0.80), (0.032, 0.012, 0.13), trim, "head", rot=(8, 0, 0))


@kit.helmet("persia_kidaris")  # crenellated royal crown
def h_kidaris(k, u):
    g, j = u.get("helmet_color", "gold"), u.get("jewel", "persia_blue")
    k.cyl((0, 0, 0.855), (0, 0, 1.12), 0.126, 0.145, 12, g, "head")
    k.cyl((0, 0, 0.85), (0, 0, 0.885), 0.133, 0.133, 12, "bronze", "head")
    k.ring((0, 0, 0.93), (0, 0, 1), 0.137, 12, (0.03, 0.012, 0.034), j, "head", color2="white")
    k.ring((0, 0, 1.04), (0, 0, 1), 0.143, 12, (0.022, 0.012, 0.022), "white", "head", color2=j, start=15)
    k.cyl((0, 0, 1.105), (0, 0, 1.115), 0.138, 0.138, 12, u.get("crown_inner", "persia_purple"), "head")
    for i in range(12):  # battlements
        if i % 2:
            continue
        a = 2 * math.pi * (i + 0.5) / 12
        k.box((0.138 * math.cos(a), 0.138 * math.sin(a), 1.14), (0.07, 0.03, 0.055), g, "head",
              rot=(0, 0, math.degrees(a) + 90))
        k.box((0.141 * math.cos(a), 0.141 * math.sin(a), 1.14), (0.022, 0.03, 0.022), j, "head",
              rot=(0, 0, math.degrees(a) + 90))
    for sx in (-1, 1):  # diadem ribbons
        k.box((sx * 0.04, 0.15, 0.79), (0.036, 0.012, 0.2), u.get("ribbon", "persia_purple"), "head", rot=(10, 0, 0))


# ---- gear --------------------------------------------------------------------
@kit.gear("persia_apple", hands="")  # golden apple counterweight instead of a butt-spike
def g_apple(k, J, u):
    w = J["wrist_R"]
    d = Vector(u.get("spear_dir", (0, -0.12, 1))).normalized()
    L, g = u.get("spear_len", 1.15), u.get("spear_grip", 0.4)
    a = w - d * L * g
    c = u.get("apple", "gold")
    k.cyl(a + d * 0.02, a - d * 0.01, 0.017, 0.022, 6, c, "hand.R")
    k.ico(a - d * 0.035, 0.036, c, "hand.R")


# court sleeves and robe embroidery moved into the kit ("flared_sleeves", "robe_pattern");
# the Persian names stay as aliases.
kit.GEAR["persia_sleeves"] = kit.GEAR["flared_sleeves"]
kit.GEAR["persia_robe_pattern"] = kit.GEAR["robe_pattern"]
kit.GEAR_HANDS.update({"persia_sleeves": "", "persia_robe_pattern": ""})


@kit.gear("persia_violin_shield", hands="L")  # dipylon / "violin" shield of hide over wicker
def g_violin(k, J, u):
    C, U, V, N = shield_frame(J, u)
    s = u.get("shield_r", 0.17) / 0.17
    rim, field = u.get("shield_rim", "leather"), u.get("shield_field", "persia_wicker")
    for off, r in ((-0.07, 0.13), (0.11, 0.098)):
        c = C + V * off * s
        k.cyl(c - N * 0.024, c - N * 0.004, (r + 0.012) * s, (r + 0.012) * s, 12, rim, "forearm.L")
        k.cyl(c - N * 0.004, c + N * 0.01, r * s, r * s, 12, field, "forearm.L")
    F = C + N * 0.01
    for v, w in ((-0.15, 0.13), (-0.07, 0.22), (0.01, 0.17), (0.11, 0.16), (0.17, 0.1)):
        k.strip(F, U, V, N, (-w / 2 * s, v * s), (w / 2 * s, v * s), 0.012, 0.006, kit.shade(field), "forearm.L",
                lift=0.002)
    k.strip(F, U, V, N, (0, -0.19 * s), (0, 0.19 * s), 0.024, 0.008, u.get("emblem_color", "gold"), "forearm.L",
            lift=0.004)
    k.cyl(F + V * -0.07 * s, F + V * -0.07 * s + N * 0.03, 0.04 * s, 0.018 * s, 8, u.get("emblem_color", "gold"),
          "forearm.L")


@kit.gear("persia_spara", hands="")  # tall wicker spara planted in front of the archer
def g_spara(k, J, u):
    c, ctr = u.get("spara", "persia_wicker"), Vector((0.04, -0.46, 0.27))
    M = kit.T(ctr) @ kit.euler((-10, 0, 0))
    P = lambda x, z: (M @ Vector((x, 0, z)))
    W, H = 0.38, 0.5
    k.box(None, (W, 0.03, H), c, "root", mat=M)
    for i in range(6):
        z = -H / 2 + 0.05 + i * 0.08
        k.box(None, (W * 0.98, 0.036, 0.016), kit.shade(c), "root", mat=M @ kit.T((0, 0, z)))
    for sx in (-1, 1):
        k.box(None, (0.03, 0.04, H + 0.02), "leather", "root", mat=M @ kit.T((sx * W / 2, 0, 0)))
    k.box(None, (W + 0.03, 0.04, 0.04), u.get("spara_band", "persia_purple"), "root", mat=M @ kit.T((0, 0, H / 2)))
    k.cyl(P(0, H / 2 - 0.05) + Vector((0, 0.01, 0)), Vector((0.04, -0.28, 0.0)), 0.01, 0.01, 4, "wood", "root")


@kit.gear("persia_bowcase", hands="")  # gorytos-style bow case on the left hip
def g_bowcase(k, J, u):
    c = u.get("bowcase", "persia_yellow")
    k.box((0.15, 0.04, 0.36), (0.04, 0.12, 0.26), c, "hips", rot=(-20, 0, 0))
    k.box((0.172, 0.04, 0.36), (0.006, 0.08, 0.16), kit.shade(c), "hips", rot=(-20, 0, 0))


@kit.gear("persia_sagaris_axe", hands="R")  # sagaris battle-axe: blade one side, hammer the other
def g_sagaris(k, J, u):
    w = J["wrist_R"]
    fd = (w - J["elbow_R"]).normalized()
    d = Vector(u.get("sword_dir", tuple(fd + Vector((0, -0.3, 0.7))))).normalized()
    k.cyl(w - d * 0.08, w + d * 0.42, 0.013, 0.013, 6, "wood_dark", "hand.R")
    for t in (0.0, 0.3, 0.42):
        k.cyl(w + d * (t - 0.012), w + d * (t + 0.012), 0.018, 0.018, 6, "gold", "hand.R")
    side = d.cross(Vector((1, 0, 0))).normalized()
    if side.length < 0.1:
        side = Vector((0, -1, 0))
    h = w + d * 0.37
    k.beam(h, h - side * 0.13, 0.014, 0.09, u.get("blade", "iron"), "hand.R", taper=(1, 1.5), up=d)
    k.beam(h, h + side * 0.07, 0.03, 0.03, "iron_dark", "hand.R", taper=(0.6, 0.6), up=d)
    k.cyl(w + d * 0.42, w + d * 0.5, 0.012, 0.0, 4, "iron", "hand.R")


@kit.gear("persia_eagle_banner", hands="R")  # golden eagle standard with a purple vexillum
def g_eagle(k, J, u):
    w = J["wrist_R"]
    x, y = w.x, w.y
    k.cyl((x, y, 0.0), (x, y, 1.5), 0.014, 0.014, 6, "wood_dark", "hand.R")
    for z in (0.95, 1.38):
        k.cyl((x, y, z), (x, y, z + 0.03), 0.026, 0.026, 6, "gold", "hand.R")
    k.cyl((x + 0.01, y, 1.4), (x - 0.34, y, 1.4), 0.012, 0.012, 5, "gold", "hand.R")       # crossbar outward
    fl = u.get("flag", "persia_purple")
    fx = x - 0.18
    k.box((fx, y + 0.01, 1.2), (0.3, 0.014, 0.36), fl, "hand.R")
    for dz in (-0.17, 0.17):
        k.box((fx, y + 0.01, 1.2 + dz), (0.3, 0.018, 0.025), "gold", "hand.R")
    k.box((fx, y + 0.01, 1.21), (0.1, 0.02, 0.1), "gold", "hand.R", rot=(0, 45, 0))
    k.box((fx, y + 0.01, 1.21), (0.05, 0.024, 0.05), "persia_blue", "hand.R", rot=(0, 45, 0))
    for i in range(5):  # tassels
        k.box((fx - 0.12 + i * 0.06, y + 0.01, 0.99), (0.02, 0.014, 0.05), "gold", "hand.R", taper=(0.3, 1),
              rot=(180, 0, 0))
    # eagle on a gold perch disc
    t = Vector((x, y, 1.5))
    k.cyl(t, t + Vector((0, 0, 0.025)), 0.05, 0.05, 8, "gold", "hand.R")
    k.chamfer(t + Vector((0, 0.0, 0.09)), (0.06, 0.07, 0.12), "gold", "hand.R", bevel=0.3)
    k.box(t + Vector((0, -0.04, 0.16)), (0.045, 0.06, 0.045), "gold", "hand.R")
    k.box(t + Vector((0, -0.075, 0.155)), (0.018, 0.03, 0.02), "persia_yellow_dark", "hand.R", taper=(0.5, 0.5))
    for sx in (-1, 1):
        k.beam(t + Vector((sx * 0.025, 0, 0.11)), t + Vector((sx * 0.2, 0.01, 0.2)), 0.07, 0.014, "gold", "hand.R",
               taper=(0.6, 1), up=(0, 1, 0))
        k.beam(t + Vector((sx * 0.12, 0, 0.13)), t + Vector((sx * 0.22, 0.01, 0.09)), 0.05, 0.012, "bronze",
               "hand.R", taper=(0.4, 1), up=(0, 1, 0))
    k.box(t + Vector((0, 0.04, 0.05)), (0.06, 0.04, 0.05), "gold", "hand.R", taper=(1.5, 1))


@kit.gear("persia_sceptre", hands="L")  # short golden sceptre in the left hand
def g_sceptre(k, J, u):
    w = J["wrist_L"]
    d = Vector(u.get("sceptre_dir", (0.05, -0.45, 0.9))).normalized()
    k.cyl(w - d * 0.07, w + d * 0.36, 0.012, 0.012, 6, "gold", "hand.L")
    k.ico(w + d * 0.38, 0.032, "gold", "hand.L")
    k.ico(w + d * 0.41, 0.016, u.get("jewel", "persia_blue"), "hand.L")
    k.ico(w - d * 0.075, 0.02, "gold", "hand.L")


@kit.gear("persia_royal_beard", hands="")  # long ringleted royal beard reaching the chest
def g_royal_beard(k, J, u):
    b = u.get("beard", "hair_black")
    k.box((0, -0.08, 0.605), (0.16, 0.075, 0.09), b, "head", taper=(1.18, 1))
    for z in (0.585, 0.62):
        k.box((0, -0.119, z), (0.17, 0.008, 0.01), "hair_brown", "head")
    for sx in (-1, 0, 1):
        k.ico((sx * 0.05, -0.1, 0.56), 0.018, "gold", "head")  # gold beard beads


@kit.gear("persia_faravahar", hands="")  # winged disc spread above the king's back banner
def g_faravahar(k, J, u):
    g = u.get("boss_trim", "gold")
    c = Vector((0.0, 0.155, 1.53))
    k.cyl(c + Vector((0, -0.012, 0)), c + Vector((0, 0.012, 0)), 0.06, 0.06, 12, g, "spine")
    k.cyl(c + Vector((0, -0.016, 0)), c + Vector((0, -0.012, 0)), 0.035, 0.035, 10, u.get("glow", "glow_gold"), "spine")
    for sx in (-1, 1):
        for i, (L, dz, w) in enumerate(((0.33, 0.035, 0.04), (0.29, 0.0, 0.035), (0.23, -0.034, 0.03))):
            a = c + Vector((sx * 0.05, 0, dz))
            b = c + Vector((sx * L, 0, dz + 0.05 - i * 0.012))
            k.beam(a, b, w, 0.012, g if i != 1 else "bronze_light", "spine", taper=(0.55, 1), up=(0, 1, 0))
    for dx in (-0.03, 0.0, 0.03):  # tail feathers
        k.beam(c + Vector((dx * 0.5, 0, -0.05)), c + Vector((dx * 1.6, 0, -0.14)), 0.025, 0.012, g, "spine",
               taper=(0.6, 1), up=(0, 1, 0))


@kit.gear("persia_imperial_dais", hands="")  # extra outer glow ring around the boss base
def g_dais(k, J, u):
    # outermost terrace around the kit's stepped boss dais: lapis floor, glow ring, gold rays
    k.cyl((0, 0, -0.008), (0, 0, 0.004), 0.53, 0.53, 28, u.get("dais", "persia_blue_dark"), "root")
    k.ring((0, 0, 0.006), (0, 0, 1), 0.49, 28, (0.11, 0.035, 0.012), u.get("dais_glow", "glow_amber"), "root")
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        p = Vector((math.cos(a), math.sin(a), 0))
        k.beam(p * 0.44 + Vector((0, 0, 0.008)), p * 0.6 + Vector((0, 0, 0.008)), 0.05, 0.016, "gold", "root",
               taper=(0.1, 1), up=(0, 0, 1))


# ---- faction -----------------------------------------------------------------
MEDE = {"torso_detail": "tunic", "skirt_bottom": 0.26, "boots": "leather", "helmet": "hood", "hood_stripes": None}

FACTION = {
    "id": "achaemenid_persian_empire", "level": 12, "age": 1, "name": "Achaemenid Persian Empire",
    "style": {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "beard_style": "square",
              "long_hair": True, "torso": "persia_blue", "kilt": "persia_blue", "torso_detail": "tunic",
              "hem": "gold", "belt": "gold", "buckle": "persia_purple", "feet": "persia_yellow",
              "shield_rim": "leather", "shield_field": "persia_wicker", "emblem_color": "gold",
              "spear_tip": "bronze_light", "blade": "iron", "flag": "persia_purple",
              "quiver_color": "persia_yellow", "fletch": "white", "bow": "wood_dark", "bow_tips": "gold"},
    "units": {
        "achaemenid_persian_brawlers": {
            **MEDE, "role": "Melee infantry", "pose": "brawler", "helmet_color": "persia_purple",
            "torso": "persia_yellow", "kilt": "persia_yellow", "sleeve": "persia_yellow", "hem": "persia_purple",
            "thigh": "persia_blue", "shin": "persia_blue", "belt": "persia_purple", "buckle": "gold",
            "gear": ["wraps"]},
        "persian_immortals": {
            "role": "Elite infantry", "pose": "persia_immortal", "scale": 1.15, "busy_L": True,
            "helmet": "persia_fluted_cap", "helmet_color": "persia_yellow", "helmet_trim": "gold",
            "torso": "persia_blue", "kilt": "persia_blue", "long_robe": "persia_blue", "hem": "gold", "thigh": "persia_blue", "shin": "persia_blue",
            "sleeve": "persia_blue", "forearm": "persia_blue", "cuff": "gold",
            "robe_pattern": "gold", "robe_pattern2": "white", "robe_band": "persia_yellow",
            "torso_trim": "gold", "spear_tip": "gold", "apple": "gold", "sauroter": False,
            "shield_offset": (0.02, -0.04, -0.03),
            "gear": ["spear", "persia_apple", "persia_violin_shield", "quiver", "persia_sleeves",
                     "persia_robe_pattern"]},
        "persian_archers": {
            **MEDE, "role": "Ranged infantry", "pose": "bow", "helmet_color": "persia_yellow",
            "hood_stripes": "persia_purple", "torso": "persia_purple", "kilt": "persia_purple",
            "sleeve": "persia_purple", "thigh": "persia_yellow", "shin": "persia_yellow", "bracers": "leather",
            "gear": ["bow", "quiver", "persia_bowcase", "persia_spara"]},
        "achaemenid_persian_war_drummers": {
            **MEDE, "role": "Signal support", "pose": "drum", "helmet_color": "linen",
            "torso": "persia_blue", "kilt": "persia_blue", "sleeve": "persia_blue",
            "thigh": "persia_purple", "shin": "persia_purple", "strap": "leather",
            "drum_body": "persia_yellow", "gear": ["drum"]},
        "achaemenid_persian_champions": {
            **MEDE, "role": "Elite infantry", "pose": "sword_strike", "scale": 1.15, "busy_L": True,
            "helmet_color": "persia_blue", "hood_stripes": "gold",
            "torso": "gold", "torso_hi": "persia_yellow_dark", "torso_detail": "scale", "torso_trim": "persia_purple",
            "kilt": "persia_purple", "sleeve": "persia_blue", "thigh": "persia_purple", "shin": "persia_purple",
            "pauldrons": "gold", "bracers": "gold", "cape": "persia_purple", "clasp": "gold",
            "shield_field": "persia_purple", "shield_rim": "gold", "shield_r": 0.18, "blade": "iron",
            "boots": "persia_yellow_dark",
            "gear": ["persia_sagaris_axe", "persia_violin_shield"]},
        "persian_standard_bearer": {
            "role": "Signal support", "pose": "banner", "helmet": "persia_fluted_cap", "helmet_color": "persia_blue",
            "helmet_trim": "gold", "torso": "persia_yellow", "kilt": "persia_yellow", "long_robe": "persia_yellow", "thigh": "persia_yellow", "shin": "persia_yellow",
            "hem": "persia_purple", "sleeve": "persia_yellow", "forearm": "persia_yellow", "cuff": "persia_purple",
            "robe_pattern": "persia_blue", "robe_pattern2": "persia_purple", "robe_band": "persia_purple",
            "collar": "gold", "belt": "persia_purple", "buckle": "gold",
            "gear": ["persia_eagle_banner", "persia_sleeves", "persia_robe_pattern"]},
        "xerxes_i": {
            "role": "Age climax boss", "name": "Xerxes I", "boss": True, "scale": 1.55,
            "pose": "persia_xerxes", "attack": "thrust", "busy_L": True,
            "helmet": "persia_kidaris", "helmet_color": "gold", "jewel": "persia_blue",
            "torso": "persia_purple", "kilt": "persia_purple", "long_robe": "persia_purple", "hem": "gold", "thigh": "persia_purple_dark", "shin": "persia_purple_dark",
            "sleeve": "persia_purple", "forearm": "persia_purple", "cuff": "gold",
            "robe_pattern": "gold", "robe_pattern2": "persia_yellow", "robe_band": "gold",
            "collar": "gold", "torso_trim": "gold", "belt": "gold", "buckle": "persia_blue",
            "cape": "persia_purple", "clasp": "gold", "bracers": "gold", "armbands": "gold",
            "spear_tip": "gold", "spear_head": 0.22, "spear_head_style": "broad", "binding": "persia_purple",
            "sauroter": False, "apple": "gold",
            "boss_banner": "persia_purple", "boss_banner2": "persia_blue", "boss_banner_style": "twin",
            "boss_emblem": "star", "boss_emblem_color": "gold", "boss_banner_offset": (0, 0.01, 0.0),
            "glow": "glow_violet", "glow2": "glow_purple", "dais_glow": "glow_amber", "boss_ring": "dais",
            "boss_base": "persia_purple_dark", "boss_trim": "gold",
            "gear": ["spear", "persia_apple", "persia_sceptre", "persia_sleeves", "persia_robe_pattern",
                     "persia_royal_beard", "persia_faravahar", "persia_imperial_dais"]},
    },
}
