"""L103 The Fae Court (the Age of Myth, stage 34; a moonlit glade): pale-skinned fae in leaf green and moon silver.
Thorn knights in leaf mail, briar pikemen, glimmer archers with white bows, pipers, stag riders and floating
will-o'-wisps. Boss: the Thorn Queen, crowned in antler and briar, with a thorned staff."""
PALETTE_EXTRA = {"myth_fc_green": "#4f8f55", "myth_fc_green_dark": "#234428", "myth_fc_silver": "#c9d3d8",
                 "myth_fc_skin": "#cfe0c9", "myth_fc_moss": "#6b7d3a"}
SHADE_EXTRA = {"myth_fc_green": "myth_fc_green_dark", "myth_fc_green_dark": "black", "myth_fc_silver": "iron",
               "myth_fc_skin": "skin", "myth_fc_moss": "myth_fc_green_dark"}
G, GD, SV = "myth_fc_green", "myth_fc_green_dark", "myth_fc_silver"

FACTION = {
    "id": "the_fae_court", "level": 103, "age": 4, "name": "The Fae Court",
    "style": {"skin": "myth_fc_skin", "hair": "white", "beard": None, "torso": G, "torso_detail": "scale", "kilt": GD,
              "hem": SV, "feet": GD, "boots": GD, "belt": "myth_fc_moss", "helmet_color": SV, "blade": SV,
              "spear_tip": SV, "shield_field": G, "shield_rim": SV, "flag": G, "long_hair": True},
    "units": {
        "thorn_knights": {
            "name": "Thorn Knights", "role": "Elite infantry", "pose": "sword_strike", "scale": 1.08,
            "helmet": "b32_close_helm", "cape": GD, "pauldrons": SV, "gear": ["sword", "b15_kite"]},
        "briar_pikes": {
            "name": "Briar Pikes", "role": "Spear infantry", "pose": "phalanx", "helmet": "conical",
            "spear_len": 1.6, "gear": ["spear"]},
        "glimmer_archers": {
            "name": "Glimmer Archers", "role": "Ranged infantry", "pose": "bow", "attack": "shoot", "helmet": "hood",
            "helmet_color": GD, "bow": SV, "fletch": "glow_cyan", "gear": ["bow", "quiver"]},
        "pipers": {
            "name": "Pipers", "role": "Signal support", "pose": "aulos", "attack": "aulos", "helmet": "wreath",
            "helmet_color": "myth_fc_moss", "gear": ["aulos"]},
        "stag_riders": {
            "name": "Stag Riders", "role": "Light cavalry", "type": "myth_cavalry", "pose": "ride_spear",
            "helmet": "wreath", "helmet_color": "myth_fc_moss", "gear": ["spear"],
            "horse": {"kind": "myth_stag"}, "antlers": SV, "saddle": GD},
        "will_o_wisps": {
            "name": "Will-o'-Wisps", "role": "Skirmisher", "type": "myth_spirit", "spirit": "wisp",
            "glow": "glow_cyan", "hover_z": 0.7},
        "the_thorn_queen": {
            "name": "The Thorn Queen", "role": "Featured boss", "boss": True, "pose": "cast", "attack": "cast",
            "helmet": "crown", "helmet_color": "myth_fc_moss", "jewel": "glow_green", "hair": GD, "long_hair": True,
            "long_robe": G, "torso": G, "cape": GD, "staff_top": "antler", "staff_color": "wood_dark",
            "gear": ["staff", "necklace"], "necklace": SV, "glow": "glow_green", "glow2": "glow_teal",
            "boss_banner": G, "boss_banner2": SV, "boss_ring": "runes", "boss_base": GD},
    },
}
