#!/usr/bin/env python3
"""The village economy: its stores, the army buildings, what an expedition brings home and the king's leadership. Writes
data/economy.json (read by scripts/deck/supply.gd and scripts/deck/deck_run.gd).

The village does not restrict the army: there is no support cap, and no food, tents, horses or supply route an
expedition can run short of. Every army fights at full strength whatever the village has built; the buildings grow
the village itself (its granary, herd and the army quarter you see at home).
Usage: python3 tools/build_economy.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ECON = {
    # the village's army buildings: base (level 0) values and what each level adds; cost = gold + materials.
    # They grow the village (and its stores); none of them limits the army.
    "buildings": {
        "farms": {"name": "Farms", "desc": "More fields around the village.", "max": 8,
                  "base": {"produce": 3}, "per": {"produce": 3}, "cost": {"gold": [80, 60], "materials": [6, 5]}},
        "granary": {"name": "Granary & Depot", "desc": "+9 crates of storage in the village granary and a bigger depot.", "max": 8,
                    "base": {"storage": 9, "delivery": 3}, "per": {"storage": 9, "delivery": 3}, "cost": {"gold": [90, 70], "materials": [8, 6]}},
        "barracks": {"name": "Barracks & Command Hall", "desc": "A busier muster yard, hung with more banners.", "max": 8,
                     "base": {"support": 250}, "per": {"support": 250}, "cost": {"gold": [120, 90], "materials": [10, 8]}},
        "tentwright": {"name": "Tentwright", "desc": "More rows of tents by the village.", "max": 8,
                       "base": {"camp": 250}, "per": {"camp": 250}, "cost": {"gold": [70, 60], "materials": [6, 6]}},
        "stables": {"name": "Stables", "desc": "Breeds +20 horses per expedition; +40 herd capacity.", "max": 8,
                    "base": {"breed": 5, "herd": 20}, "per": {"breed": 20, "herd": 40}, "cost": {"gold": [100, 70], "materials": [8, 6]}},
        "roads": {"name": "Roads & Waystations", "desc": "Another waystation along the road from the village.", "max": 10,
                  "base": {"reach": 2}, "per": {"reach": 1}, "cost": {"gold": [110, 80], "materials": [12, 8]}},
        "workshop": {"name": "Workshop", "desc": "Each level: choose one workshop upgrade.", "max": 5,
                     "base": {}, "per": {}, "cost": {"gold": [150, 100], "materials": [12, 10]}},
    },
    "workshop_perks": {
        "fodder": {"name": "Fodder carts", "desc": "Carts of fodder for the stables."},
        "foraging": {"name": "Foraging kit", "desc": "Packs and baskets for the village's foragers."},
        "rations": {"name": "Emergency rations", "desc": "A store of hard tack in the granary."},
        "wagons": {"name": "Heavy wagons", "desc": "Heavy wagons for the departure caravan."},
        "drill": {"name": "Drill yard", "desc": "A drill yard beside the muster ground."},
    },
    "start": {"food": 9, "horses": 10, "materials": 0},
    # village jobs also produce for the village stores (per worker per hour, like the jobs' gold in data/action.json)
    "jobs": {"woodcutting": {"materials": 0.4}, "mining": {"materials": 0.5}, "fishing": {"food": 0.5}},
    "horse_per": 10,  # every 10 riders lost costs the village a horse
    # the front moves across the world: 10 legs of 10 waves (the settlement moves with it)
    "legs": [
        {"name": "the Ice Age steppe"}, {"name": "the Fertile Crescent"}, {"name": "the Chinese heartland"},
        {"name": "Southeast Asia"}, {"name": "the Indies and Africa"}, {"name": "Europe"},
        {"name": "Japan and the Ming"}, {"name": "the colonial frontiers"}, {"name": "the mythic lands"},
        {"name": "the stars"}],
    "leg_waves": 10,
    "heal": 0.5,  # every company recovers this share of a wave's losses
    "fortify_hp": 1.15,  # a palisade: x HP for the next wave
    "camp_actions": {
        "press": {"name": "Press on", "desc": "+10% cash and haul from the next wave."},
        "rest": {"name": "Rest", "desc": "The wounded heal 25% more. The enemy gathers (+10% troops)."},
        "improve": {"name": "Improve the settlement", "desc": "Raise a palisade: fortified positions next wave."},
        "home": {"name": "Return home", "desc": "End the expedition and bank the whole haul. Gives up the rest of the route."},
    },
    "improve": {"palisade": {"cash": 4}},
    "rest": {"troops": 0.1, "heal": 0.25},
    "press": {"bonus": 0.1},
    # what the expedition brings home (banked at the end: 100% on Return home or victory, 50% on a defeat)
    "haul": {"gold": 15, "gold_boss": 60, "materials": 4, "materials_boss": 12, "defeat": 0.5},
    # leadership: deeds earn XP; each level is a point to spend on a branch (5 ranks each)
    "leadership": {
        "xp_level": 100, "xp_growth": 1.25,
        "large_army": 250,  # the logistics deed: a wave cleared with at least this many soldiers
        "deeds": {"logistics": 30, "tactics": 40, "recovery": 25, "fieldcraft": 15},
        "branches": {
            "logistics": {"name": "Logistics", "desc": "-10% food per rank; +1 delivery at ranks 3 and 5."},
            "tactics": {"name": "Tactics", "desc": "Command penalties start 10% later per rank; +5% ATK per rank when outnumbered."},
            "recovery": {"name": "Recovery", "desc": "+10% healing per rank; morale losses halved from rank 3."},
            "fieldcraft": {"name": "Fieldcraft", "desc": "+100 camp space per rank; +1 forage per rank; fatigue max -1 at rank 5."},
        },
        "max_rank": 5,
    },
}


def main():
    path = os.path.join(ROOT, "data", "economy.json")
    json.dump(ECON, open(path, "w"), indent=1)
    print("economy:", len(ECON["buildings"]), "buildings,", len(ECON["legs"]), "legs")


if __name__ == "__main__":
    main()
