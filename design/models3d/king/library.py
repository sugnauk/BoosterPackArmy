"""The general's part library: every category and its options.

Entry: (id, name, eras, builder, info). eras: tags from kit_king.ERAS or "any" (the randomiser keeps a general
roughly in one era). builder: a fn(k, J, u), ("helmet", kit helmet name, u options), ("gear", [gear names],
u options) or None (nothing drawn). info: extra keys copied into the game's index (hair: show | tail | hide for
headgear, face / beard hidden, two-handed weapons, the old pixel part the option maps to, ...).
"""
import kit
import kit_king as kk

A, M, G, MO, F = "ancient", "medieval", "gunpowder", "modern", "future"
ANY = ["any"]

# ---------------------------------------------------------------------------------------------- builds (runtime)
# Builds reshape the assembled figure at runtime (scripts/action/king3d.gd): `scale` is applied after skinning
# (x, y, z: width, height, depth), `bones` widen / thicken body parts about their bone in the bind pose.
BUILDS = [
    ("average", "Average", {"scale": [1, 1, 1]}),
    ("slim", "Slim", {"scale": [0.92, 1.02, 0.94], "bones": {"spine": [0.9, 1, 0.92], "upperarm": [0.88, 1, 0.88],
                                                            "thigh": [0.9, 1, 0.9]}}),
    ("broad", "Broad", {"scale": [1.08, 1.0, 1.04], "bones": {"spine": [1.12, 1, 1.06], "upperarm": [1.15, 1, 1.15],
                                                             "forearm": [1.1, 1, 1.1]}, "arm_out": 0.012}),
    ("heavy", "Heavy", {"scale": [1.1, 0.98, 1.1], "bones": {"spine": [1.22, 1, 1.25], "hips": [1.15, 1, 1.2],
                                                            "upperarm": [1.15, 1, 1.15], "thigh": [1.15, 1, 1.15]},
                        "arm_out": 0.018}),
    ("stout", "Stout", {"scale": [1.08, 0.88, 1.06], "bones": {"spine": [1.12, 1, 1.1], "upperarm": [1.12, 1, 1.12]},
                        "arm_out": 0.01}),
    ("tall", "Tall", {"scale": [1.0, 1.1, 1.0]}),
    ("lanky", "Lanky", {"scale": [0.94, 1.12, 0.94], "bones": {"spine": [0.92, 1, 0.92], "upperarm": [0.9, 1, 0.9]}}),
    ("towering", "Towering", {"scale": [1.08, 1.12, 1.06], "bones": {"spine": [1.12, 1, 1.08],
                                                                   "upperarm": [1.12, 1, 1.12]}, "arm_out": 0.012}),
    ("lithe", "Lithe", {"scale": [0.95, 1.0, 0.95], "bones": {"spine": [0.88, 1, 0.9], "hips": [1.06, 1, 1.0],
                                                             "upperarm": [0.86, 1, 0.86]}, "arm_out": -0.006}),
]


def body_spec(**kw):
    return kw


# ---------------------------------------------------------------------------------------------- outfits
def _o(u, gear=()):
    def fn(k, J, uu):
        v = kit.clean_style({**uu, **u})
        kk.body(k, J, v)
        for g in gear:
            kit.GEAR[g](k, J, v)
    return fn


SKIN_LEGS = {}
OUTFITS = [
    ("tunic", "Tunic", [A, M], _o({"torso": "king_pri", "sleeve": "king_pri", "kilt": "king_pri", "hem": "king_sec",
                                   "leg_wraps": "linen_dark"}), {}),
    ("robe", "Robe", ANY, _o({"torso": "king_pri", "sleeve": "king_pri", "kilt": "king_pri", "long_robe": "king_pri",
                              "hem": "king_metal", "collar": "king_metal"}), {"px": "robe"}),
    ("royal_robe", "Royal Robe", [A, M, G], _o({"torso": "king_sec", "sleeve": "king_sec", "kilt": "king_sec",
                                                "long_robe": "king_sec", "hem": "king_ermine", "collar": "king_metal",
                                                "robe_pattern": "king_metal", "cuff": "king_ermine"},
                                               ["robe_pattern", "flared_sleeves"]), {"px": "robe"}),
    ("chiton", "Chiton", [A], _o({"torso": "white", "sleeve": None, "kilt": "white", "hem": "king_pri",
                                  "strap": "king_pri", "feet": "leather"}), {"px": "robe"}),
    ("leather", "Leather Jerkin", [A, M], _o({"torso": "leather", "torso_detail": "scale", "torso_hi": "leather_dark",
                                              "sleeve": "king_pri", "kilt": "leather", "hem": "leather_dark",
                                              "trousers": True, "thigh": "king_pri_dark", "shin": "king_pri_dark",
                                              "belt": "leather_dark"}), {"px": "leather"}),
    ("barbarian", "Barbarian Furs", [A, M], _o({"torso": "king_skin", "torso_detail": "fur", "pelt": "fur",
                                                 "sleeve": None, "kilt": "fur", "hem": "fur_dark",
                                                 "armbands": "king_metal"}), {"px": "leather"}),
    ("muscle", "Muscle Cuirass", [A], _o({"torso": "king_metal", "torso_detail": "muscle",
                                          "torso_hi": "king_metal_light", "torso_trim": "king_metal_dark",
                                          "sleeve": "king_pri", "kilt": "king_pri", "pteruges": "king_pri",
                                          "hem": "king_sec", "greaves": "king_metal"}), {"px": "plate"}),
    ("linothorax", "Linothorax", [A], _o({"torso": "white", "sleeve": "white", "kilt": "white", "hem": "king_pri",
                                          "pteruges": "white", "greaves": "king_metal"}, ["linothorax"]), {"px": "leather"}),
    ("scale", "Scale Armour", [A, M], _o({"torso": "king_metal", "torso_detail": "scale", "torso_hi": "king_metal_dark",
                                          "sleeve": "king_pri", "kilt": "king_pri", "hem": "king_metal",
                                          "torso_trim": "king_metal_dark"}), {"px": "mail"}),
    ("mail", "Mail Hauberk", [M], _o({"torso": "b32_mail", "sleeve": "b32_mail", "forearm": "b32_mail", "kilt": "b32_mail",
                                      "hem": "b32_mail_dark", "mail": "b32_mail", "thigh": "king_pri_dark",
                                      "shin": "king_pri_dark", "trousers": True}, ["b32_mail"]), {"px": "mail"}),
    ("surcoat", "Heraldic Surcoat", [M], _o({"torso": "b32_mail", "sleeve": "b32_mail", "forearm": "b32_mail",
                                              "kilt": "king_field", "hem": "king_metal", "surcoat": "king_field",
                                              "surcoat_emblem": "-", "thigh": "b32_mail", "shin": "b32_mail",
                                              "belt": "leather_dark"}, ["b32_surcoat"]),
     {"px": "mail", "anchors": "surcoat"}),
    ("lamellar", "Lamellar", [A, M], _o({"torso": "king_pri", "sleeve": "king_pri", "kilt": "king_pri", "hem": "king_sec",
                                         "lam": "king_metal", "lam2": "king_metal_dark", "lam_skirt": True,
                                         "lam_shoulders": True, "lam_studs": "king_metal_light", "trousers": True,
                                         "thigh": "king_pri_dark", "shin": "king_pri_dark"}, ["b15_lamellar"]), {"px": "mail"}),
    ("plate", "Plate Harness", [M, G], _o({"torso": "king_metal", "sleeve": "king_metal", "forearm": "king_metal",
                                           "kilt": "king_pri", "hem": "king_metal", "plate": "king_metal",
                                           "plate_legs": True, "thigh": "king_metal", "shin": "king_metal",
                                           "torso_detail": "none"}, ["b32_plate"]), {"px": "plate"}),
    ("gambeson", "Gambeson", [M], _o({"torso": "king_pri", "sleeve": "king_pri", "kilt": "king_pri", "hem": "king_pri_dark",
                                      "trousers": True, "thigh": "linen_dark", "shin": "linen_dark"}, ["b32_gambeson"]),
     {"px": "leather"}),
    ("deel", "Steppe Deel", [M], _o({"torso": "king_pri", "sleeve": "king_pri", "kilt": "king_pri", "hem": "king_sec",
                                     "deel_trim": "king_sec", "sash": "king_metal", "trousers": True,
                                     "thigh": "king_pri_dark", "shin": "king_pri_dark"}, ["b32_deel"]), {"px": "robe"}),
    ("samurai", "Samurai O-yoroi", [G], _o({"torso": "b49_lacquer", "sleeve": "king_pri", "kilt": "king_pri",
                                            "hem": "king_sec", "trousers": True, "thigh": "king_pri", "shin": "king_pri",
                                            "lacquer": "king_sec"}, ["b49_samurai", "b49_do"]), {"px": "plate"}),
    ("coat", "Officer's Coat", [G], _o({"torso": "king_pri", "sleeve": "king_pri", "coat": "king_pri",
                                        "facing": "king_sec", "turnback": "white", "lapels": True,
                                        "buttons": "king_metal", "epaulettes": "king_metal", "trousers": True,
                                        "kilt": "white", "thigh": "white", "shin": "black", "feet": "black",
                                        "foot_skin": "black"}, ["b49_coat"]), {"px": "leather"}),
    ("greatcoat", "Greatcoat", [G, MO], _o({"torso": "king_pri_dark", "sleeve": "king_pri_dark", "coat": "king_pri_dark",
                                            "facing": "king_sec", "coat_front": True, "coat_len": 0.3,
                                            "buttons": "king_metal", "trousers": True, "kilt": "king_pri_dark",
                                            "thigh": "king_pri_dark", "shin": "black", "feet": "black",
                                            "foot_skin": "black"}, ["b49_coat"]), {"px": "leather"}),
    ("pirate", "Buccaneer's Coat", [G], _o({"torso": "white", "sleeve": "king_sec", "coat": "king_sec",
                                            "facing": "king_metal", "turnback": "king_sec_dark", "buttons": "king_metal",
                                            "trousers": True, "kilt": "king_pri", "thigh": "king_pri", "shin": "king_pri",
                                            "sash": "king_pri"}, ["b49_coat"]), {"px": "leather"}),
    ("hussar", "Hussar Pelisse", [G], _o({"torso": "king_pri", "sleeve": "king_pri", "trousers": True, "kilt": "king_sec",
                                          "thigh": "king_sec", "shin": "black", "feet": "black", "foot_skin": "black",
                                          "pelisse": "king_sec", "pelisse_fur": "black", "lace": "king_metal"},
                                         ["b49_pelisse"]), {"px": "leather"}),
    ("highland", "Highland Kilt", [G], _o({"torso": "white", "sleeve": "white", "kilt": "king_pri", "hem": "king_sec",
                                           "sett": "king_pri", "sett2": "king_sec"}, ["b49_tartan"]), {"px": "leather"}),
    ("field", "Field Uniform", [MO], _o({"torso": "king_pri_dark", "sleeve": "king_pri_dark", "trousers": True,
                                         "kilt": "king_pri_dark", "thigh": "king_pri_dark", "shin": "leather_dark",
                                         "feet": "leather_dark", "foot_skin": "leather_dark", "torso_detail": "tunic",
                                         "boards": "king_metal"}, ["b67_cross_belt", "b67_shoulder_boards"]),
     {"px": "leather"}),
    ("power", "Power Armour", [F], _o({"torso": "king_metal", "sleeve": "king_metal", "forearm": "king_metal",
                                       "trousers": True, "kilt": "king_steel_dark", "thigh": "king_steel_dark",
                                       "shin": "king_metal", "feet": "king_steel_dark", "foot_skin": "king_steel_dark",
                                       "armour": "king_metal", "armour_trim": "king_pri", "glow": "glow_cyan",
                                       "torso_detail": "none"}, ["b85_armour"]), {"px": "plate"}),
    ("cyber", "Cyber Fatigues", [F], _o({"torso": "king_pri_dark", "sleeve": "king_pri_dark", "trousers": True,
                                         "kilt": "king_steel_dark", "thigh": "king_steel_dark", "shin": "black",
                                         "feet": "black", "foot_skin": "black", "cyber_metal": "king_steel",
                                         "glow": "glow_red"}, ["b85_cyber"]), {"px": "leather"}),
]

# ---------------------------------------------------------------------------------------------- capes
CAPES = [("none", "None", ANY, None, {})] + [
    (c, n, e, kk.cape(c), {"px": px}) for c, n, e, px in (
        ("short", "Short Cape", [A, M, G], "short"), ("long", "Long Cloak", ANY, "royal"),
        ("royal", "Royal Ermine", [M, G], "royal"), ("fur", "Fur-collared Cloak", [A, M], "fur"),
        ("tattered", "Tattered Cloak", [A, M, G], "short"), ("mantle", "Mantle", [M, G, MO], "short"),
        ("pelt", "Wolf Pelt", [A, M], "fur"), ("hooded", "Hooded Cloak", [M, G], "royal"))]

# ---------------------------------------------------------------------------------------------- faces / hair / beards
FACES = [(f, n, ANY, kk.face(f), {"px": px}) for f, n, px in (
    ("plain", "Plain", "plain"), ("stern", "Stern", "stern"), ("kind", "Kindly", "plain"), ("fierce", "Fierce", "stern"),
    ("scarred", "Scarred", "scarred"), ("eyepatch", "Eyepatch", "scarred"), ("warpaint", "War Paint", "painted"),
    ("tattoo", "Tattooed", "painted"), ("old", "Weathered", "stern"), ("squint", "Squinting", "stern"),
    ("young", "Youthful", "plain"), ("masked", "Masked", "painted"), ("cyborg", "Cyber Eye", "scarred"),
    ("bigbrow", "Heavy Brow", "stern"))]

HAIRS = [("bald", "Bald", ANY, None, {"px": "bald"})] + [
    (h, n, ANY, kk.hair(h), {"px": px, "tail": h in kk.HAIR_TAILS}) for h, n, px in (
        ("buzz", "Buzzed", "bald"), ("short", "Short", "short"), ("side_part", "Side Part", "short"),
        ("curly", "Curly", "short"), ("afro", "Afro", "wild"), ("long", "Long", "long"),
        ("shoulder", "Shoulder-length", "long"), ("ponytail", "Ponytail", "ponytail"), ("topknot", "Topknot", "topknot"),
        ("chonmage", "Samurai Knot", "topknot"), ("mohawk", "Mohawk", "mohawk"), ("braids", "Braids", "braids"),
        ("viking", "Viking Braid", "braids"), ("dreadlocks", "Dreadlocks", "wild"), ("mullet", "Mullet", "long"),
        ("wild", "Wild", "wild"), ("bun", "Bun", "topknot"), ("slicked", "Slicked Back", "short"),
        ("pompadour", "Pompadour", "short"), ("tonsure", "Tonsure", "bald"), ("long_braid", "Long Braid", "ponytail"),
        ("sidelocks", "Sidelocks", "braids"), ("widow", "Receding", "short"))]

BEARDS = [("none", "None", ANY, None, {"px": "none"})] + [
    (b, n, ANY, kk.beard(b), {"px": px}) for b, n, px in (
        ("stubble", "Stubble", "stubble"), ("short", "Short", "short"), ("full", "Full", "short"), ("long", "Long", "long"),
        ("wizard", "Wizard", "long"), ("forked", "Forked", "long"), ("braided", "Braided", "braided"),
        ("twin_braids", "Twin Braids", "braided"), ("goatee", "Goatee", "short"), ("chinstrap", "Chinstrap", "stubble"),
        ("muttonchops", "Mutton Chops", "stubble"), ("square", "Royal Square", "long"), ("spade", "Spade", "long"),
        ("soulpatch", "Soul Patch", "stubble"), ("bushy", "Bushy", "long"), ("ducktail", "Ducktail", "short"))]

MOUSTACHES = [("none", "None", ANY, None, {})] + [
    (m, n, ANY, kk.moustache(m), {"px": "moustache"}) for m, n in (
        ("plain", "Plain"), ("handlebar", "Handlebar"), ("walrus", "Walrus"), ("imperial", "Imperial"),
        ("fu_manchu", "Fu Manchu"), ("pencil", "Pencil"), ("horseshoe", "Horseshoe"), ("chevron", "Chevron"),
        ("english", "English"))]

# ---------------------------------------------------------------------------------------------- headgear
# hair: show (crowns sit on the hair) | tail (hats: the cap hides, long locks still hang) | hide;
# face: False when a closed helmet covers it; beard: False when the helmet swallows it too.
def _h(name, **u):
    return ("helmet", name, u)


CR = {"hair": "show"}
TL = {"hair": "tail"}
HD = {"hair": "hide"}
CL = {"hair": "hide", "face": False, "beard": False}
HEADS = [
    ("none", "None", ANY, None, {"hair": "show", "px": "none"}),
    ("crown", "Royal Crown", [A, M, G], _h("crown", jewel="king_sec", jewel2="white", crown_inner="king_sec_dark"),
     {**CR, "px": "crown", "crown": True}),
    ("tall_crown", "High Crown", [A, M], _h("tall_crown", jewel="king_sec", jewel2="white"), {**CR, "px": "crown", "crown": True}),
    ("imperial_crown", "Imperial Crown", [M, G], _h("b32_imperial_crown"), {**CR, "px": "crown", "crown": True}),
    ("spiked_crown", "Iron Crown", [A, M], kk.spiked_crown, {**CR, "px": "crown", "crown": True}),
    ("sun_crown", "Sun Crown", [A, F], _h("b85_sun_crown"), {**CR, "px": "crown", "crown": True}),
    ("circlet", "Circlet", ANY, kk.circlet, {**CR, "px": "circlet", "crown": True}),
    ("diadem", "Diadem", [A, M], kk.diadem, {**CR, "px": "circlet", "crown": True}),
    ("laurel", "Laurel Wreath", [A], kk.laurel, {**CR, "px": "laurel", "crown": True}),
    ("horned", "Horned Helm", [A, M], kk.horned_helm, {**TL, "px": "horned"}),
    ("winged", "Winged Helm", [A, M], kk.winged_helm, {**TL, "px": "horned"}),
    ("plumed", "Plumed Helm", [A], _h("dome", plume="king_pri"), {**TL, "px": "plume"}),
    ("corinthian", "Corinthian", [A], _h("corinthian", crest="king_pri", crest2="king_pri_dark"),
     {**TL, "face": False, "px": "plume"}),
    ("attic", "Attic Helm", [A], _h("attic", crest="king_sec", crest2="king_sec_dark"), {**TL, "px": "plume"}),
    ("phrygian", "Phrygian Helm", [A], _h("phrygian", crest="king_pri"), {**TL, "px": "plume"}),
    ("conical", "Conical Helm", [A, M], _h("conical"), {**TL, "px": "horned"}),
    ("montefortino", "Montefortino", [A], _h("b15_montefortino", plume="king_sec"), {**TL, "px": "plume"}),
    ("nasal", "Nasal Helm", [M], _h("b32_nasal", coif="b32_mail"), {**TL, "px": "horned"}),
    ("spangen", "Spectacle Helm", [M], _h("b32_spangen", spectacles=True), {**TL, "px": "horned"}),
    ("great_helm", "Crowned Great Helm", [M], _h("b32_great_helm", helm_crown="king_metal", helm_cross="king_metal"),
     {**CL, "px": "horned"}),
    ("bascinet", "Bascinet", [M], _h("b32_bascinet", coif="b32_mail"), {**TL, "px": "horned"}),
    ("visored", "Visored Bascinet", [M], _h("b32_bascinet_visor", coif="b32_mail"), {**CL, "px": "horned"}),
    ("close_helm", "Close Helm", [M, G], _h("b32_close_helm", plume="king_pri"), {**CL, "px": "plume"}),
    ("morion", "Morion", [G], _h("b32_morion", plume="king_pri"), {**TL, "px": "plume"}),
    ("kettle", "Kettle Hat", [M], _h("b32_kettle"), {**TL, "px": "horned"}),
    ("mongol", "Steppe Helm", [M], _h("b32_mongol", plume="king_sec"), {**TL, "px": "plume"}),
    ("fur_hat", "Fur Hat", [M, G], _h("b32_fur_hat", helmet_color="king_pri", fur="fur"), {**TL, "px": "hood"}),
    ("turban", "Turban", [M, G], _h("b32_turban", helmet_color="white", turban_jewel="king_sec"), {**TL, "px": "hood"}),
    ("hood", "Hood", [A, M], kk.royal_hood, {**HD, "px": "hood"}),
    ("bear_hood", "Bear Hood", [A, M], _h("b32_bear_hood"), {**HD, "px": "hood"}),
    ("tudor", "Tudor Bonnet", [G], _h("b32_tudor_bonnet", helmet_color="black", hood_feather="king_feather"), TL),
    ("kabuto", "Kabuto", [G], _h("b49_kabuto", helmet_color="b49_lacquer", helmet_trim="king_metal"), {**TL, "px": "horned"}),
    ("tricorne", "Tricorne", [G], _h("b49_tricorn", helmet_color="black", helmet_trim="king_metal"), TL),
    ("bicorne", "Bicorne", [G], _h("b49_bicorne", helmet_color="black", helmet_trim="king_metal", plume="king_sec"), TL),
    ("bearskin", "Bearskin", [G], _h("b49_bearskin"), TL),
    ("shako", "Shako", [G], _h("b49_shako", helmet_color="black", plume="king_sec"), TL),
    ("cuirassier", "Cuirassier Helm", [G], _h("b49_cuirassier", plume="king_sec"), {**TL, "px": "plume"}),
    ("papakha", "Papakha", [G], _h("b49_papakha"), TL),
    ("jaguar", "Jaguar Helm", [M, G], _h("b49_jaguar"), {**HD, "px": "hood"}),
    ("eagle", "Eagle Helm", [M, G], _h("b49_eagle"), {**HD, "px": "hood"}),
    ("bandana", "Bandana", [G], _h("b49_bandana", helmet_color="king_sec"), TL),
    ("slouch", "Slouch Hat", [G, MO], _h("b49_slouch", helmet_color="black", plume="king_feather"), TL),
    ("tophat", "Top Hat", [G, MO], _h("b67_tophat"), TL),
    ("pickel", "Pickelhaube", [MO], _h("b67_pickel"), TL),
    ("peaked", "Peaked Cap", [MO], kk.visor_cap, TL),
    ("beret", "Beret", [MO, F], _h("b67_beret", helmet_color="king_pri"), TL),
    ("ushanka", "Ushanka", [MO], _h("b67_ushanka"), TL),
    ("war_bonnet", "War Bonnet", [G], kk.war_bonnet, {"hair": "tail"}),
    ("wizard", "Wizard Hat", ANY, kk.wizard_hat, TL),
    ("jester", "Jester's Cap", [M], kk.jester, TL),
    ("sci_helm", "Star Helm", [F], kk.sci_helm, CL),
    ("knight_x", "Star Knight", [F], _h("b85_knight"), CL),
    ("visor", "Visor", [F], _h("b85_visor"), TL),
]

# ---------------------------------------------------------------------------------------------- weapons
# (id, name, eras, gear list, u options, info): info attack (else the kit picks from the gear), two (two-handed:
# no shield), px (old pixel weapon)
SD = (0.05, -0.55, 0.83)  # the way a held blade points in the bind stance (forward and up)


def _w(gear, **u):
    return ("gear", gear, u)


WEAPONS = [
    ("none", "Bare Fists", ANY, _w([]), {"attack": "punch", "px": "sword"}),
    ("sword", "Arming Sword", [A, M], _w(["sword"], blade_shape="straight", blade_len=0.38, sword_dir=SD), {"px": "sword"}),
    ("leaf_sword", "Leaf Blade", [A], _w(["sword"], blade_len=0.34, sword_dir=SD, blade="bronze_light"), {"px": "sword"}),
    ("khopesh", "Khopesh", [A], _w(["sword"], blade_shape="sickle", sword_dir=SD, blade="bronze_light"), {"px": "sword"}),
    ("greatsword", "Greatsword", [M], _w(["king_greatsword"], sword_dir=(0.05, -0.4, 0.92)),
     {"attack": "chop", "two": True, "px": "sword"}),
    ("broadsword", "Broadsword", [M, G], _w(["b49_sword"], blade_style="broadsword", sword_dir=SD), {"px": "sword"}),
    ("sabre", "Sabre", [G, MO], _w(["b49_sword"], blade_style="sabre", sword_dir=SD), {"px": "sword"}),
    ("scimitar", "Scimitar", [M, G], _w(["b49_sword"], blade_style="kilij", sword_dir=SD), {"px": "sword"}),
    ("katana", "Katana", [G], _w(["b49_sword"], blade_style="katana", sword_dir=SD), {"px": "sword"}),
    ("rapier", "Rapier", [G], _w(["b49_sword"], blade_style="rapier", sword_dir=SD), {"attack": "thrust_low", "px": "sword"}),
    ("cutlass", "Cutlass", [G], _w(["b49_sword"], blade_style="cutlass", sword_dir=SD), {"px": "sword"}),
    ("axe", "War Axe", [A, M], _w(["axe"], sword_dir=SD, blade="king_steel"), {"px": "axe"}),
    ("greataxe", "Great Axe", [M], _w(["axe"], sword_dir=(0.05, -0.4, 0.92), axe_len=0.66, axe_size=1.45,
                                      blade="king_steel", axe_back="spike"), {"attack": "chop", "two": True, "px": "axe"}),
    ("mace", "Flanged Mace", [M], _w(["mace"], club_dir=SD, mace_head="king_metal", mace_style="flanged"), {"px": "mace"}),
    ("morningstar", "Morning Star", [M], _w(["mace"], club_dir=SD, mace_head="king_steel_dark", mace_style="spiked",
                                            spikes="king_steel"), {"px": "mace"}),
    ("warhammer", "Warhammer", [M], _w(["king_hammer"], sword_dir=(0.05, -0.4, 0.92)),
     {"attack": "chop", "two": True, "px": "mace"}),
    ("club", "War Club", [A], _w(["club"], club_dir=SD, club_spikes="bone"), {"px": "mace"}),
    ("spear", "Spear", [A, M], _w(["spear"], spear_len=1.3), {"px": "spear"}),
    ("trident", "Trident", [A, G], _w(["b49_polearm"], pole_style="trident", spear_tip="king_metal"), {"px": "spear"}),
    ("halberd", "Halberd", [M, G], _w(["b49_polearm"], pole_style="halberd"), {"px": "spear"}),
    ("naginata", "Naginata", [G], _w(["b49_polearm"], pole_style="naginata"), {"px": "spear"}),
    ("glaive", "Energy Glaive", [F], _w(["b85_glaive"], blade_glow="glow_cyan", shaft_trim="king_metal"),
     {"attack": "thrust", "px": "spear"}),
    ("sceptre", "Sceptre", ANY, _w(["king_sceptre"], sword_dir=(0.05, -0.45, 0.9)), {"attack": "command", "px": "mace"}),
    ("staff", "Orb Staff", ANY, _w(["staff"], staff_top="orb", orb="glow_cyan", staff_color="wood_dark"),
     {"attack": "cast", "px": "staff"}),
    ("banner", "War Banner", ANY, _w(["king_flag"]), {"attack": "wave", "px": "staff", "anchors": "flag"}),
    ("bow", "War Bow", [A, M], _w(["king_bow"]), {"attack": "king_shoot", "two": True, "px": "bow"}),
    ("pistol", "Flintlock Pistol", [G], _w(["b49_pistol"], ge_dir=(0.0, -0.75, 0.66)), {"attack": "b49_pistol", "px": "sword"}),
    ("musket", "Musket", [G], _w(["b49_musket"], gun_style="flintlock", bayonet=True, ge_dir=(0.18, -0.5, 0.85)),
     {"attack": "b49_fire", "two": True, "px": "spear"}),
    ("revolver", "Revolver", [MO], _w(["b67_pistol"], pistol_style="revolver", ge_dir=(0.0, -0.75, 0.66)),
     {"attack": "b67_pistol", "px": "sword"}),
    ("rifle", "Rifle", [MO], _w(["b85_rifle"], gun="mosin"), {"attack": "b85_fire", "two": True, "px": "spear"}),
    ("laser", "Laser Rifle", [F], _w(["b85_rifle"], gun="laser"), {"attack": "b85_fire", "two": True, "px": "spear"}),
    ("blaster", "Blaster", [F], _w(["b85_pistol"]), {"attack": "b85_pistol", "px": "sword"}),
    ("plasma_sword", "Plasma Sword", [F], _w(["b85_plasma_sword"], blade_glow="glow_cyan", sword_dir=SD), {"px": "sword"}),
]

# ---------------------------------------------------------------------------------------------- shields
SHIELD_IDS = [("round", "Round", [A, M]), ("kite", "Kite", [M]), ("heater", "Heater", [M, G]),
              ("tower", "Tower", [A, M]), ("buckler", "Buckler", [M, G]), ("oval", "Oval", [A]),
              ("targe", "Targe", [M, G]), ("pavise", "Pavise", [M])]
SHIELDS = [("none", "None", ANY, None, {"px": "none"})] + [
    (s, n, e, kk.shield(s), {"px": {"kite": "kite", "heater": "kite", "tower": "tower", "pavise": "tower"}.get(s, "round"),
                             "heraldry": True}) for s, n, e in SHIELD_IDS] + [
    ("energy", "Energy Shield", [F], ("gear", ["b85_energy_shield"], {"shield_field": "glow_cyan",
                                                                       "shield_rim": "king_metal"}), {"px": "round"})]
DIVISIONS = ["pale", "fess", "quarterly", "chevron", "saltire", "bend"]

# ---------------------------------------------------------------------------------------------- items
SHOULDERS = [("none", "None", ANY, None, {})] + [
    (p, n, e, kk.pauldrons(p), {}) for p, n, e in (
        ("plate", "Plate Pauldrons", [M, G]), ("layered", "Layered Lames", [M, G]), ("spiked", "Spiked", [A, M, F]),
        ("fur", "Fur Mantle", [A, M]), ("epaulettes", "Epaulettes", [G, MO]), ("skull", "Skull Pauldrons", [M, F]),
        ("lion", "Lion Pauldrons", [A, M]))]
NECKS = [("none", "None", ANY, None, {}),
         ("amulet", "Amulet", ANY, kk.amulet, {}), ("chain", "Chain of Office", [M, G, MO], kk.chain_of_office, {}),
         ("torc", "Torc", [A, M], ("gear", ["b15_torc"], {"torc": "king_metal"}), {}),
         ("claws", "Claw Necklace", [A], ("gear", ["necklace"], {"necklace": "claw"}), {}),
         ("gorget", "Gorget", [G], ("gear", ["b49_gorget"], {"gorget": "king_metal"}), {}),
         ("ruff", "Ruff", [G], ("gear", ["b49_ruff"], {}), {}),
         ("scarf", "Scarf", [MO], ("gear", ["b67_scarf"], {"scarf": "king_sec"}), {}),
         ("medals", "Medals", [G, MO], ("gear", ["b67_medals"], {}), {}),
         ("star", "Hero Star", [MO], ("gear", ["b67_hero_star"], {"hero_star": "king_metal"}), {})]
BELTS = [("none", "None", ANY, None, {}),
         ("pouches", "Pouches", ANY, kk.pouches, {}), ("dagger", "Dagger", [A, M, G], kk.dagger, {}),
         ("scabbard", "Scabbard", [M, G], kk.scabbard, {}), ("potions", "Potions", [M, G], kk.potions, {}),
         ("sash", "Sash", [G, MO], kk.sash, {}),
         ("horn", "Powder Horn", [G], ("gear", ["b49_powder_horn"], {}), {}),
         ("holster", "Holster", [MO, F], ("gear", ["b67_holster"], {}), {}),
         ("satchel", "Satchel", [A, M], ("gear", ["b15_satchel"], {"satchel": "leather"}), {})]
HANDS = [("none", "None", ANY, None, {})] + [
    (g, n, e, kk.gloves(g), {}) for g, n, e in (
        ("gloves", "Leather Gloves", ANY), ("gauntlets", "Gauntlets", [M, G, F]), ("white", "White Gloves", [G, MO]),
        ("bracers", "Bracers", [A, M]), ("claws", "Claws", [M, F]))]
FEET = [("none", "Outfit's Own", ANY, None, {})] + [
    (b, n, e, kk.boots(b), {}) for b, n, e in (
        ("tall", "Tall Boots", [M, G]), ("riding", "Riding Boots", [G, MO]), ("sabatons", "Sabatons", [M, F]),
        ("fur", "Fur Boots", [A, M]), ("sandals", "Sandals", [A]), ("greaves", "Greaves", [A, M]))]
BACKS = [("none", "None", ANY, None, {}),
         ("flag", "Back Banner", [M, G], ("gear", ["b32_back_banner"], {"back_banner": "flag", "back_flag": "king_field",
                                                                       "back_emblem": None}), {}),
         ("raven", "Raven Standard", [M], ("gear", ["b32_back_banner"], {"back_banner": "raven", "back_flag": "king_sec"}),
          {}),
         ("sashimono", "Sashimono", [G], ("gear", ["b49_sashimono"], {"sashimono": "king_field"}), {}),
         ("quiver", "Quiver", [A, M], ("gear", ["quiver"], {"quiver_color": "leather", "fletch": "king_feather"}), {}),
         ("angel", "Angel Wings", ANY, kk.wings("angel"), {}),
         ("bat", "Bat Wings", ANY, kk.wings("bat"), {}),
         ("hussar", "Hussar Wings", [G], kk.wings("hussar"), {}),
         ("pack", "Field Pack", [MO], ("gear", ["b67_pack"], {}), {}),
         ("jetpack", "Jetpack", [F], kk.jetpack, {}),
         ("greatsword", "Sword on Back", [M], kk.back_sword, {})]
PETS = [("none", "None", ANY, None, {})] + [
    (p, n, ANY, kk.pet(p), {}) for p, n in (("hawk", "Hawk"), ("raven", "Raven"), ("owl", "Owl"), ("parrot", "Parrot"),
                                           ("dove", "Dove"), ("cat", "Cat"), ("dragonling", "Dragonling"))]
TRINKETS = [("none", "None", ANY, None, {}),
            ("pipe", "Pipe", [G, MO], kk.face_item("b67_pipe"), {}), ("cigar", "Cigar", [MO], kk.face_item("b67_cigar"), {}),
            ("monocle", "Monocle", [G, MO], kk.face_item("monocle"), {}),
            ("spectacles", "Spectacles", [G, MO], kk.face_item("b67_glasses"), {}),
            ("goggles", "Goggles", [MO, F], kk.face_item("goggles"), {}),
            ("earring", "Earring", ANY, kk.face_item("earring"), {}),
            ("nose_ring", "Nose Ring", [A, M], kk.face_item("nose_ring"), {}),
            ("headband", "Headband", [A, G], kk.face_item("headband"), {})]

# category id -> (title, options); the order is the game's
CATEGORIES = [
    ("armour", "Outfit", OUTFITS), ("cape", "Cape", CAPES), ("face", "Face", FACES), ("hair", "Hair", HAIRS),
    ("beard", "Beard", BEARDS), ("moustache", "Moustache", MOUSTACHES), ("head", "Headgear", HEADS),
    ("weapon", "Weapon", WEAPONS), ("shield", "Shield", SHIELDS), ("shoulders", "Shoulders", SHOULDERS),
    ("neck", "Neck", NECKS), ("belt", "Belt", BELTS), ("hands", "Hands", HANDS), ("feet", "Feet", FEET),
    ("back", "Back", BACKS), ("pet", "Companion", PETS), ("trinket", "Trinket", TRINKETS),
]

# old pixel-doll saves: the ids that changed
LEGACY = {"build": {"normal": "average"}, "face": {"painted": "warpaint"}, "head": {"plume": "plumed"},
          "beard": {"moustache": "none"}}
