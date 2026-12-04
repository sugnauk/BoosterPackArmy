"""L101 Beast Horde (the Age of Myth, stage 32; a wild forest edge): packs of grey dire wolves, tusked boars ridden by
fur-clad riders, beast handlers with whips and javelins, shaman drummers in antler skulls, great cave bears and spotted
hunting cats. Ochre and bone over brown fur."""
PALETTE_EXTRA = {"myth_bh_fur": "#8a6a48", "myth_bh_fur_dark": "#4a3824", "myth_bh_ochre": "#c4813a",
                 "myth_bh_bear": "#5a4030", "myth_bh_bear_dark": "#2e2018"}
SHADE_EXTRA = {"myth_bh_fur": "myth_bh_fur_dark", "myth_bh_fur_dark": "black", "myth_bh_ochre": "bronze_dark",
               "myth_bh_bear": "myth_bh_bear_dark", "myth_bh_bear_dark": "black"}
F, FD, O = "myth_bh_fur", "myth_bh_fur_dark", "myth_bh_ochre"

FACTION = {
    "id": "beast_horde", "level": 101, "age": 4, "name": "Beast Horde",
    "style": {"skin": "skin_tan", "hair": "hair_black", "beard": None, "torso": F, "torso_detail": "fur", "kilt": FD,
              "feet": "leather_dark", "belt": "leather_dark", "warpaint": O, "spear_tip": "bone", "flag": O},
    "units": {
        "dire_wolves": {
            "name": "Dire Wolves", "role": "War beast", "type": "myth_beast", "default_scale": 1.2,
            "beast": {"kind": "myth_wolf"}, "eyes": "glow_gold"},
        "boar_riders": {
            "name": "Boar Riders", "role": "Heavy cavalry", "type": "myth_cavalry", "pose": "ride_spear",
            "helmet": "boar_tusk", "helmet_color": FD, "pelt": F, "gear": ["spear", "shield"], "shield_field": FD,
            "shield_rim": "bone", "horse": {"kind": "myth_boar"}},
        "beast_handlers": {
            "name": "Beast Handlers", "role": "Skirmisher", "pose": "throw", "attack": "throw", "helmet": "hood",
            "helmet_color": FD, "pelt": F, "gear": ["javelin", "necklace"], "necklace": "claw"},
        "shaman_drummers": {
            "name": "Shaman Drummers", "role": "Signal support", "pose": "drum", "attack": "drum", "helmet": "hood",
            "helmet_color": "bone", "hair": "hair_grey", "beard": "hair_grey", "pelt": FD, "drum_body": F,
            "gear": ["drum", "necklace"], "necklace": "bone"},
        "cave_bears": {
            "name": "Cave Bears", "role": "War beast", "type": "beast", "scale": 1.4,
            "beast": {"kind": "bear", "coat": "myth_bh_bear", "mane": "myth_bh_bear_dark"},
            "tack": {"collar": "leather_dark", "collar_spikes": "bone"}},
        "hunting_cats": {
            "name": "Hunting Cats", "role": "War beast", "type": "myth_beast", "default_scale": 1.1,
            "beast": {"kind": "myth_cat"}, "eyes": "glow_green"},
    },
}
