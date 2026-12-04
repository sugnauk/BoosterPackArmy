"""The player's Age VI troops (Exploration and Gunpowder, design/roster/player_roster.py, docs/tactical_design_v2.md
§6.6): 15 models in the house look (parts/player.py), built from kit and parts/ pieces per the roster's "look"; the
guns and the fire-arrow cart from parts/player_gunpowder.py. Unit ids are the roster's troop ids. Flags, sashimono
and shields carry the house plaque, never a clan's or a nation's mark.
"""
from parts.player import troop, crewed

SOLDIER = {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
           "torso": "player_sec", "torso_detail": "tunic", "sleeve": "player_pri", "forearm": "player_sec",
           "trousers": True, "kilt": "player_sec", "thigh": "player_pri", "shin": "player_sec", "boots": None,
           "feet": "leather_dark", "helmet_color": "b49_steel", "helmet_trim": "player_metal", "cuirass": "b49_steel",
           "cuirass_trim": "player_metal", "blade": "b49_steel", "spear_tip": "b49_steel", "furniture": "player_metal"}
JAPAN = {"skin": "skin", "hair": "hair_black", "hair_style": "topknot", "beard": None, "torso": "player_sec",
         "kilt": "player_sec", "torso_detail": "tunic", "belt": "b49_lacquer", "buckle": None, "feet": "linen",
         "foot_skin": "linen", "spear_tip": "b49_steel", "blade": "b49_steel", "sleeve": "player_sec",
         "forearm": "player_sec", "skirt_bottom": 0.26, "shin": "player_sec", "leg_wraps": "linen"}
MESO = {"skin": "skin_tan", "hair": "hair_black", "beard": None, "feet": "leather_light", "buckle": None}

FACTION = {
    "id": "player_age6", "level": 0, "age": 6, "player": True, "name": "Your Army: Exploration and Gunpowder",
    "style": {"belt": "leather_dark"},
    "units": {
        "tercio_pike": troop(  # morion, breastplate, five-metre pike
            "Tercio Pikeman", "Spearmen", house="sash", pose="b49_pike_up", **SOLDIER, helmet="b49_morion",
            plume_at=(0, 0.0, 1.1), pole_style="pike", spear_len=2.35, spear_grip=0.2, tassets=True,
            pole_tassel="player_pri", gear=["b49_polearm", "b49_cuirass"], attack="pike"),
        "arquebusier": troop(  # matchlock, bandolier of powder flasks, slouch hat
            "Arquebusier", "Archers", house="sash", pose="b49_port", **{**SOLDIER, "helmet_color": "player_sec"},
            helmet="b49_slouch", brim_up=False, plume_at=(0.07, 0.0, 1.0), gun_style="arquebus",
            stock="wood", barrel="iron", match="linen", gear=["b49_musket", "b49_bandolier"]),
        "privateer": troop(  # sailor with a cutlass and pistols, bandana
            "Privateer Boarder", "Light infantry", house="sash", pose="sword_strike", skin="skin_tan",
            hair="hair_black", beard="hair_black", torso="white", torso_detail="tunic", sleeve="white",
            forearm="skin_tan", trousers=True, kilt="player_sec", thigh="player_sec", shin="player_sec",
            feet="skin_tan", foot_skin="skin_tan", helmet="b49_bandana", helmet_color="player_pri",
            plume_at=(0, 0.04, 0.96), blade_style="cutlass", blade="b49_steel", hilt="player_metal",
            sash_color="player_pri", gear=["b49_sword", "b49_pistol_brace"]),
        "bombard": crewed(  # bronze cannon on a wooden carriage, gunner with a linstock
            "Bombard Battery", "Artillery", type="pb_cannon", cannon_style="field", carriage="player_sec",
            barrel_color="bronze", carriage_trim="player_metal", gun_scale=1.0, **SOLDIER,
            crew=[{"pose": "b49_gunner", "helmet": "b49_morion", "plume_at": (0, 0, 1.1), "gear": ["b49_linstock"],
                   "at": (-0.36, 0.3), "house": "sash"},
                  {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_slouch", "helmet_color": "player_sec",
                   "plume_at": (0.07, 0, 1.0), "gear": ["b49_rammer"], "at": (0.36, 0.3), "house": "sash"}]),
        "ships_surgeon": troop(  # surgeon in a bloodied apron with a saw
            "Ship's Surgeon", "Support", house=("armband", "badge"), pose="b32_heal", skin="skin",
            hair="hair_grey", beard="hair_grey", torso="player_sec", torso_detail="tunic", sleeve="white",
            forearm="white", trousers=True, kilt="player_sec", thigh="player_sec", shin="white", feet="black",
            helmet="b49_flatcap", helmet_color="black", plume_at=(0.05, 0.0, 0.99), badge_at=(0.05, -0.1, 0.61),
            gear=["pb_apron", "pb_saw"], attack="punch"),
        "samurai": troop(  # o-yoroi armour, horned kabuto, katana drawn
            "Samurai", "Elite infantry", house="plaque", scale=1.12, pose="sword_strike", **{
                **JAPAN, "torso": "b49_lacquer", "torso_hi": "player_pri", "sleeve": "player_pri", "torso_detail": "scale"},
            helmet="b49_kabuto", helmet_color="b49_lacquer", helmet_trim="player_metal",
            maedate="kuwagata", lacing="player_pri", menpo="b49_lacquer", armor_color="player_sec",
            bracers="b49_lacquer", greaves="b49_lacquer", plume_at=(0, 0.06, 1.06), blade_style="katana",
            scabbard_style="katana", scabbard="player_sec", cape="player_pri", clasp="player_metal", sashimono="player_pri", sashimono_mon="house",
            mon_color="player_sec", gear=["b49_sword", "b49_samurai", "b49_scabbard", "b49_sashimono"],
            attack="chop"),
        "janissary": troop(  # white felt cap, musket and yatagan
            "Janissary", "Royal guard", house="sash", scale=1.05, pose="b49_port", kneel="R", skin="skin_tan",
            hair="hair_black", torso="player_sec", kilt="player_sec", torso_detail="tunic", sleeve="player_sec",
            forearm="player_sec", hem="player_pri", skirt_bottom=0.18, thigh="player_pri", boots="player_pri",
            moustache="hair_black", helmet="b49_bork", helmet_color="b49_feather_white", helmet_trim="player_metal",
            plume_at=(0, 0.08, 1.1), gun_style="matchlock", gun_len=0.66, stock="wood_dark", barrel="iron",
            scabbard="player_pri", hilt="player_metal", sash_color="player_pri",
            gear=["b49_musket", "b49_scabbard", "b49_moustache"]),
        "conquistador": troop(  # morion, breastplate, horse, lance
            "Conquistador Lancer", "Heavy cavalry", type="cavalry", pose="ride_spear", **SOLDIER, cape="player_pri",
            helmet="b49_morion", plume_at=(0, 0.0, 1.1), spear_len=1.9, pennon="player_pri", pennon2="player_sec",
            gear=["b32_lance", "b49_cuirass"], horse={"coat": "horse_black", "mane": "horse_black",
                                                      "socks": "horse_white"},
            tack={"saddle": None, "cloth": "player_pri", "cloth_trim": "player_sec", "plume": "player_sec"}),
        "ashigaru_yari": troop(  # conical jingasa, long spear levelled, the house sashimono
            "Ashigaru Yari", "Spearmen", house="sash", pose="b32_pole_level", **JAPAN, helmet="b49_jingasa",
            helmet_color="player_sec", plume_at=(0, 0.0, 1.04), tuft=False, do_color="player_sec",
            do_mon="house", mon_color="player_pri", sashimono="player_pri", sashimono_mon="house",
            pole_style="yari", spear_len=2.2, spear_grip=0.3, pole_tassel="player_pri",
            gear=["b49_polearm", "b49_do", "b49_sashimono"], attack="pike"),
        "inca_slingers": troop(  # Andean slingers in patterned tunics
            "Inca Slingers", "Skirmishers", house="plaque", pose="sling", **MESO, torso="pb_tunic_inca",
            torso_detail=None, sleeve=None, kilt="pb_tunic_inca", hem="player_sec", skirt_bottom=0.3,
            belt="player_pri", helmet="b32_inca_helm", helmet_color="player_pri",
            helm_feathers=["player_sec", "b32_feather_red"], tuft=False, tocapu="player_sec",
            tocapu2="b32_white", tocapu3="player_pri", strap="player_sec", shield_field="player_sec",
            gear=["sling", "b32_unku"]),
        "fire_arrow_cart": crewed(  # Ming cart with a hive of rocket arrows
            "Fire Arrow Cart", "Artillery", type="pb_rocket_cart", panel="player_pri", skin="skin",
            hair="hair_black", torso="player_sec", torso_detail="tunic", kilt="player_sec", sleeve="player_pri",
            trousers=True, thigh="player_sec", shin="linen", feet="black",
            crew=[{"pose": "drive", "helmet": "b49_korean_helm", "helmet_color": "player_metal",
                   "plume_at": (0, 0, 1.1), "attack": "command", "house": "sash"},
                  {"pose": "b49_gunner", "helmet": "b49_jingasa", "helmet_color": "player_sec",
                   "plume_at": (0, 0, 1.04), "gear": ["b49_linstock"], "house": "sash"}]),
        "reiter": troop(  # black-armoured horsemen with wheellock pistols
            "Reiter Pistoleers", "Light cavalry", house="sash", type="cavalry", pose="ride", **{
                **SOLDIER, "torso": "pb_black_armour", "sleeve": "pb_black_armour", "forearm": "pb_black_armour",
                "thigh": "pb_black_armour", "shin": "pb_black_armour", "cuirass": "pb_black_armour",
                "boots": "black", "helmet_color": "pb_black_armour"},
            helmet="b32_close_helm",
            closed_helmets=("b32_close_helm",), plume_at=(0, 0.0, 1.07), gear=["b49_pistol", "b49_cuirass"],
            attack="b49_pistol", horse={"coat": "horse_black", "mane": "horse_black"},
            tack={"saddle": "player_pri", "saddle_trim": "player_metal", "collar": "player_sec"}),
        "jaguar_warriors": troop(  # Aztec warriors in jaguar pelts with macuahuitl
            "Jaguar Warriors", "Elite infantry", house="tabard", scale=1.1, pose="sword_ready", busy_L=True, **MESO,
            torso="b49_jaguar", kilt="b49_jaguar", torso_detail="scale", torso_hi="b49_spot", sleeve="b49_jaguar",
            forearm="b49_jaguar", thigh="b49_jaguar", shin="b49_jaguar", hem="b49_spot", belt="player_pri",
            helmet="b49_jaguar", helmet_color="b49_jaguar", plume="player_sec", plume_at=(0, 0.02, 1.08),
            club_color="wood_dark", blade="b49_obsidian", shield_r=0.15, shield_field="player_sec",
            shield_rim="player_metal", fringe="player_pri", fringe2="b49_feather_white",
            gear=["b49_macuahuitl", "b49_chimalli"], attack="swing"),
        "great_bombard": crewed(  # enormous bronze cannon on a timber bed
            "Great Bombard", "Siege units", type="pb_cannon", cannon_style="bombard", carriage="wood_dark",
            barrel_color="bronze", barrel_trim="player_metal", gun_scale=1.45, **SOLDIER,
            crew=[{"pose": "b49_gunner", "helmet": "b49_cabasset", "plume_at": (0, 0, 1.08),
                   "gear": ["b49_linstock"], "at": (-0.5, 0.45), "house": "sash"},
                  {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_cabasset", "plume_at": (0, 0, 1.08),
                   "gear": ["b49_rammer"], "at": (0.5, 0.4), "house": "sash"}]),
        "winged_hussars": troop(  # Polish lancers with feathered wings and leopard pelts
            "Winged Hussars", "Heavy cavalry", house="sash", type="cavalry", pose="ride_lance", **{
                **SOLDIER, "torso": "b49_steel", "sleeve": "player_sec"},
            helmet="b32_mongol", plume_at=(0, 0.0, 1.12), pelt="b49_jaguar",
            spear_len=2.1, pennon="player_pri", pennon2="player_sec", wing_feathers="white",
            wing_feathers2="player_pri", two_wings=False, gear=["b32_lance", "pelt_cloak", "pb_hussar_wings"],
            horse={"coat": "horse_grey", "mane": "horse_white"},
            tack={"saddle": "player_pri", "saddle_trim": "player_metal", "plume": "player_sec"}),
    },
}
