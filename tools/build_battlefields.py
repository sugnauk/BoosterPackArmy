#!/usr/bin/env python3
"""
Build the campaign's battlefield scenarios: data/deck/battlefields.json.

    python3 tools/build_battlefields.py

Every stage gets a terrain layout that stages its fight around where each side stands: the enemy up on a ridge, a
ford across no-man's land, a pass between cliffs, a fortress wall behind their line, a beach with the sea at our backs.
Terrain3D (scripts/deck/terrain3d.gd) shapes the ground from the scenario; deck_field.gd dresses it (walls, boats,
cliffs) and points the wave's opening camera at the enemy's height. The board under your army always stays level, and
nothing in the lanes is steeper than a slope a soldier can walk.

Scenario fields:
  scenario  one of SCENARIOS
  title     the battlefield's name (shown under the wave banner)
  rise      how far the enemy's ground stands above yours (world units; a soldier is about 1.2)
  fort      what's built behind the enemy's line: "" | stone | palisade | earthwork | trench | bunker | energy
  biome     (optional) the ground to use instead of the stage's own (a beach is always sand)
  mood      (optional) a colour mood for that stage only: {"sky": [r, g, b] the sky and fog are tinted toward,
            "amount": 0..1 how far, "fire": [r, g, b] the firelight and embers, "smoke": [r, g, b] the smoke's glow,
            "fires": extra burning wrecks in no-man's land}
  tod       the time of day: day | dusk | night (bosses always fight at dusk or night: about half the campaign)
  cond      the war's condition: "" (the land's own weather) | storm (dark rain and lightning) | fog (a low, dark dawn
            fog that lifts as the fight starts) | sunset (a blood-red dusk) | fires (night lit by burning wrecks) |
            ash (falling ash: the Age of Myth and the modern wars). Its look is set by scripts/deck/weather_fx.gd and
            the stage's mood; the wave banner names it ("The Burning Village, at dusk in the rain")
  archetype how the two armies stand on the ground (ARCHETYPE): storm_hill (you climb to them), hold_ridge (you hold
            the crest, they climb), river (a ford or a bridge through the middle), castle (walls and towers behind
            their line), pass (a valley, pass or forest track), plain, ruins. DeckField frames the opening shot by it
  ref       (optional) the famous battle the field recalls, shown under the wave banner ("After Thermopylae: the
            narrow pass"; HISTORY below)
  landmarks (optional) the buildings that set the scene, from the props we have (LANDMARKS: recipe -> [prop, where,
            count]; DeckField._dress_landmarks puts them, the era's own version where there is one)
  terrain   (optional) the arena's ground rules for the terrain phase (docs/tactical_design_v2.md section 10): forest,
            high_ground, fortifications, lava (impassable, as cliffs), narrow_passage, mud

Per scenario (an open battlefield, not a board; docs/tactical_design_v2.md section 17.6; scripts/deck/field_features.gd):
  features  how many woods, hills, hedges, crop fields, rock outcrops and roads stand round the armies (a desert or
            snowfield swaps hedges for rocks and has no crop fields; the biome thins the woods)
  zones     prop zones: {kind: [[u0, v0, u1, v1], ...]} with u across the map (0 left .. 1 right) and v from its top
            (0, behind the enemy) to your camp line (1). Clipped off the fighting lanes at runtime
            (DeckField.prop_zones(kind)): ruined villages and farms go there, and no wood or hedge does.
"effects" (top level): what the ground does in battle, per feature: speed (a factor on movement) and def (a factor
on damage taken): BattleSim.ground_k / ground_def, per sim tile.

The tables are keyed by army art id (tools/campaign_stages.py: the first timeline's stage, 101+ for the armies added
since); the file is written per campaign stage (design/campaign/roster.csv's timeline) and, under "skins", per art id
for the cut armies that fight on in Endless.

"ruins" (RUINS below): the battle-damaged buildings each scenario stands round the field, out of the fighting lanes
(design/models3d/props/ruins.py: a house, a farmstead and a hall in every era's style), and how many of them burn:
  house / farm / hall   how many of each (before the biome's and the phone's cuts)
  burning               the share that are still on fire (the era's fire beside them)
  where                 which of the field's dressing zones they stand in ("village" or "farm"; a pass and a beach
                        have none, so no ruins)
biome_ruins scales them by the ground: few farms in a desert, none in the void, fewer on alien worlds.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "battlefields.json")

SCENARIOS = {
    "open_plain": {"rise": 0.0, "about": "A wide, level field: nothing but the two armies.",
                   "features": {"wood": 3, "hill": 2, "hedge": 3, "field": 3, "rocks": 1, "road": 1}},
    "hold_ridge": {"rise": -3.2, "about": "You hold the crest; the enemy forms up below and must climb to you.",
                   "features": {"wood": 2, "hill": 0, "hedge": 2, "field": 1, "rocks": 1, "road": 1}},
    "high_ground": {"rise": 3.4, "about": "The enemy holds a long rise; you attack up the slope.",
                    "features": {"wood": 2, "hill": 1, "hedge": 2, "field": 2, "rocks": 1, "road": 1}},
    "ridge": {"rise": 3.8, "about": "The enemy stands along a crest against the sky; the ground falls away behind it.",
              "features": {"wood": 2, "hill": 1, "hedge": 2, "field": 1, "rocks": 1, "road": 1}},
    "river_crossing": {"rise": 0.5, "about": "A ford across no-man's land: your army wades the river to reach them.",
                       "features": {"wood": 3, "hill": 1, "hedge": 2, "field": 3, "rocks": 0, "road": 1}},
    "mountain_pass": {"rise": 1.2, "about": "A narrow pass: cliffs close in on both flanks, the enemy holds the saddle.",
                      "features": {"wood": 1, "hill": 0, "hedge": 0, "field": 0, "rocks": 4, "road": 1}},
    "fortress": {"rise": 1.3, "about": "The enemy sallies from their walls: a rampart and its gate behind their line.",
                 "features": {"wood": 2, "hill": 1, "hedge": 2, "field": 3, "rocks": 1, "road": 1}},
    "beach_landing": {"rise": 2.8, "about": "You land on wet sand with the sea at your back; the enemy holds the dunes.",
                      "features": {"wood": 1, "hill": 1, "hedge": 0, "field": 0, "rocks": 3, "road": 0}},
    "valley": {"rise": 0.0, "about": "A deep valley: steep wooded sides hem both armies in.",
               "features": {"wood": 4, "hill": 1, "hedge": 1, "field": 2, "rocks": 1, "road": 1}},
    "plateau": {"rise": 3.0, "about": "The enemy waits on a mesa: steep sides, one ramp up the middle.",
                "features": {"wood": 1, "hill": 1, "hedge": 0, "field": 1, "rocks": 3, "road": 1}},
    "ruined_city": {"rise": 0.3, "about": "The shell of a city: gutted walls and rubble round the field.",
                    "features": {"wood": 0, "hill": 0, "hedge": 2, "field": 0, "rocks": 4, "road": 2}},
    # the layouts added for variety (scripts/deck/deck_field.gd _dress_layout dresses them; FieldFeatures.place lays out
    # their ground rules with the effects below)
    "burning_village": {"rise": 0.0, "about": "A farming village burns in no-man's land: you fight through its houses.",
                        "features": {"wood": 1, "hill": 0, "hedge": 3, "field": 2, "rocks": 0, "road": 1}},
    "bridge_hold": {"rise": 0.4, "about": "A river across the field, one bridge over it: the crossing is the fight.",
                    "features": {"wood": 2, "hill": 1, "hedge": 1, "field": 2, "rocks": 1, "road": 1}},
    "forest_ambush": {"rise": 0.0, "about": "A narrow track through deep woods: the trees close in on both flanks.",
                      "features": {"wood": 3, "hill": 0, "hedge": 0, "field": 0, "rocks": 1, "road": 0}},
    "trench_line": {"rise": 0.3, "about": "Trenches, wire and shell holes across a shattered field.",
                    "features": {"wood": 0, "hill": 0, "hedge": 0, "field": 0, "rocks": 1, "road": 0}},
    "castle_siege": {"rise": 1.3, "about": "You besiege their castle: siege engines at your back, their gatehouse burning.",
                     "features": {"wood": 1, "hill": 0, "hedge": 1, "field": 1, "rocks": 1, "road": 1}},
}
# the layouts only an era with the weapons for it gets (by the campaign age, 1-10: CS.AGES)
ERA_AGES = {"trench_line": range(6, 11), "castle_siege": range(1, 10)}

# where ruined villages and farms may stand (the village helper's props), and where no wood or hedge goes: the outer
# flanks, beside the fighting lanes (u across the map, v from its top to your camp line)
ZONES = {"village": [[0.02, 0.3, 0.17, 0.72], [0.83, 0.3, 0.98, 0.72]], "farm": [[0.04, 0.74, 0.2, 0.98], [0.8, 0.74, 0.96, 0.98]]}
for _sc in SCENARIOS:
    SCENARIOS[_sc]["zones"] = {} if _sc in ("mountain_pass", "beach_landing", "forest_ambush") else ZONES

# what the ground does in battle (factors per sim tile: speed on movement, def on damage taken; flyers ignore speed)
EFFECTS = {
    "wood": {"speed": 0.65, "def": 0.85},     # through the trees: slow going, cover from the arrows
    "hedge": {"speed": 0.6, "def": 0.85},     # a hedge or low wall: slow to cross, cover behind it
    "rocks": {"speed": 0.75, "def": 0.88},    # an outcrop
    "hill": {"def": 0.88},                    # a hill's top: the high ground
    "road": {"speed": 1.15},                  # the road: quicker
    "water": {"speed": 0.6},                  # wading a river (a bridge over it is road)
}

# art id: (scenario, title, fort, rise or None for the scenario's own, biome or None)
STAGES = {
    1: ("valley", "The Cave Valley", "", None, None),
    2: ("open_plain", "The Barrow on the Downs", "", None, None),
    3: ("fortress", "Before the Walls of Troy", "stone", None, None),
    4: ("open_plain", "The Field of Kadesh", "", None, None),
    5: ("beach_landing", "The Beached Ships", "palisade", 2.2, None),
    6: ("river_crossing", "The Nile Ford", "", None, None),
    7: ("valley", "The Loess Gullies", "", None, None),
    8: ("plateau", "The Assyrian Mound", "", 2.6, None),
    9: ("ridge", "The Heights of Meroe", "", 3.4, None),
    10: ("mountain_pass", "Thermopylae, the Hot Gates", "stone", 1.0, None),
    11: ("fortress", "The Walls of Babylon", "stone", None, None),
    12: ("open_plain", "The Plain of Gaugamela", "", None, None),
    13: ("mountain_pass", "The Vale of Tempe", "", None, None),
    14: ("river_crossing", "The Granicus", "", 1.2, None),
    15: ("fortress", "The Long Wall of Qin", "stone", None, None),
    16: ("forest_ambush", "The Jungle Track", "", None, None),
    17: ("high_ground", "The Hills of Raphia", "", None, None),
    18: ("river_crossing", "The Trebia", "", None, None),
    19: ("fortress", "The Hill Fort of Alesia", "palisade", 2.4, None),
    20: ("open_plain", "The Field of Cannae", "", None, None),
    21: ("mountain_pass", "The Jade Gate Pass", "stone", None, None),
    22: ("plateau", "The Numidian Mesa", "", None, None),
    23: ("fortress", "The Walls of Alexandria", "stone", None, None),
    24: ("river_crossing", "The Delta Channels", "", None, None),
    25: ("forest_ambush", "The Teutoburg Forest", "", None, None),
    26: ("plateau", "The Sasanian Frontier Mesa", "", None, None),
    27: ("castle_siege", "The Siege of Camelot", "stone", None, None),
    28: ("mountain_pass", "The Mountain Fortress Road", "stone", None, None),
    29: ("river_crossing", "The Knight's Ford", "", None, None),
    30: ("open_plain", "The Field of Camlann", "", None, None),
    31: ("fortress", "The Theodosian Walls", "stone", None, None),
    32: ("mountain_pass", "The Pass of Roncevaux", "", None, None),
    33: ("river_crossing", "The Crossing of the Rhine", "", None, None),
    34: ("beach_landing", "The Longship Strand", "", 2.0, None),
    35: ("bridge_hold", "Stamford Bridge", "", None, None),
    36: ("burning_village", "The Harrying of the North", "", None, None),
    37: ("ridge", "Senlac Ridge", "palisade", None, None),
    38: ("river_crossing", "The Danube Crossing", "", None, None),
    39: ("castle_siege", "The Siege of the Templar Keep", "stone", None, None),
    40: ("high_ground", "The Horns of Hattin", "", None, None),
    41: ("fortress", "The Desert Citadel", "stone", None, None),
    42: ("forest_ambush", "Sherwood Forest", "", None, None),
    43: ("open_plain", "The Endless Steppe", "", None, None),
    44: ("bridge_hold", "The Sajo Bridge", "", None, None),
    45: ("ridge", "The Ridge at Crecy", "", None, None),
    46: ("fortress", "The Wagon Fort", "palisade", None, None),
    47: ("mountain_pass", "The Andes Road", "stone", None, None),
    48: ("open_plain", "Bosworth Field", "", None, None),
    49: ("river_crossing", "The Causeway of Tenochtitlan", "", None, None),
    50: ("beach_landing", "The Landing at Veracruz", "", 2.0, None),
    51: ("castle_siege", "The Siege of Constantinople", "stone", None, None),
    52: ("beach_landing", "The Armada Shore", "earthwork", None, None),
    53: ("fortress", "The Palisade at Nagashino", "palisade", 0.8, None),
    54: ("mountain_pass", "The Mungyeong Pass", "", None, None),
    55: ("valley", "The Valley of Sekigahara", "", None, None),
    56: ("beach_landing", "The Privateers' Cove", "", 2.0, None),
    57: ("fortress", "The Pirate Fort", "earthwork", None, None),
    58: ("burning_village", "The Burning Village of Leuthen", "", None, None),
    59: ("river_crossing", "Crossing the Delaware", "", None, None),
    60: ("high_ground", "The Pratzen Heights", "", None, None),
    61: ("trench_line", "The Lines of Torres Vedras", "", None, None),
    62: ("beach_landing", "The Channel Coast", "earthwork", None, None),
    63: ("river_crossing", "The Thames Estuary", "", None, None),
    64: ("burning_village", "The Burning Village of Fuentes", "", None, None),
    65: ("ridge", "Mont-Saint-Jean Ridge", "", None, None),
    66: ("open_plain", "The Plain of Isandlwana", "", None, None),
    67: ("river_crossing", "Antietam Creek", "", None, None),
    68: ("ridge", "Cemetery Ridge", "earthwork", None, None),
    69: ("trench_line", "No Man's Land", "", None, None),
    70: ("open_plain", "The Aerodrome Field", "", None, None),
    71: ("high_ground", "The Armoured Heights", "", None, None),
    72: ("ridge", "The Fortified Ridge", "bunker", 4.0, None),
    73: ("river_crossing", "The Canal Line at Dunkirk", "", None, None),
    74: ("ruined_city", "The Blitz", "", None, None),
    75: ("fortress", "The Citadel Bunkers", "bunker", None, None),
    76: ("ruined_city", "The Ruins of Stalingrad", "", None, None),
    77: ("river_crossing", "The Oder Crossing", "trench", None, None),
    78: ("beach_landing", "Omaha Beach", "bunker", 3.4, None),
    79: ("bridge_hold", "The Bridge at Remagen", "", None, None),
    80: ("mountain_pass", "The Luding Gorge", "", None, None),
    81: ("valley", "The Chosin Valley", "", None, None),
    82: ("river_crossing", "The Han River", "", None, None),
    83: ("ridge", "Heartbreak Ridge", "trench", None, None),
    84: ("mountain_pass", "The Sierra Maestra", "", None, None),
    85: ("beach_landing", "The Bay of Pigs", "", None, None),
    86: ("trench_line", "The Trenches of Dien Bien Phu", "", None, None),
    87: ("river_crossing", "The Mekong Delta", "", None, None),
    88: ("ruined_city", "The Citadel of Hue", "", None, None),
    89: ("high_ground", "The Desert Escarpment", "", None, None),
    90: ("trench_line", "The Republican Guard Berm", "", None, None),
    91: ("ruined_city", "The Ruins of the Old World", "", None, None),
    92: ("fortress", "The Autonomous Citadel", "energy", None, None),
    93: ("valley", "The Gene Gardens", "", None, None),
    94: ("plateau", "The Olympus Mesa", "energy", None, None),
    95: ("open_plain", "The Solar Fields", "", None, None),
    96: ("ruined_city", "The Grey Goo City", "", None, None),
    97: ("river_crossing", "The Alien River", "", None, None),
    98: ("valley", "The Hive Canyon", "", None, None),
    99: ("fortress", "The Citadel of Time", "energy", None, None),
    100: ("ridge", "The Machine Throne", "energy", 4.2, None),
    # the Age of Myth's arenas
    101: ("forest_ambush", "The Wild Forest Edge", "", None, "forest"),
    102: ("plateau", "The Crag Aerie", "stone", 3.4, "pine"),
    103: ("open_plain", "The Moonlit Glade", "", None, "forest"),
    104: ("mountain_pass", "The Volcanic Rift", "", None, "badlands"),
    105: ("high_ground", "The Arcane Tower", "", 3.0, "meadow"),
    106: ("burning_village", "The Orc-Burnt Village", "", None, "badlands"),
    107: ("mountain_pass", "The Giants' Pass", "", 1.6, "frost"),
    108: ("ridge", "The Barrow Field", "", 2.4, "marsh"),
    109: ("valley", "The Scorched Caldera", "", None, "wasteland"),
    110: ("fortress", "The Obsidian Citadel", "stone", None, "badlands"),
    # the Far Future's Void Marine Chapter
    111: ("open_plain", "The Orbital Landing Zone", "", None, "wasteland"),
}

# the arenas' ground rules (for the terrain phase), by art id
TERRAIN = {
    101: ["forest"], 102: ["high_ground", "fortifications"], 103: ["forest"], 104: ["lava", "narrow_passage"],
    105: ["high_ground"], 106: ["fortifications"], 107: ["narrow_passage"], 108: ["high_ground"],
    109: ["lava"], 110: ["fortifications"], 111: [],
}

# per-army colour moods, by art id (72, the Wehrmacht: red firelight, smoke lit red from below, a reddened sky)
MOODS = {
    72: {"sky": [0.72, 0.24, 0.18], "amount": 0.42, "fire": [1.0, 0.28, 0.14], "smoke": [0.55, 0.16, 0.12], "fires": 4},
    # the Age of Myth: moonlight in the glade, lava light in the rift and the caldera, witch-light at the tower and the
    # citadel, grave mist on the barrows
    103: {"sky": [0.32, 0.42, 0.78], "amount": 0.4},
    104: {"sky": [0.78, 0.34, 0.16], "amount": 0.38, "fire": [1.0, 0.42, 0.12], "smoke": [0.5, 0.2, 0.1], "fires": 3},
    105: {"sky": [0.52, 0.36, 0.82], "amount": 0.3},
    108: {"sky": [0.46, 0.56, 0.5], "amount": 0.36},
    109: {"sky": [0.74, 0.3, 0.14], "amount": 0.4, "fire": [1.0, 0.36, 0.1], "smoke": [0.5, 0.18, 0.1], "fires": 5},
    110: {"sky": [0.4, 0.26, 0.56], "amount": 0.36},
}

# endless play past stage 100 (stage s fights ENDLESS[s % 10]): a rotation that never repeats its neighbour and never
# puts the enemy up high twice running, round the wrap too and on from stage 100
ENDLESS = ["high_ground", "river_crossing", "ridge", "burning_village", "valley", "plateau", "forest_ambush",
           "mountain_pass", "beach_landing", "open_plain", "bridge_hold", "fortress", "ruined_city"]

# The ruined buildings round each scenario: farms on the plains, a burning hamlet by the ford, gutted halls round a
# fortress and a dead city (scripts/deck/deck_field.gd places them, era by era; see the docstring)
RUINS = {
    "open_plain": {"farm": 3, "house": 1, "hall": 0, "burning": 0.25, "where": "farm"},
    "high_ground": {"farm": 1, "house": 2, "hall": 0, "burning": 0.2, "where": "village"},
    "hold_ridge": {"farm": 2, "house": 1, "hall": 0, "burning": 0.3, "where": "farm"},
    "ridge": {"farm": 1, "house": 1, "hall": 0, "burning": 0.2, "where": "village"},
    "river_crossing": {"farm": 1, "house": 4, "hall": 0, "burning": 0.7, "where": "village"},
    "fortress": {"farm": 0, "house": 2, "hall": 2, "burning": 0.4, "where": "village"},
    "valley": {"farm": 2, "house": 1, "hall": 0, "burning": 0.2, "where": "farm"},
    "plateau": {"farm": 0, "house": 1, "hall": 1, "burning": 0.2, "where": "village"},
    "ruined_city": {"farm": 0, "house": 4, "hall": 3, "burning": 0.35, "where": "village"},
    "burning_village": {"farm": 1, "house": 1, "hall": 0, "burning": 0.9, "where": "farm"},
    "bridge_hold": {"farm": 1, "house": 2, "hall": 0, "burning": 0.4, "where": "village"},
    "forest_ambush": {"farm": 0, "house": 0, "hall": 0, "burning": 0.0, "where": "village"},
    "trench_line": {"farm": 1, "house": 2, "hall": 1, "burning": 0.5, "where": "village"},
    "castle_siege": {"farm": 0, "house": 2, "hall": 1, "burning": 0.6, "where": "village"},
}
# per biome: a factor on the count of each kind (missing = 1)
BIOME_RUINS = {
    "desert": {"farm": 0.3}, "badlands": {"farm": 0.3}, "frost": {"farm": 0.5}, "steppe": {"house": 0.6},
    "jungle": {"farm": 0.5, "house": 0.7, "hall": 0.5}, "marsh": {"farm": 0.5}, "wasteland": {"farm": 0.2, "house": 1.2},
    "mud": {"farm": 0.5}, "alien": {"farm": 0.0, "house": 0.4, "hall": 0.5}, "mars": {"farm": 0.0, "house": 0.6},
}

# "the enemy on a hill": a scenario that stands them this high (or a stage raised this far) reads as one to the player,
# so no two battles in a row are (scripts/deck/terrain3d.gd HIGH_RISE, the runtime guard for what the order can't cover)
HIGH_RISE = 2.5

FORTS = ["", "stone", "palisade", "earthwork", "trench", "bunker", "energy"]

# how the two armies stand on the ground, by scenario (scripts/deck/terrain3d.gd archetype_of mirrors it)
ARCHETYPE = {
    "hold_ridge": "hold_ridge",
    "high_ground": "storm_hill", "ridge": "storm_hill", "plateau": "storm_hill", "beach_landing": "storm_hill",
    "river_crossing": "river", "bridge_hold": "river",
    "fortress": "castle", "castle_siege": "castle",
    "mountain_pass": "pass", "valley": "pass", "forest_ambush": "pass",
    "open_plain": "plain",
    "ruined_city": "ruins", "burning_village": "ruins", "trench_line": "ruins",
}

# The buildings that set a scene, from the props we have (design/models3d/props: village.py, ruins.py, camp.py,
# eras.py): recipe -> [[prop, where, count]]. where: rear (behind their line), front (just before their line), mid
# (no-man's land, off the lanes), flank_l / flank_r (beside the lanes), home (behind your camp). DeckField uses the
# era's own model (prop@era) where there is one.
LANDMARKS = {
    "farm_compound": [["bld_farm_dmg", "flank_l", 1], ["bld_hall", "flank_l", 1], ["wall_field", "flank_l", 4],
                      ["fire_big", "flank_l", 1]],  # a walled farm or chateau held as a strongpoint (Hougoumont)
    "stone_wall": [["wall_field", "front", 8]],  # a low stone wall along their line (the Angle at Gettysburg)
    "keep": [["wall_tower", "rear", 2], ["tower", "rear", 1]],  # a keep's towers over their line
    "siege_lines": [["siege", "home", 3], ["stakes", "home", 4], ["tent", "home", 2]],  # your engines and camp
    "war_camp": [["tent_camp", "rear", 3], ["command_tent", "rear", 1], ["campfire", "rear", 3]],  # their tents
    "your_camp": [["tent_camp", "home", 3], ["campfire", "home", 2], ["cart", "home", 1]],
    "grass_fires": [["fire_big", "mid", 4], ["scorch", "mid", 6]],  # the dry grass set alight (Hattin)
    "burnt_farm": [["ruin_farm", "flank_r", 1], ["ruin_house", "flank_r", 1], ["fire_big", "flank_r", 1]],
    "hamlet": [["bld_house_dmg", "flank_r", 2], ["well", "flank_r", 1]],
    "shrine": [["ruin_hall", "rear", 1], ["torch_post", "rear", 2]],
    "stakes": [["stakes", "front", 6]],  # the archers' stakes before their line (Agincourt)
    "woods": [["oak_a", "flank_l", 4], ["oak_b", "flank_r", 4]],  # woods hemming the field in
    "wagons": [["cart", "front", 4], ["cart_wreck", "front", 2]],  # a wagon laager
    "boats": [["boat", "home", 3]],
    "trench_works": [["sandbags", "front", 6], ["barbed_wire", "mid", 4]],
    "bunkers": [["bunker", "rear", 2], ["sandbags", "front", 4]],
}

# The famous battles the fields recall (by army art id): the scene in spirit (layout, landmark, weather, time of day),
# with a short subtitle and no names on the ground. Each: (ref, scenario or None to keep STAGES', rise or None,
# landmarks, weather or None). weather: rain | storm | snow | fog (dawn mist) | dusk | night (a non-boss night battle)
HISTORY = {
    3: ("After Troy: the plain before the walls", None, None, ["keep", "war_camp"], "dusk"),
    4: ("After Kadesh: chariots on the open plain", None, None, ["war_camp"], None),
    5: ("After the Trojan war: ships drawn up on the strand", None, None, ["boats"], None),
    6: ("After Megiddo: the ford below the hills", None, None, ["hamlet"], "fog"),
    10: ("After Thermopylae: the narrow pass", None, None, ["shrine"], None),
    11: ("After the fall of Babylon: the great walls", None, None, ["keep"], "night"),
    12: ("After Gaugamela: a plain cleared for chariots", None, None, ["war_camp"], None),
    13: ("After Tempe: the vale between the mountains", None, None, [], "fog"),
    2: ("A barrow on the downs: you hold the height", "hold_ridge", -2.6, ["your_camp"], None),
    30: ("After Camlann: the last stand on the hill", "hold_ridge", -3.0, ["burnt_farm"], None),
    14: ("After the Granicus: across the steep-banked river", None, None, [], None),
    15: ("After the Long Wall: the frontier fort", None, None, ["keep"], "snow"),
    18: ("After the Trebia: the river in winter sleet", None, None, ["your_camp"], "snow"),
    19: ("After Alesia: the hill fort and the siege lines", None, None, ["siege_lines"], None),
    20: ("After Cannae: an open plain", None, None, ["war_camp"], None),
    24: ("After Actium: the Nile delta", None, None, ["boats"], None),
    25: ("After the Teutoburg: forest and marsh in the rain", None, None, ["woods"], "rain"),
    27: ("A siege before the castle walls", None, None, ["keep", "siege_lines"], None),
    31: ("After the Theodosian Walls: the land walls", None, None, ["keep"], "fog"),
    32: ("After Roncevaux: the pass in the mountains", None, None, [], None),
    33: ("After the Rhine crossing: the frozen river", None, None, [], "snow"),
    34: ("After Lindisfarne: longships on the strand", None, None, ["boats", "shrine"], None),
    35: ("After Stamford Bridge: one bridge over the river", None, None, ["hamlet"], None),
    36: ("After the Harrying: the burning villages", None, None, ["burnt_farm"], "snow"),
    37: ("After Hastings: you hold Senlac ridge, they climb", "hold_ridge", -3.6, ["your_camp"], None),
    38: ("After Legnano: the carroccio before the river", None, None, ["wagons"], None),
    39: ("After the siege of Acre: the keep's walls", None, None, ["keep", "siege_lines"], None),
    40: ("After Hattin: dry hills, smoke from the grass fires", None, None, ["grass_fires"], None),
    41: ("After Kerak: the desert citadel", None, None, ["keep"], None),
    43: ("After Mohi: the open steppe", None, None, ["war_camp"], "dusk"),
    44: ("After Mohi: the bridge over the Sajo", None, None, [], "fog"),
    45: ("After Agincourt: a muddy field between woods, in the rain", "valley", None, ["stakes", "woods"], "rain"),
    48: ("After Bosworth: you hold Ambion Hill above the marsh", "hold_ridge", -3.0, ["your_camp"], None),
    49: ("After Tenochtitlan: the causeways over the lake", None, None, [], None),
    51: ("After Constantinople: the great land walls", None, None, ["keep", "siege_lines"], "fog"),
    53: ("After Nagashino: the palisade by the stream", None, None, ["stakes"], "rain"),
    55: ("After Sekigahara: the valley between the hills", None, None, ["war_camp"], None),
    57: ("A siege before the pirates' fort", None, None, ["boats"], None),
    58: ("After Leuthen: the burning village in the snow", None, None, ["burnt_farm"], "snow"),
    59: ("After the Delaware: the icy crossing", None, None, ["your_camp"], None),
    60: ("After Austerlitz: the Pratzen heights", None, None, ["hamlet"], None),
    61: ("After Borodino: the redoubts and the trenches", None, None, ["trench_works"], None),
    64: ("After Fuentes de Onoro: the village street", None, None, ["burnt_farm"], None),
    65: ("After Waterloo: the ridge, the walled farm, the mud", None, None, ["farm_compound"], "rain"),
    66: ("After Isandlwana: under the hill, the open veldt below", "hold_ridge", -2.4, ["your_camp"], None),
    68: ("After Gettysburg: the ridge and its stone wall", None, None, ["stone_wall"], None),
    69: ("After the Somme: no man's land", None, None, ["trench_works"], "rain"),
    72: ("A fortified ridge of bunkers", None, None, ["bunkers"], None),
    73: ("After Dunkirk: the canal line", None, None, ["hamlet"], None),
    76: ("After Stalingrad: the ruined city in the snow", None, None, [], "snow"),
    78: ("After Omaha: the beach below the bluffs", None, None, ["bunkers"], "fog"),
    79: ("After Remagen: the last bridge", None, None, [], None),
    80: ("After the Luding bridge: the gorge", None, None, [], None),
    81: ("After the Chosin: the frozen valley", None, None, ["your_camp"], "snow"),
    83: ("After Heartbreak Ridge", None, None, ["trench_works"], None),
    86: ("After Dien Bien Phu: trenches in the valley", None, None, ["trench_works"], "rain"),
    88: ("After Hue: the citadel in the ruins", None, None, ["keep"], None),
    89: ("After 73 Easting: the desert escarpment", None, None, [], None),
}
# a scene's weather when it isn't a boss's night
WEATHER_COND = {"rain": ("day", "rain"), "storm": ("day", "storm"), "snow": ("day", "snow"), "fog": ("day", "fog"),
                "dusk": ("dusk", ""), "night": ("night", "fires")}


def entry(art):
    sc, title, fort, rise, biome = STAGES[art]
    H = HISTORY.get(art)
    if H and H[1]:
        sc = H[1]
    if H and H[2] is not None:
        rise = H[2]
    assert sc in SCENARIOS, (art, sc)
    assert fort in FORTS, (art, fort)
    e = {"scenario": sc, "title": title, "rise": round(SCENARIOS[sc]["rise"] if rise is None else rise, 2),
         "fort": fort}
    if sc == "beach_landing":
        e["biome"] = "coast"
    if biome:
        e["biome"] = biome
    if art in MOODS:
        e["mood"] = MOODS[art]
    if TERRAIN.get(art):
        e["terrain"] = TERRAIN[art]
    e["archetype"] = ARCHETYPE[sc]
    if H:
        e["ref"] = H[0]
        if H[3]:
            for lm in H[3]:
                assert lm in LANDMARKS, (art, lm)
            e["landmarks"] = H[3]
        if H[4]:
            e["weather"] = H[4]
    return e


CAMPAIGN = os.path.join(ROOT, "data", "deck", "campaign.json")
# the condition's colour mood (on a stage without its own mood)
SUNSET = {"sky": [0.8, 0.16, 0.1], "amount": 0.5, "fire": [1.0, 0.3, 0.12], "smoke": [0.42, 0.12, 0.08]}
FIRES = {"fires": 3}
ASH_AGES = (4, 8, 9)  # the Age of Myth (volcanoes, burning cities), the World Wars, Cold War and Modern


def bosses():
    """The campaign's boss stages (data/deck/campaign.json "bosses", from build_campaign.py)."""
    with open(CAMPAIGN) as f:
        return {int(k) for k in json.load(f).get("bosses", {})}


# the land's own snow: a snow biome's battles fall in the snow (stage % 3 != 0)
SNOW_BIOMES = ("frost", "pine")


def condition(stage, e, boss):
    """The stage's time of day and war condition (deterministic). A boss always fights at night by the light of the
    fires (in the scene's own rain, storm, snow or ash when it has one, the fires still burning); other stages by day
    in the land's weather (dawn mist, rain, a storm, snow by biome, ash), at dusk, or now and then at night: about half
    the campaign is fought at night. A historical scene (HISTORY) sets its own weather."""
    age = CS.age_of(stage)
    w = e.get("weather")
    if boss:
        tod = "night"
        cond = "fires"
        if w in ("rain", "storm", "snow"):
            cond = w
        elif w is None and "ref" not in e and age in ASH_AGES and stage % 4 == 0:
            cond = "ash"
        elif w is None and "ref" not in e and stage % 5 == 1:
            cond = "storm"
    elif w is not None:
        tod, cond = WEATHER_COND[w]
    else:
        tod = "night" if stage % 9 == 4 else ("dusk" if stage % 7 == 3 else "day")
        cond = ["rain", "", "fog", "", "ash" if age in ASH_AGES else "", ""][stage % 6]
        if tod == "night":
            cond = "fires"
        elif e.get("biome") in SNOW_BIOMES and stage % 3:
            cond = "snow"
        elif tod == "dusk" and cond == "fog":
            cond = ""
    e["tod"] = tod
    e["cond"] = cond
    if "mood" not in e:
        if tod == "night":
            e["mood"] = FIRES  # (the night is lit by burning wrecks, whatever its weather)
    e.pop("weather", None)
    return e


def high(e):
    """Whether a battlefield puts the enemy up high (high_ground, ridge, plateau, beach_landing, or a raised stage)."""
    return SCENARIOS[e["scenario"]]["rise"] >= HIGH_RISE or e["rise"] >= HIGH_RISE


def played(stages, endless_n=30):
    """The battlefields in the order a run meets them: campaign stages 1-100 (roster.csv's timeline, after the cuts;
    a run takes each age's first open territory by default), then Endless."""
    out = [stages[str(s)] for s in range(1, 101)]
    for s in range(101, 101 + endless_n):
        sc = ENDLESS[s % len(ENDLESS)]
        out.append({"scenario": sc, "rise": SCENARIOS[sc]["rise"]})
    return out


def clashes(seq):
    """(back-to-back repeats, back-to-back high-ground pairs) as lists of 1-based positions in seq."""
    rep = [i for i in range(1, len(seq)) if seq[i - 1]["scenario"] == seq[i]["scenario"]]
    hi = [i for i in range(1, len(seq)) if high(seq[i - 1]) and high(seq[i])]
    return rep, hi


def build():
    boss = bosses()
    stages = {str(s): condition(s, entry(a), s in boss) for s, a in sorted(CS.stage_art().items())}
    for s, e in stages.items():
        ok = ERA_AGES.get(e["scenario"])
        assert ok is None or CS.age_of(int(s)) in ok, "%s at stage %s (age %d)" % (e["scenario"], s, CS.age_of(int(s)))
    rep, hi = clashes(played(stages))
    assert not rep, "the same scenario twice running after stages %s" % rep
    assert not hi, "the enemy up high twice running after stages %s" % hi
    skins = {str(r["art_id"]): entry(r["art_id"]) for r in CS.endless()}
    for e in skins.values():
        e.pop("weather", None)
    for sc, r in RUINS.items():
        assert sc in SCENARIOS, sc
        assert r["where"] in ("village", "farm"), (sc, r["where"])
    return {"scenarios": SCENARIOS, "effects": EFFECTS, "stages": stages, "skins": skins, "endless": ENDLESS,
            "ruins": RUINS, "biome_ruins": BIOME_RUINS, "landmarks": LANDMARKS, "archetypes": ARCHETYPE}


def table(d):
    """The scene table (stage, army art, battle reference, archetype, landmarks, time and weather) as Markdown."""
    rows = ["| stage | title | after | archetype | landmarks | time | weather |", "|---|---|---|---|---|---|---|"]
    for s in range(1, 101):
        e = d["stages"][str(s)]
        rows.append("| %d | %s | %s | %s | %s | %s | %s |" % (s, e["title"], e.get("ref", ""), e["archetype"],
                    ", ".join(e.get("landmarks", [])), e["tod"], e["cond"]))
    return "\n".join(rows) + "\n"


def main():
    d = build()
    if "--table" in sys.argv:
        print(table(d))
        return
    with open(OUT, "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    n = {}
    for e in d["stages"].values():
        n[e["scenario"]] = n.get(e["scenario"], 0) + 1
    print("%d stages -> %s" % (len(d["stages"]), OUT))
    print(", ".join("%s %d" % kv for kv in sorted(n.items())))
    c = {}
    for e in d["stages"].values():
        k = e["tod"] + (" " + e["cond"] if e["cond"] else "")
        c[k] = c.get(k, 0) + 1
    print(", ".join("%s %d" % kv for kv in sorted(c.items())))
    a = {}
    for e in d["stages"].values():
        a[e["archetype"]] = a.get(e["archetype"], 0) + 1
    print(", ".join("%s %d" % kv for kv in sorted(a.items())))


if __name__ == "__main__":
    main()
