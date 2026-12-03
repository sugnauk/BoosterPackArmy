"""L58 Prussian Army: Frederick the Great's infantry of the Seven Years' War in Prussian blue
coats with red facings, straw waistcoats and breeches, black gaiters and white belts.
Fusiliers in the short brass fusilier cap, line musketeers in tricorns firing by ranks (the
front rank kneeling), grenadiers in tall brass mitres charging with the bayonet, a drummer
with swallow's-nest wings and a brass-hooped drum, moustached veteran grenadiers of the guard
with silvered mitres, and an officer with a spontoon and the silver-and-black sash."""
import kit

PALETTE_EXTRA = {
    "b49_pru_blue": "#22346a", "b49_pru_blue_dark": "#141f40",
    "b49_pru_red": "#c6403a", "b49_straw": "#e6d49a", "b49_straw_dark": "#b9a668",
}
SHADE_EXTRA = {"b49_pru_blue": "b49_pru_blue_dark", "b49_pru_blue_dark": "black", "b49_pru_red": "red_dark",
               "b49_straw": "b49_straw_dark", "b49_straw_dark": "leather_light"}

COAT = {"torso": "b49_pru_blue", "coat": "b49_pru_blue", "sleeve": "b49_pru_blue", "forearm": "b49_pru_blue",
        "facing": "b49_pru_red", "turnback": "b49_pru_red", "waistcoat": "b49_straw", "trousers": True,
        "kilt": "b49_straw", "thigh": "b49_straw", "shin": "black", "feet": "black", "foot_skin": "black",
        "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass"}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass", "bayonet": True}

FACTION = {
    "id": "prussian_army", "level": 58, "age": 6, "name": "Prussian Army",
    "style": {"skin": "skin", "hair": "hair_grey", "beard": None, "hair_style": "bald_front",
              "helmet_trim": "b49_belt", **COAT},
    "units": {
        "prussian_fusiliers": {
            "name": "Prussian Fusiliers", "role": "Firearms infantry", "pose": "b49_port", **MUSKET,
            "helmet": "b49_mitre", "mitre_h": 0.19, "helmet_color": "b49_brass", "helmet_cloth": "b49_pru_red",
            "pompom": "b49_belt", "mitre_badge": "b49_pru_blue",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "line_infantry": {
            "name": "Line Infantry", "role": "Firearms infantry", "pose": "b49_port", "kneel": "R", **MUSKET,
            "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "b49_belt", "plume": "b49_pru_red",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack"], "knapsack": "fur_light"},
        "grenadiers": {
            "name": "Grenadiers", "role": "Shock infantry", "pose": "b49_charge", "attack": "b49_bayonet", **MUSKET,
            "helmet": "b49_mitre", "mitre_h": 0.29, "helmet_color": "b49_brass", "helmet_cloth": "b49_pru_red",
            "pompom": "b49_pru_red", "mitre_badge": "b49_pru_blue", "beard": None,
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "military_drummers": {
            "name": "Military Drummers", "role": "Signal support", "pose": "drum",
            "helmet": "b49_mitre", "mitre_h": 0.2, "helmet_color": "b49_brass", "helmet_cloth": "b49_pru_red",
            "pompom": "white", "wings": "b49_pru_red", "lace": "b49_belt",
            "drum_style": "side", "drum_body": "b49_brass", "drum_hoop": "b49_pru_red", "drum_cord": "white",
            "drum_emblem": "black",
            "gear": ["b49_drum", "b49_coat"]},
        "veteran_grenadiers": {
            "name": "Veteran Grenadiers", "role": "Elite infantry", "pose": "b49_port", "scale": 1.12, **MUSKET,
            "helmet": "b49_mitre", "mitre_h": 0.31, "helmet_color": "b49_steel", "helmet_cloth": "b49_pru_red",
            "helmet_trim": "b49_steel", "pompom": "b49_belt", "mitre_badge": "gold", "buttons": "b49_steel",
            "moustache": "hair_black", "facing": "b49_pru_red", "lapels": True,
            "epaulettes": "b49_belt", "sling_strap": "b49_pru_red", "scabbard": "black",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_scabbard", "b49_moustache"]},
        "prussian_officer": {
            "name": "Prussian Officer", "role": "Command support", "pose": "b49_staff", "attack": "command",
            "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "b49_brass", "plume": "white",
            "cockade": "black", "pole_style": "spontoon", "spear_dir": (0, -0.1, 1), "spear_grip": 0.45,
            "spear_len": 1.2, "tassel": "b49_belt", "lapels": True, "buttons": "gold",
            "sash_color": "b49_steel", "gorget": "gold", "boots": "black",
            "gear": ["b49_polearm", "b49_coat", "b49_sash", "b49_gorget", "b49_scabbard"]},
    },
}
