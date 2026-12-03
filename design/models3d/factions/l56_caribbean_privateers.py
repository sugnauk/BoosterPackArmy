"""L56 Caribbean Privateers: a letter-of-marque crew in the Spanish Main, in faded sea-washed
colours (turquoise, sail canvas, mahogany) with bandanas, slouch hats and striped shirts.
Deckhands with boarding axes, pike boarders with half-pikes, musketeers with long buccaneer
guns, a shanty drummer, cutlass captains in tricorns and long coats, and a privateer gunner at
a small swivel-and-truck deck gun."""
import kit

PALETTE_EXTRA = {"b49_car_teal": "#2a8c8c", "b49_car_teal_dark": "#185858", "b49_car_canvas": "#d9c9a3",
                 "b49_car_canvas_dark": "#a8976f", "b49_car_maroon": "#7d2a2a"}
SHADE_EXTRA = {"b49_car_teal": "b49_car_teal_dark", "b49_car_teal_dark": "black",
               "b49_car_canvas": "b49_car_canvas_dark", "b49_car_canvas_dark": "leather", "b49_car_maroon": "red_dark"}

SAILOR = {"trousers": True, "kilt": "b49_car_canvas", "thigh": "b49_car_canvas", "shin": "skin",
          "feet": "skin", "foot_skin": "skin"}

FACTION = {
    "id": "caribbean_privateers", "level": 56, "age": 5, "name": "Caribbean Privateers",
    "style": {"skin": "skin_tan", "hair": "hair_brown", "beard": "hair_brown", "beard_style": "full",
              "torso": "b49_car_canvas", "torso_detail": "tunic", "sleeve": "b49_car_canvas", "forearm": "skin_tan",
              "belt": "leather_dark", "buckle": "b49_brass", **SAILOR, "blade": "b49_steel", "spear_tip": "b49_steel"},
    "units": {
        "deckhands": {
            "name": "Deckhands", "role": "Naval infantry", "pose": "sword_ready", "helmet": "b49_bandana",
            "helmet_color": "b49_car_teal", "torso": "white", "stripe": "b49_car_maroon", "sleeve": None,
            "axe_len": 0.42, "axe_beard": True, "sash_color": "b49_car_maroon",
            "gear": ["axe", "b49_stripes", "b49_sash"]},
        "pike_boarders": {
            "name": "Pike Boarders", "role": "Spear infantry", "pose": "b49_spear", "helmet": "b49_stocking",
            "helmet_color": "b49_car_maroon", "torso": "b49_car_teal", "sleeve": "b49_car_teal",
            "pole_style": "pike", "spear_len": 1.45, "beard": None, "kilt": "b49_car_teal_dark",
            "thigh": "b49_car_teal_dark", "gear": ["b49_polearm"]},
        "musketeers": {
            "name": "Musketeers", "role": "Firearms infantry", "pose": "b49_port", "helmet": "b49_slouch",
            "helmet_color": "leather_dark", "brim_up": True, "plume": "b49_car_maroon",
            "gun_style": "flintlock", "gun_len": 0.68, "stock": "wood_dark", "torso": "b49_car_maroon",
            "sleeve": "b49_car_maroon", "forearm": "b49_car_maroon", "boots": "leather_dark", "shin": "leather_dark",
            "gear": ["b49_musket", "b49_powder_horn"]},
        "shanty_drummer": {
            "name": "Shanty Drummer", "role": "Signal support", "pose": "drum", "helmet": "b49_bandana",
            "helmet_color": "b49_car_maroon", "bandana_dots": "white", "torso": "white", "stripe": "b49_car_teal",
            "sleeve": None, "beard": None, "drum_style": "side", "drum_body": "wood", "drum_hoop": "b49_car_maroon",
            "drum_cord": "linen", "gear": ["b49_drum", "b49_stripes"]},
        "cutlass_captains": {
            "name": "Cutlass Captains", "role": "Elite infantry", "pose": "sword_strike", "scale": 1.1,
            "helmet": "b49_tricorn", "helmet_color": "black", "helmet_trim": "gold", "plume": "white",
            "coat": "b49_car_maroon", "torso": "b49_car_maroon", "sleeve": "b49_car_maroon", "forearm": "b49_car_maroon",
            "facing": "b49_car_teal", "cuff": "b49_car_teal", "buttons": "gold", "waistcoat": "b49_car_canvas",
            "coat_len": 0.33, "boots": "black", "shin": "black", "kilt": "black", "thigh": "black",
            "blade_style": "cutlass", "hilt": "gold", "sash_color": "b49_car_teal", "hair": "hair_black",
            "beard": "hair_black",
            "gear": ["b49_sword", "b49_coat", "b49_sash", "b49_pistol_brace"]},
        "privateer_gunner": {
            "name": "Privateer Gunner", "role": "Artillery", "type": "b49_cannon", "cannon_style": "naval",
            "carriage": "b49_car_teal_dark", "barrel_color": "iron_dark", "barrel_trim": "iron", "gun_scale": 0.85,
            "crew": [{"pose": "b49_gunner", "helmet": "b49_bandana", "helmet_color": "b49_car_maroon",
                      "torso": "white", "stripe": "b49_car_teal", "sleeve": None,
                      "gear": ["b49_linstock", "b49_stripes"], "at": (-0.3, 0.24)}]},
    },
}
