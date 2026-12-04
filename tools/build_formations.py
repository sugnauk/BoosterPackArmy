#!/usr/bin/env python3
"""
Build the campaign's enemy battle formations: data/deck/formations.json.

    python3 tools/build_formations.py

Every stage's army deploys in a named layout drawn from a real battle or tactic of its age: a stone-age mob with its
drummers behind, the Egyptian chariot wings, the hoplite phalanx eight deep, the Roman triplex acies, Hannibal's
crescent at Cannae, the English longbow wings at Agincourt, the arquebus volley lines at Nagashino, the Zulu horns,
Napoleonic lines and squares with their drummers and colours, trench lines, tanks ahead of their infantry, drone swarms.

A layout is one of a few parametric TEMPLATES plus per-army overrides (keyed by the army's art id; written per campaign
stage by the timeline in design/campaign/roster.csv, and per art id for the cut armies of Endless and raids). scripts/deck/formations.gd turns it into a
placed slot for every enemy soldier (its company keeps the slot's offset while it marches).

Parameters (all optional; the template gives the defaults):
  shape    line | checker | crescent | wedge | horns | column | square | tercio | trench | loose
  depth    ranks in the main body (it grows when the frontage is full)
  sp       spacing multiplier over the sim's own minimum (1.0 = shoulder to shoulder)
  jitter   0..0.5 of a spacing: how ragged the ranks are (mobs, skirmishers)
  bulge    the main body's curve, in ranks: > 0 the centre stands forward, < 0 the wings do
  ranged   front (a block ahead of the line) | screen (loose skirmishers out front) | wings | rear
  cav      wings | right | left | rear | front
  guns     rear (a battery behind) | front (a grand battery ahead) | gaps (between the companies)
  heavy    front | wings | centre | rear   (tanks, elephants, giants, beasts)
  elite    centre | rear | right | front
  music    behind | front                 (drummers, standard-bearers, horns: behind the melee by default)
  support  rear | behind                  (healers, shamans, medics)
  lines    for checker: how many lines (2-3)
  wide     how much of the frontage the main body may take (0-1)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import campaign_stages as CS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "deck", "formations.json")

T = {
    "mob": {"shape": "loose", "depth": 4, "sp": 1.05, "jitter": 0.35, "ranged": "rear", "cav": "wings", "heavy": "front",
            "elite": "front", "music": "behind", "support": "rear", "wide": 0.8,
            "about": "A war band: a ragged mass of fighters, the drums and shamans behind them."},
    "line": {"shape": "line", "depth": 3, "sp": 1.0, "ranged": "rear", "cav": "wings", "heavy": "front", "elite": "centre",
             "music": "behind", "support": "rear", "wide": 0.9, "about": "A battle line, ranks and files."},
    "phalanx": {"shape": "line", "depth": 8, "sp": 1.0, "ranged": "screen", "cav": "wings", "heavy": "front",
                "elite": "right", "music": "behind", "support": "rear", "wide": 0.8,
                "about": "Spearmen eight deep, shields locked, light troops screening ahead."},
    "checker": {"shape": "checker", "depth": 3, "sp": 1.05, "lines": 3, "ranged": "screen", "cav": "wings",
                "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 0.95,
                "about": "Maniples in a checkerboard: each line covers the gaps of the one ahead."},
    "crescent": {"shape": "crescent", "depth": 4, "sp": 1.0, "bulge": 3.0, "ranged": "screen", "cav": "wings",
                 "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 0.95,
                 "about": "The centre bowed out toward the enemy, the strong wings held back."},
    "wedge": {"shape": "wedge", "depth": 4, "sp": 0.95, "bulge": 5.0, "ranged": "rear", "cav": "rear", "heavy": "front",
              "elite": "front", "music": "behind", "support": "rear", "wide": 0.6,
              "about": "A wedge: the best men at the point, driving into the enemy line."},
    "horns": {"shape": "horns", "depth": 4, "sp": 1.05, "bulge": -5.0, "ranged": "wings", "cav": "wings",
              "heavy": "centre", "elite": "rear", "music": "behind", "support": "rear", "wide": 1.0,
              "about": "The chest holds, the horns run forward round both flanks, the loins wait behind."},
    "column": {"shape": "column", "depth": 8, "sp": 1.0, "ranged": "screen", "cav": "wings", "guns": "front",
               "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 0.9,
               "about": "Attack columns behind a skirmish screen, the guns ahead."},
    "square": {"shape": "square", "depth": 3, "sp": 1.0, "ranged": "rear", "cav": "rear", "guns": "gaps",
               "heavy": "centre", "elite": "rear", "music": "behind", "support": "behind", "wide": 0.95,
               "about": "Infantry squares in a chequer, guns between them, cavalry behind."},
    "tercio": {"shape": "tercio", "depth": 6, "sp": 1.0, "ranged": "wings", "cav": "wings", "guns": "front",
               "heavy": "front", "elite": "centre", "music": "behind", "support": "rear", "wide": 1.0,
               "about": "Pike squares with sleeves of shot at their corners."},
    "trench": {"shape": "trench", "depth": 2, "sp": 1.3, "ranged": "front", "cav": "rear", "guns": "rear",
               "heavy": "rear", "elite": "rear", "music": "behind", "support": "rear", "wide": 1.0,
               "about": "Trench lines across the whole front, the guns and reserves behind."},
    "skirmish": {"shape": "loose", "depth": 2, "sp": 1.6, "jitter": 0.3, "ranged": "front", "cav": "wings",
                 "guns": "rear", "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 1.0,
                 "about": "Open order: men spread out in loose lines, using every fold of ground."},
    "armour": {"shape": "line", "depth": 3, "sp": 1.4, "jitter": 0.15, "ranged": "rear", "cav": "wings",
               "guns": "rear", "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 0.95,
               "about": "Armour forward, the infantry following in its tracks, the guns behind."},
    "swarm": {"shape": "loose", "depth": 3, "sp": 1.2, "jitter": 0.45, "ranged": "rear", "cav": "front",
              "heavy": "front", "elite": "rear", "music": "behind", "support": "rear", "wide": 1.0,
              "about": "A swarm: fliers, drones and fast machines ahead in a loose cloud, the main body behind."},
    "horde": {"shape": "horns", "depth": 3, "sp": 1.35, "jitter": 0.4, "bulge": -4.0, "ranged": "wings", "cav": "wings",
              "heavy": "centre", "elite": "front", "music": "behind", "support": "rear", "wide": 1.0,
              "about": "A dispersed rush: packs pour in from both sides while a weak centre draws the eye."},
}

# army art id (tools/campaign_stages.py: the first timeline's stage, 101+ for the armies added since):
# (template, title, note, overrides)
S = {
    1: ("mob", "The Cave Clan's Rush", "Clubmen in a howling mass; the drummers and the shaman keep the beat behind them.", {}),
    2: ("line", "The Bronze Age Shield Line", "Warriors with bronze-edged weapons stand in a rough line, the slingers behind.", {"jitter": 0.2}),
    3: ("phalanx", "The Trojan Host Before the Walls", "Hector's spearmen deep before the Scaean gate, archers at the back.", {"depth": 6, "ranged": "rear"}),
    4: ("line", "Kadesh: the Hittite Chariot Wings", "Hittite infantry in the centre, a mass of chariots on both wings (Kadesh, 1274 BC).", {"cav": "wings", "depth": 4}),
    5: ("phalanx", "The Achaean Ranks at the Ships", "Achaean spearmen in close order, the Myrmidons on the right.", {"depth": 5}),
    6: ("line", "The Egyptian Chariot Wings", "Spear and archer companies in line, the chariot squadrons out on both wings.", {"ranged": "front", "depth": 3}),
    7: ("checker", "The Zhou Chariot Squares", "Chariot squares each with its own foot, in a staggered array.", {"lines": 2}),
    8: ("line", "The Assyrian Assault Line", "Spearmen behind their great shields, archers shooting over them, chariots on the wings.", {"ranged": "rear", "depth": 4}),
    9: ("skirmish", "The Archers of Ta-Seti", "Kush, the Land of the Bow: archers spread wide in front, warriors behind.", {"ranged": "front", "sp": 1.3}),
    10: ("phalanx", "Thermopylae: the Spartan Phalanx", "Three hundred at the Hot Gates: shields locked, eight deep across the narrows.", {"depth": 8, "wide": 0.55}),
    11: ("line", "The Babylonian Gate Guard", "Spearmen before Ishtar's gate, archers on the walls behind.", {"depth": 4, "ranged": "rear"}),
    12: ("line", "Gaugamela: Darius's Line", "A vast line, scythed chariots and cavalry on the wings, the Immortals at the centre.", {"cav": "wings", "elite": "centre", "depth": 3, "heavy": "front"}),
    13: ("phalanx", "The Hoplite Phalanx", "City levies eight deep, the best on the right of the line (Marathon, Plataea).", {"depth": 8, "elite": "right"}),
    14: ("phalanx", "The Macedonian Phalanx", "Sarissa pikes sixteen deep, the Companion cavalry on the right (Granicus, Gaugamela).", {"depth": 10, "cav": "right", "elite": "right", "wide": 0.65}),
    15: ("line", "The Qin Crossbow Ranks", "Crossbowmen in rank on rank ahead of the infantry, as the terracotta army stands.", {"ranged": "front", "depth": 4}),
    16: ("line", "The Mauryan War Elephants", "Elephants ahead of the line, chariots and horse on the wings, archers behind.", {"heavy": "front", "depth": 3}),
    17: ("phalanx", "Raphia: the Seleucid Phalanx", "Pike phalanx with elephants before it and cavalry on the wings.", {"depth": 8, "heavy": "front"}),
    18: ("crescent", "Cannae: the Crescent", "Hannibal's centre bowed out toward Rome, the African veterans and horse on the wings (216 BC).", {}),
    19: ("wedge", "The Gallic Wedge", "Warriors massed in great wedges behind their chieftains, the carnyx horns blaring behind.", {"bulge": 4.0}),
    20: ("checker", "The Triplex Acies", "Hastati, principes and triarii in a checkerboard, the velites screening ahead.", {}),
    21: ("line", "The Han Crossbow Line", "Crossbowmen in front, halberdiers behind, cavalry on the wings.", {"ranged": "front", "depth": 4}),
    22: ("skirmish", "The Numidian Horse", "Light horse in a loose screen on both wings, swarming and wheeling away.", {"cav": "wings", "ranged": "screen"}),
    23: ("phalanx", "The Ptolemaic Guard Phalanx", "The royal guard in a deep pike block, the archers behind.", {"depth": 6, "ranged": "rear", "elite": "centre"}),
    24: ("line", "The Nile Delta Line", "Native infantry in line along the waterways.", {"depth": 3, "ranged": "wings"}),
    25: ("horns", "The Wei Cavalry Horns", "Heavy horse and horse archers sweeping out on both wings.", {"bulge": -4.0}),
    26: ("line", "The Sasanian Elephant Line", "Clibanarii and war elephants ahead, infantry and archers behind.", {"heavy": "front", "ranged": "rear", "depth": 4}),
    27: ("wedge", "Camelot's Knights", "Knights in a wedge behind Arthur's banner.", {"bulge": 3.0, "cav": "front"}),
    28: ("tercio", "The Goguryeo Fortress Host", "Spear blocks with archer sleeves, heavy cavalry on the wings.", {"depth": 5}),
    29: ("skirmish", "The Errant Champions", "Knights errant spread out, each seeking his own fight.", {"sp": 1.5}),
    30: ("wedge", "The Round Table Charge", "The champions at the point, the rest of the host in a wedge behind.", {"bulge": 4.0}),
    31: ("checker", "The Byzantine Tagmata", "Two lines of infantry with cavalry on the wings and the reserve behind (Strategikon).", {"lines": 2, "cav": "wings"}),
    32: ("line", "The Frankish Shield Wall", "A close shield wall, the horse held back.", {"depth": 5, "cav": "rear"}),
    33: ("wedge", "The Carolingian Cavalry", "Armoured horse in a wedge with the foot behind.", {"cav": "front", "bulge": 3.0}),
    34: ("line", "The Shield Wall", "Overlapping shields, five deep, the archers behind (the Great Heathen Army).", {"depth": 5, "sp": 0.95, "ranged": "rear"}),
    35: ("wedge", "The Svinfylking", "The boar's snout: a wedge of champions driving into the line.", {"bulge": 6.0, "wide": 0.5}),
    36: ("line", "The Norman Vanguard", "Archers in front, the foot behind them, the knights last (Hastings).", {"ranged": "front", "cav": "rear", "depth": 3}),
    37: ("line", "Hastings: Duke William's Three Lines", "Archers, then heavy foot, then the mounted knights, in three divisions.", {"ranged": "front", "cav": "rear", "depth": 3, "elite": "rear"}),
    38: ("column", "The Imperial Host", "Knightly divisions in deep columns.", {"depth": 6, "ranged": "rear"}),
    39: ("wedge", "The Templar Charge", "Brother knights knee to knee in a closed wedge, the black-and-white banner at the rear.", {"bulge": 3.0, "cav": "front"}),
    40: ("square", "The Crusader Marching Square", "Foot in a hollow box round the knights and the baggage (Arsuf).", {"cav": "rear"}),
    41: ("crescent", "The Ayyubid Crescent", "Horse archers on the wings, the centre bowed forward to draw the knights in (Hattin).", {"bulge": 2.0}),
    42: ("skirmish", "The Greenwood Ambush", "Outlaw archers scattered through the trees.", {"sp": 1.8, "jitter": 0.45}),
    43: ("swarm", "The Mongol Screen", "A loose screen of horse archers out front, feigning flight.", {"cav": "front", "sp": 1.4}),
    44: ("horns", "The Tumen", "Horse-archer wings far out on both flanks, heavy lancers in the centre (Mohi, 1241).", {"bulge": -6.0}),
    45: ("line", "Agincourt: Longbow Wings", "Dismounted men-at-arms in the centre, longbowmen angled forward on both wings (1415).", {"ranged": "wings", "depth": 4, "bulge": -2.0}),
    46: ("square", "The Hussite Wagon Fort", "War wagons in a square, handgunners inside them.", {"ranged": "rear"}),
    47: ("column", "The Inca Columns", "Slingers ahead, the regiments in columns behind.", {"ranged": "screen", "depth": 5}),
    48: ("line", "Bosworth Field", "A long line of bills and bows, the household horse behind the king.", {"depth": 3, "ranged": "front", "cav": "rear"}),
    49: ("wedge", "The Aztec Jaguar Charge", "Eagle and jaguar warriors at the point, the levies swarming behind.", {"jitter": 0.25, "bulge": 4.0}),
    50: ("tercio", "The Conquistador Square", "Pikes and swords in a block, crossbows and arquebuses at the corners.", {"depth": 4}),
    51: ("crescent", "The Ottoman Battle Order", "Janissaries behind a gun line in the centre, sipahi horse on the wings (Mohacs).", {"guns": "front", "bulge": 1.5}),
    52: ("line", "The Elizabethan Landing", "Musketeers and pikes come ashore in line.", {"depth": 3, "ranged": "front"}),
    53: ("line", "Nagashino: the Volley Lines", "Arquebusiers in three ranks behind the palisade, firing in turn (1575).", {"ranged": "front", "depth": 3, "cav": "rear"}),
    54: ("tercio", "The Joseon Spear Squares", "Spear and shield blocks, archers at their corners.", {"depth": 5}),
    55: ("crescent", "Sekigahara: the Crane's Wing", "The kakuyoku: a crane spreading its wings to envelop the enemy (1600).", {"bulge": -3.0}),
    56: ("skirmish", "The Privateer Rush", "Buccaneers spread out over the beach with pistols and cutlasses.", {"sp": 1.5}),
    57: ("line", "The Boarding Party", "Cutlasses in front, muskets behind.", {"ranged": "rear", "depth": 3, "jitter": 0.2}),
    58: ("line", "The Oblique Order", "Frederick's line refused on one flank, the other wing reinforced (Leuthen).", {"depth": 3, "bulge": 2.0, "cav": "right"}),
    59: ("skirmish", "The Continental Line", "Riflemen in open order ahead of the regulars.", {"ranged": "front", "sp": 1.4}),
    60: ("column", "Austerlitz: the Attack Columns", "Napoleon's columns behind a skirmish screen, the guns forward, the Guard in reserve.", {}),
    61: ("square", "The Russian Squares", "Infantry squares with batteries between them (Borodino).", {}),
    62: ("line", "The Naval Escort Line", "Marines in two ranks, the drummers behind them.", {"depth": 2}),
    63: ("line", "The Royal Marines", "A thin red line two deep, fire by platoons.", {"depth": 2, "ranged": "front"}),
    64: ("square", "Quatre Bras: Squares", "Squares against the cavalry, the colours in the middle.", {}),
    65: ("line", "Waterloo: the Reverse Slope", "Two-deep line lying behind the crest, the guns ahead, the cavalry behind.", {"depth": 2, "guns": "front", "cav": "rear"}),
    66: ("horns", "Isandlwana: the Horns of the Buffalo", "The chest holds, the horns race round both flanks, the loins wait behind (1879).", {}),
    67: ("skirmish", "The Union Skirmish Line", "Skirmishers ahead, the regiments in line behind, the batteries at the back.", {"ranged": "front"}),
    68: ("line", "Cemetery Ridge", "A two-rank line behind the stone wall, the guns along the crest.", {"depth": 2, "guns": "front"}),
    69: ("trench", "The Western Front", "Front-line trench, support trench, machine guns and the guns behind.", {}),
    70: ("swarm", "The Flying Corps Field", "Aircraft circling ahead of the ground crews.", {}),
    71: ("armour", "The Armoured Spearhead", "Tanks in a broad front, motorised infantry behind.", {}),
    72: ("trench", "The Fortified Ridge Line", "Dug in along the crest: machine-gun nests, trenches and the panzer reserve behind.", {"heavy": "rear"}),
    73: ("line", "The Dunkirk Perimeter", "A thin rearguard line among the dunes.", {"depth": 2, "sp": 1.3}),
    74: ("skirmish", "The Blitz Defence", "Defenders scattered through the ruins.", {"sp": 1.7}),
    75: ("trench", "The Bunker Command", "Concrete and trench lines, guns and command behind.", {"depth": 1}),
    76: ("skirmish", "Stalingrad: Every House", "Small groups in the ruins, close and ragged.", {"sp": 1.4, "jitter": 0.45}),
    77: ("armour", "The Red Army Breakthrough", "Tanks with infantry riding behind them, massed guns at the back (Seelow).", {"depth": 4}),
    78: ("trench", "Omaha: the Bluff Defences", "Nests and trenches along the bluffs above the beach.", {"depth": 2}),
    79: ("armour", "The Rhine Crossing", "Armour first over the bridge, infantry close behind.", {}),
    80: ("skirmish", "The Long March Columns", "Guerrilla columns spread across the hills.", {}),
    81: ("trench", "The Korean Border Line", "Dug-in lines along the ridges.", {}),
    82: ("armour", "The T-34 Columns", "Tanks at the head of the infantry.", {"depth": 4}),
    83: ("horns", "The Human Wave", "Massed infantry flowing round both flanks at night.", {"bulge": -4.0, "jitter": 0.2}),
    84: ("skirmish", "The Sierra Maestra Guerrillas", "Small bands spread through the hills.", {"sp": 1.7}),
    85: ("line", "The Bay of Pigs Defence", "Militia in line along the beach road, the guns behind.", {"depth": 2}),
    86: ("trench", "Dien Bien Phu: the Siege Trenches", "Approach trenches dug ever closer, the guns in the hills behind.", {}),
    87: ("skirmish", "The Jungle Ambush", "Fighters scattered in the undergrowth along the river.", {"sp": 1.8, "jitter": 0.45}),
    88: ("armour", "The Tet Offensive", "Infantry with armour pushing through the city.", {"sp": 1.3}),
    89: ("armour", "The Republican Guard", "Tanks hull-down in a broad line, infantry behind.", {"depth": 2}),
    90: ("trench", "The Berm Line", "Infantry in the berm, armour and artillery behind.", {}),
    91: ("swarm", "The Cybernetic Swarm", "Drones in a cloud ahead of the cyborg lines.", {}),
    92: ("line", "The Shield Phalanx", "Machines locked shield to shield in a perfect grid.", {"depth": 5, "jitter": 0.0}),
    93: ("horns", "The Gene Swarm", "Bred beasts pouring round both flanks.", {"jitter": 0.3}),
    94: ("phalanx", "The Martian Phalanx", "Power-armoured ranks eight deep.", {"depth": 8}),
    95: ("checker", "The Solar Legions", "Legions in a checkerboard, the lines covering each other's gaps.", {}),
    96: ("swarm", "The Nanite Cloud", "A grey cloud of machines advancing in no order at all.", {"jitter": 0.5}),
    97: ("column", "The Expedition Columns", "Landing columns with the walkers ahead.", {}),
    98: ("horns", "The Hive", "Swarm-beasts flowing out on both wings round the hive guard.", {"bulge": -6.0}),
    99: ("square", "The Temporal Squares", "Squares of the Order, each guarding its own anchor in time.", {}),
    100: ("wedge", "The Machine Throne's Spearhead", "The war machines in a vast wedge at the throne's command.", {"bulge": 5.0}),
    # the Age of Myth
    101: ("horde", "The Beast Horde's Hunt", "Wolf packs and hunting cats spill out on both wings; the bears lumber up the middle, the shaman drums behind.", {}),
    102: ("swarm", "The Wyvern Aerie", "Wyverns wheel ahead of the line; the crag spearmen and the nest guard hold the ledges behind.", {"cav": "front", "depth": 4}),
    103: ("checker", "The Fae Court's Glamour", "Thorn knights in a staggered court, the pipers between the lines, stag riders out on the wings.", {"lines": 2, "jitter": 0.15}),
    104: ("line", "The Elemental Host", "Stone elementals in a wall before their binding obelisks, the magma giant at the centre.", {"depth": 3, "heavy": "centre", "support": "behind"}),
    105: ("phalanx", "The Warded Phalanx", "Warded spears and rune wardens six deep; the battle mages behind their barriers.", {"depth": 6, "ranged": "rear"}),
    106: ("mob", "The Orc Warhost", "A huge mob of grunts and goblins on the war drums, trolls at the front, wolf riders on the wings.", {"depth": 6, "sp": 0.95}),
    107: ("wedge", "The Giants' March", "Hill giants at the point, the trolls behind them, goat riders out on the wings.", {"bulge": 4.0, "cav": "wings"}),
    108: ("line", "The Barrow Legion", "Skeleton ranks four deep, the necromancers behind them, the death knights on the wings.", {"depth": 4, "support": "behind"}),
    109: ("swarm", "The Brood Takes Wing", "Drakes and wyrmlings in a burning cloud ahead; the kobold spears and the cultists behind.", {"jitter": 0.35}),
    110: ("square", "The Obsidian Squares", "Obsidian guard squares round the king, the warlocks within them, the shadow knights behind.", {}),
    # the Far Future's Void Marine Chapter (stage 92)
    111: ("column", "The Drop-Pod Columns", "Void marine squads in columns behind the dreadnought, the assault marines ready to strike deep.", {"depth": 6}),
}

ENDLESS = ["line", "phalanx", "checker", "crescent", "wedge", "horns", "column", "square", "tercio", "skirmish", "armour", "swarm",
           "horde"]


def entry(art):
    t, title, note, ov = S[art]
    assert t in T, (art, t)
    return {"layout": t, "title": title, "note": note, "params": ov}


def build():
    # the campaign by stage (the timeline in design/campaign/roster.csv); the cut armies by art id ("skins": Endless
    # and Town raids fight in their own order of battle)
    stages = {str(s): entry(a) for s, a in sorted(CS.stage_art().items())}
    for s in range(1, 100):
        a, b = stages[str(s)], stages[str(s + 1)]
        assert (a["layout"], a["params"]) != (b["layout"], b["params"]), "stages %d and %d share a layout" % (s, s + 1)
    skins = {str(r["art_id"]): entry(r["art_id"]) for r in CS.endless()}
    templates = {k: {kk: vv for kk, vv in v.items()} for k, v in T.items()}
    return {"templates": templates, "stages": stages, "skins": skins, "endless": ENDLESS}


def main():
    d = build()
    with open(OUT, "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    n = {}
    for e in d["stages"].values():
        n[e["layout"]] = n.get(e["layout"], 0) + 1
    print("%d stages -> %s" % (len(d["stages"]), OUT))
    print(", ".join("%s %d" % kv for kv in sorted(n.items())))


if __name__ == "__main__":
    main()
