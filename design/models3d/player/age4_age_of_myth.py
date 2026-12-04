"""The player's Age of Myth troops (docs/tactical_design_v2.md §6.6, "Age IV: The Age of Myth"): 15 models in the
house look (parts/player.py), the beasts and fliers from parts/myth.py. Unit ids are the roster's troop ids.
Beasts wear the house caparison (cloth, polished collar or harness, the plaque on the flanks), fliers a house saddle
cloth or a polished collar with the plaque on the breast.
"""
from parts.player import troop, crewed, dress

MAGE = {"skin": "skin", "hair": "hair_brown", "torso_detail": "tunic", "boots": "leather_dark", "tabard_plaque": True}
KNIGHT = {"skin": "skin", "hair": "hair_brown", "torso": "b32_steel", "torso_detail": "scale",
          "torso_hi": "b32_mail_dark", "kilt": "b32_mail", "sleeve": "b32_mail", "forearm": "b32_steel",
          "boots": "leather_dark", "trousers": True, "thigh": "b32_mail", "shin": "b32_steel"}


def robe(color, **kw):
    return {**MAGE, "torso": color, "kilt": color, "sleeve": color, "long_robe": color, "panel_r": 0.17,
            "panel_bottom": 0.1, **kw}


FACTION = {
    "id": "player_age4", "level": 0, "age": 4, "player": True, "name": "Your Army: The Age of Myth",
    "style": {"belt": "leather_dark"},
    "units": {
        "apprentice": troop(  # young mage in a blue robe with a short wand
            "Arcane Apprentice", "Archers", house="panel", pose="b32_heal", **robe("player_sec"),
            helmet="pb_mage_hat", helmet_color="player_sec", wand_glow="glow_cyan", gear=["pb_wand"],
            attack="cast"),
        "war_wolves": {  # lean grey wolves in spiked collars
            "name": "War Wolves", "role": "Light cavalry", "type": "pb_beast", "scale": 0.95,
            "beast": {"kind": "wolf"}, "plaque_r": 0.05,
            "tack": {"cloth": "player_pri", "cloth_trim": "player_metal", "collar": "player_sec",
                     "collar_spikes": "player_metal", "bridle": False}},
        "rune_warden": troop(  # grey-robed warden behind a glowing rune tower shield
            "Rune Warden", "Shield infantry", house="panel", pose="sword_ready", **robe("pb_robe_grey"),
            helmet="b32_hood", helmet_color="pb_robe_grey", plume_at=(0, 0.02, 1.0), shield_shape="tall",
            shield_r=0.24, shield_field="iron_dark", emblem="pb_runes", rune="glow_cyan", blade="b32_steel",
            blade_len=0.26, gear=["sword", "shield"], busy_L=True),
        "cave_bear": {  # huge cave bear in an iron-studded harness
            "name": "Cave Bear", "role": "Heavy infantry", "type": "pb_beast", "scale": 1.5,
            "beast": {"kind": "bear", "coat": "bear_brown", "mane": "bear_dark"}, "harness": "iron_dark",
            "tack": {"cloth": "player_pri", "cloth_trim": "player_metal", "collar": "iron",
                     "collar_spikes": "player_metal"}},
        "enchanter": troop(  # violet-robed mage holding a floating rune circle
            "Enchanter", "Support", house="sash", pose="b32_heal", **robe("pb_robe_violet", hair="hair_grey",
            beard="hair_grey"), helmet="pb_mage_hat", helmet_color="pb_robe_violet", rune="glow_violet",
            rune2="glow_gold", gear=["pb_rune_circle"], attack="cast"),
        "fire_mage": troop(  # red-robed mage hurling a fireball
            "Fire Mage", "Artillery", house="panel", pose="throw", **robe("pb_robe_red", hair="hair_red",
            beard="hair_red"), helmet="pb_mage_hat", helmet_color="pb_robe_red", hat_jewel="glow_orange",
            gear=["pb_fireball"], attack="throw"),
        "drake_rider": {  # armoured rider on a green wyvern
            "name": "Drake Rider", "role": "Heavy cavalry", "type": "pb_flyer", "kind": "wyvern", "scale": 1.25,
            "coat": "pb_wyvern", "coat2": "pb_wyvern_dark", "belly": "pb_wyvern_belly", "wing": "pb_wyvern_dark",
            "wing2": "pb_wyvern_belly", "horn": "bone", "eye": "glow_gold", "saddle": "player_pri",
            "rider": dress({**KNIGHT, "pose": "ride_lance", "helmet": "b15_great_helm", "helmet_color": "b32_steel",
                            "closed_helmets": ("b15_great_helm",), "plume_at": (0, 0.0, 1.07),
                            "spear_len": 1.7, "pennon": "player_pri", "shield_r": 0.14,
                            "shield_field": "player_sec", "gear": ["b32_lance", "b32_heater"]}, house="tabard")},
        "elder_dragon": {  # vast black-and-gold dragon with a horned crown
            "name": "Elder Dragon", "role": "Siege units", "type": "pb_flyer", "kind": "dragon", "scale": 1.7,
            "coat": "pb_dragon", "coat2": "pb_dragon_gold", "belly": "pb_dragon_gold", "wing": "pb_dragon_dark",
            "wing2": "pb_dragon_gold", "horn": "pb_dragon_gold", "eye": "glow_orange", "crown": True,
            "crown_color": "player_metal", "breath": True, "claw": "pb_dragon_gold", "saddle": "player_pri"},
        "scaleguard": troop(  # kobold-like dragonkin with scale shields and long spears
            "Scaleguard Spearmen", "Spearmen", house="sash", scale=0.9, pose="phalanx", skin="pb_scale",
            hair=None, torso="pb_scale", torso_detail="scale", torso_hi="pb_scale_dark", kilt="leather",
            feet="pb_scale", helmet="pb_reptile", tuft=False, eye="glow_gold", horn="bone", spear_len=1.6,
            spear_tip="iron", shield_shape="round", shield_r=0.17, shield_field="pb_scale_dark",
            gear=["spear", "shield", "pb_tail"]),
        "beastmaster": troop(  # fur-clad hunter with javelins and a hound on the leash
            "Beastmaster Hunters", "Skirmishers", house="sash", type="pb_handler", pose="throw", skin="skin",
            hair="hair_brown", beard="hair_brown", torso="fur", torso_detail="fur", kilt="fur", feet="fur",
            pelt="fur_light", helmet="b32_hood", helmet_color="fur_dark", plume_at=(0, 0.02, 1.0),
            spear_tip="iron", gear=["javelin", "pelt_cloak"],
            hound={"coat": "pb_wolf_dark", "mane": "black", "muzzle": "pb_wolf"}),
        "frost_weaver": troop(  # white-robed mage with an ice-blue staff
            "Frost Weaver", "Archers", house="panel", pose="b32_heal", **robe("pb_robe_white", hair="b32_hair_blond"),
            helmet="pb_mage_hat", helmet_color="pb_robe_white", hat_jewel="glow_cyan", gear=["pb_ice_staff"],
            attack="cast"),
        "earth_shaper": troop(  # druid with stone runes orbiting the hands
            "Earth Shaper", "Engineers", house="sash", pose="b32_heal", **robe("pb_robe_green", hair="hair_grey",
            beard="hair_grey"), helmet="b32_hood", helmet_color="pb_robe_green", plume_at=(0, 0.02, 1.0),
            rune="glow_green", stone_color="stone", gear=["pb_orbit_stones"], attack="cast"),
        "eagle_riders": {  # riders on great golden eagles
            "name": "Giant Eagle Riders", "role": "Light cavalry", "type": "pb_flyer", "kind": "eagle",
            "scale": 1.2, "coat": "pb_eagle", "coat2": "pb_eagle_dark", "belly": "pb_eagle_head",
            "wing": "pb_eagle", "wing2": "pb_eagle_dark", "eye": "black", "leg": "pb_eagle_dark",
            "shank": "pb_beak", "claw": "black", "saddle": "player_pri",
            "rider": dress({"skin": "skin", "hair": "b32_hair_blond", "torso": "player_pri", "torso_detail": "tunic",
                            "kilt": "player_pri", "sleeve": "player_sec", "boots": "leather", "trousers": True,
                            "pose": "ride_javelin", "helmet": "b15_spangen", "helmet_color": "player_metal",
                            "plume_at": (0, 0.0, 1.07), "spear_tip": "iron", "gear": ["javelin"]},
                           house="sash")},
        "spellblade": troop(  # armoured mage-knight with a glowing runed sword
            "Spellblade", "Elite infantry", scale=1.1, pose="sword_strike", **KNIGHT, cape="player_sec",
            helmet="b32_bascinet", helmet_color="b32_steel", helm_crown="player_metal", plume_at=(0, 0.0, 1.06),
            blade="glow_cyan", blade_len=0.44, gear=["sword"]),
        "war_mammoth": crewed(  # woolly mammoth with a war howdah of archers
            "War Mammoth", "Siege units", type="pb_elephant", scale=1.08, skin="skin", hair="hair_brown",
            beard="hair_brown", torso="fur", torso_detail="fur", kilt="fur",
            beast={"coat": "pb_mammoth", "mane": "pb_mammoth_dark"},
            tack={"howdah": "player_pri", "howdah_trim": "player_metal", "cloth": "player_sec",
                  "cloth_trim": "player_metal", "plume": "player_sec"},
            crew=[{"pose": "ride", "helmet": "b32_hood", "helmet_color": "fur_dark", "plume_at": (0, 0.02, 1.0),
                   "house": "sash"},
                  {"pose": "bow", "helmet": "b32_cap", "helmet_color": "player_sec", "plume_at": (0, 0.0, 1.0),
                   "bow": "wood_dark", "quiver_color": "player_sec", "gear": ["bow", "quiver"], "house": "sash"},
                  {"pose": "bow", "helmet": "b32_cap", "helmet_color": "player_sec", "plume_at": (0, 0.0, 1.0),
                   "bow": "wood_dark", "quiver_color": "player_sec", "gear": ["bow", "quiver"],
                   "house": "sash"}]),
    },
}
