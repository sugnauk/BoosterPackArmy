"""L70 Imperial Flying Corps (German air service, 1916-18), a front airfield: field guards in
spiked Pickelhauben and field-grey with the Gewehr 98; trench riflemen in the M1916
Stahlhelm with stick grenades and gas-mask tins; an MG 08 on its sled mount with a kneeling
gunner and an ammunition bearer; ground signalmen with flags; Albatros fighters in lozenge
camouflage over varnished plywood, hovering on their props; an anti-aircraft gun on its
pedestal. Boss: the Red Baron in his all-red Fokker triplane, white scarf streaming, with a
crimson glow ring and a pennant on the tail."""
import kit  # noqa: F401

FELDGRAU = {"skin": "skin", "hair": "hair_brown", "torso": "b67_feldgrau1", "torso_detail": "tunic",
            "kilt": "b67_feldgrau1", "skirt_bottom": 0.34, "hem": "b67_feldgrau1_dark", "thigh": "b67_feldgrau1_dark",
            "shin": "b67_feldgrau1_dark", "boots": "black", "sleeve": "b67_feldgrau1", "forearm": "b67_feldgrau1",
            "belt": "black", "buckle": "b67_steel", "helmet": "b67_stahl", "helmet_color": "b67_feldgrau1_dark",
            "gun_style": "bolt", "webbing": "black", "pouch": "black", "flag": "b67_feldgrau1"}

FACTION = {
    "id": "imperial_flying_corps", "level": 70, "age": 7, "name": "Imperial Flying Corps",
    "style": FELDGRAU,
    "units": {
        "german_field_guards": {
            "name": "German Field Guards", "role": "Firearms infantry", "pose": "b67_port", "helmet": "b67_pickel",
            "helmet_color": "b67_pickel_black", "helmet_trim": "b67_brass", "bayonet": True, "attack": "b67_fire",
            "moustache": "hair_brown", "moustache_style": "walrus", "torso_trim": "red",
            "gear": ["b67_rifle", "b67_webbing", "b67_moustache", "b67_buttons", "b67_pack"], "pack": "fur",
            "button_color": "b67_steel"},
        "trench_riflemen": {
            "name": "Trench Riflemen", "role": "Firearms infantry", "pose": "b67_low", "attack": "b67_fire",
            "grenade_color": "b67_feldgrau1_dark", "gasmask": "b67_feldgrau1_dark", "hair": "hair_black",
            "gear": ["b67_rifle", "b67_webbing", "b67_grenades", "b67_gasmask"]},
        "airfield_machine_gunners": {
            "name": "Airfield Machine Gunners", "role": "Machine-gun team", "type": "b67_gun", "gun": "tripod",
            "mg_style": "jacket", "gun_color": "b67_feldgrau1_dark", "jacket": "b67_feldgrau1_dark", "mg_height": 0.27,
            "crew": [{"at": (0.0, 0.34), "spec": {"pose": "b67_mg_kneel", "attack": "b67_grip",
                                                  "helmet": "b67_side", "helmet_color": "b67_feldgrau1",
                                                  "badge": "red"}},
                     {"at": (0.34, 0.24), "heading": 15,
                      "spec": {"pose": "b67_loader", "attack": "b67_lanyard", "box_color": "b67_feldgrau1_dark",
                               "gear": ["b67_ammo_box", "b67_gasmask"]}}]},
        "ground_signalmen": {
            "name": "Ground Signalmen", "role": "Signal support", "pose": "b67_flags", "helmet": "b67_side",
            "helmet_color": "b67_feldgrau1", "badge": "red", "hair_under": True, "flag": "red", "flag2": "white",
            "flag_inner": "black", "gear": ["b67_flags", "b67_buttons"], "button_color": "b67_steel"},
        "fighter_pilots": {
            "name": "Fighter Pilots", "role": "Aircraft", "type": "b67_plane", "plane": "biplane",
            "body": "b67_dunkelgelb", "wing": "b67_lozenge", "body2": "b67_sky_duck", "accent": "b67_feldgrau1",
            "wingtip": "b67_lozenge", "rudder": "white", "marking": "cross", "tail_mark": "cross",
            "spinner": "b67_brit_green", "pilot": {"scarf": "b67_canvas"}},
        "anti_aircraft_crew": {
            "name": "Anti-Aircraft Crew", "role": "Air defence", "type": "b67_gun", "gun": "flak",
            "gun_color": "b67_feldgrau1_dark",
            "crew": [{"at": (0.36, 0.2), "heading": 20,
                      "spec": {"pose": "b67_gunner", "attack": "b67_lanyard", "gear": ["b67_moustache"],
                               "moustache": "hair_brown"}}]},
        "the_red_baron": {
            "name": "The Red Baron", "role": "Featured boss", "boss": True, "type": "b67_plane",
            "plane": "triplane", "scale": 1.3, "body": "b67_baron_red", "wing": "b67_baron_red",
            "body2": "b67_baron_red_dark", "accent": "b67_baron_red", "wingtip": "b67_baron_red_dark",
            "rudder": "white", "marking": "cross", "tail_mark": "cross", "spinner": "b67_baron_red",
            "pilot": {"scarf": "white", "hair": "hair_brown"},
            "boss_banner": "b67_baron_red", "boss_banner2": "white", "boss_banner_style": "pennant",
            "boss_emblem": "cross", "boss_emblem_color": "black", "boss_trim": "white",
            "glow": "glow_crimson", "glow2": "glow_red", "boss_ring": "spiked", "boss_base": "b67_baron_red_dark"},
    },
}
