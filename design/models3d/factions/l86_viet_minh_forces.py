"""L86 Viet Minh Forces (the war against the French, 1946-54): khaki-green uniforms,
pith helmets and bush hats under foliage, rubber sandals, the red star. Riflemen with
Mosin rifles, sappers stripped down with satchel charges, crouching scouts with carbines,
medics with aid packs, a two-man mortar squad, and a porter wheeling a laden supply
bicycle under a conical leaf hat (the 'steel horses' of Dien Bien Phu)."""
from parts.band_85_100 import uniform

PALETTE_EXTRA = {"b85_vm_khaki": "#7d7a4a", "b85_vm_khaki_dark": "#555231", "b85_vm_leaf": "#4f7d34",
                 "b85_vm_red": "#c8302a"}
SHADE_EXTRA = {"b85_vm_khaki": "b85_vm_khaki_dark", "b85_vm_khaki_dark": "black", "b85_vm_leaf": "tunic_green",
               "b85_vm_red": "red_dark"}
KH = "b85_vm_khaki"
SANDALS = {"boots": None, "feet": "b85_rubber", "shin": "skin_tan"}

FACTION = {
    "id": "viet_minh_forces", "level": 86, "age": 8, "name": "Viet Minh Forces",
    "style": {"skin": "skin_tan", "hair": "hair_black", **uniform(KH), **SANDALS, "badge": "b85_vm_red",
              "helmet_color": "b85_vm_khaki", "webbing": "b85_canvas", "flag": "b85_vm_red"},
    "units": {
        "rifle_infantry": {
            "name": "Rifle Infantry", "role": "Firearms infantry", "pose": "b85_rifle", "helmet": "b85_pith",
            "helmet_net": "b85_vm_leaf", "gun": "mosin", "bayonet": True,
            "gear": ["b85_rifle", "b85_webbing", "b85_pack"], "pack_leaves": "b85_vm_leaf"},
        "sapper_teams": {
            "name": "Sapper Teams", "role": "Engineer", "pose": "b85_lob", "helmet": "band", "band": "b85_vm_khaki_dark",
            "torso": "skin_tan", "torso_hi": "skin_tan", "torso_detail": "muscle", "sleeve": None, "forearm": None,
            "thigh": "b85_vm_khaki_dark", "kilt": "b85_vm_khaki_dark", "strap": "b85_canvas",
            "gear": ["b85_satchel", "b85_webbing"]},
        "rifle_scouts": {
            "name": "Rifle Scouts", "role": "Scout", "pose": "b85_rifle", "crouch": 0.06, "helmet": "b85_boonie",
            "helmet_leaves": "b85_vm_leaf", "gun": "carbine", "pack_leaves": "b85_vm_leaf", "bedroll": False,
            "gear": ["b85_rifle", "b85_pack"]},
        "field_medics": {
            "name": "Field Medics", "role": "Healing support", "pose": "b85_lob", "helmet": "b85_pith",
            "armband": "white", "armband2": "b85_vm_red", "medbag": "b85_canvas",
            "gear": ["b85_aidpack", "b85_medbag", "b85_armband"]},
        "mortar_squads": {
            "name": "Mortar Squads", "role": "Artillery", "type": "b85_team",
            "crew": [{"at": (0.1, 0.0), "pose": "b85_mortar", "kneel": "R", "helmet": "b85_pith",
                      "gear": ["b85_mortar"], "mortar_at": (-0.02, -0.27, 0.0)},
                     {"at": (-0.24, 0.16), "pose": "point", "helmet": "b85_boonie", "helmet_leaves": "b85_vm_leaf",
                      "gear": ["b85_binoculars", "b85_pack"], "bedroll": False, "attack": "command"}]},
        "bicycle_supply_team": {
            "name": "Bicycle Supply Team", "role": "Logistics support", "pose": "b85_bike", "helmet": "b85_nonla",
            "torso": "b85_vm_khaki_dark", "torso_hi": "b85_vm_khaki_dark", "sack": "b85_canvas",
            "gear": ["b85_bicycle", "b85_grenade"], "attack": "throw"},
    },
}
