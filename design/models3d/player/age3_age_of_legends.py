"""The player's Age III troops (The Age of Legends, docs/tactical_design_v2.md §6.6): 15 models in the house look
(parts/player.py), built from kit and parts/ pieces per the roster's "look". Unit ids are the roster's troop ids.
"""
from parts.player import troop, crewed

NORSE = {"skin": "skin", "hair": "hair_red", "beard": "hair_red", "torso": "player_pri", "torso_detail": "tunic",
         "kilt": "player_pri", "hem": "player_sec", "trousers": True, "thigh": "tunic_brown",
         "shin": "tunic_brown", "leg_wraps": "linen_dark", "feet": "leather", "sleeve": "player_pri"}
MAIL = {"skin": "skin", "hair": "hair_brown", "torso": "b32_mail", "torso_detail": "scale",
        "torso_hi": "b32_mail_dark", "kilt": "b32_mail", "sleeve": "b32_mail", "forearm": "b32_mail",
        "boots": "leather_dark", "trousers": True, "thigh": "b32_mail", "shin": "b32_mail"}
EAST = {"skin": "skin", "hair": "hair_black", "kilt": "player_pri", "hem": "player_sec", "sleeve": "player_pri",
        "torso": "player_pri", "torso_detail": "tunic", "boots": "leather_dark"}

FACTION = {
    "id": "player_age3", "level": 0, "age": 3, "player": True, "name": "Your Army: The Age of Legends",
    "style": {"belt": "leather_dark"},
    "units": {
        "fyrd_spear": troop(  # Saxon levy with leaf-bladed spears and round shields
            "Fyrd Spearmen", "Spearmen", pose="spear_ready", **{**NORSE, "hair": "hair_brown",
                                                                 "beard": "hair_brown"},
            helmet="b32_hood", helmet_color="player_sec", tuft=False, spear_head_style="leaf", spear_len=1.4,
            spear_tip="iron", shield_shape="round", shield_r=0.18, shield_field="player_sec",
            gear=["spear", "shield"]),
        "shieldmaiden": troop(  # braided warrior with a painted round shield and spear
            "Shieldmaiden", "Shield infantry", house="sash", pose="phalanx", **{**NORSE, "beard": None,
                                                                                "hair": "hair_red"},
            long_hair=True, helmet="band", band="player_pri", plume_at=(0, 0.05, 0.94), shield_r=0.2,
            shield_field="player_sec", spear_tip="iron", spear_len=1.3, gear=["spear", "b32_round", "hittite_braid"],
            busy_L=True),
        "toxotai": troop(  # lamellar archer with a felt cap and composite bow
            "Byzantine Toxotai", "Archers", house="sash", pose="bow", skin="skin", hair="hair_black",
            beard="hair_black", torso="player_pri", torso_detail="tunic", kilt="player_pri", hem="player_sec",
            boots="leather", helmet="kausia", helmet_color="player_sec", plume_at=(0, 0.0, 1.0), lam="iron",
            lam2="player_metal", lam_rows=(0.53, 0.6), bow="wood_dark", quiver_color="player_sec",
            gear=["bow", "quiver", "b15_lamellar"]),
        "berserker": troop(  # bear-pelt cloak, bare chest, two axes
            "Berserker", "Elite infantry", house="sash", tuft=False, pose="club_raise", skin="skin",
            hair="hair_red", beard="hair_red", torso="skin", torso_hi="skin", torso_detail="muscle",
            kilt="player_pri", trousers=True, thigh="fur", shin="fur", feet="fur", helmet="b32_bear_hood",
            pelt="bear_brown", warpaint="player_sec", axe_len=0.4, axe_size=1.1, blade="iron",
            gear=["axe", "pb_axe_left", "pelt_cloak"], attack="swing"),
        "sasanian_horse_archer": troop(  # Persian horse archer in a mail coif with a composite bow
            "Sasanian Horse Archer", "Light cavalry", type="cavalry", pose="ride_bow", **{
                **EAST, "torso": "player_pri", "beard": "hair_black"},
            helmet="b15_coif", helmet_color="b15_mail", plume_at=(0, 0.0, 1.0), bow="wood_dark",
            quiver_color="player_sec", gear=["bow", "quiver"], horse={"coat": "horse_grey", "mane": "horse_black"},
            tack={"saddle": "player_sec", "saddle_trim": "player_metal", "collar": "player_pri"}),
        "huscarl": troop(  # mailed guard with a Dane axe and kite shield
            "Huscarl", "Royal guard", scale=1.1, pose="sword_ready", **MAIL, beard="hair_brown",
            helmet="b32_nasal", helmet_color="iron", plume_at=(0, 0.01, 1.07), axe_len=0.62, axe_size=1.35,
            blade="b32_steel", shield_r=0.16, shield_field="player_sec", gear=["axe", "b32_kite", "b32_mail"],
            attack="swing", busy_L=True),
        "greek_fire": crewed(  # bronze siphon on a cart worked by a bellows crew
            "Greek Fire Siphon", "Artillery", type="pb_siphon", panel="player_pri", metal="bronze",
            nozzle="player_metal", **EAST,
            crew=[{"pose": "b32_heal", "helmet": "b15_spangen", "helmet_color": "iron", "plume_at": (0, 0, 1.08),
                   "attack": "punch"},
                  {"pose": "command", "helmet": "kausia", "helmet_color": "player_sec", "plume_at": (0, 0, 1.0),
                   "attack": "command"}]),
        "round_table_knight": troop(  # mail-and-plate knight, heraldic surcoat, white destrier
            "Knight of the Round Table", "Heavy cavalry", type="cavalry", pose="ride_lance", **MAIL,
            helmet="b15_great_helm", helmet_color="b15_steel", knight_crest="plume", crest="player_sec",
            tuft=False, closed_helmets=("b15_great_helm",), pauldrons="b15_steel", shield_r=0.15,
            shield_field="player_sec", spear_len=1.9, pennon="player_pri", gear=["b32_lance", "b32_heater"],
            horse={"coat": "horse_white", "mane": "horse_grey"},
            tack={"cloth": "player_pri", "cloth_trim": "player_metal", "saddle": "player_sec",
                  "plume": "player_sec"}),
        "viking_raiders": troop(  # bearded raiders with axes, round shields and spangenhelms
            "Viking Raiders", "Light infantry", house="sash", pose="sword_ready", **NORSE, helmet="b32_spangen",
            helmet_color="iron", coif=None, plume_at=(0, 0.0, 1.07), blade="iron", shield_r=0.19,
            shield_field="player_sec", gear=["axe", "b32_round"], attack="swing", busy_L=True),
        "francisca_throwers": troop(  # Frankish warriors with throwing axes in their belts
            "Francisca Throwers", "Skirmishers", pose="throw", **{**NORSE, "hair": "hair_brown",
                                                                   "beard": None},
            helmet="b32_cap", helmet_color="player_sec", hood_feather="player_pri", tuft=False,
            gear=["b32_throw_axe", "b15_moustache"], moustache="hair_brown", blade="iron"),
        "tang_crossbow": troop(  # Tang soldiers in red-lacquered lamellar with crossbows
            "Tang Crossbowmen", "Archers", house="sash", pose="b32_xbow", **EAST, helmet="b15_han_helm",
            helmet_color="iron", plume_at=(0, 0.0, 1.06), lam="crimson", lam2="player_metal",
            lam_shoulders=True, gear=["b15_crossbow", "b15_lamellar"]),
        "abbey_monks": troop(  # hooded monks carrying a reliquary and lanterns
            "Abbey Monks", "Support", house="panel", tuft=False, pose="b32_heal", skin="skin", hair="hair_brown",
            torso="tunic_brown", torso_detail="tunic", long_robe="tunic_brown", sleeve="tunic_brown",
            panel_r=0.17, panel_bottom=0.1, helmet="b32_hood", helmet_color="tunic_brown",
            gear=["pb_lantern", "pb_reliquary"], attack="cast"),
        "frankish_scara": troop(  # Carolingian horsemen in mail with long lances and kite shields
            "Frankish Scara", "Heavy cavalry", type="cavalry", pose="ride_spear", **MAIL, helmet="b32_spangen",
            helmet_color="iron", plume_at=(0, 0.0, 1.07), spear_len=1.8, spear_tip="iron", shield_r=0.15,
            shield_field="player_sec", gear=["spear", "b32_kite"], horse={"coat": "horse_bay", "mane": "horse_black"},
            tack={"saddle": "player_pri", "saddle_trim": "player_metal", "collar": "player_sec"}),
        "varangian": troop(  # Norse guard of the emperor with great axes and gilded mail
            "Varangian Guard", "Royal guard", scale=1.12, pose="b32_pole", **{
                **MAIL, "torso": "player_metal", "torso_hi": "player_metal_dark", "kilt": "player_metal",
                "beard": "hair_red", "hair": "hair_red"},
            helmet="b15_spangen", helmet_color="player_metal", aventail="b15_mail", plume_at=(0, 0.0, 1.1),
            cape="player_sec", pole_head="dane_axe", pole_len=1.5, gear=["b32_pole"], attack="b32_pole_chop"),
        "twelve_peers": troop(  # paladins of the emperor in gleaming mail with named swords
            "The Twelve Peers", "Elite infantry", scale=1.14, pose="sword_strike", **{
                **MAIL, "torso": "b32_steel", "kilt": "b32_steel", "sleeve": "b32_steel", "beard": "hair_grey",
                "hair": "hair_grey"},
            helmet="b32_bascinet", helmet_color="b32_steel", helm_crown="player_metal", aventail="b32_mail",
            plume_at=(0, 0.0, 1.06), cape="player_sec", blade="b32_steel", blade_len=0.42, hilt="player_metal",
            shield_r=0.16, shield_field="player_sec", gear=["sword", "b32_heater"], busy_L=True),
    },
}
