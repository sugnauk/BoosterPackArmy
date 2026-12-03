"""L60 French Grande Armée: Napoleon's army of 1805–1812 in imperial blue with white lapels and
red facings. Cuirassiers in steel helmets with long black horsehair manes and cuirasses on big
dark horses, voltigeurs kneeling to fire in shakos with yellow-green plumes, the Imperial Guard
in tall bearskins with the red-over-green plume, artillery drummers of the Guard horse artillery,
a grand battery 12-pounder on an olive-green Gribeauval carriage, and a Guard grenadier charging
with the bayonet. Boss: Napoleon Bonaparte on his grey Marengo in the grey greatcoat and the
bicorne worn athwart, telescope in hand, under the imperial eagle standard."""
import kit

PALETTE_EXTRA = {"b49_fr_blue": "#23408e", "b49_fr_blue_dark": "#142558", "b49_fr_olive": "#5f6b3a",
                 "b49_fr_olive_dark": "#3b4324", "b49_fr_grey": "#8a8a86", "b49_fr_grey_dark": "#5a5a57"}
SHADE_EXTRA = {"b49_fr_blue": "b49_fr_blue_dark", "b49_fr_blue_dark": "black", "b49_fr_olive": "b49_fr_olive_dark",
               "b49_fr_olive_dark": "black", "b49_fr_grey": "b49_fr_grey_dark", "b49_fr_grey_dark": "black"}

COAT = {"torso": "b49_fr_blue", "coat": "b49_fr_blue", "sleeve": "b49_fr_blue", "forearm": "b49_fr_blue",
        "facing": "red", "lapels": True, "plastron": "white", "turnback": "red", "cuff": "red", "waistcoat": "white",
        "trousers": True, "kilt": "white", "thigh": "white", "shin": "white", "feet": "black", "foot_skin": "black",
        "torso_detail": "tunic", "belt": "b49_belt", "buckle": "b49_brass", "buttons": "b49_brass"}
MUSKET = {"gun_style": "flintlock", "stock": "wood", "barrel": "iron", "furniture": "b49_brass", "bayonet": True}

FACTION = {
    "id": "french_grande_armee", "level": 60, "age": 6, "name": "French Grande Armée",
    "style": {"skin": "skin", "hair": "hair_brown", "beard": None, **COAT},
    "units": {
        "cuirassiers": {
            "name": "Cuirassiers", "role": "Heavy cavalry", "type": "cavalry", "pose": "ride_sword", "scale": 1.05,
            "helmet": "b49_cuirassier", "helmet_color": "b49_steel", "helmet_trim": "b49_brass", "plume": "red",
            "turban": "b49_fur_black", "cuirass": "b49_steel", "cuirass_trim": "b49_brass", "boots": "black",
            "blade_style": "broadsword", "blade_len": 0.44, "epaulettes": "red", "coat_len": 0.18,
            "gear": ["b49_sword", "b49_coat", "b49_cuirass"],
            "horse": {"coat": "horse_black", "mane": "horse_black"},
            "tack": {"cloth": "b49_fr_blue", "cloth_trim": "white"}},
        "voltigeurs": {
            "name": "Voltigeurs", "role": "Skirmisher", "pose": "b49_port", "kneel": "R", **MUSKET, "bayonet": False,
            "helmet": "b49_shako", "helmet_color": "black", "plume": "gold", "cords": "gold",
            "collar": "gold", "epaulettes": "b49_green_dark", "coat_len": 0.2, "shin": "black",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts"]},
        "imperial_guard": {
            "name": "Imperial Guard", "role": "Elite infantry", "pose": "b49_port", "scale": 1.1, **MUSKET,
            "helmet": "b49_bearskin", "bearskin_h": 0.3, "bearskin_plate": "b49_brass", "plume": "red",
            "plume2": "b49_green_dark", "cords": "white", "epaulettes": "red", "moustache": "hair_black",
            "gear": ["b49_musket", "b49_coat", "b49_crossbelts", "b49_knapsack", "b49_moustache"]},
        "artillery_drummers": {
            "name": "Artillery Drummers", "role": "Signal support", "pose": "drum", "helmet": "b49_shako",
            "helmet_color": "black", "plume": "red", "cords": "red", "lace": "gold", "wings": "b49_fr_blue",
            "coat_len": 0.2, "drum_style": "side", "drum_body": "b49_brass", "drum_hoop": "b49_fr_blue",
            "drum_cord": "white", "drum_emblem": "gold", "gear": ["b49_drum", "b49_coat"]},
        "grand_battery": {
            "name": "Grand Battery", "role": "Artillery", "type": "b49_cannon", "cannon_style": "field",
            "carriage": "b49_fr_olive", "barrel_color": "bronze", "carriage_trim": "iron_dark", "gun_scale": 1.1,
            "crew": [{"pose": "b49_gunner", "helmet": "b49_shako", "helmet_color": "black", "plume": "red",
                      "facing": "red", "plastron": None, "gear": ["b49_linstock", "b49_coat"], "at": (-0.35, 0.3)},
                     {"pose": "b49_staff", "attack": "b49_ram", "helmet": "b49_shako", "helmet_color": "black",
                      "pompom": "red", "plastron": None, "gear": ["b49_rammer", "b49_coat"], "at": (0.35, 0.27)}]},
        "imperial_guard_grenadier": {
            "name": "Imperial Guard Grenadier", "role": "Elite infantry", "pose": "b49_charge",
            "attack": "b49_bayonet", "scale": 1.12, **MUSKET, "helmet": "b49_bearskin", "bearskin_h": 0.33,
            "bearskin_plate": "b49_brass", "plume": "red", "cords": "white", "epaulettes": "red",
            "coat_len": 0.33, "moustache": "hair_black", "gear": ["b49_musket", "b49_coat", "b49_crossbelts",
                                                                 "b49_moustache"]},
        "napoleon_bonaparte": {
            "name": "Napoleon Bonaparte", "role": "Featured boss", "boss": True, "type": "cavalry",
            "pose": "ride_sword", "attack": "command", "hair": "hair_brown",
            "helmet": "b49_bicorne", "helmet_color": "black", "helmet_trim": "black", "bicorne_w": 0.23,
            "cockade": "b49_fr_blue", "cockade2": "red", "coat": "b49_fr_grey", "torso": "b49_fr_grey",
            "sleeve": "b49_fr_grey", "forearm": "b49_fr_grey", "facing": "b49_fr_grey_dark", "lapels": True,
            "plastron": None, "turnback": "b49_fr_grey_dark", "cuff": "b49_fr_grey_dark", "coat_len": 0.33,
            "buttons": "gold", "boots": "black", "waistcoat": "white", "scope_dir": (0.2, -0.6, 0.6),
            "orders": "red",
            "horse": {"coat": "horse_white", "mane": "horse_grey"},
            "tack": {"cloth": "red", "cloth_trim": "gold"},
            "boss_banner": "b49_fr_blue", "boss_banner2": "white", "boss_banner_style": "standard",
            "boss_emblem": "disc", "boss_emblem_color": "gold", "boss_trim": "gold",
            "glow": "glow_gold", "glow2": "glow_lapis", "boss_ring": "double", "boss_base": "b49_fr_blue_dark",
            "gear": ["b49_telescope", "b49_coat", "b49_orders"]},
    },
}
