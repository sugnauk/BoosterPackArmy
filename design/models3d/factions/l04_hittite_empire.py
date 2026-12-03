"""L4 Hittite Empire: disciplined Anatolian chariot power.
Faction look: deep red tunics over cream kilts, pointed bronze helmets with a
black horsehair tail, long black braids, upturned-toe boots, waisted
(figure-8) hide shields and crescent axes. Three-man heavy chariots."""
import math
from mathutils import Vector
import kit

PALETTE_EXTRA = {
    "hittite_red": "#7e2b22", "hittite_red_dk": "#4f1915",
    "hittite_cream": "#d9bf96", "hittite_cream_dk": "#a78a62",
    "hittite_horse": "#ad7c4c", "hittite_horse_dk": "#6e4a2c",
}
SHADE_EXTRA = {
    "hittite_red": "hittite_red_dk", "hittite_cream": "hittite_cream_dk",
    "hittite_horse": "hittite_horse_dk", "hittite_red_dk": "black", "hittite_cream_dk": "leather",
}

# ---- poses -----------------------------------------------------------------------
kit.POSES["hittite_axe_raise"] = {
    "lean": 6, "twist": 8, "head": (0, 0, -6),
    "elbow_R": (-0.26, 0.05, 0.70), "wrist_R": (-0.21, 0.0, 0.84),
    "sword_dir": (0.1, 0.4, 1),
    "elbow_L": (0.21, -0.07, 0.54), "wrist_L": (0.14, -0.20, 0.60),
    **kit.LUNGE,
}
kit.POSES["hittite_shield_bearer"] = {
    **kit.SHIELD_UP, "lean": 4, "twist": -6,
    "elbow_R": (-0.21, -0.04, 0.50), "wrist_R": (-0.18, -0.13, 0.46),
}


# ---- helmets / gear -----------------------------------------------------------------
@kit.helmet("hittite_helm")
def h_hittite(k, u):
    """Pointed bronze helmet, neck guard and a black horsehair tail."""
    kit.HELMETS["conical"](k, u)
    M = u.get("helmet_color", "bronze")
    k.box((0, 0.112, 0.81), (0.22, 0.03, 0.12), M, "head", taper=(1.05, 1))
    tail = u.get("helmet_tail", "hair_black")
    pts = [Vector(p) for p in ((0, 0.0, 1.1), (0, 0.08, 1.1), (0, 0.15, 1.0), (0, 0.18, 0.86), (0, 0.18, 0.74))]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.cyl(a, b, 0.028 - i * 0.003, 0.026 - i * 0.003, 5, tail, "head")
    k.ico(pts[0], 0.024, u.get("helmet_trim", "bronze_dark"), "head")


@kit.gear("hittite_braid", hands="")
def g_braid(k, J, u):
    """Long black braid down the back."""
    h = u.get("hair", "hair_black")
    for i, (y, z) in enumerate(((0.12, 0.8), (0.135, 0.72), (0.145, 0.64), (0.15, 0.565))):
        k.box((0, y, z), (0.05 - i * 0.005, 0.04, 0.085), h if i % 2 == 0 else kit.shade(h), "head", rot=(-8, 0, 0))
    k.cyl((0, 0.15, 0.53), (0, 0.15, 0.51), 0.022, 0.022, 6, u.get("band", "hittite_red"), "head")
    k.cyl((0, 0.15, 0.51), (0, 0.155, 0.46), 0.02, 0.0, 5, h, "head")


@kit.gear("hittite_boot_tips", hands="")
def g_boot_tips(k, J, u):
    """Upturned toes of Hittite boots."""
    b = u.get("boots") or "leather"
    for s in "RL":
        a = J["ankle_" + s]
        k.cyl((a.x, a.y - 0.085, 0.03), (a.x, a.y - 0.14, 0.09), 0.028, 0.0, 5, b, "shin." + s)


@kit.gear("hittite_shield", hands="L")
def g_hittite_shield(k, J, u):
    """Tall waisted (figure-8) hide shield with bronze rib and boss."""
    C, U, V, N = kit.shield_frame(J, {"shield_offset": (0.02, -0.04, -0.03), **u})
    M = kit.basis_mat(U, V, N, C)
    r, off = u.get("shield_lobe", 0.15), u.get("shield_lobe_off", 0.13)
    field, rim = u.get("shield_field", "hittite_cream"), u.get("shield_rim", "leather")
    em = u.get("emblem_color", "bronze")
    for sv in (-1, 1):  # two overlapping round lobes = waisted figure-8 outline
        L = C + V * sv * off
        k.cyl(L - N * 0.03, L - N * 0.004, r * 0.8, r + 0.014, 14, kit.shade(rim), "forearm.L")
        k.cyl(L - N * 0.004, L + N * 0.008, r + 0.014, r + 0.014, 14, rim, "forearm.L")
        k.cyl(L + N * 0.008, L + N * 0.014, r, r, 14, field, "forearm.L")
        k.cyl(L + N * 0.014, L + N * 0.018, r * 0.55, r * 0.55, 10, kit.shade(field), "forearm.L")
        for i in range(5):
            a = math.radians(90 * sv + (i - 2) * 38)
            k.stud(L + N * 0.016 + (U * math.cos(a) + V * math.sin(a)) * (r - 0.01), 0.011, em, "forearm.L", n=N)
    k.box(None, (0.03, (off + r) * 1.9, 0.014), em, "forearm.L", mat=M @ kit.T((0, 0, 0.02)))
    kit.EMBLEMS["boss"](k, C + N * 0.02, U, V, N, u, em, "forearm.L")


@kit.gear("hittite_axe", hands="R")
def g_hittite_axe(k, J, u):
    """Bronze crescent (eye) axe."""
    w = J["wrist_R"]
    d = Vector(u.get("sword_dir", (0, -0.3, 1))).normalized()
    a, b = w - d * 0.08, w + d * 0.4
    k.cyl(a, b, 0.015, 0.015, 6, "wood_dark", "hand.R")
    k.cyl(w - d * 0.05, w + d * 0.05, 0.019, 0.019, 6, "leather_dark", "hand.R")
    side = d.cross(Vector((1, -0.8, 0)).normalized()).normalized()  # blade turned toward the camera
    if side.length < 0.1:
        side = Vector((0, -1, 0))
    head = b - d * 0.07
    k.cyl(head - d * 0.045, head + d * 0.045, 0.026, 0.026, 6, "bronze_dark", "hand.R")
    k.beam(head, head - side * 0.12, 0.014, 0.06, "bronze", "hand.R", taper=(1, 2.0), up=d)
    edge = head - side * 0.12
    for sd in (1, -1):
        k.leaf(edge + d * sd * 0.05, (d * sd + side * 0.6).normalized(), 0.07, 0.022, 0.008, "bronze_light",
               "hand.R", mid=0.4, side=side.cross(d))
    k.beam(edge, edge - side * 0.012, 0.016, 0.1, "bronze_light", "hand.R", up=d)
    k.cyl(head, head + side * 0.04, 0.016, 0.0, 4, "bronze_dark", "hand.R")
    for sd in (-1, 1):  # rivets through the eye socket + haft collar
        k.stud(head - side * 0.03 + d * sd * 0.02, 0.009, "bronze_dark", "hand.R", n=side.cross(d))
    k.cyl(head - d * 0.06, head - d * 0.05, 0.02, 0.02, 6, "bronze_dark", "hand.R")


FACTION = {
    "id": "hittite_empire", "level": 4, "age": 1, "name": "Hittite Empire",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "long_hair": False,
              "torso": "hittite_red", "torso_detail": "tunic", "kilt": "hittite_cream",
              "hem": "hittite_red", "belt": "leather_dark", "buckle": "bronze", "boots": "leather",
              "spear_tip": "bronze_light", "blade": "bronze_light", "helmet_color": "bronze",
              "shield_field": "hittite_cream", "shield_rim": "leather", "emblem_color": "bronze",
              "band": "hittite_red", "flag": "hittite_red"},
    "units": {
        "hittite_brawlers": {
            "role": "Melee infantry", "pose": "hittite_axe_raise", "helmet": "band", "kilt": "hittite_red",
            "hem": "hittite_red_dk", "bracers": "leather", "armbands": "bronze",
            "gear": ["hittite_axe", "hittite_braid", "hittite_boot_tips"]},
        "hittite_spearmen": {
            "role": "Spear infantry", "pose": "spear_ready", "helmet": "hittite_helm", "spear_len": 1.3,
            "torso_trim": "bronze_dark", "shield_normal": (0.25, -1, 0.0),
            "gear": ["spear", "hittite_shield", "hittite_boot_tips"]},
        "hittite_skirmishers": {
            "role": "Skirmisher", "pose": "throw", "helmet": "band", "torso": "hittite_cream",
            "kilt": "hittite_cream", "hem": "hittite_red", "boots": None, "feet": "leather",
            "gear": ["javelin", "hittite_braid"]},
        "hittite_war_drummers": {
            "role": "Signal support", "pose": "drum", "helmet": "hittite_helm", "strap": "leather",
            "drum_body": "hittite_cream", "gear": ["drum", "hittite_boot_tips"]},
        "heavy_chariots": {
            "role": "Chariot", "type": "chariot", "chariot_color": "hittite_red", "chariot_trim": "bronze",
            "chariot_emblem": "bronze_light", "spokes": 6,
            "horse": {"coat": "hittite_horse", "mane": "horse_black"},
            "horses": [{}, {"coat": "horse_bay_dark", "mane": "black", "socks": "horse_black"}],
            "horse_cloth": "hittite_red", "horse_cloth_trim": "bronze",
            "tack": {"plume": "hittite_red", "collar": "bronze"},
            "crew": [
                {"pose": "drive", "helmet": "hittite_helm", "at": (0.0, 0.14)},
                {"pose": "hittite_shield_bearer", "helmet": "hittite_helm", "at": (0.15, 0.26),
                 "gear": ["shield"], "shield_shape": "round", "emblem": "sun", "shield_r": 0.16,
                 "shield_rim": "bronze"},
                {"pose": "spear_ready", "helmet": "hittite_helm", "at": (-0.15, 0.28), "spear_len": 1.4,
                 "gear": ["spear"]},
            ]},
        "levy_archer": {
            "role": "Ranged infantry", "pose": "bow", "helmet": "band", "band": "leather",
            "torso": "hittite_cream", "kilt": "hittite_cream", "hem": "hittite_cream_dk", "boots": None,
            "feet": "leather", "quiver_color": "hittite_red",
            "gear": ["bow", "quiver", "hittite_braid"]},
    },
}
