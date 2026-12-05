"""The player's Age I troops (Ancient Legends, docs/tactical_design_v2.md §6.6): 15 models in the house look.

Built from kit and parts/ pieces per the roster's "look" (helmet, weapon, shield, armour, mount), each in the house
look of parts/player.py (house colours, the plaque, a plume or pennant, polished trim). Unit ids are the roster's
troop ids; the order is the roster's.
"""
from parts.player import troop, crewed

SKIN = {"skin": "skin_tan", "skin_shade": "skin_dark"}
EGYPT = {**SKIN, "hair": "hair_black", "torso": "skin_tan", "torso_hi": "skin_tan", "torso_detail": "muscle",
         "kilt": "linen", "hem": "player_pri", "belt": "player_pri", "feet": "linen", "collar": "player_sec"}

FACTION = {
    "id": "player_age1", "level": 0, "age": 1, "player": True, "name": "Your Army: Ancient Legends",
    "style": {"belt": "leather_dark"},
    "units": {
        "club_band": troop(  # hide-clad clubmen, stone-headed clubs, bone necklaces
            "Club Band", "Light infantry", house="panel", pose="club_raise", hair="hair_brown", beard="hair_brown",
            hair_style="wild", torso="skin", torso_hi="skin", torso_detail="fur", pelt="fur_light", kilt="fur",
            hem="fur_dark", feet="fur", helmet="band", band="player_pri", plume_at=(0.0, 0.05, 0.94),
            club_color="wood", club_len=0.34, club_r=0.058, club_spikes="stone", necklace="bone",
            armbands="player_pri", gear=["club", "necklace"], attack="swing"),
        "spear_band": troop(  # bronze-tipped spears, wicker shields, linen kilts
            "Bronze Spear Band", "Spearmen", house="sash", pose="spear_ready", hair="hair_black", torso="skin",
            torso_hi="skin", torso_detail="muscle", kilt="linen", hem="player_pri", helmet="cap",
            helmet_color="leather_light", plume_at=(0, 0.01, 0.99), spear_tip="bronze_light", spear_len=1.3,
            shield_shape="wicker", shield_r=0.17, shield_field="linen_dark", gear=["spear", "shield"]),
        "slingers": troop(  # barefoot slingers with stone pouches and leather slings
            "Slingers", "Skirmishers", house="panel", pose="sling", hair="hair_brown", long_hair=True,
            torso="skin", torso_hi="skin", torso_detail="muscle", kilt="leather_light", hem="leather",
            feet="skin", foot_skin="skin", helmet="band", band="player_pri", plume_at=(0.0, 0.05, 0.94),
            plume_len=0.09, satchel="leather", gear=["sling", "b15_satchel"], panel_bottom=0.3),
        "shield_bearers": troop(  # tall ox-hide tower shields, crested bronze helmets
            "Bronze Shield-Bearers", "Shield infantry", pose="sword_ready", hair="hair_black", torso="bronze",
            torso_hi="bronze_light", torso_detail="muscle", kilt="linen", helmet="attic", helmet_color="bronze",
            crest="player_sec", crest2="player_pri", crest_size=0.12, tuft=False, shield_shape="tall",
            shield_r=0.24, shield_field="leather_light", hide_spots="leather_dark", greaves="bronze",
            gear=["sword", "shield"], busy_L=True),
        "composite_bowmen": troop(  # Egyptian archers, recurved bows, striped headcloths
            "Composite Bowmen", "Archers", house="sash", pose="bow", **EGYPT, helmet="hood",
            helmet_color="linen", hood_stripes="player_sec", plume_at=(0, 0.0, 0.99), bow="wood_dark",
            quiver_color="player_sec", fletch="white", bracers="leather", gear=["bow", "quiver"]),
        "temple_drummers": troop(  # shaven priests beating goatskin drums
            "Temple Drummers", "Support", house="panel", tuft=False, pose="drum", **{**EGYPT, "hair": None, "torso_detail": "tunic", "torso": "linen",
                                                               "collar": "player_metal"},
            long_robe="linen", panel_r=0.17, panel_bottom=0.12,
            pelt="leather_light", drum_body="player_sec", strap="player_pri",
            gear=["drum", "pelt_cloak"]),
        "war_chariot": crewed(  # two-horse chariot, driver and archer, bronze fittings
            "War Chariot", "Heavy cavalry", type="chariot", chariot_color="player_sec", chariot_trim="bronze",
            chariot_emblem="player_pri", spokes=6, horse={"coat": "horse_bay", "mane": "horse_black"},
            horse_cloth="player_pri", horse_cloth_trim="player_metal", plume="player_sec", skin="skin_tan",
            hair="hair_black", beard="hair_black", kilt="linen", torso="player_pri",
            crew=[{"pose": "drive", "helmet": "conical", "helmet_color": "bronze", "plume_at": (0, 0.0, 1.12),
                   "at": (-0.12, 0.18), "house": "sash", "torso": "linen"},
                  {"pose": "bow", "helmet": "conical", "helmet_color": "bronze", "plume_at": (0, 0.0, 1.12),
                   "at": (0.13, 0.22), "torso": "bronze", "torso_hi": "bronze_dark", "torso_detail": "scale",
                   "house": "sash", "bow": "wood_dark", "quiver_color": "player_sec", "gear": ["bow", "quiver"]}]),
        "spartiate": troop(  # red cloaks, Corinthian helmets, lambda shields
            "Spartiate Hoplites", "Elite infantry", house="sash", scale=1.08, pose="phalanx", hair="hair_black",
            beard="hair_black", long_hair=True, torso="bronze", torso_hi="bronze_light", torso_trim="player_metal",
            torso_detail="muscle", kilt="crimson", helmet="corinthian", helmet_color="bronze",
            crest="player_sec", crest2="player_pri", crest_transverse=True, crest_size=0.15, tuft=False,
            cape="crimson", greaves="bronze", shield_r=0.2, shield_field="player_sec", emblem="lambda",
            emblem_color="player_pri", spear_len=1.4, gear=["spear", "shield"]),
        "khopesh_warriors": troop(  # Egyptian infantry, sickle-swords, linen kilts, wicker shields
            "Khopesh Warriors", "Light infantry", pose="sword_ready", **EGYPT, helmet="hood",
            helmet_color="player_sec", hood_band="player_metal", plume_at=(0, 0.0, 0.99), blade_shape="sickle",
            blade="bronze_light", blade_len=0.3, shield_shape="wicker", shield_r=0.16,
            shield_field="leather_light", armbands="player_metal", gear=["sword", "shield"]),
        "assyrian_archers": crewed(  # bearded archer with a tall reed shield held by a spearman
            "Assyrian Pavise Archers", "Archers", type="pb_pair", house="sash", skin="skin_tan", hair="hair_black",
            beard="hair_black", beard_style="square", long_hair=True, kilt="linen", torso="linen",
            torso_detail="tunic", feet="leather",
            crew=[{"at": (0.13, 0.06), "pose": "bow", "helmet": "conical", "helmet_color": "iron",
                   "plume_at": (0, 0.0, 1.12), "torso": "iron", "torso_hi": "iron_dark", "torso_detail": "scale",
                   "bow": "wood_dark", "quiver_color": "player_sec", "gear": ["bow", "quiver"]},
                  {"at": (-0.17, -0.18), "face": 8, "pose": "spear_ready", "helmet": "cap",
                   "helmet_color": "player_sec", "tuft": False, "shield_shape": "wicker", "shield_r": 0.27,
                   "shield_field": "linen_dark", "shield_normal": (0.15, -1, 0.05), "spear_tip": "iron",
                   "gear": ["spear", "shield"], "attack": "thrust"}]),
        "siege_ram": {"name": "Battering Ram", "role": "Siege units", "type": "pb_ram", "panel": "player_pri",
                      "trim": "player_metal", "hide": "leather_light", "ram_head": "bronze"},
        "chariot_archers": crewed(  # light two-horse Egyptian chariot, a driver and an archer
            "Chariot Archers", "Light cavalry", type="chariot", house="sash", chariot_color="player_pri",
            chariot_trim="player_metal", chariot_emblem="player_sec", spokes=4, plume="player_sec",
            horse={"coat": "horse_grey", "mane": "horse_grey_dark"}, **EGYPT,
            crew=[{"pose": "drive", "helmet": "band", "band": "player_sec", "plume_at": (0, 0.05, 0.94)},
                  {"pose": "bow", "helmet": "band", "band": "player_sec", "plume_at": (0, 0.05, 0.94),
                   "quiver_color": "player_sec", "gear": ["bow", "quiver"]}]),
        "immortals": troop(  # scale coats, wicker shields, spears and bows, embroidered robes
            "Persian Immortals", "Royal guard", house="panel", scale=1.1, pose="spear_ready", hair="hair_black",
            beard="hair_black", beard_style="square", long_hair=True, torso="player_metal",
            torso_hi="player_metal_dark", torso_detail="scale", long_robe="player_sec", panel_r=0.17,
            panel_bottom=0.1, sleeve="player_sec", forearm="player_sec", helmet="hood", helmet_color="player_pri",
            hood_band="player_metal", plume_at=(0, 0.0, 0.99), shield_shape="wicker", shield_r=0.15,
            shield_field="leather_light", spear_tip="player_metal", spear_len=1.35, quiver_color="player_sec",
            gear=["spear", "shield", "quiver"]),
        "myrmidons": troop(  # bronze-masked warriors, ant-crest helmets, long spears
            "Myrmidons", "Elite infantry", scale=1.1, pose="heroic", hair="hair_black", torso="bronze",
            torso_hi="bronze_light", torso_detail="muscle", kilt="player_sec", greaves="bronze",
            helmet="b15_masked", helmet_color="bronze", plume="player_sec", plume_at=(0, 0.0, 1.04),
            plume_len=0.16, shield_shape="figure8", shield_r=0.15, shield_field="player_sec",
            ant_color="player_metal", spear_len=1.7, gear=["spear", "shield", "achaean_ant_emblem"]),
        "golden_chariots": crewed(  # gilded chariots, plumed horses, the royal blue crown
            "Pharaoh's Golden Chariots", "Heavy cavalry", type="chariot", scale=1.06, chariot_color="player_metal",
            chariot_trim="player_sec", chariot_emblem="player_sec", spokes=8, plume="player_sec",
            horse={"coat": "horse_white", "mane": "horse_grey_dark"}, horse_cloth="player_sec",
            horse_cloth_trim="player_metal", **EGYPT,
            crew=[{"pose": "drive", "helmet": "hood", "helmet_color": "linen", "hood_stripes": "player_pri",
                   "plume_at": (0, 0.0, 0.99), "house": "sash"},
                  {"pose": "bow", "helmet": "tall_crown", "helmet_color": "player_sec", "jewel": "player_metal",
                   "tuft": False, "torso": "player_metal", "torso_hi": "player_pri", "torso_detail": "scale",
                   "collar": "player_metal", "bracers": "player_metal", "quiver_color": "player_sec",
                   "gear": ["bow", "quiver"]}]),
    },
}
