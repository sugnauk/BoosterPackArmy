"""The player's Age VII troops (Revolution and Empire, design/roster/player_roster.py, docs/tactical_design_v2.md §6.6): 15 models in the
house look (parts/player.py), built from kit and parts/ pieces per the roster's "look"; the guns from
parts/player_gunpowder.py. Unit ids are the roster's troop ids. The uniforms wear the house colour as facings, cuffs,
collars, sashes and armbands, with the house plaque as the shako plate, the bearskin plate or a chest badge; no
nation's cockade, eagle or star.
"""
from parts.player import troop, crewed

# the house coat: blue with gold facings (player_sec / player_pri, recoloured in game)
COAT = {"skin": "skin", "hair": "hair_brown", "beard": None, "torso": "player_sec", "coat": "player_sec",
        "sleeve": "player_sec", "forearm": "player_sec", "facing": "player_pri", "cuff": "player_pri",
        "collar": "player_pri", "turnback": "white", "lace": "white", "buttons": "player_metal", "trousers": True,
        "kilt": "white", "thigh": "white", "shin": "white", "feet": "black", "foot_skin": "black",
        "torso_detail": "tunic", "belt": "b49_belt", "buckle": "player_metal", "coat_len": 0.17,
        "belt_plate": "player_metal"}
RED = {**COAT, "torso": "b49_redcoat", "coat": "b49_redcoat", "sleeve": "b49_redcoat", "forearm": "b49_redcoat",
       "kilt": "b49_buff", "thigh": "b49_buff", "shin": "b49_buff"}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "player_metal"}
SHAKO = {"helmet": "b49_shako", "shako_style": "belgic", "helmet_color": "black", "plume": None,
         "cords": None, "helmet_trim": "black", "hat_plate_at": (0, -0.13, 1.06)}
PLATE = ("hat_plate", "armband")

FACTION = {
    "id": "player_age7", "level": 0, "age": 7, "player": True, "name": "Your Army: Revolution and Empire",
    "style": {},
    "units": {
        "line_infantry": troop(  # redcoat, musket, shako
            "Line Infantry", "Firearms infantry", house=("sash", "hat_plate"), pose="b49_shoulder", **RED, **MUSKET,
            **SHAKO, bayonet=True, knapsack="player_sec", sash_color="player_pri",
            gear=["b49_musket", "b49_coat", "b49_knapsack"]),
        "grenadier": troop(  # bearskin, bayonet, grenade pouch
            "Grenadier", "Heavy infantry", house=PLATE, scale=1.08, pose="b49_charge", attack="b49_bayonet",
            **COAT, **MUSKET, bayonet=True, helmet="b49_bearskin", helmet_color="b49_fur_black", bearskin_h=0.28,
            bearskin_plate="player_metal", plume=None, cords=None, epaulettes="player_pri",
            hat_plate_at=(0, -0.13, 1.06), pouch="b49_belt", pouch_badge="player_metal",
            gear=["b49_musket", "b49_coat", "b49_crossbelts", "pb_grenade_pouch"]),
        "green_rifle": troop(  # dark green jacket, rifle, kneeling to aim
            "Green Jacket Rifles", "Skirmishers", house=("badge", "armband"), pose="b49_port", kneel="R",
            **{**COAT, "torso": "b49_rifle_green", "coat": "b49_rifle_green", "sleeve": "b49_rifle_green",
               "forearm": "b49_rifle_green", "kilt": "b49_rifle_green", "thigh": "b49_rifle_green",
               "shin": "b49_rifle_green", "turnback": "b49_rifle_green", "lace": "black", "buttons": "black",
               "belt": "black", "coat_len": 0.1},
            gun_style="rifle", stock="wood_dark", barrel="iron", furniture="player_metal", helmet="b49_shako",
            shako_style="belgic", helmet_color="black", helmet_trim="black", plume=None, cords=None,
            badge_at=(0.06, -0.1, 0.6), gear=["b49_musket", "b49_coat", "b49_powder_horn"]),
        "hussar": troop(  # fur-trimmed pelisse, sabre, busby
            "Hussars", "Light cavalry", house="sash", type="cavalry", pose="ride_sword", **{**COAT, "lace": "player_pri", "coat_len": 0.1},
            helmet="b49_busby", helmet_color="b49_fur_black", busby_bag="player_pri", plume=None,
            plume_at=(0.05, 0.0, 1.1), pelisse="player_pri",
            pelisse_fur="b49_fur_black", boots="black", blade_style="sabre", moustache="hair_brown",
            sash_color="player_pri", gear=["b49_sword", "b49_coat", "b49_pelisse", "b49_moustache"],
            horse={"coat": "horse_chestnut", "mane": "horse_black"},
            tack={"cloth": "player_sec", "cloth_trim": "player_pri", "plume": "player_pri"}),
        "sapper": troop(  # leather apron, axe and spade, gabions
            "Sapper", "Engineers", house=PLATE, pose="sword_strike", **{**COAT, "beard": "hair_brown"},
            beard_style="full", helmet="b49_bearskin", helmet_color="b49_fur_black", bearskin_h=0.22,
            bearskin_plate="player_metal", plume=None, hat_plate_at=(0, -0.13, 1.03), apron="leather",
            apron_stain="leather_dark", axe_head="iron", gear=["axe", "b49_coat", "pb_apron", "pb_gabions"],
            attack="chop"),
        "field_battery": crewed(  # twelve-pounder with a horse team and crew in shakos
            "Field Battery", "Artillery", type="pb_cannon", cannon_style="field", carriage="player_sec",
            barrel_color="bronze", carriage_trim="iron_dark", gun_scale=1.15, **COAT,
            team={"horse": {"coat": "horse_bay", "mane": "horse_black"},
                  "tack": {"collar": "player_pri", "cloth": "player_sec", "cloth_trim": "player_pri"},
                  "at": (0.62, 1.15)},
            crew=[{**SHAKO, "pose": "b49_gunner", "gear": ["b49_linstock", "b49_coat"], "at": (-0.38, 0.32),
                   "house": PLATE},
                  {**SHAKO, "pose": "b49_staff", "attack": "b49_ram", "gear": ["b49_rammer", "b49_coat"],
                   "at": (0.38, 0.3), "house": PLATE}]),
        "cuirassier": troop(  # steel cuirass, crested helmet, heavy sword
            "Cuirassiers", "Heavy cavalry", house="sash", type="cavalry", pose="ride_sword", scale=1.05, cape="player_pri", **{**COAT, "coat_len": 0.18},
            helmet="b49_cuirassier", helmet_color="b49_steel", turban="b49_fur_black", plume=None,
            plume_at=(0.0, 0.02, 1.16), cuirass="b49_steel", cuirass_trim="player_metal", boots="black",
            blade_style="broadsword", blade_len=0.44, epaulettes="player_pri",
            sash_color="player_pri", gear=["b49_sword", "b49_coat", "b49_cuirass"],
            horse={"coat": "horse_grey", "mane": "horse_white"},
            tack={"cloth": "player_sec", "cloth_trim": "player_pri"}),
        "old_guard": troop(  # tall bearskins, white crossbelts, veteran moustaches
            "Old Guard", "Royal guard", house=PLATE, scale=1.12, pose="b49_shoulder", **{
                **COAT, "hair": "hair_grey", "coat_len": 0.36, "torso": "pb_greatcoat", "coat": "pb_greatcoat",
                "sleeve": "pb_greatcoat", "forearm": "pb_greatcoat", "turnback": "pb_greatcoat",
                "lace": "pb_greatcoat", "kilt": "pb_greatcoat", "thigh": "pb_greatcoat"},
            **MUSKET, moustache="hair_grey", helmet="b49_bearskin", helmet_color="b49_fur_black",
            bearskin_h=0.34, bearskin_plate="player_metal", plume="player_pri", cords="white",
            epaulettes="player_pri", hat_plate_at=(0, -0.135, 1.1),
            gear=["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack", "b49_moustache"]),
        "voltigeurs": troop(  # light infantry with yellow collars, kneeling to fire
            "Voltigeurs", "Light infantry", house=PLATE, pose="b49_port", kneel="R", **{**COAT, "collar": "b49_brass", "coat_len": 0.2, "shin": "black"},
            **MUSKET, **SHAKO, epaulettes="player_pri",
            gear=["b49_musket", "b49_coat", "b49_crossbelts"]),
        "minutemen": troop(  # colonial militia with muskets and powder horns
            "Minutemen", "Skirmishers", house=("badge", "armband"), pose="b49_port", skin="skin",
            hair="hair_brown", torso="b49_buff", torso_detail="tunic", sleeve="linen", forearm="linen",
            trousers=True, kilt="leather", thigh="leather", shin="leather_dark", feet="black",
            helmet="b49_tricorn", helmet_color="black", helmet_trim="player_pri", cockade=None, plume=None,
            plume_at=(0.08, 0.0, 1.03), badge_at=(0.06, -0.1, 0.6), **MUSKET, powder_horn=True,
            gear=["b49_musket", "b49_hunting_shirt", "b49_powder_horn"]),
        "cossacks": troop(  # fur hats, lances and shashka
            "Cossacks", "Light cavalry", house="sash", type="cavalry", pose="ride_lance", attack="couch",
            skin="skin", hair="hair_black", helmet="b49_papakha", helmet_color="b49_fur_black",
            helmet_top="player_pri", torso="player_sec", torso_detail="tunic", sleeve="player_sec",
            forearm="player_sec", kilt="player_sec", thigh="player_sec", boots="black", spear_len=2.0,
            spear_tip="b49_steel", moustache="hair_black", beard="hair_black", sash_color="player_pri",
            plume_at=(0.0, 0.0, 1.1), pennon="player_pri", pennon2="player_sec", scabbard="player_pri",
            blade_style="sabre", gear=["b32_lance", "b49_scabbard", "b49_moustache"],
            horse={"coat": "horse_bay_dark", "mane": "horse_black"},
            tack={"cloth": "player_pri", "cloth_trim": "player_sec"}),
        "zulu_impi": troop(  # warriors with cowhide shields in the house colours and iklwa
            "Zulu Impi", "Shield infantry", house="armband", pose="sword_ready", attack="thrust", busy_L=True, isicoco="black",
            cape_feathers="b49_feather_white", skin="b49_skin_dark", hair="hair_black", beard=None, torso="b49_skin_dark", torso_hi="b49_skin_dark",
            torso_detail="muscle", sleeve=None, forearm=None, kilt="b49_fur_brown", skirt_bottom=0.3, hem=None,
            belt="player_pri", buckle=None, thigh=None, shin=None, feet="b49_skin_dark",
            foot_skin="b49_skin_dark", helmet="b49_zulu_band", band="player_pri", spear_tip="b49_steel",
            feathers_b49=[(-0.05, 0.12, "b49_feather_white"), (0.05, 0.12, "player_sec")],
            plume_at=(0, 0.0, 1.06), pole_style="iklwa", spear_len=0.95, shield_field="player_pri",
            shield_rim="player_sec", lacing="player_sec", shield_r=0.19,
            gear=["b49_polearm", "b49_isihlangu", "b49_zulu_regalia", "house_plaque"]),
        "horse_artillery": crewed(  # light gun with a mounted driver and a gunner
            "Horse Artillery", "Artillery", type="pb_cannon", cannon_style="field", carriage="player_sec",
            barrel_color="iron_dark", carriage_trim="player_metal", gun_scale=0.9, **COAT,
            team={"horse": {"coat": "horse_grey", "mane": "horse_grey_dark"},
                  "tack": {"saddle": "player_pri", "saddle_trim": "player_metal", "collar": "player_sec"},
                  "rider": {"helmet": "b49_busby", "helmet_color": "b49_fur_black", "busby_bag": "player_pri",
                            "plume": None, "gear": ["b49_coat", "house_sash", "house_plume"],
                            "plume_at": (0.05, 0.0, 1.1), "attack": "command", "pose": "ride",
                            "buckle": "player_metal"},
                  "at": (0.6, 1.0)},
            crew=[{"pose": "b49_gunner", "helmet": "b49_busby", "helmet_color": "b49_fur_black",
                   "busby_bag": "player_pri", "plume": None, "plume_at": (0.05, 0.0, 1.1),
                   "gear": ["b49_linstock", "b49_coat"], "at": (-0.34, 0.3), "house": "sash"}]),
        "highlanders": troop(  # kilted, red coats, feather bonnets
            "Highlanders", "Elite infantry", house=PLATE, scale=1.08, pose="sword_strike", attack="swing",
            **{**RED, "trousers": False, "kilt": "player_sec", "thigh": "skin", "shin": "player_pri"},
            blade_style="broadsword", blade="b49_steel", blade_len=0.42, shield_field="player_sec", shield_r=0.12, busy_L=True,
            helmet="b49_bonnet", helmet_color="black", hackle="player_pri", skirt_bottom=0.32,
            sett="player_pri", sett2="black", plaid_color="player_sec", hat_plate_at=(0, -0.13, 1.02),
            gear=["b49_sword", "b49_coat", "b49_buckler", "b49_tartan"]),
        "gatling_gun": crewed(  # six barrels on a carriage, turned by a crank
            "Gatling Gun", "Firearms infantry", type="pb_gatling", **COAT,
            crew=[{**SHAKO, "pose": "b49_gunner", "attack": "b49_ram", "at": (0.3, 0.32), "house": PLATE,
                   "gear": ["b49_coat"]},
                  {"pose": "b49_staff", "attack": "command", "helmet": "b49_shako", "shako_style": "belgic",
                   "helmet_color": "black", "plume": None, "cords": None, "helmet_trim": "black", "hat_plate_at": (0, -0.13, 1.06),
                   "gear": ["b49_coat", "b49_telescope"], "at": (-0.3, 0.3), "house": PLATE}]),
    },
}
