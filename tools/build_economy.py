#!/usr/bin/env python3
"""The army's economy: the village decides how many soldiers you can support, the settlement camp how long they stay
effective away from home. Writes data/economy.json (read by scripts/deck/supply.gd).

Game units, not history: one food crate feeds 100 soldiers for one wave.
- Food is CONSUMED (village granary -> supply route -> the settlement's field reserve -> eaten each wave).
- Village support, camp space, route reach and the horse herd are CAPACITIES.
Exceeding a capacity is never blocked: the army fights underpowered (hunger, overstretched command, fatigue, no
mounts) and doesn't heal between waves.
Usage: python3 tools/build_economy.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ECON = {
    "crate_feeds": 100,
    # the main village's army buildings: base (level 0) values and what each level adds; cost = gold + materials
    "buildings": {
        "farms": {"name": "Farms", "desc": "+3 food crates produced every wave.", "max": 8,
                  "base": {"produce": 3}, "per": {"produce": 3}, "cost": {"gold": [80, 60], "materials": [6, 5]}},
        "granary": {"name": "Granary & Depot", "desc": "+9 crates of storage and +3 crates delivered per wave.", "max": 8,
                    "base": {"storage": 9, "delivery": 3}, "per": {"storage": 9, "delivery": 3}, "cost": {"gold": [90, 70], "materials": [8, 6]}},
        "barracks": {"name": "Barracks & Command Hall", "desc": "+250 village support: lead a larger force without command penalties.", "max": 8,
                     "base": {"support": 250}, "per": {"support": 250}, "cost": {"gold": [120, 90], "materials": [10, 8]}},
        "tentwright": {"name": "Tentwright", "desc": "Tents for +250 soldiers to rest in field camps.", "max": 8,
                       "base": {"camp": 250}, "per": {"camp": 250}, "cost": {"gold": [70, 60], "materials": [6, 6]}},
        "stables": {"name": "Stables", "desc": "Breeds +20 horses per expedition; +40 herd capacity. Horses mount cavalry and pull supply wagons.", "max": 8,
                    "base": {"breed": 5, "herd": 20}, "per": {"breed": 20, "herd": 40}, "cost": {"gold": [100, 70], "materials": [8, 6]}},
        "roads": {"name": "Roads & Waystations", "desc": "+1 stage of supply-route reach, so food reaches settlements further from home.", "max": 10,
                  "base": {"reach": 2}, "per": {"reach": 1}, "cost": {"gold": [110, 80], "materials": [12, 8]}},
        "workshop": {"name": "Workshop", "desc": "Each level: choose one equipment or supply upgrade.", "max": 5,
                     "base": {}, "per": {}, "cost": {"gold": [150, 100], "materials": [12, 10]}},
    },
    "workshop_perks": {
        "fodder": {"name": "Fodder carts", "desc": "Mounted companies eat normal rations instead of double."},
        "foraging": {"name": "Foraging kit", "desc": "Forage brings +2 more crates."},
        "rations": {"name": "Emergency rations", "desc": "The field reserve holds 5 more crates."},
        "wagons": {"name": "Heavy wagons", "desc": "+2 crates delivered per wave."},
        "drill": {"name": "Drill yard", "desc": "New companies are ready at once, even over village support."},
    },
    "start": {"food": 9, "horses": 10, "materials": 0},
    # village jobs also produce for the army (per worker per hour, like the jobs' gold in data/action.json)
    "jobs": {"woodcutting": {"materials": 0.4}, "mining": {"materials": 0.5}, "fishing": {"food": 0.5}},
    # the supply route: base porters carry this much; every free horse pulls one more crate
    "convoy": {"porters": 3, "per_horse": 1},
    "horse_per": 10,  # mounted companies need one horse per 10 soldiers
    "reserve_waves": 3,  # the field reserve holds up to 3 waves of need
    # the front moves across the world: 10 legs of 10 waves, each further from home (distance in route stages)
    "legs": [
        {"name": "the Ice Age steppe", "dist": 1}, {"name": "the Fertile Crescent", "dist": 2}, {"name": "the Chinese heartland", "dist": 3},
        {"name": "Southeast Asia", "dist": 4}, {"name": "the Indies and Africa", "dist": 5}, {"name": "Europe", "dist": 6},
        {"name": "Japan and the Ming", "dist": 7}, {"name": "the colonial frontiers", "dist": 8}, {"name": "the mythic lands", "dist": 9},
        {"name": "the stars", "dist": 10}],
    "leg_waves": 10,
    # over-expansion: underpowered and no healing (never blocked)
    "penalty": {"hunger": 0.4, "morale_step": 0.05, "morale_cap": 0.3, "command_floor": 0.6, "green": 0.7, "fatigue": 0.1,
                "fatigue_max": 3, "dismounted": 0.8, "fortify_hp": 1.15},
    "heal": 0.5,  # sheltered, fed companies recover this share of a wave's losses
    "camp_actions": {
        "press": {"name": "Press on", "desc": "+10% cash and haul from the next wave. Fatigued companies stay fatigued."},
        "rest": {"name": "Rest", "desc": "Sheltered companies shed their fatigue and heal 25% more. Eats an extra wave of food; the enemy gathers (+10% troops)."},
        "forage": {"name": "Forage", "desc": "+2 to 4 crates for the field reserve. 25% chance of an ambush (+15% enemy troops); morale drops if overused."},
        "improve": {"name": "Improve the settlement", "desc": "Build a waystation (+1 route reach for this run), a palisade (fortified positions next wave) or shelters (+100 camp space)."},
        "home": {"name": "Return home", "desc": "End the expedition and bank the whole haul. Gives up the rest of the route."},
    },
    "improve": {"waystation": {"cash": 6, "reach": 1}, "palisade": {"cash": 4}, "shelters": {"cash": 5, "camp": 100}},
    "forage": {"min": 2, "max": 4, "ambush": 0.25, "troops": 0.15},
    "rest": {"troops": 0.1, "heal": 0.25},
    "press": {"bonus": 0.1},
    # what the expedition brings home (banked at the end: 100% on Return home or victory, 50% on a defeat)
    "haul": {"gold": 15, "gold_boss": 60, "materials": 4, "materials_boss": 12, "defeat": 0.5},
    # leadership: deeds earn XP; each level is a point to spend on a branch (5 ranks each)
    "leadership": {
        "xp_level": 100, "xp_growth": 1.25,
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
