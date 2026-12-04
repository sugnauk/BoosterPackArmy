"""The player's Age V troops (Medieval Warfare, design/roster/player_roster.py, docs/tactical_design_v2.md §6.6): 15
models in the house look (parts/player.py), built from kit and parts/ pieces per the roster's "look"; the engines
from parts/player_gunpowder.py. Unit ids are the roster's troop ids. No order's or nation's cross: the house plaque
takes its place on surcoats, shields and pavises.
"""
from parts.player import troop, crewed

CLOSED = ("b32_great_helm", "b32_close_helm", "b32_bascinet_visor")
MAIL = {"skin": "skin", "hair": "hair_brown", "torso": "b32_mail", "torso_detail": "tunic", "sleeve": "b32_mail",
        "kilt": "b32_mail", "hem": "b32_mail_dark", "thigh": "b32_mail", "shin": "b32_mail", "boots": "leather_dark",
        "closed_helmets": CLOSED}
PLATE = {**MAIL, "torso": "b32_steel", "sleeve": "b32_steel", "forearm": "b32_steel", "thigh": "b32_steel",
         "shin": "b32_steel", "boots": "b32_steel", "pauldrons": "b32_steel", "hands": "b32_steel_dark"}
YEOMAN = {"skin": "skin", "hair": "hair_brown", "beard": "hair_brown", "torso": "pb_padded", "torso_detail": "tunic",
          "sleeve": "pb_padded", "kilt": "pb_padded", "hem": "player_pri", "trousers": True, "thigh": "player_sec",
          "shin": "player_sec", "boots": "leather_dark"}
STEPPE = {"skin": "skin_tan", "hair": "hair_black", "beard": "hair_black", "torso": "player_pri",
          "torso_detail": "tunic", "sleeve": "player_pri", "kilt": "player_pri", "hem": "player_sec",
          "deel_trim": "player_sec", "sash": "player_metal", "trousers": True, "thigh": "player_sec",
          "shin": "player_sec", "boots": "leather_dark"}

FACTION = {
    "id": "player_age5", "level": 0, "age": 5, "player": True, "name": "Your Army: Medieval Warfare",
    "style": {"belt": "leather_dark"},
    "units": {
        "men_at_arms": troop(  # mail and coat of plates, kettle hat, poleaxe
            "Men-at-Arms", "Heavy infantry", pose="b32_pole", **PLATE, helmet="b32_kettle", helmet_color="b32_steel",
            coif="b32_mail", plume_at=(0, 0.0, 1.03), pole_head="pollaxe", pole_len=1.35, pole_below=0.3,
            gear=["b32_pole", "b32_plate"], attack="b32_pole_chop"),
        "sherwood_outlaw": troop(  # Lincoln-green hood, longbow, quarterstaff on the back
            "Sherwood Outlaw", "Skirmishers", house="sash", pose="bow", skin="skin", hair="hair_brown",
            beard="hair_brown", torso="pb_lincoln", torso_detail="tunic", sleeve="pb_lincoln", kilt="pb_lincoln",
            hem="pb_lincoln_dark", trousers=True, thigh="pb_lincoln_dark", shin="pb_lincoln_dark", boots="leather",
            helmet="b32_hood", helmet_color="pb_lincoln", hood_feather="player_pri", plume_at=(0.04, 0.03, 1.0),
            bow="wood", bow_size=0.45, quiver_color="leather", fletch="white", gear=["bow", "quiver"]),
        "longbowman": troop(  # yeoman with a yew longbow and arrows stuck in the ground
            "Longbowman", "Archers", house="tabard", pose="bow", **YEOMAN, helmet="b32_cap",
            helmet_color="player_sec", hood_feather="player_pri", tuft=False, bow="wood_dark", bow_size=0.5,
            fletch="white", quiver_color="player_sec", gear=["bow", "quiver", "pb_ground_arrows", "b32_gambeson"]),
        "flemish_pike": troop(  # militia with long pikes and spiked clubs
            "Flemish Pikemen", "Spearmen", house="sash", pose="b32_pole_level", skin="skin", hair="hair_red",
            beard="hair_red", torso="b32_quilt", torso_detail="tunic", sleeve="player_sec", kilt="b32_quilt",
            hem="player_pri", trousers=True, thigh="player_sec", shin="player_sec", boots="leather_dark",
            helmet="b32_nasal", helmet_color="iron", nasal=False, plume_at=(0, 0.0, 1.08), pole_head="partisan",
            pole_len=1.9, pole_below=0.5, club_color="wood_dark", club_spikes="iron", gear=["b32_pole", "b32_gambeson"],
            attack="b32_pole_thrust"),
        "war_wagon": crewed(  # armoured wagon with chained wheels and gun slits
            "Hussite War Wagon", "Engineers", type="pb_war_wagon", wagon_paint="player_pri", skin="skin",
            hair="hair_brown", beard="hair_brown", torso="b32_quilt", kilt="b32_quilt", sleeve="player_sec",
            crew=[{"pose": "b32_xbow", "helmet": "b32_kettle", "helmet_color": "iron", "plume_at": (0, 0, 1.03),
                   "gear": ["b32_handgonne"], "attack": "b32_aim", "house": "sash", "at": (0.08, 0.1)},
                  {"pose": "b32_pole", "helmet": "b32_cap", "helmet_color": "player_sec", "plume_at": (0, 0, 1.0),
                   "gear": ["b32_pole"], "pole_head": "flail", "attack": "b32_pole_chop", "house": "sash",
                   "at": (-0.1, -0.22)}]),
        "mongol_horse_archer": troop(  # steppe rider in a fur hat drawing his bow backwards
            "Mongol Horse Archer", "Light cavalry", house="plaque", type="cavalry", pose="ride_bow", **STEPPE,
            helmet="b32_mongol", helmet_color="player_metal", plume_at=(0, 0.0, 1.12), bow="leather_dark",
            bow_recurve=0.07, quiver_color="player_sec", lam="player_sec", lam2="player_metal",
            lam_shoulders=True, gear=["bow", "quiver", "b32_deel", "b15_lamellar"],
            horse={"coat": "horse_grey", "mane": "horse_grey_dark", "body": (0.23, 0.56, 0.27)},
            tack={"saddle": "player_pri", "saddle_trim": "player_metal", "collar": "player_sec"}),
        "trebuchet": crewed(  # counterweight trebuchet with a winch crew
            "Trebuchet", "Siege units", type="pb_trebuchet", skin="skin", hair="hair_brown", torso="b32_quilt",
            kilt="b32_quilt", sleeve="player_sec", trousers=True, thigh="player_sec", shin="player_sec",
            crew=[{"pose": "b32_heal", "helmet": "b32_cap", "helmet_color": "player_sec", "plume_at": (0, 0, 1.0),
                   "attack": "punch", "house": "sash"},
                  {"pose": "command", "helmet": "b32_kettle", "helmet_color": "iron", "plume_at": (0, 0, 1.03),
                   "attack": "command", "house": "sash"}]),
        "templar": troop(  # white mantle, great helm, barded horse (the house plaque for the cross)
            "Templar Knight", "Heavy cavalry", type="cavalry", pose="ride_lance", **{**MAIL, "kilt": "b32_white"}, helmet="b32_great_helm",
            helmet_color="b32_steel", plume_at=(0, 0.0, 1.1), plume_len=0.16, cape="b32_white", clasp="player_metal",
            spear_len=1.9, pennon="player_pri", pennon2="player_sec", shield_r=0.13,
            shield_field="b32_white", shield_normal=(0.6, -0.5, 0.05), gear=["b32_lance", "b32_heater"],
            horse={"coat": "horse_white", "mane": "horse_grey"},
            tack={"saddle": None, "cloth": "b32_white", "cloth_trim": "player_pri", "barding": None,
                  "plume": "player_pri", "collar": "player_metal"}),
        "feudal_levy": troop(  # peasants in padded jackets with billhooks and spears
            "Feudal Levy", "Light infantry", house="panel", pose="b32_pole", skin="skin", hair="hair_brown",
            beard="hair_brown", torso="pb_padded", torso_detail="tunic", sleeve="pb_padded", kilt="leather_light",
            hem="leather", feet="leather", helmet="b32_coif", helmet_color="pb_padded", plume_at=(0, 0.02, 0.98),
            pole_head="bill", pole_len=1.3, pole_below=0.35, gear=["b32_pole", "b32_gambeson"],
            attack="b32_pole_chop", panel_bottom=0.28),
        "genoese_crossbow": troop(  # crossbowmen with big painted pavises
            "Genoese Crossbowman", "Archers", house="sash", pose="b32_xbow", **{**MAIL, "torso": "player_sec",
            "sleeve": "player_pri", "kilt": "player_sec", "hem": "player_pri"}, helmet="b32_bascinet", helmet_color="iron",
            aventail="b32_mail", plume_at=(0, 0.0, 1.05), pavise="player_pri", pavise_emblem="house",
            gear=["b32_crossbow", "b32_pavise"], attack="b32_aim"),
        "swiss_halberd": troop(  # slashed doublets and halberds (no cross: the house sash)
            "Swiss Halberdiers", "Spearmen", house="sash", pose="b32_pole", skin="skin", hair="b32_hair_blond", beard="b32_hair_blond", torso="pb_doublet", torso_detail="tunic",
            sleeve="player_sec", forearm="pb_doublet", kilt="pb_doublet", hem="player_pri", trousers=True,
            thigh="player_sec", shin="pb_doublet", boots="leather", helmet="b32_tudor_bonnet",
            helmet_color="player_sec", plume_at=(0.06, 0.0, 0.99), pole_head="halberd", pole_len=1.45,
            pole_below=0.35, gear=["b32_pole"], attack="b32_pole_chop"),
        "pavisiers": troop(  # tall painted pavise shields and short swords
            "Pavisiers", "Shield infantry", pose="sword_ready", **{**MAIL, "torso": "b32_quilt"}, helmet="b32_nasal", helmet_color="iron",
            nasal=False, plume_at=(0, 0.0, 1.08), shield_shape="tall", shield_r=0.26, shield_field="player_pri",
            blade="b32_steel", blade_len=0.24, gear=["sword", "shield", "b32_gambeson"],
            busy_L=True),
        "mamluk": troop(  # mailed riders with bows, lances and silk surcoats
            "Mamluk Heavy Cavalry", "Heavy cavalry", house="sash", type="cavalry", pose="ride_lance", **{
                **MAIL, "skin": "skin_tan", "beard": "hair_black", "hair": "hair_black", "kilt": "pb_silk",
                "sleeve": "pb_silk"},
            helmet="b32_turban", helmet_color="white", turban_spike=True, plume_at=(0, 0.02, 1.1), spear_len=1.8,
            pennon="player_pri", quiver_color="player_sec", gear=["b32_lance", "quiver", "b32_mail"],
            horse={"coat": "horse_bay", "mane": "horse_black"},
            tack={"cloth": "pb_silk", "cloth_trim": "player_metal", "plume": "player_pri"}),
        "hospitallers": troop(  # black surcoats, great helms (the house plaque for the cross)
            "Knights Hospitaller", "Royal guard", scale=1.1, pose="sword_ready", **MAIL, helmet="b32_great_helm",
            helmet_color="b32_steel", helm_top="sugar", helm_crown="player_metal", tuft=False,
            cape="b32_black", clasp="player_metal", tabard="b32_black", tabard_trim="player_pri",
            shield_r=0.16, shield_field="b32_black", blade="b32_steel", blade_len=0.4,
            gear=["sword", "b32_heater"], busy_L=True),
        "keshig": troop(  # Mongol guard in lacquered lamellar with bow and sabre
            "Keshig Guard", "Elite infantry", house="sash", scale=1.1, pose="sword_strike", **STEPPE,
            helmet="b32_mongol", helmet_color="player_metal", plume_at=(0, 0.0, 1.12), lam="b49_lacquer",
            lam2="player_metal", lam_shoulders=True, blade_style="sabre", blade="b49_steel", blade_len=0.4,
            quiver_color="player_sec", gear=["b49_sword", "b15_lamellar", "quiver"]),
    },
}
