"""Title backdrops: one low-poly scene per age, a dense huddle of troops glaring into the camera at dusk, banners up,
fires and smoke behind. The hub shows one at random and changes it every 15 minutes (UIKit.key_art_backdrop); the old
pixel key art (tools/gen_key_art.py) stays as the fallback and the web loader's picture.

    python3 tools/gen_title_art.py [era ...]          render + post + export (default: every era in ERAS)
    python3 tools/gen_title_art.py --post-only [era ...]   re-run post and export from existing renders
    python3 tools/gen_title_art.py --preview era      a quick 480x270 render to build/title_art/preview_<era>.png
    python3 tools/gen_title_art.py --sheet            build/title_art/contact.jpg: every exported scene
    python3 tools/gen_title_art.py --live             data/title_scenes.json: the same scenes for the live 3D title
                                                      (scripts/ui/title_live.gd), no rendering
    python3 tools/gen_title_art.py --stills [era ...]  the shipped stills, filmed from the live scene itself (below)
Then `godot --headless --import`.

The stills the game ships come from --stills: Godot (under xvfb, the web build's Compatibility renderer) builds each
age's live title scene from data/title_scenes.json (tools/title_stills.tscn) and films its first frame, the first shot
of the camera loop at the start of its clock, which is where the live title starts. The live scene fades in over that
very picture, so the change is hard to see. The Blender renders below are the layout's source (and --live's); a Blender
export is overwritten by the next --stills.

Pipeline: the scene is a job for tools/battle_art/render_scene.py (Blender as a Python module, Cycles on the CPU, 2
threads, niced; about 3-4 minutes a scene, a third of it loading the ~130 models). The troops are the models in
design/models3d/out (player troops mixed with that age's enemy armies), posed by a frame of their Attack clip as in
tools/battle_art/standard_poses.py: the back ranks at the frame where their weapon is highest (found once per model by
a scan, cached in build/title_art/raise.json), the front rank square on to the camera. Big troops (riders, beasts,
engines, walkers) stand in the back ranks for height. Post (here, reusing tools/battle_art/post.py's noise and smoke)
adds a cloudy sky, smoke plumes and a smoke bank, light fog that spares the fires, embers, bloom, grade and vignette.
Banners keep out of the logo's area (checked from their projected positions; a warning is printed if one strays).
Output: assets/gen/ui/title/<era>.webp, 1280x720, imported as lossy (50-80 KB each). A scene whose front rank frames
wide gets a "cam" override (closer), so the faces still read in the 844x390 phone crop.
"""
import json, math, os, random, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BA = os.path.join(HERE, "battle_art")
M = os.path.join(ROOT, "design", "models3d", "out") + "/"
WORK = os.path.join(ROOT, "build", "title_art")
OUT = os.path.join(ROOT, "assets", "gen", "ui", "title")
W, H = 1280, 720
# the logo's area on the 1280x720 canvas (desktop at 1:1, phone at 2/3 in an 844x390 cover crop): banners stay out
LOGO_BOX = (350, 0, 930, 300)

HUMAN = "humanoid"


def g(*names):
    return list(names)


# ------------------------------------------------------------------ the ages
# front: who stands in the front rank (faces to the camera); back: the ranks behind; big: riders, beasts and engines
# in the back ranks; air: flyers over the host; flags: banner designs (field, charge, kind); sky: render_scene sky;
# clouds: post sky (dark, lit, cover); disc: a moon or sun (u, v, radius, colour); sun: the low backlight's colour;
# far: set pieces on the skyline; fire: the skyline's fire row; post: fog colour, fog strength, grade
ERAS = {
    "stone": {
        "spears": (30, 2.2),
        "front": g("player_age1/club_band", "player_age1/spear_band", "neanderthal_tribe/club_warriors",
                   "neanderthal_tribe/neanderthal_spear_band", "bronze_age_tribe/bronze_age_bruisers", "neanderthal_tribe/hunters"),
        "back": g("player_age1/slingers", "neanderthal_tribe/neanderthal_shaman", "neanderthal_tribe/tribal_drummer",
                  "bronze_age_tribe/primitive_spearmen", "bronze_age_tribe/tribesman", "bronze_age_tribe/bronze_age_shaman"),
        "big": g("neanderthal_tribe/neanderthal_cave_bear", "player_age4/war_mammoth", "player_age4/cave_bear", "bronze_age_tribe/bronze_age_cave_bear"),
        "flags": [((150, 112, 70), (150, 30, 20), "hand"), ((60, 44, 34), (220, 200, 170), "skull"), ((120, 40, 24), (230, 200, 150), "bars")],
        "sky": {"top": [0.04, 0.03, 0.05], "mid": [0.36, 0.08, 0.05], "mid_at": 0.07, "horizon": [0.9, 0.3, 0.08], "hi": 0.3},
        "clouds": ((0.05, 0.03, 0.04), (0.75, 0.25, 0.08), 0.55), "disc": (0.8, 0.2, 46, (0.95, 0.55, 0.35)),
        "sun": [1.0, 0.45, 0.2],
        "far": [{"kind": "trees", "names": ["burnt_tree"], "n": 16, "x": 0, "y": 40, "w": 60, "d": 6, "s": 2.0}],
        "fire": (-60, 60, 52, 40),
        "post": ((0.28, 0.12, 0.08), 0.5, (1.06, 0.95, 0.88)),
    },
    "bronze": {
        "spears": (50, 2.6),
        "front": g("player_age1/spartiate", "player_age1/khopesh_warriors", "player_age1/immortals", "player_age1/myrmidons",
                   "player_age1/shield_bearers", "trojan_army/trojan_shieldbearers", "hittite_empire/hittite_spearmen", "achaean_army/achaean_swordsmen"),
        "back": g("player_age1/composite_bowmen", "player_age1/temple_drummers", "trojan_army/trojan_spearmen", "trojan_army/trojan_signalers",
                  "egyptian_new_kingdom/egyptian_spearmen", "achaean_army/myrmidon_spearmen", "achaean_army/war_standard_bearer", "trojan_army/trojan_royal_guard"),
        "big": g("player_age1/war_chariot", "player_age1/chariot_archers", "player_age1/golden_chariots", "trojan_army/trojan_chariots"),
        "flags": [((170, 40, 24), (240, 200, 90), "sun"), ((30, 70, 110), (240, 200, 90), "bars"), ((90, 30, 70), (230, 200, 140), "sun")],
        "sky": {"top": [0.05, 0.04, 0.07], "mid": [0.45, 0.14, 0.07], "mid_at": 0.07, "horizon": [0.95, 0.42, 0.12], "hi": 0.3},
        "clouds": ((0.07, 0.04, 0.05), (0.85, 0.36, 0.12), 0.5), "disc": None,
        "sun": [1.0, 0.5, 0.22],
        "far": [{"kind": "city", "x": 4, "y": 58, "s": 1.0, "w": 70, "towers": 8, "c": [0.22, 0.17, 0.13], "houses": 0, "roof": [0.15, 0.1, 0.08]}],
        "fire": (-50, 50, 62, 34), "volley": True,
        "post": ((0.3, 0.14, 0.08), 0.5, (1.06, 0.96, 0.88)),
    },
    "classical": {
        "spears": (60, 2.8),
        "front": g("player_age2/hoplite", "player_age2/legionary", "player_age2/praetorian", "player_age2/sacred_band", "roman_republic/legionaries",
                   "macedonian_empire/phalangites", "spartan_army/spartan_hoplites", "player_age2/gallic_warband"),
        "back": g("player_age2/peltast", "player_age2/han_halberdier", "player_age2/cretan_archers", "roman_republic/roman_standard_bearer",
                  "roman_republic/centurions", "spartan_army/spartan_champions", "macedonian_empire/phalangites", "roman_republic/roman_war_drummers"),
        "big": g("player_age2/war_elephant", "player_age2/cataphract", "player_age2/companion", "carthaginian_army/war_elephants"),
        "flags": [((150, 26, 26), (235, 195, 80), "eagle"), ((40, 40, 46), (235, 195, 80), "sun"), ((120, 22, 30), (235, 195, 80), "bars")],
        "sky": {"top": [0.06, 0.06, 0.1], "mid": [0.42, 0.2, 0.14], "mid_at": 0.08, "horizon": [0.95, 0.5, 0.2], "hi": 0.33},
        "clouds": ((0.08, 0.06, 0.08), (0.8, 0.42, 0.2), 0.6), "disc": (0.22, 0.42, 30, (1.0, 0.65, 0.3)),
        "sun": [1.0, 0.55, 0.28],
        "far": [{"kind": "temple", "x": -30, "y": 62, "s": 1.1, "nx": 6, "ny": 3, "c": [0.28, 0.24, 0.22]},
                {"kind": "columns", "x": 30, "y": 56, "n": 7, "sp": 3.0, "h": 7, "broken": 0.5, "c": [0.26, 0.22, 0.2]}],
        "fire": (-55, 55, 66, 30), "volley": True,
        "post": ((0.32, 0.18, 0.12), 0.55, (1.04, 0.96, 0.9)),
    },
    "viking": {
        "cam": {"fit": 0.64, "shift_y": 0.12},   # its shieldmaidens frame wide: closer, so the faces read on phones
        "spears": (40, 2.4),
        "front": g("player_age3/huscarl", "player_age3/berserker", "player_age3/viking_raiders", "player_age3/shieldmaiden", "player_age3/varangian",
                   "viking_kingsguard/shieldwall_warriors", "viking_great_heathen_army/norse_axemen", "viking_kingsguard/berserkers"),
        "back": g("player_age3/fyrd_spear", "player_age3/francisca_throwers", "viking_kingsguard/axe_throwers", "viking_great_heathen_army/shield_warriors",
                  "viking_kingsguard/war_drummers", "viking_kingsguard/norse_skald", "carolingian_empire/mail_spearmen", "player_age3/toxotai"),
        "big": g("player_age3/round_table_knight", "player_age3/frankish_scara", "carolingian_empire/frankish_heavy_cavalry", "player_age4/war_mammoth"),
        "flags": [((30, 30, 34), (190, 30, 24), "raven"), ((160, 30, 24), (230, 210, 170), "raven"), ((40, 60, 90), (230, 210, 170), "bars")],
        "sky": {"top": [0.05, 0.06, 0.09], "mid": [0.3, 0.2, 0.22], "mid_at": 0.08, "horizon": [0.85, 0.42, 0.2], "hi": 0.32},
        "clouds": ((0.06, 0.06, 0.09), (0.6, 0.32, 0.2), 0.7), "disc": (0.16, 0.18, 28, (0.85, 0.85, 0.8)),
        "sun": [1.0, 0.5, 0.3],
        "far": [{"kind": "building", "x": x, "y": 50 + (x % 7), "sx": 9, "sy": 5, "h": 3.5, "c": [0.14, 0.11, 0.1], "roof": [0.1, 0.08, 0.07], "rh": 3}
                for x in (-42, -28, -14, 18, 32, 46)],
        "fire": (-50, 50, 54, 34),
        "post": ((0.24, 0.17, 0.16), 0.55, (1.0, 0.96, 0.95)),
    },
    "myth": {
        "spears": (36, 2.6),
        "front": g("player_age4/scaleguard", "player_age4/spellblade", "player_age4/rune_warden", "orc_warhost/orc_grunts", "the_sorcerer_king/obsidian_guard",
                   "necromancer_legion/skeleton_warriors", "player_age4/fire_mage", "wizard_conclave/warded_spearmen"),
        "back": g("orc_warhost/goblin_spears", "orc_warhost/war_drummers", "the_sorcerer_king/spell_pikes", "player_age4/earth_shaper",
                  "player_age4/frost_weaver", "dragon_brood/dragon_cultists", "player_age4/enchanter", "necromancer_legion/bone_archers"),
        "big": g("orc_warhost/troll_brutes", "giants_of_the_peaks/hill_giants", "player_age4/war_mammoth", "player_age4/cave_bear",
                 "giants_of_the_peaks/mountain_trolls", "elemental_host/magma_giant", "wizard_conclave/arcane_golem"),
        "air": g("player_age4/elder_dragon", "player_age4/drake_rider", "dragon_brood/drakes"),
        "flags": [((40, 20, 60), (120, 230, 200), "sun"), ((20, 20, 24), (200, 40, 30), "skull"), ((90, 20, 20), (240, 190, 80), "raven")],
        "sky": {"top": [0.04, 0.03, 0.08], "mid": [0.3, 0.08, 0.22], "mid_at": 0.08, "horizon": [0.85, 0.3, 0.2], "hi": 0.32},
        "clouds": ((0.05, 0.03, 0.08), (0.7, 0.25, 0.35), 0.6), "disc": (0.78, 0.17, 52, (0.75, 0.95, 0.85)),
        "sun": [0.8, 0.4, 1.0],
        "far": [{"kind": "obelisk", "x": -34, "y": 60, "h": 18, "c": [0.12, 0.1, 0.14], "tip": [0.4, 1.0, 0.8]},
                {"kind": "obelisk", "x": 36, "y": 64, "h": 22, "c": [0.12, 0.1, 0.14], "tip": [0.4, 1.0, 0.8]},
                {"kind": "ziggurat", "x": 0, "y": 80, "s": 1.6, "c": [0.13, 0.1, 0.12]}],
        "fire": (-55, 55, 58, 34),
        "post": ((0.24, 0.12, 0.2), 0.55, (1.0, 0.94, 1.04)),
    },
    "medieval": {
        "spears": (60, 2.8),
        "front": g("player_age5/men_at_arms", "player_age5/feudal_levy", "player_age5/swiss_halberd", "player_age5/hospitallers",
                   "english_medieval_army/men_at_arms", "norman_conquest/norman_swordsmen", "english_medieval_army/english_shieldman", "player_age5/pavisiers"),
        "back": g("player_age5/flemish_pike", "norman_conquest/norman_spearmen", "english_medieval_army/english_medieval_spearmen", "player_age5/longbowman",
                  "norman_conquest/norman_standard_bearer", "norman_conquest/bishops_banner", "crusader_army/sergeant_spearmen", "crusader_army/crusader_footmen"),
        "big": g("player_age5/templar", "crusader_army/crusader_knights", "norman_conquest/norman_heavy_knights", "player_age5/mamluk"),
        "flags": [((150, 24, 20), (232, 190, 70), "cross"), ((32, 52, 120), (232, 190, 70), "chevron"), ((40, 30, 26), (190, 40, 28), "cross")],
        "sky": {"top": [0.05, 0.05, 0.08], "mid": [0.36, 0.12, 0.07], "mid_at": 0.07, "horizon": [0.9, 0.36, 0.12], "hi": 0.32},
        "clouds": ((0.06, 0.05, 0.07), (0.78, 0.3, 0.12), 0.6), "disc": None,
        "sun": [1.0, 0.5, 0.25],
        "far": [{"kind": "city", "x": 8, "y": 64, "s": 0.9, "w": 60, "towers": 7, "c": [0.16, 0.13, 0.12], "houses": 0, "roof": [0.1, 0.08, 0.08]}],
        "fire": (-60, 60, 70, 46), "volley": True,
        "post": ((0.26, 0.11, 0.07), 0.5, (1.06, 0.95, 0.88)),
    },
    "gunpowder": {
        "cam": {"fit": 0.66, "shift_y": 0.12},   # (its musketeers frame wide)
        "spears": (70, 3.4),
        "front": g("player_age6/tercio_pike", "player_age6/arquebusier", "player_age6/janissary", "spanish_conquistadors/sword_and_buckler_men",
                   "tudor_england/billmen", "spanish_conquistadors/arquebusiers", "ottoman_empire/janissaries", "player_age6/privateer"),
        "back": g("spanish_conquistadors/spanish_pikemen", "tudor_england/tudor_pikemen", "player_age6/tercio_pike", "tudor_england/longbowmen",
                  "ottoman_empire/ottoman_war_drummers", "spanish_conquistadors/field_chaplain", "tudor_england/armoury_sergeant", "player_age6/arquebusier"),
        "big": g("player_age6/winged_hussars", "player_age6/conquistador", "player_age6/reiter", "tudor_england/demi_lancers", "player_age6/bombard"),
        "flags": [((225, 215, 195), (170, 30, 30), "saltire"), ((150, 25, 25), (235, 200, 90), "cross"), ((30, 50, 100), (235, 200, 90), "saltire")],
        "sky": {"top": [0.07, 0.07, 0.09], "mid": [0.36, 0.22, 0.18], "mid_at": 0.08, "horizon": [0.88, 0.44, 0.18], "hi": 0.34},
        "clouds": ((0.08, 0.07, 0.08), (0.7, 0.38, 0.2), 0.7), "disc": None,
        "sun": [1.0, 0.52, 0.26],
        "far": [{"kind": "city", "x": -10, "y": 62, "s": 1.0, "w": 64, "towers": 6, "c": [0.18, 0.15, 0.13], "houses": 0, "roof": [0.12, 0.09, 0.08]}],
        "fire": (-55, 55, 66, 30), "smoky": True,
        "post": ((0.3, 0.2, 0.15), 0.6, (1.03, 0.96, 0.9)),
    },
    "napoleonic": {
        "front": g("player_age7/line_infantry", "player_age7/grenadier", "player_age7/old_guard", "french_grande_armee/imperial_guard",
                   "french_grande_armee/imperial_guard_grenadier", "player_age7/voltigeurs", "player_age7/highlanders"),
        "back": g("french_grande_armee/voltigeurs", "player_age7/line_infantry", "player_age7/minutemen", "player_age7/green_rifle",
                  "player_age7/sapper", "french_grande_armee/artillery_drummers", "prussian_army/grenadiers"),
        "big": g("player_age7/hussar", "player_age7/cuirassier", "french_grande_armee/cuirassiers", "player_age7/cossacks", "player_age7/field_battery"),
        "flags": [((222, 214, 196), (150, 26, 26), "eagle"), ((28, 44, 110), (230, 186, 60), "eagle"), ((150, 26, 26), (230, 186, 60), "eagle")],
        "sky": {"top": [0.06, 0.06, 0.09], "mid": [0.4, 0.22, 0.15], "mid_at": 0.07, "horizon": [0.92, 0.45, 0.18], "hi": 0.34},
        "clouds": ((0.07, 0.06, 0.08), (0.75, 0.38, 0.18), 0.65), "disc": None,
        "sun": [1.0, 0.5, 0.25],
        "far": [{"kind": "building", "x": 28, "y": 52, "sx": 14, "sy": 8, "h": 6, "c": [0.2, 0.17, 0.15], "roof": [0.15, 0.12, 0.1]},
                {"kind": "building", "x": -36, "y": 58, "sx": 10, "sy": 7, "h": 5, "c": [0.2, 0.17, 0.15], "roof": [0.15, 0.12, 0.1]},
                {"kind": "field", "x": -30, "y": 50, "w": 26, "d": 4, "n": 120, "c": [0.16, 0.16, 0.2], "banners": [0.5, 0.12, 0.12]}],
        "fire": (-50, 50, 56, 26), "smoky": True,
        "post": ((0.3, 0.19, 0.15), 0.55, (1.02, 0.96, 0.92)),
    },
    "worldwar": {
        "cam": {"fit": 0.6, "shift_y": 0.12},
        "front": g("player_age8/rifle_squad", "player_age8/stormtroopers", "player_age8/commandos", "player_age8/combat_engineers",
                   "allied_landing_forces/landing_infantry", "british_expeditionary_force/rifle_sections", "western_front_trenches/bayonet_assault_troops"),
        "back": g("player_age8/flamethrower", "player_age8/field_medic", "british_expeditionary_force/bayonet_infantry", "eastern_front_assault/rifle_squads",
                  "allied_supreme_headquarters/allied_riflemen", "western_front_trenches/trench_infantry", "allied_landing_forces/combat_engineers"),
        "big": g("player_age8/medium_tank", "player_age8/heavy_tank", "allied_landing_forces/sherman_tanks", "player_age8/howitzer"),
        "air": g("player_age8/dive_bombers"),
        "flags": [((70, 80, 50), (230, 220, 190), "star"), ((140, 30, 30), (230, 220, 190), "star"), ((40, 50, 80), (230, 220, 190), "bars")],
        "sky": {"top": [0.07, 0.07, 0.08], "mid": [0.3, 0.22, 0.2], "mid_at": 0.08, "horizon": [0.8, 0.42, 0.2], "hi": 0.34},
        "clouds": ((0.08, 0.08, 0.09), (0.62, 0.34, 0.2), 0.8), "disc": None,
        "sun": [1.0, 0.5, 0.28],
        "far": [{"kind": "building", "x": x, "y": 48 + (x * 3) % 11, "sx": 7, "sy": 7, "h": 4 + (x * 7) % 9, "c": [0.16, 0.15, 0.14]}
                for x in (-46, -34, -22, -10, 14, 26, 38, 50)] + [{"kind": "rubble", "x": 0, "y": 30, "w": 30, "d": 6, "n": 40, "s": 2.0}],
        "fire": (-55, 55, 52, 30), "smoky": True,
        "post": ((0.26, 0.2, 0.17), 0.6, (1.0, 0.96, 0.93)),
    },
    "future": {
        "cam": {"fit": 0.66, "shift_y": 0.12},
        "front": g("player_age10/exo_trooper", "player_age10/plasma_riflemen", "player_age10/phase_knights", "player_age10/psi_templar",
                   "void_marine_chapter/void_marines", "solar_empire/plasma_knights", "player_age10/shield_automata"),
        "back": g("player_age10/jump_troopers", "player_age10/nanite_engineers", "void_marine_chapter/assault_marines", "void_marine_chapter/heavy_gunners",
                  "solar_empire/solar_shock_troops", "interstellar_expedition/space_marines", "galactic_machine_empire/autonomous_legions"),
        "big": g("player_age10/strider_mech", "player_age10/titan_walker", "player_age10/railspear", "void_marine_chapter/dreadnought"),
        "air": g("player_age10/strike_drones", "player_age10/hover_skimmer"),
        "flags": [((20, 24, 34), (90, 220, 255), "chevron"), ((60, 16, 20), (255, 120, 60), "chevron"), ((24, 28, 40), (230, 230, 240), "star")],
        "sky": {"top": [0.03, 0.04, 0.08], "mid": [0.12, 0.14, 0.3], "mid_at": 0.08, "horizon": [0.6, 0.3, 0.5], "hi": 0.32},
        "clouds": ((0.04, 0.05, 0.09), (0.45, 0.3, 0.6), 0.6), "disc": (0.75, 0.2, 70, (0.7, 0.75, 0.95)),
        "sun": [0.6, 0.7, 1.0],
        "far": [{"kind": "building", "x": x, "y": 70 + (x * 5) % 13, "sx": 6, "sy": 6, "h": 14 + (x * 7) % 22, "c": [0.1, 0.11, 0.14]}
                for x in (-60, -44, -30, -16, 12, 26, 40, 56)],
        "fire": (-50, 50, 60, 28),
        "post": ((0.16, 0.14, 0.24), 0.6, (0.98, 0.98, 1.06)),
    },
}
# not rendered by default (11 ages would be one more than the brief); kept for a later pass
EXTRA = {
    "modern": {
        "front": g("player_age9/riflemen", "player_age9/special_forces", "player_age9/shield_squad", "player_age9/guerrilla",
                   "iraqi_high_command/republican_guard_infantry", "korean_peoples_army/assault_infantry"),
        "back": g("player_age9/sniper", "player_age9/combat_medics", "player_age9/mine_engineers", "iraqi_republican_guard/infantry_sections"),
        "big": g("player_age9/mbt", "player_age9/mech_infantry", "player_age9/mlrs"),
        "air": g("player_age9/attack_helicopter"),
        "flags": [((60, 70, 50), (230, 220, 190), "star")],
        "sky": ERAS["worldwar"]["sky"], "clouds": ERAS["worldwar"]["clouds"], "disc": None, "sun": [1.0, 0.5, 0.28],
        "far": ERAS["worldwar"]["far"], "fire": (-55, 55, 52, 30), "smoky": True, "post": ERAS["worldwar"]["post"],
    },
}
ALL = dict(ERAS, **EXTRA)


# ------------------------------------------------------------------ the pose scan (which Attack frame raises the weapon highest)
def scan_worker(glbs, out):
    """(runs inside Blender) For each model: the clip (Attack or Idle) and frame with the highest point (a weapon held
    up, where it has one; a thrusting attack never lifts it, so its Idle may), and that height."""
    import bpy
    res = {}
    for gl in glbs:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=M + gl + ".glb")
        sc = bpy.context.scene
        arm = next((o for o in bpy.data.objects if o.type == "ARMATURE" and o.animation_data), None)
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Ico")]
        acts = {}
        if arm:
            for t in arm.animation_data.nla_tracks:
                for st in t.strips:
                    if st.action and st.action.name.split(".")[0] in ("Attack", "Idle"):
                        acts[st.action.name.split(".")[0]] = st.action
        best = ["Attack", 7, -1.0]
        if acts and meshes:
            ad = arm.animation_data
            while ad.nla_tracks:
                ad.nla_tracks.remove(ad.nla_tracks[0])
            ad.action = None
            for clip in ("Attack", "Idle"):        # Attack first: an Idle must beat it clearly
                if clip not in acts:
                    continue
                tr = ad.nla_tracks.new()
                st = tr.strips.new(clip, 100, acts[clip])     # as render_scene.py poses it (an NLA strip)
                st.extrapolation = "HOLD"
                f0, f1 = acts[clip].frame_range
                for f in range(0, min(25, int(f1 - f0) + 1)):
                    sc.frame_set(100 + f)
                    dg = bpy.context.evaluated_depsgraph_get()
                    top = -9.0
                    for o in meshes:
                        oe = o.evaluated_get(dg)
                        me = oe.to_mesh()
                        if len(me.vertices):
                            top = max(top, max((oe.matrix_world @ v.co).z for v in me.vertices))
                        oe.to_mesh_clear()
                    if top > best[2] + (0.02 if clip == "Attack" else 0.06):
                        best = [clip, f, round(top, 3)]
                ad.nla_tracks.remove(tr)
        res[gl] = best
    json.dump(res, open(out, "w"))


def raise_frames(glbs):
    path = os.path.join(WORK, "raise.json")
    have = json.load(open(path)) if os.path.exists(path) else {}
    todo = sorted({x for x in glbs if x not in have})
    if todo:
        tmp = os.path.join(WORK, "raise_new.json")
        t = time.time()
        r = subprocess.run(["nice", "-n", "15", sys.executable, __file__, "--scan-worker", tmp] + todo, capture_output=True, text=True)
        if not os.path.exists(tmp):
            print("scan FAIL", (r.stdout + r.stderr)[-1500:])
            sys.exit(1)
        have.update(json.load(open(tmp)))
        os.remove(tmp)
        json.dump(have, open(path, "w"), indent=0, sort_keys=True)
        print("scanned %d models in %.0fs" % (len(todo), time.time() - t), flush=True)
    return have


# ------------------------------------------------------------------ banners
def banner_png(path, field, charge, kind):
    from PIL import Image, ImageDraw
    w, h = 240, 160
    im = Image.new("RGBA", (w, h), tuple(field) + (255,))
    d = ImageDraw.Draw(im)
    c = tuple(charge)
    if kind == "cross":
        d.rectangle([w * 0.36, 0, w * 0.5, h], fill=c)
        d.rectangle([0, h * 0.42, w, h * 0.58], fill=c)
    elif kind == "saltire":
        d.line([(0, 0), (w, h)], fill=c, width=26)
        d.line([(0, h), (w, 0)], fill=c, width=26)
    elif kind == "chevron":
        d.polygon([(0, h), (w / 2, h * 0.25), (w, h), (w, h * 0.75), (w / 2, 0), (0, h * 0.75)], fill=c)
    elif kind == "bars":
        for i in range(3):
            d.rectangle([w * (0.15 + i * 0.27), h * 0.15, w * (0.27 + i * 0.27), h * 0.85], fill=c)
    elif kind in ("eagle", "sun"):
        d.ellipse([w * 0.34, h * 0.2, w * 0.66, h * 0.8], outline=c, width=12)
        d.polygon([(w * 0.5, h * 0.3), (w * 0.59, h * 0.5), (w * 0.5, h * 0.7), (w * 0.41, h * 0.5)], fill=c)
        if kind == "sun":
            for k in range(12):
                a = k * math.pi / 6
                d.line([(w / 2 + math.cos(a) * 54, h / 2 + math.sin(a) * 54), (w / 2 + math.cos(a) * 72, h / 2 + math.sin(a) * 72)], fill=c, width=8)
    elif kind == "raven":
        d.polygon([(w * 0.2, h * 0.5), (w * 0.45, h * 0.3), (w * 0.62, h * 0.38), (w * 0.8, h * 0.25), (w * 0.7, h * 0.5),
                   (w * 0.6, h * 0.62), (w * 0.4, h * 0.6)], fill=c)
    elif kind == "hand":
        d.ellipse([w * 0.38, h * 0.38, w * 0.62, h * 0.78], fill=c)
        for i in range(4):
            d.rectangle([w * (0.39 + i * 0.06), h * 0.14, w * (0.43 + i * 0.06), h * 0.5], fill=c)
        d.rectangle([w * 0.3, h * 0.44, w * 0.4, h * 0.56], fill=c)
    elif kind == "skull":
        d.ellipse([w * 0.36, h * 0.18, w * 0.64, h * 0.62], fill=c)
        d.rectangle([w * 0.42, h * 0.55, w * 0.58, h * 0.75], fill=c)
        d.ellipse([w * 0.41, h * 0.34, w * 0.48, h * 0.44], fill=tuple(field))
        d.ellipse([w * 0.52, h * 0.34, w * 0.59, h * 0.44], fill=tuple(field))
    elif kind == "star":
        pts = [(w / 2 + math.cos(-math.pi / 2 + k * math.pi / 5) * (48 if k % 2 == 0 else 20),
                h / 2 + math.sin(-math.pi / 2 + k * math.pi / 5) * (48 if k % 2 == 0 else 20)) for k in range(10)]
        d.polygon(pts, fill=c)
    d.rectangle([0, 0, w - 1, h - 1], outline=tuple(int(v * 0.5) for v in field), width=6)
    r = random.Random(sum(field) * 7 + len(kind))
    for y in range(0, h, 12):  # a ragged, battle-worn fly edge
        d.polygon([(w, y), (w - r.randint(6, 30), y + 6), (w, y + 12)], fill=(0, 0, 0, 0))
    im.save(path)
    return path


# ------------------------------------------------------------------ the scene
CAM = {"az": 0, "el": 1.0, "lens": 28, "fit": 0.5, "fitx": 3.0, "target_z": 0.8, "shift_y": 0.15, "fstop": 4.0}


def cam(eid):
    """The still's camera: the front rank's height fills `fit` of the picture (TitleLive.first_shot films the same)."""
    return dict(CAM, **ALL[eid].get("cam", {}))


def scene(eid, preview=False):
    E = ALL[eid]
    r = random.Random(hash(eid) % 10007 if False else sum(map(ord, eid)) * 31)
    glbs = E["front"] + E["back"] + E["big"] + E.get("air", [])
    RA = raise_frames(glbs)
    os.makedirs(os.path.join(WORK, "s"), exist_ok=True)
    flags = [banner_png(os.path.join(WORK, "s", "ban_%s%d.png" % (eid, i)), f, c, k) for i, (f, c, k) in enumerate(E["flags"])]
    rows, front_w, grow, sp, rise = 7, 7.0, 1.0, 0.7, 0.16
    units, pieces, probes = [], [], []
    for row in range(rows):
        y = row * 0.95 + r.uniform(-0.1, 0.1)
        half = (front_w + row * grow * 2) / 2
        n = int(2 * half / sp)
        i = 0
        while i < n:
            x = -half + (i + 0.5) * (2 * half / n) + r.uniform(-0.18, 0.18)
            yy = y + (r.uniform(-0.12, 0.12) if row == 0 else r.uniform(-0.3, 0.3))
            z = rise * max(0.0, yy) ** 1.25 + r.uniform(-0.05, 0.12)
            big = row >= 3 and E["big"] and r.random() < 0.22
            if row == 0:
                gl = r.choice(E["front"])
                if r.random() < 0.5:
                    act, frame = "Idle", r.randint(0, 20)
                else:
                    act, frame = RA[gl][0], RA[gl][1]
                rot = r.uniform(-6, 6) - x * 1.5          # square on to the camera, a touch inward
                s = r.uniform(0.95, 1.12)
            else:
                gl = r.choice(E["big"]) if big else r.choice(E["front"] + E["back"] + E["back"])
                if r.random() < 0.8:
                    act, frame = RA[gl][0], RA[gl][1]
                else:
                    act, frame = "Attack", 7
                rot = r.uniform(-18, 18) - x * 1.2
                s = r.uniform(0.95, 1.15) if big else r.uniform(0.86, 1.16)
            units.append({"glb": M + gl + ".glb", "x": round(x, 2), "y": round(yy + (0.4 if big else 0), 2), "z": round(z, 2),
                          "rot": round(rot, 1), "action": act, "frame": frame, "scale": round(s, 3),
                          # the camera frames the front rank by its men, not by a long pike or halberd
                          "hero": row == 0 and RA[gl][2] < 1.45})
            i += 2 if big else 1
    for k, gl in enumerate(E.get("air", [])):
        for j in range(2):
            ax = (-1 if (k + j) % 2 else 1) * r.uniform(5.5, 9.5)
            units.append({"glb": M + gl + ".glb", "x": round(ax, 2), "y": round(r.uniform(8, 11), 2), "z": round(r.uniform(3.2, 4.6), 2),
                          "rot": round(r.uniform(-30, 30) + (20 if ax < 0 else -20), 1), "action": "Attack", "frame": 7,
                          "scale": round(r.uniform(1.0, 1.4), 2), "hero": False})
    # banners: in the outer thirds only (the logo sits over the middle of the sky)
    nb = 5
    for k in range(nb):
        side = -1 if k % 2 == 0 else 1
        row = 2 + (k * 7) % 4
        by = row * 0.95 + r.uniform(-0.2, 0.2)
        half = (front_w + row * grow * 2) / 2
        bx = side * half * r.uniform(0.55, 0.92)
        bz = rise * by ** 1.25
        s = r.uniform(0.5, 0.6)
        pieces.append({"kind": "flag", "x": round(bx, 2), "y": round(by, 2), "z": round(bz, 2), "s": round(s, 2), "pole": 5.2, "w": 2.2, "h": 1.5,
                       "rot": round(r.uniform(165, 195), 1), "phase": round(r.uniform(0, 6), 2), "image": flags[k % len(flags)]})
        for dx in (0.0, -2.2 * s):          # the pole top and the far end of the cloth
            probes.append({"x": bx + dx, "y": by, "z": bz + 5.2 * s, "r": 0.1, "probe": True})
    x0, x1, fy, fh = E["fire"]
    pieces += E["far"] + [
        {"kind": "flames", "x0": x0, "x1": x1, "y": fy, "z": 0, "n": int((x1 - x0) / 2.4), "h": fh * 0.25, "r": 2.6, "emit": 1.0, "energy": 0},
        {"kind": "fire", "x": -14, "y": 22, "s": 1.6, "emit": 3.0}, {"kind": "fire", "x": 15, "y": 26, "s": 1.8, "emit": 3.0},
        {"kind": "field", "x": 0, "y": 34, "w": 40, "d": 5, "n": 160, "c": [0.12, 0.1, 0.1]}]
    if E.get("spears"):          # a forest of upright spears and pikes over the back ranks (two blocks, two slants)
        n, ln = E["spears"]
        for k, dx in enumerate((-0.12, 0.1)):
            pieces.append({"kind": "volley", "x": 0, "y": 4.6 + k * 0.8, "z": 1.5 + ln / 2, "w": 10, "d": 1.4, "h": 0.35, "n": n // 2,
                           "dir": [dx, -0.05, 1], "len": ln, "t": 0.03, "c": [0.22, 0.16, 0.1]})
    if E.get("volley"):
        pieces.append({"kind": "volley", "x": 0, "y": 16, "z": 9, "w": 16, "d": 4, "h": 3, "n": 40, "dir": [-0.6, -0.3, -0.5], "len": 1.2, "t": 0.03,
                       "glow": [1.0, 0.5, 0.15]})
    smoke = [{"x": -14, "y": 22, "r": 7, "c": [0.5, 0.42, 0.38]}, {"x": 15, "y": 26, "r": 7, "c": [0.5, 0.42, 0.38]}]
    for k in range(5 if E.get("smoky") else 4):
        smoke.append({"x": x0 + (x1 - x0) * (k + 0.5) / (5 if E.get("smoky") else 4), "y": fy, "r": 10, "c": [0.46, 0.38, 0.34], "drift": 0.5})
    j = {
        "units": units, "pieces": pieces,
        "hills": [{"x": -70, "y": 140, "r": 70, "h": 22, "c": [0.12, 0.09, 0.09]}, {"x": 80, "y": 160, "r": 80, "h": 28, "c": [0.11, 0.09, 0.09]}],
        "ground": {"c": [0.2, 0.15, 0.12], "c2": [0.12, 0.09, 0.08], "scale": 0.4}, "sky": E["sky"],
        # the low sun behind the host (a hard rim on every helmet), a cold dim fill from the front
        "suns": [{"az": 170, "el": 8, "energy": 3.5, "color": E["sun"]}, {"az": -20, "el": 25, "energy": 0.35, "color": [0.6, 0.7, 1.0]}],
        "ambient": [0.32, 0.3, 0.38, 0.35],
        # campfires out of shot in front: warm firelight from below on the front rank's faces
        "points": [{"x": -3.5, "y": -3.2, "z": 0.4, "energy": 300, "color": [1.0, 0.5, 0.2], "size": 0.6},
                   {"x": 3.8, "y": -3.0, "z": 0.4, "energy": 280, "color": [1.0, 0.48, 0.18], "size": 0.6},
                   {"x": 0.2, "y": -4.5, "z": 1.6, "energy": 120, "color": [1.0, 0.6, 0.35], "size": 1.0}],
        "smoke": smoke + probes,
        "cam": cam(eid),
        "maxd": 160.0, "cut": False, "threads": 2, "seed": 7,
        "w": W, "h": H, "samples": 28,
        "out": os.path.join(WORK, "s", eid),
    }
    if preview:
        j.update(w=480, h=270, samples=8, out=os.path.join(WORK, "s", "preview_" + eid))
    return j


def render(eid, preview=False):
    j = scene(eid, preview)
    p = j["out"] + ".json"
    json.dump(j, open(p, "w"), indent=0)
    t = time.time()
    r = subprocess.run(["nice", "-n", "15", sys.executable, os.path.join(BA, "render_scene.py"), p], capture_output=True, text=True)
    open(j["out"] + "_log.txt", "w").write(r.stdout + r.stderr)
    ok = "DONE" in r.stdout
    print(eid, "render", "ok %.0fs" % (time.time() - t) if ok else "FAIL " + (r.stdout + r.stderr)[-2000:], flush=True)
    return ok, j["out"]


# ------------------------------------------------------------------ the live title (scripts/ui/title_live.gd)
LIVE = os.path.join(ROOT, "data", "title_scenes.json")
# each age's era of the game's prop kit (BattleEra.ERAS): its banners and fires
PROP_ERA = {"stone": "campfire", "bronze": "troy", "classical": "rome", "viking": "camelot", "myth": "camelot",
            "medieval": "camelot", "gunpowder": "tudor", "napoleonic": "napoleon", "worldwar": "artdeco", "future": "future",
            "modern": "coldwar"}
CLIP = {"Idle": 0, "Walk": 1, "Attack": 2}


def gd(x, y, z):
    """Blender (x right, y away, z up) -> Godot (x right, y up, -z away)."""
    return [round(x, 2), round(z, 2), round(-y, 2)]


def far_boxes(f, r):
    """A skyline set piece as dark boxes [x, y, z, sx, sy, sz] (Godot, centred) and props [name, x, y, z, s]."""
    B, P = [], []
    k = f["kind"]
    if k == "trees":
        for _ in range(f["n"]):
            P.append(["burnt_tree"] + gd(f["x"] + r.uniform(-f["w"] / 2, f["w"] / 2), f["y"] + r.uniform(-f["d"] / 2, f["d"] / 2), 0)
                     + [round(f["s"] * r.uniform(1.4, 2.4), 2)])
    elif k == "city":
        s, w = f["s"], f["w"]
        B.append(gd(f["x"], f["y"], 2.5 * s) + [w, 5 * s, 2 * s])
        for i in range(f["towers"]):
            h = r.uniform(8, 14) * s
            B.append(gd(f["x"] - w / 2 + w * (i + 0.5) / f["towers"], f["y"], h / 2) + [3 * s, h, 3 * s])
    elif k == "building":
        h = f["h"]
        B.append(gd(f["x"], f["y"], h / 2) + [f["sx"], h, f["sy"]])
        if f.get("rh"):
            B.append(gd(f["x"], f["y"], h + f["rh"] / 2) + [f["sx"] * 0.55, f["rh"], f["sy"] * 0.8])
    elif k == "temple":
        s = f["s"]
        w = f["nx"] * 3 * s
        B.append(gd(f["x"], f["y"], 0.6 * s) + [w + 2 * s, 1.2 * s, f["ny"] * 3 * s])
        for i in range(f["nx"]):
            B.append(gd(f["x"] - w / 2 + (i + 0.5) * w / f["nx"], f["y"], 1.2 * s + 3.5 * s) + [0.9 * s, 7 * s, 0.9 * s])
        B.append(gd(f["x"], f["y"], 8.7 * s + 0.6 * s) + [w + 2 * s, 1.2 * s, f["ny"] * 3 * s])
    elif k == "columns":
        for i in range(f["n"]):
            h = f["h"] * (r.uniform(0.35, 0.8) if r.random() < f.get("broken", 0) else 1.0)
            B.append(gd(f["x"] + (i - f["n"] / 2) * f["sp"], f["y"], h / 2) + [1.0, h, 1.0])
    elif k == "obelisk":
        B.append(gd(f["x"], f["y"], f["h"] / 2) + [2.0, f["h"], 2.0])
    elif k == "ziggurat":
        s = f["s"]
        for i in range(4):
            B.append(gd(f["x"], f["y"], (i + 0.5) * 3 * s) + [(16 - i * 3.6) * s, 3 * s, (16 - i * 3.6) * s])
    return B, P


def live():
    out = {}
    for eid in ERAS:
        E = ALL[eid]
        j = scene(eid)
        r = random.Random(sum(map(ord, eid)) * 53)
        U = []
        for u in j["units"]:
            key = u["glb"][len(M):-4]
            U.append([key] + gd(u["x"], u["y"], u["z"]) + [round(math.radians(u["rot"]), 3), u["scale"], CLIP[u["action"]], u["frame"]])
        S = {"units": U, "flags": [], "spears": [], "boxes": [], "props": [], "fires": [], "smoke": []}
        for i, pc in enumerate(x for x in j["pieces"] if x["kind"] == "flag"):
            f = E["flags"][i % len(E["flags"])][0]
            S["flags"].append(gd(pc["x"], pc["y"], pc["z"]) + [round(math.radians(pc["rot"]), 3), round(pc["s"] * 1.65, 2)]
                              + [round(c / 255, 3) for c in f])
        for pc in j["pieces"]:
            if pc["kind"] == "volley" and not pc.get("glow"):
                S["spears"].append(gd(pc["x"], pc["y"], pc["z"]) + [pc["w"], pc["d"], pc["h"], pc["n"]] + pc["dir"] + [pc["len"]])
        for f in E["far"]:
            b, p = far_boxes(f, r)
            S["boxes"] += b
            S["props"] += p
        x0, x1, fy, fh = E["fire"]
        n = int((x1 - x0) / 4.0)
        for i in range(n):           # the skyline's fire row, then the two near fires
            S["fires"].append(gd(x0 + (x1 - x0) * (i + r.uniform(0.2, 0.8)) / n, fy + r.uniform(-4, 4), 0) + [round(fh * 0.1 * r.uniform(0.6, 1.2), 2)])
        S["fires"] += [gd(-14, 22, 0) + [1.5], gd(15, 26, 0) + [1.7]]
        S["smoke"] = [gd(m["x"], m["y"], 0) + [m["r"]] for m in j["smoke"] if not m.get("probe")]
        S["hills"] = [gd(h["x"], h["y"], 0) + [h["r"], h["h"]] for h in j["hills"]]
        S["sky"] = {k: E["sky"][k] for k in ("top", "mid", "horizon")}
        S["clouds"] = [list(E["clouds"][0]), list(E["clouds"][1]), E["clouds"][2]]
        S["disc"] = list(E["disc"][:3]) + [list(E["disc"][3])] if E.get("disc") else None
        S["sun"] = E["sun"]
        S["fog"] = [list(E["post"][0]), E["post"][1]]
        S["ground"] = j["ground"]["c"]
        S["era"] = PROP_ERA[eid]
        S["smoky"] = bool(E.get("smoky"))
        S["cam"] = {"fit": cam(eid)["fit"]}
        out[eid] = S
    json.dump(out, open(LIVE, "w"), separators=(",", ":"))
    print(LIVE, os.path.getsize(LIVE) // 1024, "KB")


# ------------------------------------------------------------------ post
def post(eid, base):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    sys.path.insert(0, BA)
    import post as P
    E = ALL[eid]
    raw = np.asarray(Image.open(base + ".png").convert("RGB")).astype(np.float32) / 255
    z = np.asarray(Image.open(base + "_z.png").convert("L")).astype(np.float32) / 255
    h, w = z.shape
    rng = np.random.default_rng(sum(map(ord, eid)))
    sky = (z > min(0.985, z.max() - 0.006)).astype(np.float32)   # (8-bit through AgX: the sky dithers over two levels)
    skys = np.asarray(Image.fromarray((sky * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255
    out = raw.copy()
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    u = np.ones((h, 1)) * np.linspace(0, 1, w)[None, :]
    # the horizon: the lowest sky row, column by column (smoothed)
    hor = np.array([np.nonzero(sky[:, x])[0].max() if sky[:, x].any() else h * 0.5 for x in range(w)], np.float32)
    hor = np.convolve(np.pad(hor, 40, mode="edge"), np.ones(81) / 81, mode="valid")[None, :] / h
    # a moon or sun behind the clouds
    if E.get("disc"):
        du, dv, rad, dc = E["disc"]
        rad = rad * w / W
        dd = np.sqrt(((u - du) * w) ** 2 + ((v - dv) * h) ** 2)
        disc = np.clip((rad - dd) / 2.0, 0, 1)
        glow = np.exp(-np.clip(dd - rad, 0, None) / (rad * 1.4)) * 0.35
        out = out + (np.array(dc) * disc[..., None] * 0.9 + np.array(dc) * glow[..., None]) * skys[..., None] * (1 - disc[..., None] * 0.4)
    # clouds: horizontal streaks, dark above, lit by the fires and the low sun underneath
    cd, cl, cover = E["clouds"]
    n1 = P.fbm(rng, w, h, octaves=((5, 20), (11, 30), (24, 40)), w=(0.55, 0.3, 0.15))
    n2 = P.fbm(rng, w, h, octaves=((8, 10), (20, 22)), w=(0.6, 0.4))
    a = np.clip((n1 - (0.62 - cover * 0.25)) * 3.2, 0, 1) * (0.55 + 0.45 * np.clip(1 - v / np.maximum(hor, 0.2), 0, 1))
    lit = np.clip(1 - (hor - v) / 0.6, 0, 1) ** 1.4 * (0.45 + 0.55 * n2)
    rim = np.clip((n1 - (0.7 - cover * 0.25)) * 6, 0, 1) * 0.35       # brighter billows on the cloud tops
    ccol = np.array(cd) * (1 - lit[..., None]) + np.array(cl) * lit[..., None] + np.array(cl) * (rim * lit)[..., None]
    out = out * (1 - (a * skys)[..., None] * 0.92) + ccol * (a * skys)[..., None] * 0.92
    # fires stay fire through the haze
    r_, g_, b_ = raw[..., 0], raw[..., 1], raw[..., 2]
    hot = np.clip((r_ - np.maximum(g_ * 0.8, b_ * 2.0) - 0.1) * 4, 0, 1) * np.clip(r_ * 2 - 0.4, 0, 1) * (1 - sky)
    fog_c, fog_d, grade = E["post"]
    f = (1 - np.exp(-(z ** 1.25) * fog_d * 1.1)) * (1 - sky) * 0.9
    out = out * (1 - f[..., None]) + np.array(fog_c) * f[..., None]
    # a smoke bank along the horizon, fire-lit from below
    band = np.exp(-((v - hor + 0.02) / 0.07) ** 2) * np.clip(z * 2.5 - 0.6, 0, 1)
    sb = np.clip(P.fbm(rng, w, h, octaves=((6, 10), (16, 26)), w=(0.6, 0.4)) * 1.4 - 0.25, 0, 1) * band * (0.85 if E.get("smoky") else 0.6)
    scol = np.array(fog_c) * 0.8 + np.array(cl) * 0.35
    out = out * (1 - sb[..., None]) + scol * sb[..., None]
    meta = json.load(open(base + "_meta.json")) if os.path.exists(base + "_meta.json") else []
    plumes = [dict(m, c=[0.48, 0.4, 0.36]) for m in meta if not m.get("probe")]     # light, fire-lit smoke
    out = P.smoke(out, plumes, rng, z)
    out = out * (1 - hot[..., None] * 0.85) + np.maximum(raw, out) * hot[..., None] * 0.85
    out = np.clip(out * np.array(grade), 0, 1)
    b = Image.fromarray((np.clip(out - 0.6, 0, 1) / 0.4 * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12 * w / W))
    out = np.clip(out + np.asarray(b).astype(np.float32) / 255 * 0.8 * np.array([1.0, 0.6, 0.3]), 0, 1)
    vv, uu = (v - 0.5) * 2, (u - 0.5) * 2
    out = out * (1 - 0.45 * np.clip(uu * uu * 0.8 + vv * vv * 0.6, 0, 1))[..., None]
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    k = w / W
    for _ in range(int(150 * k)):
        x, y = rng.uniform(0, w), rng.uniform(h * 0.05, h)
        rr = rng.uniform(0.7, 1.9) * k
        d.ellipse([x - rr * 3, y - rr * 3, x + rr * 3, y + rr * 3], fill=(255, 120, 30, 28))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 200, 110, 230))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.5 * k)))
    # banners must stay out of the logo's area
    for m in meta:
        if m.get("probe") and m.get("front", True):
            px, py = m["u"] * W, m["v"] * H
            if LOGO_BOX[0] < px < LOGO_BOX[2] and py < LOGO_BOX[3]:
                print("  warning: a banner under the logo at (%d, %d)" % (px, py), flush=True)
    return img.convert("RGB")


IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=1
compress/lossy_quality=0.8
mipmaps/generate=false
"""


def export(eid, img):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, eid + ".webp")
    img.save(p, quality=80, method=6)
    if not os.path.exists(p + ".import"):
        open(p + ".import", "w").write(IMPORT)
    print(eid, "export %d KB" % (os.path.getsize(p) // 1024), flush=True)


def live_cams():
    """The first shot's framing per age in data/title_scenes.json, as --live writes it (no Blender needed)."""
    D = json.load(open(LIVE))
    for e in D:
        D[e]["cam"] = {"fit": cam(e)["fit"]}
    json.dump(D, open(LIVE, "w"), separators=(",", ":"))


def stills(eras):
    """The shipped stills: each age's live title scene filmed at its first frame by Godot (tools/title_stills.tscn)."""
    from PIL import Image
    live_cams()
    d = os.path.join(WORK, "godot")
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    env = dict(os.environ, STILLS_DIR=d, STILLS_ERAS=",".join(eras))
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 %dx%dx24" % (W, H), "godot", "--path", ROOT, "--rendering-driver", "opengl3",
           "--resolution", "%dx%d" % (W, H), "res://tools/title_stills.tscn"]
    r = subprocess.run(cmd, env=env)
    for e in eras or list(json.load(open(LIVE))):
        p = os.path.join(d, e + ".png")
        if not os.path.exists(p):
            print(e, "not filmed", flush=True)
            continue
        export(e, Image.open(p).convert("RGB"))
    if r.returncode != 0:
        sys.exit(r.returncode)


def sheet():
    from PIL import Image, ImageDraw
    ids = [e for e in ALL if os.path.exists(os.path.join(OUT, e + ".webp"))]
    cw, ch, cols = 640, 360, 2
    rows = (len(ids) + cols - 1) // cols
    sh = Image.new("RGB", (cols * cw + (cols + 1) * 12, rows * (ch + 30) + 12), (14, 12, 12))
    d = ImageDraw.Draw(sh)
    for i, e in enumerate(ids):
        x, y = 12 + (i % cols) * (cw + 12), 12 + (i // cols) * (ch + 30)
        sh.paste(Image.open(os.path.join(OUT, e + ".webp")).convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x, y + ch + 6), e, fill=(225, 200, 160))
    p = os.path.join(WORK, "contact.jpg")
    sh.save(p, quality=88)
    print(p)


def main():
    if "--scan-worker" in sys.argv:
        i = sys.argv.index("--scan-worker")
        scan_worker(sys.argv[i + 2:], sys.argv[i + 1])
        return
    os.makedirs(os.path.join(WORK, "s"), exist_ok=True)
    if "--sheet" in sys.argv:
        sheet()
        return
    if "--live" in sys.argv:
        live()
        return
    if "--stills" in sys.argv:
        stills([a for a in sys.argv[1:] if not a.startswith("--")])
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--preview" in sys.argv:
        for e in args:
            ok, base = render(e, preview=True)
            if ok:
                post(e, base).save(os.path.join(WORK, "preview_%s.png" % e))
        return
    for e in args or list(ERAS):
        base = os.path.join(WORK, "s", e)
        if "--post-only" not in sys.argv:
            ok, base = render(e)
            if not ok:
                continue
        export(e, post(e, base))


if __name__ == "__main__":
    main()
