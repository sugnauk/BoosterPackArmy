"""L9 Kingdom of Kush: deep-brown skin, red kilts with leopard-skin aprons and
tails, gold armbands/earrings/collars, feathered Nubian archers, spotted hide shields."""
import kit
from kit import Vector

PALETTE_EXTRA = {
    "kush_skin": "#563220", "kush_skin_dark": "#3a2014",
    "kush_leopard": "#d49a3e", "kush_spot": "#2b1a10",
    "kush_red": "#a8281e", "kush_red_dark": "#661711",
}
SHADE_EXTRA = {"kush_skin": "kush_skin_dark", "kush_skin_dark": "kush_spot", "kush_leopard": "bronze_dark",
               "kush_red": "kush_red_dark", "kush_red_dark": "black"}

SPOTS = ((-0.32, 0.36), (0.05, 0.42), (0.34, 0.3), (-0.18, 0.15), (0.2, 0.08), (-0.36, -0.08),
         (0.0, -0.1), (0.33, -0.2), (-0.2, -0.32), (0.12, -0.38))

@kit.gear("kush_hide_shield", hands="L")
def kush_g_hide_shield(k, J, u):
    """Tall round-topped hide shield (kit 'tall' shape) with a scatter of leopard rosettes."""
    u = {**u, "shield_shape": "tall", "hide_spots": None, "emblem": None}
    kit.GEAR["shield"](k, J, u)
    C, U, V, N = kit.shield_frame(J, u)
    r = u.get("shield_r", 0.175)
    w, h = r * 0.95, r * 1.7
    M = kit.basis_mat(U, V, N, C)
    for x, y in SPOTS:
        k.box(None, (0.03, 0.026, 0.004), "kush_spot", "forearm.L", mat=M @ kit.T((x * w, y * h, 0.0205)) @ kit.euler((0, 0, 30)))
    for x, y in ((-0.05, 0.62), (0.18, 0.7), (-0.2, 0.74)):  # spots on the round top
        k.box(None, (0.026, 0.022, 0.004), "kush_spot", "forearm.L", mat=M @ kit.T((x * w, y * h, 0.0205)))
    kit.EMBLEMS["boss"](k, C + N * 0.02, U, V, N, {**u, "shield_r": 0.14}, u.get("shield_boss", "gold"), "forearm.L")

@kit.gear("kush_pelt_kilt", hands="")
def kush_g_pelt_kilt(k, J, u):
    """Leopard-skin apron over the kilt, with the tail hanging behind."""
    c = u.get("pelt", "kush_leopard")
    k.box((0, -0.143, 0.37), (0.13, 0.018, 0.16), c, "hips", taper=(0.7, 1), rot=(-12, 0, 0))
    for x, z in ((-0.03, 0.41), (0.035, 0.37), (-0.02, 0.33), (0.03, 0.31)):
        k.box((x, -0.154, z), (0.022, 0.006, 0.02), "kush_spot", "hips", rot=(-12, 0, 0))
    k.box((0, -0.154, 0.292), (0.13, 0.014, 0.018), u.get("pelt_trim", "gold"), "hips")
    k.cyl((0, 0.135, 0.43), (0.02, 0.205, 0.12), 0.018, 0.012, 5, c, "hips")       # tail
    k.cyl((0.02, 0.205, 0.12), (0.025, 0.215, 0.07), 0.013, 0.008, 5, "kush_spot", "hips")

@kit.gear("kush_earrings", hands="")
def kush_g_earrings(k, J, u):
    for sx in (-1, 1):
        k.cyl((sx * 0.128, 0.0, 0.8), (sx * 0.128, 0.0, 0.765), 0.016, 0.012, 6, "gold", "head")

@kit.gear("kush_pelt_spots", hands="")
def kush_g_pelt_spots(k, J, u):
    """Rosettes on the kit 'fur' torso pelt so it reads as leopard skin."""
    for x, z in ((-0.08, 0.62), (0.0, 0.6), (0.08, 0.63), (-0.05, 0.54), (0.04, 0.53), (0.11, 0.55),
                 (-0.1, 0.48), (0.0, 0.47), (0.09, 0.48)):
        k.box((x + 0.02, -0.094, z), (0.026, 0.008, 0.022), "kush_spot", "spine", rot=(0, -14, 30))

FACTION = {
    "id": "kingdom_of_kush", "level": 9, "age": 1, "name": "Kingdom of Kush",
    "style": {"skin": "kush_skin", "skin_shade": "kush_skin_dark", "hair": "hair_black", "torso": "kush_skin",
              "torso_hi": "kush_skin", "torso_detail": "muscle", "kilt": "kush_red", "hem": "gold",
              "belt": "kush_red_dark", "buckle": "gold", "feet": "leather", "armbands": "gold",
              "pelt": "kush_leopard", "shield_field": "kush_leopard", "shield_rim": "leather_dark",
              "flag": "kush_red", "spear_tip": "bronze_light"},
    "units": {
        "kush_brawlers": {"role": "Melee infantry", "pose": "club_raise", "torso_detail": "fur",
                          "helmet": "band", "band": "kush_red", "club_color": "wood_dark",
                          "club_spikes": "bronze_light", "bracers": "gold",
                          "gear": ["club", "kush_pelt_kilt", "kush_pelt_spots", "kush_earrings"]},
        "kush_spearmen": {"role": "Spear infantry", "pose": "spear_ready", "helmet": "band", "band": "gold",
                          "feathers": ["plume_white"], "collar": "gold", "strap": "kush_leopard",
                          "shield_r": 0.18, "busy_L": True,
                          "gear": ["spear", "kush_hide_shield", "kush_pelt_kilt", "kush_earrings"]},
        "nubian_archers": {"role": "Ranged infantry", "pose": "bow", "helmet": "band", "band": "kush_red",
                           "feathers": ["plume_white", "kush_red", "plume_white"], "bracers": "leather",
                           "bow": "wood_dark", "bow_tips": "gold", "quiver_color": "kush_leopard",
                           "fletch": "kush_red", "strap": "kush_red_dark",
                           "gear": ["bow", "quiver", "kush_pelt_kilt", "kush_earrings"]},
        "kush_war_drummers": {"role": "Signal support", "pose": "drum", "torso_detail": "fur",
                              "helmet": "band", "band": "gold", "drum_body": "kush_leopard",
                              "gear": ["drum", "kush_pelt_kilt", "kush_pelt_spots", "kush_earrings"]},
        "chariots": {"role": "Chariot", "type": "chariot", "chariot_color": "kush_red", "chariot_trim": "gold",
                     "chariot_emblem": "kush_leopard", "spokes": 6, "plume": "plume_white",
                     "horse": {"coat": "horse_bay", "mane": "black"}, "horse_cloth": "kush_leopard",
                     "horse_cloth_trim": "kush_red",
                     "crew": [{"pose": "drive", "helmet": "band", "band": "gold", "collar": "gold",
                               "gear": ["kush_earrings"]},
                              {"pose": "bow", "helmet": "band", "band": "kush_red",
                               "feathers": ["plume_white", "kush_red", "plume_white"], "collar": "gold",
                               "bow_tips": "gold", "quiver_color": "kush_leopard",
                               "gear": ["bow", "quiver", "kush_earrings"]}]},
        "levy_brawler": {"role": "Melee infantry", "pose": "brawler", "kilt": "leather_light", "hem": "leather",
                         "belt": "leather", "buckle": None, "armbands": None, "feet": "kush_skin",
                         "club_color": "wood", "club_len": 0.26, "club_r": 0.042, "gear": ["club"]},
    },
}
