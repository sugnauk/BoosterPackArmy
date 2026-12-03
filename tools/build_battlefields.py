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
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "battlefields.json")

SCENARIOS = {
    "open_plain": {"rise": 0.0, "about": "A wide, level field: nothing but the two armies."},
    "high_ground": {"rise": 3.4, "about": "The enemy holds a long rise; you attack up the slope."},
    "ridge": {"rise": 3.8, "about": "The enemy stands along a crest against the sky; the ground falls away behind it."},
    "river_crossing": {"rise": 0.5, "about": "A ford across no-man's land: your army wades the river to reach them."},
    "mountain_pass": {"rise": 1.2, "about": "A narrow pass: cliffs close in on both flanks, the enemy holds the saddle."},
    "fortress": {"rise": 1.3, "about": "The enemy sallies from their walls: a rampart and its gate behind their line."},
    "beach_landing": {"rise": 2.8, "about": "You land on wet sand with the sea at your back; the enemy holds the dunes."},
    "valley": {"rise": 0.0, "about": "A deep valley: steep wooded sides hem both armies in."},
    "plateau": {"rise": 3.0, "about": "The enemy waits on a mesa: steep sides, one ramp up the middle."},
    "ruined_city": {"rise": 0.3, "about": "The shell of a city: gutted walls and rubble round the field."},
}

# stage: (scenario, title, fort, rise or None for the scenario's own, biome or None)
STAGES = {
    1: ("valley", "The Cave Valley", "", None, None),
    2: ("open_plain", "The Grazing Plain", "", None, None),
    3: ("fortress", "Before the Walls of Troy", "stone", None, None),
    4: ("plateau", "The Anatolian Plateau", "", None, None),
    5: ("beach_landing", "The Beached Ships", "palisade", 2.2, None),
    6: ("river_crossing", "The Nile Ford", "", None, None),
    7: ("high_ground", "The Loess Heights", "", None, None),
    8: ("plateau", "The Assyrian Mound", "", 2.6, None),
    9: ("ridge", "The Heights of Meroe", "", 3.4, None),
    10: ("mountain_pass", "Thermopylae, the Hot Gates", "stone", 1.0, None),
    11: ("fortress", "The Walls of Babylon", "stone", None, None),
    12: ("open_plain", "The Plain of Gaugamela", "", None, None),
    13: ("mountain_pass", "The Vale of Tempe", "", None, None),
    14: ("river_crossing", "The Granicus", "", 1.2, None),
    15: ("fortress", "The Long Wall of Qin", "stone", None, None),
    16: ("valley", "The Jungle Valley", "", None, None),
    17: ("high_ground", "The Hills of Raphia", "", None, None),
    18: ("river_crossing", "The Trebia", "", None, None),
    19: ("fortress", "The Hill Fort of Alesia", "palisade", 2.4, None),
    20: ("open_plain", "The Field of Cannae", "", None, None),
    21: ("mountain_pass", "The Jade Gate Pass", "stone", None, None),
    22: ("plateau", "The Numidian Mesa", "", None, None),
    23: ("fortress", "The Walls of Alexandria", "stone", None, None),
    24: ("river_crossing", "The Delta Channels", "", None, None),
    25: ("high_ground", "The Frontier Hills", "", None, None),
    26: ("plateau", "The Sasanian Frontier Mesa", "", None, None),
    27: ("fortress", "The Walls of Camelot", "stone", None, None),
    28: ("mountain_pass", "The Mountain Fortress Road", "stone", None, None),
    29: ("river_crossing", "The Knight's Ford", "", None, None),
    30: ("open_plain", "The Field of Camlann", "", None, None),
    31: ("fortress", "The Theodosian Walls", "stone", None, None),
    32: ("mountain_pass", "The Pass of Roncevaux", "", None, None),
    33: ("river_crossing", "The Crossing of the Rhine", "", None, None),
    34: ("beach_landing", "The Longship Strand", "", 2.0, None),
    35: ("river_crossing", "Stamford Bridge", "", None, None),
    36: ("valley", "The Norman Valley", "", None, None),
    37: ("ridge", "Senlac Ridge", "palisade", None, None),
    38: ("river_crossing", "The Danube Crossing", "", None, None),
    39: ("fortress", "The Templar Keep", "stone", None, None),
    40: ("high_ground", "The Horns of Hattin", "", None, None),
    41: ("plateau", "The Desert Citadel Mesa", "", None, None),
    42: ("valley", "Sherwood Hollow", "", None, None),
    43: ("open_plain", "The Endless Steppe", "", None, None),
    44: ("river_crossing", "The Sajo Bridge", "", None, None),
    45: ("ridge", "The Ridge at Crecy", "", None, None),
    46: ("fortress", "The Wagon Fort", "palisade", None, None),
    47: ("mountain_pass", "The Andes Road", "stone", None, None),
    48: ("open_plain", "Bosworth Field", "", None, None),
    49: ("river_crossing", "The Causeway of Tenochtitlan", "", None, None),
    50: ("beach_landing", "The Landing at Veracruz", "", 2.0, None),
    51: ("fortress", "The Walls of Constantinople", "stone", None, None),
    52: ("beach_landing", "The Armada Shore", "earthwork", None, None),
    53: ("fortress", "The Palisade at Nagashino", "palisade", 0.8, None),
    54: ("mountain_pass", "The Mungyeong Pass", "", None, None),
    55: ("valley", "The Valley of Sekigahara", "", None, None),
    56: ("beach_landing", "The Privateers' Cove", "", 2.0, None),
    57: ("fortress", "The Pirate Fort", "earthwork", None, None),
    58: ("open_plain", "The Silesian Plain", "", None, None),
    59: ("river_crossing", "Crossing the Delaware", "", None, None),
    60: ("high_ground", "The Pratzen Heights", "", None, None),
    61: ("fortress", "The Great Redoubt", "earthwork", 2.0, None),
    62: ("beach_landing", "The Channel Coast", "earthwork", None, None),
    63: ("plateau", "The Cliffs of Dover", "", 3.2, None),
    64: ("valley", "The Peninsular Valley", "", None, None),
    65: ("ridge", "Mont-Saint-Jean Ridge", "", None, None),
    66: ("high_ground", "The Slopes of Isandlwana", "", None, None),
    67: ("river_crossing", "Antietam Creek", "", None, None),
    68: ("ridge", "Cemetery Ridge", "earthwork", None, None),
    69: ("fortress", "No Man's Land", "trench", 0.4, None),
    70: ("open_plain", "The Aerodrome Field", "", None, None),
    71: ("high_ground", "The Armoured Heights", "", None, None),
    72: ("ridge", "The Fortified Ridge", "bunker", 4.0, None),
    73: ("beach_landing", "The Beaches of Dunkirk", "", 2.0, None),
    74: ("ruined_city", "The Blitz", "", None, None),
    75: ("fortress", "The Citadel Bunkers", "bunker", None, None),
    76: ("ruined_city", "The Ruins of Stalingrad", "", None, None),
    77: ("high_ground", "The Seelow Heights", "trench", None, None),
    78: ("beach_landing", "Omaha Beach", "bunker", 3.4, None),
    79: ("river_crossing", "The Rhine at Remagen", "", None, None),
    80: ("mountain_pass", "The Luding Gorge", "", None, None),
    81: ("valley", "The Chosin Valley", "", None, None),
    82: ("river_crossing", "The Han River", "", None, None),
    83: ("ridge", "Heartbreak Ridge", "trench", None, None),
    84: ("mountain_pass", "The Sierra Maestra", "", None, None),
    85: ("beach_landing", "The Bay of Pigs", "", None, None),
    86: ("high_ground", "The Hills of Dien Bien Phu", "trench", None, None),
    87: ("river_crossing", "The Mekong Delta", "", None, None),
    88: ("ruined_city", "The Citadel of Hue", "", None, None),
    89: ("high_ground", "The Desert Escarpment", "", None, None),
    90: ("fortress", "The Republican Guard Berm", "trench", None, None),
    91: ("ruined_city", "The Ruins of the Old World", "", None, None),
    92: ("fortress", "The Autonomous Citadel", "energy", None, None),
    93: ("valley", "The Gene Gardens", "", None, None),
    94: ("plateau", "The Olympus Mesa", "energy", None, None),
    95: ("high_ground", "The Solar Heights", "", None, None),
    96: ("ruined_city", "The Grey Goo City", "", None, None),
    97: ("river_crossing", "The Alien River", "", None, None),
    98: ("valley", "The Hive Canyon", "", None, None),
    99: ("fortress", "The Citadel of Time", "energy", None, None),
    100: ("ridge", "The Machine Throne", "energy", 4.2, None),
}

# per-stage colour moods (stage 72: red firelight, smoke lit red from below, a reddened sky)
MOODS = {
    72: {"sky": [0.72, 0.24, 0.18], "amount": 0.42, "fire": [1.0, 0.28, 0.14], "smoke": [0.55, 0.16, 0.12], "fires": 4},
}

# endless play past stage 100: a rotation that never repeats its neighbour
ENDLESS = ["high_ground", "river_crossing", "fortress", "valley", "ridge", "mountain_pass", "plateau", "open_plain",
           "ruined_city", "beach_landing"]

FORTS = ["", "stone", "palisade", "earthwork", "trench", "bunker", "energy"]


def build():
    stages = {}
    for s in range(1, 101):
        sc, title, fort, rise, biome = STAGES[s]
        assert sc in SCENARIOS, (s, sc)
        assert fort in FORTS, (s, fort)
        e = {"scenario": sc, "title": title, "rise": round(SCENARIOS[sc]["rise"] if rise is None else rise, 2),
             "fort": fort}
        if sc == "beach_landing":
            e["biome"] = "coast"
        if biome:
            e["biome"] = biome
        if s in MOODS:
            e["mood"] = MOODS[s]
        stages[str(s)] = e
    for s in range(1, 100):
        a, b = stages[str(s)]["scenario"], stages[str(s + 1)]["scenario"]
        assert a != b, "stages %d and %d share %s" % (s, s + 1, a)
    return {"scenarios": SCENARIOS, "stages": stages, "endless": ENDLESS}


def main():
    d = build()
    with open(OUT, "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    n = {}
    for e in d["stages"].values():
        n[e["scenario"]] = n.get(e["scenario"], 0) + 1
    print("%d stages -> %s" % (len(d["stages"]), OUT))
    print(", ".join("%s %d" % kv for kv in sorted(n.items())))


if __name__ == "__main__":
    main()
