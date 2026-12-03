"""The player's Age II troops (Classical Empires, docs/tactical_design_v2.md §6.6): 15 models in the house look
(parts/player.py), built from kit and parts/ pieces per the roster's "look". Unit ids are the roster's troop ids.
"""
from parts.player import troop, crewed
from parts import band_15_31

GREEK = {"skin": "skin", "hair": "hair_black", "beard": "hair_black", "torso": "bronze", "torso_hi": "bronze_light",
         "torso_detail": "muscle", "kilt": "player_pri", "hem": "player_metal", "feet": "leather"}
ROMAN = {"skin": "skin", "hair": "hair_brown", "kilt": "player_pri", "hem": "player_metal", "boots": None,
         "feet": "leather", "torso_detail": "scale", "torso": "iron", "torso_hi": "iron_dark",
         "torso_trim": "player_metal"}
CHINA = {"skin": "skin", "hair": "hair_black", "kilt": "player_pri", "hem": "player_sec", "sleeve": "player_pri",
         "torso": "b15_lacquer", "torso_detail": "tunic", "boots": "leather_dark"}

FACTION = {
    "id": "player_age2", "level": 0, "age": 2, "player": True, "name": "Your Army: Classical Empires",
    "style": {"belt": "leather_dark"},
    "units": {
        "hoplite": troop(  # bronze cuirass, round hoplon, long doru
            "Hoplite", "Spearmen", house="sash", pose="phalanx", **GREEK, helmet="pilos", helmet_color="bronze",
            plume_at=(0, 0.0, 1.07), greaves="bronze", shield_r=0.2, shield_field="player_sec", spear_len=1.6,
            gear=["spear", "shield"]),
        "legionary": troop(  # lorica segmentata, curved red scutum, gladius
            "Legionary", "Shield infantry", house="panel", pose="sword_ready", **ROMAN, helmet="dome",
            helmet_color="iron", plume_at=(0, 0.0, 1.0), pauldrons="iron", shield_field="crimson",
            shield_r=0.17, blade="iron", blade_len=0.24, gear=["sword", "b15_scutum"], busy_L=True),
        "peltast": troop(  # Thracian cap, crescent shield, bundle of javelins
            "Peltast", "Skirmishers", pose="throw", skin="skin", hair="hair_red", torso="player_pri",
            torso_detail="tunic", kilt="player_pri", hem="player_sec", feet="leather", boots="leather",
            helmet="phrygian", helmet_color="player_sec", plume_at=(0, -0.04, 1.07), pelte_color="leather_light",
            pelte_rim="player_metal", spare_javelins=True, gear=["javelin", "pelte"]),
        "qin_crossbow": troop(  # kneeling crossbowman in lamellar with a topknot
            "Qin Crossbowman", "Archers", house="sash", pose="b32_xbow", kneel="R", **CHINA,
            helmet="b15_qin_cap", helmet_color="player_sec", plume_at=(0, 0.03, 1.02), lam="b15_lacquer",
            lam2="player_metal", lam_studs="player_metal", gear=["b15_crossbow", "b15_lamellar"]),
        "numidian_rider": troop(  # bareback rider, small round shield, javelins
            "Numidian Javelin Rider", "Light cavalry", house="sash", type="cavalry", pose="ride_javelin",
            skin="skin_deep", hair="hair_black", torso="player_pri", torso_detail="tunic", kilt="player_pri",
            hem="player_sec", feet="skin_deep", helmet="band", band="player_sec", plume_at=(0, 0.05, 0.94),
            shield_r=0.11, shield_field="player_sec", gear=["javelin", "shield"],
            horse={"coat": "horse_black", "mane": "horse_black", "socks": "horse_white"},
            tack={"saddle": None, "collar": "player_pri", "plume": "player_sec"}),
        "companion": troop(  # Boeotian helmet, xyston lance, leopard saddlecloth
            "Companion Cavalry", "Heavy cavalry", type="cavalry", pose="ride_lance", **GREEK,
            helmet="boeotian", helmet_color="bronze", plume_at=(0, 0.02, 1.02), cape="player_sec",
            spear_len=1.9, spear_grip=0.35, gear=["spear"], horse={"coat": "horse_grey", "mane": "horse_black"},
            tack={"saddle": "camel_tan", "saddle_trim": "player_metal", "cloth": "player_pri",
                  "cloth_trim": "player_metal", "plume": "player_sec"}),
        "scorpion": crewed(  # torsion bolt-thrower on a tripod with a two-man crew
            "Scorpion Ballista", "Artillery", type="pb_scorpion", panel="player_sec", metal="player_metal", **ROMAN,
            crew=[{"pose": "b32_heal", "helmet": "dome", "helmet_color": "iron", "plume_at": (0, 0.0, 1.0),
                   "torso": "player_pri", "torso_detail": "tunic", "attack": "punch"},
                  {"pose": "command", "helmet": None, "hair": "hair_black", "tuft": False, "torso": "player_pri",
                   "torso_detail": "tunic", "attack": "command"}]),
        "war_elephant": crewed(  # armoured elephant with a howdah of two javelin men
            "War Elephant", "Siege units", type="elephant", skin="skin_deep", hair="hair_black",
            torso="player_pri", torso_detail="tunic", kilt="player_pri",
            tack={"howdah": "player_pri", "howdah_trim": "player_metal", "barding": "iron",
                  "cloth": "player_sec", "cloth_trim": "player_metal", "plume": "player_sec",
                  "tusk_blades": "iron"},
            crew=[{"pose": "ride", "helmet": "b15_turban", "helmet_color": "player_pri", "tuft": False,
                   "house": "sash"},
                  {"pose": "throw", "helmet": "conical", "helmet_color": "bronze", "plume_at": (0, 0.0, 1.12),
                   "gear": ["javelin"]},
                  {"pose": "throw", "helmet": "conical", "helmet_color": "bronze", "plume_at": (0, 0.0, 1.12),
                   "gear": ["javelin"]}]),
        "gallic_warband": troop(  # long-haired warriors, oval shields, long iron swords
            "Gallic Warband", "Light infantry", house="sash", tuft=False, pose="sword_strike", skin="skin",
            hair="hair_red", long_hair=True, torso="skin", torso_hi="skin", torso_detail="muscle",
            kilt="player_pri", trousers=True, plaid="player_sec", feet="leather", shield_shape="oval",
            shield_r=0.15, shield_field="player_sec", blade="iron", blade_len=0.42,
            gear=["sword", "shield", "b15_plaid", "b15_torc"], torc="player_metal"),
        "cretan_archers": troop(  # Greek mercenary archers with small bronze bucklers
            "Cretan Archers", "Archers", pose="bow", skin="skin", hair="hair_brown", torso="player_pri",
            torso_detail="tunic", kilt="player_pri", hem="player_sec", feet="leather", helmet="petasos",
            helmet_color="leather_light", plume_at=(0, 0.0, 1.0), bow="wood_dark", quiver_color="player_sec",
            fletch="white", gear=["bow", "quiver", "b32_pavise"], pavise="bronze"),
        "han_halberdier": troop(  # lacquered armour, ji halberd with a crescent blade
            "Han Ji Halberdier", "Spearmen", house="tabard", pose="b32_pole", **CHINA, helmet="b15_wei_helm",
            helmet_color="b15_lacquer", plume_at=(0, 0.0, 1.07), lam="b15_lacquer", lam2="player_sec",
            gear=["zhou_ji", "b15_lamellar"], attack="b32_pole_thrust"),
        "roman_medicus": troop(  # tunic and leather satchel with bronze instruments
            "Roman Medicus", "Support", pose="b32_heal", tuft=False, skin="skin", hair="hair_grey",
            beard="hair_grey", torso="white", torso_detail="tunic", kilt="white", hem="player_sec",
            feet="leather", helmet="b32_cap", helmet_color="player_sec", hood_feather="player_pri",
            satchel="leather", gear=["b15_satchel", "staff"], staff_top="orb", orb="player_metal",
            attack="cast"),
        "sacred_band": troop(  # Carthaginian nobles in white linen and gilded bronze
            "Sacred Band of Carthage", "Elite infantry", house="sash", scale=1.08, pose="sword_strike",
            skin="skin_tan", hair="hair_black", beard="hair_black", torso="white", torso_detail="muscle",
            torso_hi="linen", linothorax="white", lino_trim="player_metal", kilt="white", hem="player_metal",
            greaves="player_metal", helmet="phrygian", helmet_color="player_metal", side_plumes="player_sec",
            plume_at=(0, -0.04, 1.07), shield_r=0.2, shield_field="player_sec", blade_len=0.34,
            gear=["sword", "shield", "linothorax"]),
        "cataphract": troop(  # rider and horse covered in scale, long kontos lance
            "Parthian Cataphract", "Heavy cavalry", house="sash", type="cavalry", build=band_15_31.armoured_horse, pose="ride_lance",
            skin="skin", hair="hair_black", beard="hair_black", torso="iron", torso_hi="player_metal",
            torso_detail="scale", kilt="player_pri", sleeve="iron", thigh="iron", shin="iron",
            helmet="b15_spangen", helmet_color="iron", aventail="iron_dark", plume_at=(0, 0.0, 1.1),
            spear_len=2.1, spear_grip=0.3, gear=["b15_lance"], pennon="player_pri",
            horse={"coat": "horse_bay", "mane": "horse_black"}, horse_armour="player_metal",
            horse_armour2="iron", tack={"saddle": "player_pri", "saddle_trim": "player_metal"}),
        "praetorian": troop(  # scorpion-badged scuta, crested helmets, purple cloaks
            "Praetorian Guard", "Royal guard", house="panel", scale=1.1, pose="spear_ready", **{
                **ROMAN, "torso": "player_metal", "torso_hi": "player_metal_dark", "torso_detail": "muscle"},
            helmet="attic", helmet_color="player_metal", crest="player_sec", crest2="player_pri", crest_size=0.15,
            tuft=False, cape="purple", pauldrons="player_metal", shield_field="purple", shield_r=0.18,
            jav_dir=(0, -0.12, 1), gear=["b15_pilum", "b15_scutum"], attack="throw", busy_L=True),
    },
}
