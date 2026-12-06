"""L72 German Wehrmacht (the German army, 1939-45), a command bunker: field-grey riflemen in the
M35 Stahlhelm with the Kar98k, gas-mask canister and stick grenades; panzergrenadiers in
splinter-pattern smocks firing MP40s from the hip; an MG 42 team (gunner and ammunition
bearer); radio operators with backpack sets; a Panzer IV in panzer grey with its commander
in the cupola; and an Sd.Kfz. 251 halftrack with a shielded MG 42. Boss: the dictator as a
historical caricature (peaked cap with a red band, red collar tabs, field-grey tunic, brown
cross-strap, gold buttons) haranguing from a dais ringed in red glow, under a field-grey
swallow-tailed banner with a black seam and the national cross (Balkenkreuz: black, edged in white) on a grey crossbar.

The army's cloth is field grey and black: the boss's banner and the vehicles' pennants carry no red at all, so nothing
echoes the party flag. Red stays only on collar tabs, cap bands and the boss's dais glow (the stage's battlefield mood adds red firelight and a smoke-reddened sky,
data/deck/battlefields.json). The rule for its cloth: no flag, banner or pennant carries a
black or white emblem or band on red. Red cloth is plain red (a darker-red seam at most): no
black, no white, no disc, no cross, so never a red, white and black composition and never a
white circle on red. The Balkenkreuz stays on the vehicles' grey hulls, never on red cloth.
Only the national Balkenkreuz and the plain army eagle badge appear: no party symbol and no
paramilitary marks. tests/deck_tests.gd greps this file for banned terms and checks the
banner's and pennant's emblem and band colours against the rule."""
import kit  # noqa: F401

# The army's signature red: banners, collar tabs, cap bands and vehicle pennants. Red cloth stays plain red (a
# darker-red seam at most): no black or white emblem or band on it, no white disc, no armband.
PALETTE_EXTRA = {"b72_red": "#b3121b", "b72_red_dark": "#6a0a10"}
SHADE_EXTRA = {"b72_red": "b72_red_dark"}


from parts import band_67_84 as b67  # noqa: E402


@kit.helmet("l72_cap")  # the boss's peaked cap, set higher than the troops' so hair, brows and eyes read
def h_l72_cap(k, u):
    M = u.get("helmet_color", "b67_feldgrau")
    band = u.get("cap_band", "b72_red")
    k.cyl((0, 0.012, 0.912), (0, 0.012, 0.955), 0.118, 0.12, 12, band, "head")
    k.cyl((0, 0.012, 0.955), (0, 0.012, 0.995), 0.12, 0.158, 12, M, "head")
    k.chamfer((0, 0.004, 1.004), (0.32, 0.3, 0.034), M, "head", bevel=0.35, rot=(-9, 0, 0))
    k.box((0, -0.13, 0.918), (0.19, 0.055, 0.011), u.get("visor", "black"), "head", rot=(-14, 0, 0))
    k.box((0, -0.12, 0.93), (0.19, 0.008, 0.009), u.get("helmet_trim", "b67_brass"), "head")   # chin cord
    b67.badge(k, {**u, "badge": u.get("badge", "eagle")}, (0, -0.132, 0.985), (0, -1, 0.3), 0.022)
    k.stud((0, -0.121, 0.94), 0.011, u.get("badge_color", "b67_brass"), "head", n=(0, -1, 0))


@kit.gear("l72_face", hands="")
def g_face(k, J, u):
    """The boss's face: a dark side-parted fringe swept across the forehead, heavy stern brows pulled down to a
    frown, a hard square toothbrush moustache and a set jaw."""
    hair = u.get("hair", "hair_black")
    # side hair and the part line under the cap band
    for sx in (-1, 1):
        k.box((sx * 0.108, -0.035, 0.885), (0.02, 0.09, 0.07), hair, "head")
    # the fringe: from the part (his right) sweeping down across to the left temple
    k.box((0.02, -0.106, 0.9), (0.15, 0.022, 0.03), hair, "head", rot=(0, -16, 0))
    k.box((-0.07, -0.104, 0.878), (0.045, 0.02, 0.03), hair, "head", rot=(0, -30, 0))
    # stern brows: thick, low, angled down toward the nose
    for sx in (-1, 1):
        k.box((sx * 0.045, -0.111, 0.866), (0.056, 0.016, 0.017), hair, "head", rot=(0, sx * 16, 0))
    # toothbrush moustache, square and dark
    k.box((0, -0.125, 0.774), (0.054, 0.03, 0.034), u.get("moustache", hair), "head")
    # a set jaw: a slightly squarer chin plane
    k.box((0, -0.092, 0.738), (0.1, 0.03, 0.028), u.get("skin_shade", "skin"), "head")


@kit.gear("l72_collar", hands="")
def g_collar(k, J, u):
    """Red collar tabs on the tunic."""
    c = u.get("collar", "b72_red")
    for sx in (-1, 1):
        k.box((sx * 0.05, -0.08, 0.692), (0.05, 0.014, 0.03), c, "spine")


@kit.gear("l72_pennant", hands="")
def g_pennant(k, J, u):
    """A field-grey command pennant on a short staff (for the radio men and crews): PENNANT's colours, a black
    seam at the hoist and nothing else on the cloth."""
    k.cyl((0.1, 0.09, 0.45), (0.12, 0.11, 1.05), 0.008, 0.008, 5, "b67_steel", "spine")
    k.box((0.17, 0.11, 0.98), (0.1, 0.01, 0.07), PENNANT["pennant"], "spine", taper=(0.2, 1), rot=(0, 0, 0))
    k.box((0.125, 0.11, 0.98), (0.012, 0.012, 0.066), PENNANT["pennant_band"], "spine")


# the pennant's cloth (tests/deck_tests.gd: no black or white band or emblem on red)
PENNANT = {"pennant": "b67_feldgrau", "pennant_band": "black", "pennant_emblem": None}


kit.POSES["l72_rigid"] = {"lean": -3, "head": (-7, 0, 0), "elbow_R": (-0.215, 0.0, 0.52), "wrist_R": (-0.215, 0.01, 0.39),
                         "elbow_L": (0.2, 0.06, 0.52), "wrist_L": (0.1, 0.13, 0.46)}

FELDGRAU = {"skin": "skin", "hair": "hair_brown", "torso": "b67_feldgrau", "torso_detail": "tunic",
            "kilt": "b67_feldgrau", "skirt_bottom": 0.36, "hem": "b67_feldgrau_dark", "thigh": "b67_feldgrau",
            "shin": "black", "boots": "black", "sleeve": "b67_feldgrau", "forearm": "b67_feldgrau", "belt": "black",
            "buckle": "b67_steel", "helmet": "b67_stahl", "helmet_color": "b67_feldgrau_dark", "gun_style": "bolt",
            "webbing": "black", "pouch": "black", "body": "b67_panzer_grey", "body2": "b67_panzer_grey_dark",
            "gasmask": "b67_feldgrau_dark", "grenade_color": "b67_feldgrau_dark", "flag": "b67_feldgrau"}

FACTION = {
    "id": "german_wehrmacht", "level": 72, "age": 7, "name": "German Wehrmacht",
    "style": FELDGRAU,
    "units": {
        "regular_infantry": {
            "name": "Regular Infantry", "role": "Firearms infantry", "pose": "b67_low", "attack": "b67_fire",
            "gear": ["b67_rifle", "b67_webbing", "b67_gasmask", "b67_grenades", "b67_canteen", "l72_collar"]},
        "panzergrenadiers": {
            "name": "Panzergrenadiers", "role": "Mechanised infantry", "pose": "b67_hip", "gun_style": "mp40",
            "attack": "b67_hipfire", "torso": "b67_splinter", "kilt": "b67_splinter", "sleeve": "b67_splinter",
            "forearm": "b67_splinter", "helmet_color": "b67_splinter", "net": "b67_feldgrau_dark",
            "hair": "b67_straw", "gear": ["b67_rifle", "b67_webbing", "b67_grenades", "b67_gasmask", "l72_collar"]},
        "machine_gun_teams": {
            "name": "Machine-Gun Teams", "role": "Machine-gun team", "type": "b67_crew",
            "members": [{"at": (-0.14, 0.0), "pose": "b67_hip_low", "gun_style": "mg42", "attack": "b67_hipfire",
                         "gear": ["b67_rifle", "b67_webbing"]},
                        {"at": (0.28, 0.22), "heading": 10, "pose": "b67_loader", "attack": "b67_lanyard",
                         "box_color": "b67_feldgrau_dark", "helmet": "b67_side", "helmet_color": "b67_feldgrau",
                         "badge": "eagle", "gear": ["b67_ammo_box", "b67_gasmask", "b67_holster", "l72_collar"]}]},
        "radio_operators": {
            "name": "Radio Operators", "role": "Signal support", "pose": "b67_signal", "helmet": "b67_side",
            "helmet_color": "b67_feldgrau", "badge": "eagle", "hair_under": True, "attack": "b67_call",
            "radio": "b67_feldgrau_dark", "gear": ["b67_handset", "b67_radio_pack", "b67_headset", "l72_collar", "l72_pennant"]},
        "medium_tanks": {
            "name": "Medium Tanks", "role": "Armoured vehicle", "type": "b67_tracked", "L": 1.4, "W": 0.78,
            "H": 0.22, "n_wheels": 6, "marking": "cross", "skirts": True, "exhaust": True,
            "stowage": "b67_feldgrau_dark",
            "turret": {"size": (0.46, 0.5, 0.18), "y": 0.0, "bustle": True, "gun": 0.42, "gun_r": 0.026,
                       "marking": "number", "skirt": True},
            "crew": [{"on": "turret", "at": (0.08, 0.1), "depth": 0.68,
                      "spec": {"pose": "b67_observer", "attack": "b67_spot", "helmet": "b67_side",
                               "helmet_color": "black", "torso": "black", "sleeve": "black", "forearm": "black",
                               "badge": "eagle", "gear": ["b67_binoculars", "b67_headset", "l72_pennant"]}}]},
        "armoured_halftrack": {
            "name": "Armoured Halftrack", "role": "Armoured vehicle", "type": "b67_tracked", "halftrack": True,
            "L": 1.45, "W": 0.66, "H": 0.26, "n_wheels": 4, "open_top": True, "marking": "cross",
            "taper": (0.85, 0.85), "front_wr": 0.11,
            "extra_boxes": [((0, -0.36, 0.62), (0.22, 0.02, 0.12), (0, 0, 0), "b67_panzer_grey_dark")],
            "crew": [{"on": "hull", "at": (0.0, -0.22), "depth": 0.5,
                      "spec": {"pose": "b67_mg_stand", "attack": "b67_grip", "gun_style": "mg42",
                               "gear": ["b67_rifle"], "net": "b67_feldgrau_dark"}},
                     {"on": "hull", "at": (0.12, 0.3), "depth": 0.5,
                      "spec": {"pose": "b67_port", "attack": "b67_fire", "gear": ["b67_rifle", "l72_collar", "l72_pennant"]}}]},
        "adolf_hitler": {
            "name": "Adolf Hitler", "role": "Featured boss", "boss": True, "pose": "l72_rigid", "attack": "command",
            "helmet": "l72_cap", "helmet_color": "b67_feldgrau", "cap_band": "b72_red",
            "badge": "eagle", "badge_color": "b67_brass", "hair": "hair_black", "moustache": "hair_black",
            "moustache_style": "toothbrush", "torso": "b67_feldgrau", "kilt": "b67_feldgrau", "skirt_bottom": 0.34,
            "belt": "leather_dark", "cross_belt": "leather_dark", "medal_colors": ("black",), "medal_cross": "black",
            "thigh": "black", "shin": "black",
            "gear": ["l72_face", "l72_collar", "b67_medals", "b67_cross_belt", "b67_buttons"], "button_color": "b67_brass",
            "boss_banner": "b67_feldgrau", "boss_banner2": "black", "boss_banner_style": "swallow",
            "boss_emblem": "balkenkreuz", "boss_emblem_color": "black", "boss_trim": "b67_steel",
            "glow": "glow_red", "glow2": "glow_crimson", "boss_ring": "dais", "boss_base": "stone"},
    },
}
